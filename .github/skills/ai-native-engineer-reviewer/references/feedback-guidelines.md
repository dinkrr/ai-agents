# Writing gaps and feedback

Every gap in the scorecard has: `criterion` (technical_depth, self_contributed, adoption, quality_practices or production), `severity`, `slides`, `finding`, `fix`.

- **severity**: `blocker` (keeps the candidate from passing, or from being above Failed), `major` (lowers a mandatory score), `minor` (polish or the non-mandatory area).
- **slides**: list of slide numbers, or empty if the item is missing from the whole deck.
- **finding**: what is missing or weak, stated as an observation, not a judgement of the person.
- **fix**: the specific thing to add or change so the criterion improves. Say what to show, not just "add more detail".

Because the pass line is high (above 90 out of 100), record a gap for every criterion scored below 4, not only those below 3. The script warns about any that are missing. Use cases that are only prompts or a single rule (L1 to L2) are reported as a technical depth gap, with the fix "show a composed workflow where several components work together".

## Good and bad

Bad: "Technical depth is lacking."

Good: finding "Use case 2 (slides 7 to 9) says a skill and hooks were created, but does not say what the skill instructs or which hook event is used." Fix: "Add the skill name and trigger, its steps, and for each hook the event (for example PostToolUse), the command it runs, and what happens when it fails. A short file tree or a config excerpt works well."

Bad: "Adoption is unclear."

Good: finding "Slide 12 states 'widely adopted' without numbers." Fix: "Give the number of users and teams, the period, how often it runs, and a before and after figure for one measure such as test authoring time, with where the figure comes from."

## Failed reports (weighted score below 75)

List every gap, including minor ones, grouped by criterion, so the candidate can fix everything in one round. End with the "Path to pass" list. Do not promise that fixes guarantee a pass; say what the resubmission will be scored against.

## Borderline reports (75 to 90, or above 90 with a mandatory requirement missing)

List the areas to prepare before the main assessment, in priority order, each with what to bring or be ready to demonstrate (for example "be ready to walk through the hook config for use case 2"). State that the assessment can proceed.

## Passed reports (above 90 with mandatory requirements met)

Name the strengths with slide references and add optional improvements for any criterion below 5. Add suggested focus areas for the main assessment.

## Tone

Respectful and direct. Describe the deck, not the person. Avoid superlatives and vague praise. Do not reveal weights or numeric thresholds to the candidate. Never disclose another candidate's information.
