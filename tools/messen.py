"""Messreihen für App und README. Schreibt `slg_messwerte.json`.

    python tools/messen.py            # alles (einige Minuten, mehrere Prozesse)
    python tools/messen.py befunde    # nur die Vergleiche ohne Bestandsgrenze
    python tools/messen.py bestand    # nur die Versuche mit knappem Bestand

Jede Zahl ist der Mittelwert über SEEDS; jeder Zufalls-Seed hat eigene Familien, eigene Lage, eigene Bestellungen und eigene Vergangenheit."""

import json
import math
import multiprocessing as mp
import os
import sys
import time
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import slg_constants as C  # noqa: E402
import slg_demand as dm  # noqa: E402
import slg_evaluation as ev  # noqa: E402
import slg_goods as goods  # noqa: E402
import slg_stock as stock  # noqa: E402

OUT = ROOT / "slg_messwerte.json"
SEEDS = (100, 101, 102, 103, 104)
BATCHES = 20                      # Durchgänge je Seed; bei einer wartenden Bestellung SINGLE_BATCHES
SINGLE_BATCHES = 400
STOCK_B, STOCK_WARM, STOCK_MEASURE, STOCK_LEAD = 20, 300, 100, 10
STOCK_V = (4, 12, 24, 48)


def rounds(seed: int, b: int, s: float, q: float) -> list:
    return dm.batches(ev.demand_of(s, q, seed), seed, b, SINGLE_BATCHES if b == 1 else BATCHES)


@lru_cache(maxsize=None)
def mean_racks(seed: int, b: int, k: int, n_racks: int, lage: str, s: float = C.DEFAULT_S, q: float = C.DEFAULT_Q,
               greedy: bool = False, learned_q: float | None = None) -> float:
    """Mittlere Regalzahl je Durchgang. `learned_q`: die Lage „verlauf“ lernt aus Bestellungen mit diesem q statt mit q."""
    if lage == "verlauf" and learned_q is not None:
        racks = ev.layout_of("verlauf", k, n_racks, s, learned_q, seed)   # gleiche Familien, nur die Vergangenheit anders
    else:
        racks = ev.layout_of(lage, k, n_racks, s, q, seed)
    return ev.run_layout(racks, rounds(seed, b, s, q), greedy=greedy).mean


def findings(seed: int) -> dict:
    """Alle Vergleiche ohne Bestandsgrenze für einen Zufalls-Seed: {Schlüssel: Zahl}."""
    out = {}
    for b in C.B_VALUES:
        for name, (n_racks, k) in (("basis", (100, 1)), ("vielfalt", (25, 1)), ("orte", (400, 4)), ("beides", (100, 4)), ("zwei", (100, 2))):
            out[f"lager|{name}|{b}"] = mean_racks(seed, b, k, n_racks, "zufall")
    for q in C.Q_VALUES:
        for k in C.K_VALUES:
            for b in (10, 20, 40):
                for lage in C.LAYOUTS:
                    out[f"lage|{lage}|{q}|{k}|{b}"] = mean_racks(seed, b, k, 100, lage, q=q)
    for k in C.K_VALUES:
        for lage in ("zufall", "bestseller"):
            out[f"gleich|{lage}|{k}|20"] = mean_racks(seed, 20, k, 100, lage, s=0.0, q=0.0)
    for b in (10, 20, 40):
        for lage in C.LAYOUTS:
            out[f"gierig|{lage}|4|{b}"] = mean_racks(seed, b, 4, 100, lage, greedy=True)
    out["ohne_zusammen|4|20"] = mean_racks(seed, 20, 4, 100, "verlauf", learned_q=0.0)
    loads = ev.loads(ev.Settings(b=20, k=1, seed=seed))
    for lage in C.LAYOUTS:
        out[f"last|anteil|{lage}"] = loads.shares[lage]
        out[f"last|spitze|{lage}"] = 100 * max(loads.visits[lage]) / loads.rounds
    return out


def stock_job(job: tuple) -> dict:
    """Ein Versuch mit knappem Bestand: (seed, v, k, art, luft). art: "fest", "buendel" oder "zufall"; luft: zusätzlicher freier Platz."""
    seed, v, k, art, slack = job
    demand = ev.demand_of(C.DEFAULT_S, C.DEFAULT_Q, seed)
    racks = goods.random_layout(C.N_ARTICLES, k, C.N_RACKS, seed)
    where = [[] for _ in range(C.N_ARTICLES)]
    for r, rack in enumerate(racks):
        for a in rack:
            where[a].append(r)
    demand_rounds = dm.batches(demand, seed, STOCK_B, STOCK_WARM + STOCK_MEASURE)
    if art == "fest":
        run = stock.simulate_fixed(where, demand_rounds, v, STOCK_LEAD, STOCK_WARM, seed)
    else:
        cap = math.ceil(C.N_ARTICLES * k // C.N_RACKS * (1 + slack))
        run = stock.simulate_free(where, C.N_RACKS, cap, demand_rounds, v, STOCK_LEAD, STOCK_WARM, seed, bundled=art == "buendel")
    return {"seed": seed, "v": v, "k": k, "art": art, "luft": slack, "orte": run.places, "pick": run.visits, "nach": run.refills, "fehlt": run.missing,
            "unbewiesen": run.unproven, "liegt": run.waiting}


def stock_jobs() -> list:
    """Alle Versuche; bei festen Fächern gibt es keinen freien Platz (luft 0)."""
    modes = (("fest", 0), ("buendel", 1), ("buendel", 2), ("zufall", 1), ("zufall", 2))
    return [(seed, v, k, art, slack) for art, slack in modes for v in STOCK_V for k in (1, 4) for seed in SEEDS]


def average(rows: list) -> dict:
    return {key: sum(r[key] for r in rows) / len(rows) for key in rows[0]}


def main(parts: list) -> None:
    data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    start = time.time()
    with mp.Pool(max(1, min(10, (os.cpu_count() or 2) - 2))) as pool:
        if "befunde" in parts:
            per_seed = pool.map(findings, SEEDS)
            data["befunde"] = {key: round(value, 4) for key, value in average(per_seed).items()}
            print(f"Befunde fertig nach {time.time() - start:.0f} s", flush=True)
        if "bestand" in parts:
            rows = pool.map(stock_job, stock_jobs(), chunksize=1)
            cells = {}
            for row in rows:
                cells.setdefault((row["art"], row["luft"], row["v"], row["k"]), []).append(row)
            data["bestand"] = [
                {"art": art, "luft": slack, "v": v, "k": k,
                 **{key: round(sum(r[key] for r in group) / len(group), 4) for key in ("pick", "nach", "fehlt", "orte")},
                 "unbewiesen": sum(r["unbewiesen"] for r in group), "liegt": sum(r["liegt"] for r in group)}
                for (art, slack, v, k), group in cells.items()]
            data["bestand_je_seed"] = [{key: (round(v, 4) if isinstance(v, float) else v) for key, v in r.items()} for r in rows]
            print(f"Bestand fertig nach {time.time() - start:.0f} s", flush=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1:] or ["befunde", "bestand"])
