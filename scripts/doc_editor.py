#!/usr/bin/env python3
"""Standalone CLI entrypoint for ProseGuard's sentence-by-sentence editor."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from proseguard.editor import main

if __name__ == "__main__":
    main()
