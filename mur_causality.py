"""Strukturmodelle und die drei Ursachendefinitionen von Halpern/Pearl als vollständige Suche, mit Zeugen (nur für die kleinen Vorrang-Modelle).

Fassungen: „2001“ und „2005“ mit Grad 1/(1 + k), k = kleinste Zahl der in W geänderten Variablen; „2015“ (W nur auf Ist-Werten, Ursache darf eine Menge X sein)
mit Grad 1/(|X| + |W|). Für 2001/2005 werden nur einzelne Variablen als Ursache gerechnet.

Zulässige Welten: `allowed(welt) -> bool` sperrt Belegungen. Angewendet auf die Welt, die aus der Änderung entsteht (AC2(a)); gebraucht nur für die
Steinwurf-Variante mit gesperrter Welt in den Tests und im festen Satz der Seite.
"""

import itertools
from dataclasses import dataclass
from fractions import Fraction

VERSIONS = ("2001", "2005", "2015")


def subsets(items):
    items = list(items)
    for r in range(len(items) + 1):
        yield from itertools.combinations(items, r)


class Model:
    """Wurzeln mit festen Werten (Kontext) und Gleichungen in Auswertungsreihenfolge; `evaluations` zählt die Modellauswertungen."""

    def __init__(self, context: dict, equations: list, labels: dict, out: str = "Y"):
        self.context = dict(context)
        self.equations = list(equations)
        self.labels = dict(labels)
        self.out = out
        self.endo = list(self.context) + [name for name, _ in self.equations if name != out]
        self.evaluations = 0
        self.actual = self.solve({})

    def solve(self, do: dict) -> dict:
        self.evaluations += 1
        v = {name: do.get(name, value) for name, value in self.context.items()}
        for name, fn in self.equations:
            v[name] = do[name] if name in do else int(fn(v))
        return v

    def y(self, do: dict) -> int:
        return self.solve(do)[self.out]


@dataclass(frozen=True)
class Witness:
    """Zeuge einer Ursache. 2001/2005: W mit Werten, davon `changed` geändert. 2015: Ursachenmenge X, W auf Ist-Werten."""
    cause: tuple[str, ...]
    setting: tuple[tuple[str, int], ...]
    changed: tuple[str, ...]

    @property
    def k(self) -> int:
        return len(self.changed)


@dataclass(frozen=True)
class Graded:
    grade: Fraction
    witness: Witness | None


def grade_pearl(m: Model, x: str, updated: bool, allowed=None) -> Graded:
    """HP 2001 (updated=False) bzw. HP 2005 (updated=True) für die einzelne Variable x; kleinstes k, bei Gleichstand das kleinste W."""
    actual, phi = m.actual, m.actual[m.out]
    others = [name for name in m.endo if name != x]
    best = None
    for W in subsets(others):
        for values in itertools.product((0, 1), repeat=len(W)):
            w = dict(zip(W, values))
            changed = tuple(name for name in W if w[name] != actual[name])
            if best is not None and len(changed) >= best.k:
                continue
            flipped = {x: 1 - actual[x], **w}
            world = m.solve(flipped)
            if (allowed is not None and not allowed(world)) or world[m.out] == phi:       # AC2(a)
                continue
            rest = [name for name in others if name not in W]
            parts = list(subsets(W)) if updated else [W]
            if all(m.y({x: actual[x], **{n: w[n] for n in part}, **{n: actual[n] for n in z}}) == phi
                   for part in parts for z in subsets(rest)):                            # AC2(b)
                best = Witness((x,), tuple((name, w[name]) for name in W), changed)
    return Graded(Fraction(0), None) if best is None else Graded(Fraction(1, 1 + best.k), best)


def causes_2015(m: Model, allowed=None) -> list[tuple[tuple[str, ...], tuple[str, ...]]]:
    """Alle minimalen Ursachen nach HP 2015 als (X, W) mit dem kleinsten W; W bleibt auf den Ist-Werten festgehalten."""
    actual, phi = m.actual, m.actual[m.out]
    found = []
    for size in range(1, len(m.endo) + 1):
        for X in itertools.combinations(m.endo, size):
            if any(set(c) < set(X) for c, _ in found):                                   # AC3: Minimalität
                continue
            rest = [name for name in m.endo if name not in X]
            flipped = {name: 1 - actual[name] for name in X}
            for W in subsets(rest):
                world = m.solve({**flipped, **{name: actual[name] for name in W}})
                if world[m.out] != phi and (allowed is None or allowed(world)):
                    found.append((X, W))
                    break
    return found


