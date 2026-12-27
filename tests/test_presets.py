"""Presets: Vollständigkeit, erlaubte Werte, Standard-Preset = Standardeinstellungen, erwartetes Urteil je Preset."""

import pytest

import slg_constants as C
import slg_evaluation as ev
import slg_presets as P

# Urteil der Kernanzeige je Preset (Art, Anfang des Textes)
EXPECTED = {
    "Standardfall": ("success", "**Deutlich weniger**"),
    "Ruhiger Vormittag": ("info", "**Kein belastbarer Unterschied**"),
    "Hochbetrieb": ("success", "**Deutlich weniger**"),
    "Bestseller zusammen": ("success", "**Weniger**"),
    "Alles gleich gefragt": ("info", "**Kein belastbarer Unterschied**"),
}


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP) == set(EXPECTED)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_allowed():
    for preset in C.PRESETS.values():
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            assert preset[key] in spec.choices if spec.choices else spec.lo <= preset[key] <= spec.hi


def test_default_preset_equals_the_default_settings():
    assert ev.Settings(**next(iter(C.PRESETS.values()))) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_shows_the_expected_verdict(name):
    a = ev.analyse(ev.Settings(**C.PRESETS[name]))
    kind, text = ev.verdict_main(a.pair)
    assert (kind, text.startswith(EXPECTED[name][1])) == (EXPECTED[name][0], True), text
    assert a.run.unproven == 0 and a.base.unproven == 0
