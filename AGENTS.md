# Guide for Agents (Codex, Claude Code, Cursor)

ProseGuard is a portable de-AI writing skill and Python CLI package.

## Workflow Summary

1. Read `SKILL.md` and `references/sepia-protocol.md` + `references/humanizer-patterns.md` + `references/humanize-loop.md`.
2. Ask the user for 2–3 sentences they wrote themselves and run `python3 scripts/doc_editor.py calibrate <doc.json> --sample "..."` to learn their tone.
3. Audit the user's source files first. Never invent dates, scores, metrics, or attributions.
3. Never write prose directly to document files. Use `python3 scripts/doc_editor.py`:
   - `init <doc.json> --force`
   - `set-meta <doc.json> <key> <value>`
   - `add-sentence <doc.json> <section_id> "<sentence>"`
   - `edit-sentence <doc.json> <section_id> <index> "<revised_sentence>"` (requires `>1` word changed)
   - `stats <doc.json>`
   - `export <doc.json>`
4. Render to PDF with `proseguard-pdf` (or `python3 src/proseguard/renderer.py`) when a PDF deliverable is needed, then verify page count and `ti`/`fi`/`ft`/`ff` extraction.

## Before Pushing Changes

Run:
```bash
python3 scripts/validate_package.py
python3 -m unittest discover -s tests -v
```
