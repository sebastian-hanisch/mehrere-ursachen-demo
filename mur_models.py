"""Die Modelle der Hauptansicht (alle ausgedacht): Namen, Beschreibung in Worten, Kipptabelle, minimale hinreichende Mengen und minimale Blockiermengen.

Bei der Abstimmung sind nur die Ja-Stimmen Ursachen und Spieler; die Nein-Stimmen bleiben fest. Ihre Kipptabelle kommt aus einer geschlossenen Formel,
ohne die 2^y Lagen aufzuzählen (die Aufzählung steht nur in den Tests).
"""

from dataclasses import dataclass
from math import comb

import mur_swing as S

LETTERS = "ABCDEFGH"

MODEL_LABELS = {
    "und_oder": "A und (B oder C)",
    "und": "A und B",
    "oder": "A oder B",
    "mehrheit": "Mehrheit 2 aus 3",
    "oder_und3": "A oder (B und C und D)",
    "mengen": "Mengen mit Schwelle",
    "abstimmung": "Abstimmung",
    "sechs": "Sechs Ursachen",
}


def _sechs(a, b, c, d, e, f):
    return (a and (b or c)) or (d and e and f)


# feste Modelle: (Zahl der Ursachen, Funktion, Beschreibung)
FIXED = {
    "und": (2, lambda a, b: a and b, "Der Ausgang tritt ein, wenn **A und B** beide eintreten."),
    "oder": (2, lambda a, b: a or b, "Der Ausgang tritt ein, wenn **A oder B** eintritt (eine reicht)."),
    "und_oder": (3, lambda a, b, c: a and (b or c), "Der Ausgang tritt ein, wenn **A** eintritt **und** mindestens eine von **B oder C**."),
    "mehrheit": (3, lambda a, b, c: a + b + c >= 2, "Der Ausgang tritt ein, wenn **mindestens zwei von A, B, C** eintreten."),
    "oder_und3": (4, lambda a, b, c, d: a or (b and c and d), "Der Ausgang tritt ein, wenn **A** eintritt **oder** alle drei **B, C, D**."),
    "sechs": (6, _sechs, "Zwei Pfade: Der Ausgang tritt ein, wenn **A und (B oder C)** gilt **oder** alle drei **D, E, F** eintreten."),
}


@dataclass(frozen=True)
class CauseModel:
    key: str
    names: tuple[str, ...]
    occurs: bool                       # tritt der Ausgang mit allen genannten Ursachen ein?
    rows: tuple[tuple[int, ...], ...]  # Kipptabelle
    table: tuple[int, ...] | None      # Wertetabelle (nicht bei der Abstimmung)
    text: str                          # Modell in Worten
    sufficient: str                    # minimale hinreichende Mengen, in Worten
    blocking: str                      # minimale Blockiermengen, in Worten
    blocking_masks: tuple[int, ...] | None
    note: str = ""

    @property
    def n(self) -> int:
        return len(self.names)


def set_name(names, mask: int) -> str:
    return "{" + ", ".join(names[i] for i in S.members(mask)) + "}"


def set_list(names, masks) -> str:
    ordered = sorted(masks, key=lambda m: (m.bit_count(), S.members(m)))
    return ", ".join(set_name(names, m) for m in ordered) if ordered else "keine"


def from_table(key: str, names, table, text: str, note: str = "") -> CauseModel:
    n = len(names)
    occurs = bool(table[(1 << n) - 1])
    rows = tuple(tuple(r) for r in S.swing_rows(n, table))
    suff = S.minimal_sufficient_sets(n, table)
    block = S.minimal_blocking_sets(n, table) if occurs else []
    return CauseModel(key, tuple(names), occurs, rows, tuple(table), text, set_list(names, suff),
                      set_list(names, block) if occurs else "keine (der Ausgang tritt nicht ein)", tuple(block), note)


def fixed_model(key: str) -> CauseModel:
    n, fn, text = FIXED[key]
    return from_table(key, LETTERS[:n], S.truth_table(n, fn), text)


def threshold_model(amounts, threshold: int) -> CauseModel:
    n = len(amounts)
    names = tuple(LETTERS[:n])
    parts = ", ".join(f"{names[i]}: {amounts[i]}" for i in range(n))
    text = (f"Jede Ursache liefert eine feste Menge ({parts}). Der Schaden tritt ein, wenn die Summe der anwesenden Mengen **{threshold} oder mehr** beträgt; "
            f"mit allen Ursachen sind es **{sum(amounts)}**.")
    return from_table("mengen", names, S.threshold_table(amounts, threshold), text)


def majority(total: int) -> int:
    """Nötige Ja-Stimmen bei ungerader Stimmenzahl."""
    return total // 2 + 1


def vote_rows(total: int, yes: int) -> list[list[int]]:
    """Kipptabelle je Ja-Stimme in geschlossener Form: Eine Ja-Stimme gibt den Ausschlag, wenn genau yes - T andere Ja-Stimmen wegfallen."""
    need = majority(total)
    row = [0] * yes
    if yes >= need:
        row[yes - need] = comb(yes - 1, yes - need)
    return [list(row) for _ in range(yes)]


def vote_model(total: int, yes: int) -> CauseModel:
    need = majority(total)
    occurs = yes >= need
    names = tuple(f"Ja {i + 1}" for i in range(yes))
    text = (f"**{total} Stimmen**, angenommen ab **{need} Ja**. Abgestimmt wurde **{yes}:{total - yes}**, der Beschluss ist "
            f"{'angenommen' if occurs else 'abgelehnt'}.")
    if occurs:
        size = yes - need + 1
        sufficient = f"jede Gruppe aus {need} der {yes} Ja-Stimmen ({comb(yes, need)} Mengen)"
        blocking = f"jede Gruppe aus {size} der {yes} Ja-Stimmen ({comb(yes, size)} Mengen)"
    else:
        sufficient = f"keine: es fehlen {need - yes} Ja-Stimmen"
        blocking = "keine (der Ausgang tritt nicht ein)"
    note = "Spieler sind nur die Ja-Stimmen (Nein-Stimmen hätten Grad 0)."
    rows = tuple(tuple(r) for r in vote_rows(total, yes))
    return CauseModel("abstimmung", names, occurs, rows, None, text, sufficient, blocking, None, note)


def vote_smallest_blocking(total: int, yes: int, i: int) -> int | None:
    """Eine kleinste minimale Blockiermenge, die Ja-Stimme i enthält (als Bitmaske); alle sind gleich groß."""
    need = majority(total)
    if yes < need:
        return None
    size = yes - need + 1
    others = [j for j in range(yes) if j != i][: size - 1]
    return sum(1 << j for j in [i, *others])


def build(model: str, amounts=(), threshold: int = 1, total: int = 3, yes: int = 2) -> CauseModel:
    if model == "mengen":
        return threshold_model(tuple(amounts), threshold)
    if model == "abstimmung":
        return vote_model(total, yes)
    return fixed_model(model)


def number_of_causes(model: str, n_amounts: int, yes: int) -> int:
    if model == "mengen":
        return n_amounts
    if model == "abstimmung":
        return yes
    return FIXED[model][0]


def smallest_blocking(cm: CauseModel, i: int, total: int = 3) -> int | None:
    if cm.key == "abstimmung":
        return vote_smallest_blocking(total, cm.n, i)
    return S.smallest_blocking_set(cm.blocking_masks, i)
