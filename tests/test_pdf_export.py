"""PDF-Bericht: für jedes Modell erzeugbar, ohne Zeichen, die in den Kernschriften zu „?“ werden."""

import pytest

import mur_models as M
import mur_pdf_export as PDF


CASES = [M.fixed_model(k) for k in M.FIXED] + [M.threshold_model((50, 45, 5), 51), M.threshold_model((50, 45, 5), 200),
         M.threshold_model((1, 2, 3, 4, 5, 6), 11), M.vote_model(11, 11), M.vote_model(15, 15), M.vote_model(15, 7)]


@pytest.mark.parametrize("cm", CASES, ids=lambda c: f"{c.key}-{c.n}-{c.occurs}")
def test_report_builds_without_question_marks(cm, monkeypatch):
    seen = []
    original = PDF.latin1
    monkeypatch.setattr(PDF, "latin1", lambda text: seen.append((text, original(text))) or original(text))
    data = PDF.report(cm, 0)
    assert data.startswith(b"%PDF") and len(data) > 1000
    assert seen
    for before, after in seen:
        assert after.count("?") == before.count("?"), before


def test_report_states_leitfrage_and_made_up_models(monkeypatch):
    seen = []
    original = PDF.latin1
    monkeypatch.setattr(PDF, "latin1", lambda text: seen.append(text) or original(text))
    PDF.report(M.fixed_model("sechs"), 3)
    page = "\n".join(seen)
    assert "Was legt die Antwort fest: Daten, Mechanismus, Rechenregel oder Auswahl?" in page
    assert "ausgedacht" in page and "Keine Rechts-, Haftungs- oder Moralaussage." in page
    assert "Rechenweg für D" in page and "Der Verantwortungsgrad setzt D vor B" in page


def test_vote_table_is_turned_one_row_per_k():
    rows = PDF.table_rows(M.vote_model(15, 15))
    assert rows[0] == ["k (andere weg)", "jede Ja-Stimme"] and len(rows) == 16
    assert rows[8] == ["7", "3432/3432"] and rows[1] == ["0", "0/1"]


@pytest.mark.parametrize("cm", CASES, ids=lambda c: f"{c.key}-{c.n}")
def test_every_table_cell_fits_its_column(cm):
    """Jede Zelle ist schmaler als ihre Spalte (Helvetica 9 pt, wie im Bericht)."""
    from fpdf import FPDF

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "", 9)
    grid = PDF.table_rows(cm)
    width = min(40.0, 160.0 / (len(grid[0]) - 1))
    for row in grid:
        for index, cell in enumerate(row):
            assert pdf.get_string_width(PDF.latin1(cell)) + 2 <= (30.0 if index == 0 else width), cell
