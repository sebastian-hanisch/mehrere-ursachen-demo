"""Jedes Verdikt in jeder Reglerstellung wahr: Der Text wird gelesen und jede Aussage gegen unabhängig berechnete Größen geprüft (tests/oracle_helpers.py).

Raster: alle festen Modelle, alle Abstimmungen (jede Stimmenzahl und jede Ja-Zahl), Mengen mit Schwelle (alle Paare und Dreier aus kleinen Mengen bei jeder
Schwelle, dazu Zufallsstellungen bis 6 Ursachen), alle Ursachenpaare, alle Stellungen von Experiment 3 und das ganze q-Raster von Experiment 4."""

import itertools
import math
import re
from fractions import Fraction as Fr

import pytest

import mur_causality as CA
import mur_constants as C
import mur_evaluation as ev
import mur_models as M
import mur_rng
import oracle_helpers as O

MEASURE_WORDS = {"Verantwortungsgrad": "grad", "Shapley-Wert": "shapley", "Banzhaf-Wert": "banzhaf", "But-for-Kriterium": "butfor",
                 "Shapley": "shapley", "Banzhaf": "banzhaf", "But-for": "butfor"}


def independent_values(settings):
    """(Namen, Ausgang, Werte) ohne die Kipptabelle der Demo."""
    model, amounts, threshold, total, yes = settings
    if model == "abstimmung":
        need = total // 2 + 1
        names = [f"Ja {i + 1}" for i in range(yes)]
        if yes <= 9:
            t = tuple(int(bin(s).count("1") >= need) for s in range(1 << yes))
            return names, bool(t[-1]), _values(yes, t)
        occurs = yes >= need
        zero = [Fr(0)] * yes
        if not occurs:
            return names, False, {"butfor": [0] * yes, "grad": zero, "shapley": zero, "banzhaf": zero}
        k = yes - need                                      # symmetrisch: alle Ja-Stimmen gleich
        return names, True, {"butfor": [int(k == 0)] * yes, "grad": [Fr(1, k + 1)] * yes, "shapley": [Fr(1, yes)] * yes,
                             "banzhaf": [Fr(math.comb(yes - 1, k), 2 ** (yes - 1))] * yes}
    if model == "mengen":
        n = len(amounts)
        t = tuple(int(sum(amounts[i] for i in range(n) if s >> i & 1) >= threshold) for s in range(1 << n))
    else:
        cm = M.fixed_model(model)
        n = cm.n
        funcs = {"und": lambda a, b: a and b, "oder": lambda a, b: a or b, "und_oder": lambda a, b, c: a and (b or c),
                 "mehrheit": lambda a, b, c: a + b + c >= 2, "oder_und3": lambda a, b, c, d: a or (b and c and d),
                 "sechs": lambda a, b, c, d, e, f: (a and (b or c)) or (d and e and f)}
        t = tuple(int(bool(funcs[model](*[(s >> i) & 1 for i in range(n)]))) for s in range(1 << n))
    return list(M.LETTERS[:n]), bool(t[-1]), _values(n, t)


def _values(n, t):
    occurs = bool(t[-1])
    if not occurs:
        zero = [Fr(0)] * n
        return {"butfor": [0] * n, "grad": zero, "shapley": zero, "banzhaf": zero}
    return {"butfor": O.butfor_direct(n, t), "grad": O.min_blocking_grade(n, t), "shapley": O.shapley_subsets(n, t), "banzhaf": O.banzhaf_count(n, t)}


def build(settings):
    return M.build(*settings)


def fixed_settings():
    return [(key, (), 0, 3, 2) for key in M.FIXED]


def vote_settings():
    return [("abstimmung", (), 0, total, yes) for total in C.VOTE_TOTALS for yes in range(C.YES_MIN, total + 1)]


def amount_settings():
    out = []
    for amounts in itertools.product((1, 2, 3, 5), repeat=2):
        out += [("mengen", amounts, T, 3, 2) for T in range(1, sum(amounts) + 3)]
    for amounts in itertools.product((1, 2, 5), repeat=3):
        out += [("mengen", amounts, T, 3, 2) for T in range(1, sum(amounts) + 2)]
    out += [("mengen", (50, 45, 5), T, 3, 2) for T in (1, 50, 51, 52, 55, 96, 100, 101, 300)]
    rng = mur_rng.SplitMix64(70)
    for _ in range(700):
        n = 2 + rng.below(5)
        amounts = tuple(1 + rng.below(50) for _ in range(n))
        threshold = 1 + rng.below(sum(amounts) + 5)
        out.append(("mengen", amounts, min(threshold, C.THRESHOLD_MAX), 3, 2))
    return out


