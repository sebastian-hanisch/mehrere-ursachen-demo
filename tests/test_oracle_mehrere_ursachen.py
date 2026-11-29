"""Orakel: jeder Kern gegen einen anderen Rechenweg (tests/oracle_helpers.py benutzt weder Kipptabelle noch die Ursachensuche der Demo)."""

import itertools
import math
from fractions import Fraction as Fr

import pytest

import mur_causality as CA
import mur_evaluation as ev
import mur_models as M
import mur_population as PO
import mur_rng
import mur_swing as S
import oracle_helpers as O


def F(*xs):
    return [Fr(x) for x in xs]


# --- Kipptabelle und vier Maße ----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_vier_masse_gegen_reihenfolgen_blockiermengen_und_zaehlung(n):
    for t in O.nonconstant_monotone(n):
        values = S.measures(n, t)
        assert values["shapley"] == O.shapley_orders(n, t)
        assert values["banzhaf"] == O.banzhaf_count(n, t)
        assert values["grad"] == O.min_blocking_grade(n, t)
        assert values["butfor"] == O.butfor_direct(n, t)


def test_vier_masse_fuer_n5_ueber_alle_funktionen():
    for t in O.nonconstant_monotone(5):
        values = S.measures(5, t)
        assert values["shapley"] == O.shapley_subsets(5, t)
        assert values["banzhaf"] == O.banzhaf_count(5, t)
        assert values["grad"] == O.min_blocking_grade(5, t)


def test_birnbaum_polynom_gibt_banzhaf_bei_ein_halb_und_shapley_als_integral():
    """Strukturelle Birnbaum-Importanz bei p = 1/2 = roher Banzhaf-Wert; ihr Integral über p = Shapley (alle monotonen Funktionen mit 3 und 4 Ursachen)."""
    def poly(n, t, i, value):
        coeff = [0] * n
        for x in range(1 << n):
            if (x >> i & 1) != value or not t[x]:
                continue
            s = bin(x).count("1") - value
            m = n - 1 - s
            for k in range(m + 1):
                coeff[s + k] += (-1) ** k * math.comb(m, k)
        return coeff

    for n in (3, 4):
        for t in O.nonconstant_monotone(n):
            values = S.measures(n, t)
            for i in range(n):
                diff = [a - b for a, b in zip(poly(n, t, i, 1), poly(n, t, i, 0))]
                assert sum(Fr(d, 2 ** e) for e, d in enumerate(diff)) == values["banzhaf"][i]
                assert sum(Fr(d, e + 1) for e, d in enumerate(diff)) == values["shapley"][i]


def test_abstimmung_geschlossene_formel_gegen_aufzaehlung_bis_9_stimmen():
    for total in (3, 5, 7, 9):
        need = total // 2 + 1
        for yes in range(1, total + 1):
            table = tuple(int(bin(s).count("1") >= need) for s in range(1 << yes))
            expected = S.swing_rows(yes, table)
            assert M.vote_rows(total, yes) == expected, (total, yes)
            cm = M.vote_model(total, yes)
            assert cm.occurs == bool(table[-1])
            if cm.occurs:
                values = ev.values(cm)
                assert values["shapley"] == O.shapley_subsets(yes, table)
                assert values["grad"] == O.min_blocking_grade(yes, table)
                assert len(S.minimal_blocking_sets(yes, table)) == math.comb(yes, yes - need + 1)
                assert len(S.minimal_sufficient_sets(yes, table)) == math.comb(yes, need)
                smallest = M.vote_smallest_blocking(total, yes, 0)
                assert smallest in S.minimal_blocking_sets(yes, table) and smallest & 1


# --- Fassungen im flachen Fall ---------------------------------------------------------------------------------------------------------

