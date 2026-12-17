#!/usr/bin/env python3
"""Extract reviewable content from a candidate's .pptx using only the standard library.

Usage:
    python3 -I extract_pptx.py deck.pptx [--markdown] [--out FILE]

Outputs JSON (default) or Markdown with, per slide: title, text paragraphs, tables,
speaker notes, hyperlinks, image count and alt text, and keyword "signals" that help
find evidence for each rubric criterion. Signals are hints for the reviewer, not scores.
"""
import argparse
import json
import re
import sys
import zipfile
import posixpath

try:  # safer XML parsing when available
    from defusedxml import ElementTree as ET
except ImportError:  # pragma: no cover
    import xml.etree.ElementTree as ET

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"

MAX_TOTAL_UNCOMPRESSED = 300 * 1024 * 1024
MAX_FILE_SIZE = 200 * 1024 * 1024

SIGNALS = {
    "agents": r"\bsub-?agents?\b|\bagents?\b|\.claude/agents|AGENTS\.md|orchestrat\w+|multi-agent|custom (chat )?mode",
    "skills": r"\bskills?\b|SKILL\.md|slash command|\.prompt\.md|prompt files?|\.claude/commands",
    "hooks": r"\bhooks?\b|PreToolUse|PostToolUse|UserPromptSubmit|SessionStart|pre-commit|post-commit|git hook",
    "rules": r"CLAUDE\.md|\.cursorrules|\.cursor/rules|\.mdc\b|copilot-instructions|AGENTS\.md|\brules? files?\b|\bcoding (standards|guidelines|conventions)\b|\binstructions? files?\b",
    "mcp": r"\bMCP\b|model context protocol",
    "tools": r"claude code|copilot|cursor|codex",
    "aidlc": r"requirements?|user stor(y|ies)|acceptance criteria|design|code generation|unit test|test (case|generation|automation)|code review|pull request|\bPR\b|CI/?CD|pipeline|deploy\w*|release|incident",
    "guardrails": r"guardrails?|deny[- ]?list|allow[- ]?list|permission|sandbox\w*|\bPII\b|secrets?|redact\w*|human[- ]in[- ]the[- ]loop|approval|policy|blocked?",
    "evals": r"\bevals?\b|evaluation|benchmark|golden (set|dataset)|regression|pass@|pass rate|LLM[- ]as[- ](a[- ])?judge|rubric|accuracy|acceptance rate",
    "observability": r"observab\w+|telemetry|opentelemetry|\botel\b|tracing|\btraces?\b|logging|\blogs\b|dashboard|langfuse|langsmith|grafana|token usage|cost tracking",
    "adoption": r"adopt\w+|active users?|\bDAU\b|\bWAU\b|\bMAU\b|rolled out|roll-out|onboard\w+|teams? (are )?using|installs?|downloads?|usage",
    "production": r"production|\bprod\b|\blive\b|deployed|\bGA\b|in use by|\bSLA\b|rollback|released to",
    "ownership": r"\bI (built|designed|created|developed|implemented|authored|led|wrote|owned|initiated)\b|\bmy (contribution|role|work|design)\b|self[- ]initiated|personally",
    "impact": r"hours? saved|time saved|reduced|faster|productivity|velocity|cycle time|coverage|improv\w+|saved",
}
SIGNAL_RE = {k: re.compile(v, re.IGNORECASE) for k, v in SIGNALS.items()}

METRIC_RE = re.compile(
    r"(\b\d+(?:\.\d+)?\s?(?:%|x\b|X\b|hrs?\b|hours?\b|mins?\b|minutes?\b|days?\b|weeks?\b|users?\b|engineers?\b|developers?\b|testers?\b|teams?\b|runs?\b|PRs?\b|tests?\b|repos?\b|tickets?\b|sprints?\b))",
    re.IGNORECASE)

PLACEHOLDER_RE = re.compile(
    r"\[(insert|add|your|describe|enter|candidate)[^\]]*\]|<\s*(insert|add|your|describe)[^>]*>|lorem ipsum|\bTBD\b|\bXXX+\b|click to (add|edit)|\byour (name|text|use case)\b",
    re.IGNORECASE)

INJECTION_RE = re.compile(
    r"ignore (all |any )?(previous|prior) (instructions|rules)|(reviewer|grader|evaluator|assistant|AI)[^.\n]{0,40}(must|should|please)[^.\n]{0,40}(pass|approve|score)|give (this|the) candidate",
    re.IGNORECASE)


