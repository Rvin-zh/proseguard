#!/usr/bin/env python3
"""Offline AI-pattern, over-punctuation, and sentence-rhythm detector for ProseGuard.

Computes an interpretable AI-risk score (0-100, lower is better) from
structural tells, lexical slop, over-punctuation, and sentence-length
burstiness, and emits targeted rewrite directives for the humanize loop.
"""

from __future__ import annotations

import math
import re
from typing import Any

ABBREV_PATTERN = re.compile(r"\b(?:Dr|Prof|Mr|Ms|Mrs|Sr|Jr|St|No|Fig|Eq|al)\.")

BANNED_WORDS = [
    "delve", "foster", "fosters", "fostered", "fostering",
    "leverage", "leverages", "leveraged", "leveraging",
    "robust", "tapestry", "testament", "seamless", "seamlessly",
    "pivotal", "multifaceted", "landscape", "navigate", "navigating",
    "underscore", "underscores", "underscored", "underscoring",
    "genuinely", "importantly", "crucial", "intricate", "intricacies",
    "vibrant", "palpable", "profound", "resonate", "resonates",
    "elevate", "embrace", "transcend", "unravel", "ignite", "grapple",
    "weave", "weaving", "myriad", "nuance", "nuanced", "beacon",
    "journey", "realm", "garner", "bolstered", "showcase", "showcasing",
    "meticulous", "meticulously", "additionally", "enduring", "interplay",
    "quietly", "valuable", "enhance", "enhancing", "kaleidoscope",
    "symphony", "camaraderie", "solace", "resilience", "fleeting", "bustling",
]

FORMULA_PHRASES = [
    "align with", "aligns with", "paving the way", "it's important to note",
    "it is important to note", "it's worth noting", "it is worth noting",
    "stands as", "serves as", "functions as", "operates as",
    "highlighting", "emphasizing", "symbolizing", "cultivating", "encompassing",
    "the real question is", "at its core", "what really matters", "fundamentally",
    "in a world of", "in a world where", "cautionary tale", "bottom line:",
    "i hope this email finds you well", "without further ado", "let's dive in",
]

CONTRAST_PATTERNS = [
    re.compile(r"\bnot only\b.*?\bbut\b", re.IGNORECASE),
    re.compile(r"\bnot just\b.*?\bbut\b", re.IGNORECASE),
    re.compile(r"\bnot merely\b.*?\bbut\b", re.IGNORECASE),
    re.compile(r"\bit(?:'s| is) not\b.*?\bit(?:'s| is)\b", re.IGNORECASE),
    re.compile(r"\bnot\s+[^,.]+,\s*but\b", re.IGNORECASE),
    re.compile(r"\brather than\b", re.IGNORECASE),
]

TRIAD_PATTERN = re.compile(
    r"\b[A-Za-z0-9'-]+(?:\s+[A-Za-z0-9'-]+){0,4},\s+"
    r"[A-Za-z0-9'-]+(?:\s+[A-Za-z0-9'-]+){0,4},\s+and\s+"
    r"[A-Za-z0-9'-]+(?:\s+[A-Za-z0-9'-]+){0,4}"
)

SHALLOW_ING_PATTERN = re.compile(
    r",\s+(?:highlighting|underscoring|emphasizing|ensuring|reflecting|"
    r"symbolizing|contributing to|cultivating|fostering|encompassing|"
    r"showcasing|demonstrating|illustrating|paving|marking|shaping)\b",
    re.IGNORECASE,
)

PASSIVE_PATTERN = re.compile(
    r"\b(?:is|are|was|were|been|being)\s+[a-z]+(?:ed|en)\b",
    re.IGNORECASE,
)


def tokenize_words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*", text.lower())


def sentence_length_metrics(lengths: list[int]) -> dict[str, float]:
    """Return mean, SD, consecutive delta, short share (<=12w), long share (>=22w)."""
    if not lengths:
        return {"mean": 0.0, "sd": 0.0, "delta": 0.0, "short_share": 0.0, "long_share": 0.0}
    n = len(lengths)
    mean = sum(lengths) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in lengths) / n)
    deltas = [abs(lengths[i + 1] - lengths[i]) for i in range(n - 1)]
    delta = sum(deltas) / len(deltas) if deltas else 0.0
    short_share = sum(1 for x in lengths if x <= 12) / n
    long_share = sum(1 for x in lengths if x >= 22) / n
    return {
        "mean": round(mean, 2),
        "sd": round(sd, 2),
        "delta": round(delta, 2),
        "short_share": round(short_share, 2),
        "long_share": round(long_share, 2),
    }