def test_drei_fassungen_flach_alle_da_gleich_der_leseregel_727_paare():
    """Vollsuche der Demo und die Quantoren-Suche des Orakels geben im flachen Fall den Grad aus den minimalen Blockiermengen."""
    pairs = 0
    for n in (1, 2, 3, 4):
        for t in O.nonconstant_monotone(n):
            model = CA.Model({f"x{i}": 1 for i in range(n)},
                             [("Y", lambda v, t=t, n=n: t[sum(v[f"x{i}"] << i for i in range(n))])], {})
            causes = CA.causes_2015(model)
            reading = O.min_blocking_grade(n, t)
            for i in range(n):
                got = (CA.grade_pearl(model, f"x{i}", False).grade, CA.grade_pearl(model, f"x{i}", True).grade,
                       CA.grade_2015(model, causes, f"x{i}").grade)
                assert got == (reading[i],) * 3, (n, t, i)
                pairs += 1
    assert pairs == 727


def test_ohne_das_wort_minimal_ist_die_leseregel_in_98_von_727_paaren_falsch():
    wrong, functions = 0, set()
    for n in (1, 2, 3, 4):
        for t in O.nonconstant_monotone(n):
            for i, (lit, right) in enumerate(zip(O.literal_blocking_grade(n, t), O.min_blocking_grade(n, t))):
                if lit != right:
                    wrong += 1
                    functions.add((n, t))
    assert (wrong, len(functions)) == (98, 67)
    t = S.threshold_table((8, 2), 5)
    assert O.literal_blocking_grade(2, t)[1] == Fr(1, 2) and O.min_blocking_grade(2, t)[1] == 0 and S.measures(2, t)["grad"] == F(1, 0)


def test_fehlende_ursachen_2005_und_2015_wie_minimale_blockiermengen_2001_oft_hoeher():
    """Flach, monoton, einige Ursachen fehlen: Fassung 2001 gibt in 306 von 2933 Paaren anwesender Ursachen mehr; fehlende haben immer 0."""
    present_pairs = higher = absent_pairs = 0
    for n in (2, 3, 4):
        for t in O.nonconstant_monotone(n):
            for ctx in range(1, (1 << n) - 1):
                if not t[ctx]:
                    continue
                model = CA.Model({f"x{i}": ctx >> i & 1 for i in range(n)},
                                 [("Y", lambda v, t=t, n=n: t[sum(v[f"x{i}"] << i for i in range(n))])], {})
                causes = CA.causes_2015(model)
                expected = O.min_blocking_grade(n, t, present=ctx)
                for i in range(n):
                    g01 = CA.grade_pearl(model, f"x{i}", False).grade
                    g05 = CA.grade_pearl(model, f"x{i}", True).grade
                    g15 = CA.grade_2015(model, causes, f"x{i}").grade
                    if ctx >> i & 1:
                        present_pairs += 1
                        assert g05 == g15 == expected[i] and g01 >= g05
                        higher += g01 > g05
                    else:
                        absent_pairs += 1
                        assert g01 == g05 == g15 == 0
    assert (higher, present_pairs, absent_pairs) == (306, 2933, 1885)


def test_beispiel_2001_gegen_2005_und_2015():
    """Y = (x0 und x1) oder x2, x0 fehlt: x1 hat nach 2001 Grad 1/3, nach 2005 und 2015 Grad 0."""
    t = S.truth_table(3, lambda a, b, c: (a and b) or c)
    world, names = O.flat_world(3, t, 0b110)
    assert [O.pearl_grade(world, "x1", False), O.pearl_grade(world, "x1", True), O.modified_grade(world, "x1")] == F("1/3", 0, 0)
    assert [O.pearl_grade(world, "x2", False), O.pearl_grade(world, "x2", True), O.modified_grade(world, "x2")] == F(1, 1, 1)


# --- Vorrang: Suche der Demo gegen Quantoren-Orakel --------------------------------------------------------------------------------------

def oracle_grades(world, names):
    return {version: {x: (O.modified_grade(world, x) if version == "2015" else O.pearl_grade(world, x, version == "2005")) for x in names}
            for version in CA.VERSIONS}


