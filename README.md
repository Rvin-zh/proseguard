# ProseGuard

**Source-verified, sentence-by-sentence de-AI writing system combining [Sepia](https://github.com/Nanako0129/sepia), [Humanizer](https://github.com/blader/humanizer), an enforced Python CLI editor, and ligature-safe PDF rendering — built to work with Codex, Claude Code, and Cursor.**

---

## Why ProseGuard Exists

Asking an LLM to *"write a human-sounding motivation letter"* in one shot reliably produces structural AI tells (`not X, but Y` contrasts, uniform sentence lengths, forced triads, slop vocabulary), hallucinated metrics, and broken PDF text ligatures (`ti`, `fi`, `ft`, `ff`).

ProseGuard fixes all three failure modes in one portable package:
1. **User Voice Calibration & Topic Reasoning (Stage 0):** Captures 2–3 user-written sentences via `calibrate` to learn their natural sentence rhythm, contractions, and punctuation habits, then calibrates register to the topic and reader.
2. **Two-Stage Fact Auditing (Sepia):** Audits transcripts, CVs, and repositories before a single sentence is drafted.
3. **Enforced Sentence-by-Sentence Editing (`doc_editor.py`):** Rejects multi-sentence dumps, enforces a `>1` word revision pass (`edit-sentence`) on every sentence, logs every before/after diff, and runs automated **Sepia + Humanizer** diagnostics (`stats`, `score`, `loop`) checking slop words, over-punctuation (`;`, `:`, `!`, `...`, `4+` commas), and mathematical rhythm patterns (`flat_run`, `monotonic_ladder`, `alternating_metronome`, `uniform_paragraphs`).
4. **Ligature-Safe PDF Rendering (`renderer.py`):** Embeds TrueType sans-serif fonts via ReportLab and verifies `ti`/`fi`/`ft`/`ff` extraction and page count via `pypdf`.

---

## How It Works (Architecture & Workflow)

### 1. End-to-End De-AI Pipeline

```mermaid
flowchart LR
    A[Source Files +<br/>2-3 User Sentences] --> R[Stage 0: calibrate &amp;<br/>Topic/Background Reasoning]
    R --> B[Stage 1: Fact Audit<br/>Verified Facts Only]
    B --> C[Stage 2: doc_editor.py<br/>add-sentence 1 at a time]
    C --> D[edit-sentence<br/>Sepia + Humanizer &gt;1 word diff]
    D --> E[detector.py: score &amp; loop<br/>Rhythm, Over-Punctuation, Slop]
    E -->|Score &gt; Target| D
    E -->|Pass| F[Optional Free Detector Check<br/>RoBERTa / Binoculars / GPTZero]
    F --> G[renderer.py + pypdf<br/>Ligature-Safe A4 PDF]
```

### 2. Sentence-by-Sentence Enforcement Loop

```mermaid
sequenceDiagram
    actor User
    participant Agent as AI Agent (Codex / Claude / Cursor)
    participant CLI as doc_editor.py
    participant PDF as renderer.py + pypdf

    User->>Agent: Request CV / SOP / Cold Email + Sources
    Agent->>Agent: Stage 1: Extract verified facts
    loop For each sentence
        Agent->>CLI: add-sentence doc.json p1 "Draft sentence."
        CLI-->>Agent: Validated single sentence + audit log
        Agent->>CLI: edit-sentence doc.json p1 0 "Simpler, de-AI revision."
        CLI-->>Agent: Verified >1 word diff + logged before/after
    end
    Agent->>CLI: stats doc.json
    CLI-->>Agent: Clean rhythm, zero slop/triads/dashes
    Agent->>PDF: Render A4 PDF & verify ti/fi/ft/ff extraction
    PDF-->>User: Verified 1-page PDF + JSON audit trail
```

### 3. Cross-Agent Compatibility

```mermaid
graph TD
    PG[ProseGuard Repo] --> SK[SKILL.md + references/]
    PG --> CL[.claude-plugin/plugin.json<br/>+ marketplace.json]
    PG --> CU[.cursor-plugin/plugin.json<br/>+ .cursor/rules/proseguard.mdc]
    PG --> CX[agents/openai.yaml<br/>+ AGENTS.md]
    PG --> PY[scripts/doc_editor.py<br/>+ src/proseguard/]

    SK --> CC[Claude Code]
    CL --> CC
    SK --> CR[Cursor]
    CU --> CR
    SK --> CD[Codex / OpenAI Agents]
    CX --> CD
    PY --> CC & CR & CD
```

---

## Installation & Setup

### Claude Code
```bash
# Add as a local or GitHub marketplace plugin
claude plugin marketplace add https://github.com/Rvin-zh/proseguard
claude plugin install proseguard@proseguard
```

### Cursor
- Clone or install the plugin via `.cursor-plugin/plugin.json`, or copy `.cursor/rules/proseguard.mdc` into your project's `.cursor/rules/` directory.
- Cursor automatically loads the root `SKILL.md` and enforces `scripts/doc_editor.py` for document edits.

### Codex / OpenAI-Compatible Agents / Skills CLI
```bash
npx skills add https://github.com/Rvin-zh/proseguard
```
Codex reads `AGENTS.md`, `agents/openai.yaml`, and `SKILL.md` automatically.

### Python CLI (Standalone or Editable Install)
```bash
git clone https://github.com/Rvin-zh/proseguard.git
cd proseguard

# Zero-dependency core editor:
python3 scripts/doc_editor.py --help

# Optional PDF rendering & verification support:
python3 -m pip install -e ".[pdf]"
```

---

## Quickstart CLI Usage

```bash
DOC=examples/my_letter.json

# 1. Initialize document JSON & calibrate from 2-3 sentences the user wrote
python3 scripts/doc_editor.py init "$DOC" --force
python3 scripts/doc_editor.py calibrate "$DOC" --sample \
  "I built the parser in Python. It failed on nested tables, so I wrote 20 tests. That fixed it."

# 2. Set non-prose metadata
python3 scripts/doc_editor.py set-meta "$DOC" name "Arvin Zaheri"
python3 scripts/doc_editor.py set-meta "$DOC" title "Personal Statement"
python3 scripts/doc_editor.py set-meta "$DOC" salutation "Dear Admissions Committee,"
python3 scripts/doc_editor.py set-meta "$DOC" signoff "Sincerely,"
python3 scripts/doc_editor.py set-meta "$DOC" signature "Arvin Zaheri"

# 3. Add ONE sentence at a time
python3 scripts/doc_editor.py add-sentence "$DOC" p1 \
  "Building LLM systems for clients has shown me that accuracy alone rarely decides adoption."

# 4. Revise that sentence (>1 word changed) to strip AI tells
python3 scripts/doc_editor.py edit-sentence "$DOC" p1 0 \
  "Building LLM products for clients showed me that accuracy alone rarely determines whether a system gets adopted."

# 5. Audit rhythm, slop words, contrast frames, triads, dashes, and audit counts
python3 scripts/doc_editor.py stats "$DOC"

# 6. Run AI-pattern & burstiness detector + iterative humanize loop
python3 scripts/doc_editor.py score "$DOC"
python3 scripts/doc_editor.py loop "$DOC" --target-score 15

# 7. Export plain text or render a ligature-safe A4 PDF
python3 scripts/doc_editor.py export "$DOC"
python3 src/proseguard/renderer.py "$DOC" out.pdf
```

### Sentence-Length Diversity, Over-Punctuation & Free Detectors
See [`references/humanize-loop.md`](references/humanize-loop.md) for:
- **User voice calibration (`calibrate`)** & Stage 0 topic/background reasoning.
- **Mathematical rhythm guards** avoiding flat runs (`[18, 19, 18]`), monotonic ladders (`[8, 13, 18, 24]`), alternating metronomes (`[10, 22, 9, 24]`), and uniform paragraphs.
- **Over-punctuation checks** flagging semicolon/colon overuse, comma-overloaded clauses, parenthetical clutter, exclamation marks, and ellipses.
- **Free AI detectors** (local Hugging Face `roberta-base-openai-detector` / `Binoculars`, or free web checks like GPTZero).

---

## Examples & Tests

- [`examples/before_after.md`](examples/before_after.md) — Side-by-side comparisons of AI-slop drafts vs. ProseGuard revisions.
- [`examples/motivation_letter.json`](examples/motivation_letter.json) & [`examples/sample_motivation_letter.pdf`](examples/sample_motivation_letter.pdf) — Full audited motivation letter and rendered ligature-safe PDF.
- [`examples/cold_email.json`](examples/cold_email.json) — Verified 150-word academic outreach email.

Run the full test suite and package validator:
```bash
python3 scripts/validate_package.py
python3 -m unittest discover -s tests -v
```

---

## Credits & License

ProseGuard stands on the shoulders of two MIT-licensed open-source projects:
- **[Humanizer](https://github.com/blader/humanizer)** (`blader/humanizer`) — Structural and lexical AI-tell taxonomy.
- **[Sepia](https://github.com/Nanako0129/sepia)** (`Nanako0129/sepia`) — Two-stage protocol, professional-pass checklist, 74/18/8 edit ratio, and sentence-length burstiness.

Released under the [MIT License](LICENSE).
