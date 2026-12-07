---
name: proseguard
description: |
  Source-verified, sentence-by-sentence de-AI writing system combining Sepia,
  Humanizer, and ligature-safe PDF rendering. Use when drafting or revising CVs,
  motivation letters, statements of purpose, cover letters, research proposals,
  cold emails, or technical prose for Codex, Claude Code, and Cursor.
license: MIT
metadata:
  version: "1.4.0"
---

# ProseGuard — De-AI Document Drafting & Verification

ProseGuard combines **Sepia** (`Nanako0129/sepia`) and **Humanizer** (`blader/humanizer`) with a strict **sentence-by-sentence Python editor** (`scripts/doc_editor.py`) and **ligature-safe PDF renderer** (`src/proseguard/renderer.py`).

## Core Rules

1. **Three-Stage Protocol (Never One-Shot):**
   - **Stage 0 (User Voice Sample + Topic & Background Reasoning):** Before drafting, **ask the user for 2–3 sentences they wrote themselves** (or reuse a verified writing sample in the workspace) and run `python3 scripts/doc_editor.py calibrate <doc.json> --sample "..."` to capture their natural sentence length, contraction rate, and punctuation habits. Then reason explicitly about *who* is writing and *what* the topic/venue requires:
     - *Writer background:* Domain training, technical depth, and natural register (e.g., an ML engineer writes with concrete verbs and system nouns, not literary metaphors or sales copy).
     - *Topic & audience:* What this reader already knows (skip textbook explanations) and what proof they expect (metrics, trade-offs, failure modes, or commercial outcomes).
     - *Voice & punctuation ceiling:* Plain periods and commas; avoid semicolons, reveal colons, em dashes, parenthetical clutter, and exclamation marks.
   - **Stage 1 (Audit & Fact List):** Inspect all source materials first (transcripts, CVs, public repositories, certificates). Extract verified facts. Never invent, guess, or inflate numbers or attributions.
   - **Stage 2 (Incremental Build):** Build prose one sentence at a time using `scripts/doc_editor.py`.
2. **No Direct Prose Writes:**
   - Do **not** write prose directly into `.md`, `.tex`, `.txt`, or `.json` files.
   - Draft each sentence with `add-sentence`, then simplify and strip AI patterns with `edit-sentence` (`>1` word changed).
3. **Run Diagnostics & Humanize Loop:**
   - Run `python3 scripts/doc_editor.py stats <doc.json>` and `python3 scripts/doc_editor.py loop <doc.json> --target-score 15`.
   - Track the per-sentence word counts printed by `add-sentence` / `score` and avoid mathematical rhythm tells: flat runs (`[18, 19, 18]`), monotonic ladders (`[8, 13, 18, 24]`), alternating metronomes (`[9, 23, 8, 22]`), and uniform paragraph sizes (`[3, 3, 3]` sentences).
   - Fix every flagged pattern (`slop_word`, `contrast_frame`, `shallow_ing`, `triad`, `flat_run`, `monotonic_ladder`, `alternating_metronome`, `uniform_paragraphs`, `over_punctuation`, `repeated_opener`) with `edit-sentence` (`>1` word changed) until `loop` passes.
4. **Render & Verify PDFs:**
   - Use `src/proseguard/renderer.py` (ReportLab + embedded TrueType sans-serif fonts) to prevent `ti`/`fi`/`ft`/`ff` ligature corruption, verify page count and text extraction via `pypdf`, and inspect the rendered PDF visually.

## References

Load the reference matching your step:
- [references/sepia-protocol.md](references/sepia-protocol.md) — Two-stage protocol, professional-pass checklist, 74/18/8 edit ratio, sentence-length burstiness, and model-fingerprint calibration.
- [references/humanizer-patterns.md](references/humanizer-patterns.md) — Structural and lexical AI tells to strip during `edit-sentence`.
- [references/humanize-loop.md](references/humanize-loop.md) — Sentence-length diversity prompts, iterative `score`/`loop` workflow, and free local/web AI detectors.
- [references/playbooks.md](references/playbooks.md) — Targets and tone rules for SOPs/motivation letters, academic/industry CVs, cover letters, research statements, and cold emails.
