#!/usr/bin/env python3
"""Deterministic scorer for the AI Native Engineer candidate review.

Usage:
    python3 -I score.py scorecard.json [--out-dir DIR]

Reads a scorecard (see assets/scorecard.schema.json), computes the derived
criterion, the weighted score (0-100) and the verdict, then writes verdict.json,
report.md (full review) and candidate_response.md (reply for the candidate) to
--out-dir (default: next to the scorecard). Standard library only.

Verdict bands (weighted score out of 100):
    above 90        -> PASSED (only if the mandatory requirements below are also met)
    75 to 90 (incl) -> BORDERLINE
    below 75        -> FAILED
"""
import argparse
import json
import sys
from pathlib import Path
from string import Template

# ---- Configuration (keep in sync with references/verdict-rules.md and SKILL.md) ----
PASS_ABOVE = 90.0        # PASSED needs a weighted score strictly greater than this
BORDERLINE_MIN = 75.0    # BORDERLINE needs a weighted score of at least this (inclusive)
MANDATORY_PASS = 3       # each mandatory criterion must score at least this to be PASSED
MIN_STRONG = 2           # strong use cases needed to be PASSED
STRONG_MIN_TIER = 3      # a strong use case must be at least L3 (composed workflow)

# Complexity is not a scored criterion. The per-use-case tier (1-5) is kept only as a
# non-triviality floor for "strong" use cases and as evidence for technical depth.
# key, label, weight, mandatory
CRITERIA = [
    ("technical_depth", "Technical depth and sophistication: agents, skills, hooks, rules and flow", 35, True),
    ("self_contributed", "Strong self-contributed use cases", 25, True),
    ("adoption", "Adoption metrics", 20, True),
    ("quality_practices", "Guardrails, evals and observability", 10, False),
    ("production", "Production experience", 10, True),
]
HAND_SCORED = ["technical_depth", "adoption", "quality_practices", "production"]
TIER_NAMES = {1: "L1 Prompting", 2: "L2 Assisted workflow", 3: "L3 Composed workflow",
              4: "L4 Orchestrated pipeline", 5: "L5 Platform"}
SCORE_WORDS = {0: "absent", 1: "weak", 2: "partial", 3: "adequate", 4: "strong", 5: "exceptional"}
SEV_ORDER = {"blocker": 0, "major": 1, "minor": 2}
BOOL_FLAGS = ["self_contributed", "tech_detail", "flow_clear", "has_metrics", "in_production",
              "has_guardrails", "has_evals", "has_observability"]
CRIT_KEYS = [c[0] for c in CRITERIA]

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = SKILL_DIR / "assets" / "templates"


def die(msg):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(2)


def validate(card):
    errors = []
    if not isinstance(card.get("candidate"), dict) or not card["candidate"].get("name"):
        errors.append("candidate.name is required")
    ucs = card.get("use_cases")
    if not isinstance(ucs, list):
        errors.append("use_cases must be a list (may be empty)")
        ucs = []
    for i, uc in enumerate(ucs):
        tag = "use_cases[%d]" % i
        if not isinstance(uc, dict):
            errors.append(tag + " must be an object")
            continue
        if not uc.get("title"):
            errors.append(tag + ".title is required")
        t = uc.get("tier")
        if not isinstance(t, int) or isinstance(t, bool) or not 1 <= t <= 5:
            errors.append(tag + ".tier must be an integer 1-5")
        for f in BOOL_FLAGS:
            if not isinstance(uc.get(f, False), bool):
                errors.append("%s.%s must be true or false" % (tag, f))
    scores = card.get("scores")
    if not isinstance(scores, dict):
        errors.append("scores must be an object")
        scores = {}
    for k in HAND_SCORED:
        v = scores.get(k)
        if not isinstance(v, int) or isinstance(v, bool) or not 0 <= v <= 5:
            errors.append("scores.%s must be an integer 0-5" % k)
    for j, g in enumerate(card.get("gaps", [])):
        if not isinstance(g, dict):
            errors.append("gaps[%d] must be an object" % j)
            continue
        if g.get("criterion") not in CRIT_KEYS:
            errors.append("gaps[%d].criterion must be one of %s" % (j, CRIT_KEYS))
        if g.get("severity") not in SEV_ORDER:
            errors.append("gaps[%d].severity must be blocker, major or minor" % j)
        if not g.get("finding") or not g.get("fix"):
            errors.append("gaps[%d] needs finding and fix" % j)
    return errors


def is_strong(uc):
    return (uc["tier"] >= STRONG_MIN_TIER and uc.get("self_contributed", False)
            and uc.get("tech_detail", False) and uc.get("flow_clear", False))


def derive(card):
    ucs = card["use_cases"]
    strong = [u for u in ucs if is_strong(u)]
    own = [u for u in ucs if u.get("self_contributed", False)]
    n = len(strong)
    if n == 0:
        self_score = 1 if own else 0
    else:
        self_score = {1: 2, 2: 3, 3: 4}.get(n, 5)
    return self_score, strong