@pytest.mark.parametrize("throws", [(1, 1), (1, 0), (0, 1)])
@pytest.mark.parametrize("form", ["grob", "fein"])
def test_steinwurf_alle_fassungen_gegen_orakel(throws, form):
    world = O.stone_world(*throws, form)
    pre = ev.preemption("zwei", throws)
    expected = oracle_grades(world, ["ST", "BT"])
    for version in CA.VERSIONS:
        for p in ("ST", "BT"):
            assert pre.forms[form].grades[version][p].grade == expected[version][p], (version, p)
    game = [O.stone_world(throws[0] if s & 1 else 0, throws[1] if s & 2 else 0, form).actual["Y"] for s in range(4)]
    assert list(pre.forms[form].shapley) == O.shapley_orders(2, game)
    assert list(pre.forms[form].banzhaf) == O.banzhaf_count(2, game)


@pytest.mark.parametrize("form", ["grob", "fein"])
def test_team_alle_fassungen_gegen_orakel_und_handwerte(form):
    world = O.team_world(form)
    pre = ev.preemption("team")
    expected = oracle_grades(world, ["A", "B", "C"])
    for version in CA.VERSIONS:
        assert [pre.forms[form].grades[version][p].grade for p in "ABC"] == [expected[version][p] for p in "ABC"]
    assert list(pre.forms[form].shapley) == F("1/6", "2/3", "1/6") and list(pre.forms[form].banzhaf) == F("1/4", "3/4", "1/4")
    hand = {"grob": {"2001": F("1/2", "1/2", "1/2"), "2005": F("1/2", "1/2", "1/2"), "2015": F("1/2", "1/2", "1/2")},
            "fein": {"2001": F(1, 0, 1), "2005": F(1, 0, 1), "2015": F("1/2", 0, "1/2")}}
    for version in CA.VERSIONS:
        assert [expected[version][p] for p in "ABC"] == hand[form][version]


def test_handwerte_steinwurf_und_minimale_ursachen_2015():
    pre = ev.preemption("zwei")
    hand = {"grob": {"2001": F("1/2", "1/2"), "2005": F("1/2", "1/2"), "2015": F("1/2", "1/2")},
            "fein": {"2001": F(1, 0), "2005": F(1, 0), "2015": F("1/2", 0)}}
    for form in ("grob", "fein"):
        for version in CA.VERSIONS:
            assert [pre.forms[form].grades[version][p].grade for p in ("ST", "BT")] == hand[form][version]
    assert pre.forms["grob"].causes2015 == ((("ST", "BT"), ()),)
    assert set(pre.forms["fein"].causes2015) == {(("ST",), ("BH",)), (("SH",), ("BH",))}
    assert {X: size for X, size in O.modified_causes(O.stone_world(1, 1, "fein")).items()} == {frozenset({"ST"}): 1, frozenset({"SH"}): 1}


def test_den_unterschied_macht_billy_trifft():
    """Nur „Suzy trifft“ im Modell ändert nichts (1/2, 1/2); nur „Billy trifft“ gibt schon Suzy 1 und Billy 0 (HP 2005)."""
    only_sh, only_bh = O.stone_world(1, 1, "nur_sh"), O.stone_world(1, 1, "nur_bh")
    assert [O.pearl_grade(only_sh, x, True) for x in ("ST", "BT")] == F("1/2", "1/2")
    assert [O.pearl_grade(only_bh, x, True) for x in ("ST", "BT")] == F(1, 0)


def test_billys_stein_trifft_nur_in_diesem_fall_nicht():
    assert CA.stone(1, 1, True).actual["BH"] == 0
    assert CA.stone(0, 1, True).actual["BH"] == 1                     # ohne Suzys Wurf trifft er


def test_zeugen_stimmen_mit_ihrer_formel():
    for story in ("zwei", "team"):
        pre = ev.preemption(story)
        for form in ("grob", "fein"):
            for version in CA.VERSIONS:
                for graded in pre.forms[form].grades[version].values():
                    w = graded.witness
                    if graded.grade == 0:
                        assert w is None
                    elif version == "2015":
                        assert graded.grade == Fr(1, len(w.cause) + len(w.setting))
                    else:
                        assert graded.grade == Fr(1, 1 + len(w.changed))


