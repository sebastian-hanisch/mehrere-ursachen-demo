"""Zählung über ALLE nicht konstanten monotonen Funktionen mit 2 bis 6 Ursachen: Wie oft ordnen die vier Maße Ursachen verschieden?

    python tools/mur_make_counts.py            # schreibt mur_counts.json
    python tools/mur_make_counts.py --check    # rechnet neu und vergleicht mit der Datei (Exit 1 bei Abweichung)

Rechenweg (ganzzahlig, daher plattformfest): Jede Funktion ist eine Bitmaske über die 2^n Lagen (höchstens 64 Bit). Die Kipptabelle entsteht bitparallel
(Bit S der Kippmaske von Ursache i: f(S) = 0 und f(S mit i) = 1). Daraus, ohne Brüche:
    Shapley mal n!          = Summe über s von c_s * s! * (n-1-s)!     (s = Zahl der anwesenden anderen)
    Banzhaf mal 2^(n-1)     = Summe über s von c_s
    Verantwortungsgrad      steigt mit dem größten s, für das c_s > 0 ist (k = n-1-s weggenommene andere)
Zähleinheit: beschriftete Funktionen, jede einmal, auch mit wirkungslosen Variablen. Der Anteil ist keine Häufigkeit in Anwendungen.
Verarbeitet wird in Blöcken, damit der Speicherbedarf bei n = 6 klein bleibt. Braucht numpy ab 2.0 (np.bitwise_count).
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "mur_counts.json"
NAMES = ("butfor", "grad", "shapley", "banzhaf")
DEDEKIND = {2: 6, 3: 20, 4: 168, 5: 7581, 6: 7828354}          # Zahl aller monotonen Funktionen (Dedekind-Zahlen)
CHUNK = 500_000


def monotone_tables(n: int) -> np.ndarray:
    """Alle monotonen Funktionen mit n Variablen als Bitmasken (rekursiv als Paare a <= b)."""
    tables = np.array([0, 1], dtype=np.uint64)
    for m in range(1, n + 1):
        half = np.uint64(1 << (m - 1))
        parts = [a | (tables[(a & ~tables) == 0] << half) for a in tables]
        tables = np.concatenate(parts)
    return tables


def swing_counts(n: int, tables: np.ndarray) -> np.ndarray:
    """c[i, s, Funktion]: Zahl der Mengen aus s anderen anwesenden Ursachen, in denen i den Ausschlag gibt."""
    c = np.zeros((n, n, len(tables)), dtype=np.int16)
    for i in range(n):
        masks = [0] * n
        for S in range(1 << n):
            if not S >> i & 1:
                masks[bin(S).count("1")] |= 1 << S
        swing = (tables >> np.uint64(1 << i)) & ~tables
        for s in range(n):
            c[i, s] = np.bitwise_count(swing & np.uint64(masks[s]))
    return c


def integer_measures(n: int, c: np.ndarray) -> dict[str, np.ndarray]:
    """Je Maß eine ganzzahlige Größe mit derselben Ordnung wie der Bruchwert."""
    weights = [math.factorial(s) * math.factorial(n - 1 - s) for s in range(n)]
    shapley = sum(c[:, s].astype(np.int32) * weights[s] for s in range(n))
    banzhaf = c.sum(axis=1, dtype=np.int32)
    grad = np.zeros_like(banzhaf)
    for s in range(n):
        grad = np.where(c[:, s] > 0, s + 1, grad)
    butfor = (c[:, n - 1] > 0).astype(np.int32)
    return {"butfor": butfor, "grad": grad, "shapley": shapley, "banzhaf": banzhaf}


def flags(n: int, m: dict) -> tuple[dict, dict]:
    """Je Maßpaar: Funktionen mit Umkehr bzw. mit irgendeinem Unterschied der Ordnung."""
    size = m["grad"].shape[1]
    reverse, differ = {}, {}
    for a, b in itertools.combinations(NAMES, 2):
        rev = np.zeros(size, dtype=bool)
        dif = np.zeros(size, dtype=bool)
        for i, j in itertools.combinations(range(n), 2):
            sa = np.sign(m[a][i] - m[a][j])
            sb = np.sign(m[b][i] - m[b][j])
            rev |= (sa * sb) < 0
            dif |= sa != sb
        reverse[(a, b)] = rev
        differ[(a, b)] = dif
    return reverse, differ


def unique_top_grade(n: int, m: dict) -> tuple[np.ndarray, bool]:
    """Funktionen mit genau einer Ursache auf dem höchsten Grad; dazu: Ist dieser Grad dann immer 1 und die Ursache bei Shapley und Banzhaf allein vorn?"""
    grad = m["grad"]
    top = grad.max(axis=0)
    unique = ((grad == top).sum(axis=0) == 1) & (top > 0)
    arg = grad.argmax(axis=0)
    cols = np.arange(grad.shape[1])
    ok = bool((top[unique] == n).all())
    for key in ("shapley", "banzhaf"):
        value = m[key]
        mine = value[arg, cols]
        others = np.where(np.arange(n)[:, None] == arg[None, :], -1, value).max(axis=0)
        ok = ok and bool((mine[unique] > others[unique]).all())
    return unique, ok


def minimal_set_stats(n: int, tables: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Je Funktion: Zahl der minimalen hinreichenden Mengen und Summe ihrer Größen."""
    covered = np.zeros_like(tables)
    for j in range(n):
        without = sum(1 << S for S in range(1 << n) if not S >> j & 1)
        covered |= (tables & np.uint64(without)) << np.uint64(1 << j)
    minimal = tables & ~covered
    number = np.bitwise_count(minimal).astype(np.int32)
    total = np.zeros(len(tables), dtype=np.int32)
    for s in range(n + 1):
        mask = sum(1 << S for S in range(1 << n) if bin(S).count("1") == s)
        total += s * np.bitwise_count(minimal & np.uint64(mask)).astype(np.int32)
    return number, total