SETTINGS = fixed_settings() + vote_settings() + amount_settings()


def check_main(settings):
    names, occurs, values = independent_values(settings)
    cm = build(settings)
    kind, text = ev.verdict_main(cm)
    n = len(names)
    assert cm.occurs == occurs and list(cm.names) == names
    index = {name: i for i, name in enumerate(names)}
    if not occurs:
        assert text == ev.NOTHING
        assert ev.extra_lines(cm, settings[1], settings[2]) == []
        return "nichts"
    pairs = list(itertools.combinations(range(n), 2))
    reversal = any(O.sign(values[a][i] - values[a][j]) * O.sign(values[b][i] - values[b][j]) < 0
                   for a, b in itertools.combinations(values, 2) for i, j in pairs)
    different = any(len({O.sign(values[m][i] - values[m][j]) for m in values}) > 1 for i, j in pairs)
    identical = values["butfor"] == values["grad"] == values["shapley"] == values["banzhaf"]
    nonzero = [i for i in range(n) if values["shapley"][i] > 0]
    if text.startswith("Der Verantwortungsgrad setzt"):
        assert reversal
        m = re.match(r"Der Verantwortungsgrad setzt (.+?) vor (.+?) \(näher am Kippen\), (.+?) (setzen|setzt) (.+?) vor (.+?)(?: \(gibt öfter den Ausschlag\))?\. ", text)
        a, b = index[m.group(1)], index[m.group(2)]
        assert values["grad"][a] > values["grad"][b]
        for word in re.split(r" und ", m.group(3)):
            key = MEASURE_WORDS[word]
            assert values[key][b] > values[key][a]
        assert (m.group(5), m.group(6)) == (names[b], names[a])
        assert ("gibt öfter den Ausschlag" in text) == (values["banzhaf"][b] > values["banzhaf"][a])
        assert "Kein Maß ist falsch" in text
        return "umkehr"
    assert not reversal
    if text.startswith("Kein Maß widerspricht"):
        assert different
        m = re.match(r"Kein Maß widerspricht einem anderen\. (?:Der|Das) (.+?) trennt (.+?) und (.+?), (?:der|das) (.+?) bewertet beide gleich\.", text)
        split, flat = MEASURE_WORDS[m.group(1)], MEASURE_WORDS[m.group(4)]
        a, b = index[m.group(2)], index[m.group(3)]
        assert values[split][a] != values[split][b] and values[flat][a] == values[flat][b]
        return "gleichstand"
    assert not different
    if text.startswith("Alle Maße sehen die Ursachen gleich"):
        assert all(len(set(values[m])) == 1 for m in values)
        assert len({values[m][0] for m in values}) > 1                  # die Zahlen unterscheiden sich wirklich
        assert len(nonzero) > 1
        return "symmetrie"
    if text.startswith("Alle vier Maße geben hier dieselben Zahlen"):
        assert identical and len(nonzero) == 1
        only = nonzero[0]
        assert text.endswith(f"{names[only]} 1, alle anderen 0.") and values["grad"][only] == 1
        assert all(values[m][i] == int(i == only) for m in values for i in range(n))
        return "allein"
    assert text == "Alle vier Maße ordnen gleich; verschieden sind die Beträge."
    assert not identical
    assert len({tuple(values[m]) for m in values}) > 1
    return "betraege"


