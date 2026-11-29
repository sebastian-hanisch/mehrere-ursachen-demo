"""PDF-Bericht zu Experiment 1 (fpdf2, nur Kernschriften: Zeichen außerhalb von Latin-1 werden ersetzt)."""

from fpdf import FPDF

import mur_evaluation as ev
import mur_texts as T

REPLACE = {"–": "-", "—": "-", "−": "-", "„": '"', "“": '"', "‚": "'", "‘": "'", "…": "...", "→": "->", " ": " ", "≤": "<=", "≥": ">=",
           "∅": "{}", "β": "Banzhaf", "φ": "Shapley"}


def latin1(text: str) -> str:
    for old, new in REPLACE.items():
        text = text.replace(old, new)
    return text.encode("latin-1", "replace").decode("latin-1")


def plain(text: str) -> str:
    return latin1(text.replace("**", ""))


def table_rows(cm) -> list[list[str]]:
    """Kipptabelle als Text; bei der Abstimmung (alle Ja-Stimmen gleich, bis zu 15 Spalten) gedreht: eine Zeile je k."""
    from math import comb

    n = cm.n
    if cm.key == "abstimmung":
        return [["k (andere weg)", "jede Ja-Stimme"]] + [[str(k), f"{c}/{comb(n - 1, k)}"] for k, c in enumerate(cm.rows[0])]
    rows = [["Ursache"] + [f"k={k}" for k in range(n)]]
    for name, row in zip(cm.names, cm.rows):
        rows.append([name] + [f"{c}/{comb(n - 1, k)}" for k, c in enumerate(row)])
    return rows


def report(cm, mark: int) -> bytes:
    values = ev.values(cm)
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    def line(text, size=10, style="", height=5.5):
        pdf.set_font("Helvetica", style, size)
        pdf.multi_cell(0, height, plain(text), align="L", new_x="LMARGIN", new_y="NEXT")

    line("Mehrere Ursachen: Kippt es, wie nah, wie viel?", 15, "B", 8)
    line(T.LEITFRAGE, 10, "I")
    line("Alle Modelle und Daten sind ausgedacht. Keine Rechts-, Haftungs- oder Moralaussage.", 9, "I")
    pdf.ln(2)
    line("Modell", 12, "B", 7)
    line(cm.text)
    line(f"Minimale hinreichende Mengen: {cm.sufficient}")
    line(f"Minimale Blockiermengen: {cm.blocking}")
    if cm.note:
        line(cm.note)
    pdf.ln(2)
    line("Kipptabelle (Feld: Zahl der Lagen mit k weggenommenen anderen, in denen die Ursache den Ausschlag gibt / mögliche Lagen)", 11, "B")
    grid = table_rows(cm)
    columns = len(grid[0])
    first = 30.0
    width = min(40.0, (190.0 - first) / (columns - 1))
    pdf.set_font("Helvetica", "", 9)
    for row in grid:
        for index, cell in enumerate(row):
            pdf.cell(first if index == 0 else width, 5, latin1(cell), border=1)
        pdf.ln()
    pdf.ln(2)
    line("Vier Maße je Ursache", 11, "B")
    names = ["jede Ja-Stimme"] if cm.key == "abstimmung" else list(cm.names)
    for index, name in enumerate(names):
        line(f"{name}: But-for {'ja' if values['butfor'][index] else 'nein'}, Verantwortungsgrad {ev.frac(values['grad'][index])}, "
             f"Banzhaf {ev.frac(values['banzhaf'][index])}, Shapley {ev.frac(values['shapley'][index])}")
    line(f"Summen: Verantwortungsgrad {ev.frac(sum(values['grad']))}, Banzhaf {ev.frac(sum(values['banzhaf']))}, "
         f"Shapley {ev.frac(sum(values['shapley']))}")
    pdf.ln(2)
    kind, text = ev.verdict_main(cm)
    line("Verdikt", 11, "B")
    line(text)
    pdf.ln(1)
    line(f"Rechenweg für {cm.names[mark]}", 11, "B")
    for label, calc in ev.calculation(cm, mark):
        line(f"{label}: {calc}")
    pdf.ln(1)
    line("Spiel zu Shapley und Banzhaf: v(S) = Ausgang, wenn die Ursachen in S da sind und die übrigen abwesend. Verantwortungsgrad nach Chockler/Halpern; "
         "im flachen monotonen Modell mit lauter eingetretenen Ursachen in allen drei Fassungen gleich.", 9)
    return bytes(pdf.output())
