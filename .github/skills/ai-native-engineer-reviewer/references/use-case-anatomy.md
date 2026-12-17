# What a complete use case looks like

Use this as a checklist when mapping the deck. A strong use case answers every item. Missing items become gaps in the report.

1. **Problem and context**: who has the problem, in which AIDLC stage, and what it cost (time, quality, risk) before.
2. **Candidate's role**: what the candidate personally designed and built, versus used or inherited.
3. **Solution design**: the building blocks actually used and what each does.
   - Agents or subagents: role, tools they can use, model or mode, what they hand off.
   - Skills: name, trigger, what it instructs, supporting scripts, templates or reference files.
   - Hooks: event (before or after a tool call, session start, prompt submit, stop), the check or action, and what happens on failure.
   - Rules or instruction files: conventions encoded and where they live.
   - MCP servers or integrations: which systems, which operations are allowed.
   - Only the parts the use case needs. Do not mark a gap for a component the flow does not need.
4. **End-to-end flow**: trigger, inputs, ordered steps, outputs, human approval points, failure handling.
5. **Where and how to use it**: who runs it, in which repo, pipeline or IDE, with what command or action, and an example run (input to output).
6. **Results and adoption**: baseline versus after, number of users or teams, period, frequency, evidence.
7. **Quality controls**: guardrails, evals, observability.
8. **Production status**: where it is in use, since when, and what changed after real use.
9. **Lessons and next steps**: what failed, what was changed, what comes next.

## Reading the flow

Ask: could a teammate who has never seen this use case run it tomorrow from the slides alone? If not, `flow_clear` is false. Typical shortfalls: no trigger, steps that skip who or what performs them, no output example, no explanation of when to use it, or a diagram with unlabelled boxes.

## Reading ownership

Strongest evidence first: a repo or PR authored by the candidate; details only the builder would know (design trade-offs, failures, iterations); a stated personal contribution with scope; endorsement from a team lead. Weak: "I was part of the team that...".
