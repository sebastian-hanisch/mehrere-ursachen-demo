"""Verdikte als reine Funktionen (Art, Text) und die Auswertungen dahinter. Die App ruft nur `getattr(st, art)(text)`."""

import json
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import mur_causality as CA
import mur_models as M
import mur_population as PO
import mur_swing as S

NBSP = " "
COUNTS_FILE = Path(__file__).resolve().parent / "mur_counts.json"

NOTHING = "Der Ausgang tritt auch mit allen Ursachen nicht ein. Hier gibt es nichts zu erklären."

# Namen der Maße im Satz (mit Artikel), je für den ersten und den zweiten Satzteil
MEASURE_SUBJECT = {"butfor": "das But-for-Kriterium", "grad": "der Verantwortungsgrad", "shapley": "der Shapley-Wert", "banzhaf": "der Banzhaf-Wert"}
MEASURE_SHORT = {"butfor": "But-for", "grad": "Verantwortungsgrad", "shapley": "Shapley", "banzhaf": "Banzhaf"}
# bevorzugte Reihenfolge, in der ein Unterschied in Gleichständen gezeigt wird: (trennt, bewertet gleich)
TIE_PREFERENCE = [("shapley", "grad"), ("shapley", "butfor"), ("grad", "butfor"), ("banzhaf", "grad"), ("banzhaf", "butfor"), ("grad", "shapley"),
                  ("grad", "banzhaf"), ("butfor", "grad"), ("butfor", "shapley"), ("butfor", "banzhaf"), ("shapley", "banzhaf"), ("banzhaf", "shapley")]


# --- Zahlenformate -------------------------------------------------------------------------------------------------------------------------

def frac(x) -> str:
    """Bruch als Text: 2/3, 1, 0."""
    x = Fraction(x)
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


def pct(x, digits: int = 1) -> str:
    """Anteil als Prozentzahl mit Dezimalkomma."""
    return f"{float(100 * Fraction(x)):.{digits}f}".replace(".", ",") + " %"


def dec(x: float, digits: int = 1) -> str:
    return f"{x:.{digits}f}".replace(".", ",")


def integer(x: int) -> str:
    return f"{x:,}".replace(",", NBSP)


def und(names) -> str:
    """„A“, „A und B“, „A, B und C“."""
    names = list(names)
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " und " + names[-1]


def cap(text: str) -> str:
    return text[:1].upper() + text[1:]


# --- Experiment 1: vier Fragen an dieselbe Tabelle ---------------------------------------------------------------------------------------

def values(cm: M.CauseModel) -> dict:
    return S.measures_from_rows(cm.rows)


def occupied(cm: M.CauseModel) -> list[int]:
    """Ursachen mit besetzter Kippzeile (geben in irgendeiner Lage den Ausschlag)."""
    return [i for i, row in enumerate(cm.rows) if any(row)]


def main_case(cm: M.CauseModel) -> str:
    """Fallunterscheidung in dieser Rangfolge: nichts, umkehr, gleichstand, symmetrie, allein, betraege."""
    if not cm.occurs:
        return "nichts"
    v = values(cm)
    if S.has_reversal(v, cm.n):
        return "umkehr"
    if S.has_order_difference(v, cm.n):
        return "gleichstand"
    if all(v[m][i] == v[m][0] for m in S.MEASURES for i in range(cm.n)):
        return "symmetrie"
    if len(occupied(cm)) == 1:
        return "allein"
    return "betraege"


def reversal_example(cm: M.CauseModel) -> tuple[int, int]:
    """(i, j) mit Grad(i) > Grad(j) und umgekehrter Ordnung bei einem anderen Maß; zuerst das kleinste j, dann das kleinste i."""
    v = values(cm)
    candidates = [(j, i) for i in range(cm.n) for j in range(cm.n)
                  if v["grad"][i] > v["grad"][j] and (v["shapley"][i] < v["shapley"][j] or v["banzhaf"][i] < v["banzhaf"][j])]
    j, i = min(candidates)
    return i, j


def tie_example(cm: M.CauseModel) -> tuple[str, str, int, int]:
    """(Maß, das trennt, Maß, das gleich bewertet, vorne, hinten)."""
    v = values(cm)
    for splitting, flat in TIE_PREFERENCE:
        for i in range(cm.n):
            for j in range(cm.n):
                if v[splitting][i] > v[splitting][j] and v[flat][i] == v[flat][j]:
                    return splitting, flat, i, j
    raise ValueError("kein Gleichstand gegen Ordnung")