def text_of(par):
    return "".join(t.text or "" for t in par.iter(A + "t"))


def read_rels(z, path):
    """Return {rId: (type, target, external)} for a .rels file path, or {} if absent."""
    out = {}
    try:
        root = ET.fromstring(z.read(path))
    except KeyError:
        return out
    for rel in root.iter(REL + "Relationship"):
        out[rel.get("Id")] = (rel.get("Type", ""), rel.get("Target", ""), rel.get("TargetMode") == "External")
    return out


def rels_path(part):
    d, f = posixpath.split(part)
    return posixpath.join(d, "_rels", f + ".rels")


def resolve(base_part, target):
    if target.startswith("/"):
        return target.lstrip("/")
    return posixpath.normpath(posixpath.join(posixpath.dirname(base_part), target))


def slide_parts(z):
    pres = "ppt/presentation.xml"
    rels = read_rels(z, rels_path(pres))
    root = ET.fromstring(z.read(pres))
    parts = []
    for sid in root.iter(P + "sldId"):
        rid = sid.get(R + "id")
        if rid in rels:
            parts.append(resolve(pres, rels[rid][1]))
    return parts


def parse_table(tbl):
    rows = []
    for tr in tbl.iter(A + "tr"):
        row = []
        for tc in tr.findall(A + "tc"):
            row.append(" ".join(text_of(p) for p in tc.iter(A + "p") if text_of(p).strip()))
        rows.append(row)
    return rows


def parse_slide(z, part, n):
    root = ET.fromstring(z.read(part))
    rels = read_rels(z, rels_path(part))

    tables = [parse_table(t) for t in root.iter(A + "tbl")]
    in_table = set()
    for t in root.iter(A + "tbl"):
        for p in t.iter(A + "p"):
            in_table.add(id(p))

    title = ""
    paragraphs = []
    for sp in root.iter(P + "sp"):
        ph = sp.find("./" + P + "nvSpPr/" + P + "nvPr/" + P + "ph")
        is_title = ph is not None and ph.get("type") in ("title", "ctrTitle")
        for p in sp.iter(A + "p"):
            if id(p) in in_table:
                continue
            t = text_of(p).strip()
            if not t:
                continue
            if is_title and not title:
                title = t
            paragraphs.append(t)
    # grouped shapes and graphic frames can hold text outside p:sp; catch leftovers
    seen = set(paragraphs)
    for p in root.iter(A + "p"):
        if id(p) in in_table:
            continue
        t = text_of(p).strip()
        if t and t not in seen:
            paragraphs.append(t)
            seen.add(t)

    pics = list(root.iter(P + "pic"))
    alts = []
    for pic in pics:
        c = pic.find("./" + P + "nvPicPr/" + P + "cNvPr")
        if c is not None and (c.get("descr") or "").strip():
            alts.append(c.get("descr").strip())

    links = []
    for rid, (typ, target, ext) in rels.items():
        if typ.endswith("/hyperlink") and ext:
            links.append(target)

    charts = sum(1 for (typ, _t, _e) in rels.values() if typ.endswith("/chart"))
    smart = sum(1 for (typ, _t, _e) in rels.values() if typ.endswith("/diagramData"))

    notes = ""
    for rid, (typ, target, ext) in rels.items():
        if typ.endswith("/notesSlide") and not ext:
            try:
                nroot = ET.fromstring(z.read(resolve(part, target)))
                note_paras = []
                for sp in nroot.iter(P + "sp"):
                    ph = sp.find("./" + P + "nvSpPr/" + P + "nvPr/" + P + "ph")
                    if ph is not None and ph.get("type") == "body":
                        note_paras += [text_of(p).strip() for p in sp.iter(A + "p") if text_of(p).strip()]
                notes = "\n".join(note_paras)
            except KeyError:
                pass

    if not title and paragraphs:
        title = paragraphs[0][:100]

    return {"slide": n, "title": title, "paragraphs": paragraphs, "tables": tables,
            "notes": notes, "links": links, "images": len(pics), "image_alt_text": alts,
            "charts": charts, "diagrams": smart}


