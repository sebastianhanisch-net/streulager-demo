"""Jede Zahl der README aus den Messwerten, und eine Auswahl der Messwerte neu gerechnet (dieselbe Funktion wie in tools/messen.py).

Die kleinste Regalzahl ist eindeutig, auf jeder Plattform dieselbe. Beim knappen Bestand hängt der Verlauf davon ab, welche unter mehreren
kleinsten Auswahlen der Löser nimmt; dort gilt deshalb eine Toleranz."""

import sys
from pathlib import Path

import pytest

import slg_table as table

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import messen  # noqa: E402

README = (ROOT / "README.md").read_text(encoding="utf-8")
F = table.load()["befunde"]


def weniger(value_key: str, base_key: str) -> int:
    return round(-table.change(F[value_key], F[base_key]))


def test_vier_plaetze_gegen_einen():
    assert [weniger(f"lager|beides|{b}", f"lager|basis|{b}") for b in (10, 20)] == [42, 52]
    assert "14,9 auf 8,7 (−42 %)" in README and "26,4 auf 12,6 (−52 %)" in README
    assert (round(F["lager|basis|10"], 1), round(F["lager|beides|10"], 1)) == (14.9, 8.7)
    assert (round(F["lager|basis|20"], 1), round(F["lager|beides|20"], 1)) == (26.4, 12.6)


def test_die_zwei_hebel_einzeln():
    assert [weniger(f"lager|vielfalt|{b}", f"lager|basis|{b}") for b in (10, 20)] == [21, 33]
    assert [weniger(f"lager|orte|{b}", f"lager|basis|{b}") for b in (10, 20)] == [13, 21]
    assert "21 % und 33 %" in README and "13 % und 21 %" in README


def test_eine_einzige_bestellung():
    assert (weniger("lager|zwei|1", "lager|basis|1"), weniger("lager|beides|1", "lager|basis|1")) == (2, 7)
    assert "2 % bei zwei Plätzen, 7 % bei vier" in README


def test_bestseller_ohne_zusammenkaeufe():
    one = [weniger(f"lage|bestseller|0.0|1|{b}", f"lage|zufall|0.0|1|{b}") for b in (10, 20, 40)]
    four = [weniger(f"lage|bestseller|0.0|4|{b}", f"lage|zufall|0.0|4|{b}") for b in (10, 20, 40)]
    assert (min(one), max(one)) == (22, 26) and all(9.5 <= value <= 11 for value in four)
    assert "22 bis 26 %" in README and "rund 10 %" in README
    equal = [abs(table.change(F[f"gleich|bestseller|{k}|20"], F[f"gleich|zufall|{k}|20"])) for k in (1, 2, 4)]
    assert max(equal) < 2 and "unter 2 %" in README


def test_frueheres_bestellverhalten_gegen_bestseller():
    for q, expected in (("0.5", [5, 10, 12]), ("0.9", [22, 22, 16])):
        assert [weniger(f"lage|verlauf|{q}|{k}|20", f"lage|bestseller|{q}|{k}|20") for k in (1, 2, 4)] == expected
        assert " / ".join(str(v) for v in expected) + " %" in README
    assert weniger("ohne_zusammen|4|20", "lage|bestseller|0.5|4|20") == 9 and "9 % von 12 %" in README


def test_kehrseite():
    assert (round(F["last|anteil|zufall"]), round(F["last|anteil|bestseller"]), round(F["last|spitze|zufall"])) == (20, 30, 82)
    assert F["last|spitze|bestseller"] > 99.9
    assert "20 % aller Fahrten" in README and "30 %" in README and "82 % der Durchgänge" in README


def test_gierig_braucht_mehr():
    gaps = [table.change(F[f"gierig|{lage}|4|{b}"], F[f"lage|{lage}|0.5|4|{b}"]) for lage in ("zufall", "bestseller", "verlauf") for b in (10, 20, 40)]
    assert (round(min(gaps)), round(max(gaps))) == (4, 9) and "4 bis 9 % mehr" in README


def test_bestandstabelle_steht_in_der_readme():
    expected = [(4, 9.1, -39, 7), (12, 2.6, -47, -9), (24, 0.5, -49, -23), (48, 0.0, -49, -34)]
    rows = table.stock_rows(table.load())
    assert [(r["v"], round(r["fehlt"], 1), round(r["pick"]), round(r["summe"])) for r in rows] == expected
    for v, fehlt, pick, summe in expected:
        line = f"| {v} | {str(fehlt).replace('.', ',')} % | −{-pick} % | {'+' if summe > 0 else '−'}{abs(summe)} % |"
        assert line in README, line
    bundled = [r[key] for r in rows for key in ("buendel1", "buendel2")]
    assert (round(-max(bundled)), round(-min(bundled))) == (29, 40) and "29 bis 40 %" in README
    random_ = [r[key] for r in rows for key in ("zufall1", "zufall2")]
    assert (round(min(random_)), round(max(random_))) == (-35, 26) and "−35 % bis +26 %" in README
    assert [r["v"] for r in rows if max(r["zufall1"], r["zufall2"]) > 0] == [4]
    low, high = table.places_range(table.load())
    assert (round(low, 1), round(high, 1)) == (1.2, 1.9) and "1,2 bis 1,9 Orten" in README


@pytest.mark.parametrize("key, args", [
    ("lager|basis|10", (10, 1, 100, "zufall")), ("lager|vielfalt|10", (10, 1, 25, "zufall")), ("lager|orte|10", (10, 4, 400, "zufall")),
    ("lager|beides|10", (10, 4, 100, "zufall")), ("lage|bestseller|0.5|4|10", (10, 4, 100, "bestseller")),
    ("lage|verlauf|0.5|4|10", (10, 4, 100, "verlauf")),
])
def test_messwert_neu_gerechnet(key, args):
    got = sum(messen.mean_racks(seed, *args) for seed in messen.SEEDS) / len(messen.SEEDS)
    assert got == pytest.approx(F[key], abs=1e-3)


@pytest.mark.parametrize("k, art, slack", [(1, "fest", 0), (4, "fest", 0), (4, "buendel", 1), (4, "zufall", 1)])
def test_knapper_bestand_neu_gerechnet(k, art, slack):
    stored = next(r for r in table.load()["bestand_je_seed"]
                  if (r["seed"], r["v"], r["k"], r["art"], r["luft"]) == (100, 4, k, art, slack))
    row = messen.stock_job((100, 4, k, art, slack))
    assert row["unbewiesen"] == 0
    assert row["pick"] == pytest.approx(stored["pick"], rel=0.02) and row["nach"] == pytest.approx(stored["nach"], rel=0.05)
    assert row["fehlt"] == pytest.approx(stored["fehlt"], rel=0.05)
