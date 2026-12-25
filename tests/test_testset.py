"""Le jeu d'évaluation du RAG doit rester valide."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_testset_is_valid_and_points_to_existing_pdfs():
    tests = json.loads((ROOT / "eval" / "testset.json").read_text(encoding="utf-8"))
    assert len(tests) >= 10
    pdfs = {p.name for p in (ROOT / "pdfs").glob("*.pdf")}
    for t in tests:
        assert t["question"].strip() and t["keywords"]
        assert t["source"] in pdfs, f"source inconnue : {t['source']}"