def check_extras(settings):
    names, occurs, values = independent_values(settings)
    cm = build(settings)
    lines = ev.extra_lines(cm, settings[1], settings[2])
    if not occurs:
        assert lines == []
        return
    but = [i for i in range(len(names)) if values["butfor"][i]]
    null = [names[i] for i in range(len(names)) if values["shapley"][i] == 0]
    total = sum(values["grad"])
    seen = set()
    for line in lines:
        if line.startswith("Keine But-for-Ursache"):
            assert not but
            seen.add("butfor")
        elif line.startswith("Genau eine Ursache ist but-for"):
            assert len(but) == 1 and line.endswith(f"{names[but[0]]}.")
            seen.add("butfor")
        elif line.endswith("Ursachen sind but-for."):
            assert len(but) == int(line.split()[0]) >= 2
            seen.add("butfor")
        elif "in allen Maßen 0" in line:
            assert null and line.startswith(ev.und(null))
            assert ("hat" in line) == (len(null) == 1)
            seen.add("null")
        elif line.startswith("Die Grade summieren sich"):
            assert total > 1 and f"auf {ev.frac(total)}." in line
            seen.add("summe")
        else:
            assert line == "45 und 5 gelten gleich, weil bei Schwelle 51 jede von beiden neben den 50 allein reicht und es nur „ganz da oder ganz weg“ gibt."
            assert settings[0] == "mengen" and settings[1] == (50, 45, 5) and settings[2] == 51
            assert values["grad"][1] == values["grad"][2] and values["shapley"][1] == values["shapley"][2]
            assert 50 + 45 >= 51 and 50 + 5 >= 51 and 50 < 51 and 45 + 5 < 51
            other = independent_values(("mengen", (50, 45, 5), 56, 3, 2))[2]        # nur „ganz oder gar nicht“ genügt nicht
            assert other["grad"][1] != other["grad"][2]
            seen.add("45")
    assert "butfor" in seen and ("null" in seen) == bool(null) and ("summe" in seen) == (total > 1)
    assert ("45" in seen) == (settings[0] == "mengen" and settings[1] == (50, 45, 5) and settings[2] == 51)


def test_hauptverdikt_im_ganzen_raster():
    cases = {check_main(s) for s in SETTINGS}
    assert cases == {"nichts", "umkehr", "gleichstand", "symmetrie", "allein", "betraege"}     # jeder Zweig kommt im Raster vor


def test_zusatzzeilen_im_ganzen_raster():
    for settings in SETTINGS:
        check_extras(settings)


def test_umkehr_nur_bei_sechs_ursachen():
    for settings in SETTINGS:
        if ev.main_case(build(settings)) == "umkehr":
            assert settings[0] == "sechs"


# --- Experiment 2: Ursachenpaare -----------------------------------------------------------------------------------------------------------

def check_pair(settings, i, j):
    names, occurs, values = independent_values(settings)
    cm = build(settings)
    kind, text = ev.verdict_pair(cm, i, j)
    if not occurs:
        assert text == ev.NOTHING
        return "nichts"
    signs = {m: O.sign(values[m][i] - values[m][j]) for m in values}
    if "sind gleich" in text:
        assert cm.rows[i] == cm.rows[j] and all(s == 0 for s in signs.values())
        assert text.endswith(f"Keines der vier Maße kann {names[i]} und {names[j]} trennen.")
        return "gleich"
    if "Keines der vier Maße kann" in text:
        m = re.search(r"Die Zeile von (.+?) ist in jeder Spalte mindestens so groß wie die von (.+?): Keines der vier Maße kann (.+?) vor (.+?) setzen\.", text)
        big, small = m.group(1), m.group(2)
        assert (m.group(3), m.group(4)) == (small, big)
        b, s = names.index(big), names.index(small)
        assert {b, s} == {i, j}
        assert all(x >= y for x, y in zip(cm.rows[b], cm.rows[s]))
        assert all(values[key][b] >= values[key][s] for key in values)
        return "dominanz"
    assert "kreuzen sich" in text
    reversing = {frozenset((a, b)) for a, b in itertools.combinations(values, 2) if signs[a] * signs[b] < 0}
    if "dreht kein Maßpaar" in text:
        assert not reversing
        return "kreuzen ohne Umkehr"
    listed = set()
    for first, f1, f2, second, s1, s2 in re.findall(r"([\wü-]+) \((.+?) vor (.+?)\) gegen ([\wü-]+) \((.+?) vor (.+?)\)", text):
        a, b = MEASURE_WORDS[first], MEASURE_WORDS[second]
        assert values[a][names.index(f1)] > values[a][names.index(f2)]
        assert values[b][names.index(s1)] > values[b][names.index(s2)]
        assert (f1, f2) == (s2, s1)
        listed.add(frozenset((a, b)))
    assert listed == reversing and reversing
    return "umkehr"