def verdict_main(cm: M.CauseModel) -> tuple[str, str]:
    case = main_case(cm)
    if case == "nichts":
        return "info", NOTHING
    v = values(cm)
    names = cm.names
    if case == "umkehr":
        i, j = reversal_example(cm)
        others = [MEASURE_SHORT[m] for m in ("shapley", "banzhaf") if v[m][j] > v[m][i]]
        verb = "setzen" if len(others) > 1 else "setzt"
        often = " (gibt öfter den Ausschlag)" if v["banzhaf"][j] > v["banzhaf"][i] else ""
        return "warning", (f"Der Verantwortungsgrad setzt {names[i]} vor {names[j]} (näher am Kippen), {und(others)} {verb} {names[j]} vor "
                           f"{names[i]}{often}. Kein Maß ist falsch; sie beantworten verschiedene Fragen.")
    if case == "gleichstand":
        splitting, flat, i, j = tie_example(cm)
        return "info", (f"Kein Maß widerspricht einem anderen. {cap(MEASURE_SUBJECT[splitting])} trennt {names[i]} und {names[j]}, "
                        f"{MEASURE_SUBJECT[flat]} bewertet beide gleich.")
    if case == "symmetrie":
        return "success", "Alle Maße sehen die Ursachen gleich; die Zahlen unterscheiden sich, weil die Fragen sich unterscheiden."
    if case == "allein":
        only = names[occupied(cm)[0]]
        return "success", f"Alle vier Maße geben hier dieselben Zahlen: {only} 1, alle anderen 0."
    return "success", "Alle vier Maße ordnen gleich; verschieden sind die Beträge."


def extra_lines(cm: M.CauseModel, amounts=(), threshold: int = 0) -> list[str]:
    """Zusatzzeilen unter dem Verdikt: nie, wenn der Ausgang nicht eintritt; jede nur, wenn sie zutrifft."""
    if not cm.occurs:
        return []
    v = values(cm)
    out = []
    count = sum(v["butfor"])
    if count == 0:
        out.append("Keine But-for-Ursache: Ohne jede einzelne Ursache tritt der Ausgang trotzdem ein.")
    elif count == 1:
        out.append(f"Genau eine Ursache ist but-for: {cm.names[v['butfor'].index(1)]}.")
    else:
        out.append(f"{count} Ursachen sind but-for.")
    null = [cm.names[i] for i, row in enumerate(cm.rows) if not any(row)]
    if len(null) == 1:
        out.append(f"{null[0]} hat in allen Maßen 0: ändert in keiner Lage etwas.")
    elif null:
        out.append(f"{und(null)} haben in allen Maßen 0: Sie ändern in keiner Lage etwas.")
    total = sum(v["grad"])
    if total > 1:
        out.append(f"Die Grade summieren sich auf {frac(total)}. Das ist kein Anteil; die Summe darf über 1 liegen.")
    if cm.key == "mengen" and tuple(amounts) == (50, 45, 5) and threshold == 51:
        out.append("45 und 5 gelten gleich, weil bei Schwelle 51 jede von beiden neben den 50 allein reicht und es nur „ganz da oder ganz weg“ gibt.")
    return out


def calculation(cm: M.CauseModel, i: int) -> list[tuple[str, str]]:
    """Rechenweg jedes Maßes aus der Kippzeile der Ursache i."""
    row = cm.rows[i]
    n = cm.n
    v = values(cm)
    first = S.first_column(row)
    but_for = (f"Spalte k = 0: {row[0]} {'(besetzt, also ja)' if row[0] else '(leer, also nein)'}")
    if first is None:
        grad = "Die Zeile ist leer: Grad 0."
    else:
        grad = f"Kleinstes besetztes k = {first}: 1/(1 + {first}) = {frac(v['grad'][i])}"
    total = sum(row)
    banzhaf = f"Zeilensumme durch 2^{n - 1}: {total}/{2 ** (n - 1)} = {frac(v['banzhaf'][i])}"
    shares = [f"{c}/{_comb(n - 1, k)}" for k, c in enumerate(row) if c]
    if shares:
        shapley = f"({' + '.join(shares)}) / {n} = {frac(v['shapley'][i])} (leere Spalten zählen 0)"
    else:
        shapley = "Alle Spalten leer: 0"
    return [("But-for", but_for), ("Verantwortungsgrad", grad), ("Banzhaf (roh)", banzhaf), ("Shapley", shapley)]


