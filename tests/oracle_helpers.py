"""Unabhängige Rechenwege für die Tests (ohne Kipptabelle, ohne die Suchfunktionen der Demo)."""

import itertools
import math
from fractions import Fraction as Fr


def monotone_functions(n):
    """Alle monotonen Wertetabellen mit n Variablen (rekursiv als Paare a <= b)."""
    if n == 0:
        return [(0,), (1,)]
    smaller = monotone_functions(n - 1)
    return [a + b for a in smaller for b in smaller if all(p <= q for p, q in zip(a, b))]


def nonconstant_monotone(n):
    return [t for t in monotone_functions(n) if t[0] != t[-1]]


def shapley_orders(n, v):
    """Shapley über alle Reihenfolgen."""
    out = [0] * n
    for perm in itertools.permutations(range(n)):
        s = 0
        for i in perm:
            out[i] += v[s | 1 << i] - v[s]
            s |= 1 << i
    return [Fr(x, math.factorial(n)) for x in out]


def shapley_subsets(n, v):
    """Shapley über alle Teilmengen mit dem Gewicht |S|! (n-1-|S|)! / n!."""
    out = []
    for i in range(n):
        total = Fr(0)
        for s in range(1 << n):
            if not s >> i & 1:
                size = bin(s).count("1")
                total += Fr(math.factorial(size) * math.factorial(n - 1 - size), math.factorial(n)) * (v[s | 1 << i] - v[s])
        out.append(total)
    return out


def banzhaf_count(n, v):
    return [Fr(sum(v[s | 1 << i] - v[s] for s in range(1 << n) if not s >> i & 1), 2 ** (n - 1)) for i in range(n)]


def butfor_direct(n, t, present=None):
    present = (1 << n) - 1 if present is None else present
    return [int(bool(present >> i & 1) and bool(t[present]) and not t[present & ~(1 << i)]) for i in range(n)]


def min_blocking_grade(n, t, present=None):
    """1 / Größe der kleinsten MINIMALEN Blockiermenge (aus anwesenden Ursachen), die i enthält; 0, wenn keine."""
    present = (1 << n) - 1 if present is None else present
    members = [i for i in range(n) if present >> i & 1]
    blocking = [set(c) for r in range(1, len(members) + 1) for c in itertools.combinations(members, r)
                if not t[present & ~sum(1 << i for i in c)]]
    minimal = [b for b in blocking if not any(other < b for other in blocking)]
    return [Fr(1, min(len(b) for b in minimal if i in b)) if any(i in b for b in minimal) else Fr(0) for i in range(n)]


def literal_blocking_grade(n, t):
    """Die falsche Lesart ohne das Wort „minimal“."""
    full = (1 << n) - 1
    out = []
    for i in range(n):
        sizes = [bin(b).count("1") for b in range(1, 1 << n) if b >> i & 1 and not t[full & ~b]]
        out.append(Fr(1, min(sizes)) if sizes else Fr(0))
    return out


def sign(x):
    return (x > 0) - (x < 0)


# --- Ursachendefinitionen als Quantoren über alle Teilbelegungen ------------------------------------------------------------------------

class World:
    """Strukturmodell als Tabelle aller 3^m Eingriffe (je Variable: nicht gesetzt, 0 oder 1)."""

    def __init__(self, roots, equations, allowed=None):
        self.names = list(roots) + [n for n, _ in equations if n != "Y"]
        self.allowed = allowed
        self.table = {}
        for choice in itertools.product((None, 0, 1), repeat=len(self.names)):
            do = {n: v for n, v in zip(self.names, choice) if v is not None}
            v = {n: do.get(n, x) for n, x in roots.items()}
            for n, fn in equations:
                v[n] = do[n] if n in do else int(fn(v))
            self.table[frozenset(do.items())] = v
        self.actual = self.table[frozenset()]

    def run(self, do):
        return self.table[frozenset(do.items())]

    def admissible(self, do, reading):
        """reading „welt“: die entstehende Welt muss zulässig sein; „teilbelegung“: die gesetzte Teilbelegung muss zu einer zulässigen Welt ergänzbar sein."""
        if self.allowed is None:
            return True
        if reading == "welt":
            return self.allowed(self.run(do))
        for world in self.table.values():
            if all(world[k] == v for k, v in do.items()) and self.allowed(world):
                return True
        return False


