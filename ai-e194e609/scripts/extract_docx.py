#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract paragraphs, yellow highlights, comments, tables and E## targets
from a .docx file using only the Python standard library.

Usage:
    python3 extract_docx.py <case.docx> [--out-dir DIR]

Outputs (default DIR=/app/work/extract):
    extracted.json  machine-readable structure
    extracted.md    human-readable reading copy
"""
import argparse
import hashlib
import json
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

TARGET_RE = re.compile(r"(?<![A-Za-z0-9])E(0[1-9]|1[0-9])(?![0-9])")
DIRECTIVE_WORDS = [
    "锁定", "不得修改", "不得改动", "请勿改动", "请勿修改", "保持原样", "原文照录",
    "原样保留", "只改", "只修改", "仅改", "仅修改", "编辑范围", "未编号", "不要改",
    "不改动", "逐字", "照录", "lock", "do not change", "do not modify",
    "verbatim", "unchanged", "only edit", "only revise", "out of scope",
]
YELLOW_VALUES = {"yellow", "ffff00"}


def local(tag):
    return tag.split("}")[-1] if "}" in tag else tag


def run_text(run):
    """Text of a w:r element, including tabs and breaks; skips deleted text."""
    parts = []
    for child in run:
        name = local(child.tag)
        if name == "t":
            parts.append(child.text or "")
        elif name == "tab":
            parts.append("\t")
        elif name in ("br", "cr"):
            parts.append("\n")
        elif name == "noBreakHyphen":
            parts.append("-")
    return "".join(parts)


def paragraph_text(p):
    parts = []
    for el in p.iter():
        name = local(el.tag)
        if name == "t":
            parts.append(el.text or "")
        elif name == "tab":
            parts.append("\t")
        elif name in ("br", "cr"):
            parts.append("\n")
        elif name == "noBreakHyphen":
            parts.append("-")
    return "".join(parts)


def style_of(p):
    ppr = p.find(W + "pPr")
    if ppr is None:
        return ""
    ps = ppr.find(W + "pStyle")
    if ps is None:
        return ""
    return ps.get(W + "val", "")


def is_yellow_run(run):
    rpr = run.find(W + "rPr")
    if rpr is None:
        return None
    hl = rpr.find(W + "highlight")
    if hl is not None:
        val = (hl.get(W + "val") or "").strip().lower()
        if val and val not in ("none", "clear"):
            return val
    shd = rpr.find(W + "shd")
    if shd is not None:
        fill = (shd.get(W + "fill") or "").strip().lower()
        if fill in YELLOW_VALUES:
            return "yellow"
    return None


def parse_comments(zf):
    comments = {}
    for name in zf.namelist():
        if re.match(r"word/comments(_\w+)?\.xml$", name):
            try:
                root = ET.fromstring(zf.read(name))
            except ET.ParseError:
                continue
            for c in root:
                if local(c.tag) != "comment":
                    continue
                cid = c.get(W + "id", "")
                text = "".join(t.text or "" for t in c.iter(W + "t")).strip()
                comments[cid] = {
                    "id": cid,
                    "author": c.get(W + "author", ""),
                    "date": c.get(W + "date", ""),
                    "text": text,
                }
    return comments


def collect_comments_in_paragraph(p):
    ids = []
    for el in p.iter():
        name = local(el.tag)
        if name in ("commentRangeStart", "commentReference"):
            cid = el.get(W + "id")
            if cid is not None and cid not in ids:
                ids.append(cid)
    return ids


def highlight_spans(p):
    spans = []
    for run in p.iter(W + "r"):
        val = is_yellow_run(run)
        if val:
            spans.append({"text": run_text(run), "color": val})
    return spans


def handle_paragraph(p, location, style_hint, comments_map, active_comments):
    text = paragraph_text(p)
    # comment ranges can span paragraphs
    for el in p.iter():
        name = local(el.tag)
        if name == "commentRangeStart":
            cid = el.get(W + "id")
            if cid is not None and cid not in active_comments:
                active_comments.append(cid)
    ids_here = collect_comments_in_paragraph(p)
    for cid in active_comments:
        if cid not in ids_here:
            ids_here.append(cid)
    for el in p.iter():
        if local(el.tag) == "commentRangeEnd":
            cid = el.get(W + "id")
            if cid in active_comments:
                active_comments.remove(cid)
    spans = highlight_spans(p)
    comments = [comments_map[c] for c in ids_here if c in comments_map]
    rec = {
        "paragraph_index": None,
        "location": location,
        "style": style_of(p) or style_hint,
        "text": text,
        "has_yellow": bool(spans),
        "highlight_spans": spans,
        "comment_ids": [c["id"] for c in comments],
        "comments": comments,
    }
    return rec


def walk_body(element, paragraphs, tables, comments_map, active_comments,
              table_counter, location_prefix=""):
    for child in element:
        name = local(child.tag)
        if name == "p":
            rec = handle_paragraph(child, location_prefix or "body", "", comments_map,
                                   active_comments)
            rec["paragraph_index"] = len(paragraphs) + 1
            paragraphs.append(rec)
        elif name == "tbl":
            table_counter[0] += 1
            ti = table_counter[0]
            rows = []
            for ri, tr in enumerate([x for x in child if local(x.tag) == "tr"], 1):
                cells = []
                for ci, tc in enumerate([x for x in tr if local(x.tag) == "tc"], 1):
                    cell_paras = [x for x in tc if local(x.tag) == "p"]
                    cell_text_parts = []
                    for p in cell_paras:
                        rec = handle_paragraph(
                            p, f"table {ti} row {ri} col {ci}", "", comments_map,
                            active_comments)
                        rec["paragraph_index"] = len(paragraphs) + 1
                        paragraphs.append(rec)
                        cell_text_parts.append(rec["text"])
                    cells.append({"col": ci, "text": "\n".join(cell_text_parts).strip()})
                rows.append({"row": ri, "cells": cells})
            tables.append({"table_index": ti, "rows": rows})
        elif name == "sdt":
            content = child.find(W + "sdtContent")
            if content is not None:
                walk_body(content, paragraphs, tables, comments_map,
                          active_comments, table_counter, location_prefix)


def is_directive(text):
    low = text.lower()
    return any(w.lower() in low for w in DIRECTIVE_WORDS)


def _ids_in(text):
    return ["E" + m for m in TARGET_RE.findall(text or "")]


def build_targets(paragraphs):
    """Map E01.. ids to the paragraph(s) that carry the target.
    Directive paragraphs that merely mention a range like 'E01-E05' are skipped
    unless they themselves carry yellow highlight or a comment naming that id.
    """
    ids = []
    for p in paragraphs:
        if is_directive(p["text"]) and not p["has_yellow"]:
            # still allow a comment specifically naming a target
            for c in p["comments"]:
                for m in TARGET_RE.findall(c["text"]):
                    tid = "E" + m
                    if is_directive(c["text"]) and len(_ids_in(c["text"])) > 1:
                        continue
                    if tid not in ids:
                        ids.append(tid)
            continue
        for m in TARGET_RE.findall(p["text"]):
            tid = "E" + m
            if tid not in ids:
                ids.append(tid)
        for c in p["comments"]:
            for m in TARGET_RE.findall(c["text"]):
                tid = "E" + m
                if tid not in ids:
                    ids.append(tid)
    ids_sorted = sorted(ids, key=lambda x: int(x[1:]))
    targets = []
    for tid in ids_sorted:
        hit = []
        for p in paragraphs:
            in_text = re.search(r"(?<![A-Za-z0-9])" + tid + r"(?![0-9])", p["text"])
            in_comment = any(re.search(r"(?<![A-Za-z0-9])" + tid + r"(?![0-9])", c["text"])
                             for c in p["comments"])
            if not (in_text or in_comment):
                continue
            if is_directive(p["text"]) and not p["has_yellow"] and not in_comment:
                # scope/brief paragraph mentioning the target id (or its range)
                continue
            hit.append(p)
        idxs = [p["paragraph_index"] for p in hit]
        # A short marker-only paragraph (e.g. "E01") is paired with the next paragraph.
        if hit and not any(p["has_yellow"] for p in hit):
            stripped = TARGET_RE.sub("", hit[0]["text"]).strip(" \t\r\n.:：、-—()（）")
            if len(stripped) <= 12 and hit[-1]["paragraph_index"] < len(paragraphs):
                nxt = paragraphs[hit[-1]["paragraph_index"]]  # index+1 in 1-based list
                if nxt["paragraph_index"] not in idxs:
                    idxs.append(nxt["paragraph_index"])
        paras = [paragraphs[i - 1] for i in idxs]
        text = "\n".join(p["text"] for p in paras).strip()
        highlights = [s for p in paras for s in p["highlight_spans"]]
        comments = [c for p in paras for c in p["comments"]]
        targets.append({
            "id": tid,
            "paragraph_indices": idxs,
            "text": text,
            "highlight_spans": highlights,
            "comments": comments,
        })
    # Fallback: yellow highlights with no E## markers -> H01, H02 ...
    if not targets:
        seen = set()
        for p in paragraphs:
            if p["has_yellow"] and p["paragraph_index"] not in seen:
                seen.add(p["paragraph_index"])
                targets.append({
                    "id": "H%02d" % (len(targets) + 1),
                    "paragraph_indices": [p["paragraph_index"]],
                    "text": p["text"],
                    "highlight_spans": p["highlight_spans"],
                    "comments": p["comments"],
                })
    return targets, ids_sorted


def to_markdown(doc):
    lines = []
    lines.append("# Extracted reading copy: %s" % os.path.basename(doc.get("docx_path", "")))
    lines.append("")
    lines.append("- sha256: `%s`" % doc.get("sha256", ""))
    lines.append("- paragraphs: %d | tables: %d | targets: %s" %
                 (len(doc["paragraphs"]), len(doc["tables"]),
                  ", ".join(t["id"] for t in doc["targets"]) or "(none detected)"))
    lines.append("")
    if doc["directives"]:
        lines.append("## Directives / scope-related paragraphs")
        for d in doc["directives"]:
            lines.append("- ¶%d: %s" % (d["paragraph_index"], d["text"].strip()))
        lines.append("")
    lines.append("## Targets")
    for t in doc["targets"]:
        lines.append("### %s  (¶%s)" % (t["id"], ", ".join(map(str, t["paragraph_indices"]))))
        lines.append(t["text"])
        if t["highlight_spans"]:
            lines.append("- yellow highlight: " + " | ".join(
                s["text"] for s in t["highlight_spans"] if s["text"].strip()))
        for c in t["comments"]:
            lines.append("- comment[%s] %s: %s" % (c["id"], c.get("author", ""), c["text"]))
        lines.append("")
    lines.append("## Full document (in reading order)")
    for p in doc["paragraphs"]:
        loc = "" if p["location"] in ("body", "") else " <%s>" % p["location"]
        flag = " [YELLOW]" if p["has_yellow"] else ""
        style = (" {%s}" % p["style"]) if p["style"] else ""
        lines.append("¶%d%s%s%s: %s" % (p["paragraph_index"], loc, style, flag, p["text"]))
        for c in p["comments"]:
            lines.append("    comment[%s] %s: %s" % (c["id"], c.get("author", ""), c["text"]))
    lines.append("")
    if doc["tables"]:
        lines.append("## Tables")
        for tb in doc["tables"]:
            lines.append("### Table %d" % tb["table_index"])
            for row in tb["rows"]:
                lines.append(" | ".join(cell["text"].replace("\n", " ") for cell in row["cells"]))
            lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="Extract docx structure for faithful rewriting.")
    ap.add_argument("docx", help="path to the .docx manuscript")
    ap.add_argument("--out-dir", default="/app/work/extract", help="output directory")
    args = ap.parse_args()

    if not os.path.exists(args.docx):
        print("ERROR: file not found: %s" % args.docx)
        return 2
    try:
        data = open(args.docx, "rb").read()
    except OSError as e:
        print("ERROR: cannot read file: %s" % e)
        return 2
    sha = hashlib.sha256(data).hexdigest()
    try:
        zf = zipfile.ZipFile(args.docx)
    except zipfile.BadZipFile:
        print("ERROR: not a valid .docx (zip) file: %s" % args.docx)
        return 2

    names = zf.namelist()
    if "word/document.xml" not in names:
        print("ERROR: word/document.xml missing; file may be .doc/.wps/encrypted.")
        return 2
    root = ET.fromstring(zf.read("word/document.xml"))
    body = root.find(W + "body")
    comments_map = parse_comments(zf)
    paragraphs, tables = [], []
    active = []
    table_counter = [0]
    if body is not None:
        walk_body(body, paragraphs, tables, comments_map, active, table_counter)

    has_tracked = any(el.tag in (W + "ins", W + "del") for el in body.iter()) if body is not None else False
    warnings = []
    if not paragraphs:
        warnings.append("no paragraphs parsed")
    if has_tracked:
        warnings.append("document contains tracked changes; deleted text is ignored, inserted text included")
    if not comments_map and any("comments" in n for n in names):
        warnings.append("comments part present but not parsed")
    directives = []
    for p in paragraphs:
        if is_directive(p["text"]):
            directives.append({"paragraph_index": p["paragraph_index"], "text": p["text"]})

    doc = {
        "docx_path": os.path.abspath(args.docx),
        "sha256": sha,
        "paragraphs": paragraphs,
        "tables": tables,
        "directives": directives,
        "warnings": warnings,
    }
    targets, ids = build_targets(paragraphs)
    doc["targets"] = targets
    doc["target_ids"] = ids

    os.makedirs(args.out_dir, exist_ok=True)
    jpath = os.path.join(args.out_dir, "extracted.json")
    mpath = os.path.join(args.out_dir, "extracted.md")
    json.dump(doc, open(jpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(mpath, "w", encoding="utf-8").write(to_markdown(doc))

    print("OK: %d paragraphs, %d tables, targets=%s" % (
        len(paragraphs), len(tables), ",".join(t["id"] for t in targets) or "(none)"))
    if directives:
        print("Directive paragraphs: %s" % ",".join("¶%d" % d["paragraph_index"] for d in directives))
    for w in warnings:
        print("WARN: " + w)
    print("Wrote %s and %s" % (jpath, mpath))
    return 0


if __name__ == "__main__":
    sys.exit(main())