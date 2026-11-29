"""Feste Texte: Wortlaut der Linie, Leitfrage, keine Links auf Stücke ohne Adresse, keine Wörter aus der Planung, KaTeX-taugliche Formeln."""

import ast
import re

import mur_texts as T
from conftest import ROOT

# Die drei Formelsätze am Anfang gelten wörtlich auch im Stück zum Projektverzug (tests/test_kopie.py); der Schlusssatz steht nur hier.
LINE_WORDING = ("Grad nach Chockler/Halpern auf HP 2001 bzw. 2005: **1/(1 + k)**, k = kleinste Zahl der in **W geänderten** Variablen. HP 2015: "
                "**1/(|X| + |W|)**, kleinste Summe über alle Ursachen X, die die Variable enthalten; X = Ursachenmenge, W = auf den Ist-Werten "
                "festgehaltene Variablen. Im flachen monotonen Modell mit lauter eingetretenen Ursachen: **1/(Größe der kleinsten minimalen Blockiermenge, "
                "die die Ursache enthält; 0, wenn keine sie enthält)**. Satz über den eindeutig höchsten Grad: Er gilt für **einzelne Ursachen** in diesem "
                "Modell (Beweis unten).")

SOURCE_FILES = sorted(ROOT.glob("*.py")) + [ROOT / "README.md"]


def visible_strings():
    out = []
    for path in sorted(ROOT.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        docstrings = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body:
                first = node.body[0]
                if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                    docstrings.add(id(first.value))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
                out.append((path.name, node.value))
    return out


def test_gradformeln_wortgleich():
    assert T.GRADE_WORDING == LINE_WORDING


def test_leitfrage_wortgleich_in_einleitung():
    assert T.LEITFRAGE == "Was legt die Antwort fest: Daten, Mechanismus, Rechenregel oder Auswahl?"
    assert T.LEITFRAGE in T.INTRO


def test_keine_links_auf_stuecke_ohne_adresse():
    # Die Linienseite konzepte-ursachenzuschreibung.html steht im Footer; live erst nach dem Upload der Website
    others = ("notwendig-hinreichend", "gleiche-experimente", "verzug-zurechnung", "rekord-ausloeser", "ursachenzurechnung.html")
    for path in SOURCE_FILES:
        content = path.read_text(encoding="utf-8")
        for other in others:
            assert other not in content, (path.name, other)


def test_nur_gepruefte_demo_links():
    allowed = {"shapley-demo", "machtindex-demo", "monte-carlo-gradient-demo", "mehrere-ursachen-demo"}  # die letzte ist der eigene Live-Link
    for path in sorted(ROOT.glob("*.py")) + [ROOT / "README.md"]:
        for slug in re.findall(r"https://sebastianhanisch-([a-z0-9-]+)\.streamlit\.app", path.read_text(encoding="utf-8")):
            assert slug in allowed, (path.name, slug)


def test_keine_woerter_aus_der_planung_in_sichtbaren_texten():
    words = ("Phase 0", "Prüfer", "Korrekturrunde", "Vormessung", "Zuschnitt", "PLAN-0")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for word in words:
        assert word not in readme, word
        for name, text in visible_strings():
            if name == "mur_rng.py":
                continue
            assert word not in text, (name, word)


def test_kein_traegt_und_kein_gedankenstrich_im_fliesstext():
    for name, text in visible_strings():
        if name in ("mur_rng.py", "mur_pdf_export.py"):
            continue
        assert not re.search(r"\btr(ä|a)g(t|en|e)\b", text), (name, text)
        assert " — " not in text
        assert " – " not in text or text.startswith("Mehrere Ursachen – ") or "Sebastian Hanisch" in text, (name, text)


def test_importanzmasse_genau_ein_satz():
    app_text = (ROOT / "app.py").read_text(encoding="utf-8")
    assert app_text.count("T.IMPORTANCE") == 1
    assert T.IMPORTANCE.count(". ") == 0 and "Birnbaum" in T.IMPORTANCE and "arXiv 2101.08205" in T.IMPORTANCE


def test_formeln_ohne_ungeschuetztes_prozent():
    for formula in (*T.FORMULAS, T.POPULATION_FORMULA):
        assert not re.search(r"(?<!\\)%", formula)
    for block in (T.FORMULAS_HEAD, T.PROOFS, T.POPULATION_FORMULAS, T.POPULATION_PROOF, T.SPIEL):
        for math_part in re.findall(r"\$([^$]+)\$", block):
            assert not re.search(r"(?<!\\)%", math_part), math_part
