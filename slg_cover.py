"""Regalwahl: die wenigsten Regale, die alle gebrauchten Artikel liefern (Mengenüberdeckung), gierig und exakt.

Exakt heißt: erst sichere Verkleinerungen (Zwangsregale, überflüssige Regale, mitgedeckte Artikel), dann auf dem Rest die kleinste Zahl:
bei kleinem Rest durch Verzweigen mit Schranke, sonst mit dem ganzzahligen Programm. Die Verkleinerungen ändern die kleinste Zahl nicht."""

from dataclasses import dataclass

import slg_constants as C


@dataclass(frozen=True)
class Choice:
    racks: tuple          # gewählte Regalnummern, aufsteigend
    proven: bool = True   # kleinste Zahl bewiesen


def candidates(need: list, where: dict) -> dict:
    """{Regal: Bitmuster der gebrauchten Artikel, die darin liegen}; Bit i steht für need[i]."""
    masks: dict = {}
    for i, a in enumerate(need):
        for r in where[a]:
            masks[r] = masks.get(r, 0) | (1 << i)
    return masks


def greedy(need: list, where: dict) -> Choice:
    """Immer das Regal mit den meisten noch fehlenden Artikeln; bei Gleichstand die kleinste Regalnummer."""
    masks = candidates(need, where)
    open_, chosen = (1 << len(need)) - 1, []
    while open_:
        r = max(sorted(masks), key=lambda x: (masks[x] & open_).bit_count())
        chosen.append(r)
        open_ &= ~masks[r]
    return Choice(tuple(sorted(chosen)), len(chosen) <= 1)


def forced_racks(masks: dict, open_: int) -> set:
    """Regale, die als einzige einen offenen Artikel führen und deshalb kommen müssen."""
    seen_once, seen_twice = 0, 0
    for m in masks.values():
        seen_twice |= seen_once & m & open_
        seen_once |= m & open_
    single = seen_once & ~seen_twice
    return {r for r, m in masks.items() if m & single}


def undominated(masks: dict, open_: int) -> dict:
    """Regale streichen, deren offene Artikel ganz in einem anderen Regal liegen (bei Gleichheit bleibt die kleinste Nummer)."""
    kept: list = []
    for r in sorted(masks, key=lambda x: (-(masks[x] & open_).bit_count(), x)):
        m = masks[r] & open_
        if m and not any(m & other == m for _, other in kept):
            kept.append((r, m))
    return dict(kept)


def implied_articles(masks: dict, open_: int) -> int:
    """Artikel, die automatisch mitgedeckt werden: Jedes Regal eines anderen offenen Artikels führt auch sie."""
    holders: dict = {}
    for r, m in masks.items():
        rest = m & open_
        while rest:
            bit = rest & -rest
            holders[bit] = holders.get(bit, 0) | (1 << r)
            rest ^= bit
    drop = 0
    items = sorted(holders.items(), key=lambda x: (x[1].bit_count(), x[0]))
    for i, (bit, set_i) in enumerate(items):
        if bit & drop:
            continue
        for other, set_j in items[i + 1:]:
            if not other & drop and set_i & set_j == set_i:
                drop |= other
    return drop


def reduce_problem(masks: dict, open_: int) -> tuple:
    """Verkleinern, bis sich nichts mehr ändert. Liefert (sicher gewählte Regale, restliche Regale, restliche Artikel)."""
    chosen: list = []
    while open_:
        before = (len(masks), open_, len(chosen))
        for r in sorted(forced_racks(masks, open_)):
            if masks[r] & open_:
                chosen.append(r)
                open_ &= ~masks[r]
        masks = undominated(masks, open_)
        open_ &= ~implied_articles(masks, open_)
        if (len(masks), open_, len(chosen)) == before:
            break
    return chosen, (masks if open_ else {}), open_


def holders_of(masks: dict, open_: int) -> dict:
    """{Artikelbit: Regale, die den offenen Artikel führen}."""
    holders: dict = {}
    for r, m in masks.items():
        rest = m & open_
        while rest:
            bit = rest & -rest
            holders.setdefault(bit, []).append(r)
            rest ^= bit
    return holders


def disjoint_count(open_: int, order: list, near: dict) -> int:
    """Untere Schranke: so viele offene Artikel, von denen keine zwei in einem gemeinsamen Regal liegen."""
    count = 0
    for bit in order:
        if open_ & bit:
            count += 1
            open_ &= ~near[bit]
    return count


