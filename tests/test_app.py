"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import slg_presets as P

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


@pytest.mark.parametrize("state_key", list(P.SETTING_SPECS))
def test_every_control_at_every_choice_does_not_raise(state_key):
    spec = P.SETTING_SPECS[state_key]
    for value in spec.choices or (spec.lo, spec.hi):
        at = AppTest.from_file(APP_PATH)
        at.session_state[state_key] = value
        at.run(timeout=TIMEOUT)
        assert not at.exception, (state_key, value, [str(e) for e in at.exception])


def test_buttons_below_the_headline_show_their_results():
    at = _fresh_app()
    for key in ("pdf_make", "sweep_start", "grid_start", "exact_start"):
        at.button(key=key).click().run(timeout=TIMEOUT)
        assert not at.exception, (key, [str(e) for e in at.exception])
    assert at.get("download_button") and len(at.table) == 3 and [m.label for m in at.metric][-3:] == ["verschiedene Artikel", "Regale exakt", "Regale gierig"]
    assert any("Bewiesen" in s.value for s in at.success)
