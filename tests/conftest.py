"""Gemeinsame Fixtures: die Mini-Lager, an denen jede Regel von Hand geprüft wird. Artikel A..F sind 0..5."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

A, B, C_, D, E, F = range(6)


@pytest.fixture
def one_place():
    """Drei Regale, ein Platz je Artikel: {A B} {C D} {E F}."""
    return [[A, B], [C_, D], [E, F]]


@pytest.fixture
def two_places():
    """Drei Regale mit doppelt so vielen, halb so großen Fächern: {A B C E} {A C D F} {B D E F}."""
    return [[A, B, C_, E], [A, C_, D, F], [B, D, E, F]]


@pytest.fixture
def trap():
    """Gierig nimmt das größte Regal zuerst und braucht drei statt zwei: {A B C D} {A B E} {C D F}."""
    return [[A, B, C_, D], [A, B, E], [C_, D, F]]
