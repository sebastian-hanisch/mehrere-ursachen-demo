"""Jede Zahl der README wird hier nachgerechnet oder gegen einen genannten anderen Test gehalten; `steht` prüft, dass der Satz so in der README steht."""

import itertools
import math
import re
from fractions import Fraction as Fr

import numpy as np
import pytest

import mur_causality as CA
import mur_constants as C
import mur_evaluation as ev
import mur_models as M
import mur_swing as S
import oracle_helpers as O
from conftest import ROOT

README = (ROOT / "README.md").read_text(encoding="utf-8")


def steht(*parts):
    flat = " ".join(README.replace(" ", " ").split())
    for part in parts:
        assert " ".join(part.replace(" ", " ").split()) in flat, part


def F(*xs):
    return [Fr(x) for x in xs]


def test_vier_masse_tabelle():
    rows = {"und": "| A und B | ja, ja | 1, 1 | 1/2, 1/2 | 1/2, 1/2 |",
            "und_oder": "| A und (B oder C) | ja, nein, nein | 1, 1/2, 1/2 | 2/3, 1/6, 1/6 | 3/4, 1/4, 1/4 |",
            "mehrheit": "| Mehrheit 2 aus 3 | nein ×3 | 1/2 ×3 | 1/3 ×3 | 1/2 ×3 |",
            "oder_und3": "| A oder (B und C und D) | nein ×4 | 1/2 ×4 | 3/4, 1/12 ×3 | 7/8, 1/8 ×3 |"}
    steht(*rows.values())
    expected = {"und": ([1, 1], F(1, 1), F("1/2", "1/2"), F("1/2", "1/2")),
                "und_oder": ([1, 0, 0], F(1, "1/2", "1/2"), F("2/3", "1/6", "1/6"), F("3/4", "1/4", "1/4")),
                "mehrheit": ([0] * 3, F("1/2") * 3, F("1/3") * 3, F("1/2") * 3),
                "oder_und3": ([0] * 4, F("1/2") * 4, F("3/4") + F("1/12") * 3, F("7/8") + F("1/8") * 3)}
    for key, want in expected.items():
        v = ev.values(M.fixed_model(key))
        assert (v["butfor"], v["grad"], v["shapley"], v["banzhaf"]) == want


def test_abstimmung():
    steht("11:0 hat jede Stimme Grad 1/6 (Summe 11/6), Shapley 1/11, rohen Banzhaf-Wert 63/256",
          "6:5 jede Ja-Stimme Grad 1 (Summe 6), Shapley 1/6, Banzhaf 1/32", "mit allen 11 Stimmen als Spielern wären es 63/256 und 1/11",
          "nach HP 2015 ist bei 11:0 eine Stimme Teil einer Ursache (462 minimale Ursachen aus je 6 Stimmen)")
    v11, v6 = ev.values(M.vote_model(11, 11)), ev.values(M.vote_model(11, 6))
    assert (v11["grad"][0], v11["shapley"][0], v11["banzhaf"][0], sum(v11["grad"])) == (Fr(1, 6), Fr(1, 11), Fr(63, 256), Fr(11, 6))
    assert (v6["grad"][0], v6["shapley"][0], v6["banzhaf"][0], sum(v6["grad"])) == (1, Fr(1, 6), Fr(1, 32), 6)
    assert math.comb(11, 6) == 462


def test_sechs_ursachen():
    steht("D vor B (Grad 1/2 gegen 1/3), Shapley und Banzhaf B vor D (2/15 gegen 1/10, 7/32 gegen 5/32)")
    v = ev.values(M.fixed_model("sechs"))
    assert (v["grad"][3], v["grad"][1], v["shapley"][1], v["shapley"][3], v["banzhaf"][1], v["banzhaf"][3]) == tuple(
        F("1/2", "1/3", "2/15", "1/10", "7/32", "5/32"))


