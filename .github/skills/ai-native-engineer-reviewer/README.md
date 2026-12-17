# ai-native-engineer-reviewer

Skill that screens candidate PPT submissions for the AI Native Engineer assessment and returns Passed, Borderline or Failed, with a full review and a ready-to-send candidate reply.

## Criteria (weights out of 100)

Technical depth and sophistication 35, strong self-contributed use cases 25, adoption 20, guardrails/evals/observability 10, production 10. Use case complexity is not scored; the tier is only an L3 floor for "strong" use cases and evidence for technical depth.

## Verdict bands

- Above 90 and mandatory requirements met: Passed
- 75 to 90 inclusive (or above 90 with a mandatory requirement missing): Borderline
- Below 75: Failed

## Install

Zip the `ai-native-engineer-reviewer` folder (the folder itself at the top level of the zip), rename the zip to `ai-native-engineer-reviewer.skill`, and add it as a skill in Claude. Installing from a saved `SKILL.md` alone gives you the rules but not the scripts, references and templates, so install from the full package. Python 3.8+ is needed for the scripts; `defusedxml` is used if installed.

## Smoke tests (run after installing)

```
python3 -I scripts/score.py assets/examples/example_passed.json      --out-dir /tmp/t1   # expect PASSED, 92.0
python3 -I scripts/score.py assets/examples/example_borderline.json  --out-dir /tmp/t2   # expect BORDERLINE, 76.0
python3 -I scripts/score.py assets/examples/example_gate_capped.json --out-dir /tmp/t3   # expect BORDERLINE, 94.0 (production below 3)
python3 -I scripts/score.py assets/examples/example_failed.json      --out-dir /tmp/t4   # expect FAILED, 23.0
python3 -I scripts/extract_pptx.py <any deck>.pptx --markdown
```

Each score.py run writes `verdict.json`, `report.md` and `candidate_response.md`.

## Tuning

Weights, bands and gates are constants at the top of `scripts/score.py` (`CRITERIA`, `PASS_ABOVE`, `BORDERLINE_MIN`, `MANDATORY_PASS`, `MIN_STRONG`). Keep `SKILL.md` and `references/verdict-rules.md` in step with any change.

## Status

The scripts were written without a working shell and checked by hand-tracing only. Run the smoke tests and fix anything that fails before relying on the skill.