def test_paarverdikt_im_raster_und_kreuzen_ohne_umkehr_kommt_nicht_vor():
    seen = set()
    for settings in fixed_settings() + vote_settings() + amount_settings()[::5]:
        n = len(independent_values(settings)[0])
        pairs = [(0, 1), (1, 0), (n - 1, 0)] if settings[0] == "abstimmung" else list(itertools.permutations(range(n), 2))
        for i, j in pairs:
            seen.add(check_pair(settings, i, j))
    assert seen == {"nichts", "gleich", "dominanz", "umkehr"}


def test_zaehlverdikt_fuer_jedes_n():
    counts = ev.load_counts()
    for n in range(C.COUNT_N_MIN, C.COUNT_N_MAX + 1):
        kind, text = ev.verdict_count(n, counts)
        if n <= 5:
            assert kind == "success" and "keine Umkehr" in text and ev.integer(counts[n]["funktionen"]) in text
            assert sum(counts[n]["umkehr"].values()) == 0
        else:
            assert kind == "warning"
            for number in ("746 820", "7 828 352", "609 810"):
                assert number in text
            assert "Shapley gegen Banzhaf in keiner" in text and counts[n]["umkehr"]["shapley/banzhaf"] == 0
            assert "But-for kehrt sich mit keinem" in text and all(counts[n]["umkehr"][f"butfor/{m}"] == 0 for m in ("grad", "shapley", "banzhaf"))
            assert "keine Häufigkeit in Anwendungen" in text


# --- Experiment 3 ---------------------------------------------------------------------------------------------------------------------------

STORIES = [("zwei", t) for t in itertools.product((True, False), repeat=2)] + [("team", (True, True))]


@pytest.mark.parametrize("story, throws", STORIES)
def test_vorrangverdikt_in_jeder_stellung(story, throws):
    pre = ev.preemption(story, throws)
    occurred = story == "team" or any(throws)
    assert pre.occurred == occurred
    for form, version in itertools.product(("grob", "fein"), CA.VERSIONS):
        kind, text = ev.verdict_preemption(pre, form, version)
        if not occurred:
            assert "Kein Ausgang zu erklären" in text
            continue
        world = O.stone_world(int(throws[0]), int(throws[1]), form) if story == "zwei" else O.team_world(form)
        players = ["ST", "BT"] if story == "zwei" else ["A", "B", "C"]
        truth = {p: (O.modified_grade(world, p) if version == "2015" else O.pearl_grade(world, p, version == "2005")) for p in players}
        game = ([O.stone_world(int(throws[0]) if s & 1 else 0, int(throws[1]) if s & 2 else 0, form).actual["Y"] for s in range(4)]
                if story == "zwei" else [O.team_world(form).run({p: int(bool(s >> i & 1)) for i, p in enumerate(players)})["Y"] for s in range(8)])
        shapley = O.shapley_orders(len(players), game)
        butfor = {p: world.run({p: 0})["Y"] == 0 and world.actual[p] == 1 for p in players}
        if story == "zwei" and sum(throws) == 1:
            who = "ST" if throws[0] else "BT"
            other = "BT" if throws[0] else "ST"
            assert f"Nur {CA.THROWER_NAMES[who]} wirft" in text and ("Grad 1 für sie" if who == "ST" else "Grad 1 für ihn") in text
            for f2, v2 in itertools.product(("grob", "fein"), CA.VERSIONS):
                w2 = O.stone_world(int(throws[0]), int(throws[1]), f2)
                g2 = {p: (O.modified_grade(w2, p) if v2 == "2015" else O.pearl_grade(w2, p, v2 == "2005")) for p in players}
                assert g2[who] == 1 and g2[other] == 0
        elif story == "zwei" and form == "grob":
            assert truth == {"ST": Fr(1, 2), "BT": Fr(1, 2)} and not any(butfor.values()) and "beide Grad 1/2" in text and "keiner ist but-for" in text
        elif story == "zwei":
            m = re.search(r"Suzy ([\d/]+), Billy ([\d/]+)\.", text)
            assert (Fr(m.group(1)), Fr(m.group(2))) == (truth["ST"], truth["BT"]) and f"HP {version}" in text
            if version == "2015":
                assert truth == {"ST": Fr(1, 2), "BT": 0} and f"Die {m.group(1)} zählt die festgehaltene Variable" in text
                causes = O.modified_causes(world)
                assert all("BT" not in X for X in causes) and causes[frozenset({"ST"})] == 1
            else:
                assert truth == {"ST": 1, "BT": 0} and "Den Unterschied macht die Variable ‚Billy trifft‘" in text
        elif form == "grob":
            assert len(set(truth.values())) == 1 and f"je {ev.frac(truth['A'])}" in text
            assert shapley[1] > shapley[0] == shapley[2] and f"({ev.frac(shapley[1])} gegen je {ev.frac(shapley[0])})" in text
            assert "Ein Unterschied, aber keine Umkehr" in text
        else:
            assert truth["A"] == truth["C"] > truth["B"] == 0 and shapley[1] > shapley[0] == shapley[2]
            assert f"setzt A und C ({ev.frac(truth['A'])}) vor B (0)" in text
            assert f"Shapley setzt B ({ev.frac(shapley[1])}) vor A und C (je {ev.frac(shapley[0])})" in text and "Umkehr mit drei Ursachen" in text