def _comb(n: int, k: int) -> int:
    from math import comb
    return comb(n, k)


# --- Experiment 2: wann dürfen sich die Maße widersprechen? -----------------------------------------------------------------------------

def load_counts() -> dict:
    data = json.loads(COUNTS_FILE.read_text(encoding="utf-8"))
    return {int(k): v for k, v in data["n"].items()}


def pair_relation(cm: M.CauseModel, i: int, j: int) -> str:
    return S.compare_rows(cm.rows[i], cm.rows[j])


def verdict_pair(cm: M.CauseModel, i: int, j: int) -> tuple[str, str]:
    if not cm.occurs:
        return "info", NOTHING
    relation = pair_relation(cm, i, j)
    a, b = cm.names[i], cm.names[j]
    if relation == "gleich":
        return "success", f"Die Kippzeilen von {a} und {b} sind gleich: Keines der vier Maße kann {a} und {b} trennen."
    if relation in ("a", "b"):
        big, small = (a, b) if relation == "a" else (b, a)
        return "success", (f"Die Zeile von {big} ist in jeder Spalte mindestens so groß wie die von {small}: "
                           f"Keines der vier Maße kann {small} vor {big} setzen.")
    v = values(cm)
    found = S.reversal_measure_pairs(v, i, j)
    if not found:
        return "info", f"Die Kippzeilen von {a} und {b} kreuzen sich, aber bei diesem Paar dreht kein Maßpaar die Reihenfolge um."
    parts = []
    for first, second in found:
        ahead_first = i if v[first][i] > v[first][j] else j
        behind_first = j if ahead_first == i else i
        parts.append(f"{MEASURE_SHORT[first]} ({cm.names[ahead_first]} vor {cm.names[behind_first]}) gegen "
                     f"{MEASURE_SHORT[second]} ({cm.names[behind_first]} vor {cm.names[ahead_first]})")
    return "warning", f"Die Kippzeilen von {a} und {b} kreuzen sich. Umkehr: {'; '.join(parts)}."


def verdict_count(n: int, counts: dict) -> tuple[str, str]:
    row = counts[n]
    total = row["funktionen"]
    rev = row["umkehr"]
    if all(value == 0 for value in rev.values()):
        return "success", f"Alle {integer(total)} nicht konstanten monotonen Funktionen mit {n} Ursachen durchgerechnet: keine Umkehr zwischen zwei der vier Maße."
    shapley_banzhaf = "in keiner" if rev["shapley/banzhaf"] == 0 else f"in {integer(rev['shapley/banzhaf'])}"
    butfor = max(rev[f"butfor/{m}"] for m in ("grad", "shapley", "banzhaf"))
    tail = " But-for kehrt sich mit keinem der anderen drei um." if butfor == 0 else ""
    return "warning", (f"Verantwortungsgrad gegen Shapley dreht sich in {integer(rev['grad/shapley'])} von {integer(total)} Funktionen um, "
                       f"Verantwortungsgrad gegen Banzhaf in {integer(rev['grad/banzhaf'])}, Shapley gegen Banzhaf {shapley_banzhaf}.{tail} "
                       f"Jede Funktion ist einmal gezählt; das ist keine Häufigkeit in Anwendungen.")


# --- Experiment 3: welche Variablen stehen im Modell? ----------------------------------------------------------------------------------

@dataclass(frozen=True)
class FormResult:
    grades: dict           # Fassung -> {Werfer: Graded}
    butfor: dict           # Werfer -> bool
    shapley: tuple
    banzhaf: tuple
    causes2015: tuple      # ((X, W), ...)
    evaluations: int


@dataclass(frozen=True)
class Preemption:
    story: str
    throws: tuple
    players: tuple          # alle Werfer der Geschichte
    occurred: bool
    forms: dict             # "grob"/"fein" -> FormResult

    def thrown(self) -> list[str]:
        if self.story == "zwei":
            return [p for p, t in zip(self.players, self.throws) if t]
        return list(self.players)


