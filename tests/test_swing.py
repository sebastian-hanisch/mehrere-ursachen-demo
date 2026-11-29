"""Handwerte: Kipptabellen und Maße der kleinen Modelle (von Hand nachgerechnet, Brüche gleich Brüche)."""

from fractions import Fraction as Fr

import pytest

import mur_evaluation as ev
import mur_models as M
import mur_swing as S


def F(*xs):
    return [Fr(x) for x in xs]


# Modell -> (but-for, Grad, Shapley, Banzhaf)
HAND = {
    "und": ([1, 1], F(1, 1), F("1/2", "1/2"), F("1/2", "1/2")),
    "oder": ([0, 0], F("1/2", "1/2"), F("1/2", "1/2"), F("1/2", "1/2")),
    "und_oder": ([1, 0, 0], F(1, "1/2", "1/2"), F("2/3", "1/6", "1/6"), F("3/4", "1/4", "1/4")),
    "mehrheit": ([0, 0, 0], F("1/2", "1/2", "1/2"), F("1/3", "1/3", "1/3"), F("1/2", "1/2", "1/2")),
    "oder_und3": ([0, 0, 0, 0], F("1/2", "1/2", "1/2", "1/2"), F("3/4", "1/12", "1/12", "1/12"), F("7/8", "1/8", "1/8", "1/8")),
    "sechs": ([0, 0, 0, 0, 0, 0], F("1/2", "1/3", "1/3", "1/2", "1/2", "1/2"), F("13/30", "2/15", "2/15", "1/10", "1/10", "1/10"),
              F("21/32", "7/32", "7/32", "5/32", "5/32", "5/32")),
}


@pytest.mark.parametrize("key", list(HAND))
def test_feste_modelle_handwerte(key):
    cm = M.fixed_model(key)
    values = ev.values(cm)
    assert (values["butfor"], values["grad"], values["shapley"], values["banzhaf"]) == HAND[key]


def test_kipptabelle_a_und_b_oder_c():
    """Zeile A: mit niemandem, mit B oder mit C weg, mit B und C weg nicht mehr (dann fehlt der zweite Pfad): c = (1, 2, 0); Zeile B: nur wenn C weg ist."""
    cm = M.fixed_model("und_oder")
    assert cm.rows == ((1, 2, 0), (0, 1, 0), (0, 1, 0))
    row = cm.rows[0]
    assert S.shapley(row) == (Fr(1, 1) + Fr(2, 2) + Fr(0, 1)) / 3 == Fr(2, 3)
    assert S.shapley(cm.rows[1]) == (0 + Fr(1, 2) + 0) / 3 == Fr(1, 6)
    assert S.banzhaf(row) == Fr(3, 4) and S.grade(row) == 1 and S.grade(cm.rows[1]) == Fr(1, 2)


def test_kipptabelle_sechs_ursachen_von_hand():
    cm = M.fixed_model("sechs")
    b, d = cm.rows[1], cm.rows[3]
    assert list(b) == [0, 0, 3, 3, 1, 0] and list(d) == [0, 1, 3, 1, 0, 0]
    assert sum(b) == 7 and sum(d) == 5
    assert S.shapley(b) == (Fr(3, 10) + Fr(3, 10) + Fr(1, 5)) / 6 == Fr(2, 15)
    assert S.shapley(d) == (Fr(1, 5) + Fr(3, 10) + Fr(1, 10)) / 6 == Fr(1, 10)
    # D hängt schon an D, wenn nur A weg ist; bei B müssen zwei weg
    assert S.first_column(d) == 1 and S.first_column(b) == 2


def test_50_45_5_ist_dieselbe_wertetabelle_wie_a_und_b_oder_c():
    assert M.threshold_model((50, 45, 5), 51).table == M.fixed_model("und_oder").table
    assert M.threshold_model((50, 45, 5), 51).rows == M.fixed_model("und_oder").rows


