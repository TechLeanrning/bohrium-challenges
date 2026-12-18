#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Annotate each E## target with (a) hint-only AI-style pattern candidates and
(b) protected elements (numbers, citations, status/hedge/causal/negation markers,
locked strings). Purely assistive: it never decides the final edit.

Usage:
    python3 diagnose_targets.py --extracted /app/work/extract/extracted.json \
        [--lexicon ../resources/pattern-lexicon.json] [--locks locks.txt] \
        [--out-dir DIR] [--template-out revisions.template.json]
"""
import argparse
import json
import os
import re
import sys

NUM_RE = re.compile(r"-?\d+(?:\.\d+)?")
TARGET_LIKE_RE = re.compile(r"(?<![A-Za-z0-9])[EH]\d{1,2}(?![0-9])")
QUOTE_RES = [re.compile(r"“([^”]{1,400})”"), re.compile(r"「([^」]{1,400})」"),
             re.compile(r"\"([^\"]{1,500})\"")]


def load_locks(path):
    if not path or not os.path.exists(path):
        return []
    out = []
    for line in open(path, encoding="utf-8"):
        s = line.strip()
        if s and not s.startswith("#"):
            out.append(s)
    return out


def find_matches(text, patterns):
    hits = []
    for pat in patterns:
        flags = re.I if pat.get("lang") == "en" else 0
        for m in re.finditer(pat["regex"], text, flags):
            snippet = m.group(0).strip()
            if not snippet:
                continue
            hits.append({
                "id": pat.get("id", pat.get("category", "marker")),
                "category": pat.get("category", pat.get("id", "marker")),
                "span": [m.start(), m.end()],
                "match": snippet if len(snippet) <= 80 else snippet[:77] + "...",
                "hint": pat.get("hint", ""),
            })
    return hits


def mask_targets(text):
    # do not count E01 / H02 labels as numeric evidence
    return TARGET_LIKE_RE.sub(lambda m: " " * len(m.group(0)), text)


def extract_numbers(text):
    t = mask_targets(text)
    # ignore numbers that are part of a citation bracket, they are compared separately
    t2 = re.sub(r"\[\s*\d+(?:\s*[,，;；–\-]\s*\d+)*\s*\]", " ", t)
    vals = []
    for m in NUM_RE.finditer(t2):
        v = m.group(0)
        if v not in vals:
            vals.append(v)
    return vals


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--extracted", required=True)
    ap.add_argument("--lexicon", default=None)
    ap.add_argument("--locks", default=None)
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--template-out", default=None)
    args = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    lex_path = args.lexicon or os.path.join(here, "..", "resources", "pattern-lexicon.json")
    try:
        lex = json.load(open(lex_path, encoding="utf-8"))
    except Exception as e:
        print("ERROR: cannot load lexicon %s: %s" % (lex_path, e))
        return 2
    if not os.path.exists(args.extracted):
        print("ERROR: extracted file not found: %s" % args.extracted)
        return 2
    doc = json.load(open(args.extracted, encoding="utf-8"))
    out_dir = args.out_dir or os.path.dirname(os.path.abspath(args.extracted))
    locks = load_locks(args.locks)

    targets = doc.get("targets", [])
    if not targets:
        print("WARN: no targets found in extracted.json. Check numbering/highlights manually.")

    protected_defs = lex.get("protected_markers", {})
    ai_patterns = lex.get("ai_style_patterns", [])

    results = []
    for t in targets:
        text = t.get("text", "")
        cands = find_matches(text, ai_patterns)
        # mark candidates inside quotes (likely verbatim/technical/citation context)
        quoted_ranges = []
        for qr in QUOTE_RES:
            for m in qr.finditer(text):
                quoted_ranges.append((m.start(), m.end()))
        for c in cands:
            c["inside_quotes"] = any(a <= c["span"][0] and c["span"][1] <= b
                                     for a, b in quoted_ranges)
        protected = {}
        for cat, pats in protected_defs.items():
            hits = find_matches(text, pats)
            protected[cat] = sorted(set(h["match"] for h in hits))
        # lock matches
        lock_hits = [lk for lk in locks if lk and lk in text]
        sentences = [s.strip() for s in re.split(r"(?<=[。！？!?])|(?<=\.)\s+", text) if s.strip()]
        rec = {
            "id": t["id"],
            "paragraph_indices": t.get("paragraph_indices", []),
            "length_chars": len(text),
            "sentence_count": len(sentences),
            "has_yellow": bool(t.get("highlight_spans")),
            "comment_count": len(t.get("comments", [])),
            "candidate_patterns": cands,
            "protected": protected,
            "numbers": extract_numbers(text),
            "locked_matches": lock_hits,
            "quotes_in_original": [m.group(1) for qr in QUOTE_RES for m in qr.finditer(text)],
            "text": text,
        }
        results.append(rec)

    diag = {
        "source": os.path.abspath(args.extracted),
        "target_count": len(results),
        "target_ids": [r["id"] for r in results],
        "locks": locks,
        "targets": results,
    }
    os.makedirs(out_dir, exist_ok=True)
    dpath = os.path.join(out_dir, "diagnoses.json")
    json.dump(diag, open(dpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    tpath = args.template_out or os.path.join(out_dir, "revisions.template.json")
    template = {
        "case_id": "",
        "targets": [
            {
                "id": r["id"],
                "original": r["text"],
                "action": "",
                "revised": "",
                "rationale": "",
                "protected_points": [],
                "residual_risks": [],
            }
            for r in results
        ],
    }
    json.dump(template, open(tpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print("OK: %d targets -> %s" % (len(results), dpath))
    print("Template: %s (fill action/revised/rationale/protected_points)" % tpath)
    for r in results:
        cats = {}
        for c in r["candidate_patterns"]:
            cats[c["category"]] = cats.get(c["category"], 0) + 1
        prot = {k: len(v) for k, v in r["protected"].items() if v}
        print("- %s ¶%s len=%d candidates=%s protected=%s locks=%d" % (
            r["id"], ",".join(map(str, r["paragraph_indices"])), r["length_chars"],
            ",".join("%s:%d" % kv for kv in cats.items()) or "-",
            ",".join("%s:%d" % kv for kv in prot.items()) or "-",
            len(r["locked_matches"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())