# --- gesperrte Welt ---------------------------------------------------------------------------------------------------------------------

def locked_allowed(v):
    return O.LOCKED(v)


def test_gesperrte_welt_nach_2001_und_2005_suzy_ein_halb_billy_null():
    world = O.stone_world(1, 1, "fein", locked_allowed)
    for updated in (False, True):
        assert [O.pearl_grade(world, x, updated) for x in ("ST", "BT")] == F("1/2", 0)
        model = CA.stone(1, 1, True)
        assert [CA.grade_pearl(model, x, updated, locked_allowed).grade for x in ("ST", "BT")] == F("1/2", 0)


def test_gesperrte_welt_nach_2015_billy_ein_halb_als_teil_der_ursache():
    """Sonderfall HP 2015: Die Sperre trifft genau die Welt, in der „Billy trifft“ auf dem Ist-Wert festgehalten ist und Suzy nicht wirft. Damit ist
    {Suzy wirft} allein keine Ursache mehr; {Suzy wirft, Billy wirft} wird minimal, und auch Billy bekommt 1/2 (anders als nach 2001/2005). {Suzy trifft}
    mit W = {Billy trifft} bleibt, weil dort Suzy wirft. Eigene Übertragung der Sperre, in keiner gelesenen Quelle für 2015 definiert."""
    forbidden_witness = O.stone_world(1, 1, "fein").run({"ST": 0, "BH": 0})
    assert not locked_allowed(forbidden_witness)
    model = CA.stone(1, 1, True)
    causes = CA.causes_2015(model, locked_allowed)
    assert set(causes) == {(("SH",), ("BH",)), (("ST", "BT"), ())}
    world = O.stone_world(1, 1, "fein", locked_allowed)
    assert set(O.modified_causes(world)) == {frozenset({"SH"}), frozenset({"ST", "BT"})}
    assert [CA.grade_2015(model, causes, x).grade for x in ("ST", "BT")] == F("1/2", "1/2")
    assert [O.modified_grade(world, x) for x in ("ST", "BT")] == F("1/2", "1/2")


def test_gesperrte_welt_andere_lesart_der_sperre_ohne_billy_wirft_in_w_aendert_nichts():
    """Verlangt man nur, dass die gesetzte Teilbelegung zu einer zulässigen Welt ergänzbar ist, und darf „Billy wirft“ außerhalb von W bleiben, so ist
    W = {Billy trifft} weiter erlaubt (Billy könnte auch nicht werfen): Suzy hätte nach 2001 und 2005 weiter Grad 1; HP 2015 bliebe bei 1/2 und 0."""
    world = O.stone_world(1, 1, "fein", locked_allowed)
    assert [O.pearl_grade(world, "ST", False, reading="teilbelegung"), O.pearl_grade(world, "ST", True, reading="teilbelegung")] == F(1, 1)
    assert [O.modified_grade(world, x, reading="teilbelegung") for x in ("ST", "BT")] == F("1/2", 0)


def test_gesperrte_welt_andere_lesart_mit_billy_wirft_in_w_gibt_ein_halb():
    """Muss „Billy wirft“ mit in W stehen, ist die Teilbelegung „Suzy wirft nicht, Billy wirft, Billy trifft nicht“ selbst verboten: Suzy 1/2."""
    world = O.stone_world(1, 1, "fein", locked_allowed)
    for updated in (False, True):
        assert O.pearl_grade(world, "ST", updated, reading="teilbelegung", in_w=("BT",)) == Fr(1, 2)
    free = O.stone_world(1, 1, "fein")
    assert O.pearl_grade(free, "ST", False, in_w=("BT",)) == 1                  # ohne Sperre bleibt es bei 1


# --- Literaturwerte ---------------------------------------------------------------------------------------------------------------------

