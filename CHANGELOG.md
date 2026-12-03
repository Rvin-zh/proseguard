# Changelog

## 1.0.0

Initial release of ProseGuard:
- Combines Sepia (`Nanako0129/sepia`) and Humanizer (`blader/humanizer`) into a unified de-AI skill.
- Adds `proseguard` / `scripts/doc_editor.py` for enforced single-sentence drafting, `>1` word revision passes, audit logging, and automated style/rhythm checks.
- Adds `proseguard-pdf` / `src/proseguard/renderer.py` for ligature-safe A4 PDF rendering and `pypdf` verification.
- Includes cross-agent packaging for Codex, Claude Code, and Cursor, plus unit tests, examples, and Mermaid architecture diagrams.
