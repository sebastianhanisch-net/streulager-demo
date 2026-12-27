"""Einräumen: welche Artikel in welchem Regal liegen. Ein Lager ist eine Liste von Regalen, jedes eine sortierte Liste von Artikeln.

Regeln, die für jede Lage gelten: jeder Artikel liegt in genau k Regalen, nie zweimal im selben, und jedes Regal ist voll."""

import heapq
import itertools
from bisect import bisect_left, insort

import slg_constants as C
from slg_rng import stream


def _repair(racks: list, leftovers: list, cap: int, rng) -> None:
    """Übrige Teile unterbringen, ohne einen Artikel doppelt in ein Regal zu legen: direkt oder durch Tausch mit einem anderen Regal."""
    for a in leftovers:
        free = [r for r in range(len(racks)) if len(racks[r]) < cap]
        direct = [r for r in free if a not in racks[r]]
        if direct:
            racks[direct[rng.below(len(direct))]].add(a)
            continue
        target = free[rng.below(len(free))]
        while True:
            r = rng.below(len(racks))
            if a in racks[r]:
                continue
            movable = sorted(b for b in racks[r] if b not in racks[target])
            if movable:
                b = movable[rng.below(len(movable))]
                racks[r].remove(b)
                racks[r].add(a)
                racks[target].add(b)
                break


def _fill_random(racks: list, items: list, cap: int, rng) -> None:
    """Teile zufällig auf die freien Fächer verteilen."""
    slots = [r for r in range(len(racks)) for _ in range(cap - len(racks[r]))]
    rng.shuffle(slots)
    left = []
    for a, r in zip(items, slots):
        if a in racks[r]:
            left.append(a)
        else:
            racks[r].add(a)
    _repair(racks, left, cap, rng)


def random_layout(n: int, k: int, n_racks: int, seed: int) -> list:
    """Jeder Teil jedes Artikels in ein zufälliges Regal."""
    cap = n * k // n_racks
    racks = [set() for _ in range(n_racks)]
    _fill_random(racks, [a for a in range(n) for _ in range(k)], cap, stream(seed, C.TAG_LAYOUT))
    return [sorted(r) for r in racks]


def bestseller_layout(n: int, k: int, n_racks: int, seed: int) -> list:
    """Der erste Teil jedes Artikels blockweise nach Beliebtheit (die beliebtesten zusammen), weitere Teile zufällig."""
    cap = n * k // n_racks
    block = n // n_racks
    racks = [set(range(r * block, (r + 1) * block)) for r in range(n_racks)]
    _fill_random(racks, [a for a in range(n) for _ in range(k - 1)], cap, stream(seed, C.TAG_LAYOUT))
    return [sorted(r) for r in racks]


def cooccurrence(orders: list) -> dict:
    """Wie oft je zwei Artikel in derselben Bestellung standen: {Artikel: {Partner: Anzahl}}."""
    co: dict = {}
    for order in orders:
        for a, b in itertools.combinations(order, 2):
            co.setdefault(a, {}).setdefault(b, 0)
            co.setdefault(b, {}).setdefault(a, 0)
            co[a][b] += 1
            co[b][a] += 1
    return co


def next_partner(heap: list, gain: dict, left: list, rack: set):
    """Der Artikel mit den meisten gemeinsamen Bestellungen zum Regalinhalt (Gleichstand: der beliebtere), sonst None.

    `heap` hält (-Anzahl, Artikel). Veraltete Einträge (Anzahl gewachsen, Artikel schon im Regal oder ohne Teil) fallen oben heraus."""
    while heap:
        minus, a = heap[0]
        if left[a] > 0 and a not in rack and gain[a] == -minus:
            return a
        heapq.heappop(heap)
    return None


def starter(by_left: list, rack: set):
    """Der Artikel mit den meisten noch offenen Teilen (Gleichstand: der beliebtere), sonst None.

    `by_left[c]`: die Artikel mit c offenen Teilen, aufsteigend."""
    for count in range(len(by_left) - 1, 0, -1):
        for a in by_left[count]:
            if a not in rack:
                return a
    return None


def take_one(by_left: list, left: list, a: int) -> None:
    """Ein Teil des Artikels ist eingeräumt."""
    group = by_left[left[a]]
    del group[bisect_left(group, a)]
    left[a] -= 1
    insort(by_left[left[a]], a)


def history_layout(n: int, k: int, n_racks: int, seed: int, co: dict) -> list:
    """Regal für Regal nach früheren Bestellungen.

    Anfang je Regal: `starter`. Danach immer `next_partner`; ein Paar zählt nur, solange es noch in keinem Regal zusammenliegt.
    Gibt es keinen Partner, wieder `starter`. Was nicht unterkommt, verteilt `_repair` per Tausch."""
    cap = n * k // n_racks
    left = [k] * n
    by_left = [[] for _ in range(k)] + [list(range(n))]
    held = [0] * n                                   # je Artikel: Bitmuster der Regale, in denen er schon liegt
    racks = []
    for r in range(n_racks):
        rack: set = set()
        gain: dict = {}
        heap: list = []
        while len(rack) < cap:
            best = next_partner(heap, gain, left, rack)
            if best is None:
                best = starter(by_left, rack)
                if best is None:
                    break
            for b, count in co.get(best, {}).items():
                if not held[best] & held[b]:         # das Paar liegt noch in keinem Regal zusammen
                    gain[b] = gain.get(b, 0) + count
                    heapq.heappush(heap, (-gain[b], b))
            held[best] |= 1 << r
            rack.add(best)
            take_one(by_left, left, best)
        racks.append(rack)
    _repair(racks, [a for a, count in enumerate(left) for _ in range(count)], cap, stream(seed, C.TAG_LAYOUT))
    return [sorted(r) for r in racks]


def build_layout(kind: str, n: int, k: int, n_racks: int, seed: int, co: dict | None = None) -> list:
    if k > n_racks or n * k % n_racks:
        raise ValueError(f"{k} Plätze je Artikel passen nicht zu {n_racks} Regalen")
    if kind == "zufall":
        return random_layout(n, k, n_racks, seed)
    if kind == "bestseller":
        return bestseller_layout(n, k, n_racks, seed)
    if kind == "verlauf":
        return history_layout(n, k, n_racks, seed, co or {})
    raise ValueError(kind)


def check_layout(racks: list, n: int, k: int) -> list:
    """Unabhängige Prüfung einer Lage; leere Liste, wenn alles stimmt."""
    errors = []
    cap = n * k // len(racks)
    count = [0] * n
    for i, rack in enumerate(racks):
        if len(rack) != cap:
            errors.append(f"Regal {i + 1} hat {len(rack)} statt {cap} Fächer belegt")
        if len(set(rack)) != len(rack):
            errors.append(f"Regal {i + 1} führt einen Artikel doppelt")
        for a in rack:
            count[a] += 1
    if count != [k] * n:
        errors.append(f"nicht jeder Artikel liegt in genau {k} Regalen")
    return errors


def index(racks: list) -> dict:
    """{Artikel: Regale, in denen er liegt}."""
    where: dict = {}
    for r, rack in enumerate(racks):
        for a in rack:
            where.setdefault(a, []).append(r)
    return where
