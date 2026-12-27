"""Kennzahlen, Verdikte und die Vergleiche der App. Jedes Verdikt ist eine reine Funktion (Art, Text)."""

import math
from dataclasses import dataclass, replace
from functools import lru_cache

import slg_constants as C
import slg_cover as cover
import slg_demand as dm
import slg_goods as goods


@dataclass(frozen=True)
class Settings:
    b: int = C.DEFAULT_B
    k: int = C.DEFAULT_K
    lage: str = C.DEFAULT_LAYOUT
    s: float = C.DEFAULT_S
    q: float = C.DEFAULT_Q
    seed: int = C.DEFAULT_SEED


@dataclass(frozen=True)
class Run:
    """Eine Lage gegen eine Folge von Durchgängen."""
    counts: tuple         # Regale je Durchgang
    unproven: int
    positions: float      # bestellte Positionen je Durchgang

    @property
    def mean(self) -> float:
        return sum(self.counts) / len(self.counts)

    @property
    def per_visit(self) -> float:
        """Erfüllte Positionen je Regalfahrt."""
        return self.positions / self.mean if self.mean else 0.0


@dataclass(frozen=True)
class Pair:
    """Gepaarter Vergleich: dieselben Durchgänge, andere Lage."""
    base: float
    value: float
    se: float             # Standardfehler der mittleren Differenz

    @property
    def change(self) -> float:
        """Änderung gegenüber der Basis in Prozent (negativ = weniger Regalfahrten)."""
        return 100.0 * (self.value - self.base) / self.base if self.base else 0.0

    @property
    def reliable(self) -> bool:
        diff = abs(self.value - self.base)
        return diff >= 2 * self.se and diff >= C.MIN_REL * self.base and diff > 0


def batch_count(b: int) -> int:
    """Wie viele Durchgänge gemittelt werden: weniger bei vielen Bestellungen, weil die exakte Regalwahl dann länger rechnet."""
    return C.BATCHES[b]


def needs(rounds: list) -> list:
    """Je Durchgang die gebrauchten Artikel, sortiert."""
    return [sorted({a for order in orders for a in order}) for orders in rounds]


def lines(rounds: list) -> float:
    return sum(len(order) for orders in rounds for order in orders) / len(rounds)


def one_rack_per_article(rounds: list) -> Run:
    """Liegt jeder Artikel für sich im eigenen Regal, ist die Regalzahl die Zahl verschiedener Artikel."""
    return Run(tuple(len(need) for need in needs(rounds)), 0, lines(rounds))


def run_layout(racks: list, rounds: list, greedy: bool = False) -> Run:
    """Regalwahl je Durchgang; bei einem Platz je Artikel gibt es nichts zu wählen."""
    where = goods.index(racks)
    counts, unproven = [], 0
    single = all(len(r) == 1 for r in where.values())
    for need in needs(rounds):
        if single:
            counts.append(len({where[a][0] for a in need}))
            continue
        choice = cover.greedy(need, where) if greedy else cover.exact(need, where)
        if cover.check_cover(need, where, choice.racks):
            raise AssertionError("Regalwahl liefert nicht alle Artikel")
        unproven += 0 if (greedy or choice.proven) else 1
        counts.append(len(choice.racks))
    return Run(tuple(counts), unproven, lines(rounds))


def compare(base: Run, other: Run) -> Pair:
    n = len(base.counts)
    assert n == len(other.counts), "gepaarter Vergleich braucht dieselben Durchgänge"
    diffs = [o - b for o, b in zip(other.counts, base.counts)]
    mean = sum(diffs) / n
    var = sum((d - mean) ** 2 for d in diffs) / (n - 1) if n > 1 else 0.0
    return Pair(base.mean, other.mean, math.sqrt(var / n))


