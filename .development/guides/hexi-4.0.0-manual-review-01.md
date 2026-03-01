# Hexi 4.0.0 Manual Review 01

Audience: product architect / maintainer
Purpose: fast technical orientation + reproducible DX walkthrough + strategic critique
Status: internal working manual (ad hoc)

---

## 1. Why this document exists

Hexi has grown quickly from a minimal one-step coding runtime into a stronger execution substrate with:

- strict action-plan execution
- loop and interactive chat flows
- session persistence
- richer runtime protocol contracts

The implementation pace is naturally faster than human onboarding pace. This manual exists to close that gap: it gives you a single place to internalize what Hexi is now, exercise it hands-on, and evaluate whether the current shape is the right one for product direction.

This document blends three modes:

1. Technical explanation of architecture and key contracts.
2. Reproducible command-by-command product walkthrough in terminal.
3. Critique and alternative design paths to sharpen roadmap decisions.

---

## 2. Product snapshot: what Hexi is right now

At the moment, Hexi is a local-first, contract-driven coding-agent runtime with a CLI.

Core behavior:

- `hexi run "task"` executes one model-planned step.
- `hexi apply --plan ...` executes a validated plan without calling model APIs.
- `hexi loop` composes repeated one-step runs under explicit stop conditions.
- `hexi chat` adds interactive operator control over loop execution.

Key safety posture:

- command allowlist policy
- repo-scoped path safety
- bounded context extraction
- structured run events + runlog

Key persistence posture:

- `.hexi/config.toml`
- `.hexi/local.toml`
- `.hexi/runlog.jsonl`
- `.hexi/sessions/<session_id>/state.json`
- `.hexi/sessions/<session_id>/events.jsonl`

---

## 3. Mental model in one page

Think of Hexi as three stacked layers:

1. **Execution kernel (core)**
   - domain models
   - contracts (ports)
   - use-cases (`RunStepService`, `RunLoopService`, `SessionService`, query service)

2. **Adapter layer**
   - model adapters
   - local git workspace adapter
   - local command execution adapter
   - file memory + session storage adapters
   - console event sink adapter

3. **Transport/UI layer**
   - CLI commands (`run`, `loop`, `chat`, etc.)

The architectural intent is that transport adapters should become thinner over time, while orchestration lives in core services.

---

## 4. Architecture walkthrough (technical)

### 4.1 Domain contracts

Main domain objects (high signal):

- `Event`
- `ModelConfig`
- `Policy`
- `StepResult`

Runtime protocol additions:

- `RuntimeEvent` (envelope around events for transport/session streams)
- `SessionState`

These are now backed by JSON schemas in `docs/contracts`.

### 4.2 Core use-cases

- `RunStepService`: one-step, model-planned execution
- `RunLoopService`: supervised repeated step engine + stop classification
- `SessionService`: application orchestration over loop + persistence
- `SessionQueryService`: read-side session inspection abstraction

This is a meaningful increase in hexagonality compared to earlier CLI-centric orchestration.

### 4.3 Ports and adapters

Ports isolate core from side effects:

- model
- workspace
- exec
- memory
- event sink
- session store

Adapters currently provide file+local implementations. This is good for velocity and testability.

---

## 5. Step-by-step local product tour (reproducible)

This section is intentionally command-heavy. Run exactly as written.

### 5.1 Environment setup