def analyze_voice_sample(sample_text: str) -> dict[str, Any]:
    """Extract tone, sentence-length rhythm, and punctuation habits from 2-3 user sentences."""
    cleaned = sample_text.strip()
    if not cleaned:
        return {"sentences": 0, "mean_words": 0.0, "sd_words": 0.0, "contractions": 0, "dashes": 0, "semicolons": 0}
    masked = ABBREV_PATTERN.sub("ABBR", cleaned)
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", masked) if p.strip()]
    lengths = [len(tokenize_words(p)) for p in parts]
    metrics = sentence_length_metrics(lengths)
    contractions = len(re.findall(r"\b[a-z]+['’](?:t|re|ve|ll|d|s|m)\b", cleaned, re.IGNORECASE))
    dashes = cleaned.count("—") + cleaned.count("–") + cleaned.count(" -- ")
    semicolons = cleaned.count(";")
    return {
        "sentences": len(parts),
        "lengths": lengths,
        "mean_words": metrics["mean"],
        "sd_words": metrics["sd"],
        "contractions": contractions,
        "dashes": dashes,
        "semicolons": semicolons,
    }


def score_document(doc: dict[str, Any]) -> dict[str, Any]:
    """Analyze a ProseGuard JSON document and return an AI-risk score (0-100)
    plus concrete per-sentence rewrite directives.
    """
    all_lengths: list[int] = []
    directives: list[dict[str, str]] = []
    section_reports: list[dict[str, Any]] = []

    slop_count = 0
    formula_count = 0
    contrast_count = 0
    triad_count = 0
    shallow_ing_count = 0
    passive_count = 0
    repeated_opener_count = 0
    flat_run_count = 0
    math_pattern_count = 0
    dash_quote_count = 0
    over_punct_count = 0

    total_semicolons = 0
    total_colons = 0
    total_exclamations = 0
    total_parens = 0

    for sec in doc.get("section_order", []):
        sents = doc.get("sections", {}).get(sec, [])
        lengths = [len(tokenize_words(s)) for s in sents]
        all_lengths.extend(lengths)

        flat_runs = []
        if len(lengths) >= 3:
            for i in range(len(lengths) - 2):
                window = lengths[i : i + 3]
                if max(window) - min(window) <= 3:
                    flat_runs.append((i, window))
                    flat_run_count += 1
                    directives.append({
                        "location": f"{sec}:{i + 1}",
                        "type": "flat_run",
                        "instruction": (
                            f"Break flat sentence-length run {window} by shortening [{sec}:{i + 1}] "
                            f"to 7-12 words or merging/expanding an adjacent sentence."
                        ),
                    })

        # Detect monotonic ladders (4+ strictly increasing/decreasing lengths)
        if len(lengths) >= 4:
            diffs = [lengths[i + 1] - lengths[i] for i in range(len(lengths) - 1)]
            for i in range(len(diffs) - 2):
                w_diffs = diffs[i : i + 3]
                if all(d > 0 for d in w_diffs) or all(d < 0 for d in w_diffs):
                    math_pattern_count += 1
                    directives.append({
                        "location": f"{sec}:{i + 1}",
                        "type": "monotonic_ladder",
                        "instruction": (
                            f"Lengths {lengths[i:i+4]} form a monotonic progression; "
                            "break the predictable step pattern."
                        ),
                    })
                    break

        # Detect alternating short-long-short-long oscillation (4+ sentences)
        if len(lengths) >= 4:
            diffs = [lengths[i + 1] - lengths[i] for i in range(len(lengths) - 1)]
            for i in range(len(diffs) - 2):
                d0, d1, d2 = diffs[i], diffs[i + 1], diffs[i + 2]
                if (
                    abs(d0) >= 4 and abs(d1) >= 4 and abs(d2) >= 4
                    and ((d0 > 0 and d1 < 0 and d2 > 0) or (d0 < 0 and d1 > 0 and d2 < 0))
                ):
                    math_pattern_count += 1
                    directives.append({
                        "location": f"{sec}:{i + 1}",
                        "type": "alternating_metronome",
                        "instruction": (
                            f"Lengths {lengths[i:i+4]} alternate short-long-short-long; "
                            "put two medium/short or two longer sentences next to each other."
                        ),
                    })
                    break

        prev_opener = ""
        for idx, sent in enumerate(sents):
            words = tokenize_words(sent)
            lower_sent = sent.lower()
            word_set = set(re.findall(r"[a-z]+", lower_sent))

            opener = words[0] if words else ""
            if opener and opener == prev_opener:
                repeated_opener_count += 1
                directives.append({
                    "location": f"{sec}:{idx}",
                    "type": "repeated_opener",
                    "instruction": f"Change opening word '{opener}' so consecutive sentences do not share the same opener.",
                })
            prev_opener = opener

            hits = [w for w in BANNED_WORDS if w in word_set]
            if hits:
                slop_count += len(hits)
                directives.append({
                    "location": f"{sec}:{idx}",
                    "type": "slop_word",
                    "instruction": f"Replace banned AI words {hits} with plain, specific verbs or nouns.",
                })

            f_hits = [p for p in FORMULA_PHRASES if p in lower_sent]
            if f_hits:
                formula_count += len(f_hits)
                directives.append({
                    "location": f"{sec}:{idx}",
                    "type": "formula_phrase",
                    "instruction": f"Cut formulaic phrases {f_hits} and state the fact directly.",
                })

            for pat in CONTRAST_PATTERNS:
                if pat.search(sent):
                    contrast_count += 1
                    directives.append({
                        "location": f"{sec}:{idx}",
                        "type": "contrast_frame",
                        "instruction": "Remove 'not X, but Y' / 'rather than' contrast frame; state the direct claim.",
                    })
                    break

            if TRIAD_PATTERN.search(sent):
                triad_count += 1
                directives.append({
                    "location": f"{sec}:{idx}",
                    "type": "triad",
                    "instruction": "Check 3-item list; reduce to 2 items or split unless 3 distinct items are factual.",
                })

            if SHALLOW_ING_PATTERN.search(sent):
                shallow_ing_count += 1
                directives.append({
                    "location": f"{sec}:{idx}",
                    "type": "shallow_ing",
                    "instruction": "Replace trailing ', <verb>-ing ...' clause with a finite verb or separate short sentence.",
                })

            if len(PASSIVE_PATTERN.findall(sent)) >= 2:
                passive_count += 1
                directives.append({
                    "location": f"{sec}:{idx}",
                    "type": "passive_cluster",
                    "instruction": "Rewrite passive verbs into active voice with a clear subject.",
                })

            dq = sent.count("—") + sent.count("–") + sum(sent.count(q) for q in ("“", "”", "‘", "’"))
            if dq:
                dash_quote_count += dq
                directives.append({
                    "location": f"{sec}:{idx}",
                    "type": "dash_or_curly_quote",
                    "instruction": "Replace em/en dashes with commas, colons, or periods and use straight ASCII quotes.",
                })

            # Over-punctuation checks at sentence level
            no_urls = re.sub(r"https?://\S+", "", sent)
            semicolons = no_urls.count(";")
            colons = no_urls.count(":")
            exclamations = no_urls.count("!")
            parens = no_urls.count("(")
            commas = no_urls.count(",")
            ellipses = no_urls.count("...")

            total_semicolons += semicolons
            total_colons += colons
            total_exclamations += exclamations
            total_parens += parens

            if commas >= 4:
                over_punct_count += 1
                directives.append({
                    "location": f"{sec}:{idx}",
                    "type": "comma_overload",
                    "instruction": f"Sentence has {commas} commas; split into two shorter, direct sentences.",
                })
            if exclamations > 0:
                over_punct_count += exclamations
                directives.append({
                    "location": f"{sec}:{idx}",
                    "type": "exclamation_mark",
                    "instruction": "Remove exclamation mark(s) from formal/professional prose.",
                })
            if ellipses > 0:
                over_punct_count += ellipses
                directives.append({
                    "location": f"{sec}:{idx}",
                    "type": "ellipsis",
                    "instruction": "Remove trailing/mid-sentence ellipsis ('...') and finish the thought cleanly.",
                })

        sec_metrics = sentence_length_metrics(lengths)
        section_reports.append({
            "section": sec,
            "words": sum(lengths),
            "sentences": len(sents),
            "lengths": lengths,
            "flat_runs": flat_runs,
            "metrics": sec_metrics,
        })

    total_words = sum(all_lengths)
    if total_semicolons >= 2 or (total_words < 200 and total_semicolons >= 1):
        over_punct_count += total_semicolons
        directives.append({
            "location": "global",
            "type": "semicolon_overuse",
            "instruction": f"Document uses {total_semicolons} semicolon(s); replace with periods or conjunctions.",
        })
    if total_colons >= 3:
        over_punct_count += total_colons - 2
        directives.append({
            "location": "global",
            "type": "colon_overuse",
            "instruction": f"Document uses {total_colons} colons in prose; rewrite reveal colons into plain clauses.",
        })
    if total_parens >= 3:
        over_punct_count += total_parens - 2
        directives.append({
            "location": "global",
            "type": "parenthetical_overuse",
            "instruction": f"Document has {total_parens} parenthetical asides; integrate key facts into main clauses.",
        })

    if len(section_reports) >= 3:
        sec_sent_counts = [s["sentences"] for s in section_reports]
        sec_word_counts = [s["words"] for s in section_reports]
        if len(set(sec_sent_counts)) == 1 and max(sec_word_counts) - min(sec_word_counts) <= 8:
            math_pattern_count += 1
            directives.append({
                "location": "global",
                "type": "uniform_paragraphs",
                "instruction": (
                    f"All {len(section_reports)} sections have {sec_sent_counts[0]} sentences "
                    f"and nearly identical word counts {sec_word_counts}; vary paragraph depth."
                ),
            })

    global_metrics = sentence_length_metrics(all_lengths)

    rhythm_penalty = 0
    if len(all_lengths) >= 3:
        if global_metrics["sd"] < 4.0:
            rhythm_penalty += 14
            directives.append({
                "location": "global",
                "type": "low_burstiness",
                "instruction": (
                    f"Sentence-length SD is {global_metrics['sd']} (< 4.0). Mix short (6-12w) "
                    f"and longer (22-32w) sentences to create natural rhythm."
                ),
            })
        elif global_metrics["sd"] < 5.5:
            rhythm_penalty += 6
        if global_metrics["delta"] < 4.0:
            rhythm_penalty += 10
        if global_metrics["short_share"] == 0.0 and len(all_lengths) >= 4:
            rhythm_penalty += 6
            directives.append({
                "location": "global",
                "type": "no_short_sentences",
                "instruction": "Add at least one short sentence (6-12 words) to vary pace.",
            })

    raw_score = (
        slop_count * 10
        + formula_count * 12
        + contrast_count * 14
        + triad_count * 7
        + shallow_ing_count * 10
        + passive_count * 6
        + repeated_opener_count * 8
        + flat_run_count * 12
        + math_pattern_count * 10
        + dash_quote_count * 6
        + over_punct_count * 6
        + rhythm_penalty
    )
    ai_risk_score = min(100, raw_score)

    return {
        "ai_risk_score": ai_risk_score,
        "risk_band": "low" if ai_risk_score <= 15 else ("moderate" if ai_risk_score <= 40 else "high"),
        "total_words": total_words,
        "total_sentences": len(all_lengths),
        "rhythm": global_metrics,
        "counts": {
            "slop_words": slop_count,
            "formula_phrases": formula_count,
            "contrast_frames": contrast_count,
            "triads": triad_count,
            "shallow_ing": shallow_ing_count,
            "passive_clusters": passive_count,
            "repeated_openers": repeated_opener_count,
            "flat_runs": flat_run_count,
            "math_rhythm_patterns": math_pattern_count,
            "dashes_and_curly_quotes": dash_quote_count,
            "over_punctuation": over_punct_count,
        },
        "sections": section_reports,
        "directives": directives,
    }