def gate_issues(scores, n_strong):
    """Mandatory requirements that must hold in addition to the score for PASSED."""
    issues = []
    if n_strong < MIN_STRONG:
        issues.append("Only %d strong self-contributed use case(s); %d are required." % (n_strong, MIN_STRONG))
    for k, lab, w, m in CRITERIA:
        if m and scores[k] < MANDATORY_PASS:
            issues.append("Mandatory criterion '%s' scored %d (needs %d or higher)." % (k, scores[k], MANDATORY_PASS))
    return issues


def verdict_for(scores, total, n_strong):
    gates = gate_issues(scores, n_strong)
    if total < BORDERLINE_MIN:
        return "FAILED", ["Weighted score %.1f is below %d." % (total, BORDERLINE_MIN)] + gates
    if total > PASS_ABOVE:
        if not gates:
            return "PASSED", ["Weighted score %.1f is above %d and all mandatory requirements are met "
                              "(%d strong use cases)." % (total, PASS_ABOVE, n_strong)]
        return "BORDERLINE", ["Weighted score %.1f is above %d, but a mandatory requirement is not met, "
                              "so the result is capped at Borderline." % (total, PASS_ABOVE)] + gates
    return "BORDERLINE", ["Weighted score %.1f is between %d and %d." % (total, BORDERLINE_MIN, PASS_ABOVE)] + gates


def pct(n, d):
    return int(round(100.0 * n / d)) if d else 0


