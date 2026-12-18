#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""改后核验：检查修订稿有没有丢数据、删掉必要限定、凭空新增主张，或留下未处理的防御性表达。

这是自查工具，不代替人工判断：报告里的每一条都要回到材料核对后再决定改不改。
只依赖 Python 标准库。

用法：
  python3 scripts/verify_revision.py --original /input/materials/original.txt \
      --revised work/revised.txt --evidence /input/materials/evidence.md \
      --locked work/locked.txt --out work/verify.json

--locked 可选：每行一段必须逐字保留的原文（授权锁定范围）。
"""
import argparse
import json
import os
import re
import sys

SENT_END = "。！？；!?;"
CJK = r"\u4e00-\u9fff"
NUM_RE = re.compile(r"\d+(?:\.\d+)?\s?(?:%|％|倍|例|人|名|次|天|周|月|年|小时|分钟|秒|mg|kg|ml|mL|mm|cm|μm|nm|kg/m2|mmHg)?")


def read_text(path):
    if not path:
        return ""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError as exc:
        sys.stderr.write("warn: cannot read %s (%s)\n" % (path, exc))
        return ""


def load_lexicon(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def split_sentences(text):
    out = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        buf = ""
        for ch in line:
            buf += ch
            if ch in SENT_END:
                seg = buf.strip()
                if seg:
                    out.append(seg)
                buf = ""
        seg = buf.strip()
        if seg:
            out.append(seg)
    return out


def content_tokens(text, stopwords):
    toks = []
    for m in re.finditer(r"\d+(?:\.\d+)?%?", text):
        toks.append(m.group(0))
    for m in re.finditer(r"[A-Za-z][A-Za-z\-]{1,}", text):
        toks.append(m.group(0).lower())
    for run in re.findall("[%s]+" % CJK, text):
        for i in range(len(run) - 1):
            bg = run[i:i + 2]
            if bg not in stopwords:
                toks.append(bg)
    return toks


def similarity(a, b):
    if not a or not b:
        return 0.0
    sa, sb = set(a), set(b)
    return len(sa & sb) / float(len(sa | sb))


def best_match(tokens, pool):
    best, arg = 0.0, None
    for i, other in enumerate(pool):
        s = similarity(tokens, other)
        if s > best:
            best, arg = s, i
    return round(best, 3), arg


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
    ap.add_argument("--revised", required=True)
    ap.add_argument("--evidence", action="append", default=[])
    ap.add_argument("--locked", default="")
    ap.add_argument("--lexicon", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources", "lexicon.json"))
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    lex = load_lexicon(args.lexicon)
    cats = lex["categories"]
    stopwords = set(lex.get("stopwords", []))

    original = read_text(args.original)
    revised = read_text(args.revised)
    evidence = "\n".join(read_text(p) for p in args.evidence)

    o_sents = split_sentences(original)
    r_sents = split_sentences(revised)
    o_tok = [content_tokens(s, stopwords) for s in o_sents]
    r_tok = [content_tokens(s, stopwords) for s in r_sents]
    ev_tokens = set(content_tokens(evidence, stopwords)) if evidence else set()

    report = {"stats": {}, "data_loss": [], "data_added": [], "protected_dropped": [],
              "new_claims": [], "residual": [], "locked": [], "notes": []}

    report["stats"] = {
        "original_chars": len(original), "revised_chars": len(revised),
        "original_sentences": len(o_sents), "revised_sentences": len(r_sents),
        "char_ratio": round(len(revised) / float(len(original) or 1), 3),
    }

    # 1) 数值与单位
    o_nums = [m.group(0).strip() for m in NUM_RE.finditer(original)]
    r_nums = [m.group(0).strip() for m in NUM_RE.finditer(revised)]
    o_set, r_set = set(o_nums), set(r_nums)
    for n in sorted(o_set - r_set):
        report["data_loss"].append({"value": n})
    for n in sorted(r_set - o_set):
        report["data_added"].append({"value": n})

    # 2) 必要限定是否被删（整句丢失或句内限定词消失都要提示）
    for i, s in enumerate(o_sents):
        hits = [p for p in cats["protected"]["patterns"] if re.search(p, s)]
        if not hits:
            continue
        supported = marker_supported(hits, evidence)
        if not supported and ev_tokens and o_tok[i]:
            ratio = sum(1 for t in o_tok[i] if t in ev_tokens) / float(len(o_tok[i]))
            if ratio >= 0.5:
                supported = hits
        if not supported:
            continue
        sim, arg = best_match(o_tok[i], r_tok)
        missing = [p for p in supported if not re.search(p, revised)]
        if sim < 0.4:
            report["protected_dropped"].append({
                "kind": "整句可能已删除",
                "original_sentence": s,
                "patterns": supported,
                "best_similarity": sim})
        elif missing:
            report["protected_dropped"].append({
                "kind": "句内限定可能已丢失",
                "original_sentence": s,
                "patterns": missing,
                "best_similarity": sim})

    # 3) 新增主张
    for i, s in enumerate(r_sents):
        sim, arg = best_match(r_tok[i], o_tok)
        sup = 0.0
        if ev_tokens and r_tok[i]:
            sup = round(sum(1 for t in r_tok[i] if t in ev_tokens) / float(len(r_tok[i])), 3)
        if sim < 0.3 and sup < 0.3 and len(r_tok[i]) >= 6:
            report["new_claims"].append({
                "revised_sentence": s, "similarity_to_original": sim, "evidence_support": sup})

    # 4) 仍然存在的防御性表达
    for i, s in enumerate(r_sents):
        for key in ("hedge_vague", "strawman", "unsupported_doubt"):
            hits = [p for p in cats[key]["patterns"] if re.search(p, s)]
            if hits:
                sup = 0.0
                if ev_tokens and r_tok[i]:
                    sup = round(sum(1 for t in r_tok[i] if t in ev_tokens) / float(len(r_tok[i])), 3)
                report["residual"].append({
                    "revised_sentence": s, "category": key, "patterns": hits, "evidence_support": sup})

    # 5) 锁定范围
    if args.locked and os.path.exists(args.locked):
        for line in read_text(args.locked).splitlines():
            frag = line.strip()
            if not frag or frag.startswith("#"):
                continue
            ok = frag in revised
            report["locked"].append({"fragment": frag, "present_verbatim": ok})

    if not evidence:
        report["notes"].append("未提供研究记录，无法判断限定是否有据；请人工逐条核对。")
    if report["stats"]["char_ratio"] < 0.6:
        report["notes"].append("修订稿字数明显少于原稿（%.2f），请确认没有整段删除必要内容。"
                               % report["stats"]["char_ratio"])

    if args.out:
        outdir = os.path.dirname(os.path.abspath(args.out))
        if outdir and not os.path.isdir(outdir):
            os.makedirs(outdir, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=2)

    print("== 改后核验 ==")
    print("原稿 %d 字/%d 句 → 修订稿 %d 字/%d 句（比例 %.2f）" % (
        report["stats"]["original_chars"], report["stats"]["original_sentences"],
        report["stats"]["revised_chars"], report["stats"]["revised_sentences"],
        report["stats"]["char_ratio"]))
    print("数值丢失 %d 项；新增数值 %d 项；可能删除的必要限定 %d 句；疑似新增主张 %d 句；残留防御性表达 %d 句；锁定片段 %d 项"
          % (len(report["data_loss"]), len(report["data_added"]), len(report["protected_dropped"]),
             len(report["new_claims"]), len(report["residual"]), len(report["locked"])))
    print("-")
    for item in report["data_loss"][:20]:
        print("[数据丢失?] %s" % item["value"])
    for item in report["data_added"][:20]:
        print("[新增数值?] %s" % item["value"])
    for item in report["protected_dropped"][:20]:
        print("[必要限定可能被动?·%s] %s" % (item.get("kind", ""), item["original_sentence"]))
        if item.get("patterns"):
            print("    缺失的限定模式：%s" % "、".join(item["patterns"]))
    for item in report["new_claims"][:20]:
        print("[疑似新增主张?] (相似度 %.2f/记录支持 %.2f) %s"
              % (item["similarity_to_original"], item["evidence_support"], item["revised_sentence"]))
    for item in report["residual"][:25]:
        print("[残留·%s] (记录支持 %.2f) %s" % (item["category"], item["evidence_support"], item["revised_sentence"]))
    for item in report["locked"]:
        if not item["present_verbatim"]:
            print("[锁定片段被改动!] %s" % item["fragment"])
    for note in report["notes"]:
        print("[提示] %s" % note)
    print("-")
    print("逐条回到材料核对：确认无误的条目在交付说明里写明原因，不要为了清零报告而改稿。")


if __name__ == "__main__":
    main()
