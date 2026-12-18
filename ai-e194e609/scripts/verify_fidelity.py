#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic fidelity checks between each target's original text and the
revised replacement text. Catches the mechanically checkable red lines
(numbers, citations, locked text, plan/example status, causal upgrading,
new absolutes, contrast negation, length ratio, untouched non-targets).

Usage:
    python3 verify_fidelity.py --extracted extracted.json --revised revisions.json \
        [--locks locks.txt] [--out verification.json]

Exit code is 0 even when issues are found; read the printed ERROR/WARN lines
and fix ERRORs before delivery (or explain them honestly in uncertainties).
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_LEX = os.path.join(HERE, "..", "resources", "pattern-lexicon.json")

FW = str.maketrans("０１２３４５６７８９．％", "0123456789.%")
TARGET_LIKE_RE = re.compile(r"(?<![A-Za-z0-9])[EH]\d{1,2}(?![0-9])")
NUM_RE = re.compile(r"-?\d+(?:\.\d+)?")
CITATION_RES = [
    re.compile(r"\[\s*\d+(?:\s*[,，;；–\-]\s*\d+)*\s*\]"),
    re.compile(r"\([A-Z][A-Za-z\-']+(?:\s+(?:et al\.?|and|&)\s+[A-Za-z\-']*)?,?\s*(?:19|20)\d{2}[a-z]?\)"),
    re.compile(r"[A-Z][A-Za-z\-']+(?:\s+et al\.?)?\s*\((?:19|20)\d{2}[a-z]?\)"),
    re.compile(r"（[^（）]{0,30}(?:19|20)\d{2}[a-z]?）"),
]
QUOTE_RE = re.compile(r"“([^”]{1,400})”|「([^」]{1,400})」|\"([^\"]{1,500})\"")
CONTRAST_NEG_RE = re.compile(r"\bnot\b[^.!?]{0,50}\bbut\b|\bnot\b[^.!?]{0,50}\brather\b|并非[^。]{0,40}而是|不是[^。]{0,40}而是|而非")


def norm(s):
    s = (s or "").translate(FW)
    s = s.replace("\u00a0", " ")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s)
    return s.strip()


def load_locks(path):
    if not path or not os.path.exists(path):
        return []
    out = []
    for line in open(path, encoding="utf-8"):
        s = line.strip()
        if s and not s.startswith("#"):
            out.append(s)
    return out


def compile_patterns(pats):
    return [(re.I if p.get("lang") == "en" else 0, re.compile(p["regex"])) for p in pats]


def find_matches(text, cpats):
    out = []
    for flags, rx in cpats:
        for m in rx.finditer(text):
            val = m.group(0).strip()
            if val:
                out.append(val)
    return out


def extract_numbers(text):
    t = TARGET_LIKE_RE.sub(" ", text)
    t = re.sub(r"\[\s*\d+(?:\s*[,，;；–\-]\s*\d+)*\s*\]", " ", t)
    return [m.group(0) for m in NUM_RE.finditer(t)]