def control_shapes(k: int) -> dict:
    """Die vier Lager zu „Was wirkt da?“: (Regale, Plätze je Artikel). Fächer je Regal folgen aus Artikel · Plätze / Regale."""
    return {
        "basis": (C.N_RACKS, 1),
        "vielfalt": (C.N_RACKS // k, 1),      # nur mehr Verschiedenes je Regal
        "orte": (C.N_RACKS * k, k),           # nur mehrere Orte, Regalgröße wie in der Basis
        "beides": (C.N_RACKS, k),
    }


def load_counts(racks: list, rounds: list) -> list:
    """Bei einem Platz je Artikel: in wie vielen Durchgängen jedes Regal kommen muss."""
    where = goods.index(racks)
    visits = [0] * len(racks)
    for need in needs(rounds):
        for r in {where[a][0] for a in need}:
            visits[r] += 1
    return visits


def top_share(visits: list, top: int = C.TOP_RACKS) -> float:
    """Anteil aller Fahrten, der auf die `top` gefragtesten Regale fällt, in Prozent."""
    total = sum(visits)
    return 100.0 * sum(sorted(visits, reverse=True)[:top]) / total if total else 0.0


# ---------------------------------------------------------------- Die Vergleiche der App
@lru_cache(maxsize=16)
def demand_of(s: float, q: float, seed: int) -> dm.Demand:
    return dm.Demand(s, q, seed)


@lru_cache(maxsize=8)
def history_co(s: float, q: float, seed: int) -> dict:
    """Gemeinsame Bestellungen aus den früheren Bestellungen; das Ergebnis wird nicht verändert."""
    return goods.cooccurrence(dm.history(demand_of(s, q, seed), seed))


@lru_cache(maxsize=64)
def layout_of(kind: str, k: int, n_racks: int, s: float, q: float, seed: int) -> list:
    """Eine Lage; das Ergebnis wird nicht verändert."""
    co = history_co(s, q, seed) if kind == "verlauf" else None
    return goods.build_layout(kind, C.N_ARTICLES, k, n_racks, seed, co)


@lru_cache(maxsize=16)
def rounds_at(s: float, q: float, seed: int, b: int, count: int) -> list:
    """Durchgänge; das Ergebnis wird nicht verändert."""
    return dm.batches(demand_of(s, q, seed), seed, b, count)


def rounds_of(st_: Settings) -> list:
    """Die Durchgänge der Einstellung: für jede Lage dieselben."""
    return rounds_at(st_.s, st_.q, st_.seed, st_.b, batch_count(st_.b))


@lru_cache(maxsize=128)
def run_of(kind: str, k: int, n_racks: int, b: int, s: float, q: float, seed: int, greedy: bool = False) -> Run:
    """Eine Lage über die Durchgänge. Hauptanzeige, „Was wirkt da?“ und Einräumvergleich brauchen teils dieselbe."""
    return run_layout(layout_of(kind, k, n_racks, s, q, seed), rounds_at(s, q, seed, b, batch_count(b)), greedy)


@dataclass(frozen=True)
class Analysis:
    settings: Settings
    base_racks: list      # ein Platz je Artikel, zufällig
    racks: list           # gewählte Einstellung
    base: Run
    run: Run
    single: Run           # ein Regal je Artikel
    pair: Pair
    orders: list          # erster Durchgang (für das Bild)
    base_choice: tuple
    choice: tuple

    @property
    def same(self) -> bool:
        """Gewählt ist die Basis selbst."""
        return self.settings.k == 1 and self.settings.lage == "zufall"


def analyse(st_: Settings) -> Analysis:
    rounds = rounds_of(st_)
    base_racks = layout_of("zufall", 1, C.N_RACKS, st_.s, st_.q, st_.seed)
    racks = layout_of(st_.lage, st_.k, C.N_RACKS, st_.s, st_.q, st_.seed)
    base = run_of("zufall", 1, C.N_RACKS, st_.b, st_.s, st_.q, st_.seed)
    run = run_of(st_.lage, st_.k, C.N_RACKS, st_.b, st_.s, st_.q, st_.seed)
    need = needs(rounds[:1])[0]
    return Analysis(st_, base_racks, racks, base, run, one_rack_per_article(rounds), compare(base, run), rounds[0],
                    cover.exact(need, goods.index(base_racks)).racks, cover.exact(need, goods.index(racks)).racks)


@dataclass(frozen=True)
class Effects:
    runs: dict            # {Lager: Run}
    pairs: dict           # {Lager: Pair gegen die Basis}
    full: bool            # die Lage mit weniger Regalen stößt an ihre Grenze


def effects(st_: Settings) -> Effects:
    """„Was wirkt da?“: vier Lager, alle zufällig eingeräumt, dieselben Durchgänge."""
    shapes = control_shapes(st_.k)
    runs = {name: run_of("zufall", k, n_racks, st_.b, st_.s, st_.q, st_.seed) for name, (n_racks, k) in shapes.items()}
    pairs = {name: compare(runs["basis"], run) for name, run in runs.items() if name != "basis"}
    full = st_.k > 1 and runs["vielfalt"].mean >= C.FULL_SHARE * shapes["vielfalt"][0]
    return Effects(runs, pairs, full)


@dataclass(frozen=True)
class Layouts:
    runs: dict            # {Einräumart: Run}
    pairs: dict           # {Einräumart: Pair gegen zufällig}
    greedy: dict          # {Einräumart: Run mit gieriger Regalwahl}


def compare_layouts(st_: Settings) -> Layouts:
    """Die drei Einräumarten bei gleich vielen Plätzen und denselben Durchgängen."""
    runs = {kind: run_of(kind, st_.k, C.N_RACKS, st_.b, st_.s, st_.q, st_.seed) for kind in C.LAYOUTS}
    pairs = {kind: compare(runs["zufall"], run) for kind, run in runs.items() if kind != "zufall"}
    greedy = {kind: run_of(kind, st_.k, C.N_RACKS, st_.b, st_.s, st_.q, st_.seed, True) for kind in C.LAYOUTS}
    return Layouts(runs, pairs, greedy)


@dataclass(frozen=True)
class Loads:
    visits: dict          # {Einräumart: Durchgänge je Regal}
    shares: dict          # {Einräumart: Anteil der gefragtesten Regale in Prozent}
    rounds: int


def loads(st_: Settings) -> Loads:
    """Die Kehrseite: bei einem Platz je Artikel, ohne Regalwahl."""
    rounds = rounds_at(st_.s, st_.q, st_.seed, st_.b, C.LOAD_BATCHES)
    visits = {kind: load_counts(layout_of(kind, 1, C.N_RACKS, st_.s, st_.q, st_.seed), rounds) for kind in C.LAYOUTS}
    return Loads(visits, {kind: top_share(v) for kind, v in visits.items()}, C.LOAD_BATCHES)


def sweep_b(st_: Settings) -> list:
    """Regalfahrten über die Zahl wartender Bestellungen: Basis und gewählte Einstellung."""
    rows = []
    for b in C.B_VALUES:
        a = analyse(replace(st_, b=b))
        rows.append({"b": b, "basis": a.base.mean, "wahl": a.run.mean, "einzeln": a.single.mean})
    return rows


# ---------------------------------------------------------------- Verdikte
def num(x: float, digits: int = 1) -> str:
    """Zahl mit deutschem Komma."""
    return f"{x:.{digits}f}".replace(".", ",")


def verdict_main(pair: Pair) -> tuple:
    """Gewählte Einstellung gegen „ein Platz je Artikel, zufällig“."""
    numbers = f"{num(pair.value)} statt {num(pair.base)} Regalfahrten ({num(pair.change, 0)} %)"
    if not pair.reliable:
        return "info", (f"**Kein belastbarer Unterschied** zu einem Platz je Artikel, zufällig eingeräumt: {num(pair.value)} gegen "
                        f"{num(pair.base)} Regalfahrten.")
    if pair.value > pair.base:
        return "warning", f"Diese Einstellung braucht **mehr** Regalfahrten als ein Platz je Artikel, zufällig: {numbers}."
    if -pair.change >= 100 * C.CLEAR_SAVING:
        return "success", f"**Deutlich weniger** Regalfahrten als mit einem Platz je Artikel, zufällig: {numbers}."
    return "success", f"**Weniger** Regalfahrten als mit einem Platz je Artikel, zufällig: {numbers}."


def saving_text(pair: Pair) -> str:
    if not pair.reliable:
        return "nichts Belastbares"
    if pair.value > pair.base:
        return f"{num(pair.change, 0)} % mehr"
    return f"{num(-pair.change, 0)} % weniger"


def verdict_effects(k: int, variety: Pair, places: Pair, both: Pair, full: bool) -> tuple:
    """„Was wirkt da?“: die zwei Hebel einzeln und zusammen. `full`: die Lage mit weniger Regalen stößt an ihre Grenze."""
    if k == 1:
        return "info", "Mit einem Platz je Artikel gibt es nichts zu zerlegen. Wählen Sie 2 oder 4 Lagerplätze je Artikel."
    text = (f"Nur mehr Verschiedenes je Regal: **{saving_text(variety)}**. Nur mehrere Orte je Artikel: **{saving_text(places)}**. "
            f"Beides zusammen: **{saving_text(both)}**.")
    if not both.reliable:
        return "info", text
    if full:
        return "warning", text + " Bei so vielen Bestellungen kommt von den wenigen großen Regalen fast jedes: Ihr Wert ist dann nach oben begrenzt."
    return "success", text


def verdict_layouts(bestseller: Pair, history: Pair) -> tuple:
    """Die beiden Regeln gegen zufälliges Einräumen bei gleich vielen Plätzen."""
    text = (f"Gegenüber zufälligem Einräumen (gleich viele Plätze): Bestseller zusammen **{saving_text(bestseller)}**, "
            f"nach früheren Bestellungen **{saving_text(history)}**.")
    better = [p for p in (bestseller, history) if p.reliable and p.value < p.base]
    return ("success" if better else "info"), text


def verdict_load(random_share: float, chosen_share: float, name: str) -> tuple:
    """Kehrseite: Anteil der gefragtesten Regale."""
    text = (f"Auf die {C.TOP_RACKS} gefragtesten Regale entfallen bei „{name}“ **{num(chosen_share, 0)} %** aller Fahrten, "
            f"bei zufälligem Einräumen {num(random_share, 0)} %.")
    if chosen_share - random_share >= 3:
        return "warning", text + " Gefragte Regale werden öfter gebraucht; ob das am Platz zu Warten führt, ist hier nicht gerechnet."
    return "info", text