# --- Experiment 4: ganzes q-Raster ----------------------------------------------------------------------------------------------------------

GRID = list(range(C.Q_MIN, C.Q_MAX + 1, C.Q_STEP))


SUM_SENTENCE = re.compile(r"Summe der Einzelanteile: (\d+,\d+) %, also (über|genau|unter) 100 %\. "
                          r"Gleichbedeutend: Im Mittel hat ein Fall mit Y (\d+,\d+) But-for-Ursachen\.")


def check_sum_text(text, total):
    """Wort und beide angezeigten Zahlen liegen auf derselben Seite wie die wahre Summe; beide Zahlen sind dieselbe richtige Rundung."""
    percent, word, count = SUM_SENTENCE.fullmatch(text).groups()
    shown, shown_count = Fr(percent.replace(",", ".")), Fr(count.replace(",", "."))
    side = O.sign(total - 1)
    assert word == {1: "über", 0: "genau", -1: "unter"}[side]
    assert O.sign(shown - 100) == side and O.sign(shown_count - 1) == side, (text, total)
    assert shown_count * 100 == shown
    assert abs(shown - 100 * total) <= Fr(1, 2 * 10 ** len(percent.split(",")[1]))


def check_population(model, percents):
    view = ev.population(model, percents)
    dist = O.independent([Fr(p, 100) for p in percents[: view.n]])
    p, single, averaged = O.population_direct(view.n, view.table, dist)
    all_case = O.shapley_orders(view.n, list(view.table))
    kind, text = ev.verdict_population(view)
    total = sum(single)
    check_sum_text(ev.verdict_sum(view)[1], total)
    if model == "und":
        assert single == [1, 1] and averaged == [Fr(1, 2), Fr(1, 2)]
        assert "100 % + 100 % = 200 %" in text and "gemittelt je 50 %" in text
        return "und"
    if model == "oder":
        qa, qb = percents[0], percents[1]
        assert total < 1 and "unter 100 %" in text
        assert Fr(re.search(r"liegt bei (\d+,\d+) %", text).group(1).replace(",", ".")) < 100
        if qa == qb:
            assert single[0] == single[1] and averaged[0] == averaged[1] and "kein Unterschied zwischen A und B" in text
        else:
            ahead = 0 if qa > qb else 1
            assert single[ahead] > single[1 - ahead] and averaged[ahead] > averaged[1 - ahead]
            assert f"häufigere Ursache, {'AB'[ahead]}, liegt in beiden Bevölkerungsmaßen vorn" in text
        return "oder"
    assert single[1] == single[2] and averaged[1] == averaged[2]
    assert (total > 1) == (percents[0] < 50) and (total == 1) == (percents[0] == 50)
    if text.startswith("A liegt in beiden"):
        assert single[0] > single[1] and averaged[0] > averaged[1] and all_case[0] > all_case[1]
        return "a_vorn"
    if text.startswith("Die zwei Bevölkerungsmaße widersprechen"):
        assert single[1] > single[0] and averaged[0] > averaged[1]
        return "widerspruch"
    if text.startswith("Über alle Fälle"):
        assert single[1] > single[0] and averaged[1] > averaged[0] and all_case[0] > all_case[1]
        without = sum((q for x, q in dist.items() if view.table[x] and not x & 1), Fr(0)) / p
        assert f"{ev.pct(without)} ohne A" in text
        return "bc_vorn"
    if "Einzeln entfernt liegen A, B und C gleichauf" in text:
        assert single[0] == single[1] == single[2] and averaged[0] > averaged[1] and f"(je {ev.pct(single[0])})" in text
        return "grenze_einzeln"
    assert "Gemittelt liegen A, B und C gleichauf" in text
    assert averaged[0] == averaged[1] == averaged[2] and single[1] > single[0] and f"(je {ev.pct(averaged[0])})" in text
    return "grenze_gemittelt"