def preemption(story: str, throws=(True, True)) -> Preemption:
    players = CA.THROWERS[story]
    throws = tuple(bool(t) for t in throws) if story == "zwei" else (True, True, True)
    forms = {}
    occurred = False
    for form in ("grob", "fein"):
        m = CA.story_model(story, form == "fein", throws)
        occurred = bool(m.actual[m.out])
        grades = {}
        causes = tuple(CA.causes_2015(m)) if occurred else ()
        for version in CA.VERSIONS:
            if not occurred:
                grades[version] = {p: CA.Graded(Fraction(0), None) for p in players}
            elif version == "2015":
                grades[version] = {p: CA.grade_2015(m, causes, p) for p in players}
            else:
                grades[version] = {p: CA.grade_pearl(m, p, version == "2005") for p in players}
        butfor = {p: bool(occurred and m.context[p] and m.y({p: 0}) == 0) for p in players}
        game = CA.throws_game(m, players)
        n = len(players)
        rows = S.swing_rows(n, game)
        if occurred:
            shapley = tuple(S.shapley(r) for r in rows)
            banzhaf = tuple(S.banzhaf(r) for r in rows)
        else:
            shapley = banzhaf = tuple(Fraction(0) for _ in rows)
        forms[form] = FormResult(grades, butfor, shapley, banzhaf, causes, m.evaluations)
    return Preemption(story, throws, players, occurred, forms)


def name_of(thrower: str) -> str:
    return CA.THROWER_NAMES[thrower]


def verdict_preemption(pre: Preemption, form: str, version: str) -> tuple[str, str]:
    if not pre.occurred:
        return "info", "Niemand wirft: Die Flasche bleibt heil. Kein Ausgang zu erklären."
    result = pre.forms[form]
    grades = {p: result.grades[version][p].grade for p in pre.players}
    if pre.story == "zwei" and len(pre.thrown()) == 1:
        who = pre.thrown()[0]
        pronoun = "sie" if who == "ST" else "ihn"
        return "success", f"Nur {name_of(who)} wirft. Beide Modelle und alle Fassungen: Grad 1 für {pronoun}, 0 für die andere Person. Hier ändert die Variablenwahl nichts."
    if pre.story == "zwei":
        st, bt = grades["ST"], grades["BT"]
        if form == "grob":
            return "info", f"Nur Würfe im Modell: Suzy und Billy haben beide Grad {frac(st)}, und keiner ist but-for."
        if version == "2015":
            return "warning", (f"Mit Treffer-Variablen nach HP 2015: Suzy {frac(st)}, Billy {frac(bt)}. Die {frac(st)} zählt die festgehaltene Variable "
                               f"‚Billy trifft‘ mit, nicht Billy als Mitursache.")
        return "warning", f"Mit Treffer-Variablen nach HP {version}: Suzy {frac(st)}, Billy {frac(bt)}. Den Unterschied macht die Variable ‚Billy trifft‘."
    a, b, c = grades["A"], grades["B"], grades["C"]
    sa, sb = result.shapley[0], result.shapley[1]
    if form == "grob":
        return "info", (f"Nur Würfe im Modell: Grad A, B und C je {frac(a)}, Shapley sieht B vorn ({frac(sb)} gegen je {frac(sa)}). "
                        "Ein Unterschied, aber keine Umkehr.")
    return "warning", (f"Mit Treffer-Variablen nach HP {version}: Der Grad setzt A und C ({frac(a)}) vor B ({frac(b)}), Shapley setzt B ({frac(sb)}) vor A "
                       f"und C (je {frac(sa)}). Eine Umkehr mit drei Ursachen.")


def witness_text(model_labels: dict, graded: CA.Graded, version: str) -> str:
    """Zeuge in Worten: was wird geändert bzw. festgehalten."""
    w = graded.witness
    if w is None:
        return "keine Ursache (Grad 0)"

    def word(name, value):
        return f"‚{model_labels[name]}‘ = {'ja' if value else 'nein'}"

    if version == "2015":
        cause = ", ".join(f"‚{model_labels[x]}‘" for x in w.cause)
        held = ", ".join(word(n, v) for n, v in w.setting) or "nichts"
        return f"Ursache X = {{{cause}}}; festgehalten (Ist-Wert) W: {held}; 1/({len(w.cause)} + {len(w.setting)})"
    changed = [word(n, v) for n, v in w.setting if n in w.changed]
    kept = [word(n, v) for n, v in w.setting if n not in w.changed]
    parts = [f"geändert: {', '.join(changed) if changed else 'nichts'}"]
    if kept:
        parts.append(f"auf dem Ist-Wert gesetzt: {', '.join(kept)}")
    return f"{'; '.join(parts)}; k = {w.k}, also 1/(1 + {w.k})"


