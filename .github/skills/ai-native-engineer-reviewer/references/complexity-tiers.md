# Use case tiers (classification, not scored)

Tier each use case on what was built and how it operates. The tier is **not** a scored criterion. It is used in two places only: a use case must be L3 or above to count as strong (criterion 2), and the tier is evidence when scoring technical depth and sophistication (criterion 1). Choose the highest tier whose description is fully met.

| Tier | Name | Description |
|-----:|------|-------------|
| L1 | Prompting | Ad hoc prompts or chat to generate snippets, explanations or test data. No saved configuration, no repeatability. |
| L2 | Assisted workflow | One saved instruction set (single rule file, prompt file or skill) for a repeated task in one repo. Human drives each step. |
| L3 | Composed workflow | Several components work together for a multi-step task, for example a skill plus rules plus a hook, or an agent plus an MCP server. Repeatable by others, with defined inputs and outputs and human review points. |
| L4 | Orchestrated pipeline | Multiple agents or stages with handoffs (for example requirements to code to tests to review), integration with external systems (Jira, CI, Git hosting, test infrastructure, MCP servers), hooks enforcing policy, and recovery from failures. |
| L5 | Platform | Reusable, versioned platform or framework others build on: shared skill and agent library, evals gating changes, observability, onboarding docs, support model, multi-team use. |

## Examples by role

Developer:

- L1: Asks Copilot to explain legacy code.
- L2: A `CLAUDE.md` with coding standards to keep generated code consistent in one service.
- L3: A skill that scaffolds a new microservice from the team template, with a rules file for conventions and a PostToolUse hook that runs the linter and unit tests after edits.
- L4: Ticket-to-PR pipeline: a Jira MCP reads the story, a planner subagent drafts the design, an implementer subagent codes, a reviewer subagent checks against standards, CI runs the checks, and the human approves at plan and PR stages.
- L5: Internal plugin or template repo providing shared agents, skills and hooks to several teams, with an eval suite, cost dashboard and versioned releases.

Automation tester:

- L1: Asks Cursor to write a Selenium locator.
- L2: A rule file defining page-object conventions so generated Playwright tests match the framework.
- L3: A skill that turns an acceptance-criteria ticket into Playwright tests using the Playwright MCP, with a hook that runs the generated tests and blocks commits when they fail.
- L4: A pipeline that generates tests from requirements, runs them, triages failures (product bug, flaky test, locator drift), self-heals locators through a PR, and files defects through a Jira MCP.
- L5: A shared test-automation agent library across products, with evals on generation quality, flakiness and healing success, and a dashboard.

## Tiering notes

- Count real components, not names on slides. Verify against the described flow.
- Large volume of generated output does not raise the tier. Tier follows design, not volume.
- Domain difficulty (legacy systems, regulated data) can justify the upper end of a tier but not a jump of a whole tier.
- If a use case sits between two tiers because details are missing, give the lower tier and add a gap asking for the missing detail.
