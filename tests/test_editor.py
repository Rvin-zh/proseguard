import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from proseguard.editor import analyze_doc, count_word_changes, is_single_sentence


class TestEditorHelpers(unittest.TestCase):
    def test_single_sentence_validation(self) -> None:
        self.assertTrue(is_single_sentence("Dr. Smith built a fast parser.")[0])
        self.assertTrue(is_single_sentence("See github.com/Rvin-zh/proseguard for code.")[0])
        self.assertFalse(is_single_sentence("")[0])
        self.assertFalse(is_single_sentence("Line one.\nLine two.")[0])
        self.assertFalse(is_single_sentence("First sentence. Second sentence.")[0])

    def test_word_change_count(self) -> None:
        self.assertEqual(count_word_changes("The cat sat.", "The dog sat."), 1)
        self.assertGreaterEqual(count_word_changes("The cat sat.", "A small dog ran."), 2)

    def test_diagnostics_detect_ai_tells(self) -> None:
        doc = {
            "section_order": ["p1"],
            "sections": {
                "p1": [
                    "We delve into a robust tapestry — it is not just fast, but seamless.",
                    "A concise follow up.",
                    "Another short line.",
                    "Third short line.",
                ]
            },
            "audit_log": [{"op": "add-sentence"}, {"op": "edit-sentence"}],
        }
        report = analyze_doc(doc)
        self.assertIn("delve", report["slop_hits"])
        self.assertIn("robust", report["slop_hits"])
        self.assertIn("seamless", report["slop_hits"])
        self.assertTrue(report["contrast_hits"])
        self.assertEqual(report["em_dashes"], 1)
        self.assertTrue(report["sections"][0]["flat_runs"])


class TestEditorCLI(unittest.TestCase):
    def test_cli_enforces_single_sentence_and_multiword_edit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            doc_path = Path(tmp) / "doc.json"
            cli = [sys.executable, str(ROOT / "scripts" / "doc_editor.py")]

            subprocess.run([*cli, "init", str(doc_path)], check=True)
            subprocess.run([*cli, "set-meta", str(doc_path), "name", "Jane Doe"], check=True)

            # Reject multi-sentence add
            bad_add = subprocess.run(
                [*cli, "add-sentence", str(doc_path), "p1", "One sentence. Two sentences."],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(bad_add.returncode, 0)

            # Accept single sentence
            subprocess.run(
                [*cli, "add-sentence", str(doc_path), "p1", "Initial draft sentence for testing."],
                check=True,
            )

            # Reject 1-word edit
            bad_edit = subprocess.run(
                [*cli, "edit-sentence", str(doc_path), "p1", "0", "Initial draft sentence for checking."],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(bad_edit.returncode, 0)

            # Accept >1-word edit
            subprocess.run(
                [*cli, "edit-sentence", str(doc_path), "p1", "0", "Clean revised sentence verified by tests."],
                check=True,
            )

            data = json.loads(doc_path.read_text(encoding="utf-8"))
            self.assertEqual(data["sections"]["p1"][0], "Clean revised sentence verified by tests.")
            ops = [e["op"] for e in data["audit_log"]]
            self.assertEqual(ops, ["init", "set-meta", "add-sentence", "edit-sentence"])


if __name__ == "__main__":
    unittest.main()
