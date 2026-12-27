"""Randfälle: Adresszeile, leere und kleinste Eingaben, Grenzen der Regler."""

import pytest

import slg_constants as C
import slg_cover as cover
import slg_demand as dm
import slg_evaluation as ev
import slg_goods as goods
import slg_presets as P
import slg_stock as stock


@pytest.mark.parametrize("key, raw, expected", [
    ("b_slider", "999", 40), ("b_slider", "-5", 1), ("b_slider", "13", 10), ("k_radio", "3", 2), ("s_slider", "0.7", 0.8),
    ("q_slider", "1", 0.9), ("lage_radio", "verlauf", "verlauf"), ("lage_radio", "quatsch", None), ("b_slider", "x", None),
    ("seed_input", "-1", 0), ("seed_input", "1e99", None), ("seed_input", "10000000", C.SEED_MAX), ("s_slider", "nan", 0.0),
])
def test_wert_aus_der_adresszeile(key, raw, expected):
    assert P.clamp(P.SETTING_SPECS[key], raw) == expected


def test_nichts_zu_holen():
    where = goods.index([[0], [1]])
    assert cover.exact([], where) == cover.Choice((), True)
    assert cover.greedy([], where).racks == ()
    assert stock.exact_multi({}, {}) == ([], True)


def test_ein_artikel_ein_regal():
    where = goods.index([[0, 1], [0, 2]])
    assert len(cover.exact([0], where).racks) == 1


def test_gleichstand_nimmt_die_kleinste_regalnummer():
    where = goods.index([[0], [0]])
    assert cover.greedy([0], where).racks == (0,)


def test_eine_einzige_bestellung():
    a = ev.analyse(ev.Settings(b=1, k=4))
    assert len(a.run.counts) == C.BATCHES[1] and 1 <= a.run.mean <= a.base.mean <= 4


def test_die_vergleichsbasis_haengt_nicht_an_plaetzen_oder_einraeumen():
    bases = {ev.analyse(ev.Settings(b=20, k=k, lage=lage)).base.counts for k in C.K_VALUES for lage in ("zufall", "bestseller")}
    assert len(bases) == 1 and len(next(iter(bases))) == C.BATCHES[20]


def test_basis_gleich_einstellung_wird_erkannt():
    a = ev.analyse(ev.Settings(k=1, lage="zufall"))
    assert a.same and a.pair.base == a.pair.value and a.base_choice == a.choice


def test_ungleichste_nachfrage_und_staerkste_bindung():
    demand = dm.Demand(1.2, 0.9, seed=1)
    assert all(1 <= len(o) <= 4 and len(set(o)) == len(o) for o in dm.batches(demand, 1, 40, 5)[0])
