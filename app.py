"""Mehrere Ursachen: Kippt es, wie nah, wie viel? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Alle Modelle sind ausgedacht und werden exakt in Brüchen gerechnet; die Seite zieht keinen Zufall.

Lauffähig mit: streamlit run app.py
"""

from math import comb, factorial

import pandas as pd
import streamlit as st

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import mur_causality as CA
import mur_constants as C
import mur_evaluation as ev
import mur_layout as LAY
import mur_models as M
import mur_pdf_export as PDF
import mur_presets as P
import mur_texts as T
import mur_visualization as V

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Mehrere Ursachen – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _counts():
    return ev.load_counts()


@st.cache_data(show_spinner=False)
def _preemption(story, throws):
    return ev.preemption(story, throws)


@st.cache_data(show_spinner=False)
def _population(model, percents):
    return ev.population(model, percents)


def show(verdict):
    kind, text = verdict
    getattr(st, kind)(text)


def table(rows: dict):
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in mur_layout.py).
st.html(LAY.kopf_css(LAY.dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Mehrere Ursachen: Kippt es, wie nah, wie viel?")
st.markdown(T.INTRO)

with st.expander("So funktioniert die Kipptabelle", expanded=True):
    st.markdown(T.HOW_IT_WORKS)

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider. Zum Teilen eines Szenarios einfach kopieren.")

P.load_permalink_settings()
P.init_session_state_defaults()
P.normalize_state()

with st.sidebar:
    P.sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Experiment 1: Modell**")
    model = st.selectbox("Modell", list(M.MODEL_LABELS), format_func=M.MODEL_LABELS.get, key="model",
                         help="Alle Modelle sind flach und monoton, alle genannten Ursachen sind eingetreten.")
    amounts, threshold, total, yes = (), 0, 3, 2
    if model == "mengen":
        P.seed_widget("m_n")
        n_amounts = st.slider("Zahl der Ursachen", *P.bounds("m_n"), key="m_n")
        P.keep_widget("m_n")
        values_in = []
        for index in range(int(n_amounts)):
            key = f"m{index + 1}"
            P.seed_widget(key)
            values_in.append(st.number_input(f"Menge {M.LETTERS[index]}", *P.bounds(key), step=1, key=key))
            P.keep_widget(key)
        amounts = tuple(int(v) for v in values_in)
        P.seed_widget("m_t")
        threshold = int(st.number_input("Schwelle (Schaden ab)", *P.bounds("m_t"), step=1, key="m_t",
                                        help="Der Schaden tritt ein, wenn die Summe diese Zahl erreicht."))
        P.keep_widget("m_t")
    if model == "abstimmung":
        P.seed_widget("v_n")
        total = int(st.select_slider("Stimmenzahl (ungerade)", options=list(C.VOTE_TOTALS), key="v_n"))
        P.keep_widget("v_n")
        P.seed_widget("v_yes")
        yes = int(st.slider("Ja-Stimmen", C.YES_MIN, total, key="v_yes", help="Angenommen ist der Beschluss, wenn mehr als die Hälfte der Stimmen auf Ja lautet."))
        P.keep_widget("v_yes")
    cm = M.build(model, amounts, threshold, total, yes)
    mark = int(st.selectbox("Markierte Ursache", list(range(cm.n)), format_func=lambda i: cm.names[i], key="mark",
                            help="Für diese Ursache zeigt die Seite Rechenweg und Kernfragen."))
    st.caption(T.DRAW_NOTE)

active = P.aktives_preset()
if active in C.PRESET_TARGET:
    st.info(f"Das Beispiel **{active}** stellt **Experiment {C.PRESET_TARGET[active]}** ein (weiter unten); die Hauptansicht zeigt weiter das "
            "Standardmodell A und (B oder C).")

# --- Experiment 1 --------------------------------------------------------------------------------------------------------------------------

values = ev.values(cm)
st.markdown("## 🎯 Experiment 1: Vier Fragen an dieselbe Tabelle")
st.markdown(cm.text)
st.markdown(f"**Minimale hinreichende Mengen:** {cm.sufficient}  \n**Minimale Blockiermengen:** {cm.blocking}")

name = cm.names[mark]
m1, m2, m3, m4 = st.columns(4)
m1.metric(f"But-for ({name})", ("ja" if values["butfor"][mark] else "nein") if cm.occurs else "–")
m2.metric(f"Verantwortungsgrad ({name})", ev.frac(values["grad"][mark]) if cm.occurs else "–")
m3.metric(f"Banzhaf, roh ({name})", ev.frac(values["banzhaf"][mark]) if cm.occurs else "–")
m4.metric(f"Shapley ({name})", ev.frac(values["shapley"][mark]) if cm.occurs else "–")
show(ev.verdict_main(cm))
extras = ev.extra_lines(cm, amounts, threshold)
if extras:
    st.markdown("\n".join(f"* {line}" for line in extras))

st.markdown("**Kipptabelle:** Spalte *k* = so viele **andere** Ursachen sind weggenommen. Jedes Feld nennt, in wie vielen dieser Lagen die Ursache den "
            "Ausschlag gibt („c von C“, höchstens C Lagen).")
kipp = {"Ursache": []}
for k in range(cm.n):
    kipp[f"k = {k}"] = []
entries = [("jede Ja-Stimme", cm.rows[0])] if cm.key == "abstimmung" else list(zip(cm.names, cm.rows))
for label, row in entries:
    kipp["Ursache"].append(label)
    for k, count in enumerate(row):
        kipp[f"k = {k}"].append(f"{count} von {comb(cm.n - 1, k)}")
table(kipp)
if cm.note:
    st.caption(cm.note)

st.plotly_chart(V.build_measures(cm, values, mark), width="stretch", key="measure_chart")

st.markdown("**Maßtabelle**")
measure_rows = {"Ursache": list(cm.names) + ["Summe"],
                "But-for": [("ja" if v else "nein") for v in values["butfor"]] + [f"{sum(values['butfor'])} mal ja"],
                "Verantwortungsgrad": [ev.frac(v) for v in values["grad"]] + [ev.frac(sum(values["grad"]))],
                "Banzhaf (roh)": [ev.frac(v) for v in values["banzhaf"]] + [ev.frac(sum(values["banzhaf"]))],
                "Shapley": [ev.frac(v) for v in values["shapley"]] + [ev.frac(sum(values["shapley"]))]}
table(measure_rows)

st.markdown(f"**Rechenweg für {name}** (aus ihrer Kippzeile)")
st.markdown("\n".join(f"* **{label}:** {text}" for label, text in ev.calculation(cm, mark)))
st.markdown(T.READING_RULE)
smallest = M.smallest_blocking(cm, mark, total) if cm.occurs else None
if cm.occurs:
    if smallest is None:
        st.markdown(f"Keine minimale Blockiermenge enthält {name}: Grad 0.")
    else:
        st.markdown(f"Eine kleinste minimale Blockiermenge mit {name} ist {M.set_name(cm.names, smallest)}: Größe {smallest.bit_count()}, also Grad "
                    f"{ev.frac(values['grad'][mark])}.")
if cm.key == "abstimmung":
    st.caption("Aufwand: geschlossene Formel je Ja-Stimme (kein Aufzählen der Lagen).")
else:
    st.caption(f"Aufwand der Kipptabelle: {2 ** cm.n} Ausgänge, daraus {cm.n} · {2 ** (cm.n - 1)} = {cm.n * 2 ** (cm.n - 1)} Vergleiche.")
st.markdown(T.NEIGHBOURS)

st.download_button("📥 PDF-Bericht zu Experiment 1", data=PDF.report(cm, mark), file_name="mehrere-ursachen.pdf", mime="application/pdf",
                   key="pdf_download")

# --- Kernfragen ----------------------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.markdown("## ❓ Kernfragen")
st.caption(f"{T.LEITFRAGE} Die Fragen 1 bis 3 gelten für die markierte Ursache {name} aus Experiment 1, Frage 4 für Ursache A mit der Einstellung "
           "von Experiment 4.")
view = _population(P.current("e4_model"), (P.current("q_a"), P.current("q_b"), P.current("q_c")))
st.markdown(f"**1. Kippt der Ausgang, wenn genau {name} fehlt?**")
c1, c2 = st.columns([1, 3])
c1.metric("But-for", ("ja" if values["butfor"][mark] else "nein") if cm.occurs else "–")
with c2:
    show(ev.question_butfor(cm, mark))
st.markdown(f"**2. Wie viele andere müssten fehlen, bis der Ausgang an {name} hängt?**")
c1, c2 = st.columns([1, 3])
first = next((k for k, count in enumerate(cm.rows[mark]) if count), None)
c1.metric("Andere weg (k)", "–" if (first is None or not cm.occurs) else str(first))
with c2:
    show(ev.question_grade(cm, mark))
st.markdown(f"**3. Welcher Anteil entfällt auf {name}, und in welchem Spiel?**")
c1, c2 = st.columns([1, 3])
c1.metric("Shapley-Anteil", ev.pct(values["shapley"][mark]) if cm.occurs else "–")
with c2:
    show(ev.question_share(cm, mark))
st.markdown("**4. Gilt das für diesen Fall oder für alle Fälle?**")
c1, c2 = st.columns([1, 3])
c1.metric("A, gemittelt über alle Fälle", ev.pct(view.result.averaged[0]))
with c2:
    show(ev.question_population(view))

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🔬 Experiment 2: Wann dürfen sich die Maße widersprechen?")
st.markdown("Zwei Kippzeilen aus dem Modell von Experiment 1, Spalte für Spalte verglichen. Eine **Umkehr** heißt: Ein Maß setzt i vor j, ein anderes j vor i.")
a, b = st.columns(2)
with a:
    i = int(st.selectbox("Ursache i", list(range(cm.n)), format_func=lambda x: cm.names[x], key="e2_i"))
with b:
    j = int(st.selectbox("Ursache j", [x for x in range(cm.n) if x != i], format_func=lambda x: cm.names[x], key="e2_j"))
marks = ["größer" if x > y else ("kleiner" if x < y else "gleich") for x, y in zip(cm.rows[i], cm.rows[j])]
pair = {"Zeile": [cm.names[i], cm.names[j], f"{cm.names[i]} gegen {cm.names[j]}"]}
for k in range(cm.n):
    pair[f"k = {k}"] = [f"{cm.rows[i][k]} von {comb(cm.n - 1, k)}", f"{cm.rows[j][k]} von {comb(cm.n - 1, k)}", marks[k]]
table(pair)
pair_values = {"Maß": [ev.MEASURE_SHORT[m] for m in ("butfor", "grad", "shapley", "banzhaf")],
               cm.names[i]: [ev.frac(values[m][i]) for m in ("butfor", "grad", "shapley", "banzhaf")],
               cm.names[j]: [ev.frac(values[m][j]) for m in ("butfor", "grad", "shapley", "banzhaf")]}
table(pair_values)
show(ev.verdict_pair(cm, i, j))

st.markdown("**Alle nicht konstanten monotonen Funktionen durchgezählt** (flach, monoton, alle eingetreten, Gegenwert abwesend; jede Funktion einmal)")
counts = _counts()
count_n = int(st.slider("Zahl der Ursachen n in der Zählung", *P.bounds("e2_n"), key="e2_n"))
show(ev.verdict_count(count_n, counts))
count_table = {"n": [], "Funktionen": [], "Umkehr Grad/Shapley": [], "Umkehr Grad/Banzhaf": [], "Umkehr Shapley/Banzhaf": [],
               "Unterschied Grad/Shapley": [], "ein höchster Grad": []}
for key in sorted(counts):
    row = counts[key]
    count_table["n"].append(str(key))
    count_table["Funktionen"].append(ev.integer(row["funktionen"]))
    count_table["Umkehr Grad/Shapley"].append(ev.integer(row["umkehr"]["grad/shapley"]))
    count_table["Umkehr Grad/Banzhaf"].append(ev.integer(row["umkehr"]["grad/banzhaf"]))
    count_table["Umkehr Shapley/Banzhaf"].append(ev.integer(row["umkehr"]["shapley/banzhaf"]))
    count_table["Unterschied Grad/Shapley"].append(ev.integer(row["unterschied"]["grad/shapley"]))
    count_table["ein höchster Grad"].append(ev.integer(row["eindeutige_spitze"]))
table(count_table)
st.caption("„Unterschied“ zählt auch Gleichstand gegen Ordnung. „Ein höchster Grad“: genau eine Ursache steht beim höchsten Grad allein. Vorab gerechnet mit "
           "`tools/mur_make_counts.py`; die App rechnet die Zählung nicht selbst. Die Zahlen sind keine Häufigkeiten in Anwendungen.")
st.markdown(T.THRESHOLD_NEVER)
st.markdown(T.TOP_GRADE)

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🔬 Experiment 3: Welche Variablen stehen im Modell?")
st.markdown("Dieselbe Geschichte, zwei Modelle: einmal nur mit den Würfen, einmal mit Variablen dafür, **wer trifft**. Die Ursachensuche nach Halpern/Pearl "
            "läuft vollständig über alle Belegungen (HP 2001 und 2005 für einzelne Ursachen).")
a, b, c = st.columns(3)
with a:
    story = st.radio("Geschichte", list(CA.STORY_LABELS), format_func=CA.STORY_LABELS.get, key="e3_story")
with b:
    form = st.radio("Hervorgehobenes Modell", list(CA.FORM_LABELS), format_func=CA.FORM_LABELS.get, key="e3_form")
with c:
    version = st.radio("Fassung der Ursachendefinition", list(CA.VERSIONS), format_func=lambda v: f"HP {v}", key="e3_version")
throws = (True, True)
if story == "zwei":
    t1, t2 = st.columns(2)
    with t1:
        P.seed_widget("e3_st")
        st_throw = st.checkbox("Suzy wirft", key="e3_st")
        P.keep_widget("e3_st")
    with t2:
        P.seed_widget("e3_bt")
        bt_throw = st.checkbox("Billy wirft", key="e3_bt")
        P.keep_widget("e3_bt")
    throws = (st_throw, bt_throw)

pre = _preemption(story, throws)
columns = st.columns(2)
for column, f in zip(columns, ("grob", "fein")):
    with column:
        mark_text = " ▶ hervorgehoben" if f == form else ""
        st.markdown(f"**Modell {CA.FORM_LABELS[f]}{mark_text}**")
        template = CA.story_model(story, f == "fein", pre.throws)
        thrown = {p: template.context[p] for p in pre.players}
        st.graphviz_chart(V.dot_graph(story, f, template.labels, thrown, LAY.dunkles_design()))
        st.markdown("\n".join(f"* {equation}" for equation in CA.EQUATION_TEXT[(story, f == "fein")]))
        res = pre.forms[f]
        rows = {"Wurf": [], f"Grad (HP {version})": [], "But-for": [], "Shapley": [], "Banzhaf": []}
        for index, p in enumerate(pre.players):
            rows["Wurf"].append(CA.THROWER_NAMES[p] + ("" if thrown[p] else " (wirft nicht)"))
            rows[f"Grad (HP {version})"].append(ev.frac(res.grades[version][p].grade))
            rows["But-for"].append("ja" if res.butfor[p] else "nein")
            rows["Shapley"].append(ev.frac(res.shapley[index]))
            rows["Banzhaf"].append(ev.frac(res.banzhaf[index]))
        table(rows)
        if pre.occurred:
            st.markdown(f"**Zeuge (HP {version}):**")
            st.markdown("\n".join(f"* **{CA.THROWER_NAMES[p]}:** {ev.witness_text(template.labels, res.grades[version][p], version)}"
                                  for p in pre.players))
            if version == "2015":
                minimal = "; ".join("{" + ", ".join(f"‚{template.labels[x]}‘" for x in X) + "}" + (
                    " mit W = {" + ", ".join(f"‚{template.labels[x]}‘" for x in W) + "}" if W else " mit W leer") for X, W in res.causes2015)
                st.caption(f"Alle minimalen Ursachen nach HP 2015: {minimal}")
show(ev.verdict_preemption(pre, form, version))
st.caption(f"Aufwand: {pre.forms['grob'].evaluations + pre.forms['fein'].evaluations} Auswertungen der beiden Modelle (Ursachensuche in allen drei "
           "Fassungen, But-for und Spiel).")
st.markdown("**Zum Steinwurf:** " + T.LOCKED_WORLD)
st.markdown(T.MODEL_OBJECTION)
st.markdown(T.GAME_NOTE)
st.markdown(T.TRAP)

# --- Experiment 4 --------------------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🔬 Experiment 4: Dieser Fall oder alle Fälle?")
st.markdown(T.POPULATION_TEXT)
pop_model = st.radio("Modell der Fälle", list(ev.POPULATION_MODELS), format_func=ev.POPULATION_MODELS.get, key="e4_model", horizontal=True)
a, b, c = st.columns(3)
with a:
    qa = st.slider("q_A in %", C.Q_MIN, C.Q_MAX, step=C.Q_STEP, key="q_a")
with b:
    qb = st.slider("q_B in %", C.Q_MIN, C.Q_MAX, step=C.Q_STEP, key="q_b")
qc = P.current("q_c")
if pop_model == "a_oder_bc":
    with c:
        P.seed_widget("q_c")
        qc = st.slider("q_C in %", C.Q_MIN, C.Q_MAX, step=C.Q_STEP, key="q_c")
        P.keep_widget("q_c")
st.caption(T.INDEPENDENCE)
view = _population(pop_model, (qa, qb, qc))
causes = list(M.LETTERS[: view.n])


def case_label(cases) -> str:
    return " oder ".join(M.set_name(causes, x) for x in cases)


st.markdown(f"**Fälle mit Ausgang** (P(Y) = {ev.frac(view.result.p)} = {ev.pct(view.result.p)}): welche Ursachen da sind, je Art zusammengefasst")
groups = {"Da sind": [], "Anteil an den Fällen mit Y": [], "But-for im Fall": [], f"Fall-Shapley ({', '.join(causes)})": []}
for g in sorted(view.result.groups, key=lambda g: g.cases):
    groups["Da sind"].append(case_label(g.cases))
    groups["Anteil an den Fällen mit Y"].append(f"{ev.frac(g.share)} ({ev.pct(g.share)})")
    but = [causes[x] for x in range(view.n) if g.butfor[x]]
    groups["But-for im Fall"].append(ev.und(but) if but else "niemand")
    groups[f"Fall-Shapley ({', '.join(causes)})"].append(", ".join(ev.frac(v) for v in g.shapley))
table(groups)
st.markdown("**Mittel über alle Fälle mit Y**")
result = view.result
summary = {"Ursache": causes,
           "Fall-Shapley, Fall ‚alle da‘": [ev.frac(v) for v in view.all_case],
           "einzeln entfernt": [f"{ev.frac(v)} ({ev.pct(v)})" for v in result.single],
           "gemittelt": [f"{ev.frac(v)} ({ev.pct(v)})" for v in result.averaged],
           "nacheinander entfernt, je nach Reihenfolge": [f"{ev.pct(lo)} bis {ev.pct(hi)}" for lo, hi in result.span]}
table(summary)
st.plotly_chart(V.build_population(view), width="stretch", key="population_chart")
show(ev.verdict_population(view))
show(ev.verdict_sum(view))
st.markdown(T.BRIDGE)
st.caption(f"Aufwand: {2 ** view.n} Fälle und {factorial(view.n)} Reihenfolgen, exakt in Brüchen.")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🚧 Wo die Annahmen enden")
st.markdown(T.LIMITS)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(T.FORMULAS_HEAD)
    for formula in T.FORMULAS:
        st.latex(formula)
    st.markdown(T.SPIEL)
    st.markdown(T.VERSIONS_TEXT)
    st.markdown("**Gradformeln** (die drei Formelsätze stehen wortgleich auch im vierten Stück der Reihe):")
    st.markdown("> " + T.GRADE_WORDING)
    st.markdown(T.PROOFS)
    st.markdown(T.POPULATION_FORMULAS)
    st.latex(T.POPULATION_FORMULA)
    st.markdown(T.POPULATION_PROOF)
    st.markdown(T.IMPORTANCE)
    st.markdown(T.SOURCES)

P.sync_query_params()

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Ursachenzuschreibung: Ausfall bis Extremjahr](https://sebastianhanisch.net/konzepte-ursachenzuschreibung.html)."
)