```bash
cd /Users/gnrfan/code/floss/hexi

python -m venv .env
source .env/bin/activate

python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

### 5.2 Baseline verification

```bash
hexi --version
hexi --help
```

Expected:

- version prints
- help lists commands including `run`, `loop`, `chat`, `apply`, `plan-check`, `doctor`, `new`, `demo`

### 5.3 Initialize runtime state

```bash
hexi init
```

Inspect generated files:

```bash
ls -la .hexi
cat .hexi/config.toml
cat .hexi/local.toml
```

### 5.4 Configure provider/model

```bash
hexi onboard
```

Use whichever provider you currently test with. If you use local secrets fallback, confirm `.hexi/local.toml` was updated.

### 5.5 Diagnose setup

```bash
hexi doctor
hexi doctor --probe-model
```

Expected:

- provider/model shown
- key source visible (`env` or `local`)
- probe returns either pass or a clear warning reason

### 5.6 Validate ActionPlan contract before executing

```bash
hexi plan-check --file examples/action_plans/mixed_step.json
```

Then deterministic execution:

```bash
hexi apply --plan examples/action_plans/mixed_step.json --task "manual contract replay"
```

Inspect logs:

```bash
tail -n 50 .hexi/runlog.jsonl
hexi diff
```

### 5.7 One-step model run

```bash
hexi run "Add one tiny parser edge-case test and run pytest"
```

Inspect:

```bash
hexi diff
tail -n 80 .hexi/runlog.jsonl
```

### 5.8 Supervised loop run

```bash
hexi loop "Improve tests for parser error handling" --max-steps 3
```

If prompted for blocking input, provide a narrow follow-up instruction.

Inspect session artifacts:

```bash
find .hexi/sessions -maxdepth 3 -type f | sort
cat .hexi/sessions/*/state.json
cat .hexi/sessions/*/events.jsonl | tail -n 20
```

### 5.9 Interactive chat flow

```bash
hexi chat --task "Improve one test and then stop" --max-steps 4
```

During prompts:

- answer yes/no to continue
- optionally provide next instruction
- try blank input at a blocking prompt to verify cancel behavior

Re-inspect session files after run.

### 5.10 Run full automated checks

```bash
PYTHONPATH=src pytest -q
mkdocs build -q
```

---

## 6. Developer-experience review script (manual checklist)

Use this quick checklist after each local review:

1. Is first-time setup understandable without docs hopping?
2. Does `doctor` explain failures in action-oriented language?
3. Is `plan-check` good enough to debug malformed plans quickly?
4. Does `chat` behavior feel predictable under blocking questions?
5. Are session files discoverable and readable enough for debugging?
6. Do exit codes match operator expectations?
7. Does CLI output remain useful at default verbosity?
8. Are verbose modes adding concrete debugging value?
9. Can you quickly inspect what happened without reading code?
10. Would a new maintainer infer boundaries from code layout alone?

---

## 7. Product critique: what is strong today

### 7.1 Strong decision: one-step kernel first

Starting with one-step execution created a stable safety and debugging base.

Benefits now visible:

- deterministic troubleshooting via `apply`
- clean policy enforcement boundary
- narrow blast radius per invocation
- stronger testability than monolithic autonomous loops

### 7.2 Strong decision: file-based persistence early

Using `.hexi` file state before DB was pragmatic:

- easy inspectability
- zero infra dependency
- immediate portability

### 7.3 Strong decision: runtime protocol formalization

Adding schemas for runtime/session contracts is the right move for future transport adapters (WS/REST/gRPC/MCP).

---

## 8. Product critique: where shape is still rough

### 8.1 CLI is still broad

Even with `SessionService`, `cli.py` remains large and behavior-heavy.

Risk:

- transport logic and product semantics can re-entangle over time.

### 8.2 Session observability is file-level, not command-level

There is no first-class CLI for session inspection yet (`session list/show/events`).

Consequence:

- debugging sessions means manual filesystem inspection.

### 8.3 Loop semantics are practical but still simple

Current stop semantics are useful, but no advanced policy hooks exist yet for:

- confidence thresholds
- tool-class gating
- branch/CI gates by step type

### 8.4 Protocol maturity still pre-transport

Schemas exist, but no official network transport adapter yet. This is expected, but it delays real integration testing in IDE-like clients.

---

## 9. Alternate product shapes we could have taken

This section is intentionally speculative.

### Path A: “Autonomy-first” (what we did not choose)

Build full autonomous loop first, then add constraints.

Pros:

- flashy demos faster
- immediate perception of agent power

Cons:

- difficult debugging
- brittle safety retrofits
- high refactor pain once users depend on behavior

Verdict: likely wrong for Hexi’s long-term maintainability goals.

### Path B: “Server-first” (what we delayed)

Start with daemon/REST/WS as primary interface.

Pros:

- immediate integration surface for tools
- clean separation from terminal UI

Cons:

- higher operational complexity too early
- slower local developer onboarding
- more moving parts before contracts stabilize

Verdict: sensible second phase, not first phase.

### Path C: “DB-first” state model (what we intentionally skipped)

Pros:

- richer queries and filtering from day one
- easier analytics evolution

Cons:

- migration and schema burden
- less transparent state during rapid prototyping

Verdict: file-first was correct for speed + clarity.

---

## 10. Strategic guidance for next milestone

Recommended priority stack:

1. **Session UX completion**
   - add `hexi session list/show/events/cancel/resume`
   - back these commands with `SessionQueryService` + `SessionService`

2. **Transport adapter MVP**
   - WebSocket adapter over current protocol schemas
   - no new orchestration logic in transport layer

3. **Stress and property test expansion**
   - scenario matrix + invariants for `chat` and `loop`
   - malformed persistence and interruption recovery coverage

4. **CLI slimming iteration**
   - move remaining flow logic into app services

5. **Release discipline**
   - cut a clean `0.4.0` when session lifecycle + protocol + tests feel complete

---

## 11. Hands-on “architect drills” (high-value exercises)

### Drill 1: Failure recovery literacy

Goal: prove you can recover from a failed loop quickly.

1. run `hexi loop` with a task likely to trigger blocked command
2. inspect `state.json`
3. inspect `events.jsonl`
4. run `hexi apply` with a corrected plan
5. compare event trails

### Drill 2: Human-in-the-loop ergonomics

Goal: assess if `chat` prompts are enough for real operator control.

1. run `hexi chat --max-steps 5`
2. intentionally alternate `continue` and `stop`
3. trigger at least one blocking question
4. inspect session file trajectory
5. note friction points and propose text/flow improvements

### Drill 3: Contract stability confidence

Goal: verify protocol confidence before transport work.

1. run full test suite
2. manually inspect runtime schema files
3. inspect runtime event payloads in session events
4. confirm they align with schema assumptions

---

## 12. Product identity notes (architect perspective)

Hexi is starting to occupy an under-served product slot:

- less toy-like than prompt wrappers
- less opaque than autonomy-first agent shells
- more maintainable than “demo-first” architectures

Its differentiator is not raw autonomy; it is controlled, inspectable agent execution with contracts that are explicit and evolvable.

That positioning can work if we preserve discipline:

- never let transport concerns leak into core semantics
- keep operator control first-class
- keep protocol contracts versioned and tested

---

## 13. Suggested personal review cadence

For each minor release cycle:

1. run setup + doctor + plan-check + apply + run + loop + chat in one sitting
2. inspect state files directly
3. list one architecture debt item and one DX debt item
4. add/adjust one stress test that would have caught that debt

This keeps product perspective grounded in actual behavior, not just code changes.

---

## 14. Appendix: command quick-reference

```bash
# setup
python -m venv .env
source .env/bin/activate
python -m pip install -e ".[dev]"

# initialize / configure
hexi init
hexi onboard
hexi doctor
hexi doctor --probe-model

# contract tooling
hexi plan-check --file examples/action_plans/mixed_step.json
hexi apply --plan examples/action_plans/mixed_step.json --task "debug"

# execution
hexi run "<task>"
hexi loop "<task>" --max-steps 3
hexi chat --task "<task>" --max-steps 6

# inspect
tail -n 80 .hexi/runlog.jsonl
find .hexi/sessions -maxdepth 3 -type f | sort

# quality gates
PYTHONPATH=src pytest -q
mkdocs build -q
```

---

End of manual review 01.