def extract_citations(text):
    out = []
    for rx in CITATION_RES:
        for m in rx.finditer(text):
            out.append(re.sub(r"\s+", " ", m.group(0)).strip())
    return sorted(set(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--extracted", required=True)
    ap.add_argument("--revised", required=True)
    ap.add_argument("--locks", default=None)
    ap.add_argument("--lexicon", default=DEFAULT_LEX)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    try:
        doc = json.load(open(args.extracted, encoding="utf-8"))
        rev = json.load(open(args.revised, encoding="utf-8"))
        lex = json.load(open(args.lexicon, encoding="utf-8"))
    except Exception as e:
        print("ERROR: cannot read inputs: %s" % e)
        return 2

    pm = lex.get("protected_markers", {})
    pats = {
        "status_plan": compile_patterns(pm.get("status_plan", [])),
        "status_example": compile_patterns(pm.get("status_example", [])),
        "status_observation": compile_patterns(pm.get("status_observation", [])),
        "hedge": compile_patterns(pm.get("hedge", [])),
        "causal": compile_patterns(pm.get("causal", [])),
        "correlational": compile_patterns(pm.get("correlational", [])),
        "negation": compile_patterns(pm.get("negation", [])),
        "absolutes": compile_patterns(pm.get("absolutes", [])),
        "units": compile_patterns(pm.get("units", [])),
    }
    locks = load_locks(args.locks)

    tmap = {t["id"]: t for t in doc.get("targets", [])}
    rlist = rev.get("targets", [])
    if isinstance(rlist, dict):
        rlist = [dict(v, id=k) for k, v in rlist.items()]
    rmap = {}
    for r in rlist:
        rid = r.get("id")
        if rid:
            rmap[rid] = r
    out_dir = os.path.dirname(os.path.abspath(args.revised))
    out_path = args.out or os.path.join(out_dir, "verification.json")

    report = {"summary": {"targets": len(tmap), "pass": 0, "review": 0,
                          "error_targets": 0, "warning_targets": 0},
              "missing_ids": [], "extra_ids": [], "targets": {}}

    for tid in tmap:
        if tid not in rmap:
            report["missing_ids"].append(tid)
    for tid in rmap:
        if tid not in tmap:
            report["extra_ids"].append(tid)

    for tid, t in tmap.items():
        orig = t.get("text", "")
        r = rmap.get(tid, {})
        revised = r.get("revised", "") or ""
        action = (r.get("action") or "").strip().lower()
        on, rn = norm(orig), norm(revised)
        errors, warns, info = [], [], {}

        if not revised.strip():
            errors.append("missing_revised_text")
        # original copied verbatim check
        provided_orig = r.get("original")
        if provided_orig is not None and norm(provided_orig) != on:
            warns.append("original_field_differs_from_extracted")

        if action == "keep":
            if rn != on:
                errors.append("action_keep_but_text_changed")
        elif revised.strip() and rn == on:
            warns.append("action_not_keep_but_text_identical")

        # numbers
        onums, rnums = extract_numbers(orig), extract_numbers(revised)
        missing_nums = [x for x in onums if x not in rnums]
        added_nums = [x for x in rnums if x not in onums]
        if missing_nums:
            errors.append("numbers_missing:" + ",".join(missing_nums))
        if added_nums:
            errors.append("numbers_added:" + ",".join(added_nums))
        info["numbers_total"] = len(onums)

        # units
        ounits = find_matches(orig, pats["units"])
        runits = find_matches(revised, pats["units"])
        missing_units = [u for u in ounits if u not in runits]
        if missing_units:
            warns.append("units_missing:" + ",".join(sorted(set(missing_units))[:8]))
        info["units_total"] = len(ounits)

        # citations
        ocit, rcit = extract_citations(orig), extract_citations(revised)
        miss_cit = [c for c in ocit if c not in rcit]
        add_cit = [c for c in rcit if c not in ocit]
        if miss_cit:
            errors.append("citation_missing:" + "|".join(miss_cit))
        if add_cit:
            errors.append("citation_added:" + "|".join(add_cit))
        info["citations"] = ocit

        # quoted strings
        def quotes_of(s):
            q = []
            for m in QUOTE_RE.finditer(s):
                v = next((g for g in m.groups() if g), "")
                if v and v.strip():
                    q.append(v.strip())
            return q
        oq = quotes_of(orig)
        missing_q = [q for q in oq if q not in revised]
        if missing_q:
            warns.append("quotes_not_verbatim:" + "|".join(x[:30] for x in missing_q[:4]))
        info["quotes_total"] = len(oq)

        # lock strings
        lock_relevant = [lk for lk in locks if lk in orig]
        miss_lock = [lk for lk in lock_relevant if lk not in revised]
        if miss_lock:
            errors.append("locked_text_changed:" + "|".join(x[:30] for x in miss_lock[:4]))
        info["locks_checked"] = len(lock_relevant)

        # status markers
        for cat, sev in (("status_plan", "error"), ("status_example", "error"),
                         ("status_observation", "warn")):
            om = find_matches(orig, pats[cat])
            rm = find_matches(revised, pats[cat])
            if om and not rm:
                msg = "%s_markers_missing:%s" % (cat, ",".join(sorted(set(om))[:5]))
                (errors if sev == "error" else warns).append(msg)

        # hedges
        oh, rh = find_matches(orig, pats["hedge"]), find_matches(revised, pats["hedge"])
        if len(rh) < len(oh):
            warns.append("hedges_reduced:%d->%d" % (len(oh), len(rh)))
        if len(rh) > len(oh):
            warns.append("hedges_added:%d->%d" % (len(oh), len(rh)))
        info["hedge_counts"] = [len(oh), len(rh)]

        # causal / correlational
        oc, rc = find_matches(orig, pats["causal"]), find_matches(revised, pats["causal"])
        ocorr, rcorr = find_matches(orig, pats["correlational"]), find_matches(revised, pats["correlational"])
        if not oc and rc:
            errors.append("causal_upgrade:" + ",".join(sorted(set(rc))[:5]))
        elif oc and not rc:
            warns.append("causal_markers_removed:" + ",".join(sorted(set(oc))[:5]))
        if ocorr and not rcorr and rc:
            errors.append("correlation_to_causal")

        # absolutes
        oa, ra = find_matches(orig, pats["absolutes"]), find_matches(revised, pats["absolutes"])
        new_abs = [x for x in set(ra) if x not in set(oa)]
        if new_abs:
            warns.append("absolutes_added:" + ",".join(sorted(new_abs)[:5]))

        # negation / contrast
        oneg = CONTRAST_NEG_RE.search(orig)
        rneg = CONTRAST_NEG_RE.search(revised)
        if oneg and not rneg and not re.search(r"\b(?:but|yet|while|whereas|although|though)\b|而是|而非|但|然而|却|相反", revised, re.I):
            errors.append("contrast_negation_lost")
        o_neg, r_neg = find_matches(orig, pats["negation"]), find_matches(revised, pats["negation"])
        if len(o_neg) > 0 and len(r_neg) == 0:
            warns.append("negation_markers_gone:%d->0" % len(o_neg))

        # length ratio
        ratio = (len(rn) / len(on)) if on else 1.0
        info["length_ratio"] = round(ratio, 3)
        if action not in ("keep",) and revised.strip():
            if ratio < 0.45:
                warns.append("heavy_compression:%.2f" % ratio)
            elif ratio > 1.35:
                warns.append("expansion:%.2f" % ratio)

        status = "pass"
        if errors:
            status = "fail"
        elif warns:
            status = "review"
        rec = {"id": tid, "action": action, "status": status,
               "errors": errors, "warnings": warns, "info": info}
        report["targets"][tid] = rec
        if errors:
            report["summary"]["error_targets"] += 1
        if warns:
            report["summary"]["warning_targets"] += 1
        if status == "pass":
            report["summary"]["pass"] += 1
        else:
            report["summary"]["review"] += 1

    json.dump(report, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("OK: wrote %s" % out_path)
    print("Summary: targets=%d pass=%d review=%d errors_in=%d warns_in=%d missing=%s extra=%s" % (
        report["summary"]["targets"], report["summary"]["pass"], report["summary"]["review"],
        report["summary"]["error_targets"], report["summary"]["warning_targets"],
        ",".join(report["missing_ids"]) or "-", ",".join(report["extra_ids"]) or "-"))
    for tid, rec in report["targets"].items():
        for e in rec["errors"]:
            print("ERROR %s: %s" % (tid, e))
        for w in rec["warnings"]:
            print("WARN  %s: %s" % (tid, w))
    print("NOTE: WARN items are signals for human/model review, not automatic failure. "
          "ERROR items should be fixed or honestly recorded in uncertainties.")
    return 0


if __name__ == "__main__":
    sys.exit(main())