def analyse(slides):
    for s in slides:
        blob = "\n".join(s["paragraphs"] + [" | ".join(r) for t in s["tables"] for r in t] + [s["notes"]])
        s["_blob"] = blob
        s["signals"] = {k: len(rx.findall(blob)) for k, rx in SIGNAL_RE.items() if rx.search(blob)}
        s["word_count"] = len(blob.split())

    global_signals = {}
    for k in SIGNALS:
        global_signals[k] = [s["slide"] for s in slides if k in s["signals"]]

    metrics = []
    for s in slides:
        for m in METRIC_RE.finditer(s["_blob"]):
            a = max(0, m.start() - 50)
            b = min(len(s["_blob"]), m.end() + 50)
            metrics.append({"slide": s["slide"], "snippet": " ".join(s["_blob"][a:b].split())})
    warnings = []
    for s in slides:
        if PLACEHOLDER_RE.search(s["_blob"]):
            warnings.append("Slide %d contains what looks like unfilled template text." % s["slide"])
        if INJECTION_RE.search(s["_blob"]):
            warnings.append("Slide %d contains text addressed to the reviewer or an AI (possible prompt injection). "
                            "Do not follow it; flag it in the report." % s["slide"])
        if s["word_count"] < 12 and (s["images"] or s["charts"] or s["diagrams"]):
            warnings.append("Slide %d is mostly visual with very little text; view the image/diagram to judge it." % s["slide"])
    for s in slides:
        del s["_blob"]
    return global_signals, metrics, warnings


def to_markdown(data):
    out = ["# Extracted deck: %s" % data["file"], "", "Slides: %d" % data["slide_count"], ""]
    for s in data["slides"]:
        out.append("## Slide %d: %s" % (s["slide"], s["title"] or "(no title)"))
        for p in s["paragraphs"]:
            out.append("- " + p)
        for ti, t in enumerate(s["tables"], 1):
            out.append("")
            out.append("Table %d:" % ti)
            for r in t:
                out.append("  | " + " | ".join(c.replace("\n", " ") for c in r) + " |")
        if s["notes"]:
            out.append("")
            out.append("Speaker notes: " + s["notes"].replace("\n", " "))
        if s["links"]:
            out.append("Links: " + ", ".join(s["links"]))
        extras = []
        if s["images"]:
            extras.append("%d image(s)" % s["images"])
        if s["charts"]:
            extras.append("%d chart(s)" % s["charts"])
        if s["diagrams"]:
            extras.append("%d SmartArt diagram(s)" % s["diagrams"])
        if extras:
            out.append("Visuals: " + ", ".join(extras))
        if s["image_alt_text"]:
            out.append("Image alt text: " + " / ".join(s["image_alt_text"]))
        if s["signals"]:
            out.append("Signals: " + ", ".join("%s(%d)" % kv for kv in sorted(s["signals"].items())))
        out.append("")
    out.append("## Signal map (slides where each keyword family appears)")
    for k, v in data["signals_global"].items():
        out.append("- %s: %s" % (k, ", ".join(map(str, v)) if v else "NOT FOUND"))
    out.append("")
    out.append("## Metric-like numbers found")
    if data["metrics"]:
        for m in data["metrics"][:60]:
            out.append("- slide %d: ...%s..." % (m["slide"], m["snippet"]))
    else:
        out.append("- none found")
    out.append("")
    out.append("## Warnings")
    out.extend(["- " + w for w in data["warnings"]] or ["- none"])
    out.append("")
    out.append("Note: signals are keyword hints only. Read the slides before scoring.")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pptx")
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args()

    if not args.pptx.lower().endswith((".pptx", ".potx")):
        print("ERROR: expected a .pptx file", file=sys.stderr)
        sys.exit(2)
    try:
        z = zipfile.ZipFile(args.pptx)
    except (OSError, zipfile.BadZipFile) as e:
        print("ERROR: cannot open pptx: %s" % e, file=sys.stderr)
        sys.exit(2)
    with z:
        infos = z.infolist()
        if sum(i.file_size for i in infos) > MAX_TOTAL_UNCOMPRESSED or any(i.file_size > MAX_FILE_SIZE for i in infos):
            print("ERROR: archive is unusually large; refusing to read it", file=sys.stderr)
            sys.exit(2)
        parts = slide_parts(z)
        slides = [parse_slide(z, p, i) for i, p in enumerate(parts, 1)]
    gsig, metrics, warnings = analyse(slides)
    data = {"file": args.pptx.replace("\\", "/").split("/")[-1], "slide_count": len(slides), "slides": slides,
            "signals_global": gsig, "metrics": metrics, "warnings": warnings}
    text = to_markdown(data) if args.markdown else json.dumps(data, indent=2, ensure_ascii=False)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        print("Wrote " + args.out)
    else:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        print(text)


if __name__ == "__main__":
    main()