def search_kernel(masks: dict, open_: int, node_limit: int = C.SEARCH_NODES):
    """Kleinste Überdeckung durch Verzweigen: ein Artikel mit den wenigsten Regalen, je eines davon; None, wenn die Knoten nicht reichen."""
    holders = holders_of(masks, open_)
    near = {bit: 0 for bit in holders}
    for bit, racks in holders.items():
        for r in racks:
            near[bit] |= masks[r]
    order = sorted(holders, key=lambda x: (len(holders[x]), x))
    best, rest = [], open_
    while rest:
        r = max(sorted(masks), key=lambda x: (masks[x] & rest).bit_count())
        best.append(r)
        rest &= ~masks[r]
    nodes = 0

    def branch(rest: int, chosen: list, banned: frozenset) -> bool:
        nonlocal best, nodes
        nodes += 1
        if nodes > node_limit:
            return False
        if not rest:
            if len(chosen) < len(best):
                best = list(chosen)
            return True
        if len(chosen) + disjoint_count(rest, order, near) >= len(best):
            return True
        pick = next(bit for bit in order if rest & bit)
        for r in sorted((r for r in holders[pick] if r not in banned), key=lambda x: (-(masks[x] & rest).bit_count(), x)):
            chosen.append(r)
            complete = branch(rest & ~masks[r], chosen, banned)
            chosen.pop()
            if not complete:
                return False
            banned = banned | {r}              # die Fälle mit r sind abgearbeitet
        return True

    return best if branch(open_, [], frozenset()) else None


def solve_kernel(masks: dict, open_: int, time_limit: float) -> tuple:
    """Ganzzahliges Programm für den Rest: (gewählte Regale oder None, bewiesen)."""
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import csr_matrix

    cand = sorted(masks)
    bits = [1 << i for i in range(open_.bit_length()) if open_ >> i & 1]
    rows, cols = [], []
    for i, bit in enumerate(bits):
        for j, r in enumerate(cand):
            if masks[r] & bit:
                rows.append(i)
                cols.append(j)
    matrix = csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(bits), len(cand)))
    res = milp(np.ones(len(cand)), constraints=LinearConstraint(matrix, lb=1), integrality=np.ones(len(cand)),
               bounds=Bounds(0, 1), options={"time_limit": time_limit, "mip_rel_gap": 0.0})
    if res.x is None:
        return None, False
    return [cand[j] for j in range(len(cand)) if res.x[j] > 0.5], res.status == 0


def exact(need: list, where: dict, time_limit: float = C.TIME_LIMIT) -> Choice:
    """Kleinste Regalzahl. Erreicht der Löser die Zeitgrenze, gilt die bessere der gefundenen und der gierigen Lösung als nicht bewiesen."""
    masks = candidates(need, where)
    chosen, rest, open_ = reduce_problem(masks, (1 << len(need)) - 1)
    if not open_:
        return Choice(tuple(sorted(chosen)), True)
    if open_.bit_count() <= C.SEARCH_ARTICLES:
        small = search_kernel(rest, open_)
        if small is not None:
            return Choice(tuple(sorted(chosen + small)), True)
    found, proven = solve_kernel(rest, open_, time_limit)
    if found is not None and proven:
        return Choice(tuple(sorted(chosen + found)), True)
    fallback = greedy(need, where).racks
    if found is None or len(fallback) < len(chosen) + len(found):
        return Choice(fallback, False)
    return Choice(tuple(sorted(chosen + found)), False)


def check_cover(need: list, where: dict, racks: tuple) -> list:
    """Unabhängige Prüfung: Liefern die gewählten Regale jeden gebrauchten Artikel?"""
    picked = set(racks)
    return [f"Artikel {a + 1} fehlt" for a in need if not picked.intersection(where[a])]


def positions_per_rack(orders: list, where: dict, racks: tuple) -> dict:
    """Wie viele bestellte Positionen jedes gewählte Regal erfüllt: {Regal: (Positionen, Artikel)}.

    Jeder Artikel wird genau einem Regal zugeschrieben; Regale mit mehr gebrauchten Artikeln zuerst."""
    lines: dict = {}
    for order in orders:
        for a in order:
            lines[a] = lines.get(a, 0) + 1
    content = {r: [a for a in sorted(lines) if r in where[a]] for r in racks}
    taken: set = set()
    out = {}
    for r in sorted(racks, key=lambda x: (-sum(lines[a] for a in content[x]), x)):
        mine = [a for a in content[r] if a not in taken]
        taken.update(mine)
        out[r] = (sum(lines[a] for a in mine), mine)
    return out
