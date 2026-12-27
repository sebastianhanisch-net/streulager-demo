"""Nachfrage: Beliebtheit (Zipf), Familien und Bestellungen. Artikel 0 ist der beliebteste."""

import bisect
import decimal
import itertools
from functools import lru_cache

import numpy as np

import slg_constants as C
from slg_rng import MASK, stream

_CTX = decimal.Context(prec=30)


class Floats:
    """Dieselbe Folge wie `SplitMix64.random()`, aber blockweise mit NumPy erzeugt (viel schneller bei vielen Bestellungen)."""

    def __init__(self, rng, block: int = 4096):
        self.random = self._values(rng.state, block).__next__

    @staticmethod
    def _values(state: int, block: int):
        gamma = 0x9E3779B97F4A7C15
        steps = np.arange(1, block + 1, dtype=np.uint64) * np.uint64(gamma)          # Überlauf wie in SplitMix64: modulo 2^64
        while True:
            z = steps + np.uint64(state)
            z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
            z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
            z ^= z >> np.uint64(31)
            yield from ((z >> np.uint64(11)).astype(np.float64) * 2.0 ** -53).tolist()
            state = (state + block * gamma) & MASK


@lru_cache(maxsize=8)
def zipf_weights(n: int, s: float) -> tuple:
    """Gewicht (i + 1)^-s je Artikel. Mit `decimal` gerechnet: die C-Potenz weicht zwischen Plattformen in der letzten Stelle ab."""
    if s == 0:
        return (1.0,) * n
    exp = -decimal.Decimal(str(s))
    values = [decimal.Decimal(0), decimal.Decimal(1)]
    smallest = [0] * (n + 1)                     # kleinster Primteiler; 0 = selbst prim
    for i in range(2, n + 1):
        if smallest[i]:                          # zusammengesetzt: (a·b)^-s = a^-s · b^-s, ohne neue Potenz
            values.append(_CTX.multiply(values[smallest[i]], values[i // smallest[i]]))
        else:
            values.append(_CTX.power(decimal.Decimal(i), exp))
            for multiple in range(i * i, n + 1, i):
                smallest[multiple] = smallest[multiple] or i
    return tuple(float(v) for v in values[1:])


class Demand:
    """Beliebtheit und Familien eines Lagers. Die Familien sind zufällig zusammengesetzt, unabhängig von der Beliebtheit."""

    def __init__(self, s: float, q: float, seed: int, n: int = C.N_ARTICLES):
        self.n, self.q = n, q
        self.weights = zipf_weights(n, s)
        self.cum = list(itertools.accumulate(self.weights))
        perm = list(range(n))
        stream(seed, C.TAG_FAMILIES).shuffle(perm)
        self.members = [perm[i:i + C.FAMILY] for i in range(0, n, C.FAMILY)]
        self.family = [0] * n
        for f, members in enumerate(self.members):
            for a in members:
                self.family[a] = f

    def draw(self, rng) -> int:
        """Ein Artikel nach Beliebtheit."""
        return min(bisect.bisect_right(self.cum, rng.random() * self.cum[-1]), self.n - 1)

    def from_family(self, rest: list, rng) -> int:
        """Ein Artikel aus `rest`, nach Beliebtheit gewichtet."""
        x = rng.random() * sum(self.weights[a] for a in rest)
        for a in rest:
            x -= self.weights[a]
            if x <= 0:
                return a
        return rest[-1]

    def order(self, rng) -> list:
        """Eine Bestellung: 1 bis 4 verschiedene Artikel. Jede weitere Position kommt mit Wahrscheinlichkeit q aus der Familie der ersten."""
        u = rng.random()
        size = next(i + 1 for i, c in enumerate(C.LINE_CUM) if u < c)
        first = self.draw(rng)
        out = [first]
        while len(out) < size:
            rest = [a for a in self.members[self.family[first]] if a not in out]
            if rest and rng.random() < self.q:
                out.append(self.from_family(rest, rng))
            else:
                a = self.draw(rng)
                if a not in out:
                    out.append(a)
        return out

    def orders(self, count: int, rng) -> list:
        return [self.order(rng) for _ in range(count)]


def batches(demand: Demand, seed: int, b: int, count: int) -> list:
    """`count` Durchgänge zu je b gleichzeitig wartenden Bestellungen. Derselbe Seed gibt dieselben Bestellungen (gepaarte Vergleiche)."""
    rng = Floats(stream(seed, C.TAG_ORDERS, b))
    return [demand.orders(b, rng) for _ in range(count)]


def history(demand: Demand, seed: int, count: int = C.HISTORY) -> list:
    """Frühere Bestellungen aus einem eigenen Strom, getrennt von den geprüften."""
    return demand.orders(count, Floats(stream(seed, C.TAG_HISTORY)))
