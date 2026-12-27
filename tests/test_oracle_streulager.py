"""Orakel: jede Kernroutine gegen einen anderen Rechenweg (vollständiges Durchprobieren, geschlossene Formel)."""

import decimal
import itertools
import math

import pytest

import slg_constants as C
import slg_cover as cover
import slg_demand as dm
import slg_evaluation as ev
import slg_goods as goods
import slg_stock as stock
from slg_rng import SplitMix64, stream


def brute_min(need, where, n_racks):
    for size in range(n_racks + 1):
        for pick in itertools.combinations(range(n_racks), size):
            if all(set(pick) & set(where[a]) for a in need):
                return size
    raise AssertionError("nicht überdeckbar")


def test_exakte_regalwahl_gleich_durchprobieren():
    """600 kleine Fälle: Verkleinerungen plus Programm ergeben dieselbe kleinste Zahl wie alle Auswahlen."""
    rng = SplitMix64(1)
    greedy_worse = 0
    for _ in range(600):
        n_racks, n_art = 4 + rng.below(7), 3 + rng.below(12)
        where = {a: sorted({rng.below(n_racks) for _ in range(1 + rng.below(4))}) for a in range(n_art)}
        need = [a for a in range(n_art) if rng.random() < 0.7]
        if not need:
            continue
        best = brute_min(need, where, n_racks)
        choice = cover.exact(need, where)
        assert choice.proven and len(choice.racks) == best and not cover.check_cover(need, where, choice.racks)
        greedy = cover.greedy(need, where)
        assert not cover.check_cover(need, where, greedy.racks) and len(greedy.racks) >= best
        greedy_worse += len(greedy.racks) > best
    assert greedy_worse > 0                      # sonst prüfte der Test die exakte Wahl gar nicht gegen die gierige


def test_eigene_suche_gleich_durchprobieren_und_programm():
    """Kleine Fälle gegen alle Auswahlen, größere gegen das ganzzahlige Programm; bricht die Suche ab, sagt sie None."""
    rng = SplitMix64(6)
    for case in range(300):
        n_racks, n_art = 5 + rng.below(6 if case < 200 else 30), 6 + rng.below(8 if case < 200 else 26)
        where = {a: sorted({rng.below(n_racks) for _ in range(1 + rng.below(3))}) for a in range(n_art)}
        need = list(range(n_art))
        masks = cover.candidates(need, where)
        found = cover.search_kernel(masks, (1 << n_art) - 1, node_limit=100000)
        assert found is not None and not cover.check_cover(need, where, tuple(found))
        if case < 200:
            assert len(found) == brute_min(need, where, n_racks)
        else:
            plain, proven = cover.solve_kernel(masks, (1 << n_art) - 1, 5.0)
            assert proven and len(found) == len(plain)
    assert cover.search_kernel(masks, (1 << n_art) - 1, node_limit=0) is None


def test_bloecke_geben_dieselben_zufallszahlen():
    for seed in (0, 7, 2 ** 64 - 1):
        single, blocks = SplitMix64(seed), dm.Floats(SplitMix64(seed), block=5)
        assert [blocks.random() for _ in range(23)] == [single.random() for _ in range(23)]


def test_zipf_bitgleich_zur_einzelnen_potenz():
    ctx = decimal.Context(prec=30)
    for s in (0.4, 0.8, 1.2):
        direct = tuple(float(ctx.power(decimal.Decimal(i), -decimal.Decimal(str(s)))) for i in range(1, 2001))
        assert dm.zipf_weights(2000, s) == direct


def test_lernregel_gleich_der_langsamen_fassung():
    """Dieselbe Regel, hier ohne Haufen und Töpfe aufgeschrieben: alle Kandidaten je Schritt durchsuchen."""
    def slow(n, k, n_racks, co):
        cap, left, together, racks = n * k // n_racks, [k] * n, set(), []
        for _ in range(n_racks):
            rack, gain = [], {}
            while len(rack) < cap:
                free = [a for a in gain if left[a] > 0 and a not in rack]
                if free:
                    best = min(free, key=lambda a: (-gain[a], a))
                else:
                    free = [a for a in range(n) if left[a] > 0 and a not in rack]
                    if not free:
                        break
                    best = min(free, key=lambda a: (-left[a], a))
                for b, count in co.get(best, {}).items():
                    if frozenset((best, b)) not in together:
                        gain[b] = gain.get(b, 0) + count
                together.update(frozenset((best, m)) for m in rack)
                rack.append(best)
                left[best] -= 1
            racks.append(set(rack))
        return racks

    demand = dm.Demand(0.8, 0.9, seed=8, n=200)
    co = goods.cooccurrence(dm.history(demand, 8, count=3000))
    for k in (1, 2, 4):
        expected = slow(200, k, 10, co)
        goods._repair(expected, [a for a in range(200) for _ in range(k - sum(a in r for r in expected))], 20 * k,
                      stream(7, C.TAG_LAYOUT))
        assert goods.history_layout(200, k, 10, 7, co) == [sorted(r) for r in expected], k


