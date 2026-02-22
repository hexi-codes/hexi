# First Successful Run

This walkthrough is a stricter "first real run" with explicit checks.

## Goal

Produce a small, reviewable code change and verify events are complete.

## Steps

1. Create a branch:
```bash
git checkout -b codex/hexi-first-run
```

2. Confirm setup:
```bash
hexi doctor
```

3. Run a narrow task:
```bash
hexi run "Only edit tests/test_parser.py to add empty-input coverage; run pytest tests/test_parser.py"
```

4. Validate results:
```bash
hexi diff
tail -n 100 .hexi/runlog.jsonl
```

## Success criteria

- Diff is small and understandable.
- Runlog includes `progress`, `review`, and terminal `done`.
- No unexpected file edits outside requested scope.

## If not successful

Use [Action Plans](../concepts/action-plans.md) plus `hexi plan-check` and `hexi apply` for deterministic troubleshooting.