def test_zaehlung_in_der_readme():
    counts = ev.load_counts()
    steht("| 2 | 4 | 0 | 0 | 0 | 0 | 2 |", "| 3 | 18 | 0 | 0 | 0 | 3 | 6 |", "| 4 | 166 | 0 | 0 | 0 | 96 | 36 |",
          "| 5 | 7 579 | 0 | 0 | 0 | 7 060 | 570 |", "| 6 | 7 828 352 | 746 820 | 609 810 | 0 | 7 810 585 | 41 364 |")
    for n in range(2, 7):
        row = counts[n]
        cells = [row["funktionen"], row["umkehr"]["grad/shapley"], row["umkehr"]["grad/banzhaf"], row["umkehr"]["shapley/banzhaf"],
                 row["unterschied"]["grad/shapley"], row["eindeutige_spitze"]]
        line = f"| {n} | " + " | ".join(ev.integer(c).replace(" ", " ") for c in cells) + " |"
        steht(line)
    steht("bei 6 Ursachen gibt es zwischen Shapley und Banzhaf nur Unterschiede in Gleichständen (2 540 340 Funktionen)",
          "But-for kehrt sich bis 6 Ursachen mit keinem anderen Maß um",
          "das kleinste Beispiel nach Zahl der minimalen hinreichenden Mengen: 3 Mengen mit zusammen 7 Einträgen")
    assert counts[6]["unterschied"]["shapley/banzhaf"] == 2540340
    assert counts[6]["kleinstes_umkehrbeispiel"] == {"minimale_mengen": 3, "eintraege": 7}
    assert all(counts[n]["umkehr"][f"butfor/{m}"] == 0 for n in range(2, 7) for m in ("grad", "shapley", "banzhaf"))
    percent = [100 * counts[n]["unterschied"]["grad/shapley"] / counts[n]["funktionen"] for n in (3, 4, 5)]
    assert [f"{p:.1f}".replace(".", ",") for p in percent] == ["16,7", "57,8", "93,2"]
    steht("in 16,7 %, 57,8 % und 93,2 % der Funktionen mit 3, 4 und 5 Ursachen")
    assert all(counts[n]["umkehr"]["grad/shapley"] == 0 for n in (3, 4, 5))       # Unterschiede dort nur Gleichstand gegen Ordnung


def test_modelle_der_seite_sind_monoton_und_ohne_ursachen_kein_ausgang():
    tables = [M.fixed_model(k).table for k in M.FIXED] + [M.threshold_model((50, 45, 5), 51).table, M.threshold_model((1, 2, 3), 6).table]
    tables += [ev.population_table(m)[1] for m in ev.POPULATION_MODELS]
    for t in tables:
        n = len(t).bit_length() - 1
        assert S.is_monotone(n, t) and not t[0]


@pytest.mark.parametrize("story", ["zwei", "team"])
def test_beide_modelle_sind_dieselbe_funktion_der_wuerfe(story):
    """Satz zum Spiel über die Würfe: in jeder Wurfauswahl derselbe Ausgang in beiden Modellen."""
    players = CA.THROWERS[story]
    coarse, fine = CA.story_model(story, False), CA.story_model(story, True)
    assert CA.throws_game(coarse, players) == CA.throws_game(fine, players)


def test_falle_billy_und_b_treffen_in_diesem_fall_nicht_und_bekommen_trotzdem_anteile():
    assert CA.stone(1, 1, True).actual["BH"] == 0 and CA.team(1, 1, 1, True).actual["BH"] == 0
    assert ev.preemption("zwei").forms["fein"].shapley[1] == Fr(1, 2) and ev.preemption("team").forms["fein"].shapley[1] == Fr(2, 3)
    for story in ("zwei", "team"):
        assert sum(ev.preemption(story).forms["fein"].shapley) == 1


def test_hp_2015_steinwurf_ist_das_gegenbeispiel_ausserhalb_flach():
    steht("beim Steinwurf mit Treffer-Variablen steht nach HP 2015 Suzy mit Grad 1/2 allein vorn")
    r = ev.preemption("zwei").forms["fein"]
    assert [r.grades["2015"][p].grade for p in ("ST", "BT")] == F("1/2", 0)


def test_laufzeitmodule_ziehen_keinen_zufall():
    """Die Seite rechnet ohne Zufall: Weder app.py noch ein Laufzeitmodul importiert random, numpy.random oder den Test-Zufallsgenerator."""
    for path in sorted(ROOT.glob("*.py")):
        if path.name == "mur_rng.py":
            continue
        source = path.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from)\s+(random|mur_rng)\b", source, re.M), path.name
        assert "np.random" not in source, path.name


def test_fassungen_flach():
    steht("an allen 727 Paaren aus nicht konstanter monotoner Funktion mit bis zu 4 Ursachen und Ursache", "in 98 dieser 727 Paare (67 Funktionen) falsch",
          "In 306 von 2 933 Tripeln aus Funktion, Fall und anwesender Ursache", "(1 885 Tripel aus Funktion, Fall und fehlender Ursache)",
          "(2 bis 4 Ursachen, alle Fälle mit Ausgang, in denen mindestens eine Ursache fehlt)")
    # die Zahlen selbst rechnet tests/test_oracle_mehrere_ursachen.py nach (727, 98/67, 306/2933/1885)
    source = (ROOT / "tests" / "test_oracle_mehrere_ursachen.py").read_text(encoding="utf-8")
    for needle in ("assert pairs == 727", "(98, 67)", "(306, 2933, 1885)"):
        assert needle in source


def test_vorrang_und_steinwurf():
    steht("| nur Würfe | 1/2, 1/2 | 1/2, 1/2 | 1/2, 1/2 |", "| mit Treffer-Variablen | 1, 0 | 1/2, 0 | 1/2, 1/2 |")
    pre = ev.preemption("zwei")
    for form, want05, want15 in (("grob", F("1/2", "1/2"), F("1/2", "1/2")), ("fein", F(1, 0), F("1/2", 0))):
        r = pre.forms[form]
        for version in ("2001", "2005"):
            assert [r.grades[version][p].grade for p in ("ST", "BT")] == want05
        assert [r.grades["2015"][p].grade for p in ("ST", "BT")] == want15
        assert list(r.shapley) == F("1/2", "1/2")
    team = ev.preemption("team")
    steht("Grad für A, B, C nach HP 2001 und 2005: 1, 0, 1; nach HP 2015: 1/2, 0, 1/2; Shapley über die Würfe: 1/6, 2/3, 1/6",
          "ohne Zwischenvariablen (Y = B oder (A und C)) hat jeder Grad 1/2")
    assert [team.forms["fein"].grades["2005"][p].grade for p in "ABC"] == F(1, 0, 1)
    assert [team.forms["fein"].grades["2015"][p].grade for p in "ABC"] == F("1/2", 0, "1/2")
    assert [team.forms["grob"].grades["2005"][p].grade for p in "ABC"] == F("1/2") * 3
    assert list(team.forms["fein"].shapley) == F("1/6", "2/3", "1/6")
    steht("Experiment 3 braucht je Geschichte 218 (zwei Würfe, beide werfen) bzw. 762 (Team-Geschichte) Modellauswertungen für Ursachensuche, But-for und Spiel")
    assert sum(ev.preemption("zwei").forms[f].evaluations for f in ("grob", "fein")) == 218
    assert sum(ev.preemption("team").forms[f].evaluations for f in ("grob", "fein")) == 762


def test_gesperrte_welt():
    steht("HP 2001 und 2005: Suzy 1/2, Billy 0", "HP 2015: Suzy 1/2, Billy 1/2, weil {Suzy wirft, Billy wirft} zur minimalen Ursache wird",
          "bliebe W = {Billy trifft} erlaubt: HP 2001 und 2005 gäben Suzy weiter 1, HP 2015 Suzy 1/2 und Billy 0",
          "Muss dagegen „Billy wirft“ mit in W stehen, ergibt auch diese Lesart nach HP 2001 und 2005 Suzys 1/2")
    forced = O.stone_world(1, 1, "fein", O.LOCKED)
    assert [O.pearl_grade(forced, "ST", u, reading="teilbelegung", in_w=("BT",)) for u in (False, True)] == F("1/2", "1/2")
    allowed = O.LOCKED
    model = CA.stone(1, 1, True)
    for version, want in (("2001", F("1/2", 0)), ("2005", F("1/2", 0)), ("2015", F("1/2", "1/2"))):
        assert [CA.grade(model, p, version, allowed).grade for p in ("ST", "BT")] == want
    world = O.stone_world(1, 1, "fein", allowed)
    assert [O.pearl_grade(world, "ST", u, reading="teilbelegung") for u in (False, True)] == F(1, 1)
    assert [O.modified_grade(world, p, reading="teilbelegung") for p in ("ST", "BT")] == F("1/2", 0)


# --- ohne Monotonie ------------------------------------------------------------------------------------------------------------------------

def non_monotone_reversals(n):
    """Alle 2^(2^n) Funktionen; HP 2005 (flach, Gegenwert = der andere Wert) gegen Shapley im selben Spiel, je Fall mit f = 1. Vektorisiert über die Funktionen.

    Fall u, D = geänderte Ursachen: g[D] = f(u mit D umgedreht). Grad von i: kleinstes |D| (i nicht in D) mit g[D und i] != 1, wobei g[D'] = 1 für alle
    Teilmengen D' von D gilt. Spiel: v(S) = g[Komplement S] (S auf dem Ist-Wert, die übrigen auf dem anderen Wert)."""
    total = 1 << (1 << n)
    f = np.arange(total, dtype=np.int64)
    values = np.stack([(f >> x) & 1 for x in range(1 << n)])
    nonconstant = (values.sum(axis=0) > 0) & (values.sum(axis=0) < (1 << n))
    anywhere = np.zeros(total, dtype=bool)
    full = (1 << n) - 1
    for u in range(1 << n):
        selected = (values[u] == 1) & nonconstant
        g = np.stack([values[u ^ d] for d in range(1 << n)])
        all_sub = []
        for d in range(1 << n):
            keep = np.ones(total, dtype=bool)
            sub = d
            while True:
                keep &= g[sub] == 1
                if sub == 0:
                    break
                sub = (sub - 1) & d
            all_sub.append(keep)
        best = np.full((n, total), 99)
        for i in range(n):
            for d in range(1 << n):
                if not d >> i & 1:
                    hit = all_sub[d] & (g[d | 1 << i] != 1)
                    best[i] = np.where(hit, np.minimum(best[i], bin(d).count("1")), best[i])
        grade = np.where(best < 99, 1.0 / (1 + best), 0.0)
        shapley = np.zeros((n, total), dtype=np.int64)
        for i in range(n):
            for s in range(1 << n):
                if not s >> i & 1:
                    k = bin(s).count("1")
                    shapley[i] += math.factorial(k) * math.factorial(n - 1 - k) * (g[full ^ (s | 1 << i)] - g[full ^ s])
        reverse = np.zeros(total, dtype=bool)
        for i, j in itertools.combinations(range(n), 2):
            reverse |= (np.sign(grade[i] - grade[j]) * np.sign(shapley[i] - shapley[j])) < 0
        anywhere |= reverse & selected
    return int(anywhere.sum()), int(nonconstant.sum())


def test_ohne_monotonie_keine_umkehr_bis_3_ursachen_aber_bei_4():
    assert non_monotone_reversals(2) == (0, 14)
    assert non_monotone_reversals(3) == (0, 254)
    assert non_monotone_reversals(4) == (39216, 65534)
    steht("mit 2 und 3 Ursachen keine Umkehr, mit 4 in 39 216 von 65 534 nicht konstanten Funktionen in mindestens einem Fall mit f = 1")


def test_beispiel_2001_gegen_2005():
    steht("bei (A und B) oder C ohne A hat B nach HP 2001 Grad 1/3, nach HP 2005 und 2015 Grad 0")
    t = S.truth_table(3, lambda a, b, c: (a and b) or c)
    world, _ = O.flat_world(3, t, 0b110)
    assert (O.pearl_grade(world, "x1", False), O.pearl_grade(world, "x1", True), O.modified_grade(world, "x1")) == (Fr(1, 3), 0, 0)


def test_bevoelkerung_zahlen():
    view = ev.population("a_oder_bc", (10, 60, 60))
    steht("P(Y) = 53/125", "| A da, B und C nicht beide | 15,1 % | A | 1, 0, 0 |", "| alle drei | 8,5 % | niemand | 2/3, 1/6, 1/6 |",
          "| B und C, ohne A | 76,4 % | B und C | 0, 1/2, 1/2 |",
          "einzeln entfernt 15,1 %, 76,4 %, 76,4 % (Summe 167,9 %), gemittelt 20,8 %, 39,6 %, 39,6 %",
          "von 0 bis 84,9 %", "76,4 % der Fälle mit Y kommen ohne A zustande")
    shares = {g.cases: ev.pct(g.share) for g in view.result.groups}
    assert shares == {(1, 3, 5): "15,1 %", (7,): "8,5 %", (6,): "76,4 %"}
    assert [ev.pct(x) for x in view.result.single] == ["15,1 %", "76,4 %", "76,4 %"] and ev.pct(sum(view.result.single)) == "167,9 %"
    assert [ev.pct(x) for x in view.result.averaged] == ["20,8 %", "39,6 %", "39,6 %"]
    assert [ev.pct(x) for x in view.result.span[1]] == ["0,0 %", "84,9 %"]
    second = ev.population("a_oder_bc", (25, 60, 60))
    steht("einzeln entfernt A 30,8 % gegen B 51,9 %, gemittelt A 42,3 % gegen B 28,8 %")
    assert [ev.pct(second.result.single[0]), ev.pct(second.result.single[1])] == ["30,8 %", "51,9 %"]
    assert [ev.pct(second.result.averaged[0]), ev.pct(second.result.averaged[1])] == ["42,3 %", "28,8 %"]


def test_drei_schwellen_auf_dem_ganzen_raster():
    """gemittelt A vor B genau dann, wenn 2 q_A > q_B q_C; einzeln genau dann, wenn q_A > q_B q_C; Summe über 100 % genau dann, wenn q_A < 1/2."""
    grid = [Fr(k, 20) for k in range(1, 20)]
    table = S.truth_table(3, lambda a, b, c: a or (b and c))
    points = 0
    for a, b, c in itertools.product(grid, grid, grid):
        _, single, averaged = O.population_direct(3, table, O.independent([a, b, c]))
        assert single[1] == single[2] and averaged[1] == averaged[2]
        assert O.sign(averaged[0] - averaged[1]) == O.sign(2 * a - b * c)
        assert O.sign(single[0] - single[1]) == O.sign(a - b * c)
        assert O.sign(sum(single) - 1) == O.sign(Fr(1, 2) - a)
        points += 1
    assert points == 6859 == len(range(C.Q_MIN, C.Q_MAX + 1, C.Q_STEP)) ** 3
    steht("an allen 6 859 Rasterpunkten")


def test_testzahl_und_zaehlskript_in_der_readme():
    steht("tools/mur_make_counts.py")
    assert re.search(r"\*\*\d+ Tests\*\*", README)