# --- Experiment 4: dieser Fall oder alle Fälle? ----------------------------------------------------------------------------------------

POPULATION_MODELS = {"a_oder_bc": "A oder (B und C)", "und": "A und B", "oder": "A oder B"}


def population_table(model: str):
    if model == "und":
        return 2, S.truth_table(2, lambda a, b: a and b)
    if model == "oder":
        return 2, S.truth_table(2, lambda a, b: a or b)
    return 3, S.truth_table(3, lambda a, b, c: a or (b and c))


@dataclass(frozen=True)
class PopulationView:
    model: str
    q: tuple
    n: int
    table: tuple
    dist: dict
    result: PO.Population
    all_case: tuple          # Fall-Shapley im Fall, in dem alle Ursachen da sind


def population(model: str, percents) -> PopulationView:
    """percents: Häufigkeiten in Prozent (ganze Zahlen); bei zwei Ursachen zählt nur das erste Paar."""
    n, table = population_table(model)
    q = tuple(Fraction(int(p), 100) for p in percents[:n])
    dist = PO.independent(q)
    result = PO.analyse(n, table, dist)
    all_case = tuple(PO.case_shapley(n, table, (1 << n) - 1))
    return PopulationView(model, q, n, table, dist, result, all_case)


def threshold_case(view: PopulationView) -> str:
    """Nur A oder (B und C): „a_vorn“, „widerspruch“, „bc_vorn“, „grenze_einzeln“ oder „grenze_gemittelt“."""
    a, b, c = view.q
    bc = b * c
    if a > bc:
        return "a_vorn"
    if a == bc:
        return "grenze_einzeln"
    if a > bc / 2:
        return "widerspruch"
    if a == bc / 2:
        return "grenze_gemittelt"
    return "bc_vorn"


def verdict_population(view: PopulationView) -> tuple[str, str]:
    if view.model == "und":
        r = view.result
        return "info", (f"Jeder Fall mit Y braucht beide: einzeln entfernt {pct(r.single[0], 0)} + {pct(r.single[1], 0)} = {pct(sum(r.single), 0)}; "
                        f"gemittelt je {pct(r.averaged[0], 0)}, unabhängig von den Häufigkeiten.")
    if view.model == "oder":
        qa, qb = view.q
        base = (f"Fälle mit beiden Ursachen haben keine But-for-Ursache: Die Summe der Einzelanteile liegt bei {pct(sum(view.result.single))}, "
                "also unter 100 %.")
        if qa == qb:
            return "info", base + " A und B sind gleich häufig: In beiden Bevölkerungsmaßen kein Unterschied zwischen A und B."
        often = "A" if qa > qb else "B"
        return "info", base + f" Die häufigere Ursache, {often}, liegt in beiden Bevölkerungsmaßen vorn."
    case = threshold_case(view)
    r = view.result
    if case == "a_vorn":
        return "success", "A liegt in beiden Bevölkerungsmaßen vorn, wie beim Fall-Shapley im Fall ‚alle da‘."
    if case == "widerspruch":
        return "warning", "Die zwei Bevölkerungsmaße widersprechen sich: einzeln entfernt liegen B und C vorn, gemittelt A."
    if case == "bc_vorn":
        share = PO.share_without(view.table, view.dist, 0)
        return "warning", ("Über alle Fälle liegen in beiden Maßen B und C vorn, beim Fall-Shapley im Fall ‚alle da‘ A. "
                           f"Von den Fällen mit Y kommen {pct(share)} ohne A zustande.")
    if case == "grenze_einzeln":
        return "info", f"Genau auf der Grenze: Einzeln entfernt liegen A, B und C gleichauf (je {pct(r.single[0])}), gemittelt liegt A vorn."
    return "info", f"Genau auf der Grenze: Gemittelt liegen A, B und C gleichauf (je {pct(r.averaged[0])}), einzeln entfernt liegen B und C vorn."


