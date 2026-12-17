# Tooling cheat sheet: recognising real evidence

Use this to judge whether a candidate's description matches how the tools work. File locations and feature names change; if something is not listed, check the vendor's current documentation before marking it wrong.

## Claude Code

- Rules and memory: `CLAUDE.md` (project, user, nested directories), optional `.claude/rules/`.
- Subagents: markdown files with YAML frontmatter in `.claude/agents/` (name, description, tools, model) and a system prompt body.
- Skills: folders under `.claude/skills/<name>/` with `SKILL.md` (frontmatter `name` and `description`) and optional `references/`, `assets/`, `scripts/`.
- Slash commands: markdown files in `.claude/commands/`.
- Hooks: configured in `.claude/settings.json`. Events include `PreToolUse`, `PostToolUse`, `UserPromptSubmit`, `Stop`, `SubagentStop`, `SessionStart`, `Notification`. A hook runs a command and can block or modify behaviour through exit codes or JSON output.
- Permissions: allow, ask and deny lists; permission modes; sandboxing.
- MCP: `.mcp.json` or settings; headless runs with `claude -p`; GitHub Actions integration; the Agent SDK.
- Observability: OpenTelemetry metrics and events, usage and cost reports.

## GitHub Copilot

- Rules: `.github/copilot-instructions.md`; path-specific `.github/instructions/*.instructions.md`; `AGENTS.md` is also read.
- Reusable prompts: `.github/prompts/*.prompt.md`.
- Custom agents or chat modes: files under `.github/agents/` (or `.github/chatmodes/` in older versions).
- Agent mode in the IDE, Copilot coding agent (assigned from issues, opens PRs), Copilot code review.
- MCP servers configured in IDE or repository settings.

## Cursor

- Rules: `.cursor/rules/*.mdc` (always, auto-attached by glob, agent-requested, manual); legacy `.cursorrules`; `AGENTS.md`.
- Agent mode, background agents, custom modes, custom commands in `.cursor/commands`.
- MCP: `.cursor/mcp.json`.
- Hooks exist in newer versions; confirm against current docs.
- `.cursorignore` limits what the AI can read (a guardrail).

## Codex (OpenAI)

- Instructions: `AGENTS.md` (global, repo, nested).
- Configuration: `~/.codex/config.toml` (profiles, MCP servers, sandbox and approval policy).
- CLI: interactive and `codex exec` for non-interactive runs; sandbox modes and approval policies are guardrails.
- Cloud tasks, code review and GitHub integration.

## What counts as each building block

| Block | Evidence of real use |
|-------|----------------------|
| Agent / subagent | Named role, tool list, system prompt purpose, how it is invoked or handed off |
| Skill | Name, trigger description, steps, supporting files or scripts |
| Hook | Event, matcher, command, and behaviour on pass and fail |
| Rule | Specific conventions encoded, scope, how it changed output |
| MCP | Server name, which system, which operations, auth and scope limits |
| Eval | Dataset or rubric, metric, run frequency, comparison across versions |
| Observability | Logs, traces, metrics, dashboards, cost or token tracking |

## Common weak signals

- "Configured Cursor rules" with no description of what they say.
- "Created agents" with no role, tools or handoff.
- "Hooks for quality" with no event or action.
- Screenshots of chat output as the only evidence.
