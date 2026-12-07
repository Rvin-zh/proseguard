# Topic Reasoning, Humanize Loop & Over-Punctuation Guide

## 0. User Voice Calibration + Topic & Background Reasoning (Run Before Drafting)

First, **ask the user for 2–3 sentences they wrote themselves** (from a past email, note, or draft) so you learn their natural tone, sentence length, and punctuation habits:

```bash
python3 scripts/doc_editor.py calibrate <doc.json> --sample "Sentence one. Sentence two. Sentence three."
```

Match the user's actual phrasing, contraction rate, and sentence-length spread. Then answer these four questions in 1 line each before adding the first sentence:

1. **Writer profile:** What is the writer's actual background (e.g., BSc Computer Engineering grad, applied AI engineer, founder), and what plain vocabulary fits them?
2. **Topic & venue:** What is the document's exact purpose (MSc SOP, academic CV, cold email to a lab, technical postmortem), and what tone does that venue reward?
3. **Reader knowledge:** What basics would this writer *not* explain to this reader? (Skip generic definitions; lead with concrete decisions, trade-offs, or results.)
4. **Punctuation & rhythm target:** Stick to periods and light commas. Ban semicolons in short emails, avoid `>= 4` commas in one sentence, avoid reveal colons (`"The reason is simple:"`), and mix short (`6–12w`), medium (`14–22w`), and longer (`24–34w`) sentences.

---

## 1. Sentence-Length Diversity Prompts

AI models default to metronomic 16–22 word sentences. Force burstiness inside every paragraph using these prompt rules:

- **Paragraph Rhythm Target:** Mix short (`6–12w`), medium (`14–22w`), and longer (`24–34w`) sentences organically.
- **Avoid Mathematical Sentence-Length Patterns:** Track the word count of every sentence you add (`add-sentence` and `score` print them) and avoid:
  - **Flat runs:** `[18, 19, 18]` (3+ sentences within 3 words)
  - **Monotonic ladders:** `[8, 13, 18, 24]` or `[25, 19, 14, 9]` (4+ strictly increasing/decreasing lengths)
  - **Alternating metronomes:** `[10, 22, 9, 24]` (short-long-short-long oscillation)
  - **Uniform paragraphs:** Every paragraph having the exact same sentence count and nearly identical word count.
- **Target Metrics (`doc_editor.py score`):**
  - Sentence-length standard deviation (`SD`): **>= 4.5 words**
  - Mean consecutive length delta (`avg_delta`): **>= 4.5 words**
  - Short-sentence share (`<= 12w`): **>= 15%** in multi-paragraph prose

### Copy-Paste Rewrite Prompt for Agents
```text
Revise the flagged sentences in <doc.json> using `edit-sentence` (>1 word changed):
1. Break every flat run by cutting one sentence to 6-11 words or merging two short lines.
2. Strip all banned slop words, `not X but Y` contrasts, forced triads, and trailing `, <verb>-ing` clauses.
3. Vary sentence openers so no two adjacent sentences start with the same word or frame.
4. Strip over-punctuation: replace semicolons with periods, split `4+`-comma sentences, remove reveal colons, parenthetical clutter, ellipses (`...`), exclamation marks, and em/en dashes.
5. Keep every verified date, GPA, metric, and repo URL unchanged.
6. Re-run `python3 scripts/doc_editor.py loop <doc.json> --target-score 15` until PASS.
```

---

## 2. Iterative Humanize-and-Rescore Loop

Run this loop after initial `add-sentence` + `edit-sentence` drafting:

1. Run `python3 scripts/doc_editor.py score <doc.json>` to get the `0-100` AI-Risk Score and per-sentence directives.
2. Run `python3 scripts/doc_editor.py loop <doc.json> --target-score 15`.
3. For each directive printed (`flat_run`, `low_burstiness`, `slop_word`, `contrast_frame`, `shallow_ing`, `repeated_opener`, `passive_cluster`), apply `edit-sentence` (`>1` word changed).
4. Re-run `loop` until `PASS` (`score <= 15`, `SD >= 4.0`, zero slop/contrast/dash hits).
5. Export clean prose with `python3 scripts/doc_editor.py export <doc.json>` for optional external detector checks.

---

## 3. Free AI Detectors (Local & Web)

After passing ProseGuard's offline `score`/`loop` checks, you can optionally cross-check exported text with free detectors:

### Local Free Open-Source Detectors (Private, Offline)
If you want a neural perplexity/classifier check locally without sending private applications to third-party servers:
- **OpenAI RoBERTa Detector (`openai-community/roberta-base-openai-detector`)** via Hugging Face `transformers` (`pipeline("text-classification", model="openai-community/roberta-base-openai-detector")`).
- **Desklib AI Text Detector (`desklib/ai-text-detector-v1.01`)** or **Binoculars** (open-source zero-shot cross-perplexity detector).

### Free Web Checkers (For Non-Confidential Drafts)
- **GPTZero** (free tier for short texts; shows sentence-level perplexity/burstiness highlights)
- **ZeroGPT** / **QuillBot AI Detector** (quick free sanity checks)

> **Important caveat:** Automated AI detectors have documented false positives on formal academic prose and non-native English writing. Never inject artificial typos, slang, or fake grammar errors to game a detector. Fix **structure, specificity, and sentence-length variance** instead.
