import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from proseguard.detector import analyze_voice_sample, score_document, sentence_length_metrics


class TestDetector(unittest.TestCase):
    def test_sentence_length_metrics(self) -> None:
        flat = sentence_length_metrics([18, 19, 18, 19])
        self.assertLess(flat["sd"], 1.0)
        self.assertEqual(flat["short_share"], 0.0)

        varied = sentence_length_metrics([8, 25, 11, 29])
        self.assertGreater(varied["sd"], 7.0)
        self.assertGreater(varied["delta"], 10.0)
        self.assertEqual(varied["short_share"], 0.5)

    def test_score_distinguishes_slop_from_clean_prose(self) -> None:
        ai_doc = {
            "section_order": ["p1"],
            "sections": {
                "p1": [
                    "We delve into a robust tapestry — not only fast, but seamless, highlighting real impact.",
                    "We foster a pivotal landscape of innovation, underscoring our commitment.",
                    "We navigate intricate challenges across a vibrant realm of solutions.",
                ]
            },
        }
        clean_doc = {
            "section_order": ["p1"],
            "sections": {
                "p1": [
                    "Our retrieval tool failed on long legal contracts.",
                    "Testing 40 queries showed that chunk overlap fixed half of those misses, while the remaining errors came from the reader.",
                    "We added citation checks.",
                ]
            },
        }
        ai_res = score_document(ai_doc)
        clean_res = score_document(clean_doc)
        self.assertGreaterEqual(ai_res["ai_risk_score"], 50)
        self.assertEqual(ai_res["risk_band"], "high")
        self.assertLessEqual(clean_res["ai_risk_score"], 15)
        self.assertEqual(clean_res["risk_band"], "low")
        self.assertGreater(len(ai_res["directives"]), 0)

    def test_over_punctuation_detection(self) -> None:
        punct_doc = {
            "section_order": ["p1"],
            "sections": {
                "p1": [
                    "We built a fast system; however, it failed later!",
                    "First, we checked logs, second, we checked memory, third, we checked disk, fourth, we checked network...",
                    "The result (as expected) was clear (after testing) and simple (with no errors).",
                ]
            },
        }
        res = score_document(punct_doc)
        self.assertGreater(res["counts"]["over_punctuation"], 0)
        types = {d["type"] for d in res["directives"]}
        self.assertIn("semicolon_overuse", types)
        self.assertIn("exclamation_mark", types)
        self.assertIn("comma_overload", types)
        self.assertIn("ellipsis", types)
        self.assertIn("parenthetical_overuse", types)

    def test_voice_calibration_and_cli(self) -> None:
        sample = "I built the parser in Python. It failed on nested tables, so I wrote 20 tests. That didn't take long."
        prof = analyze_voice_sample(sample)
        self.assertEqual(prof["sentences"], 3)
        self.assertEqual(prof["contractions"], 1)
        self.assertGreater(prof["sd_words"], 2.0)

        with tempfile.TemporaryDirectory() as tmp:
            doc_path = Path(tmp) / "cal.json"
            cli = [sys.executable, str(ROOT / "scripts" / "doc_editor.py")]
            subprocess.run([*cli, "init", str(doc_path)], check=True)
            res = subprocess.run(
                [*cli, "calibrate", str(doc_path), "--sample", sample],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("Calibrated voice from 3 sentence(s)", res.stdout)
            data = json.loads(doc_path.read_text(encoding="utf-8"))
            self.assertEqual(data["metadata"]["voice_sample"], sample)
            self.assertEqual(data["metadata"]["voice_profile"]["sentences"], 3)

    def test_score_and_loop_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            doc_path = Path(tmp) / "loop.json"
            cli = [sys.executable, str(ROOT / "scripts" / "doc_editor.py")]
            subprocess.run([*cli, "init", str(doc_path)], check=True)
            subprocess.run(
                [*cli, "add-sentence", str(doc_path), "p1", "We delve into a robust landscape."],
                check=True,
            )
            subprocess.run(
                [*cli, "edit-sentence", str(doc_path), "p1", "0", "We leverage a seamless tapestry, highlighting impact."],
                check=True,
            )

            fail_loop = subprocess.run(
                [*cli, "loop", str(doc_path), "--target-score", "15", "--fail-on-target"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(fail_loop.returncode, 2)

            subprocess.run(
                [*cli, "edit-sentence", str(doc_path), "p1", "0", "Our parser caught three schema bugs in testing."],
                check=True,
            )
            pass_loop = subprocess.run(
                [*cli, "loop", str(doc_path), "--target-score", "15", "--fail-on-target", "--json"],
                capture_output=True,
                text=True,
                check=True,
            )
            payload = json.loads(pass_loop.stdout)
            self.assertTrue(payload["passed"])
            self.assertLessEqual(payload["current_score"], 15)


if __name__ == "__main__":
    unittest.main()
