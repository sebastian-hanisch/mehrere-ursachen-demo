"""Die eingefrorene Zählung (mur_counts.json): vollständig neu gerechnet, bis n = 5 zusätzlich mit Brüchen auf einem anderen Weg, n = 6 an einer Stichprobe je Funktion.

Zähleinheit überall: nicht konstante monotone Funktionen, beschriftet, jede einmal."""

import itertools
import sys

import numpy as np
import pytest

import mur_evaluation as ev
import mur_rng
import mur_swing as S
import oracle_helpers as O
from conftest import ROOT

sys.path.insert(0, str(ROOT / "tools"))
import mur_make_counts as MK  # noqa: E402

COUNTS = ev.load_counts()


def test_zaehlung_vollstaendig_neu_gerechnet_gleich_der_datei(capsys):
    """Der --check-Lauf rechnet alle n = 2 ... 6 neu (rund 25 s)."""
    assert MK.main(["--check"]) == 0
    assert "gleich" in capsys.readouterr().out


def test_dedekind_zahlen_und_zahl_der_funktionen():
    assert MK.DEDEKIND == {2: 6, 3: 20, 4: 168, 5: 7581, 6: 7828354}
    assert [COUNTS[n]["funktionen"] for n in range(2, 7)] == [4, 18, 166, 7579, 7828352]


def reversal_and_difference(n, t):
    """Je Maßpaar: Gibt es ein Ursachenpaar mit Umkehr bzw. irgendeinem Unterschied? Werte aus Teilmengen und minimalen Blockiermengen."""
    values = {"butfor": O.butfor_direct(n, t), "grad": O.min_blocking_grade(n, t), "shapley": O.shapley_subsets(n, t),
              "banzhaf": O.banzhaf_count(n, t)}
    reverse, differ = {}, {}
    for a, b in itertools.combinations(("butfor", "grad", "shapley", "banzhaf"), 2):
        signs = [(O.sign(values[a][i] - values[a][j]), O.sign(values[b][i] - values[b][j])) for i, j in itertools.combinations(range(n), 2)]
        reverse[f"{a}/{b}"] = any(x * y < 0 for x, y in signs)
        differ[f"{a}/{b}"] = any(x != y for x, y in signs)
    return values, reverse, differ


@pytest.mark.parametrize("n", [2, 3, 4, 5])
def test_bis_5_ursachen_zaehlung_gegen_brueche(n):
    functions = O.nonconstant_monotone(n)
    assert len(functions) == COUNTS[n]["funktionen"]
    reverse_total = {key: 0 for key in COUNTS[n]["umkehr"]}
    differ_total = {key: 0 for key in COUNTS[n]["unterschied"]}
    unique = 0
    for t in functions:
        values, reverse, differ = reversal_and_difference(n, t)
        for key in reverse_total:
            reverse_total[key] += reverse[key]
            differ_total[key] += differ[key]
        top = max(values["grad"])
        if values["grad"].count(top) == 1:
            unique += 1
            i = values["grad"].index(top)
            assert top == 1 and values["butfor"][i] == 1
            for key in ("shapley", "banzhaf"):
                assert all(values[key][i] > values[key][j] for j in range(n) if j != i)
    assert reverse_total == COUNTS[n]["umkehr"] and differ_total == COUNTS[n]["unterschied"] and unique == COUNTS[n]["eindeutige_spitze"]
    assert all(v == 0 for v in reverse_total.values())


def test_n6_stichprobe_je_funktion_gegen_den_bruchweg():
    """1 500 Zufallsfunktionen aus den 7 828 352: je Funktion dieselben Umkehr- und Unterschiedsmarken wie der bitparallele Weg."""
    tables = MK.monotone_tables(6)
    tables = tables[(tables != 0) & (tables != np.uint64((1 << 64) - 1))]
    rng = mur_rng.SplitMix64(60)
    index = np.array([rng.below(len(tables)) for _ in range(1500)])
    sample = tables[index]
    fast_reverse, fast_differ = MK.flags(6, MK.integer_measures(6, MK.swing_counts(6, sample)))
    found = {key: 0 for key in COUNTS[6]["umkehr"]}
    for k, mask in enumerate(sample):
        t = tuple((int(mask) >> s) & 1 for s in range(64))
        _, reverse, differ = reversal_and_difference(6, t)
        for (a, b), column in fast_reverse.items():
            assert bool(column[k]) == reverse[f"{a}/{b}"], (k, a, b)
            assert bool(fast_differ[(a, b)][k]) == differ[f"{a}/{b}"], (k, a, b)
            found[f"{a}/{b}"] += reverse[f"{a}/{b}"]
    assert found["grad/shapley"] > 0 and found["grad/banzhaf"] > 0 and found["shapley/banzhaf"] == 0


def test_n6_zahlen_und_satz_ueber_die_spitze():
    row = COUNTS[6]
    assert row["umkehr"] == {"butfor/grad": 0, "butfor/shapley": 0, "butfor/banzhaf": 0, "grad/shapley": 746820, "grad/banzhaf": 609810,
                             "shapley/banzhaf": 0}
    assert row["unterschied"]["shapley/banzhaf"] == 2540340 and row["eindeutige_spitze"] == 41364
    assert all(COUNTS[n]["satz_spitze_ohne_ausnahme"] for n in range(2, 7))
    assert all(COUNTS[n]["unterschied"]["shapley/banzhaf"] == 0 for n in range(2, 6))


def test_kleinstes_umkehrbeispiel_hat_3_mengen_mit_7_eintraegen_und_das_beispiel_der_seite_ist_eines():
    assert COUNTS[6]["kleinstes_umkehrbeispiel"] == {"minimale_mengen": 3, "eintraege": 7}
    t = S.truth_table(6, lambda a, b, c, d, e, f: (a and (b or c)) or (d and e and f))
    sets = S.minimal_sufficient_sets(6, t)
    assert len(sets) == 3 and sum(m.bit_count() for m in sets) == 7
    assert S.has_reversal(S.measures(6, t), 6)
