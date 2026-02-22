# Product Vision

Hexi aims to make coding-agent execution boring, inspectable, and composable.

## The operating principle

Model output is treated as structured data, not trusted prose.

That means:

- strict plan parsing before execution,
- policy checks before command/file actions,
- structured event logs for every run.

## Why this design exists

Many agent tools optimize for autonomy first. Hexi optimizes for control first.

This tradeoff is deliberate for teams that need:

- predictable local behavior,
- easier debugging,
- clean architectural boundaries,
- safer adoption in real repositories.

## Direction

Hexi will continue expanding through adapters and policy capabilities while preserving the same core contract:

- one invocation,
- one validated plan,
- one auditable outcome.