def test_bevoelkerungsverdikt_auf_dem_ganzen_raster_a_oder_b_und_c():
    seen = {check_population("a_oder_bc", (a, b, c)) for a in GRID for b in GRID for c in GRID}
    assert seen == {"a_vorn", "widerspruch", "bc_vorn", "grenze_einzeln", "grenze_gemittelt"}


@pytest.mark.parametrize("model", ["und", "oder"])
def test_bevoelkerungsverdikt_auf_dem_ganzen_raster_zwei_ursachen(model):
    for a in GRID:
        for b in GRID:
            check_population(model, (a, b, 50))


# --- Kernfragen ------------------------------------------------------------------------------------------------------------------------------

def test_kernfragen_im_raster():
    for settings in fixed_settings() + vote_settings() + amount_settings()[::7]:
        names, occurs, values = independent_values(settings)
        cm = build(settings)
        for i in range(len(names)):
            butfor_text = ev.question_butfor(cm, i)[1]
            grade_text = ev.question_grade(cm, i)[1]
            share_text = ev.question_share(cm, i)[1]
            if not occurs:
                assert butfor_text == grade_text == share_text == ev.NOTHING
                continue
            assert butfor_text.startswith("Ja:" if values["butfor"][i] else "Nein:") and names[i] in butfor_text
            grade = values["grad"][i]
            if grade == 0:
                assert grade_text.startswith("In keiner Lage")
            elif grade == 1:
                assert grade_text.startswith("Keine:") and "Grad 1." in grade_text
            else:
                k = grade.denominator - 1                       # Grad = 1 / (1 + k)
                lead = ("Mindestens eine andere Ursache muss fehlen, und zwar eine passende;" if k == 1
                        else f"Mindestens {k} andere Ursachen müssen fehlen, und zwar passend gewählte;")
                assert grade_text.startswith(lead) and grade_text.endswith(f"Grad 1/{k + 1}.")
            assert f"{names[i]} {ev.frac(values['shapley'][i])} (" in share_text and "zusammen ergeben 1." in share_text
            assert f"Roher Banzhaf-Wert: {ev.frac(values['banzhaf'][i])}" in share_text


@pytest.mark.parametrize("model", list(ev.POPULATION_MODELS))
def test_kernfrage_4_auf_dem_ganzen_raster(model):
    """Zahlen je Stellung; der Satz zur Reichweite der Übereinstimmung wird gegen alle übereinstimmenden Stellungen desselben Modells gehalten."""
    third = GRID if model == "a_oder_bc" else [50]
    grid = list(itertools.product(GRID, GRID, third))
    agreeing = {}
    for percents in grid:
        view = ev.population(model, percents)
        dist = O.independent([Fr(x, 100) for x in percents[: view.n]])
        _, single, averaged = O.population_direct(view.n, view.table, dist)
        case = O.shapley_orders(view.n, list(view.table))[0]
        kind, text = ev.question_population(view)
        assert f"Fall-Shapley-Wert {ev.frac(case)}" in text
        assert f"{ev.frac(averaged[0])} ({ev.pct(averaged[0])})" in text and f"{ev.frac(single[0])} ({ev.pct(single[0])})" in text
        if case == averaged[0]:
            assert "stimmen hier überein" in text and kind == "info"
            agreeing[percents] = text
        else:
            assert "stimmen hier überein" not in text and "eine andere als die für alle Fälle" in text and kind == "warning"
    assert len(agreeing) == {"und": 361, "oder": 19, "a_oder_bc": 3}[model]
    everywhere = len(agreeing) == len(grid)
    equal_frequencies = list(agreeing) == [q for q in grid if q[0] == q[1]]
    for text in agreeing.values():
        assert ("bei jeder Häufigkeit" in text) == everywhere, text
        assert ("bei q_A = q_B" in text) == equal_frequencies, text
        assert ("nicht allgemein" in text) == (not everywhere and not equal_frequencies), text
