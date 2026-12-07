# Changelog

## 1.4.0

- Adds **mathematical rhythm pattern detection** (`monotonic_ladder`, `alternating_metronome`, `uniform_paragraphs`) to `src/proseguard/detector.py` and prints per-section sentence word counts in `score`.
- Updates `SKILL.md` and `references/humanize-loop.md` so agents explicitly track per-sentence word counts to avoid predictable length progressions or oscillations.

## 1.3.0

- Adds **user voice calibration**: agents ask the user for 2–3 sentences they wrote themselves and run `doc_editor.py calibrate` (`analyze_voice_sample` in `detector.py`) to extract and store their natural sentence rhythm, contractions, and punctuation habits in `metadata.voice_profile`.

## 1.2.0

- Adds **Stage 0: Topic & Background Reasoning** to `SKILL.md`, `references/humanize-loop.md`, and `README.md` so agents calibrate voice, vocabulary ceiling, and reader assumptions to the author's actual background and topic before drafting.
- Adds **over-punctuation detection** to `src/proseguard/detector.py` (`semicolon_overuse`, `colon_overuse`, `comma_overload`, `parenthetical_overuse`, `exclamation_mark`, `ellipsis`).

## 1.1.0

- Adds `src/proseguard/detector.py`: offline AI-pattern and sentence-rhythm detector computing a 0–100 AI-risk score, sentence-length SD, consecutive length delta, short/long tail ratios, shallow `-ing` clauses, passive clusters, repeated openers, and per-sentence rewrite directives.
- Adds `score` and `loop` CLI commands to `doc_editor.py` for iterative humanize-and-rescore loops (`--target-score`, `--json`, `--fail-on-target`).
- Adds `references/humanize-loop.md` with sentence-length diversity prompts and free local/web AI detector guidance.

## 1.0.0

Initial release of ProseGuard:
- Combines Sepia (`Nanako0129/sepia`) and Humanizer (`blader/humanizer`) into a unified de-AI skill.
- Adds `proseguard` / `scripts/doc_editor.py` for enforced single-sentence drafting, `>1` word revision passes, audit logging, and automated style/rhythm checks.
- Adds `proseguard-pdf` / `src/proseguard/renderer.py` for ligature-safe A4 PDF rendering and `pypdf` verification.
- Includes cross-agent packaging for Codex, Claude Code, and Cursor, plus unit tests, examples, and Mermaid architecture diagrams.
