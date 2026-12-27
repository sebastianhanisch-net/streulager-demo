"""Die gemessenen Werte aus `tools/messen.py` (slg_messwerte.json) und die Tabelle zum knappen Bestand."""

import json
from functools import lru_cache
from pathlib import Path

import slg_constants as C

PATH = Path(__file__).resolve().parent / "slg_messwerte.json"


@lru_cache(maxsize=1)
def load() -> dict:
    return json.loads(PATH.read_text(encoding="utf-8"))


def change(value: float, base: float) -> float:
    """Änderung in Prozent der Basis (negativ = weniger)."""
    return 100.0 * (value - base) / base


def stock_rows(data: dict) -> list:
    """Je Bestand: vier Plätze gegen einen. Feste Fächer (Pickfahrten, Summe mit Nachfüllen) und freie Fächer (Summe),
    gebündelt oder zufällig eingeräumt, mit einfach (1) oder doppelt (2) so viel freiem Platz wie belegtem."""
    cell = {(r["art"], r["luft"], r["v"], r["k"]): r for r in data["bestand"]}
    rows = []
    for v in sorted({r["v"] for r in data["bestand"]}):
        one, four = cell[("fest", 0, v, 1)], cell[("fest", 0, v, 4)]
        row = {"v": v, "fehlt": (one["fehlt"] + four["fehlt"]) / 2, "pick": change(four["pick"], one["pick"]),
               "summe": change(four["pick"] + four["nach"], one["pick"] + one["nach"])}
        for art in ("buendel", "zufall"):
            for slack in (1, 2):
                a, b = cell[(art, slack, v, 1)], cell[(art, slack, v, 4)]
                row[f"{art}{slack}"] = change(b["pick"] + b["nach"], a["pick"] + a["nach"])
        rows.append(row)
    return rows


def places_range(data: dict) -> tuple:
    """Orte je Artikel bei freien, gebündelt gefüllten Fächern und „1 Platz“: kleinster und größter Mittelwert."""
    values = [r["orte"] for r in data["bestand"] if r["art"] == "buendel" and r["k"] == 1]
    return min(values), max(values)


def free_text(rows: list, data: dict, num) -> str:
    """Die zwei Sätze zu freien Fächern, aus den gemessenen Zeilen; `num(x, stellen)` schreibt Zahlen mit Komma."""
    bundled = [r[key] for r in rows for key in ("buendel1", "buendel2")]
    random_ = [r[key] for r in rows for key in ("zufall1", "zufall2")]
    low, high = places_range(data)
    text = ("Kommt beim Nachschub in freie Fächer stets das Regal, das die meisten wartenden Portionen aufnimmt, ")
    if max(bundled) < 0:
        text += f"ist die Summe aus Pick- und Nachfüllfahrten mit 4 Plätzen {num(-max(bundled), 0)} bis {num(-min(bundled), 0)} % kleiner als mit 1. "
    else:
        text += "ist die Summe mit 4 Plätzen nicht in jedem gemessenen Fall kleiner als mit 1. "
    worse = [str(r["v"]) for r in rows if max(r["zufall1"], r["zufall2"]) > 0]
    if worse:
        text += (f"Mit einem **zufällig** gewählten Regal je Portion gilt das nicht überall: Die Änderung reicht dann von "
                 f"{num(min(random_), 0)} bis +{num(max(random_), 0)} %, mehr Fahrten sind es bei {' und '.join(worse)} Stück je Artikel. ")
    else:
        text += f"Mit einem zufällig gewählten Regal je Portion sind es {num(-max(random_), 0)} bis {num(-min(random_), 0)} %. "
    text += (f"Beides braucht doppelt bis dreimal so viele Fächer. Beim gebündelten Einräumen liegt auch „1 Platz“ im Mittel an {num(low)} bis "
             f"{num(high)} Orten, weil Restmengen liegen bleiben.")
    return text


def verdict_stock(rows: list) -> tuple:
    """Der Satz zum knappen Bestand; er richtet sich nach den gemessenen Zeilen."""
    pick_stays = all(r["pick"] <= -100 * C.MIN_REL for r in rows)
    lost = [r for r in rows if r["summe"] >= -100 * C.MIN_REL]
    if pick_stays and lost:
        return "warning", ("Die Ersparnis beim Picken bleibt. Wer in feste Fächer nachfüllt, kann sie bei kleinem Bestand beim Einräumen wieder "
                           "verlieren.")
    if pick_stays:
        return "success", "Die Ersparnis beim Picken bleibt, auch wenn das Nachfüllen mitzählt."
    return "warning", "Bei knappem Bestand bleibt die Ersparnis beim Picken nicht in jedem Fall."
