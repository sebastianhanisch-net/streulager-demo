"""Knapper Bestand: Stückzahlen je Fach, Verbrauch und Nachschub. Wird von `tools/messen.py` benutzt; die App zeigt dessen Ergebnis.

Drei Arten, Nachschub einzuräumen:
* feste Fächer: die Ware kommt in dieselben Regale zurück,
* freie Fächer, gebündelt: es kommt stets das Regal, das die meisten wartenden Portionen aufnimmt,
* freie Fächer, zufällig: je Portion ein zufälliges Regal mit freiem Fach.
Bei freien Fächern kommt ein Artikel nie zweimal in dasselbe Regal."""

import math
from dataclasses import dataclass

import slg_constants as C
from slg_rng import stream


@dataclass(frozen=True)
class StockRun:
    visits: float        # Pickfahrten je Durchgang
    refills: float       # Nachfüllfahrten je Durchgang
    missing: float       # fehlende Teile in Prozent der bestellten
    unproven: int        # Durchgänge ohne Optimalitätsbeweis
    waiting: int         # Portionen, die am Ende keinen Platz haben (nur freies Einräumen)
    places: float        # Orte je Artikel im Mittel


# ---------------------------------------------------------------- Regalwahl mit Stückzahlen
def greedy_multi(need: dict, offer: dict) -> list:
    """need {Artikel: Stück}, offer {Regal: {Artikel: Stück}}. Immer das Regal mit den meisten noch fehlenden Stück."""
    open_, chosen, left = dict(need), [], set(offer)
    while open_:
        best, gain = None, 0
        for r in sorted(left):
            g = sum(min(u, open_[a]) for a, u in offer[r].items() if a in open_)
            if g > gain:
                best, gain = r, g
        chosen.append(best)
        left.remove(best)
        for a, u in offer[best].items():
            if a in open_:
                open_[a] -= u
                if open_[a] <= 0:
                    del open_[a]
    return chosen


def exact_multi(need: dict, offer: dict, time_limit: float = C.TIME_LIMIT) -> tuple:
    """Kleinste Regalzahl, die jede gebrauchte Stückzahl liefert: (Regale, bewiesen)."""
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import csr_matrix

    if not need:
        return [], True
    cand = sorted(offer)
    row = {a: i for i, a in enumerate(sorted(need))}
    rows, cols, vals = [], [], []
    for j, r in enumerate(cand):
        for a, u in offer[r].items():
            if a in row:
                rows.append(row[a])
                cols.append(j)
                vals.append(min(u, need[a]))
    matrix = csr_matrix((vals, (rows, cols)), shape=(len(row), len(cand)))
    res = milp(np.ones(len(cand)), constraints=LinearConstraint(matrix, lb=[need[a] for a in sorted(need)]),
               integrality=np.ones(len(cand)), bounds=Bounds(0, 1), options={"time_limit": time_limit, "mip_rel_gap": 0.0})
    if res.x is None:
        return greedy_multi(need, offer), False
    found = [cand[j] for j in range(len(cand)) if res.x[j] > 0.5]
    if res.status == 0:
        return found, True
    other = greedy_multi(need, offer)
    return (other if len(other) < len(found) else found), False


def check_multi(need: dict, offer: dict, chosen: list) -> list:
    """Unabhängige Prüfung: genügen die gewählten Regale für jede Stückzahl?"""
    return [f"Artikel {a + 1}: zu wenig" for a, d in need.items() if sum(offer[r].get(a, 0) for r in chosen) < d]


# ---------------------------------------------------------------- Verbrauch
def wanted_pieces(orders: list) -> dict:
    out: dict = {}
    for order in orders:
        for a in order:
            out[a] = out.get(a, 0) + 1
    return out


def take(units: dict, need: dict, chosen: set) -> None:
    """Aus den gewählten Regalen nehmen, je Artikel zuerst aus dem Fach mit dem kleinsten Rest. units[a] = {Regal: Stück}."""
    for a, d in need.items():
        for u, r in sorted((u, r) for r, u in units[a].items() if r in chosen and u > 0):
            t = min(d, u)
            d -= t
            units[a][r] -= t
            if d == 0:
                break
        assert d == 0, "gewählte Regale reichen nicht"


def offer_of(units: list, need: dict) -> dict:
    offer: dict = {}
    for a in need:
        for r, u in units[a].items():
            if u > 0:
                offer.setdefault(r, {})[a] = u
    return offer