def test_programm_ohne_verkleinerung_gibt_dieselbe_zahl():
    rng = SplitMix64(2)
    for _ in range(100):
        where = {a: sorted({rng.below(12) for _ in range(2)}) for a in range(16)}
        need = list(range(16))
        masks = cover.candidates(need, where)
        plain, proven = cover.solve_kernel(masks, (1 << 16) - 1, 5.0)
        assert proven and len(plain) == len(cover.exact(need, where).racks)


def test_regalwahl_mit_stueckzahlen_gleich_durchprobieren():
    rng = SplitMix64(3)
    for _ in range(300):
        offer = {r: {a: 1 + rng.below(3) for a in range(8) if rng.random() < 0.4} for r in range(7)}
        offer = {r: o for r, o in offer.items() if o}
        have = {}
        for o in offer.values():
            for a, u in o.items():
                have[a] = have.get(a, 0) + u
        need = {a: 1 + rng.below(min(u, 3)) for a, u in have.items() if rng.random() < 0.7}
        if not need:
            continue
        best = next(n for n in range(1, len(offer) + 1)
                    if any(not stock.check_multi(need, offer, p) for p in itertools.combinations(offer, n)))
        chosen, proven = stock.exact_multi(need, offer)
        assert proven and len(chosen) == best and not stock.check_multi(need, offer, chosen)
        assert len(stock.greedy_multi(need, offer)) >= best


def test_zufaellig_ein_platz_gegen_die_formel():
    """Erwartete Regalzahl für m verschiedene Artikel: R · (1 − C(N − C, m) / C(N, m))."""
    n, n_racks, m = 200, 10, 8
    cap = n // n_racks
    expected = n_racks * (1 - math.comb(n - cap, m) / math.comb(n, m))
    rng = SplitMix64(4)
    total = 0
    trials = 4000
    racks = goods.random_layout(n, 1, n_racks, seed=1)
    where = goods.index(racks)
    for _ in range(trials):
        need = set()
        while len(need) < m:
            need.add(rng.below(n))
        total += len({where[a][0] for a in need})
    assert abs(total / trials - expected) < 0.05


def test_jede_lage_ist_gueltig():
    demand = dm.Demand(0.8, 0.5, seed=5, n=200)
    co = goods.cooccurrence(dm.history(demand, 5, count=2000))
    for k in (1, 2, 4):
        for n_racks in (10 // k, 10, 10 * k):
            for kind in ("zufall", "verlauf", "bestseller"):
                if n_racks < k:                       # k Orte brauchen mindestens k Regale
                    continue
                racks = goods.build_layout(kind, 200, k, n_racks, 7, co)
                assert not goods.check_layout(racks, 200, k), (kind, k, n_racks)


def test_lagen_unterscheiden_sich():
    """Zweig-Test: jede Regel weicht von der anderen ab."""
    demand = dm.Demand(0.8, 0.5, seed=5, n=200)
    co = goods.cooccurrence(dm.history(demand, 5, count=2000))
    layouts = [goods.build_layout(kind, 200, 2, 10, 7, co) for kind in ("zufall", "bestseller", "verlauf")]
    assert layouts[0] != layouts[1] and layouts[1] != layouts[2] and layouts[0] != layouts[2]


def test_zipf_gegen_die_c_potenz():
    for s in (0.4, 0.8, 1.2):
        for i, w in enumerate(dm.zipf_weights(100, s)):
            assert math.isclose(w, (i + 1) ** -s, rel_tol=1e-12)


def test_bestellungen_haben_die_gewuenschte_form():
    demand = dm.Demand(0.8, 0.9, seed=2)
    orders = dm.batches(demand, 2, 5, 400)
    flat = [o for batch in orders for o in batch]
    assert all(len(set(o)) == len(o) and 1 <= len(o) <= 4 for o in flat)
    assert abs(ev.lines(orders) / 5 - 1.6) < 0.05                               # 60/25/10/5 %
    same = [sum(demand.family[a] == demand.family[o[0]] for a in o[1:]) / (len(o) - 1) for o in flat if len(o) > 1]
    assert sum(same) / len(same) > 0.8                                          # q = 0,9: fast immer dieselbe Familie


def test_stueckbilanz_und_feste_faecher():
    demand = dm.Demand(0.8, 0.5, seed=3, n=200)
    where = [[] for _ in range(200)]
    for r, rack in enumerate(goods.random_layout(200, 2, 10, seed=3)):
        for a in rack:
            where[a].append(r)
    rounds = dm.batches(demand, 3, 10, 30)
    run = stock.simulate_fixed(where, rounds, v=4, lead=2, warm=10, seed=3)
    assert run.visits > 0 and run.refills > 0 and 0 <= run.missing < 100 and run.unproven == 0
    for bundled in (True, False):
        free = stock.simulate_free(where, 10, 80, rounds, v=4, lead=2, warm=10, seed=3, bundled=bundled)
        assert free.visits > 0 and free.refills > 0 and free.waiting == 0 and 1 < free.places <= 10


def test_unmoegliche_lage_wird_abgelehnt():
    with pytest.raises(ValueError):
        goods.build_layout("zufall", 200, 4, 2, 7)
