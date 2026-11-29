"""Kopierte Dateien und Texte stimmen mit ihrer Quelle überein, falls die Quelle neben diesem Repo liegt (sonst überspringt sich der Test, etwa in der CI)."""

import ast

import pytest

from conftest import ROOT

SOURCES = {
    "mur_rng.py": ROOT.parent / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py",
    "modul_frisch.py": ROOT.parent / "blockplan-demo" / "modul_frisch.py",
}


@pytest.mark.parametrize("name", list(SOURCES))
def test_kopie_stimmt_mit_der_quelle_ueberein_falls_vorhanden(name):
    source = SOURCES[name]
    if not source.exists():
        pytest.skip(f"Quelle {source} liegt nicht neben diesem Repo")
    assert (ROOT / name).read_text(encoding="utf-8").replace("\r\n", "\n") == source.read_text(encoding="utf-8").replace("\r\n", "\n")


def test_gradformeln_wortgleich_mit_dem_stueck_zum_projektverzug_falls_vorhanden():
    """Die drei Formelsätze stehen im Stück zum Projektverzug wortgleich (dort ohne den Schlusssatz zum eindeutig höchsten Grad)."""
    source = ROOT.parent / "verzug-zurechnung-demo" / "vzz_texts.py"
    if not source.exists():
        pytest.skip("verzug-zurechnung-demo liegt nicht neben diesem Repo")
    tree = ast.parse(source.read_text(encoding="utf-8"))
    values = [ast.literal_eval(node.value) for node in tree.body
              if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "DEGREE_WORDING" for t in node.targets)]
    if not values:
        pytest.skip("verzug-zurechnung-demo nennt keinen DEGREE_WORDING-Text")
    import mur_texts as T

    formulas = T.GRADE_WORDING.split(" Satz über den eindeutig höchsten Grad:")[0]
    assert values[0] == formulas


def test_rng_liefert_die_bekannte_splitmix64_folge():
    """Bekannte Referenzwerte von SplitMix64 mit Zustand 0."""
    import mur_rng

    rng = mur_rng.SplitMix64(0)
    assert [rng.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]
