"""Permalink (Begrenzen und Einrasten), Presets (Schnellstart in der Seitenleiste, aktives Preset hervorgehoben) und ausblendbare Regler (KEPT).

KEPT-Muster für Regler, die je nach Auswahl ausgeblendet sind: Ihr Wert wird nur in KEPT abgelegt; vor dem Zeichnen setzt `seed_widget` den Regler daraus,
nach dem Zeichnen sichert `keep_widget` ihn zurück. Kein Lauf schreibt den Zustand eines Reglers, den er nicht zeichnet."""

from dataclasses import dataclass

import streamlit as st

import mur_causality as CA
import mur_constants as C
import mur_evaluation as ev
import mur_models as M


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: int | None = None
    hi: int | None = None
    choices: tuple = ()


def _bool(value) -> bool:
    if isinstance(value, str):
        if value not in ("0", "1"):
            raise ValueError(value)
        return value == "1"
    return bool(value)


SETTING_SPECS = {
    "model": SettingSpec("m", str, C.DEFAULT_MODEL, choices=tuple(M.MODEL_LABELS)),
    "m_n": SettingSpec("mn", int, C.DEFAULT_N_AMOUNTS, C.N_AMOUNTS_MIN, C.N_AMOUNTS_MAX),
    **{f"m{i + 1}": SettingSpec(f"m{i + 1}", int, C.DEFAULT_AMOUNTS[i], C.AMOUNT_MIN, C.AMOUNT_MAX) for i in range(C.N_AMOUNTS_MAX)},
    "m_t": SettingSpec("mt", int, C.DEFAULT_THRESHOLD, C.THRESHOLD_MIN, C.THRESHOLD_MAX),
    "v_n": SettingSpec("vn", int, C.DEFAULT_VOTE_TOTAL, C.VOTE_TOTALS[0], C.VOTE_TOTALS[-1], choices=C.VOTE_TOTALS),
    "v_yes": SettingSpec("vy", int, C.DEFAULT_YES, C.YES_MIN, C.VOTE_TOTALS[-1]),
    "mark": SettingSpec("x", int, 0, 0, C.CAUSE_INDEX_MAX),
    "e2_i": SettingSpec("i", int, 0, 0, C.CAUSE_INDEX_MAX),
    "e2_j": SettingSpec("j", int, 1, 0, C.CAUSE_INDEX_MAX),
    "e2_n": SettingSpec("zn", int, C.DEFAULT_COUNT_N, C.COUNT_N_MIN, C.COUNT_N_MAX),
    "e3_story": SettingSpec("g", str, C.DEFAULT_STORY, choices=tuple(CA.STORY_LABELS)),
    "e3_form": SettingSpec("f", str, C.DEFAULT_FORM, choices=tuple(CA.FORM_LABELS)),
    "e3_version": SettingSpec("hp", str, C.DEFAULT_VERSION, choices=CA.VERSIONS),
    "e3_st": SettingSpec("st", _bool, True),
    "e3_bt": SettingSpec("bt", _bool, True),
    "e4_model": SettingSpec("p", str, C.DEFAULT_POP_MODEL, choices=tuple(ev.POPULATION_MODELS)),
    "q_a": SettingSpec("qa", int, C.DEFAULT_Q[0], C.Q_MIN, C.Q_MAX),
    "q_b": SettingSpec("qb", int, C.DEFAULT_Q[1], C.Q_MIN, C.Q_MAX),
    "q_c": SettingSpec("qc", int, C.DEFAULT_Q[2], C.Q_MIN, C.Q_MAX),
}
HIDEABLE = ("m_n", "m1", "m2", "m3", "m4", "m5", "m6", "m_t", "v_n", "v_yes", "e3_st", "e3_bt", "q_c")
KEPT = {key: f"_kept_{key}" for key in HIDEABLE}


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def current(state_key):
    """Aktueller Wert eines Reglers, auch wenn er gerade ausgeblendet ist."""
    spec = SETTING_SPECS[state_key]
    if state_key in st.session_state:
        return st.session_state[state_key]
    if state_key in KEPT and KEPT[state_key] in st.session_state:
        return st.session_state[KEPT[state_key]]
    return spec.default


