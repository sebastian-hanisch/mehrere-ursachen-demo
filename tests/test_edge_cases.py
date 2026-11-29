"""Randfälle der Kernroutinen (DEMO-PLAYBOOK §12): n = 1 und n = 2, Gleichstände, inklusive Schwellen, kein Ausgang, leere Eingaben."""

from fractions import Fraction as Fr

import pytest

import mur_causality as CA
import mur_evaluation as ev
import mur_models as M
import mur_population as PO
import mur_swing as S


def test_eine_ursache():
    v = S.measures(1, (0, 1))
    assert (v["butfor"], v["grad"], v["shapley"], v["banzhaf"]) == ([1], [1], [1], [1])


def test_zwei_ursachen_und_oder():
    assert S.measures(2, (0, 0, 0, 1))["grad"] == [1, 1]
    assert S.measures(2, (0, 1, 1, 1))["grad"] == [Fr(1, 2), Fr(1, 2)]


def test_schwelle_gilt_inklusive():
    """Schaden ab 5: Summe 5 reicht, Summe 4 nicht."""
    assert S.threshold_table((3, 2), 5) == (0, 0, 0, 1)
    assert S.threshold_table((3, 2), 4) == (0, 0, 0, 1)
    assert S.threshold_table((5, 2), 5) == (0, 1, 0, 1)


def test_schwelle_eins_und_gleich_der_summe():
    low = M.threshold_model((1, 1, 1), 1)
    assert low.occurs and ev.values(low)["grad"] == [Fr(1, 3)] * 3
    high = M.threshold_model((50, 45, 5), 100)
    assert high.occurs and ev.values(high)["butfor"] == [1, 1, 1]


def test_schwelle_ueber_der_summe_nichts_zu_erklaeren():
    cm = M.threshold_model((50, 45, 5), 101)
    assert not cm.occurs and ev.verdict_main(cm) == ("info", ev.NOTHING)
    assert ev.extra_lines(cm, (50, 45, 5), 101) == [] and all(not any(r) for r in cm.rows)
    assert cm.blocking == "keine (der Ausgang tritt nicht ein)" and cm.sufficient == "keine"
    assert ev.verdict_pair(cm, 0, 1) == ("info", ev.NOTHING)
    for question in (ev.question_butfor, ev.question_grade, ev.question_share):
        assert question(cm, 0) == ("info", ev.NOTHING)


def test_gleiche_mengen_und_wirkungslose_ursache():
    cm = M.threshold_model((10, 10, 1), 20)
    v = ev.values(cm)
    assert v["shapley"] == [Fr(1, 2), Fr(1, 2), 0] and v["grad"] == [1, 1, 0]
    assert "C hat in allen Maßen 0: ändert in keiner Lage etwas." in ev.extra_lines(cm, (10, 10, 1), 20)


def test_abstimmung_einstimmig_mit_einer_stimme_mehrheit_und_abgelehnt():
    assert ev.values(M.vote_model(3, 3))["grad"] == [Fr(1, 2)] * 3
    assert ev.values(M.vote_model(3, 2))["grad"] == [1, 1]
    rejected = M.vote_model(15, 7)
    assert not rejected.occurs and ev.verdict_main(rejected)[1] == ev.NOTHING
    assert "es fehlen 1 Ja-Stimmen" in rejected.sufficient
    assert M.vote_smallest_blocking(15, 7, 0) is None


@pytest.mark.parametrize("throws", [(0, 0), (1, 0), (0, 1)])
def test_steinwurf_mit_keinem_oder_einem_wurf(throws):
    pre = ev.preemption("zwei", throws)
    if throws == (0, 0):
        assert not pre.occurred
        kind, text = ev.verdict_preemption(pre, "fein", "2015")
        assert kind == "info" and "Kein Ausgang zu erklären" in text
        assert all(g.grade == 0 for forms in pre.forms.values() for table in forms.grades.values() for g in table.values())
        return
    who = "ST" if throws[0] else "BT"
    other = "BT" if throws[0] else "ST"
    for form in ("grob", "fein"):
        for version in CA.VERSIONS:
            assert pre.forms[form].grades[version][who].grade == 1
            assert pre.forms[form].grades[version][other].grade == 0
        assert pre.forms[form].butfor == {who: True, other: False}


def test_bevoelkerung_an_den_reglerraendern_und_auf_den_schwellen():
    """q = 5 % und 95 % laufen; genau auf q_A = q_B*q_C bzw. q_B*q_C/2 vergleichen Brüche, nicht Gleitkomma."""
    for percents in [(5, 5, 5), (95, 95, 95), (5, 95, 95), (95, 5, 5)]:
        view = ev.population("a_oder_bc", percents)
        assert sum(view.result.averaged) == 1
    on_single = ev.population("a_oder_bc", (25, 50, 50))                  # q_B*q_C = 1/4
    assert ev.threshold_case(on_single) == "grenze_einzeln" and on_single.result.single[0] == on_single.result.single[1]
    assert on_single.result.averaged[0] > on_single.result.averaged[1]
    on_averaged = ev.population("a_oder_bc", (20, 80, 50))                # q_B*q_C = 2/5, Hälfte 1/5
    assert ev.threshold_case(on_averaged) == "grenze_gemittelt" and on_averaged.result.averaged[0] == on_averaged.result.averaged[1]
    assert on_averaged.result.single[1] > on_averaged.result.single[0]


def test_zwei_ursachen_in_experiment_4_ignorieren_q_c():
    assert ev.population("und", (30, 60, 5)).result == ev.population("und", (30, 60, 95)).result


def test_p_y_null_wird_gemeldet():
    table = S.truth_table(2, lambda a, b: a and b)
    with pytest.raises(ValueError, match="P\\(Y\\) = 0"):
        PO.analyse(2, table, PO.independent([Fr(0), Fr(1, 2)]))


def test_umkehr_und_gleichstand_nur_wo_es_sie_gibt():
    cm = M.fixed_model("und")
    assert ev.main_case(cm) == "symmetrie"
    with pytest.raises(ValueError):
        ev.tie_example(cm)