def grade_2015(m: Model, causes, x: str) -> Graded:
    """Grad nach HP 2015: kleinstes |X| + |W| über alle Ursachen X, die x enthalten (Gradformel nach Alechina/Halpern/Logan, Definition 2.2)."""
    mine = [(X, W) for X, W in causes if x in X]
    if not mine:
        return Graded(Fraction(0), None)
    X, W = min(mine, key=lambda c: (len(c[0]) + len(c[1]), len(c[0]), c[0], c[1]))
    return Graded(Fraction(1, len(X) + len(W)), Witness(tuple(X), tuple((name, m.actual[name]) for name in W), ()))


def grade(m: Model, x: str, version: str, allowed=None) -> Graded:
    if version == "2015":
        return grade_2015(m, causes_2015(m, allowed), x)
    return grade_pearl(m, x, version == "2005", allowed)


def throws_game(m: Model, players) -> tuple[int, ...]:
    """Spiel über die Würfe: v(S) = Ausgang, wenn von den tatsächlichen Würfen nur die in S geschehen; Zwischenvariablen folgen ihren Gleichungen."""
    n = len(players)
    return tuple(m.y({p: (m.context[p] if S >> i & 1 else 0) for i, p in enumerate(players)}) for S in range(1 << n))


# --- die beiden Geschichten ----------------------------------------------------------------------------------------------------------------

STORY_LABELS = {"zwei": "zwei Würfe (Suzy und Billy)", "team": "zwei treffen gemeinsam zuerst (A, B, C)"}
FORM_LABELS = {"grob": "nur Würfe", "fein": "mit Treffer-Variablen"}
THROWERS = {"zwei": ("ST", "BT"), "team": ("A", "B", "C")}
THROWER_NAMES = {"ST": "Suzy", "BT": "Billy", "A": "A", "B": "B", "C": "C"}


def stone(st: int, bt: int, fine: bool) -> Model:
    """Beide werfen auf eine Flasche. Mit Treffer-Variablen: Billy trifft nur, wenn er wirft und Suzy nicht trifft."""
    labels = {"ST": "Suzy wirft", "BT": "Billy wirft", "SH": "Suzy trifft", "BH": "Billy trifft", "Y": "Flasche zerbricht"}
    context = {"ST": st, "BT": bt}
    if fine:
        equations = [("SH", lambda v: v["ST"]), ("BH", lambda v: v["BT"] and not v["SH"]), ("Y", lambda v: v["SH"] or v["BH"])]
    else:
        equations = [("Y", lambda v: v["ST"] or v["BT"])]
    return Model(context, equations, labels)


def team(a: int, b: int, c: int, fine: bool) -> Model:
    """A und C treffen gemeinsam zuerst, wenn beide werfen; B trifft nur, wenn A und C nicht gemeinsam treffen."""
    labels = {"A": "A wirft", "B": "B wirft", "C": "C wirft", "T": "A und C treffen gemeinsam", "BH": "B trifft", "Y": "Flasche zerbricht"}
    context = {"A": a, "B": b, "C": c}
    if fine:
        equations = [("T", lambda v: v["A"] and v["C"]), ("BH", lambda v: v["B"] and not v["T"]), ("Y", lambda v: v["T"] or v["BH"])]
    else:
        equations = [("Y", lambda v: v["B"] or (v["A"] and v["C"]))]
    return Model(context, equations, labels)


def story_model(story: str, fine: bool, throws=(1, 1)) -> Model:
    if story == "zwei":
        return stone(int(throws[0]), int(throws[1]), fine)
    return team(1, 1, 1, fine)


EQUATION_TEXT = {
    ("zwei", False): ["Flasche zerbricht = Suzy wirft oder Billy wirft"],
    ("zwei", True): ["Suzy trifft = Suzy wirft", "Billy trifft = Billy wirft und nicht Suzy trifft", "Flasche zerbricht = Suzy trifft oder Billy trifft"],
    ("team", False): ["Flasche zerbricht = B wirft oder (A wirft und C wirft)"],
    ("team", True): ["A und C treffen gemeinsam = A wirft und C wirft", "B trifft = B wirft und nicht (A und C treffen gemeinsam)",
                     "Flasche zerbricht = A und C treffen gemeinsam oder B trifft"],
}

EDGES = {
    ("zwei", False): [("ST", "Y"), ("BT", "Y")],
    ("zwei", True): [("ST", "SH"), ("BT", "BH"), ("SH", "BH"), ("SH", "Y"), ("BH", "Y")],
    ("team", False): [("A", "Y"), ("B", "Y"), ("C", "Y")],
    ("team", True): [("A", "T"), ("C", "T"), ("B", "BH"), ("T", "BH"), ("T", "Y"), ("BH", "Y")],
}

INHIBITING = {("SH", "BH"), ("T", "BH")}            # Kanten, die den Treffer verhindern (gestrichelt, „nicht“)
