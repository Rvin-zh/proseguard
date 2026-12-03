---
name: proseguard
description: |
  Source-verified, sentence-by-sentence de-AI writing system combining Sepia,
  Humanizer, and ligature-safe PDF rendering. Use when drafting or revising CVs,
  motivation letters, statements of purpose, cover letters, research proposals,
  cold emails, or technical prose for Codex, Claude Code, and Cursor.
license: MIT
metadata:
  version: "1.0.0"
---

# ProseGuard — De-AI Document Drafting & Verification

ProseGuard combines **Sepia** (`Nanako0129/sepia`) and **Humanizer** (`blader/humanizer`) with a strict **sentence-by-sentence Python editor** (`scripts/doc_editor.py`) and **ligature-safe PDF renderer** (`src/proseguard/renderer.py`).

## Core Rules

1. **Two-Stage Protocol (Never One-Shot):**
   - **Stage 1 (Audit & Fact List):** Inspect all source materials first (transcripts, CVs, public repositories, certificates). Extract verified facts. Never invent, guess, or inflate numbers or attributions.
   - **Stage 2 (Incremental Build):** Build prose one sentence at a time using `scripts/doc_editor.py`.
2. **No Direct Prose Writes:**
   - Do **not** write prose directly into `.md`, `.tex`, `.txt`, or `.json` files.
   - Draft each sentence with `add-sentence`, then simplify and strip AI patterns with `edit-sentence` (`>1` word changed).
3. **Run Diagnostics Before Output:**
   - Run `python3 scripts/doc_editor.py stats <doc.json>` until `edit-sentence` calls >= `add-sentence` calls and all checks (`Slop words`, `Formula phrases`, `Contrast frames`, `Potential triads`, `FLAT_RUN`, `Dashes/quotes`) are clean.
4. **Render & Verify PDFs:**
   - Use `src/proseguard/renderer.py` (ReportLab + embedded TrueType sans-serif fonts) to prevent `ti`/`fi`/`ft`/`ff` ligature corruption, verify page count and text extraction via `pypdf`, and inspect the rendered PDF visually.

## References

Load the reference matching your step:
- [references/sepia-protocol.md](references/sepia-protocol.md) — Two-stage protocol, professional-pass checklist, 74/18/8 edit ratio, sentence-length burstiness, and model-fingerprint calibration.
- [references/humanizer-patterns.md](references/humanizer-patterns.md) — Structural and lexical AI tells to strip during `edit-sentence`.
- [references/playbooks.md](references/playbooks.md) — Targets and tone rules for SOPs/motivation letters, academic/industry CVs, cover letters, research statements, and cold emails.