def build_blocks(card, scores, total, strong, verdict, reasons, warnings):
    ucs = card["use_cases"]
    label = {c[0]: c[1] for c in CRITERIA}

    lines = ["| Criterion | Weight | Mandatory | Score (0-5) | Weighted | Status |",
             "|---|---:|---|---:|---:|---|"]
    for k, lab, w, m in CRITERIA:
        s = scores[k]
        if m:
            status = "Meets bar" if s >= MANDATORY_PASS else "Below bar"
        else:
            status = "Strong" if s >= 4 else ("Developing" if s >= 2 else "Not shown")
        lines.append("| %s | %d%% | %s | %d (%s) | %.1f | %s |" % (
            lab, w, "Yes" if m else "No", s, SCORE_WORDS[s], w * s / 5.0, status))
    lines.append("| **Total** | 100% | | | **%.1f / 100** | **%s** |" % (total, verdict))
    score_table = "\n".join(lines)

    if ucs:
        uc_lines = ["| # | Use case | Tier (unscored) | Own work | Tech detail | Clear flow | Metrics | Production | Strong |",
                    "|---|---|---|---|---|---|---|---|---|"]

        def yn(b):
            return "Yes" if b else "No"
        for i, u in enumerate(ucs, 1):
            uc_lines.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                i, u["title"], TIER_NAMES[u["tier"]], yn(u.get("self_contributed")),
                yn(u.get("tech_detail")), yn(u.get("flow_clear")), yn(u.get("has_metrics")),
                yn(u.get("in_production")), "**Yes**" if is_strong(u) else "No"))
        use_case_table = "\n".join(uc_lines)
    else:
        use_case_table = "_No distinct use cases were found in the deck._"

    n = len(ucs)
    cov = "Guardrails %d%%, evals %d%%, observability %d%% of use cases (%d use cases)." % (
        pct(sum(1 for u in ucs if u.get("has_guardrails")), n),
        pct(sum(1 for u in ucs if u.get("has_evals")), n),
        pct(sum(1 for u in ucs if u.get("has_observability")), n), n)

    gaps = sorted(card.get("gaps", []),
                  key=lambda g: (CRIT_KEYS.index(g["criterion"]), SEV_ORDER[g["severity"]]))

    def render_gaps(gap_list):
        if not gap_list:
            return "_None recorded._"
        out, cur = [], None
        for g in gap_list:
            if g["criterion"] != cur:
                cur = g["criterion"]
                out.append("\n### %s\n" % label[cur])
            sl = g.get("slides") or []
            if sl:
                where = " (slide%s %s)" % ("s" if len(sl) > 1 else "", ", ".join(str(x) for x in sl))
            else:
                where = " (whole deck)"
            out.append("- **[%s]**%s %s\n  - **How to fix:** %s" % (
                g["severity"].upper(), where, g["finding"], g["fix"]))
        return "\n".join(out).strip()

    all_gaps = render_gaps(gaps)
    prep_gaps = render_gaps([g for g in gaps if scores[g["criterion"]] < 5])

    # Path to pass (candidate-facing: no weights or numeric thresholds disclosed)
    path = []
    for k, lab, w, m in CRITERIA:
        if m and scores[k] < MANDATORY_PASS:
            path.append("**%s** is below the required level. Bring it up to at least adequate." % lab)
    if len(strong) < MIN_STRONG:
        path.append("Show at least %d strong use cases: a composed workflow or better (several components working "
                    "together), built by you, with the components and the end-to-end flow explained. Currently %d."
                    % (MIN_STRONG, len(strong)))
    weak = sorted([c for c in CRITERIA if scores[c[0]] < 4], key=lambda c: -c[2])
    if weak:
        path.append("The pass line is high and needs strong evidence in nearly every area. Priority areas, highest "
                    "impact first: " + "; ".join(c[1] for c in weak) + ".")
    path_to_pass = "\n".join("%d. %s" % (i, p) for i, p in enumerate(path, 1)) or "No blocking items."

    strengths = card.get("strengths", [])
    strengths_block = "\n".join("- " + s for s in strengths) if strengths else "_None recorded._"
    ev = card.get("evidence", {})
    ev_block = "\n".join("- **%s:** %s" % (label[k], ev[k]) for k in label if ev.get(k)) or "_None recorded._"
    integ = card.get("integrity_flags", [])
    integ_block = "\n".join("- " + s for s in integ) if integ else "_No integrity concerns recorded._"

    return {
        "score_table": score_table, "use_case_table": use_case_table, "coverage": cov,
        "all_gaps": all_gaps, "prep_gaps": prep_gaps, "path_to_pass": path_to_pass,
        "strengths": strengths_block, "evidence": ev_block, "integrity": integ_block,
        "reasons": "\n".join("- " + r for r in reasons),
        "warnings": "\n".join("- " + w for w in warnings) if warnings else "_None._",
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scorecard")
    ap.add_argument("--out-dir")
    args = ap.parse_args()

    path = Path(args.scorecard)
    try:
        card = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        die("cannot read scorecard: %s" % e)
    errs = validate(card)
    if errs:
        die("invalid scorecard:\n  - " + "\n  - ".join(errs))

    self_score, strong = derive(card)
    scores = {k: card["scores"][k] for k in HAND_SCORED}
    scores["self_contributed"] = self_score

    total = round(sum(w * scores[k] / 5.0 for k, lab, w, m in CRITERIA), 1)
    verdict, reasons = verdict_for(scores, total, len(strong))

    warnings = []
    gap_crit = {g["criterion"] for g in card.get("gaps", [])}
    for k, lab, w, m in CRITERIA:
        # Failed and Borderline reports must explain every area scored below 4.
        if verdict in ("FAILED", "BORDERLINE") and scores[k] < 4 and k not in gap_crit:
            warnings.append("No gap recorded for '%s' (score %d). Add the missing evidence and the fix." % (k, scores[k]))
    if verdict == "FAILED" and not card.get("gaps"):
        warnings.append("Failed verdict without any gaps: the candidate cannot act on this. Add gaps.")

    blocks = build_blocks(card, scores, total, strong, verdict, reasons, warnings)

    cand = card["candidate"]
    mapping = {
        "candidate_name": cand["name"],
        "role": cand.get("role", "not stated"),
        "tools": ", ".join(cand.get("tools", [])) or "not stated",
        "submission": cand.get("submission", "n/a"),
        "reviewed_on": card.get("reviewed_on", "n/a"),
        "verdict": verdict.title(),
        "total": "%.1f" % total,
        "n_strong": str(len(strong)),
        "first_name": cand["name"].split()[0],
        "sender_name": card.get("sender_name") or "AI Native Engineer Assessment Team",
    }
    mapping.update(blocks)

    suffix = {"PASSED": "passed", "FAILED": "failed", "BORDERLINE": "borderline"}[verdict]
    try:
        report = Template((TEMPLATE_DIR / ("report_%s.md" % suffix)).read_text(encoding="utf-8")).safe_substitute(mapping)
        # Candidate-facing reply: no scores, weights or reviewer notes.
        reply = Template((TEMPLATE_DIR / ("candidate_response_%s.md" % suffix)).read_text(encoding="utf-8")).safe_substitute(mapping)
    except OSError as e:
        die("cannot read template: %s" % e)

    out_dir = Path(args.out_dir) if args.out_dir else path.resolve().parent
    out_dir.mkdir(parents=True, exist_ok=True)
    result = {
        "candidate": cand["name"], "verdict": verdict, "weighted_score": total,
        "scores": scores, "strong_use_cases": [u["title"] for u in strong],
        "reasons": reasons, "warnings": warnings,
        "thresholds": {"passed_if_above": PASS_ABOVE, "borderline_from": BORDERLINE_MIN,
                       "mandatory_min_score": MANDATORY_PASS, "min_strong": MIN_STRONG},
    }
    (out_dir / "verdict.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (out_dir / "report.md").write_text(report, encoding="utf-8")
    (out_dir / "candidate_response.md").write_text(reply, encoding="utf-8")

    print("Candidate : %s" % cand["name"])
    print("Verdict   : %s" % verdict)
    print("Score     : %.1f / 100  (strong use cases: %d)" % (total, len(strong)))
    for r in reasons:
        print("  - " + r)
    for w in warnings:
        print("WARNING: " + w, file=sys.stderr)
    print("Wrote %s, %s and %s" % (out_dir / "verdict.json", out_dir / "report.md", out_dir / "candidate_response.md"))


if __name__ == "__main__":
    main()