def sum_numbers(total: Fraction) -> tuple[str, str]:
    """(Summe in Prozent, mittlere Zahl der But-for-Ursachen), so gerundet, dass sie dem Wort „über“ oder „unter“ nicht widersprechen: eine Nachkommastelle
    der Prozentzahl, mehr, solange die Rundung sonst 100 zeigt, obwohl die Summe nicht 1 ist. Die zweite Zahl ist dieselbe Rundung, durch 100 geteilt."""
    digits = 1
    while total != 1 and pct(total, digits) == pct(1, digits):
        digits += 1
    percent = pct(total, digits)
    count = Decimal(percent.removesuffix(" %").replace(",", ".")).scaleb(-2)
    return percent, f"{count:.{digits + 2}f}".replace(".", ",")


def verdict_sum(view: PopulationView) -> tuple[str, str]:
    total = sum(view.result.single)
    word = "über" if total > 1 else ("genau" if total == 1 else "unter")
    percent, count = sum_numbers(total)
    text = f"Summe der Einzelanteile: {percent}, also {word} 100 %. Gleichbedeutend: Im Mittel hat ein Fall mit Y {count} But-for-Ursachen."
    return "info", text


# --- Kernfragen ---------------------------------------------------------------------------------------------------------------------------

def question_butfor(cm: M.CauseModel, i: int) -> tuple[str, str]:
    if not cm.occurs:
        return "info", NOTHING
    name = cm.names[i]
    if values(cm)["butfor"][i]:
        return "success", f"Ja: Fehlt nur {name}, bleibt der Ausgang aus."
    return "info", f"Nein: Fehlt nur {name}, tritt der Ausgang trotzdem ein."


def question_grade(cm: M.CauseModel, i: int) -> tuple[str, str]:
    if not cm.occurs:
        return "info", NOTHING
    name = cm.names[i]
    k = S.first_column(cm.rows[i])
    if k is None:
        return "info", f"In keiner Lage: {name} gibt nie den Ausschlag. Grad 0."
    if k == 0:
        return "success", f"Keine: Schon jetzt hängt der Ausgang an {name}. Grad 1."
    if k == 1:
        lead = "Mindestens eine andere Ursache muss fehlen, und zwar eine passende"
    else:
        lead = f"Mindestens {k} andere Ursachen müssen fehlen, und zwar passend gewählte"
    return "info", f"{lead}; dann hängt der Ausgang an {name}. Grad 1/{k + 1}."


def question_share(cm: M.CauseModel, i: int) -> tuple[str, str]:
    if not cm.occurs:
        return "info", NOTHING
    v = values(cm)
    name = cm.names[i]
    total = sum(v["shapley"])
    return "info", (f"Shapley gibt {name} {frac(v['shapley'][i])} ({pct(v['shapley'][i])}); alle Anteile zusammen ergeben {frac(total)}. "
                    f"Das Spiel dazu: v(S) = Ausgang, wenn die Ursachen in S da sind und die übrigen abwesend. Roher Banzhaf-Wert: {frac(v['banzhaf'][i])} "
                    "(summiert sich im Allgemeinen nicht auf 1).")


# Reichweite der Übereinstimmung von Fall-Shapley und gemitteltem Anteil von A (unabhängige Ursachen), je Modell von Experiment 4
AGREEMENT_SCOPE = {
    "und": "beim Modell A und B gilt das bei jeder Häufigkeit.",
    "oder": "beim Modell A oder B gilt das bei q_A = q_B, bei verschiedenen Häufigkeiten nicht.",
    "a_oder_bc": "das gilt für diese Einstellung, nicht allgemein.",
}


def question_population(view: PopulationView) -> tuple[str, str]:
    """Bezieht sich auf die Einstellung von Experiment 4, Ursache A."""
    r = view.result
    label = POPULATION_MODELS[view.model]
    freq = ", ".join(f"q_{M.LETTERS[i]} = {pct(q, 0)}" for i, q in enumerate(view.q))
    case = view.all_case[0]
    text = (f"Experiment 4 ({label}, {freq}, Ursachen unabhängig): Im Fall mit allen Ursachen hat A den Fall-Shapley-Wert {frac(case)}; über alle Fälle mit Y "
            f"ist der gemittelte Anteil {frac(r.averaged[0])} ({pct(r.averaged[0])}) und der Anteil einzeln entfernt {frac(r.single[0])} ({pct(r.single[0])}).")
    if case == r.averaged[0]:
        return "info", f"{text} Fall-Shapley und gemittelter Anteil stimmen hier überein; {AGREEMENT_SCOPE[view.model]}"
    return "warning", text + " Hier ist die Zahl für diesen Fall eine andere als die für alle Fälle."