def test_literatur_abstimmung_und_steinwurf():
    """Chockler/Halpern: 11:0 gibt jeder Stimme 1/6, 6:5 jeder Ja-Stimme 1 (Beispiel 3.3); Steinwurf mit Treffer-Variablen Suzy 1, bei gesperrter Welt 1/2
    (Beispiel 3.4). Im groben Modell wird nur Suzys 1/2 geprüft."""
    assert ev.values(M.vote_model(11, 11))["grad"] == [Fr(1, 6)] * 11
    assert ev.values(M.vote_model(11, 6))["grad"] == [Fr(1)] * 6
    assert sum(ev.values(M.vote_model(11, 11))["grad"]) == Fr(11, 6) and sum(ev.values(M.vote_model(11, 6))["grad"]) == 6
    assert CA.grade(CA.stone(1, 1, True), "ST", "2001").grade == 1
    assert CA.grade(CA.stone(1, 1, True), "ST", "2001", locked_allowed).grade == Fr(1, 2)
    assert CA.grade(CA.stone(1, 1, False), "ST", "2001").grade == Fr(1, 2)


def test_abstimmung_6_zu_5_haengt_am_spielerkreis():
    six_yes = ev.values(M.vote_model(11, 6))
    assert six_yes["banzhaf"][0] == Fr(1, 32)
    all_voters = tuple(int(bin(s).count("1") >= 6) for s in range(1 << 11))
    values = S.measures(11, all_voters)
    assert values["banzhaf"][0] == Fr(63, 256) and values["shapley"][0] == Fr(1, 11)
    assert O.banzhaf_count(11, all_voters)[0] == Fr(63, 256)


@pytest.mark.parametrize("total, yes", [(3, 2), (5, 3), (5, 4), (7, 5)])
def test_nein_stimmen_haben_in_allen_fassungen_grad_0_und_aendern_den_grad_der_ja_stimmen_nicht(total, yes):
    """Nimmt man die Nein-Stimmen als fehlende Ursachen ins Modell, haben sie nach HP 2001, 2005 und 2015 Grad 0; die Ja-Stimmen behalten den Grad aus dem
    Modell nur mit Ja-Stimmen."""
    need = total // 2 + 1
    table = tuple(int(bin(s).count("1") >= need) for s in range(1 << total))
    context = (1 << yes) - 1
    world, names = O.flat_world(total, table, context)
    expected = ev.values(M.vote_model(total, yes))["grad"][0]
    for index in (0, yes):                                   # eine Ja-Stimme und eine Nein-Stimme
        got = [O.pearl_grade(world, names[index], False), O.pearl_grade(world, names[index], True), O.modified_grade(world, names[index])]
        assert got == ([expected] * 3 if index < yes else [0] * 3), (total, yes, index)


def test_abstimmung_11_zu_0_nach_2015_ist_eine_stimme_teil_einer_ursache():
    table = tuple(int(bin(s).count("1") >= 6) for s in range(1 << 11))
    assert len(S.minimal_blocking_sets(11, table)) == math.comb(11, 6) == 462
    assert all(m.bit_count() == 6 for m in S.minimal_blocking_sets(11, table))


# --- alle Fälle ----------------------------------------------------------------------------------------------------------------------------

def test_bevoelkerung_gegen_direkte_rechnung_und_fallmittel():
    for model in ev.POPULATION_MODELS:
        for q in [(10, 60, 60), (25, 60, 60), (50, 50, 50), (95, 5, 40), (35, 70, 15)]:
            view = ev.population(model, q)
            dist = O.independent(list(view.q))
            p, single, averaged = O.population_direct(view.n, view.table, dist)
            assert (view.result.p, list(view.result.single), list(view.result.averaged)) == (p, single, averaged)
            butfor_mean, shapley_mean = O.case_means(view.n, view.table, dist)
            assert butfor_mean == single and shapley_mean == averaged
            assert sum(averaged) == 1
            assert PO.mean_butfor_count(view.n, view.table, view.dist) == sum(single)


