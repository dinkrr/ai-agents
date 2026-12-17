# Role guidance and AIDLC stages

AIDLC stages: requirements and planning, design, implementation, unit and integration testing, code review, build and release (CI/CD), operations and support, documentation and knowledge.

## Developer

Expect use cases in: implementation scaffolding, refactoring and migration, code review, test generation, documentation, ticket-to-PR flows, incident analysis, dependency upgrades.

Strong signals: automation of repeatable engineering tasks end to end, rules that enforce team conventions, hooks that run lint, tests or security checks, integration with Git hosting, CI and issue trackers, measurable cycle-time improvement.

## Automation tester

Expect use cases in: test design from requirements, test script generation (Playwright, Selenium, Cypress, API tests), test data generation, self-healing locators, flaky-test triage, failure analysis and defect filing, regression selection, test reporting.

Strong signals: tests generated from acceptance criteria and executed automatically, framework conventions encoded as rules (page objects, naming, waits), Playwright or similar MCP for live browser exploration, triage that separates product bugs from test issues, metrics on coverage, flakiness, maintenance time and defect escape rate.

## How the role changes scoring

The rubric is the same for both roles. The role changes only what counts as meaningful evidence. A tester is not expected to show application code generation; a developer is not expected to show locator healing.

## Breadth

Breadth across AIDLC stages is a plus within technical depth (a 4 or 5), not a requirement. Do not penalise a candidate for focusing on one stage if the depth is real.
