#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""定位稿件中可能的冗余防御性表达，并给出"研究记录是否支持"的客观线索。

只做定位与提示，不做最终判断：
  * 命中模式 ≠ 多余；未命中 ≠ 没有防御性表达。
  * 每一句的 evidence_support 表示该句的内容词有多大比例出现在研究记录里，
    用于提示"这句限定在材料中有没有出处"。
  * 最终分类与改写由 decision-rules.md 的规则决定。

用法：
  python3 scripts/scan_candidates.py --original /input/materials/original.txt \
      --evidence /input/materials/evidence.md --out work/scan.json

只依赖 Python 标准库；缺材料时照常输出并写明缺失，不报错退出。
"""
import argparse
import json
import os
import re
import sys

SENT_END = "。！？；!?;"
CJK = r"\u4e00-\u9fff"


def read_text(path):
    if not path:
        return ""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError as exc:  # 材料缺失也要能继续
        sys.stderr.write("warn: cannot read %s (%s)\n" % (path, exc))
        return ""


def load_lexicon(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def split_sentences(text):
    """返回 [{para, idx, text, start, end}]，保留原文字符偏移。"""
    out = []
    para_no = 0
    pos = 0
    for line in text.splitlines(keepends=True):
        stripped = line.strip()
        if not stripped:
            pos += len(line)
            continue
        para_no += 1
        start = pos
        buf = ""
        buf_start = pos
        for i, ch in enumerate(line):
            if ch in SENT_END:
                buf += ch
                seg = buf.strip()
                if seg:
                    out.append({
                        "para": para_no,
                        "text": seg,
                        "start": buf_start + (len(buf) - len(buf.lstrip())),
                        "end": buf_start + len(buf),
                    })
                buf = ""
                buf_start = pos + i + 1
            else:
                buf += ch
        seg = buf.strip()
        if seg:
            out.append({
                "para": para_no,
                "text": seg,
                "start": buf_start + (len(buf) - len(buf.lstrip())),
                "end": buf_start + len(buf),
            })
        pos += len(line)
    for i, item in enumerate(out):
        item["idx"] = i + 1
    return out


def content_tokens(text, stopwords):
    toks = []
    for m in re.finditer(r"\d+(?:\.\d+)?%?", text):
        toks.append(m.group(0))
    for m in re.finditer(r"[A-Za-z][A-Za-z\-]{1,}", text):
        toks.append(m.group(0).lower())
    cjk = re.findall("[%s]+" % CJK, text)
    for run in cjk:
        for i in range(len(run) - 1):
            bg = run[i:i + 2]
            if bg in stopwords:
                continue
            toks.append(bg)
    return toks


def support_ratio(tokens, ev_tokens):
    if not tokens:
        return 0.0
    hit = sum(1 for t in tokens if t in ev_tokens)
    return round(hit / float(len(tokens)), 3)


def similarity(a, b):
    if not a or not b:
        return 0.0
    sa, sb = set(a), set(b)
    inter = len(sa & sb)
    return round(inter / float(len(sa | sb)), 3)


def match_patterns(text, patterns):
    hits = []
    for pat in patterns:
        try:
            if re.search(pat, text):
                hits.append(pat)
        except re.error:
            continue
    return hits


def pattern_literals(pat):
    """把模式拆成可检索的字面片段，用于在研究记录里找对应记载。"""
    parts = re.split(r"[|()]", pat)
    out = []
    for p in parts:
        lit = re.sub(r"[?*+{}\[\]\\^$.]", "", p).strip()
        if len(lit) >= 2:
            out.append(lit)
    return out


def marker_supported(patterns, evidence_text):
    found = []
    for pat in patterns:
        for lit in pattern_literals(pat):
            if lit in evidence_text:
                found.append(pat)
                break
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--original", required=True)
    ap.add_argument("--evidence", action="append", default=[])
    ap.add_argument("--lexicon", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources", "lexicon.json"))
    ap.add_argument("--out", default="")
    ap.add_argument("--max-print", type=int, default=60)
    args = ap.parse_args()

    lex = load_lexicon(args.lexicon)
    cats = lex["categories"]
    stopwords = set(lex.get("stopwords", []))

    original = read_text(args.original)
    evidence_text = "\n".join(read_text(p) for p in args.evidence)
    missing = [p for p in [args.original] + args.evidence if not os.path.exists(p)]

    ev_tokens = set(content_tokens(evidence_text, stopwords)) if evidence_text else set()
    sentences = split_sentences(original)

    rows = []
    for s in sentences:
        toks = content_tokens(s["text"], stopwords)
        hits = {}
        for key, cat in cats.items():
            h = match_patterns(s["text"], cat["patterns"])
            if h:
                hits[key] = h
        has_abs = any(a in s["text"] for a in lex.get("absolutes", []))
        has_deny = any(d in s["text"] for d in lex.get("denials", []))
        if not hits and not (has_abs and has_deny):
            continue
        sup = support_ratio(toks, ev_tokens)
        protected_supported = marker_supported(hits.get("protected", []), evidence_text)
        if hits.get("protected") and sup >= 0.5 and not protected_supported:
            protected_supported = list(hits["protected"])
        hint = []
        if "scope_instruction" in hits:
            hint.append("含编辑要求/锁定线索，须先确认授权范围")
        if "protected" in hits:
            if protected_supported:
                hint.append("记录中有对应记载，倾向保留")
            else:
                hint.append("含限定词但记录未见对应记载，需人工核对")
        if "strawman" in hits or (has_abs and has_deny):
            hint.append("疑似先立后否")
        if "unsupported_doubt" in hits:
            hint.append("疑似无据疑虑" if sup < 0.35 else "疑虑对象在记录中有记载，需核对")
        if "hedge_vague" in hits:
            hint.append("疑似空泛退让" if sup < 0.35 else "退让内容在记录中有记载，需核对")
        rows.append({
            "idx": s["idx"],
            "para": s["para"],
            "text": s["text"],
            "start": s["start"],
            "end": s["end"],
            "categories": sorted(hits.keys()) or ["abs_denied"],
            "patterns": hits,
            "evidence_support": sup,
            "protected_supported": protected_supported,
            "hint": "；".join(hint),
            "_tokens": toks,
        })

    # 重复/近重复的退让句：反复削弱已有发现的典型形态
    dup_groups = []
    used = set()
    for i, a in enumerate(rows):
        if i in used:
            continue
        group = [a["idx"]]
        a_pats = set(p for p in a["patterns"].get("hedge_vague", []) if len(p) >= 6)
        for j in range(i + 1, len(rows)):
            if j in used:
                continue
            b = rows[j]
            b_pats = set(p for p in b["patterns"].get("hedge_vague", []) if len(p) >= 6)
            both_unsupported = a["evidence_support"] < 0.5 and b["evidence_support"] < 0.5
            if similarity(a["_tokens"], b["_tokens"]) >= 0.45 or ((a_pats & b_pats) and both_unsupported):
                group.append(b["idx"])
                used.add(j)
        if len(group) > 1:
            used.add(i)
            dup_groups.append(group)

    for r in rows:
        r.pop("_tokens", None)

    summary = {
        "original_chars": len(original),
        "sentences": len(sentences),
        "candidates": len(rows),
        "by_category": {},
        "evidence_chars": len(evidence_text),
        "missing_files": missing,
        "duplicate_groups": dup_groups,
    }
    for r in rows:
        for c in r["categories"]:
            summary["by_category"][c] = summary["by_category"].get(c, 0) + 1

    result = {"summary": summary, "candidates": rows}
    if args.out:
        outdir = os.path.dirname(os.path.abspath(args.out))
        if outdir and not os.path.isdir(outdir):
            os.makedirs(outdir, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)

    print("== 候选定位 ==")
    print("原稿 %d 字 / %d 句；研究记录 %d 字；候选 %d 句；缺失材料：%s"
          % (summary["original_chars"], summary["sentences"], summary["evidence_chars"],
             summary["candidates"], missing or "无"))
    print("按类别：", json.dumps(summary["by_category"], ensure_ascii=False))
    if dup_groups:
        print("近重复句组（可能是反复削弱）：", dup_groups)
    print("-")
    for r in rows[:args.max_print]:
        print("[#%d P%d] 支持度=%.2f | %s | %s" % (r["idx"], r["para"], r["evidence_support"],
                                                  "/".join(r["categories"]), r["hint"]))
        print("    %s" % r["text"])
    if len(rows) > args.max_print:
        print("... 其余 %d 条见 JSON 输出" % (len(rows) - args.max_print))
    print("-")
    print("提示：支持度低只说明记录里找不到出处，不等于可以删；支持度高也不等于必须保留，"
          "仍要按 decision-rules.md 逐条核对。")


if __name__ == "__main__":
    main()