def _store(state_key, value):
    """Wert setzen, ohne den Zustand eines ausgeblendeten Reglers zu schreiben."""
    if state_key in KEPT:
        st.session_state[KEPT[state_key]] = value
        st.session_state.pop(state_key, None)
    else:
        st.session_state[state_key] = value


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in KEPT and state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def seed_widget(state_key):
    """Unmittelbar vor dem Zeichnen eines ausblendbaren Reglers."""
    if state_key not in st.session_state:
        st.session_state[state_key] = current(state_key)


def keep_widget(state_key):
    """Nach dem Zeichnen: Wert für die Zeit sichern, in der der Regler ausgeblendet ist."""
    st.session_state[KEPT[state_key]] = st.session_state[state_key]


def parse_value(spec: SettingSpec, raw):
    """Wert aus der Adresszeile: umwandeln, auf die Grenzen begrenzen, auf erlaubte Auswahlen einrasten; None heißt: ignorieren."""
    try:
        value = spec.caster(raw)
    except (ValueError, TypeError):
        return None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    if spec.choices:
        if spec.caster is str:
            return value if value in spec.choices else None
        return min(spec.choices, key=lambda c: (abs(c - value), c))
    if spec.url_param in ("qa", "qb", "qc"):
        value = C.Q_MIN + C.Q_STEP * round((value - C.Q_MIN) / C.Q_STEP)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = parse_value(spec, qp[spec.url_param])
            if value is not None:
                _store(state_key, value)
    st.session_state["permalink_loaded"] = True


def url_text(value) -> str:
    return ("1" if value else "0") if isinstance(value, bool) else str(value)


def sync_query_params():
    """Die Adresszeile nennt jede Einstellung, die vom Standard abweicht."""
    try:
        wanted = {spec.url_param: url_text(current(key)) for key, spec in SETTING_SPECS.items() if current(key) != spec.default}
        st.query_params.from_dict(wanted)
    except Exception:
        pass


def preset_values(name) -> dict:
    preset = C.PRESETS[name]
    return {key: preset.get(key, spec.default) for key, spec in SETTING_SPECS.items()}


def apply_preset(name):
    """Setzt JEDE Einstellung: die genannten auf den Preset-Wert, alle anderen auf den Standard."""
    for key, value in preset_values(name).items():
        _store(key, value)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None."""
    now = {key: current(key) for key in SETTING_SPECS}
    for name in C.PRESETS:
        if now == preset_values(name):
            return name
    return None


def normalize_state():
    """Abhängige Werte in ihre Grenzen bringen, bevor etwas gezeichnet wird (Ja-Stimmen <= Stimmenzahl, Ursachen-Nummern im Modell, i != j)."""
    model = current("model")
    total = current("v_n")
    yes = current("v_yes")
    if yes > total:
        _store_where("v_yes", total, model == "abstimmung")
        yes = total
    count = M.number_of_causes(model, current("m_n"), yes)
    mark = current("mark")
    st.session_state["mark"] = mark if mark < count else 0
    i = current("e2_i")
    i = i if i < count else 0
    j = current("e2_j")
    if j >= count or j == i:
        j = next(x for x in range(count) if x != i)
    st.session_state["e2_i"], st.session_state["e2_j"] = i, j
    if model == "abstimmung":
        # Die Grenze des Reglers hängt an der Stimmenzahl; den Wert in jedem Lauf neu setzen, damit Streamlit ihn behält.
        st.session_state["v_yes"] = yes


def _store_where(state_key, value, drawn: bool):
    if drawn:
        st.session_state[state_key] = value
        st.session_state[KEPT[state_key]] = value
    else:
        _store(state_key, value)


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )
