"""Eigenschaften an zufälligen Modellen (fester Zufalls-Seed, SplitMix64)."""

import mur_population as PO
import mur_rng
import mur_swing as S
import oracle_helpers as O


def random_monotone(rng, n):
    """Zufällige monotone Funktion: ODER über zufällige hinreichende Mengen (nicht konstant)."""
    sets = [1 + rng.below((1 << n) - 1) for _ in range(1 + rng.below(4))]
    return tuple(int(any(s & m == m for m in sets)) for s in range(1 << n))


def models(seed, count=40, sizes=(2, 3, 4, 5)):
    rng = mur_rng.SplitMix64(seed)
    for _ in range(count):
        n = sizes[rng.below(len(sizes))]
        yield rng, n, random_monotone(rng, n)


def permute(t, n, perm):
    return tuple(t[sum(1 << perm[i] for i in range(n) if s >> i & 1)] for s in range(1 << n))


def test_umbenennen_vertauscht_die_werte():
    for rng, n, t in models(1):
        perm = list(range(n))
        rng.shuffle(perm)
        original, renamed = S.measures(n, t), S.measures(n, permute(t, n, perm))
        for key in S.MEASURES:
            assert [original[key][perm[i]] for i in range(n)] == renamed[key]


def test_wirkungslose_zusatzursache_aendert_nichts_und_hat_null():
    for _, n, t in models(2, sizes=(2, 3, 4)):
        bigger = t + t
        old, new = S.measures(n, t), S.measures(n + 1, bigger)
        for key in ("grad", "shapley", "banzhaf", "butfor"):
            assert new[key][:n] == old[key] and new[key][n] == 0


def test_shapley_summiert_zu_eins_und_but_for_hat_grad_eins_und_liegt_nie_hinten():
    for _, n, t in models(3, 80):
        values = S.measures(n, t)
        assert sum(values["shapley"]) == 1
        for i in range(n):
            if values["butfor"][i]:
                assert values["grad"][i] == 1
                for key in S.MEASURES:
                    assert all(values[key][i] >= values[key][j] for j in range(n))


def test_zeilendominanz_erzwingt_die_ordnung_aller_vier_masse():
    checked = 0
    for _, n, t in models(4, 80, sizes=(3, 4, 5, 6)):
        rows, values = S.swing_rows(n, t), S.measures(n, t)
        for i in range(n):
            for j in range(n):
                if all(a >= b for a, b in zip(rows[i], rows[j])):
                    assert all(values[k][i] >= values[k][j] for k in S.MEASURES)
                    checked += 1
    assert checked > 100


def test_symmetrische_ursachen_sind_gleich():
    for _, n, t in models(5, 60):
        values = S.measures(n, t)
        for i in range(n):
            for j in range(i + 1, n):
                perm = list(range(n))
                perm[i], perm[j] = j, i
                if permute(t, n, perm) == t:
                    assert all(values[k][i] == values[k][j] for k in S.MEASURES)


def test_mengen_skalieren_und_groessere_menge_nie_kleinerer_wert_nie_kreuzend():
    """Mengen mit Schwelle: mit c > 0 skaliert dieselbe Tabelle; die größere Menge dominiert je Spalte, also nie eine Umkehr (400 Zufallsmodelle)."""
    rng = mur_rng.SplitMix64(6)
    games = 0
    while games < 400:
        n = 2 + rng.below(5)
        amounts = [1 + rng.below(50) for _ in range(n)]
        threshold = 1 + rng.below(sum(amounts))
        games += 1
        table = S.threshold_table(amounts, threshold)
        factor = 2 + rng.below(4)
        assert S.threshold_table([a * factor for a in amounts], threshold * factor) == table
        rows = S.swing_rows(n, table)
        values = S.measures_from_rows(rows)
        assert not S.has_reversal(values, n)
        for i in range(n):
            for j in range(n):
                assert S.compare_rows(rows[i], rows[j]) != "kreuzen"
                if amounts[i] >= amounts[j]:
                    assert all(a >= b for a, b in zip(rows[i], rows[j]))


def test_minimale_blockiermengen_und_hinreichende_mengen_sind_dual():
    for _, n, t in models(7, 60):
        full = (1 << n) - 1
        sufficient = S.minimal_sufficient_sets(n, t)
        for block in S.minimal_blocking_sets(n, t):
            assert not t[full & ~block]
            assert all(block & s for s in sufficient)                    # jede Blockiermenge trifft jede hinreichende Menge


def test_fehlende_ursachen_haben_in_jedem_fall_null():
    """Fall-Shapley und But-for im Fall: eine Ursache, die im Fall fehlt, bekommt 0."""
    for _, n, t in models(8, 40, sizes=(2, 3, 4)):
        for x in range(1 << n):
            butfor, shapley = PO.case_butfor(n, t, x), PO.case_shapley(n, t, x)
            for i in range(n):
                if not x >> i & 1:
                    assert butfor[i] == 0 and shapley[i] == 0
            if t[x]:
                assert sum(shapley) == 1


def test_pairwise_umkehr_braucht_kreuzende_zeilen():
    """An allen monotonen Funktionen bis 5 Ursachen: Wo ein Maßpaar umkehrt, kreuzen sich die Zeilen (bis 5 kommt keine Umkehr vor)."""
    crossing_without_reversal = 0
    for n in (4, 5):
        for t in O.nonconstant_monotone(n):
            rows = S.swing_rows(n, t)
            values = S.measures_from_rows(rows)
            for i in range(n):
                for j in range(i + 1, n):
                    assert not S.reversal_measure_pairs(values, i, j)
                    crossing_without_reversal += S.compare_rows(rows[i], rows[j]) == "kreuzen"
    assert crossing_without_reversal > 0              # kreuzende Zeilen allein erzwingen keine Umkehr
