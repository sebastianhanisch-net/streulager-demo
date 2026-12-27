"""Jede Regel an einer Mini-Instanz von Hand."""

import slg_cover as cover
import slg_evaluation as ev
import slg_goods as goods
import slg_stock as stock
from slg_rng import stream

A, B, C_, D, E, F = range(6)


def test_handbeispiel_ein_platz_braucht_drei_regale(one_place):
    where = goods.index(one_place)
    assert cover.exact([A, C_, E], where).racks == (0, 1, 2)
    assert cover.greedy([A, C_, E], where).racks == (0, 1, 2)


def test_handbeispiel_zwei_plaetze_braucht_ein_regal(two_places):
    assert cover.exact([A, C_, E], goods.index(two_places)).racks == (0,)


def test_gierig_ist_nicht_immer_am_besten(trap):
    where = goods.index(trap)
    need = [A, B, C_, D, E, F]
    assert len(cover.greedy(need, where).racks) == 3
    assert cover.exact(need, where) == cover.Choice((1, 2), True)


def test_zwangsregal_und_ueberfluessiges_regal():
    where = goods.index([[A, B], [B], [C_]])
    masks = cover.candidates([A, B, C_], where)
    assert cover.forced_racks(masks, 0b111) == {0, 2}
    assert set(cover.undominated(masks, 0b111)) == {0, 2}


def test_mitgedeckter_artikel_faellt_weg():
    where = goods.index([[A, B], [B]])                 # wer A liefert, liefert auch B
    masks = cover.candidates([A, B], where)
    assert cover.implied_articles(masks, 0b11) == 0b10


def test_naechster_partner_und_anfang():
    heap = sorted([(-2, A), (-5, B), (-5, C_)])
    assert goods.next_partner(heap, {A: 2, B: 5, C_: 5}, [1] * 6, {D}) == B          # Gleichstand: der beliebtere
    assert goods.next_partner([(-5, B)], {B: 5}, [1, 0, 1, 1, 1, 1], set()) is None  # B hat keinen Teil mehr
    stale = sorted([(-2, A), (-3, B), (-4, A)])                                      # A ist von 2 auf 4 gewachsen
    assert goods.next_partner(stale, {A: 4, B: 3}, [1] * 6, {A}) == B
    by_left = [[D], [A, E, F], [B, C_]]
    assert goods.starter(by_left, set()) == B and goods.starter(by_left, {B}) == C_ and goods.starter(by_left, {B, C_}) == A


def test_ein_teil_wird_eingeraeumt():
    by_left, left = [[], [E], [A, B]], [2, 2, 0, 0, 1, 0]
    goods.take_one(by_left, left, A)
    assert by_left == [[], [A, E], [B]] and left[A] == 1


def test_lage_nach_frueheren_bestellungen_von_hand():
    """4 Artikel, 2 Regale, ein Platz. Frühere Bestellungen: dreimal {A, C}, einmal {A, B}. Regal 1: A, dann C; Regal 2: B, D."""
    co = goods.cooccurrence([[0, 2], [0, 2], [0, 2], [0, 1]])
    assert co[0] == {2: 3, 1: 1}
    assert goods.history_layout(4, 1, 2, seed=1, co=co) == [[0, 2], [1, 3]]


def test_bestseller_stehen_zusammen():
    racks = goods.bestseller_layout(40, 1, 4, seed=3)
    assert racks[0] == list(range(10)) and racks[3] == list(range(30, 40))


def test_positionen_je_regal(two_places):
    where = goods.index(two_places)
    out = cover.positions_per_rack([[A, C_], [A], [E]], where, (0,))
    assert out == {0: (4, [A, C_, E])}


def test_entnahme_nimmt_zuerst_den_kleinsten_rest():
    units = [{0: 5, 1: 1}]
    stock.take(units, {0: 2}, {0, 1})
    assert units == [{0: 4, 1: 0}]


def test_regalwahl_mit_stueckzahlen_von_hand():
    offer = {0: {A: 2, B: 1}, 1: {A: 1}, 2: {A: 1}}
    chosen, proven = stock.exact_multi({A: 3, B: 1}, offer)
    assert proven and len(chosen) == 2 and not stock.check_multi({A: 3, B: 1}, offer, chosen)
    assert len(stock.exact_multi({A: 4, B: 1}, offer)[0]) == 3


def test_einraeumen_holt_das_regal_das_am_meisten_aufnimmt():
    units = [{}, {}, {2: 1}]
    used = [0, 0, 1]
    trips, left = stock.stow(units, used, cap=2, waiting=[(0, 3), (1, 3), (2, 3)])
    assert trips == 2 and not left
    assert units[0] == {0: 3} and units[1] == {0: 3} and units[2] == {2: 1, 1: 3}


def test_zufaelliges_einraeumen_nimmt_nur_regale_mit_freiem_fach():
    units = [{}]                                          # Regal 1 und 3 sind voll, nur Regal 2 hat Platz
    used = [2, 0, 2]
    trips, left = stock.stow_random(units, used, cap=2, waiting=[(0, 3), (0, 1)], rng=stream(1))
    assert units == [{1: 3}] and used == [2, 1, 2] and trips == 1
    assert left == [(0, 1)]                               # derselbe Artikel kommt nicht zweimal ins selbe Regal


def test_gepaarter_vergleich_und_standardfehler():
    base = ev.Run((10, 12, 14), 0, 30.0)
    other = ev.Run((8, 10, 12), 0, 30.0)
    pair = ev.compare(base, other)
    assert (pair.base, pair.value, pair.se) == (12.0, 10.0, 0.0) and pair.reliable
    assert round(base.per_visit, 6) == 2.5


def test_kleine_unterschiede_gelten_nicht():
    assert not ev.Pair(100.0, 98.0, 0.1).reliable          # unter 3 %
    assert not ev.Pair(100.0, 90.0, 6.0).reliable          # unter 2 Standardfehlern
    assert ev.Pair(100.0, 90.0, 4.0).reliable


def test_anteil_der_gefragtesten_regale():
    assert ev.top_share([5, 1, 1, 1], top=1) == 100.0 * 5 / 8


def test_zufallsstrom_haengt_an_allen_schluesseln():
    assert stream(1, 2).random() != stream(2, 1).random()
    assert stream(1, 2).random() == stream(1, 2).random()
