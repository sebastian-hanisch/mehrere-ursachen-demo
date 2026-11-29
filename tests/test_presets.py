"""Presets: vollständig, gültig, Standard-Preset = Standardeinstellungen, je Preset die erwartete Verdikt-Zeile, Permalink-Werte."""

import pytest

import mur_constants as C
import mur_evaluation as ev
import mur_models as M
import mur_presets as P


def settings_of(name):
    return P.preset_values(name)


def model_of(v):
    amounts = tuple(v[f"m{i + 1}"] for i in range(v["m_n"])) if v["model"] == "mengen" else ()
    return M.build(v["model"], amounts, v["m_t"] if v["model"] == "mengen" else 0, v["v_n"], v["v_yes"]), amounts


def test_every_preset_has_help_and_only_known_keys():
    assert list(C.PRESETS) == list(C.PRESET_HELP) and len(C.PRESETS) == 8
    for name, preset in C.PRESETS.items():
        assert set(preset) <= set(P.SETTING_SPECS), name
        assert C.PRESET_HELP[name]


def test_first_preset_is_the_default_and_all_presets_differ():
    assert C.PRESETS[next(iter(C.PRESETS))] == {}
    values = [tuple(sorted((k, str(v)) for k, v in settings_of(n).items())) for n in C.PRESETS]
    assert len(set(values)) == len(values)


def test_preset_values_are_valid():
    for name in C.PRESETS:
        for key, value in settings_of(name).items():
            spec = P.SETTING_SPECS[key]
            if spec.choices:
                assert value in spec.choices, (name, key)
            if spec.lo is not None:
                assert spec.lo <= value <= spec.hi, (name, key)
            if key.startswith("q_"):
                assert (value - C.Q_MIN) % C.Q_STEP == 0


def test_dependent_values_are_consistent():
    for name in C.PRESETS:
        v = settings_of(name)
        assert v["v_yes"] <= v["v_n"] and v["e2_i"] != v["e2_j"]
        count = M.number_of_causes(v["model"], v["m_n"], v["v_yes"])
        assert v["mark"] < count and v["e2_i"] < count and v["e2_j"] < count


EXPECTED_MAIN = {
    "A und (B oder C)": "Alle vier Maße ordnen gleich; verschieden sind die Beträge.",
    "50, 45 und 5 Einheiten": "Alle vier Maße ordnen gleich; verschieden sind die Beträge.",
    "Abstimmung 11:0": "Alle Maße sehen die Ursachen gleich; die Zahlen unterscheiden sich, weil die Fragen sich unterscheiden.",
    "Sechs Ursachen: Reihenfolge dreht sich": ("Der Verantwortungsgrad setzt D vor B (näher am Kippen), Shapley und Banzhaf setzen B vor D (gibt öfter den "
                                              "Ausschlag). Kein Maß ist falsch; sie beantworten verschiedene Fragen."),
}


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_main_verdict_per_preset_and_no_conflict_without_one(name):
    cm, amounts = model_of(settings_of(name))
    kind, text = ev.verdict_main(cm)
    assert text == EXPECTED_MAIN.get(name, EXPECTED_MAIN["A und (B oder C)"])
    assert (kind == "warning") == (name == "Sechs Ursachen: Reihenfolge dreht sich")


def test_experiment_3_and_4_verdicts_per_preset():
    expected3 = {
        "Steinwurf": "Mit Treffer-Variablen nach HP 2005: Suzy 1, Billy 0. Den Unterschied macht die Variable ‚Billy trifft‘.",
        "Zwei treffen zuerst": ("Mit Treffer-Variablen nach HP 2005: Der Grad setzt A und C (1) vor B (0), Shapley setzt B (2/3) vor A und C (je 1/6). "
                                "Eine Umkehr mit drei Ursachen."),
    }
    for name, text in expected3.items():
        v = settings_of(name)
        pre = ev.preemption(v["e3_story"], (v["e3_st"], v["e3_bt"]))
        assert ev.verdict_preemption(pre, v["e3_form"], v["e3_version"])[1] == text
    for name, start in {"Bevölkerung: B und C vorn": "Über alle Fälle liegen in beiden Maßen B und C vorn",
                        "Bevölkerung: die Maße widersprechen sich": "Die zwei Bevölkerungsmaße widersprechen sich",
                        "A und (B oder C)": "A liegt in beiden Bevölkerungsmaßen vorn"}.items():
        v = settings_of(name)
        view = ev.population(v["e4_model"], (v["q_a"], v["q_b"], v["q_c"]))
        assert ev.verdict_population(view)[1].startswith(start)


def test_sechs_preset_sets_the_pair_that_reverses():
    v = settings_of("Sechs Ursachen: Reihenfolge dreht sich")
    cm, _ = model_of(v)
    assert (cm.names[v["e2_i"]], cm.names[v["e2_j"]], cm.names[v["mark"]]) == ("B", "D", "D")
    assert "kreuzen sich. Umkehr" in ev.verdict_pair(cm, v["e2_i"], v["e2_j"])[1]


def test_preset_help_claims():
    assert ev.values(M.fixed_model("und_oder"))["butfor"] == [1, 0, 0]
    assert M.threshold_model((50, 45, 5), 51).table == M.fixed_model("und_oder").table
    assert ev.values(M.vote_model(11, 11))["grad"] == [ev.Fraction(1, 6)] * 11 and M.majority(11) == 6
    pre = ev.preemption("team")
    assert ev.verdict_preemption(pre, "fein", "2005")[0] == "warning"
    v = settings_of("Bevölkerung: B und C vorn")
    assert (v["q_a"], v["q_b"], v["q_c"]) == (10, 60, 60) and settings_of("Bevölkerung: die Maße widersprechen sich")["q_a"] == 25


def test_preset_targets_name_experiments_that_the_preset_changes():
    for name, experiment in C.PRESET_TARGET.items():
        prefix = "e3_" if experiment == 3 else ("q_",)
        assert all(key.startswith(prefix) for key in C.PRESETS[name]), name
    for name, preset in C.PRESETS.items():
        if name not in C.PRESET_TARGET:
            assert not any(key.startswith(("e3_", "q_", "e4_")) for key in preset)


@pytest.mark.parametrize("key, raw, expected", [
    ("model", "sechs", "sechs"), ("model", "quatsch", None), ("m_n", "99", 6), ("m_n", "x", None), ("m1", "-3", 1), ("m_t", "100000", 300),
    ("v_n", "8", 7), ("v_n", "100", 15), ("v_yes", "1", 2), ("e3_version", "1999", None), ("e3_st", "0", False), ("e3_st", "ja", None),
    ("q_a", "3", 5), ("q_a", "47", 45), ("q_a", "99", 95),
])
def test_permalink_values_are_clamped_and_snapped(key, raw, expected):
    assert P.parse_value(P.SETTING_SPECS[key], raw) == expected


def test_url_parameters_are_unique():
    params = [s.url_param for s in P.SETTING_SPECS.values()]
    assert len(set(params)) == len(params)
