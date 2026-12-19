#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate /app/output/result.json against the output contract of this skill.

Usage:
    python3 validate_result.py --result /app/output/result.json \
        --index /app/work/index/index.json [--quote-check ...] [--mode ...] \
        [--out /app/work/validation-report.json]

Exit code 0 even when issues are found; fix reported issues and re-run.
"""
import argparse
import json
import os
import re
import sys

DEFAULT_MODE = "audit_citation"  # audit_citation | audit_logic | multidoc

AUDIT_FACETS = ["factual_verification", "citation_support", "method_design",
                "statistics_reporting", "argument_chain", "academic_norm"]
LOGIC_EXTRA = ["cross_section_consistency"]
TYPES = ["factual_error", "insufficient_evidence", "norm_violation", "suggestion"]
SEVERITIES = ["critical", "major", "moderate", "minor", "suggestion"]
SUGGESTION_ACTIONS = ["replace_sentence", "add_evidence", "soften_claim", "fix_citation",
                      "add_limit", "correct_number", "add_definition", "delete_sentence",
                      "restructure", "other"]
VAGUE = ["加强论证", "补充论证", "进一步完善", "进一步研究", "加强逻辑", "提升严谨性",
         "建议进一步", "有待深入", "需要更多研究", "strengthen the argument", "more evidence is needed"]
STATUS_CODES = ["success", "partial", "unable_to_determine", "refused", "failed"]
CONFLICT_ATTR = ["sample", "method", "condition", "metric", "reporting", "unresolved"]
DECISIONS = ["comparable", "partially_comparable", "not_comparable", "not_reported", "not_applicable"]
SOURCE_TYPES = ["preprint", "published", "accepted_manuscript", "correction", "erratum",
                "retraction", "supplement", "dataset", "other"]
CLAIM_STATUS = ["fully_supported", "partially_supported", "unsupported", "conflicting",
                "insufficient_evidence", "unverifiable"]
REVIEW_ACTIONS = ["none", "rewrite", "add_evidence", "cannot_determine"]


def load(path):
    if path and os.path.exists(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except Exception as e:
            return {"__error__": str(e)}
    return None


def non_empty(s, minlen=1):
    return isinstance(s, str) and len(s.strip()) >= minlen


def check_common(res, issues, warns):
    if not isinstance(res, dict):
        issues.append("result.json root is not an object")
        return
    for k in ("case_id", "result", "evidence", "status", "uncertainties"):
        if k not in res:
            issues.append("missing outer field: %s" % k)
    if not non_empty(res.get("case_id")):
        issues.append("case_id is empty")
    if not isinstance(res.get("evidence"), list) or not res.get("evidence"):
        issues.append("outer evidence must be a non-empty list")
    st = res.get("status")
    if not isinstance(st, dict):
        issues.append("status must be an object {code, reason}")
    else:
        if st.get("code") not in STATUS_CODES:
            issues.append("status.code invalid: %r" % st.get("code"))
        if st.get("code") != "success" and not non_empty(st.get("reason", "")):
            issues.append("status.reason must explain non-success status")
    if not isinstance(res.get("uncertainties"), list):
        issues.append("uncertainties must be a list")


def check_quote_report(qc, issues, warns):
    if not qc:
        return
    if "__error__" in qc:
        issues.append("cannot parse quote-check file: %s" % qc["__error__"])
        return
    for e in qc.get("entries", []):
        if e.get("status") == "missing":
            issues.append("quote not found in source (%s): %s" % (e.get("path"), e.get("quote", "")[:60]))
        elif e.get("status") == "too_short":
            warns.append("very short quote (%s): %s" % (e.get("path"), e.get("quote", "")))
        if e.get("locator_mismatch"):
            warns.append("paragraph locator mismatch (%s): %s" % (e.get("path"), e.get("note", "")))


def check_citation_extras(r, issues, warns):
    """Citation/fact audit requires a source-version register and a claim-by-claim ledger."""
    sources = r.get("sources")
    if not isinstance(sources, list) or not sources:
        issues.append("result.sources must be a non-empty list (one entry per manuscript/cited source/version)")
    else:
        seen_src = set()
        for i, s in enumerate(sources):
            if not isinstance(s, dict):
                issues.append("sources[%d] is not an object" % i)
                continue
            did = s.get("document_id")
            if not non_empty(did):
                issues.append("sources[%d] missing document_id" % i)
            elif did in seen_src:
                issues.append("duplicate source document_id: %s" % did)
            seen_src.add(did)
            if s.get("version_type") not in SOURCE_TYPES:
                issues.append("sources[%d] version_type invalid: %r" % (i, s.get("version_type")))
            if not non_empty(s.get("study_id", "")) and not non_empty(s.get("source_role", "")):
                warns.append("sources[%d] has neither study_id nor source_role" % i)

    claims = r.get("claim_checks")
    if not isinstance(claims, list) or not claims:
        issues.append("result.claim_checks must be a non-empty list of claim-by-claim verification entries")
        claims = []
    seen_c = set()
    for i, c in enumerate(claims):
        tag = c.get("claim_id") if isinstance(c, dict) and non_empty(c.get("claim_id")) else "claim_checks[%d]" % i
        if not isinstance(c, dict):
            issues.append("claim_checks[%d] is not an object" % i)
            continue
        for k in ("claim_id", "claim_text", "manuscript_location", "cited_source_ids",
                  "support_status", "explanation", "evidence_quotes", "version_checked",
                  "recommendation_status"):
            if k not in c:
                issues.append("%s missing field: %s" % (tag, k))
        cid = c.get("claim_id")
        if not non_empty(cid):
            issues.append("claim_checks[%d] missing claim_id" % i)
        elif cid in seen_c:
            issues.append("duplicate claim_id: %s" % cid)
        seen_c.add(cid)
        if not non_empty(c.get("claim_text", ""), 10):
            issues.append("%s claim_text missing/too short" % tag)
        ml = c.get("manuscript_location")
        if not isinstance(ml, dict) or not non_empty(ml.get("quote", ""), 6):
            issues.append("%s manuscript_location must be an object with an exact quote (>=6 chars)" % tag)
        csrc = c.get("cited_source_ids")
        if not isinstance(csrc, list) or not csrc or not all(non_empty(x) for x in csrc):
            issues.append("%s cited_source_ids must be a non-empty list of source document ids" % tag)
        st = c.get("support_status")
        if st not in CLAIM_STATUS:
            issues.append("%s support_status invalid: %r" % (tag, st))
        if not non_empty(c.get("explanation", ""), 15):
            issues.append("%s explanation missing/too short" % tag)
        if not non_empty(c.get("version_checked", ""), 3):
            issues.append("%s version_checked missing (name the version(s)/document ids compared)" % tag)
        eq = c.get("evidence_quotes")
        if not isinstance(eq, list):
            issues.append("%s evidence_quotes must be a list" % tag)
            eq = []
        if st in ("fully_supported", "partially_supported", "unsupported", "conflicting") and not eq:
            issues.append("%s support_status=%s requires at least one evidence_quote from the cited source" % (tag, st))
        for j, e in enumerate(eq):
            if isinstance(e, str):
                if len(e.strip()) < 6:
                    issues.append("%s evidence_quotes[%d] too short" % (tag, j))
                warns.append("%s evidence_quotes[%d] is a bare string; use {document_id, quote, note}" % (tag, j))
            elif not isinstance(e, dict):
                issues.append("%s evidence_quotes[%d] must be an object or string" % (tag, j))
            else:
                if not non_empty(e.get("quote", ""), 6):
                    issues.append("%s evidence_quotes[%d] missing exact quote" % (tag, j))
                if not non_empty(e.get("document_id", "")):
                    warns.append("%s evidence_quotes[%d] missing document_id (version-specific locating)" % (tag, j))
        act = c.get("recommendation_status")
        if act not in REVIEW_ACTIONS:
            issues.append("%s recommendation_status invalid: %r" % (tag, act))
        elif st == "fully_supported" and act != "none":
            warns.append("%s fully_supported claim has recommendation_status=%s (use none unless version caveat applies)" % (tag, act))
        elif st in ("partially_supported", "unsupported", "conflicting") and act == "none":
            warns.append("%s %s claim has recommendation_status=none; should rewrite or add_evidence" % (tag, st))
        elif st in ("insufficient_evidence", "unverifiable") and act not in ("cannot_determine", "add_evidence"):
            warns.append("%s %s claim should use cannot_determine (or add_evidence)" % (tag, st))
        if st in ("partially_supported", "unsupported", "conflicting") and not non_empty(c.get("finding_id", "")):
            warns.append("%s %s claim is not linked to a finding_id" % (tag, st))

    if isinstance(r.get("overall"), dict) and not non_empty(r["overall"].get("source_reliability_summary", ""), 10):
        warns.append("overall.source_reliability_summary missing: describe version/retraction/provenance reliability")


def check_audit(res, mode, issues, warns):
    r = res.get("result")
    if not isinstance(r, dict):
        issues.append("result must be an object")
        return
    if mode == "audit_citation":
        check_citation_extras(r, issues, warns)
    findings = r.get("findings")
    if not isinstance(findings, list):
        issues.append("result.findings must be a list")
        findings = []
    cov = r.get("coverage")
    if not isinstance(cov, dict):
        issues.append("result.coverage must be an object")
        cov = {}
    facets_allowed = AUDIT_FACETS + (LOGIC_EXTRA if mode == "audit_logic" else [])
    checked = cov.get("facets_checked") or []
    not_checked = cov.get("not_checked") or []
    nc_names = []
    if isinstance(not_checked, list):
        for x in not_checked:
            if isinstance(x, dict) and isinstance(x.get("facet"), str):
                nc_names.append(x["facet"])
            elif isinstance(x, str):
                nc_names.append(x)
    covered = set(checked) | set(nc_names)
    required = AUDIT_FACETS + (["cross_section_consistency"] if mode == "audit_logic" else [])
    for f in required:
        if f not in covered:
            issues.append("coverage missing facet (checked or explicitly not_checked): %s" % f)
    if not isinstance(cov.get("sections_checked"), list) or not cov.get("sections_checked"):
        warns.append("coverage.sections_checked is empty")
    if not isinstance(r.get("overall"), dict):
        issues.append("result.overall must be an object (summary / verdict / main_claims)")
    else:
        ov = r["overall"]
        if not non_empty(ov.get("summary", ""), 20):
            warns.append("overall.summary is short or missing")
    if not findings:
        if not (isinstance(r.get("overall"), dict) and r["overall"].get("no_material_problem") is True):
            issues.append("findings is empty but overall.no_material_problem is not true")

    seen = set()
    for i, f in enumerate(findings):
        tag = f.get("id") if isinstance(f, dict) else "findings[%d]" % i
        if not isinstance(f, dict):
            issues.append("finding %s is not an object" % tag)
            continue
        for key in ("id", "facet", "type", "severity", "severity_rationale", "quote",
                    "issue", "evidence", "impact", "suggestion", "confidence", "status"):
            if key not in f:
                issues.append("%s missing field: %s" % (tag, key))
        fid = f.get("id")
        if not non_empty(fid):
            issues.append("findings[%d] missing id" % i)
        elif fid in seen:
            issues.append("duplicate finding id: %s" % fid)
        seen.add(fid)
        if f.get("facet") not in facets_allowed:
            issues.append("%s facet invalid: %r" % (tag, f.get("facet")))
        if f.get("type") not in TYPES:
            issues.append("%s type invalid: %r" % (tag, f.get("type")))
        if f.get("severity") not in SEVERITIES:
            issues.append("%s severity invalid: %r" % (tag, f.get("severity")))
        if not non_empty(f.get("severity_rationale", ""), 8):
            issues.append("%s severity_rationale too short" % tag)
        if not non_empty(f.get("quote", ""), 6):
            issues.append("%s quote missing/too short" % tag)
        if not non_empty(f.get("issue", ""), 12):
            issues.append("%s issue description too short" % tag)
        if not non_empty(f.get("evidence", ""), 8):
            issues.append("%s evidence/basis too short" % tag)
        if not non_empty(f.get("impact", ""), 8):
            issues.append("%s impact too short" % tag)
        if f.get("confidence") not in ("high", "medium", "low"):
            issues.append("%s confidence invalid: %r" % (tag, f.get("confidence")))
        if f.get("status") not in ("confirmed", "needs_review"):
            issues.append("%s status invalid: %r" % (tag, f.get("status")))
        sug = f.get("suggestion")
        if not isinstance(sug, dict):
            issues.append("%s suggestion must be an object (action/target/revision_text/verification)" % tag)
        else:
            if sug.get("action") not in SUGGESTION_ACTIONS:
                issues.append("%s suggestion.action invalid: %r" % (tag, sug.get("action")))
            if not non_empty(sug.get("target", ""), 2):
                issues.append("%s suggestion.target missing" % tag)
            rev = sug.get("revision_text") or sug.get("steps")
            if not rev or (isinstance(rev, str) and len(rev.strip()) < 8) or (isinstance(rev, list) and not rev):
                issues.append("%s suggestion.revision_text/steps missing or too short" % tag)
            elif isinstance(rev, str) and any(v in rev for v in VAGUE) and len(rev.strip()) < 35:
                issues.append("%s suggestion.revision_text is vague; give concrete replacement text" % tag)
            if not non_empty(sug.get("verification", ""), 4):
                issues.append("%s suggestion.verification missing" % tag)
        loc = f.get("location")
        if not isinstance(loc, dict) or not non_empty(loc.get("quote", "") or f.get("quote", "")):
            warns.append("%s location is not an object with quote (outer quote used)" % tag)


def check_multidoc(res, idx, issues, warns):
    r = res.get("result")
    if not isinstance(r, dict):
        issues.append("result must be an object")
        return
    docs_idx = {}
    corpus_ids = []
    if idx:
        for d in idx.get("documents", []):
            ids = {d.get("document_id", ""), os.path.splitext(d.get("file_name", ""))[0]}
            for x in ids:
                if x:
                    docs_idx[x.lower()] = d.get("document_id")
            fn = d.get("file_name", "").lower()
            if d.get("format") in ("pdf", "docx", "md", "txt", "html", "htm", "xml", "csv", "tsv") and \
               not any(k in fn for k in ("workorder", "task.md", "case.json", "input.json", "readme", "license")):
                corpus_ids.append(d.get("document_id"))

    alias_map = {}

    def resolve(doc_id):
        if not isinstance(doc_id, str) or not doc_id.strip():
            return None
        k = doc_id.strip().lower()
        if k in docs_idx:
            return docs_idx[k]
        if k in alias_map:
            return alias_map[k]
        for alias, did in docs_idx.items():
            if k in alias or alias in k:
                return did
        return None

    docs = r.get("documents")
    if not isinstance(docs, list) or not docs:
        issues.append("result.documents must be a non-empty list")
        docs = []
    covered_ids = set()
    for i, d in enumerate(docs):
        if not isinstance(d, dict):
            issues.append("documents[%d] is not an object" % i)
            continue
        did = d.get("source_document_id") or d.get("document_id")
        aliases = []
        for key in ("source_document_id", "document_id", "workorder_document_id", "file_name", "index_document_id"):
            if isinstance(d.get(key), str) and d.get(key).strip():
                aliases.append(d[key].strip())
        if isinstance(d.get("aliases"), list):
            aliases.extend(str(x).strip() for x in d["aliases"] if str(x).strip())
        resolved = None
        for a in aliases:
            resolved = resolve(a)
            if resolved:
                break
        if not resolved:
            issues.append("documents[%d] source_document_id not found in index: %r" % (i, did))
        else:
            covered_ids.add(resolved)
            for a in aliases:
                alias_map[a.lower()] = resolved
        if not non_empty(d.get("title", "") or d.get("study", ""), 2):
            warns.append("documents[%d] title/study is short" % i)

    matrix = r.get("comparison_matrix")
    if not isinstance(matrix, list) or len(matrix) < 3:
        issues.append("result.comparison_matrix must be a list with at least 3 field rows")
        matrix = matrix if isinstance(matrix, list) else []
    seen_fields = set()
    for i, row in enumerate(matrix):
        tag = "matrix[%d]" % i
        if not isinstance(row, dict):
            issues.append("%s is not an object" % tag)
            continue
        fld = row.get("field")
        if not non_empty(fld, 2):
            issues.append("%s missing field name" % tag)
        else:
            if fld.lower() in seen_fields:
                warns.append("duplicate matrix field: %s" % fld)
            seen_fields.add(fld.lower())
        if not non_empty(row.get("definition", ""), 8):
            issues.append("%s field definition missing/too short (common definition required)" % tag)
        vals = row.get("values")
        if not isinstance(vals, list) or not vals:
            issues.append("%s values missing/empty" % tag)
            continue
        seen_docs = set()
        for j, v in enumerate(vals):
            vtag = "%s.values[%d]" % (tag, j)
            if not isinstance(v, dict):
                issues.append("%s is not an object" % vtag)
                continue
            did = v.get("source_document_id") or v.get("document_id")
            resolved = resolve(did)
            if not resolved:
                issues.append("%s source_document_id not found: %r" % (vtag, did))
            else:
                seen_docs.add(resolved)
                covered_ids.add(resolved)
            val = v.get("value")
            is_nr = (v.get("reported") is False or v.get("status") in ("not_reported", "unreported")
                     or (isinstance(val, str) and val.strip().lower() in
                         ("not_reported", "not reported", "未报告", "nr", "n/a", "na", "")))
            if is_nr:
                note = v.get("note") or v.get("reason") or v.get("missing_reason") or ""
                if not non_empty(note, 4):
                    issues.append("%s unreported value needs note/reason (what is missing)" % vtag)
            else:
                if val is None or (isinstance(val, str) and not val.strip()):
                    issues.append("%s reported value is empty (use reported=false with note if unreported)" % vtag)
                loc = v.get("paragraph_id") or v.get("source_locator") or v.get("locator")
                if not non_empty(loc, 2):
                    issues.append("%s reported value needs paragraph_id/source_locator" % vtag)
        if len(seen_docs) < 2:
            warns.append("%s has values from fewer than 2 documents" % tag)

    # coverage of index corpus documents
    for did in corpus_ids:
        if did not in covered_ids:
            issues.append("corpus document not covered in documents/matrix: %s" % did)

    ca = r.get("comparability_assessment")
    if not isinstance(ca, list) or not ca:
        issues.append("result.comparability_assessment must be a non-empty list")
        ca = []
    seen_dims = set()
    for i, row in enumerate(ca):
        tag = "comparability[%d]" % i
        if not isinstance(row, dict):
            issues.append("%s is not an object" % tag)
            continue
        dim = row.get("dimension")
        if not non_empty(dim, 2):
            issues.append("%s dimension missing" % tag)
        else:
            seen_dims.add(dim.lower())
        dec = row.get("decision")
        if dec not in DECISIONS:
            issues.append("%s decision invalid: %r" % (tag, dec))
        if dec in ("not_comparable", "partially_comparable", "not_reported", "not_applicable"):
            if not non_empty(row.get("reason", ""), 8):
                issues.append("%s needs reason for decision %s" % (tag, dec))
        if dec == "comparable":
            groups = row.get("comparable_groups")
            if not isinstance(groups, list) or not groups:
                issues.append("%s comparable requires non-empty comparable_groups" % tag)
            else:
                for g in groups:
                    for did in (g if isinstance(g, list) else [g]):
                        if not resolve(did):
                            issues.append("%s comparable_groups has unknown doc id: %r" % (tag, did))
        for did in (row.get("noncomparable") or []):
            if not resolve(did):
                issues.append("%s noncomparable has unknown doc id: %r" % (tag, did))
    for dim in ("task", "metric", "units", "material", "pollutant", "budget"):
        if dim not in seen_dims:
            issues.append("comparability_assessment missing required dimension: %s (use not_applicable/not_reported with reason if irrelevant)" % dim)

    syn = r.get("synthesis")
    if not isinstance(syn, dict):
        issues.append("result.synthesis must be an object with agreements/conflicts/unreported")
        syn = {}
    for k in ("agreements", "conflicts", "unreported"):
        if k not in syn:
            issues.append("synthesis missing key: %s" % k)
        elif not isinstance(syn.get(k), list):
            issues.append("synthesis.%s must be a list" % k)
    for i, c in enumerate(syn.get("conflicts") or []):
        tag = "conflict[%d]" % i
        if not isinstance(c, dict):
            issues.append("%s is not an object" % tag)
            continue
        if not non_empty(c.get("topic", "") or c.get("claim", ""), 4):
            issues.append("%s missing topic/claim" % tag)
        pos = c.get("positions")
        if not isinstance(pos, list) or len(pos) < 2:
            issues.append("%s needs at least 2 positions" % tag)
        else:
            for p in pos:
                if not isinstance(p, dict) or not resolve(p.get("source_document_id") or p.get("document_id")):
                    issues.append("%s position has unknown/missing source_document_id" % tag)
                elif not non_empty(str(p.get("position", "")), 2):
                    issues.append("%s position text missing" % tag)
        if c.get("attribution") not in CONFLICT_ATTR:
            issues.append("%s attribution invalid: %r" % (tag, c.get("attribution")))
        if not non_empty(c.get("explanation", ""), 8):
            issues.append("%s explanation missing/too short" % tag)
        if c.get("status") not in ("explained", "unresolved"):
            issues.append("%s status invalid: %r" % (tag, c.get("status")))
        if c.get("status") == "explained" and c.get("attribution") == "unresolved":
            issues.append("%s status=explained but attribution=unresolved" % tag)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--result", required=True)
    ap.add_argument("--index", default=None)
    ap.add_argument("--quote-check", default=None)
    ap.add_argument("--mode", default=DEFAULT_MODE)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    res = load(args.result)
    if res is None:
        print("ERROR: result file not found: %s" % args.result)
        return 2
    idx = load(args.index) if args.index else None
    qc = load(args.quote_check) if args.quote_check else None
    issues, warns = [], []
    check_common(res, issues, warns)
    check_quote_report(qc, issues, warns)
    if args.mode.startswith("audit"):
        check_audit(res, args.mode, issues, warns)
    elif args.mode == "multidoc":
        check_multidoc(res, idx, issues, warns)
    else:
        issues.append("unknown mode: %s" % args.mode)

    out_path = args.out or os.path.join(os.path.dirname(os.path.abspath(args.result)),
                                        "validation-report.json")
    report = {"mode": args.mode, "result_path": os.path.abspath(args.result),
              "issues": issues, "warnings": warns,
              "issue_count": len(issues), "warning_count": len(warns)}
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    json.dump(report, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("OK: wrote %s" % out_path)
    print("Mode=%s issues=%d warnings=%d" % (args.mode, len(issues), len(warns)))
    for i in issues:
        print("ISSUE:", i)
    for w in warns[:12]:
        print("WARN:", w)
    return 0


if __name__ == "__main__":
    sys.exit(main())