def pearl_grade(w: World, x: str, updated: bool, reading="welt", in_w=()):
    """HP 2001 / 2005: alle Eingriffe, die X ändern; W = die übrigen gesetzten Variablen. `in_w`: Variablen, die in W stehen müssen."""
    act, phi = w.actual, w.actual["Y"]
    best = None
    for do_items in w.table:
        do = dict(do_items)
        if do.get(x) != 1 - act[x] or any(name != x and name not in do for name in in_w):
            continue
        chosen = {k: v for k, v in do.items() if k != x}
        if not w.admissible(do, reading) or w.run(do)["Y"] == phi:
            continue
        rest = [n for n in w.names if n != x and n not in chosen]
        subsets_w = [dict(c) for r in range(len(chosen) + 1) for c in itertools.combinations(chosen.items(), r)] if updated else [chosen]
        subsets_z = [c for r in range(len(rest) + 1) for c in itertools.combinations(rest, r)]
        if all(w.run({x: act[x], **part, **{n: act[n] for n in z}})["Y"] == phi for part in subsets_w for z in subsets_z):
            k = sum(v != act[n] for n, v in chosen.items())
            best = k if best is None else min(best, k)
    return Fr(0) if best is None else Fr(1, 1 + best)


def modified_causes(w: World, reading="welt"):
    """HP 2015: (X, kleinstes |W|) für alle minimalen X; W nur auf Ist-Werten."""
    act, phi = w.actual, w.actual["Y"]
    sizes = {}
    for do_items in w.table:
        do = dict(do_items)
        changed = frozenset(k for k, v in do.items() if v != act[k])
        if not changed or w.run(do)["Y"] == phi or not w.admissible(do, reading):
            continue
        held = len(do) - len(changed)
        sizes[changed] = min(held, sizes.get(changed, held))
    return {X: size for X, size in sizes.items() if not any(Y < X for Y in sizes)}


def modified_grade(w: World, x: str, reading="welt"):
    mine = [len(X) + size for X, size in modified_causes(w, reading).items() if x in X]
    return Fr(1, min(mine)) if mine else Fr(0)


def flat_world(n, t, ctx):
    names = [f"x{i}" for i in range(n)]
    roots = {name: (ctx >> i) & 1 for i, name in enumerate(names)}
    return World(roots, [("Y", lambda v: t[sum(v[name] << i for i, name in enumerate(names))])]), names


def stone_world(st, bt, form, allowed=None):
    roots = {"ST": st, "BT": bt}
    if form == "grob":
        eqs = [("Y", lambda v: v["ST"] or v["BT"])]
    elif form == "fein":
        eqs = [("SH", lambda v: v["ST"]), ("BH", lambda v: v["BT"] and not v["SH"]), ("Y", lambda v: v["SH"] or v["BH"])]
    elif form == "nur_sh":
        eqs = [("SH", lambda v: v["ST"]), ("Y", lambda v: v["SH"] or v["BT"])]
    else:  # nur_bh
        eqs = [("BH", lambda v: v["BT"] and not v["ST"]), ("Y", lambda v: v["ST"] or v["BH"])]
    return World(roots, eqs, allowed)


def team_world(form):
    roots = {"A": 1, "B": 1, "C": 1}
    if form == "grob":
        eqs = [("Y", lambda v: v["B"] or (v["A"] and v["C"]))]
    else:
        eqs = [("T", lambda v: v["A"] and v["C"]), ("BH", lambda v: v["B"] and not v["T"]), ("Y", lambda v: v["T"] or v["BH"])]
    return World(roots, eqs)


LOCKED = lambda v: not (v["ST"] == 0 and v["BT"] == 1 and v["BH"] == 0)      # Welt „Suzy wirft nicht, Billy wirft, Billy trifft nicht“ verboten


# --- Bevölkerung ohne Kenntnis der Demo-Formeln ------------------------------------------------------------------------------------------

def population_direct(n, t, dist):
    """P(Y), einzeln entfernt und gemittelt direkt aus P(Y nach Entfernen)."""
    def p_y(off):
        return sum((p for x, p in dist.items() if t[x & ~off]), Fr(0))

    p = p_y(0)
    w = [(p - p_y(s)) / p for s in range(1 << n)]
    single = [w[1 << i] for i in range(n)]
    averaged = [Fr(0)] * n
    for perm in itertools.permutations(range(n)):
        off = 0
        for i in perm:
            averaged[i] += (w[off | 1 << i] - w[off]) / math.factorial(n)
            off |= 1 << i
    return p, single, averaged


def case_means(n, t, dist):
    """Mittel über die Fälle mit Y von but-for und vom Fall-Shapley (Spiel v(S) = f(S und x))."""
    p = sum((q for x, q in dist.items() if t[x]), Fr(0))
    butfor = [Fr(0)] * n
    shapley = [Fr(0)] * n
    for x, q in dist.items():
        if not t[x] or not q:
            continue
        sh = shapley_orders(n, [t[s & x] for s in range(1 << n)])
        for i in range(n):
            shapley[i] += q / p * sh[i]
            butfor[i] += q / p * int(bool(x >> i & 1) and not t[x & ~(1 << i)])
    return butfor, shapley


def independent(q):
    out = {}
    for x in range(1 << len(q)):
        p = Fr(1)
        for i, qi in enumerate(q):
            p *= qi if x >> i & 1 else 1 - qi
        out[x] = p
    return out