@pytest.mark.parametrize("threshold, expected", [
    (5, ([1, 0], F(1, 0), F(1, 0), F(1, 0))),
    (9, ([1, 1], F(1, 1), F("1/2", "1/2"), F("1/2", "1/2"))),
])
def test_zwei_mengen_8_und_2(threshold, expected):
    v = S.measures(2, S.threshold_table((8, 2), threshold))
    assert (v["butfor"], v["grad"], v["shapley"], v["banzhaf"]) == expected


@pytest.mark.parametrize("total, yes, but, grade, shapley, banzhaf", [
    (11, 11, 0, "1/6", "1/11", "63/256"),
    (11, 6, 1, "1", "1/6", "1/32"),
])
def test_abstimmung_11_0_und_6_5(total, yes, but, grade, shapley, banzhaf):
    values = ev.values(M.vote_model(total, yes))
    assert values["butfor"] == [but] * yes
    assert values["grad"] == [Fr(grade)] * yes
    assert values["shapley"] == [Fr(shapley)] * yes
    assert values["banzhaf"] == [Fr(banzhaf)] * yes
    assert sum(values["grad"]) == yes * Fr(grade)


def test_minimale_mengen_und_blockiermengen_in_worten():
    cm = M.fixed_model("sechs")
    assert cm.sufficient == "{A, B}, {A, C}, {D, E, F}"
    assert cm.blocking == "{A, D}, {A, E}, {A, F}, {B, C, D}, {B, C, E}, {B, C, F}"
    assert M.fixed_model("und_oder").blocking == "{A}, {B, C}"
    assert M.fixed_model("und_oder").sufficient == "{A, B}, {A, C}"


def test_leseregel_nennt_die_kleinste_minimale_blockiermenge():
    cm = M.fixed_model("sechs")
    assert M.set_name(cm.names, M.smallest_blocking(cm, 3)) == "{A, D}"
    assert M.set_name(cm.names, M.smallest_blocking(cm, 1)) == "{B, C, D}"
    null = M.threshold_model((8, 2), 5)
    assert M.smallest_blocking(null, 1) is None


def test_rechenweg_aus_der_zeile():
    cm = M.fixed_model("und_oder")
    steps = dict(ev.calculation(cm, 0))
    assert steps["But-for"] == "Spalte k = 0: 1 (besetzt, also ja)"
    assert steps["Verantwortungsgrad"] == "Kleinstes besetztes k = 0: 1/(1 + 0) = 1"
    assert steps["Banzhaf (roh)"] == "Zeilensumme durch 2^2: 3/4 = 3/4"
    assert steps["Shapley"] == "(1/1 + 2/2) / 3 = 2/3 (leere Spalten zählen 0)"
    empty = dict(ev.calculation(M.threshold_model((8, 2), 5), 1))
    assert empty["Verantwortungsgrad"] == "Die Zeile ist leer: Grad 0." and empty["Shapley"] == "Alle Spalten leer: 0"


def test_zeilendominanz_und_kreuzen():
    cm = M.fixed_model("sechs")
    assert S.compare_rows(cm.rows[1], cm.rows[2]) == "gleich"
    assert S.compare_rows(cm.rows[0], cm.rows[1]) == "a" and S.compare_rows(cm.rows[1], cm.rows[0]) == "b"
    assert S.compare_rows(cm.rows[1], cm.rows[3]) == "kreuzen"


def test_kreuzende_zeilen_in_den_festen_modellen_sind_genau_die_umkehrpaare():
    """In den festen Modellen kreuzen sich Zeilen nur bei „Sechs Ursachen“, und alle sechs kreuzenden Paare sind Umkehrpaare."""
    crossing, reversing = [], []
    for key in M.FIXED:
        cm = M.fixed_model(key)
        values = ev.values(cm)
        for i in range(cm.n):
            for j in range(i + 1, cm.n):
                if S.compare_rows(cm.rows[i], cm.rows[j]) == "kreuzen":
                    crossing.append((key, i, j))
                if S.reversal_measure_pairs(values, i, j):
                    reversing.append((key, i, j))
    assert crossing == reversing == [("sechs", i, j) for i in (1, 2) for j in (3, 4, 5)]
