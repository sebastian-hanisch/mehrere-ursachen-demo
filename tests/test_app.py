"""AppTest: jedes Preset, jeder Regler an seinen Rändern, alle Auswahlen, abhängige Grenzen, ausgeblendete Regler, Permalink."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import mur_constants as C
import mur_evaluation as ev
import mur_models as M
import mur_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def fresh(query=None) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for key, value in (query or {}).items():
        at.query_params[key] = value
    at.run()
    ok(at)
    return at


def ok(at):
    assert not at.exception, [str(e) for e in at.exception]
    assert not at.error, [e.value for e in at.error]


def texts(at, *kinds):
    return [el.value for kind in kinds for el in getattr(at, kind)]


def verdicts(at):
    return texts(at, "success", "info", "warning")


def preset(at, name):
    at.sidebar.button(key=f"preset_{name}").click().run()
    ok(at)
    return at


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_every_preset_runs_and_shows_its_main_verdict(name):
    at = preset(fresh(), name)
    v = P.preset_values(name)
    amounts = tuple(v[f"m{i + 1}"] for i in range(v["m_n"])) if v["model"] == "mengen" else ()
    cm = M.build(v["model"], amounts, v["m_t"], v["v_n"], v["v_yes"])
    assert ev.verdict_main(cm)[1] in verdicts(at)
    pre = ev.preemption(v["e3_story"], (v["e3_st"], v["e3_bt"]))
    assert ev.verdict_preemption(pre, v["e3_form"], v["e3_version"])[1] in verdicts(at)
    view = ev.population(v["e4_model"], (v["q_a"], v["q_b"], v["q_c"]))
    assert ev.verdict_population(view)[1] in verdicts(at) and ev.verdict_sum(view)[1] in verdicts(at)


def test_every_non_preset_button_click_does_not_raise():
    labels = [b.label for b in fresh().button]
    for index in range(len(labels)):
        at = fresh()
        at.button[index].click().run()
        ok(at)


@pytest.mark.parametrize("model", list(M.MODEL_LABELS))
def test_every_model_and_every_marked_cause(model):
    at = fresh()
    at.selectbox(key="model").set_value(model).run()
    ok(at)
    count = len(at.selectbox(key="mark").options)
    for mark in sorted({0, count - 1, count // 2}):
        at.selectbox(key="mark").set_value(mark).run()
        ok(at)
    for i in range(count):
        at.selectbox(key="e2_i").set_value(i).run()
        ok(at)
        assert at.selectbox(key="e2_j").value != i


def test_threshold_and_amounts_at_their_edges():
    at = fresh()
    at.selectbox(key="model").set_value("mengen").run()
    for n in (C.N_AMOUNTS_MIN, C.N_AMOUNTS_MAX):
        at.slider(key="m_n").set_value(n).run()
        ok(at)
        for index in range(n):
            at.number_input(key=f"m{index + 1}").set_value(C.AMOUNT_MAX).run()
        for threshold in (C.THRESHOLD_MIN, C.THRESHOLD_MAX):
            at.number_input(key="m_t").set_value(threshold).run()
            ok(at)
    assert ev.NOTHING not in verdicts(at)      # sechsmal 50 ergibt genau 300
    at.number_input(key="m1").set_value(49).run()
    assert ev.NOTHING in verdicts(at)          # Schwelle 300 über der Summe 299
    for index in range(C.N_AMOUNTS_MAX):
        at.number_input(key=f"m{index + 1}").set_value(C.AMOUNT_MIN).run()
    at.number_input(key="m_t").set_value(1).run()
    ok(at)


def test_votes_at_their_edges_and_yes_is_clamped():
    at = fresh()
    at.selectbox(key="model").set_value("abstimmung").run()
    at.select_slider(key="v_n").set_value(15).run()
    at.slider(key="v_yes").set_value(15).run()
    ok(at)
    assert len(at.selectbox(key="mark").options) == 15
    at.selectbox(key="mark").set_value(14).run()
    at.select_slider(key="v_n").set_value(3).run()
    ok(at)
    assert at.slider(key="v_yes").value == 3 and at.slider(key="v_yes").max == 3 and at.selectbox(key="mark").value == 0
    at.slider(key="v_yes").set_value(2).run()
    ok(at)
    at.select_slider(key="v_n").set_value(15).run()
    ok(at)
    assert at.slider(key="v_yes").value == 2
    assert ev.NOTHING in verdicts(at)          # 2 von 15 Ja: abgelehnt


def test_switching_models_keeps_hidden_settings():
    at = fresh()
    at.selectbox(key="model").set_value("mengen").run()
    at.number_input(key="m1").set_value(7).run()
    at.number_input(key="m_t").set_value(9).run()
    at.selectbox(key="model").set_value("und").run()
    at.run()
    at.selectbox(key="model").set_value("mengen").run()
    ok(at)
    assert at.number_input(key="m1").value == 7 and at.number_input(key="m_t").value == 9


def test_story_switch_keeps_the_throwers():
    at = fresh()
    at.checkbox(key="e3_bt").set_value(False).run()
    at.radio(key="e3_story").set_value("team").run()
    ok(at)
    assert not [c for c in at.checkbox]
    at.run()
    at.radio(key="e3_story").set_value("zwei").run()
    assert at.checkbox(key="e3_bt").value is False


def test_pop_model_switch_keeps_q_c():
    at = fresh()
    at.slider(key="q_c").set_value(80).run()
    at.radio(key="e4_model").set_value("und").run()
    ok(at)
    assert "q_c" not in [s.key for s in at.slider]
    at.radio(key="e4_model").set_value("a_oder_bc").run()
    assert at.slider(key="q_c").value == 80


@pytest.mark.parametrize("story", ["zwei", "team"])
def test_experiment_3_every_form_version_and_throw(story):
    at = fresh()
    at.radio(key="e3_story").set_value(story).run()
    for form in ("grob", "fein"):
        for version in ("2001", "2005", "2015"):
            at.radio(key="e3_form").set_value(form).run()
            at.radio(key="e3_version").set_value(version).run()
            ok(at)
    if story == "zwei":
        for st_throw in (True, False):
            for bt_throw in (True, False):
                at.checkbox(key="e3_st").set_value(st_throw).run()
                at.checkbox(key="e3_bt").set_value(bt_throw).run()
                ok(at)


@pytest.mark.parametrize("model", list(ev.POPULATION_MODELS))
def test_experiment_4_at_the_frequency_edges(model):
    at = fresh()
    at.radio(key="e4_model").set_value(model).run()
    keys = ["q_a", "q_b"] + (["q_c"] if model == "a_oder_bc" else [])
    for edge in (C.Q_MIN, C.Q_MAX):
        for key in keys:
            at.slider(key=key).set_value(edge).run()
        ok(at)


def test_count_slider_edges():
    at = fresh()
    for n in (C.COUNT_N_MIN, C.COUNT_N_MAX):
        at.slider(key="e2_n").set_value(n).run()
        ok(at)
        assert ev.verdict_count(n, ev.load_counts())[1] in verdicts(at)


def test_permalink_is_applied_clamped_and_written_back():
    at = fresh({"m": "abstimmung", "vn": "9", "vy": "99", "x": "40", "qa": "3", "hp": "quatsch"})
    assert at.selectbox(key="model").value == "abstimmung"
    assert at.select_slider(key="v_n").value == 9 and at.slider(key="v_yes").value == 9
    assert at.selectbox(key="mark").value == 0 and at.slider(key="q_a").value == 5
    assert at.radio(key="e3_version").value == C.DEFAULT_VERSION
    assert at.query_params["m"] in ("abstimmung", ["abstimmung"])
    assert at.query_params["vy"] in ("9", ["9"])


def test_default_leaves_the_address_bar_empty():
    assert len(fresh().query_params) == 0


def test_permalink_for_hidden_widgets():
    at = fresh({"m": "mengen", "m1": "20", "mt": "10", "st": "0", "p": "und", "qc": "80"})
    assert at.number_input(key="m1").value == 20 and at.number_input(key="m_t").value == 10 and at.checkbox(key="e3_st").value is False
    at.radio(key="e4_model").set_value("a_oder_bc").run()
    assert at.slider(key="q_c").value == 80


def test_hint_for_presets_that_only_change_a_lower_experiment():
    at = preset(fresh(), "Steinwurf")
    assert any("stellt **Experiment 3** ein" in v for v in texts(at, "info"))
    at = preset(at, "Bevölkerung: B und C vorn")
    assert any("stellt **Experiment 4** ein" in v for v in texts(at, "info"))
    at = preset(at, "Abstimmung 11:0")
    assert not any("stellt **Experiment" in v for v in texts(at, "info"))


def test_every_page_text_of_line_and_limits_is_there():
    at = fresh()
    page = "\n".join(texts(at, "markdown", "caption", "latex"))
    assert "Was legt die Antwort fest: Daten, Mechanismus, Rechenregel oder Auswahl?" in page
    assert "ausgedachter Mechanismus, den wir vollständig kennen" in page
    assert "Keine Rechts-, Haftungs- oder Moralaussage" in page or "keine Rechts-, Haftungs- oder Moralaussage" in page
