# Verdict rules

Implemented in `scripts/score.py`. If the script cannot be run, apply these rules by hand and state that the result was computed manually.

## Weights

Use case complexity is no longer scored. Its 20 points were redistributed: +10 to technical depth, +5 to self-contributed use cases, +5 to adoption.

| Key | Criterion | Weight | Mandatory | Points per score step |
|-----|-----------|-------:|-----------|---:|
| technical_depth | Technical depth, sophistication and flow | 35 | yes | 7 |
| self_contributed | Strong self-contributed use cases | 25 | yes | 5 |
| adoption | Adoption metrics | 20 | yes | 4 |
| quality_practices | Guardrails, evals, observability | 10 | no | 2 |
| production | Production experience | 10 | yes | 2 |

Weighted score (out of 100) = sum over criteria of weight x score / 5.

## Derived score

self_contributed: from the count of strong use cases (tier L3 or above, self_contributed, tech_detail, flow_clear all true): 0 strong and none self-contributed = 0, 0 strong with some self-contributed = 1, then 1 = 2, 2 = 3, 3 = 4, 4 or more = 5. The tier is an unscored classification used only for this L3 floor and as evidence for technical depth.

## Score bands (the decision)

| Weighted score | Result |
|---|---|
| Above 90 (91 or more) | **Passed**, provided the mandatory requirements below are met |
| 75 to 90 (both inclusive) | **Borderline** |
| Below 75 | **Failed** |

## Mandatory requirements for Passed

A score above 90 is necessary but not enough. Passed also needs:

- every mandatory criterion scored 3 or higher (guardrails/evals/observability is not mandatory and may be low), and
- at least 2 strong self-contributed use cases.

If the score is above 90 but one of these is missing, the result is capped at **Borderline** and the report names the missing requirement. These requirements never turn a score of 75 or more into Failed; only the score does that.

## Worked examples

- Depth 5, self 5, adoption 4, quality 4, production 4: 35+25+16+8+8 = 92. Passed.
- Depth 4, self 4, adoption 4, quality 3, production 3: 28+20+16+6+6 = 76. Borderline.
- Depth 5, self 5, adoption 5, quality 5, production 2: 35+25+20+10+4 = 94, but production is below 3. Capped at Borderline.
- Depth 2, self 1, adoption 1, quality 0, production 0: 14+5+4+0+0 = 23. Failed.
- All five at 4: 80. Borderline. To pass, a candidate needs roughly 4.5 on average, so strong evidence in nearly every area.

## Why the bar is high

Scores are whole numbers, so the total moves in steps of 2 to 7 points. Above 90 means very strong work on nearly every criterion; a single 3 on technical depth (7 points per step) or on self-contributed use cases (5 points per step) usually makes Passed impossible. Adjust `PASS_ABOVE` and `BORDERLINE_MIN` at the top of `score.py` if the organisation wants a different bar, and update this file and SKILL.md.
