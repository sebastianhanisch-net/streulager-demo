"""Die Urteile als reine Funktionen, mit von Hand gesetzten Zahlen."""

import pytest

import slg_evaluation as ev
import slg_table as table

SURE = 0.1          # kleiner Standardfehler


@pytest.mark.parametrize("value, kind, start", [
    (99.0, "info", "**Kein belastbarer Unterschied**"),
    (120.0, "warning", "Diese Einstellung braucht **mehr**"),
    (80.0, "success", "**Weniger**"),
    (75.0, "success", "**Deutlich weniger**"),
])
def test_hauptverdikt(value, kind, start):
    got, text = ev.verdict_main(ev.Pair(100.0, value, SURE))
    assert got == kind and text.startswith(start)


def test_hauptverdikt_nennt_die_zahlen():
    assert "8,4 statt 14,0 Regalfahrten (-40 %)" in ev.verdict_main(ev.Pair(14.0, 8.4, SURE))[1]


def test_was_wirkt_da():
    gain, none = ev.Pair(100.0, 80.0, SURE), ev.Pair(100.0, 100.0, SURE)
    assert ev.verdict_effects(1, gain, gain, gain, False)[0] == "info"
    kind, text = ev.verdict_effects(4, gain, none, ev.Pair(100.0, 60.0, SURE), False)
    assert kind == "success" and "20 % weniger" in text and "nichts Belastbares" in text and "40 % weniger" in text
    assert ev.verdict_effects(4, gain, gain, gain, True)[0] == "warning"
    assert ev.verdict_effects(4, none, none, none, True)[0] == "info"


def test_einraeumen():
    gain, none, worse = ev.Pair(100.0, 80.0, SURE), ev.Pair(100.0, 100.0, SURE), ev.Pair(100.0, 130.0, SURE)
    assert ev.verdict_layouts(none, gain)[0] == "success"
    assert ev.verdict_layouts(none, none)[0] == "info"
    assert "30 % mehr" in ev.verdict_layouts(worse, none)[1]


def test_kehrseite():
    assert ev.verdict_load(20.0, 29.0, "Bestseller zusammen")[0] == "warning"
    assert ev.verdict_load(11.0, 11.0, "Bestseller zusammen")[0] == "info"


def cell(art, luft, v, k, pick, nach):
    return {"art": art, "luft": luft, "v": v, "k": k, "pick": pick, "nach": nach, "fehlt": 1.0, "orte": 1.0 + luft / 2 if k == 1 else 4.0}


def data(summe_vier, zufall_nach=30.0):
    rows = [cell("fest", 0, 4, 1, 100.0, 50.0), cell("fest", 0, 4, 4, 60.0, summe_vier - 60.0)]
    for art, nach in (("buendel", 30.0), ("zufall", zufall_nach)):
        rows += [cell(art, s, 4, 1, 100.0, 50.0) for s in (1, 2)] + [cell(art, s, 4, 4, 60.0, nach) for s in (1, 2)]
    return {"bestand": rows}


def test_bestandstabelle_von_hand():
    row = table.stock_rows(data(165.0))[0]
    assert (row["v"], row["pick"], row["summe"], row["buendel1"], row["zufall2"]) == (4, -40.0, 10.0, -40.0, -40.0)
    assert table.places_range(data(165.0)) == (1.5, 2.0)


def test_saetze_zu_freien_faechern_richten_sich_nach_den_zahlen():
    ev_num = ev.num
    sicher = table.free_text(table.stock_rows(data(165.0)), data(165.0), ev_num)
    assert "40 bis 40 % kleiner" in sicher and "gilt das nicht" not in sicher
    teuer = data(165.0, zufall_nach=150.0)
    text = table.free_text(table.stock_rows(teuer), teuer, ev_num)
    assert "gilt das nicht überall" in text and "+40 %" in text and "bei 4 Stück" in text and "1,5 bis 2,0 Orten" in text


def test_satz_zum_knappen_bestand_richtet_sich_nach_den_zahlen():
    assert table.verdict_stock(table.stock_rows(data(165.0)))[0] == "warning"
    kind, text = table.verdict_stock(table.stock_rows(data(90.0)))
    assert kind == "success" and "bleibt" in text
    lost = [{"v": 4, "pick": 0.0, "summe": 0.0}]
    assert "nicht in jedem Fall" in table.verdict_stock(lost)[1]
