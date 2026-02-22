# Hexi Documentation

Hexi is a local-first, contract-driven coding-agent runtime for Python teams that want strict execution boundaries and clear audit trails.

## What Hexi does today

- Runs one agent step per invocation (`hexi run`).
- Parses strict ActionPlan JSON before any side effects.
- Executes only policy-allowed commands and repo-scoped file operations.
- Emits structured events to console and `.hexi/runlog.jsonl`.

## Recommended reading path

1. [Quickstart](tutorials/quickstart.md)
2. [First Successful Run](tutorials/first-run.md)
3. [CLI](reference/cli.md)
4. [Action Plans](concepts/action-plans.md)
5. [Troubleshoot Failing Runs](how-to/troubleshoot-runs.md)

## Product boundaries

Hexi is intentionally focused:

- single-step execution,
- local repository workflows,
- explicit policies,
- adapter-based integrations.

This keeps behavior inspectable and refactors low-risk.

## If you are integrating into your own codebase

Start with [Embedded Python](tutorials/embedded-usage.md), then review [Hexagonal Architecture](reference/architecture.md).
