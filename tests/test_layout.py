"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben, PDF unter Experiment 1.

Die Regler stehen in der Seitenleiste (Experiment 1) und bei ihren Experimenten. Der Test stellt sicher, dass JEDER Regler der Seite in SETTING_SPECS steht:
sonst bliebe ein Preset trotz Änderung markiert."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import mur_constants as C
import mur_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} ist nicht auf der Seite")


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_kein_zufallsknopf():
    at = _app()
    assert not [b for b in at.button if "🎲" in b.label]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value == "🧩 Mehrere Ursachen: Kippt es, wie nah, wie viel?"


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    typen = _typen(_app())
    assert [name for name, typ in typen.items() if typ == "primary"] == [next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es_im_naechsten_lauf(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    at.run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]


def test_preset_setzt_auch_alle_anderen_einstellungen_zurueck():
    at = _app()
    at.selectbox(key="model").set_value("sechs").run()
    at.radio(key="e4_model").set_value("und").run()
    at.sidebar.button(key="preset_Steinwurf").click().run()
    assert at.selectbox(key="model").value == C.DEFAULT_MODEL and at.radio(key="e4_model").value == C.DEFAULT_POP_MODEL
    assert _typen(at)["Steinwurf"] == "primary"


def test_jeder_regler_der_seite_steht_in_setting_specs():
    for name in C.PRESETS:
        at = _app()
        at.sidebar.button(key=f"preset_{name}").click().run()
        schluessel = {w.key for art in REGLER_ARTEN for w in getattr(at, art) if w.key}
        fehlt = schluessel - set(P.SETTING_SPECS)
        assert not fehlt, f"Regler {sorted(fehlt)} fehlen in SETTING_SPECS"


# Preset, unter dem der Regler sichtbar ist, und ein Wert, der vom Preset abweicht
CHANGES = {
    "model": ("A und (B oder C)", "oder"),
    "m_n": ("50, 45 und 5 Einheiten", 4),
    "m1": ("50, 45 und 5 Einheiten", 10),
    "m2": ("50, 45 und 5 Einheiten", 10),
    "m3": ("50, 45 und 5 Einheiten", 10),
    "m_t": ("50, 45 und 5 Einheiten", 60),
    "v_n": ("Abstimmung 11:0", 13),
    "v_yes": ("Abstimmung 11:0", 6),
    "mark": ("A und (B oder C)", 2),
    "e2_i": ("A und (B oder C)", 2),
    "e2_j": ("A und (B oder C)", 2),
    "e2_n": ("A und (B oder C)", 3),
    "e3_story": ("A und (B oder C)", "team"),
    "e3_form": ("A und (B oder C)", "fein"),
    "e3_version": ("A und (B oder C)", "2001"),
    "e3_st": ("A und (B oder C)", False),
    "e3_bt": ("A und (B oder C)", False),
    "e4_model": ("A und (B oder C)", "oder"),
    "q_a": ("A und (B oder C)", 30),
    "q_b": ("A und (B oder C)", 30),
    "q_c": ("A und (B oder C)", 30),
}


@pytest.mark.parametrize("state_key", list(CHANGES))
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(state_key):
    preset, value = CHANGES[state_key]
    at = _app()
    at.sidebar.button(key=f"preset_{preset}").click().run()
    _regler(at, state_key).set_value(value).run()
    assert not at.exception, [str(e) for e in at.exception]
    assert "primary" not in _typen(at).values()
    at.sidebar.button(key=f"preset_{preset}").click().run()
    assert _typen(at)[preset] == "primary"


def test_alle_sichtbaren_regler_sind_abgedeckt():
    """m4 bis m6 erscheinen nur bei mehr Ursachen; sie werden hier mit sichtbar gemacht und geprüft."""
    assert set(CHANGES) | {"m4", "m5", "m6"} == set(P.SETTING_SPECS)
    at = _app()
    at.sidebar.button(key="preset_50, 45 und 5 Einheiten").click().run()
    at.slider(key="m_n").set_value(6).run()
    for key in ("m4", "m5", "m6"):
        at.number_input(key=key).set_value(20).run()
        assert "primary" not in _typen(at).values()


def test_pdf_download_steht_unter_experiment_1():
    at = _app()
    buttons = at.get("download_button")
    assert len(buttons) == 1 and buttons[0].proto.label.startswith("📥 PDF-Bericht zu Experiment 1")
    order = [getattr(el, "type", "") + ":" + str(getattr(el, "value", "")) for el in at.main]
    text = "\n".join(order)
    assert text.index("Experiment 1: Vier Fragen") < text.index("download_button") < text.index("❓ Kernfragen")


def test_reihenfolge_der_abschnitte():
    at = _app()
    headings = [m.value for m in at.markdown if m.value.startswith("## ")]
    assert headings == ["## 🎯 Experiment 1: Vier Fragen an dieselbe Tabelle", "## ❓ Kernfragen"]
    assert [s.value for s in at.subheader] == ["🔬 Experiment 2: Wann dürfen sich die Maße widersprechen?",
                                               "🔬 Experiment 3: Welche Variablen stehen im Modell?",
                                               "🔬 Experiment 4: Dieser Fall oder alle Fälle?", "🚧 Wo die Annahmen enden"]
    assert [e.label for e in at.expander][-1] == "📐 Mathematische Formulierung"
    assert at.expander[0].label == "So funktioniert die Kipptabelle" and at.expander[0].proto.expanded
