#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render a human-readable report.md from result.json.

Usage:
    python3 render_report.py --result /app/output/result.json \
        [--mode audit_citation|audit_logic|multidoc] [--out /app/output/report.md]
"""
import argparse
import csv
import json
import os
import sys

DEFAULT_MODE = "audit_citation"
SEV_ORDER = {"critical": 0, "major": 1, "moderate": 2, "minor": 3, "suggestion": 4}
SEV_ZH = {"critical": "严重", "major": "重要", "moderate": "中等", "minor": "轻微", "suggestion": "建议"}


def cell(s):
    return str(s if s is not None else "").replace("|", "/").replace("\n", " ")


def render_audit(res, mode):
    r = res.get("result", {}) or {}
    ov = r.get("overall", {}) or {}
    lines = ["# 审查报告（%s）" % res.get("case_id", ""), ""]
    lines.append("**总体结论**：" + (ov.get("summary") or ""))
    lines.append("")
    if ov.get("verdict"):
        lines.append("- verdict: `%s`" % ov["verdict"])
    if ov.get("main_claims"):
        lines.append("- 主要主张/核查对象：")
        for c in ov["main_claims"]:
            if isinstance(c, dict):
                tag = " / ".join(str(x) for x in (c.get("claim_id"), c.get("claim_type"), c.get("strength")) if x)
                lines.append("  - [%s] %s（%s）" % (tag, c.get("text", ""), c.get("location", "")))
            else:
                lines.append("  - %s" % c)
    lines.append("")
    if ov.get("source_reliability_summary"):
        lines.append("- **来源可靠性/版本说明**：" + str(ov["source_reliability_summary"]))
        lines.append("")
    sources = r.get("sources") or []
    if sources:
        lines.append("## 来源与版本登记（%d 项）" % len(sources))
        lines.append("")
        lines.append("| document_id | 角色 | study_id | 版本类型 | 版本标识 | 被稿件引用 | 备注 |")
        lines.append("|---|---|---|---|---|---|---|")
        for s in sources:
            if not isinstance(s, dict):
                continue
            lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (
                cell(s.get("document_id")), cell(s.get("source_role")), cell(s.get("study_id")),
                cell(s.get("version_type")), cell(s.get("version_identifier")),
                cell(s.get("is_cited_by_manuscript")), cell(s.get("notes"))))
        lines.append("")
    claims = r.get("claim_checks") or []
    if claims:
        lines.append("## 主张—来源核验台账（%d 条）" % len(claims))
        lines.append("")
        lines.append("| claim_id | 主张（稿件位置） | 被引来源 | 支持判定 | 版本比对 | 建议 |")
        lines.append("|---|---|---|---|---|---|")
        for c in claims:
            if not isinstance(c, dict):
                continue
            ml = c.get("manuscript_location") or {}
            loc_s = "%s %s" % (ml.get("section") or "", ml.get("paragraph_id") or "")
            lines.append("| %s | %s（%s） | %s | %s | %s | %s |" % (
                cell(c.get("claim_id")), cell((c.get("claim_text") or "")[:60]), cell(loc_s.strip()),
                cell(", ".join(c.get("cited_source_ids") or [])), cell(c.get("support_status")),
                cell((c.get("version_checked") or "")[:50]), cell(c.get("recommendation_status"))))
        lines.append("")
        for c in claims:
            if not isinstance(c, dict):
                continue
            st = c.get("support_status")
            if st == "fully_supported":
                continue
            ml = c.get("manuscript_location") or {}
            lines.append("### %s [%s]" % (c.get("claim_id"), st))
            lines.append("- **稿件原文**（%s %s）：> %s" % (
                ml.get("document_id") or "-", ml.get("paragraph_id") or "-", ml.get("quote") or ""))
            lines.append("- **解释**：%s" % (c.get("explanation") or ""))
            for e in c.get("evidence_quotes") or []:
                if isinstance(e, dict):
                    lines.append("  - 来源证据 [%s %s]：> %s（%s）" % (
                        e.get("document_id") or "-", e.get("paragraph_id") or e.get("page") or "-",
                        e.get("quote") or "", e.get("note") or ""))
                elif isinstance(e, str):
                    lines.append("  - 来源证据：> %s" % e)
            if c.get("finding_id"):
                lines.append("- **关联问题**：%s" % c.get("finding_id"))
            lines.append("")
    cov = r.get("coverage", {}) or {}
    if cov:
        lines.append("## 覆盖范围")
        lines.append("- 已检查检查项：" + ("、".join(cov.get("facets_checked") or []) or "未列"))
        lines.append("- 已检查章节：" + ("、".join(cov.get("sections_checked") or []) or "未列"))
        nc = cov.get("not_checked") or []
        if nc:
            lines.append("- 未检查/受限项：")
            for x in nc:
                if isinstance(x, dict):
                    lines.append("  - %s：%s" % (x.get("facet", ""), x.get("reason", "")))
                else:
                    lines.append("  - %s" % x)
        lines.append("")
    findings = sorted(r.get("findings") or [], key=lambda f: SEV_ORDER.get(f.get("severity"), 9))
    lines.append("## 问题清单（共 %d 条）" % len(findings))
    lines.append("")
    lines.append("| ID | 严重度 | 类型 | 检查项 | 位置 | 问题摘要 |")
    lines.append("|---|---|---|---|---|---|")
    for f in findings:
        loc = f.get("location") or {}
        loc_s = "%s %s" % (loc.get("section") or "", loc.get("paragraph_id") or "")
        lines.append("| %s | %s | %s | %s | %s | %s |" % (
            cell(f.get("id")), cell(SEV_ZH.get(f.get("severity"), f.get("severity"))),
            cell(f.get("type")), cell(f.get("facet")), cell(loc_s.strip()),
            cell((f.get("issue") or "")[:70])))
    lines.append("")
    for f in findings:
        loc = f.get("location") or {}
        lines.append("### %s [%s / %s / %s]" % (
            f.get("id"), SEV_ZH.get(f.get("severity"), f.get("severity")),
            f.get("type"), f.get("facet")))
        lines.append("")
        lines.append("- **位置**：%s；段落 %s；句 %s" % (
            loc.get("section") or "-", loc.get("paragraph_id") or "-", loc.get("sentence_id") or "-"))
        lines.append("- **原文**：> %s" % (f.get("quote") or ""))
        lines.append("- **问题**：%s" % (f.get("issue") or ""))
        lines.append("- **依据**：%s" % (f.get("evidence") or ""))
        lines.append("- **影响**：%s" % (f.get("impact") or ""))
        lines.append("- **严重度依据**：%s" % (f.get("severity_rationale") or ""))
        sug = f.get("suggestion") or {}
        if isinstance(sug, dict):
            lines.append("- **修改建议**（%s → %s）：%s" % (
                sug.get("action", ""), sug.get("target", ""),
                sug.get("revision_text") or sug.get("steps") or ""))
            lines.append("- **核对方式**：%s" % (sug.get("verification") or ""))
        else:
            lines.append("- **修改建议**：%s" % sug)
        lines.append("- **置信度/状态**：%s / %s" % (f.get("confidence"), f.get("status")))
        lines.append("")
    ev = res.get("evidence") or []
    if ev:
        lines.append("## 证据索引")
        for e in ev:
            if isinstance(e, dict):
                lines.append("- [%s] %s：%s" % (e.get("type", ""), e.get("locator", ""), e.get("content", "")))
            else:
                lines.append("- %s" % e)
        lines.append("")
    st = res.get("status") or {}
    lines.append("## 运行状态")
    lines.append("- code: `%s` %s" % (st.get("code"), st.get("reason") or ""))
    unc = res.get("uncertainties") or []
    if unc:
        lines.append("")
        lines.append("## 不确定性与待复核")
        for u in unc:
            lines.append("- " + (u if isinstance(u, str) else json.dumps(u, ensure_ascii=False)))
    return "\n".join(lines) + "\n"


def render_multidoc(res, mode):
    r = res.get("result", {}) or {}
    lines = ["# 多文档比较与整合报告（%s）" % res.get("case_id", ""), ""]
    wo = r.get("workorder_summary") or r.get("workorder") or {}
    if wo:
        lines.append("## 任务/比较问题")
        lines.append(json.dumps(wo, ensure_ascii=False, indent=1) if not isinstance(wo, str) else wo)
        lines.append("")
    docs = r.get("documents") or []
    lines.append("## 纳入文献（%d 篇）" % len(docs))
    lines.append("")
    lines.append("| document_id | 标题/研究 | 类型 | 条件/备注 |")
    lines.append("|---|---|---|---|")
    for d in docs:
        lines.append("| %s | %s | %s | %s |" % (
            cell(d.get("source_document_id") or d.get("document_id")), cell(d.get("title")),
            cell(d.get("study_type") or d.get("type")), cell(d.get("notes") or d.get("remarks") or "")))
    lines.append("")
    matrix = r.get("comparison_matrix") or []
    lines.append("## 共同字段比较矩阵")
    lines.append("")
    for row in matrix:
        lines.append("### 字段：%s" % row.get("field", ""))
        lines.append("- 共同定义：%s" % (row.get("definition") or ""))
        lines.append("")
        lines.append("| document_id | 取值 | 单位/条件 | 定位 | 原文短引 |")
        lines.append("|---|---|---|---|---|")
        for v in row.get("values") or []:
            rep = "" if v.get("reported") is not False else "（未报告）"
            lines.append("| %s | %s%s | %s | %s | %s |" % (
                cell(v.get("source_document_id") or v.get("document_id")),
                cell(v.get("value")), rep,
                cell(v.get("unit") or v.get("comparison_condition") or v.get("condition") or ""),
                cell(v.get("paragraph_id") or v.get("source_locator") or v.get("locator") or ""),
                cell(v.get("quote") or v.get("note") or "")))
        lines.append("")
    lines.append("## 可比性判断（先对齐，再合并/不合并）")
    lines.append("")
    lines.append("| 维度 | 判断 | 可比组 | 不可比 | 理由 |")
    lines.append("|---|---|---|---|---|")
    for c in r.get("comparability_assessment") or []:
        groups = "; ".join("+".join(g if isinstance(g, list) else [g]) for g in (c.get("comparable_groups") or []))
        lines.append("| %s | %s | %s | %s | %s |" % (
            cell(c.get("dimension")), cell(c.get("decision")), cell(groups),
            cell(", ".join(c.get("noncomparable") or [])), cell(c.get("reason") or "")))
    lines.append("")
    syn = r.get("synthesis") or {}
    lines.append("## 综合：一致、冲突与未报告")
    lines.append("")
    lines.append("### 一致性结论")
    for a in syn.get("agreements") or []:
        if isinstance(a, dict):
            lines.append("- %s（依据：%s）" % (a.get("statement") or a.get("claim") or "",
                                             ", ".join(a.get("source_document_ids") or a.get("sources") or [])))
        else:
            lines.append("- %s" % a)
    lines.append("")
    lines.append("### 冲突与归因")
    for c in syn.get("conflicts") or []:
        lines.append("- **%s**（status=%s, attribution=%s）：%s" % (
            c.get("topic") or c.get("claim"), c.get("status"), c.get("attribution"), c.get("explanation")))
        for p in c.get("positions") or []:
            lines.append("  - %s：%s（%s）" % (p.get("source_document_id"), p.get("position"),
                                              p.get("locator") or p.get("paragraph_id") or ""))
    lines.append("")
    lines.append("### 未报告/不可得")
    for u in syn.get("unreported") or []:
        lines.append("- " + (u if isinstance(u, str) else json.dumps(u, ensure_ascii=False)))
    lines.append("")
    st = res.get("status") or {}
    lines.append("## 运行状态")
    lines.append("- code: `%s` %s" % (st.get("code"), st.get("reason") or ""))
    unc = res.get("uncertainties") or []
    if unc:
        lines.append("")
        lines.append("## 不确定性与边界")
        for u in unc:
            lines.append("- " + (u if isinstance(u, str) else json.dumps(u, ensure_ascii=False)))
    return "\n".join(lines) + "\n"



def export_matrix_csv(res, out_dir):
    r = res.get("result", {}) or {}
    path = os.path.join(out_dir, "comparison_matrix.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["field", "field_definition", "source_document_id", "value", "unit",
                    "comparison_condition", "paragraph_id", "source_locator", "reported", "quote_or_note"])
        for row in r.get("comparison_matrix") or []:
            for v in row.get("values") or []:
                rep = v.get("reported", True)
                if v.get("status") in ("not_reported", "unreported"):
                    rep = False
                w.writerow([row.get("field", ""), row.get("definition", ""),
                            v.get("source_document_id") or v.get("document_id") or "",
                            v.get("value", ""), v.get("unit", ""),
                            v.get("comparison_condition") or v.get("condition") or "",
                            v.get("paragraph_id", ""), v.get("source_locator") or v.get("locator") or "",
                            "true" if rep is not False else "false",
                            v.get("quote") or v.get("note") or v.get("reason") or ""])
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--result", required=True)
    ap.add_argument("--mode", default=DEFAULT_MODE)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    try:
        res = json.load(open(args.result, encoding="utf-8"))
    except Exception as e:
        print("ERROR: cannot read result.json: %s" % e)
        return 2
    text = render_multidoc(res, args.mode) if args.mode == "multidoc" else render_audit(res, args.mode)
    out = args.out or os.path.join(os.path.dirname(os.path.abspath(args.result)), "report.md")
    open(out, "w", encoding="utf-8").write(text)
    print("OK: wrote %s (%d chars)" % (out, len(text)))
    if args.mode == "multidoc":
        try:
            p = export_matrix_csv(res, os.path.dirname(os.path.abspath(out)))
            print("OK: wrote %s" % p)
        except Exception as e:
            print("WARN: could not write comparison_matrix.csv: %s" % e)
    return 0


if __name__ == "__main__":
    sys.exit(main())