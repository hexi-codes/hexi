# Quickstart

This is the fastest path to a valid end-to-end run.

## 1) Install

```bash
pip install -e .
```

Optional OpenRouter adapters:

```bash
pip install -e ".[openrouter]"
```

## 2) Initialize Hexi state in your current folder

```bash
hexi init
```

This creates `.hexi/config.toml`, `.hexi/local.toml`, and `.hexi/runlog.jsonl`.

## 3) Configure provider and model

```bash
hexi onboard
```

## 4) Validate setup

```bash
hexi doctor
```

Expected: provider/model detected and key source not `none`.

## 5) Run one agent step

```bash
hexi run "Add one focused parser edge-case test and run pytest"
```

## 6) Inspect output

```bash
hexi diff
tail -n 50 .hexi/runlog.jsonl
```

If the run fails, go directly to [Troubleshoot Failing Runs](../how-to/troubleshoot-runs.md).
