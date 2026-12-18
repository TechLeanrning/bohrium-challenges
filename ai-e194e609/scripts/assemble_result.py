#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Assemble /app/output/result.json (plus rewrites.md and fidelity-checklist.md)
from revisions.json, checklist.json, verification.json and optional meta.json,
then validate required fields and consistency.

Usage:
    python3 assemble_result.py --extracted extracted.json --revisions revisions.json \
        --checklist checklist.json --verification verification.json \
        --case-id C01 --out-dir /app/output [--meta meta.json]

Exit code 0 even if validation issues exist (issues are printed and written to
validation-report.json). Fix them and re-run.
"""
import argparse
import datetime
import json
import os
import re
import sys

CHECK_KEYS = [
    "scope_only_target", "numbers_units", "facts_comparison", "terms_method",
    "citations_attribution", "research_status", "claim_strength_scope",
    "locked_text", "expression_improved", "paragraph_function",
]


def read_json(path, default=None):
    if path and os.path.exists(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except Exception as e:
            print("WARN: cannot parse %s: %s" % (path, e))
    return default


def detect_language(text):
    zh = len(re.findall(r"[\u4e00-\u9fff]", text or ""))
    en = len(re.findall(r"[A-Za-z]{2,}", text or ""))
    if zh >= en:
        return "zh"
    return "en"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--extracted", required=True)
    ap.add_argument("--revisions", required=True)
    ap.add_argument("--checklist", required=True)
    ap.add_argument("--verification", required=True)
    ap.add_argument("--case-id", default="")
    ap.add_argument("--meta", default=None)
    ap.add_argument("--out-dir", default="/app/output")
    args = ap.parse_args()

    doc = read_json(args.extracted) or {}
    rev = read_json(args.revisions) or {}
    chk = read_json(args.checklist) or {}
    ver = read_json(args.verification) or {}
    meta = read_json(args.meta) or {}

    tmap = {t["id"]: t for t in doc.get("targets", [])}
    case_id = args.case_id or rev.get("case_id") or doc.get("case_id") or "unknown"

    rlist = rev.get("targets", [])
    if isinstance(rlist, dict):
        rlist = [dict(v, id=k) for k, v in rlist.items()]
    rmap = {r.get("id"): r for r in rlist if r.get("id")}

    clist = chk.get("items", chk.get("fidelity_checklist", []))
    if isinstance(clist, dict):
        clist = [dict(v, id=k) for k, v in clist.items()]
    cmap = {c.get("id"): c for c in clist if c.get("id")}

    issues = []
    replacements = []
    for tid, t in tmap.items():
        r = rmap.get(tid)
        if not r:
            issues.append("missing replacement for %s" % tid)
            continue
        original = t.get("text", "")
        revised = (r.get("revised") or "").strip("\n")
        action = (r.get("action") or "").strip().lower()
        rationale = (r.get("rationale") or r.get("keep_reason") or "").strip()
        pp = r.get("protected_points") or []
        rr = r.get("residual_risks") or []
        if action not in ("keep", "light_edit", "rewrite"):
            issues.append("%s: action must be keep/light_edit/rewrite (got %r)" % (tid, action))
        if not revised:
            issues.append("%s: revised text is empty" % tid)
        if not rationale:
            issues.append("%s: rationale/keep_reason is empty" % tid)
        if not pp:
            issues.append("%s: protected_points is empty" % tid)
        if isinstance(pp, list):
            normalized_pp = []
            for p in pp:
                if isinstance(p, str):
                    normalized_pp.append({"type": "other", "detail": p})
                elif isinstance(p, dict):
                    normalized_pp.append(p)
            pp = normalized_pp
        replacements.append({
            "id": tid,
            "paragraph_indices": t.get("paragraph_indices", []),
            "action": action,
            "original": original,
            "revised": revised,
            "rationale": rationale,
            "protected_points": pp,
            "residual_risks": rr if isinstance(rr, list) else [str(rr)],
        })
    for tid in rmap:
        if tid not in tmap:
            issues.append("extra replacement id not in targets: %s" % tid)

    checklist = []
    for tid in tmap:
        c = cmap.get(tid)
        if not c:
            issues.append("missing fidelity_checklist item for %s" % tid)
            checklist.append({"id": tid, "checks": {k: False for k in CHECK_KEYS},
                              "status": "needs_review", "notes": "missing item"})
            continue
        checks = c.get("checks") or {}
        full_checks = {k: bool(checks.get(k)) for k in CHECK_KEYS}
        for k in checks:
            if k not in full_checks:
                full_checks[k] = bool(checks[k])
        stat = c.get("status") or ("pass" if all(full_checks.get(k) for k in CHECK_KEYS) else "needs_review")
        notes = c.get("notes", "")
        if stat == "pass" and not all(full_checks.get(k) for k in CHECK_KEYS):
            issues.append("%s: checklist status=pass but some checks are false" % tid)
        checklist.append({"id": tid, "checks": full_checks, "status": stat, "notes": notes})

    # cross-check verification errors
    ver_targets = (ver.get("targets") or {})
    unresolved = []
    for tid, v in ver_targets.items():
        errs = v.get("errors") or []
        if errs:
            unresolved.append({"id": tid, "errors": errs})
            c = next((x for x in checklist if x["id"] == tid), None)
            if c and c.get("status") == "pass":
                issues.append("%s: verification has ERRORs but checklist status is pass" % tid)
    for tid in (ver.get("missing_ids") or []):
        issues.append("verification reports missing id: %s" % tid)

    # evidence
    evidence = meta.get("evidence")
    if not evidence:
        evidence = []
        for tid, t in tmap.items():
            loc = "¶" + ",".join(map(str, t.get("paragraph_indices", [])))
            evidence.append({"target_id": tid, "type": "location",
                             "locator": loc, "content": "目标段 " + tid + "（原文位置 " + loc + "）"})
            for c in t.get("comments", []):
                evidence.append({"target_id": tid, "type": "comment",
                                 "locator": "comment id=" + str(c.get("id")),
                                 "content": c.get("text", "")})
        for d in doc.get("directives", []):
            evidence.append({"target_id": "", "type": "directive",
                             "locator": "¶%d" % d.get("paragraph_index", 0),
                             "content": d.get("text", "")})

    uncertainties = meta.get("uncertainties")
    if uncertainties is None:
        uncertainties = []
        for u in unresolved:
            uncertainties.append("核验脚本仍报错 %s: %s" % (u["id"], "; ".join(u["errors"])))
        for w in doc.get("warnings", []):
            uncertainties.append("文档解析提示: " + w)
    elif not isinstance(uncertainties, list):
        uncertainties = [uncertainties]

    status = meta.get("status")
    if not isinstance(status, dict):
        if isinstance(status, str) and status:
            status = {"code": status, "reason": ""}
        else:
            code = "success" if not issues and not unresolved and len(replacements) == len(tmap) else "partial"
            reason = ""
            if code == "partial":
                parts = []
                if issues:
                    parts.append("存在 %d 项交付校验问题" % len(issues))
                if unresolved:
                    parts.append("存在未解决的保真核验错误")
                reason = "；".join(parts)
            status = {"code": code, "reason": reason}
    if status.get("code") == "success" and (issues or unresolved):
        issues.append("status.code=success but validation issues/unresolved verification errors exist")

    result = {
        "case_id": case_id,
        "result": {
            "language": detect_language(" ".join(t.get("text", "") for t in tmap.values())),
            "replacements": replacements,
            "fidelity_checklist": checklist,
        },
        "evidence": evidence,
        "status": status,
        "uncertainties": uncertainties,
    }

    os.makedirs(args.out_dir, exist_ok=True)
    rpath = os.path.join(args.out_dir, "result.json")
    json.dump(result, open(rpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # human-readable rewrites
    lines = ["# 逐段替换稿（%s）" % case_id, "",
             "说明：每条 `revised` 为可直接替换原稿对应编号段落的成稿；未编号段落不在编辑范围。", ""]
    for r in replacements:
        lines.append("## %s（%s）" % (r["id"], r["action"]))
        lines.append("")
        lines.append("**原文**")
        lines.append("")
        lines.append("\n".join("> " + x for x in (r["original"] or "").splitlines()))
        lines.append("")
        lines.append("**替换稿**")
        lines.append("")
        lines.append("\n".join("> " + x for x in (r["revised"] or "").splitlines()))
        lines.append("")
        lines.append("**修改说明**：" + (r["rationale"] or ""))
        lines.append("")
        if r.get("residual_risks"):
            lines.append("**残留风险/待复核**：" + "；".join(map(str, r["residual_risks"])))
            lines.append("")
    open(os.path.join(args.out_dir, "rewrites.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    # checklist markdown
    hdr = "| ID | action | 范围 | 数字 | 事实 | 术语 | 引文 | 状态 | 力度 | 锁定 | 表达 | 段落功能 | 结论 | 备注 |"
    sep = "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"
    rows = [hdr, sep]
    rmap2 = {r["id"]: r for r in replacements}
    for c in checklist:
        ch = c["checks"]
        b = lambda k: "✓" if ch.get(k) else "✗"
        act = rmap2.get(c["id"], {}).get("action", "")
        rows.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            c["id"], act, b("scope_only_target"), b("numbers_units"), b("facts_comparison"),
            b("terms_method"), b("citations_attribution"), b("research_status"),
            b("claim_strength_scope"), b("locked_text"), b("expression_improved"),
            b("paragraph_function"), c.get("status", ""), (c.get("notes", "") or "").replace("|", "/")))
    open(os.path.join(args.out_dir, "fidelity-checklist.md"), "w", encoding="utf-8").write(
        "# 保真核对表（%s）\n\n%s\n" % (case_id, "\n".join(rows)))
    if ver:
        json.dump(ver, open(os.path.join(args.out_dir, "verification.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)

    validation = {"case_id": case_id, "issues": issues, "unresolved_verification_errors": unresolved,
                  "target_count": len(tmap), "replacement_count": len(replacements),
                  "status": status}
    json.dump(validation, open(os.path.join(args.out_dir, "validation-report.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    print("OK: wrote %s" % rpath)
    print("Targets: %d | replacements: %d | status: %s" % (len(tmap), len(replacements), status.get("code")))
    print("Issues: %d | unresolved verification errors: %d" % (len(issues), len(unresolved)))
    for i in issues:
        print("ISSUE:", i)
    for u in unresolved:
        print("VER-ERROR %s: %s" % (u["id"], "; ".join(u["errors"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())