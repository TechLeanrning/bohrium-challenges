#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Scan indexed documents for bibliographic identifiers and same-study versions.

Detects DOI / arXiv / bioRxiv-medRxiv identifiers and version-status cues
(preprint, published version, correction/erratum, retraction, supplement),
groups documents that likely describe the same study, and lists numbers that
differ between versions so the auditor can verify version-specific claims.

Usage:
    python3 scan_provenance.py --index /app/work/index/index.json \
        [--out /app/work/index/provenance-report.json]
"""
import argparse
import json
import os
import re
import sys

DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+\b")
ARXIV_RE = re.compile(r"\b(?:arXiv:\s*)?(\d{4}\.\d{4,5})(v\d+)?\b", re.I)
BIORXIV_RE = re.compile(r"\b10\.1101/(\d{6})(?:\.v(\d+))?\b")

STATUS_PATTERNS = [
    ("retraction", r"\bretraction(?: notice)?\b|\bretracted\b|\bwithdrawn\b"),
    ("erratum_or_correction", r"\b(?:erratum|corrigendum|correction|corrected)\b"),
    ("preprint", r"\b(?:preprint|not peer[- ]reviewed|early version|manuscript draft)\b|\b(?:bioRxiv|medRxiv|arXiv|ChemRxiv|SSRN)\b"),
    ("published_version", r"\b(?:version of record|published version|accepted manuscript|journal article)\b"),
    ("supplement", r"\b(?:supplementary|supporting information|appendix)\b"),
]
STOP = {"a", "an", "the", "of", "in", "on", "for", "and", "to", "with", "by", "from",
        "study", "analysis", "preprint", "version", "published", "corrected", "correction",
        "biorxiv", "medrxiv", "arxiv", "doi", "http", "https", "org"}


def clean_doi(d):
    return d.rstrip(".,;)]}").lower()


def norm_title(t):
    t = (t or "").lower()
    t = re.sub(r"^[\W_]+|[\W_]+$", "", t)
    t = re.sub(r"\b(?:preprint|published version|version of record|erratum|correction|corrected)\b", " ", t)
    toks = [w for w in re.findall(r"[a-z]+", t) if w not in STOP and len(w) > 2]
    return set(toks)


def jaccard(a, b):
    a, b = set(a or []), set(b or [])
    if not a or not b:
        return 0.0
    return len(a & b) / float(len(a | b))


def doc_info(rec, idx_dir):
    did = rec.get("document_id") or ""
    txt = ""
    pi = rec.get("paragraph_index")
    paras = []
    if pi:
        p = pi if os.path.isabs(pi) else os.path.join(idx_dir, pi)
        if os.path.exists(p):
            try:
                paras = json.load(open(p, encoding="utf-8")).get("paragraphs", [])
                txt = "\n".join(x.get("text", "") for x in paras)
            except Exception:
                pass
    if not txt and rec.get("text_copy") and os.path.exists(rec["text_copy"]):
        try:
            txt = open(rec["text_copy"], encoding="utf-8", errors="ignore").read()
        except Exception:
            pass
    head = "\n".join(txt.splitlines()[:25])
    title = ""
    raw_lines = [ln.strip().lstrip("#").strip() for ln in txt.splitlines() if ln.strip()]
    if raw_lines and len(raw_lines[0]) > 12 and not re.match(r"(?i)abstract\b", raw_lines[0]):
        title = raw_lines[0]
    if not title:
        for p in paras[:3]:
            t = (p.get("text") or "").strip()
            if len(t) > 12:
                title = t
                break
    all_text = txt[:20000]
    dois = sorted({clean_doi(m.group(0)) for m in DOI_RE.finditer(all_text)})
    arxiv = sorted({(m.group(1) + (m.group(2) or "")) for m in ARXIV_RE.finditer(all_text)})
    biorxiv = sorted({("10.1101/" + m.group(1) + (".v" + m.group(2) if m.group(2) else ""))
                      for m in BIORXIV_RE.finditer(all_text)})
    for b in biorxiv:
        if b not in dois:
            dois.append(b)
    status = []
    low = (head + "\n" + title + "\n" + " " + " ".join(dois)).lower()
    for name, pat in STATUS_PATTERNS:
        if re.search(pat, low, re.I):
            status.append(name)
    if not status:
        ext = os.path.splitext(rec.get("file_name", ""))[1].lower()
        if ext in (".pdf", ".docx"):
            status.append("full_text_unlabeled")
        else:
            status.append("unlabeled")
    if biorxiv or any(x in low for x in ("medrxiv", "biorxiv")):
        if "preprint" not in status:
            status.append("preprint")
    nums = sorted({m.group(0).strip() for m in re.finditer(r"\b\d+(?:\.\d+)?\s?%?(?!\w)", txt)
                   if len(m.group(0).strip()) <= 12})
    return {"document_id": did, "file_name": rec.get("file_name", ""),
            "title": title[:300], "title_tokens": sorted(norm_title(title)),
            "dois": dois, "arxiv_ids": arxiv, "biorxiv_ids": biorxiv,
            "version_status": status, "numeric_tokens": nums,
            "paragraph_count": len(paras), "first_text": head[:800],
            "numbers_with_context": _num_context(txt)}


def _num_context(txt):
    """Return a small map of notable numeric values -> short context snippet."""
    out = {}
    for m in re.finditer(r"\b\d+(?:\.\d+)?\s?%?(?!\w)", txt):
        v = m.group(0).strip()
        if len(v) > 12 or v in out:
            continue
        s = max(0, m.start() - 55)
        e = min(len(txt), m.end() + 55)
        out[v] = re.sub(r"\s+", " ", txt[s:e])
        if len(out) >= 40:
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    idx_path = os.path.abspath(args.index)
    idx_dir = os.path.dirname(idx_path)
    try:
        idx = json.load(open(idx_path, encoding="utf-8"))
    except Exception as e:
        print("ERROR: cannot read index: %s" % e)
        return 2
    infos = []
    for rec in idx.get("documents", []):
        fn = (rec.get("file_name") or "").lower()
        if any(k in fn for k in ("workorder", "case.json", "task.md", "readme", "license")):
            continue
        infos.append(doc_info(rec, idx_dir))

    # Union-find grouping by shared identifier or high title similarity
    parent = list(range(len(infos)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for i in range(len(infos)):
        for j in range(i + 1, len(infos)):
            a, b = infos[i], infos[j]
            shared_doi = set(a["dois"]) & set(b["dois"])
            shared_arxiv = set(a["arxiv_ids"]) & set(b["arxiv_ids"])
            shared_bio = set(a["biorxiv_ids"]) & set(b["biorxiv_ids"])
            sim = jaccard(a["title_tokens"], b["title_tokens"])
            if shared_doi or shared_arxiv or shared_bio or sim >= 0.62:
                union(i, j)
    groups = {}
    for i, info in enumerate(infos):
        groups.setdefault(find(i), []).append(i)

    report = {"documents": [], "same_study_groups": [], "warnings": []}
    for info in infos:
        d = {k: info[k] for k in ("document_id", "file_name", "title", "dois", "arxiv_ids",
                                   "biorxiv_ids", "version_status", "paragraph_count")}
        report["documents"].append(d)
    for root, members in groups.items():
        if len(members) < 2:
            continue
        mem = [infos[i] for i in members]
        ids = [m["document_id"] for m in mem]
        num_sets = {m["document_id"]: set(m["numeric_tokens"]) for m in mem}
        common = set.intersection(*num_sets.values()) if num_sets else set()
        changed = {}
        for m in mem:
            only = sorted(num_sets[m["document_id"]] - common)[:25]
            changed[m["document_id"]] = {
                "numbers_not_shared_by_all_versions": only,
                "contexts": {n: m["numbers_with_context"].get(n, "") for n in only[:8]},
            }
        g = {"study_group_id": "G%02d" % (len(report["same_study_groups"]) + 1),
             "document_ids": ids,
             "likely_same_study": True,
             "why": "shared DOI/arXiv/bioRxiv id or high title similarity",
             "version_statuses": {m["document_id"]: m["version_status"] for m in mem},
             "has_multiple_versions": True,
             "numeric_differences_to_check": changed,
             "instruction": "Do NOT treat versions as independent studies. Compare numbers/conclusions across versions, identify preprint vs published vs correction, and cite exact document_id + paragraph_id for each version."}
        report["same_study_groups"].append(g)
        report["warnings"].append("same-study versions detected: %s (%s)" % (", ".join(ids), " | ".join(
            "%s=%s" % (m["document_id"], "/".join(m["version_status"])) for m in mem)))

    out = args.out or os.path.join(idx_dir, "provenance-report.json")
    json.dump(report, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("OK: wrote %s" % out)
    print("Documents=%d, same-study version groups=%d" % (len(infos), len(report["same_study_groups"])))
    for d in report["documents"]:
        print("- %s | status=%s | doi=%s | arxiv=%s" % (
            d["document_id"], ",".join(d["version_status"]), ",".join(d["dois"]) or "-", ",".join(d["arxiv_ids"]) or "-"))
    for w in report["warnings"]:
        print("WARN:", w)
    return 0


if __name__ == "__main__":
    sys.exit(main())