def test_bevoelkerung_handwerte_der_tabelle():
    view = ev.population("a_oder_bc", (10, 60, 60))
    assert view.result.p == Fr(53, 125)
    assert list(view.result.single) == F("8/53", "81/106", "81/106") and sum(view.result.single) == Fr(89, 53)
    assert list(view.result.averaged) == F("11/53", "21/53", "21/53")
    shares = {g.cases: g.share for g in view.result.groups}
    assert shares == {(1, 3, 5): Fr(8, 53), (6,): Fr(81, 106), (7,): Fr(9, 106)}
    assert PO.share_without(view.table, view.dist, 0) == Fr(81, 106)
    assert list(view.all_case) == F("2/3", "1/6", "1/6")
    second = ev.population("a_oder_bc", (25, 60, 60))
    assert second.result.p == Fr(13, 25) and list(second.result.single) == F("4/13", "27/52", "27/52")
    assert list(second.result.averaged) == F("11/26", "15/52", "15/52")


def test_nacheinander_entfernen_spanne_gegen_alle_reihenfolgen():
    view = ev.population("a_oder_bc", (10, 60, 60))
    dist = O.independent(list(view.q))
    p = sum(w for x, w in dist.items() if view.table[x])
    gains = [[] for _ in range(3)]
    for order in itertools.permutations(range(3)):
        off, before = 0, p
        for i in order:
            off |= 1 << i
            after = sum(w for x, w in dist.items() if view.table[x & ~off])
            gains[i].append((before - after) / p)
            before = after
    assert list(view.result.span) == [(min(g), max(g)) for g in gains]
    assert [ev.pct(x) for x in view.result.span[1]] == ["0,0 %", "84,9 %"]


def random_distribution(rng, n):
    weights = [1 + int(rng.random() * 9) for _ in range(1 << n)]
    return {x: Fr(w, sum(weights)) for x, w in enumerate(weights)}


def test_beide_gleichheiten_auch_bei_abhaengigen_ursachen():
    """Anteil einzeln entfernt = Anteil but-for; gemittelt = Mittel der Fall-Shapley-Werte (monoton, f(nichts) = 0, beliebige Häufigkeiten)."""
    rng = mur_rng.SplitMix64(51)
    tested = 0
    for n in (2, 3, 4):
        functions = [t for t in O.monotone_functions(n) if t[0] == 0 and t[-1] == 1]
        if n == 4:
            functions = functions[::4]
        for t in functions:
            dist = random_distribution(rng, n)
            result = PO.analyse(n, t, dist)
            butfor_mean, shapley_mean = O.case_means(n, t, dist)
            assert list(result.single) == butfor_mean and list(result.averaged) == shapley_mean and sum(result.averaged) == 1
            tested += 1
    assert tested >= 60


def test_bruecke_zu_pn_mit_r0_derselben_faelle_und_die_falsche_fassung():
    rng = mur_rng.SplitMix64(52)
    pairs = naive_wrong = 0
    for n in (2, 3):
        for t in [t for t in O.monotone_functions(n) if t[0] == 0 and t[-1] == 1]:
            dist = random_distribution(rng, n)
            single = O.population_direct(n, t, dist)[1]
            for i in range(n):
                share, r1, r0, r_without = PO.pn_bridge(t, dist, i)
                if r1 == 0:
                    continue
                assert share * (1 - r0 / r1) == single[i]
                pairs += 1
                naive_wrong += share * (1 - r_without / r1) != single[i]
    assert pairs > 40 and naive_wrong > 0
    # unabhängig: r0 = P(Y | i fehlt)
    view = ev.population("a_oder_bc", (10, 60, 60))
    for i in range(3):
        share, r1, r0, r_without = PO.pn_bridge(view.table, view.dist, i)
        assert r0 == r_without and share * (1 - r_without / r1) == view.result.single[i]


def test_ohne_monotonie_gelten_die_gleichheiten_nicht():
    a_without_b = S.truth_table(2, lambda a, b: a and not b)
    dist = O.independent([Fr(1, 4), Fr(1, 2)])
    _, single, averaged = O.population_direct(2, a_without_b, dist)
    butfor_mean, shapley_mean = O.case_means(2, a_without_b, dist)
    assert single != butfor_mean and averaged != shapley_mean
