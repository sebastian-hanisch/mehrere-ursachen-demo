"""Alle Fälle statt eines Falls (exakt in Brüchen).

Voraussetzungen: flaches monotones Modell mit f(nichts) = 0, Mechanismus bekannt, „entfernen“ = die Ursache auf abwesend setzen, die übrigen bleiben.
Ein Fall ist eine Belegung aller Ursachen (Bitmaske). Im Beispiel der Seite kommen die Häufigkeiten aus unabhängigen Ursachen.

Zwei Kennzahlen je Ursache, beide als Anteil an P(Y):
* einzeln entfernt: (P(Y) - P(Y nach Entfernen der Ursache)) / P(Y)
* gemittelt: Mittel dieses Zuwachses über alle Reihenfolgen, in denen die Ursachen nacheinander entfernt werden
"""

import itertools
import math
from dataclasses import dataclass
from fractions import Fraction

import mur_swing as S


def independent(q) -> dict[int, Fraction]:
    """Verteilung der Fälle bei unabhängigen Ursachen mit Häufigkeiten q."""
    out = {}
    for x in range(1 << len(q)):
        p = Fraction(1)
        for i, qi in enumerate(q):
            p *= qi if x >> i & 1 else 1 - qi
        out[x] = p
    return out


def probability(table, dist, off: int = 0) -> Fraction:
    """P(Y), nachdem die Ursachen in `off` entfernt wurden."""
    return sum((p for x, p in dist.items() if table[x & ~off]), Fraction(0))


def case_shapley(n: int, table, x: int) -> list[Fraction]:
    """Fall-Shapley-Werte im Fall x: Spiel v(S) = f(S und x), abwesende Ursachen bleiben abwesend."""
    game = tuple(table[mask & x] for mask in range(1 << n))
    return [S.shapley(row) if game[(1 << n) - 1] else Fraction(0) for row in S.swing_rows(n, game)]


def case_butfor(n: int, table, x: int) -> list[int]:
    """But-for im Fall x: Ursache da, Y eingetreten, ohne sie nicht."""
    return [int(bool(x >> i & 1) and bool(table[x]) and not table[x & ~(1 << i)]) for i in range(n)]


@dataclass(frozen=True)
class Group:
    cases: tuple[int, ...]
    share: Fraction                       # Anteil an den Fällen mit Y
    butfor: tuple[int, ...]
    shapley: tuple[Fraction, ...]


@dataclass(frozen=True)
class Population:
    p: Fraction                           # P(Y)
    single: tuple[Fraction, ...]          # einzeln entfernt
    averaged: tuple[Fraction, ...]        # gemittelt
    span: tuple[tuple[Fraction, Fraction], ...]  # kleinster und größter Anteil beim Nacheinander-Entfernen
    groups: tuple[Group, ...]


def removal_shares(n: int, table, dist) -> tuple[Fraction, list]:
    """P(Y) und w(S) = Anteil von P(Y), der nach Entfernen der Menge S wegfällt."""
    p = probability(table, dist)
    if p == 0:
        raise ValueError("P(Y) = 0: Es gibt keinen Fall mit Ausgang, also keine Anteile.")
    return p, [(p - probability(table, dist, off)) / p for off in range(1 << n)]


def analyse(n: int, table, dist) -> Population:
    p, w = removal_shares(n, table, dist)
    single = tuple(w[1 << i] for i in range(n))
    total = [Fraction(0)] * n
    low = [None] * n
    high = [None] * n
    orders = list(itertools.permutations(range(n)))
    for order in orders:
        off = 0
        for i in order:
            gain = w[off | 1 << i] - w[off]
            off |= 1 << i
            total[i] += gain
            low[i] = gain if low[i] is None else min(low[i], gain)
            high[i] = gain if high[i] is None else max(high[i], gain)
    averaged = tuple(t / math.factorial(n) for t in total)
    return Population(p, single, averaged, tuple(zip(low, high)), tuple(case_groups(n, table, dist, p)))


def case_groups(n: int, table, dist, p: Fraction) -> list[Group]:
    """Fälle mit Y, zusammengefasst nach gleichem But-for und gleichem Fall-Shapley."""
    groups: dict = {}
    for x in range(1 << n):
        if not table[x] or not dist.get(x):
            continue
        key = (tuple(case_butfor(n, table, x)), tuple(case_shapley(n, table, x)))
        cases, share = groups.get(key, ((), Fraction(0)))
        groups[key] = (cases + (x,), share + dist[x] / p)
    return [Group(cases, share, key[0], key[1]) for key, (cases, share) in groups.items()]


def share_without(table, dist, i: int) -> Fraction:
    """Anteil der Fälle mit Y, in denen Ursache i fehlt."""
    p = probability(table, dist)
    return sum((q for x, q in dist.items() if table[x] and not x >> i & 1), Fraction(0)) / p


def mean_butfor_count(n: int, table, dist) -> Fraction:
    """Mittlere Zahl der But-for-Ursachen je Fall mit Y (Fall für Fall gezählt)."""
    p = probability(table, dist)
    return sum((q * sum(case_butfor(n, table, x)) for x, q in dist.items() if table[x]), Fraction(0)) / p


def pn_bridge(table, dist, i: int) -> tuple[Fraction, Fraction, Fraction, Fraction]:
    """(P(i da | Y), r1, r0, r_ohne): r1 = P(Y | i da); r0 = Risiko derselben Fälle (i da), wenn i fehlte; r_ohne = P(Y | i fehlt)."""
    p = probability(table, dist)
    there = sum((q for x, q in dist.items() if x >> i & 1), Fraction(0))
    r1 = sum((q for x, q in dist.items() if x >> i & 1 and table[x]), Fraction(0)) / there
    r0 = sum((q for x, q in dist.items() if x >> i & 1 and table[x & ~(1 << i)]), Fraction(0)) / there
    r_without = sum((q for x, q in dist.items() if not x >> i & 1 and table[x]), Fraction(0)) / (1 - there)
    return r1 * there / p, r1, r0, r_without