def count_n(n: int) -> dict:
    tables = monotone_tables(n)
    if len(tables) != DEDEKIND[n] or len(np.unique(tables)) != len(tables):
        raise AssertionError(f"Aufzählung bei n = {n} stimmt nicht mit der Dedekind-Zahl überein")
    constant = np.uint64((1 << (1 << n)) - 1)
    tables = tables[(tables != 0) & (tables != constant)]
    pairs = list(itertools.combinations(NAMES, 2))
    reversal = {p: 0 for p in pairs}
    difference = {p: 0 for p in pairs}
    unique_count, theorem_ok = 0, True
    smallest = None
    for start in range(0, len(tables), CHUNK):
        part = tables[start:start + CHUNK]
        m = integer_measures(n, swing_counts(n, part))
        reverse, differ = flags(n, m)
        for p in pairs:
            reversal[p] += int(reverse[p].sum())
            difference[p] += int(differ[p].sum())
        unique, ok = unique_top_grade(n, m)
        unique_count += int(unique.sum())
        theorem_ok = theorem_ok and ok
        hit = reverse[("grad", "shapley")]
        if hit.any():
            number, total = minimal_set_stats(n, part[hit])
            order = np.lexsort((part[hit], total, number))
            best = (int(number[order[0]]), int(total[order[0]]))
            if smallest is None or best < smallest:
                smallest = best
    return {
        "funktionen": int(len(tables)),
        "umkehr": {f"{a}/{b}": reversal[(a, b)] for a, b in pairs},
        "unterschied": {f"{a}/{b}": difference[(a, b)] for a, b in pairs},
        "eindeutige_spitze": unique_count,
        "satz_spitze_ohne_ausnahme": theorem_ok,
        "kleinstes_umkehrbeispiel": None if smallest is None else {"minimale_mengen": smallest[0], "eintraege": smallest[1]},
    }


def compute(sizes=(2, 3, 4, 5, 6)) -> dict:
    return {str(n): count_n(n) for n in sizes}


def payload(counts: dict) -> dict:
    return {"quelle": "tools/mur_make_counts.py: alle nicht konstanten monotonen Funktionen, jede einmal (ganzzahlig gezählt)",
            "stand": "2026-11-28", "n": counts}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="neu rechnen und mit mur_counts.json vergleichen")
    args = parser.parse_args(argv)
    start = time.perf_counter()
    counts = compute()
    seconds = time.perf_counter() - start
    if args.check:
        stored = json.loads(OUTPUT.read_text(encoding="utf-8"))["n"]
        same = stored == counts
        print(f"Vergleich mit {OUTPUT.name}: {'gleich' if same else 'ABWEICHUNG'} ({seconds:.0f} s)")
        return 0 if same else 1
    OUTPUT.write_text(json.dumps(payload(counts), ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{OUTPUT.name} geschrieben ({seconds:.0f} s)")
    for key, row in counts.items():
        print(key, row["funktionen"], row["umkehr"], row["unterschied"]["grad/shapley"], row["eindeutige_spitze"], row["satz_spitze_ohne_ausnahme"],
              row["kleinstes_umkehrbeispiel"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
