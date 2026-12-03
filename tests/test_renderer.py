import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

try:
    import pypdf  # noqa: F401
    import reportlab  # noqa: F401
    HAS_PDF_DEPS = True
except ImportError:
    HAS_PDF_DEPS = False


@unittest.skipUnless(HAS_PDF_DEPS, "reportlab and pypdf required for PDF rendering tests")
class TestRenderer(unittest.TestCase):
    def test_render_letter_and_verify_ligatures(self) -> None:
        from proseguard.renderer import render_letter_pdf, verify_pdf

        with tempfile.TemporaryDirectory() as tmp:
            doc_path = Path(tmp) / "letter.json"
            pdf_path = Path(tmp) / "letter.pdf"
            cli = [sys.executable, str(ROOT / "scripts" / "doc_editor.py")]

            subprocess.run([*cli, "init", str(doc_path)], check=True)
            subprocess.run([*cli, "set-meta", str(doc_path), "name", "Jane Doe"], check=True)
            subprocess.run([*cli, "set-meta", str(doc_path), "contact", "London, UK | jane@example.com"], check=True)
            subprocess.run([*cli, "set-meta", str(doc_path), "title", "Motivation Letter"], check=True)
            subprocess.run([*cli, "set-meta", str(doc_path), "recipient", "Admissions Committee"], check=True)
            subprocess.run([*cli, "set-meta", str(doc_path), "salutation", "Dear Committee,"], check=True)
            subprocess.run([*cli, "set-meta", str(doc_path), "signoff", "Sincerely,"], check=True)
            subprocess.run([*cli, "set-meta", str(doc_path), "signature", "Jane Doe"], check=True)
            subprocess.run(
                [
                    *cli,
                    "add-sentence",
                    str(doc_path),
                    "p1",
                    "Scientific fiction and efficient software verification shift expectations.",
                ],
                check=True,
            )
            subprocess.run(
                [
                    *cli,
                    "edit-sentence",
                    str(doc_path),
                    "p1",
                    "0",
                    "Efficient software verification and scientific testing shift expectations.",
                ],
                check=True,
            )

            render_letter_pdf(doc_path, pdf_path)
            info = verify_pdf(pdf_path)
            self.assertEqual(info["pages"], 1)
            self.assertGreaterEqual(info["ligatures"]["ti"], 3)
            self.assertGreaterEqual(info["ligatures"]["fi"], 3)
            self.assertGreaterEqual(info["ligatures"]["ft"], 2)
            self.assertGreaterEqual(info["ligatures"]["ff"], 1)


if __name__ == "__main__":
    unittest.main()
