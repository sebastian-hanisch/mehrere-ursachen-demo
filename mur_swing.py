"""Kipptabelle und die vier Maße für flache monotone Modelle (nur Standardbibliothek, exakt in Brüchen).

Modellklasse: binäre Ursachen als Wurzeln, Ausgang Y = f(x) mit f monoton, alle genannten Ursachen sind eingetreten, Gegenwert „abwesend“. Eine Funktion ist eine
Wertetabelle über Bitmasken: Bit i gesetzt heißt, Ursache i ist da.

Kipptabelle: rows[i][k] = Zahl der Mengen aus k ANDEREN Ursachen, nach deren Wegnahme Ursache i den Ausschlag gibt (mit i tritt Y ein, ohne i nicht).
"""

from fractions import Fraction
from math import comb

MEASURES = ("butfor", "grad", "shapley", "banzhaf")


def truth_table(n: int, fn) -> tuple[int, ...]:
    """Wertetabelle zu fn(x0, ..., x_{n-1}); Index ist die Bitmaske der anwesenden Ursachen."""
    return tuple(int(bool(fn(*[(S >> i) & 1 for i in range(n)]))) for S in range(1 << n))


def threshold_table(amounts, threshold: int) -> tuple[int, ...]:
    """Schaden tritt ein, wenn die Summe der anwesenden Mengen die Schwelle erreicht (inklusive)."""
    n = len(amounts)
    return tuple(int(sum(amounts[i] for i in range(n) if S >> i & 1) >= threshold) for S in range(1 << n))


def is_monotone(n: int, table) -> bool:
    return all(table[S] <= table[S | 1 << i] for S in range(1 << n) for i in range(n))


def members(mask: int) -> tuple[int, ...]:
    return tuple(i for i in range(mask.bit_length()) if mask >> i & 1)


def swing_rows(n: int, table) -> list[list[int]]:
    """Kipptabelle: rows[i][k] für k = 0 ... n-1 weggenommene andere Ursachen, höchstens comb(n-1, k) je Feld."""
    full = (1 << n) - 1
    rows = [[0] * n for _ in range(n)]
    for i in range(n):
        bit = 1 << i
        for removed in range(1 << n):
            if removed & bit:
                continue
            present = full & ~removed
            if table[present] and not table[present & ~bit]:
                rows[i][removed.bit_count()] += 1
    return rows


def butfor(row) -> int:
    """1, wenn der Ausgang kippt, sobald genau diese Ursache fehlt (Spalte k = 0 besetzt)."""
    return int(row[0] > 0)


def first_column(row) -> int | None:
    """Kleinstes k mit besetztem Feld, sonst None."""
    return next((k for k, c in enumerate(row) if c), None)


def grade(row) -> Fraction:
    """Verantwortungsgrad: 1 / (1 + kleinstes besetztes k); 0, wenn die Zeile leer ist."""
    k = first_column(row)
    return Fraction(0) if k is None else Fraction(1, 1 + k)


def banzhaf(row) -> Fraction:
    """Roher Banzhaf-Wert: Zeilensumme durch 2^(n-1)."""
    return Fraction(sum(row), 1 << (len(row) - 1))


def shapley(row) -> Fraction:
    """Shapley-Wert: je Spalte der Anteil c / comb(n-1, k), dann das Mittel über die n Spalten."""
    n = len(row)
    return sum((Fraction(c, comb(n - 1, k)) for k, c in enumerate(row)), Fraction(0)) / n


def measures_from_rows(rows) -> dict[str, list]:
    return {"butfor": [butfor(r) for r in rows], "grad": [grade(r) for r in rows],
            "shapley": [shapley(r) for r in rows], "banzhaf": [banzhaf(r) for r in rows]}


def measures(n: int, table) -> dict[str, list]:
    return measures_from_rows(swing_rows(n, table))


def minimal_sufficient_sets(n: int, table) -> list[int]:
    """Kleinste Mengen von Ursachen (als Bitmaske), mit denen allein Y eintritt (für monotone Funktionen)."""
    return [S for S in range(1 << n) if table[S] and all(not table[S & ~(1 << j)] for j in members(S))]


def minimal_blocking_sets(n: int, table) -> list[int]:
    """Minimale Blockiermengen: ihr gemeinsames Fehlen verhindert Y; lässt man eine ihrer Ursachen doch eintreten, tritt Y wieder ein."""
    full = (1 << n) - 1
    return [T for T in range(1, 1 << n)
            if not table[full & ~T] and all(table[full & ~(T & ~(1 << j))] for j in members(T))]


def smallest_blocking_set(blocking, i: int) -> int | None:
    """Kleinste minimale Blockiermenge, die Ursache i enthält (bei gleicher Größe die mit der kleinsten Bitmaske), sonst None."""
    mine = [T for T in blocking if T >> i & 1]
    return min(mine, key=lambda T: (T.bit_count(), T)) if mine else None


def compare_rows(a, b) -> str:
    """Zeilendominanz: „gleich“, „a“ (a in jeder Spalte mindestens so groß), „b“ oder „kreuzen“."""
    if list(a) == list(b):
        return "gleich"
    if all(x >= y for x, y in zip(a, b)):
        return "a"
    if all(x <= y for x, y in zip(a, b)):
        return "b"
    return "kreuzen"


def sign(x) -> int:
    return (x > 0) - (x < 0)


def pair_signs(values: dict, i: int, j: int) -> dict[str, int]:
    """Je Maß: +1, wenn i vor j steht, -1 umgekehrt, 0 bei Gleichstand."""
    return {m: sign(values[m][i] - values[m][j]) for m in MEASURES}


def reversal_measure_pairs(values: dict, i: int, j: int) -> list[tuple[str, str]]:
    """Maßpaare (a, b), bei denen a die eine Ursache vorn sieht und b die andere. Das erste Maß setzt i oder j vor, das zweite umgekehrt."""
    s = pair_signs(values, i, j)
    out = []
    for x, a in enumerate(MEASURES):
        for b in MEASURES[x + 1:]:
            if s[a] * s[b] < 0:
                out.append((a, b))
    return out


def has_reversal(values: dict, n: int) -> bool:
    return any(reversal_measure_pairs(values, i, j) for i in range(n) for j in range(i + 1, n))


def has_order_difference(values: dict, n: int) -> bool:
    """Irgendein Paar von Ursachen, das zwei Maße verschieden ordnen (auch Gleichstand gegen Ordnung)."""
    return any(len(set(pair_signs(values, i, j).values())) > 1 for i in range(n) for j in range(i + 1, n))
