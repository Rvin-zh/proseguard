#!/usr/bin/env python3
"""Sentence-by-sentence document editor enforcing single-sentence additions,
multi-word (>1 word) revisions, Sepia/Humanizer style diagnostics, and an
iterative AI-score reduction loop.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from proseguard.detector import (
    ABBREV_PATTERN,
    BANNED_WORDS,
    CONTRAST_PATTERNS,
    FORMULA_PHRASES,
    TRIAD_PATTERN,
    analyze_voice_sample,
    score_document,
    tokenize_words,
)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_doc(path: Path) -> dict:
    if not path.exists():
        sys.exit(f"Error: document not found: {path}")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_doc(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2, ensure_ascii=False)
        f.write("\n")


def is_single_sentence(text: str) -> tuple[bool, str]:
    cleaned = text.strip()
    if not cleaned:
        return False, "Sentence cannot be empty."
    if "\n" in cleaned or "\r" in cleaned:
        return False, "Sentence must not contain line breaks."
    masked = ABBREV_PATTERN.sub("ABBR", cleaned)
    boundary = re.search(r"[.!?][\"')\]]?\s+[A-Za-z0-9\"'(]", masked)
    if boundary:
        snippet = cleaned[max(0, boundary.start() - 15) : boundary.end() + 15]
        return False, f"Input appears to contain multiple sentences near: {snippet!r}"
    return True, ""


def count_word_changes(old_text: str, new_text: str) -> int:
    old_tokens = tokenize_words(old_text)
    new_tokens = tokenize_words(new_text)
    matcher = difflib.SequenceMatcher(None, old_tokens, new_tokens)
    changed = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag != "equal":
            changed += max(i2 - i1, j2 - j1)
    return changed


def analyze_doc(doc: dict) -> dict:
    """Compute structural, rhythm, and Sepia/Humanizer diagnostics for a document."""
    total_words = 0
    all_text_parts: list[str] = []
    section_stats: list[dict] = []

    for sec in doc.get("section_order", []):
        sents = doc["sections"].get(sec, [])
        lengths = [len(tokenize_words(s)) for s in sents]
        sec_words = sum(lengths)
        total_words += sec_words
        all_text_parts.append(" ".join(sents))

        flat_runs = []
        if len(lengths) >= 3:
            for i in range(len(lengths) - 2):
                window = lengths[i : i + 3]
                if max(window) - min(window) <= 3:
                    flat_runs.append((i, window))

        section_stats.append({
            "section": sec,
            "words": sec_words,
            "sentences": len(sents),
            "lengths": lengths,
            "flat_runs": flat_runs,
        })

    full_text = "\n".join(all_text_parts)
    lower_words = set(re.findall(r"[a-z]+", full_text.lower()))

    slop_hits = [w for w in BANNED_WORDS if w in lower_words]
    phrase_hits = [p for p in FORMULA_PHRASES if p in full_text.lower()]

    contrast_hits = []
    for pat in CONTRAST_PATTERNS:
        for m in pat.finditer(full_text):
            contrast_hits.append(m.group(0))

    triad_hits = [m.group(0) for m in TRIAD_PATTERN.finditer(full_text)]
    em_dashes = full_text.count("—")
    en_dashes = full_text.count("–")
    curly_quotes = sum(full_text.count(q) for q in ["“", "”", "‘", "’"])

    adds = sum(1 for e in doc.get("audit_log", []) if e.get("op") == "add-sentence")
    edits = sum(1 for e in doc.get("audit_log", []) if e.get("op") == "edit-sentence")

    return {
        "total_words": total_words,
        "sections": section_stats,
        "adds": adds,
        "edits": edits,
        "slop_hits": slop_hits,
        "phrase_hits": phrase_hits,
        "contrast_hits": contrast_hits,
        "triad_hits": triad_hits,
        "em_dashes": em_dashes,
        "en_dashes": en_dashes,
        "curly_quotes": curly_quotes,
    }


def cmd_init(args: argparse.Namespace) -> None:
    path = Path(args.doc)
    if path.exists() and not args.force:
        sys.exit(f"Error: {path} already exists (use --force to overwrite).")
    doc = {
        "metadata": {},
        "section_order": [],
        "sections": {},
        "audit_log": [{"op": "init", "timestamp": now_iso()}],
    }
    save_doc(path, doc)
    print(f"Initialized {path}")


def cmd_set_meta(args: argparse.Namespace) -> None:
    path = Path(args.doc)
    doc = load_doc(path)
    doc.setdefault("metadata", {})[args.key] = args.value
    doc.setdefault("audit_log", []).append({
        "op": "set-meta",
        "key": args.key,
        "value": args.value,
        "timestamp": now_iso(),
    })
    save_doc(path, doc)
    print(f"Set metadata {args.key}")


def cmd_add_sentence(args: argparse.Namespace) -> None:
    path = Path(args.doc)
    doc = load_doc(path)
    sentence = args.sentence.strip()
    ok, err = is_single_sentence(sentence)
    if not ok:
        sys.exit(f"Error: {err}")

    sec = args.section_id
    if sec not in doc["sections"]:
        doc["sections"][sec] = []
        doc["section_order"].append(sec)

    idx = len(doc["sections"][sec])
    doc["sections"][sec].append(sentence)
    doc["audit_log"].append({
        "op": "add-sentence",
        "section": sec,
        "index": idx,
        "sentence": sentence,
        "timestamp": now_iso(),
    })
    save_doc(path, doc)
    print(f"Added [{sec}:{idx}] ({len(tokenize_words(sentence))} words)")


def cmd_edit_sentence(args: argparse.Namespace) -> None:
    path = Path(args.doc)
    doc = load_doc(path)
    sec = args.section_id
    if sec not in doc["sections"]:
        sys.exit(f"Error: unknown section {sec!r}")
    sentences = doc["sections"][sec]
    idx = args.index
    if idx < 0 or idx >= len(sentences):
        sys.exit(f"Error: index {idx} out of range for section {sec!r} (len={len(sentences)})")

    new_sentence = args.new_sentence.strip()
    ok, err = is_single_sentence(new_sentence)
    if not ok:
        sys.exit(f"Error: {err}")

    old_sentence = sentences[idx]
    changed_words = count_word_changes(old_sentence, new_sentence)
    if changed_words < 2:
        sys.exit(
            f"Error: edit-sentence requires changing >1 word (changed={changed_words}).\n"
            f"  Old: {old_sentence}\n"
            f"  New: {new_sentence}"
        )

    sentences[idx] = new_sentence
    doc["audit_log"].append({
        "op": "edit-sentence",
        "section": sec,
        "index": idx,
        "words_changed": changed_words,
        "before": old_sentence,
        "after": new_sentence,
        "timestamp": now_iso(),
    })
    save_doc(path, doc)
    print(
        f"Edited [{sec}:{idx}] ({changed_words} words changed, "
        f"{len(tokenize_words(old_sentence))}w -> {len(tokenize_words(new_sentence))}w)"
    )


def cmd_stats(args: argparse.Namespace) -> None:
    path = Path(args.doc)
    doc = load_doc(path)
    report = analyze_doc(doc)

    print(f"=== Stats for {path.name} ===")
    for sec in report["sections"]:
        flat = f" [FLAT_RUN={sec['flat_runs']}]" if sec["flat_runs"] else ""
        print(f"  {sec['section']}: {sec['words']}w, {sec['sentences']} sents, lengths={sec['lengths']}{flat}")

    print(f"Total words: {report['total_words']}")
    print(f"Audit log: {report['adds']} add-sentence calls, {report['edits']} edit-sentence calls")
    print(f"Slop words: {report['slop_hits'] or 'none'}")
    print(f"Formula phrases: {report['phrase_hits'] or 'none'}")
    print(f"Contrast frames: {report['contrast_hits'] or 'none'}")
    print(f"Potential triads: {report['triad_hits'] or 'none'}")
    print(f"Dashes/quotes: em={report['em_dashes']}, en={report['en_dashes']}, curly={report['curly_quotes']}")


def cmd_score(args: argparse.Namespace) -> None:
    path = Path(args.doc)
    doc = load_doc(path)
    res = score_document(doc)
    if args.json:
        print(json.dumps(res, indent=2))
        return
    print(f"=== AI-Risk Score for {path.name}: {res['ai_risk_score']}/100 ({res['risk_band']}) ===")
    r = res["rhythm"]
    print(
        f"Rhythm: mean={r['mean']}w, SD={r['sd']}w, avg_delta={r['delta']}w, "
        f"short(<=12w)={int(r['short_share'] * 100)}%, long(>=22w)={int(r['long_share'] * 100)}%"
    )
    for sec in res["sections"]:
        print(f"  {sec['section']} lengths: {sec['lengths']} (total {sec['words']}w)")
    print(f"Pattern counts: {res['counts']}")
    if res["directives"]:
        print("Rewrite directives:")
        for d in res["directives"]:
            print(f"  - [{d['location']}] ({d['type']}): {d['instruction']}")
    else:
        print("Rewrite directives: none (clean)")


def cmd_loop(args: argparse.Namespace) -> None:
    path = Path(args.doc)
    doc = load_doc(path)
    res = score_document(doc)
    target = args.target_score
    passed = res["ai_risk_score"] <= target
    payload = {
        "document": str(path),
        "current_score": res["ai_risk_score"],
        "target_score": target,
        "passed": passed,
        "rhythm": res["rhythm"],
        "next_actions": [
            f"Run edit-sentence on [{d['location']}] -> {d['instruction']}"
            for d in res["directives"]
        ],
    }
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        status = "PASS" if passed else "NEEDS_REVISION"
        print(f"=== Humanize Loop [{status}]: score={res['ai_risk_score']}/100 (target <= {target}) ===")
        if passed:
            print("Document meets the target threshold. Proceed to PDF rendering or final free-detector check.")
        else:
            for action in payload["next_actions"]:
                print(f"  * {action}")
            print("Re-run `score` or `loop` after applying edit-sentence revisions.")
    if args.fail_on_target and not passed:
        sys.exit(2)


def cmd_calibrate(args: argparse.Namespace) -> None:
    path = Path(args.doc)
    doc = load_doc(path)
    sample = Path(args.file).read_text(encoding="utf-8").strip() if args.file else (args.sample or "").strip()
    if not sample:
        sys.exit("Error: provide --sample or --file with 2-3 sentences written by the user.")
    profile = analyze_voice_sample(sample)
    doc.setdefault("metadata", {})["voice_sample"] = sample
    doc["metadata"]["voice_profile"] = profile
    doc.setdefault("audit_log", []).append({
        "op": "calibrate",
        "profile": profile,
        "timestamp": now_iso(),
    })
    save_doc(path, doc)
    print(
        f"Calibrated voice from {profile['sentences']} sentence(s): "
        f"mean={profile['mean_words']}w, sd={profile['sd_words']}w, "
        f"contractions={profile['contractions']}, dashes={profile['dashes']}, semicolons={profile['semicolons']}"
    )


def cmd_export(args: argparse.Namespace) -> None:
    path = Path(args.doc)
    doc = load_doc(path)
    meta = doc.get("metadata", {})
    lines: list[str] = []
    if meta.get("title"):
        lines.append(meta["title"])
    if meta.get("recipient"):
        lines.append(meta["recipient"])
    if lines:
        lines.append("")
    if meta.get("salutation"):
        lines.append(meta["salutation"])
        lines.append("")
    for sec in doc.get("section_order", []):
        lines.append(" ".join(doc["sections"].get(sec, [])))
        lines.append("")
    if meta.get("signoff"):
        lines.append(meta["signoff"])
    if meta.get("signature"):
        lines.append(meta["signature"])
    output = "\n".join(lines).rstrip() + "\n"
    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")
        print(f"Exported text to {args.out}")
    else:
        print(output, end="")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Sentence-by-sentence de-AI document editor")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Initialize an empty JSON document")
    p_init.add_argument("doc")
    p_init.add_argument("--force", action="store_true")
    p_init.set_defaults(func=cmd_init)

    p_meta = sub.add_parser("set-meta", help="Set a metadata field")
    p_meta.add_argument("doc")
    p_meta.add_argument("key")
    p_meta.add_argument("value")
    p_meta.set_defaults(func=cmd_set_meta)

    p_add = sub.add_parser("add-sentence", help="Append one validated sentence")
    p_add.add_argument("doc")
    p_add.add_argument("section_id")
    p_add.add_argument("sentence")
    p_add.set_defaults(func=cmd_add_sentence)

    p_edit = sub.add_parser("edit-sentence", help="Edit one sentence (must change >1 word)")
    p_edit.add_argument("doc")
    p_edit.add_argument("section_id")
    p_edit.add_argument("index", type=int)
    p_edit.add_argument("new_sentence")
    p_edit.set_defaults(func=cmd_edit_sentence)

    p_stats = sub.add_parser("stats", help="Print sentence stats and Sepia/Humanizer checks")
    p_stats.add_argument("doc")
    p_stats.set_defaults(func=cmd_stats)

    p_score = sub.add_parser("score", help="Compute AI-risk score (0-100) and rewrite directives")
    p_score.add_argument("doc")
    p_score.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    p_score.set_defaults(func=cmd_score)

    p_loop = sub.add_parser("loop", help="Run humanize-loop check against a target AI-risk score")
    p_loop.add_argument("doc")
    p_loop.add_argument("--target-score", type=int, default=15, help="Target max AI-risk score (default: 15)")
    p_loop.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    p_loop.add_argument("--fail-on-target", action="store_true", help="Exit 2 if score exceeds target")
    p_loop.set_defaults(func=cmd_loop)

    p_cal = sub.add_parser("calibrate", help="Calibrate tone and rhythm from 2-3 user-written sentences")
    p_cal.add_argument("doc")
    p_cal.add_argument("--sample", help="2-3 sentences written by the user")
    p_cal.add_argument("--file", help="Path to a text file containing 2-3 user sentences")
    p_cal.set_defaults(func=cmd_calibrate)

    p_export = sub.add_parser("export", help="Export assembled prose from JSON")
    p_export.add_argument("doc")
    p_export.add_argument("--out", help="Optional output file path")
    p_export.set_defaults(func=cmd_export)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
