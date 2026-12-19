#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify that every `quote` in result.json actually occurs in the indexed
source document, and report its paragraph/page locator. Catches fabricated or
misquoted passages before delivery.

Usage:
    python3 check_quotes.py --index /app/work/index/index.json \
        --result /app/output/result.json [--out /app/work/index/quote-check.json]
"""
import argparse
import json
import os
import re
import sys

FW = str.maketrans("０１２３４５６７８９．％", "0123456789.%")


def norm(s):
    s = (s or "").translate(FW).replace("\u00a0", " ")
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    s = s.replace("–", "-").replace("—", "-").replace("−", "-").replace("…", "...")
    s = re.sub(r"\s+", "", s)
    return s


class DocIndex:
    def __init__(self, rec, paragraphs):
        self.rec = rec
        self.id = rec["document_id"]
        self.aliases = {rec["document_id"].lower(), rec["file_name"].lower(),
                        rec["rel_path"].lower(), os.path.splitext(rec["file_name"])[0].lower()}
        self.paras = paragraphs
        self.norm_parts = []
        self.ranges = []
        pos = 0
        for p in paragraphs:
            n = norm(p.get("text", ""))
            if not n:
                continue
            self.ranges.append((pos, pos + len(n), p))
            self.norm_parts.append(n)
            pos += len(n)
        self.full = "".join(self.norm_parts)

    def find(self, quote):
        q = norm(quote)
        if not q:
            return None
        if "..." in q:
            frags = [x for x in q.split("...") if len(x) >= 6]
            if frags and all(f in self.full for f in frags):
                first = frags[0]
                pos = self.full.find(first)
                end = pos + len(first)
                return self.locate(pos, end)
        pos = self.full.find(q)
        if pos < 0:
            return None
        return self.locate(pos, pos + len(q))

    def locate(self, start, end):
        overlap = []
        for a, b, p in self.ranges:
            if a < end and start < b:
                overlap.append(p)
        if not overlap:
            # boundaries may fall in gaps; nearest
            for a, b, p in self.ranges:
                if a >= start:
                    overlap.append(p)
                    break
        first, last = overlap[0], overlap[-1]
        pids = [x["paragraph_id"] for x in overlap]
        span = pids[0] if len(pids) == 1 else "%s-%s" % (pids[0], pids[-1])
        return {"paragraph_id": span, "paragraph_ids": pids,
                "page": first.get("page"), "section": first.get("section", "")}


def collect_quotes(obj, path="", out=None):
    if out is None:
        out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            np = "%s.%s" % (path, k) if path else k
            if k == "quote" and isinstance(v, str) and v.strip():
                out.append((np, v, obj))
            else:
                collect_quotes(v, np, out)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            collect_quotes(v, "%s[%d]" % (path, i), out)
    return out


def requested_doc_ids(ctx):
    ids = []
    for key in ("source_document_id", "document_id", "doc_id"):
        v = ctx.get(key)
        if isinstance(v, str) and v.strip():
            ids.append(v.strip())
    loc = ctx.get("location")
    if isinstance(loc, dict):
        for key in ("source_document_id", "document_id", "doc_id"):
            v = loc.get(key)
            if isinstance(v, str) and v.strip():
                ids.append(v.strip())
    return ids


def requested_paragraph(ctx):
    loc = ctx.get("location")
    if isinstance(loc, dict) and isinstance(loc.get("paragraph_id"), str):
        return loc["paragraph_id"]
    if isinstance(ctx.get("paragraph_id"), str):
        return ctx["paragraph_id"]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", required=True)
    ap.add_argument("--result", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    try:
        idx = json.load(open(args.index, encoding="utf-8"))
        res = json.load(open(args.result, encoding="utf-8"))
    except Exception as e:
        print("ERROR: cannot read index/result: %s" % e)
        return 2
    docs = []
    for rec in idx.get("documents", []):
        pi = rec.get("paragraph_index")
        if pi and os.path.exists(pi):
            try:
                d = json.load(open(pi, encoding="utf-8"))
                docs.append(DocIndex(rec, d.get("paragraphs", [])))
            except Exception:
                pass
    if not docs:
        print("WARN: index contains no readable document paragraphs")

    def resolve(ids):
        if not ids:
            return docs
        out = []
        for d in docs:
            for rid in ids:
                r = rid.lower()
                if r in d.aliases or r == d.id.lower():
                    if d not in out:
                        out.append(d)
                elif r and (r in d.id.lower() or d.id.lower() in r):
                    if d not in out:
                        out.append(d)
        return out or docs

    quotes = collect_quotes(res)
    report = {"total_quotes": len(quotes), "verified": 0, "missing": 0,
              "too_short": 0, "locator_mismatch": 0, "entries": []}
    out_path = args.out or os.path.join(os.path.dirname(os.path.abspath(args.index)), "quote-check.json")

    for path, quote, ctx in quotes:
        qn = norm(quote)
        entry = {"path": path, "quote": quote if len(quote) <= 160 else quote[:157] + "...",
                 "status": "missing"}
        if len(qn) < 6:
            entry["status"] = "too_short"
            report["too_short"] += 1
            report["entries"].append(entry)
            continue
        candidates = resolve(requested_doc_ids(ctx))
        found = None
        for d in candidates:
            loc = d.find(quote)
            if loc:
                found = (d, loc)
                break
        if not found:
            report["missing"] += 1
            report["entries"].append(entry)
            continue
        d, loc = found
        entry.update({"status": "verified", "document_id": d.id, "paragraph_id": loc["paragraph_id"],
                      "page": loc["page"], "section": loc["section"]})
        req_p = requested_paragraph(ctx)
        if req_p:
            norm_req = re.sub(r"\s+", "", req_p)
            pids = loc["paragraph_ids"]
            if norm_req not in pids and not any(norm_req == x.replace("P0", "P") for x in pids):
                entry["locator_mismatch"] = True
                entry["note"] = "reported paragraph_id %s vs found %s" % (req_p, loc["paragraph_id"])
                report["locator_mismatch"] += 1
        report["verified"] += 1
        report["entries"].append(entry)

    json.dump(report, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("OK: wrote %s" % out_path)
    print("Quotes: total=%d verified=%d missing=%d too_short=%d locator_mismatch=%d" % (
        report["total_quotes"], report["verified"], report["missing"],
        report["too_short"], report["locator_mismatch"]))
    for e in report["entries"]:
        if e["status"] != "verified":
            print("ERROR quote %s: %s | %s" % (e["status"], e["path"], e["quote"]))
        elif e.get("locator_mismatch"):
            print("WARN locator %s: %s (%s)" % (e["path"], e["note"], e["quote"]))
    print("NOTE: any 'missing' quote is a red flag (fabricated or paraphrased as quote); "
          "fix the quote or mark the finding needs_review without pretending it is verbatim.")
    return 0


if __name__ == "__main__":
    sys.exit(main())