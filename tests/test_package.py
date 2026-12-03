import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestPackage(unittest.TestCase):
    def test_validate_package_script(self) -> None:
        res = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "validate_package.py")],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("Package validation passed", res.stdout)


if __name__ == "__main__":
    unittest.main()
