#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a paragraph-level, quote-checkable source index from case materials.

Supports .pdf (PyMuPDF / pypdf / pdfplumber / pdftotext fallback), .docx (stdlib),
.txt/.md/.csv/.tsv/.json, .html/.htm/.xml/.svg. Pure standard library except the
optional PDF backends. Never fabricates content: unreadable files are recorded
as warnings/unsupported.

Usage:
    python3 index_sources.py [FILES_OR_DIRS ...] [--out-dir /app/work/index]
Default inputs: /input (or /app/input if /input does not exist).
"""
import argparse
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
SUPPORTED_TEXT = {".txt", ".md", ".markdown", ".csv", ".tsv", ".json", ".yaml", ".yml", ".tex"}
SUPPORTED_MARKUP = {".html", ".htm", ".xml", ".svg"}
SUPPORTED_OTHER = {".pdf", ".docx"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".cache"}

HEAD_RE = re.compile(
    r"^(?:\d+(?:\.\d+)*[\.\s]+)?(?:abstract|introduction|background|methods?|"
    r"materials?\s+and\s+methods?|experimental(?:\s+section)?|results?|results?\s+and\s+discussion|"
    r"discussion|conclusions?|references|bibliography|acknowledg(?:e)?ments?|appendix)$",
    re.I)
CN_HEAD_RE = re.compile(r"^(?:摘要|引言|前言|方法|材料与方法|实验结果|结果|讨论|结论|参考文献|致谢|附录)[:：]?$")
NUM_HEAD_RE = re.compile(r"^\d+(?:\.\d+){0,3}\s*[、\.]?\s*[A-Z\u4e00-\u9fff][^。.!?]{0,60}$")


def strip_ns(tag):
    return tag.split("}")[-1] if "}" in tag else tag


def norm_ws(s):
    return re.sub(r"[ \t\u00a0]+", " ", (s or "").replace("\r\n", "\n").replace("\r", "\n")).strip()


def clean_heading(line):
    s = (line or "").strip()
    s = re.sub(r"^#{1,6}\s*", "", s)
    s = s.strip("*_ \t")
    s = re.sub(r"\s+", " ", s)
    return s[:80]


def is_heading(line):
    s = clean_heading(line)
    if not s or len(s) > 90:
        return False
    core = s.rstrip(":：").strip()
    if HEAD_RE.match(core) or CN_HEAD_RE.match(s):
        return True
    if NUM_HEAD_RE.match(s) and not s.endswith("."):
        # numbered section heading, e.g. "2.1 Study design"; avoid sentences
        if not re.search(r"[.!?。！？]", s) and len(s.split()) <= 10:
            return True
    return False


def add_paragraphs_from_text(text, page, default_section, out):
    """Split text into blocks; heading lines update section and are not emitted as paragraphs."""
    lines = [ln.strip() for ln in text.split("\n")]
    section = default_section
    buf = []
    for ln in lines:
        if not ln:
            if buf:
                out.append({"page": page, "section": section, "text": " ".join(buf)})
                buf = []
            continue
        if is_heading(ln):
            if buf:
                out.append({"page": page, "section": section, "text": " ".join(buf)})
                buf = []
            section = clean_heading(ln)
            continue
        buf.append(ln)
        joined = " ".join(buf)
        # PDF text often lacks blank lines between paragraphs; flush at sentence
        # boundary once a block grows long, so paragraph_id stays useful for locating.
        if len(joined) >= 650 and re.search(r"[.!?。！？][\"'”’)\]]?$", ln):
            out.append({"page": page, "section": section, "text": joined})
            buf = []
    if buf:
        out.append({"page": page, "section": section, "text": " ".join(buf)})


def split_blocks(text):
    text = norm_ws(text)
    if not text:
        return []
    blocks = [b.strip() for b in re.split(r"\n\s*\n+", text) if b.strip()]
    if len(blocks) <= 1:
        lines = [x.strip() for x in text.split("\n") if x.strip()]
        # PDF-style single-newline text: group every up to 3 lines as one paragraph
        blocks = [" ".join(lines[i:i + 3]) for i in range(0, len(lines), 3)]
    return blocks


def extract_pdf(path):
    last_err = None
    for name in ("fitz", "pymupdf"):
        try:
            mod = __import__(name)
            doc = mod.open(path)
            pages = [(i + 1, p.get_text("text") or "") for i, p in enumerate(doc)]
            return pages, name
        except Exception as e:
            last_err = e
    try:
        from pypdf import PdfReader
        r = PdfReader(path)
        pages = [(i + 1, (p.extract_text() or "")) for i, p in enumerate(r.pages)]
        return pages, "pypdf"
    except Exception as e:
        last_err = e
    try:
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            pages = [(i + 1, (p.extract_text() or "")) for i, p in enumerate(pdf.pages)]
        return pages, "pdfplumber"
    except Exception as e:
        last_err = e
    exe = shutil.which("pdftotext")
    if exe:
        try:
            res = subprocess.run([exe, "-layout", path, "-"], capture_output=True, timeout=120)
            if res.returncode == 0 and res.stdout:
                txt = res.stdout.decode("utf-8", "ignore")
                raw_pages = txt.split("\f")
                if raw_pages and not raw_pages[-1].strip():
                    raw_pages = raw_pages[:-1]
                return [(i + 1, t) for i, t in enumerate(raw_pages)], "pdftotext"
        except Exception as e:
            last_err = e
    raise RuntimeError("no PDF extractor available: %s" % last_err)


def extract_docx(path):
    zf = zipfile.ZipFile(path)
    root = ET.fromstring(zf.read("word/document.xml"))
    body = root.find(W + "body")
    paras = []
    section = ""

    def para_text(p):
        parts = []
        for el in p.iter():
            nm = strip_ns(el.tag)
            if nm == "t":
                parts.append(el.text or "")
            elif nm == "tab":
                parts.append("\t")
            elif nm in ("br", "cr"):
                parts.append(" ")
        return "".join(parts).strip()

    def style_of(p):
        ppr = p.find(W + "pPr")
        if ppr is None:
            return ""
        ps = ppr.find(W + "pStyle")
        return ps.get(W + "val", "") if ps is not None else ""

    def walk(el):
        nonlocal section
        for c in el:
            nm = strip_ns(c.tag)
            if nm == "p":
                t = para_text(c)
                if not t:
                    continue
                st = style_of(c)
                if st.lower().startswith("heading") or is_heading(t):
                    section = re.sub(r"\s+", " ", t)[:80]
                paras.append({"page": None, "section": section, "text": t, "style": st})
            elif nm == "tbl":
                rows = []
                for tr in [x for x in c if strip_ns(x.tag) == "tr"]:
                    cells = []
                    for tc in [x for x in tr if strip_ns(x.tag) == "tc"]:
                        ct = " ".join(para_text(p) for p in tc if strip_ns(p.tag) == "p").strip()
                        cells.append(ct)
                    rows.append(" | ".join(cells))
                if rows:
                    paras.append({"page": None, "section": section, "text": "[Table] " + " ; ".join(rows)})
            elif nm == "sdt":
                content = c.find(W + "sdtContent")
                if content is not None:
                    walk(content)

    if body is not None:
        walk(body)
    return paras


def extract_markup(path):
    raw = open(path, "rb").read()
    txt = raw.decode("utf-8", "ignore")
    # mark block boundaries before stripping tags
    txt = re.sub(r"(?i)</(?:p|div|section|article|li|tr|h[1-6]|title|caption|table|row|abstract)>", "\n\n", txt)
    txt = re.sub(r"(?i)<(?:br|hr)\s*/?>", "\n", txt)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html.unescape(txt)
    return split_blocks(txt)


def extract_csv(path):
    txt = open(path, "rb").read().decode("utf-8-sig", "ignore")
    return [ln.strip() for ln in txt.splitlines() if ln.strip()]


def index_one(path, rel_path, out_dir, root):
    ext = os.path.splitext(path)[1].lower()
    fname = os.path.basename(path)
    stem = os.path.splitext(fname)[0]
    doc_id = stem
    rec = {"document_id": doc_id, "file_name": fname, "rel_path": rel_path,
           "format": ext.lstrip("."), "warnings": []}
    paragraphs = []
    pages_count = None
    try:
        if ext == ".pdf":
            pages, method = extract_pdf(path)
            rec["extraction_method"] = method
            pages_count = len(pages)
            for pno, ptxt in pages:
                add_paragraphs_from_text(ptxt, pno, "", paragraphs)
            if not any(p["text"].strip() for p in paragraphs):
                rec["warnings"].append("PDF text layer empty (may be scanned); OCR/visual inspection needed")
        elif ext == ".docx":
            rec["extraction_method"] = "stdlib-zip-xml"
            paragraphs = extract_docx(path)
        elif ext in SUPPORTED_TEXT:
            txt = open(path, "rb").read()
            if ext == ".json":
                # keep raw json text; agent reads values from here
                txt = txt
            txt = txt.decode("utf-8-sig", "ignore")
            rec["extraction_method"] = "text"
            if ext in (".csv", ".tsv"):
                for ln in extract_csv(path):
                    paragraphs.append({"page": 1, "section": "", "text": ln})
            else:
                if "\n\n" not in txt and "\r\n\r\n" not in txt:
                    txt = "\n\n".join(ln for ln in txt.split("\n") if ln.strip())
                add_paragraphs_from_text(txt, 1, "", paragraphs)
        elif ext in SUPPORTED_MARKUP:
            rec["extraction_method"] = "markup-strip"
            for b in extract_markup(path):
                paragraphs.append({"page": None, "section": "", "text": b})
        else:
            rec["unsupported"] = True
            rec["warnings"].append("unsupported file type for text indexing")
    except Exception as e:
        rec["warnings"].append("extraction failed: %s" % e)
        rec["unsupported"] = True

    if not rec.get("unsupported"):
        for i, para in enumerate(paragraphs, 1):
            para["paragraph_id"] = "P%03d" % i
            para["document_id"] = doc_id
        rec["paragraph_count"] = len(paragraphs)
        rec["page_count"] = pages_count
        rec["char_count"] = sum(len(p["text"]) for p in paragraphs)
        rec["section_count"] = len(set(p.get("section", "") for p in paragraphs if p.get("section")))
        docs_dir = os.path.join(out_dir, "docs")
        os.makedirs(docs_dir, exist_ok=True)
        json.dump({"document_id": doc_id, "file_name": fname, "rel_path": rel_path,
                   "format": rec["format"], "paragraphs": paragraphs},
                  open(os.path.join(docs_dir, doc_id + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        lines = []
        for p in paragraphs:
            meta = "[%s" % p["paragraph_id"]
            if p.get("page") is not None:
                meta += "|p.%s" % p["page"]
            if p.get("section"):
                meta += "|%s" % p["section"].replace("]", ")")
            meta += "]"
            lines.append("%s %s" % (meta, p["text"]))
        rec["text_copy"] = os.path.join(docs_dir, doc_id + ".txt")
        open(rec["text_copy"], "w", encoding="utf-8").write("\n".join(lines) + "\n")
        rec["paragraph_index"] = os.path.join(docs_dir, doc_id + ".json")
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--out-dir", default="/app/work/index")
    ap.add_argument("--max-files", type=int, default=80)
    args = ap.parse_args()

    roots = args.paths or ([p for p in ("/input", "/app/input") if os.path.exists(p)][:1] or ["."])
    files = []
    for r in roots:
        if os.path.isfile(r):
            files.append(os.path.abspath(r))
        elif os.path.isdir(r):
            for dp, dns, fns in os.walk(r):
                dns[:] = sorted(d for d in dns if d not in SKIP_DIRS and not d.startswith("."))
                for fn in sorted(fns):
                    if fn.startswith("."):
                        continue
                    fp = os.path.join(dp, fn)
                    if os.path.dirname(fp).startswith(args.out_dir):
                        continue
                    files.append(fp)
    # de-dup and limit
    seen, uniq = set(), []
    for f in files:
        if f not in seen:
            seen.add(f)
            uniq.append(f)
    files = uniq[:args.max_files]

    os.makedirs(args.out_dir, exist_ok=True)
    docs, unsupported = [], []
    used_ids = {}
    for fp in files:
        ext = os.path.splitext(fp)[1].lower()
        if ext not in SUPPORTED_TEXT | SUPPORTED_MARKUP | SUPPORTED_OTHER:
            unsupported.append(os.path.abspath(fp))
            continue
        root = os.path.commonpath([os.path.abspath(fp)] + [os.path.abspath(r) for r in roots if os.path.isdir(r)]) if len(roots) == 1 and os.path.isdir(roots[0]) else os.path.dirname(fp)
        rel = os.path.relpath(fp, root).replace(os.sep, "/")
        rec = index_one(fp, rel, args.out_dir, root)
        # avoid duplicate doc ids
        did = rec["document_id"]
        if did in used_ids:
            suffix = "_" + hashlib.sha1(fp.encode()).hexdigest()[:6]
            rec["document_id"] = did + suffix
            if rec.get("text_copy"):
                old = rec["text_copy"]
                new = old[:-4] + suffix + ".txt" if False else os.path.join(os.path.dirname(old), rec["document_id"] + ".txt")
                os.replace(old, new)
                rec["text_copy"] = new
            if rec.get("paragraph_index"):
                oldj = rec["paragraph_index"]
                newj = os.path.join(os.path.dirname(oldj), rec["document_id"] + ".json")
                os.replace(oldj, newj)
                rec["paragraph_index"] = newj
        used_ids[rec["document_id"]] = fp
        rec["absolute_path"] = os.path.abspath(fp)
        docs.append(rec)

    index = {"schema": "source-index/v1", "roots": roots, "documents": docs,
             "unsupported_files": unsupported}
    ipath = os.path.join(args.out_dir, "index.json")
    json.dump(index, open(ipath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print("OK: indexed %d documents -> %s" % (len(docs), ipath))
    for d in docs:
        print("- %s | %s | paragraphs=%s pages=%s chars=%s %s" % (
            d["document_id"], d["rel_path"], d.get("paragraph_count"),
            d.get("page_count"), d.get("char_count"),
            ("WARN: " + "; ".join(d["warnings"])) if d.get("warnings") else ""))
    if unsupported:
        print("Unsupported (not indexed as text): %d file(s); e.g. %s" % (
            len(unsupported), ", ".join(os.path.basename(x) for x in unsupported[:5])))
    return 0


if __name__ == "__main__":
    sys.exit(main())