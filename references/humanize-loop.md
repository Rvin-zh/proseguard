# Iterative Humanize Loop, Sentence-Length Prompts & Free Detectors

## 1. Sentence-Length Diversity Prompts

AI models default to metronomic 16–22 word sentences. Force burstiness inside every paragraph using these prompt rules:

- **Paragraph Rhythm Target:** Mix at least one **short punch (6–12 words)**, one or two **medium sentences (14–22 words)**, and at most one **longer sentence (24–34 words)**.
- **No Flat Runs:** Never write 3+ adjacent sentences within 3 words of each other.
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
4. Keep every verified date, GPA, metric, and repo URL unchanged.
5. Re-run `python3 scripts/doc_editor.py loop <doc.json> --target-score 15` until PASS.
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