def fill_start(where: list, v: int, rng) -> list:
    """Anfang: v Stück je Artikel gleich auf seine Fächer verteilt, dann angebrochen (zwischen Meldebestand und Soll)."""
    units = []
    for slots in where:
        k = len(slots)
        order = list(range(k))
        rng.shuffle(order)
        part = [v // k] * k
        for j in order[:v % k]:
            part[j] += 1
        units.append(dict(zip(slots, part)))
    return units


def use_up(units: list, v: int, rng) -> None:
    for row in units:
        gone = rng.below(v - v // 2)
        slots = list(row)
        rng.shuffle(slots)
        for r in slots:
            t = min(gone, row[r])
            row[r] -= t
            gone -= t


def pick_round(units: list, wanted: dict, exact_phase: bool) -> tuple:
    """Ein Durchgang: liefern, was da ist. Liefert (Zahl Regale, gebrauchte Artikel, gelieferte Stück, unbewiesen)."""
    need = {a: min(d, sum(units[a].values())) for a, d in wanted.items()}
    need = {a: d for a, d in need.items() if d > 0}
    offer = offer_of(units, need)
    if exact_phase:
        chosen, proven = exact_multi(need, offer)
    else:
        chosen, proven = greedy_multi(need, offer), True
    take(units, need, set(chosen))
    return len(chosen), need, sum(need.values()), 0 if proven else 1


# ---------------------------------------------------------------- Läufe
def simulate_fixed(where: list, demand_rounds: list, v: int, lead: int, warm: int, seed: int) -> StockRun:
    """Feste Fächer: Fällt der Bestand eines Artikels auf die Hälfte, kommt er nach `lead` Durchgängen in dieselben Fächer zurück."""
    rng = stream(seed, C.TAG_STOCK)
    units = fill_start(where, v, rng)
    full = [dict(row) for row in units]
    use_up(units, v, rng)
    due: dict = {}
    visits = refills = served = asked = unproven = 0
    for t, orders in enumerate(demand_rounds):
        wanted = wanted_pieces(orders)
        count, need, got, bad = pick_round(units, wanted, t >= warm)
        for a in need:
            if a not in due and sum(units[a].values()) <= v // 2:
                due[a] = t + lead
        racks: set = set()
        for a in [a for a, when in due.items() if when <= t]:
            for r, target in full[a].items():
                if units[a][r] < target:
                    racks.add(r)
                    units[a][r] = target
            del due[a]
        if t >= warm:
            visits += count
            refills += len(racks)
            served += got
            asked += sum(wanted.values())
            unproven += bad
    n = len(demand_rounds) - warm
    return StockRun(visits / n, refills / n, 100 * (1 - served / asked), unproven, 0, float(len(where[0])))


def stow(units: list, used: list, cap: int, waiting: list) -> tuple:
    """Am Einräumplatz immer das Regal holen, das die meisten wartenden Portionen aufnimmt. Liefert (Fahrten, was liegen bleibt)."""
    trips = 0
    while waiting:
        best, best_take = None, []
        for r in range(len(used)):
            free, picked, seen = cap - used[r], [], set()
            for i, (a, _) in enumerate(waiting):
                if len(picked) >= free:
                    break
                if a not in seen and r not in units[a]:
                    picked.append(i)
                    seen.add(a)
            if len(picked) > len(best_take):
                best, best_take = r, picked
        if best is None:
            break
        for i in best_take:
            a, q = waiting[i]
            units[a][best] = q
            used[best] += 1
        taken = set(best_take)
        waiting = [x for i, x in enumerate(waiting) if i not in taken]
        trips += 1
    return trips, waiting


def stow_random(units: list, used: list, cap: int, waiting: list, rng) -> tuple:
    """Je Portion ein zufälliges Regal mit freiem Fach. Liefert (Zahl verschiedener Regale, was liegen bleibt)."""
    racks: set = set()
    left = []
    for a, q in waiting:
        free = [r for r in range(len(used)) if used[r] < cap and r not in units[a]]
        if not free:
            left.append((a, q))
            continue
        r = free[rng.below(len(free))]
        units[a][r] = q
        used[r] += 1
        racks.add(r)
    return len(racks), left


def simulate_free(where: list, n_racks: int, cap: int, demand_rounds: list, v: int, lead: int, warm: int, seed: int,
                  bundled: bool = True) -> StockRun:
    """Freies Einräumen: Nachschub geht in Portionen zu höchstens ceil(v / k) Stück in beliebige freie Fächer; leere Fächer werden frei."""
    rng = stream(seed, C.TAG_STOCK)
    stow_rng = stream(seed, C.TAG_STOCK, 1)
    k = len(where[0])
    size = math.ceil(v / k)
    units = fill_start(where, v, rng)
    use_up(units, v, rng)
    used = [0] * n_racks
    for row in units:
        for r in [r for r, u in row.items() if u == 0]:
            del row[r]
        for r in row:
            used[r] += 1
    due: dict = {}
    waiting: list = []
    visits = refills = served = asked = unproven = places = 0
    for t, orders in enumerate(demand_rounds):
        wanted = wanted_pieces(orders)
        count, need, got, bad = pick_round(units, wanted, t >= warm)
        for a in need:
            for r in [r for r, u in units[a].items() if u == 0]:
                del units[a][r]
                used[r] -= 1
            if a not in due and sum(units[a].values()) <= v // 2:
                due[a] = t + lead
        for a in [a for a, when in due.items() if when <= t]:
            missing = v - sum(units[a].values()) - sum(q for b, q in waiting if b == a)
            while missing > 0:
                waiting.append((a, min(size, missing)))
                missing -= min(size, missing)
            del due[a]
        trips, waiting = stow(units, used, cap, waiting) if bundled else stow_random(units, used, cap, waiting, stow_rng)
        if t >= warm:
            visits += count
            refills += trips
            served += got
            asked += sum(wanted.values())
            unproven += bad
            places += sum(len(row) for row in units) / len(units)
    n = len(demand_rounds) - warm
    return StockRun(visits / n, refills / n, 100 * (1 - served / asked), unproven, len(waiting), places / n)
