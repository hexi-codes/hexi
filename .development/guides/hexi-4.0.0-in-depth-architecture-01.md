# Hexi 4.0.0 In-Depth Architecture 01

Authoring context: internal architecture manuscript
Audience: product architect, maintainers, and future core contributors
Version lens: 4.0.0 direction over current runtime foundation

---

## Table of Contents

1. Why Hexi Exists
2. The Product Category Hexi Is Trying to Define
3. Design Principles That Shape Every Decision
4. The Runtime Philosophy: Constrain Intelligence, Expand Reliability
5. Hexagonal Architecture in Practice
6. Domain Model and Contracts
7. Ports as Strategic Boundaries
8. Use-Case Services as the True Product Core
9. Model Adapters and Provider Strategy
10. Workspace and Execution Safety
11. Event System as Operational Truth
12. ActionPlan Contract as a Control Surface
13. Session, Loop, and Human-in-the-Loop Control
14. CLI as Transport Adapter, Not Product Brain
15. Persistence Strategy: Why Files First
16. Testing Philosophy and Confidence Engineering
17. Documentation as Architecture, Not Marketing
18. Alternative Roads We Could Have Taken
19. What 4.0.0 Should Mean
20. Long-Term Vision and Architectural North Star

---

## Chapter 1: Why Hexi Exists

Hexi exists because most coding-agent systems optimize for impressive demonstrations before they optimize for maintainable behavior. In the short term, this feels exciting: autonomous loops, broad tool freedom, and impressive one-shot edits. In the medium term, teams hit the same wall: unclear boundaries, hard-to-debug side effects, accidental policy leakage, and brittle transport-specific logic that quietly rewrites architecture constraints.

Hexi responds to that wall by starting with an explicit thesis: coding-agent systems are most valuable when their behavior is inspectable, bounded, and composable. Inspectable means an operator can understand what happened from structured traces. Bounded means every side effect passes through policy and scope constraints. Composable means the same core use-cases can be driven from a CLI today and network transports tomorrow without rewriting behavior.

This framing intentionally treats agent orchestration as a software architecture problem, not a prompting trick. The model is a component, not the system. A strong model can increase capability; a strong architecture increases survivability.

Hexi therefore aims to be less magical and more dependable. It privileges contracts over heuristics, explicit state over hidden memory, and deliberate operator controls over opaque autonomy. This is not an anti-agent position. It is a pro-maintainer position.

The deepest purpose is not to build one more agent shell. It is to establish a maintainable substrate for agentic coding workflows that can evolve for years without forcing a rewrite every time provider APIs, transport channels, or operator expectations shift.

---

## Chapter 2: The Product Category Hexi Is Trying to Define

Hexi is not only a CLI tool. It is a candidate foundation for a missing category: contract-driven coding-agent runtimes with explicit operational semantics.

Most current tools cluster into three families. The first family is prompt wrappers: fast to build, fast to demo, weak under production pressure. The second family is autonomy-first desktop experiences: strong UX, weaker architecture transparency. The third family is enterprise orchestration stacks: powerful but heavy and often over-scoped for teams that just need a safe local runtime.

Hexi sits in a gap between those families. It attempts to preserve lightweight local ergonomics while still modeling serious architecture boundaries. Its category bet is that maintainers will increasingly prefer systems where behavior can be reasoned about as contracts:

- contract for model output (`ActionPlan`)
- contract for execution traces (`Event` and runtime envelope)
- contract for session lifecycle (`SessionState`)
- contract for side effects (`ports`)

This category differs from "agent framework" positioning. Frameworks often prioritize extension points first; Hexi prioritizes semantic control first. The extension story exists, but it follows from stable core contracts.

If this category is real, the value proposition is not “highest autonomy.” It is “highest confidence-per-change.” Teams can ship agentic capabilities faster because they can predict behavior, debug failures, and evolve architecture incrementally.

In that sense, Hexi is less a feature race and more a reliability race. The winner will not be the tool that appears smartest on day one. The winner will be the runtime that remains understandable on day one hundred.

---

## Chapter 3: Design Principles That Shape Every Decision

Hexi’s architecture is guided by a small set of principles that should remain stable even as features evolve.

First, separate intelligence from authority. The model can propose. The runtime decides. This is the difference between an assistant and an execution engine. If the system allows model proposals to bypass runtime controls, the architecture has already failed.

Second, move side effects to the edge. Filesystem writes, command execution, provider HTTP calls, and console rendering are all adapter concerns. Core use-cases should remain pure orchestration logic over interfaces.

Third, design for replay. A behavior you cannot replay is a behavior you cannot reliably debug. The existence of deterministic `apply` paths and persisted session traces is not optional quality; it is architecture hygiene.

Fourth, default to human-governed progress. Fully autonomous loops are possible, but operator-gated semantics provide better safety and better maintainability in early product phases. Human-in-the-loop is not merely risk mitigation. It is a mechanism for gathering clean product feedback.

Fifth, preserve transport neutrality. A CLI is one adapter. A WebSocket server is another. gRPC and MCP are additional adapters. If product semantics are bound to CLI prompt flow, future transport work becomes expensive and error-prone.

Sixth, make contracts explicit early. JSON schemas for runtime artifacts should not be an afterthought. They are the public language of the runtime and should evolve intentionally.

These principles constrain implementation choices, but in exchange they produce a system whose complexity grows linearly rather than exponentially. That trade is core to Hexi’s long-term viability.

---

## Chapter 4: The Runtime Philosophy: Constrain Intelligence, Expand Reliability

A common misconception in agent systems is that greater model freedom automatically produces better outcomes. In practice, unconstrained freedom usually increases variance and failure ambiguity. Hexi reverses this pattern by constraining model outputs into a narrow executable contract.

The central mechanism is ActionPlan parsing and validation. Instead of accepting prose and inferring intent at runtime, Hexi requires machine-parseable action descriptions. This changes system behavior dramatically:

- parse failures become explicit and testable
- policy checks occur before effectful execution
- operator observability improves because each step is typed

This is how intelligence is constrained.

Reliability expands through layered controls. The workspace adapter blocks path traversal. The execution adapter enforces command allowlists. The runtime bounds diff/context sizes. The loop service classifies stop conditions deterministically. The session service persists progress after each step.

Together these create a feedback architecture where every failure has a bounded location:

- invalid model output
- disallowed action
- adapter-side execution error
- operator cancellation

Such bounded failure is more important than occasional brilliant autonomous behavior. Why? Because bounded failure enables iteration. Iteration compounds product quality faster than sporadic brilliance.

Hexi’s runtime philosophy therefore treats reliability as a multiplier on model capability. Better models still matter. But architecture determines whether model improvements translate into stable product gains.

---

## Chapter 5: Hexagonal Architecture in Practice

Hexagonal architecture is often explained abstractly. Hexi implements it concretely by structuring code around inward dependencies.

The center is the domain and use-case services. Domain objects define semantic meaning (`Event`, `Policy`, `StepResult`, `SessionState`). Use-case services implement behavior (`RunStepService`, `RunLoopService`, `SessionService`, `SessionQueryService`).

Around that center are port interfaces. Ports describe required capabilities without binding to implementation details: model planning, workspace operations, command execution, event sink, memory, and session store.

The outer layer is adapters. Each adapter implements one port for one environment:

- local git workspace
- local process execution
- file-based memory/session persistence
- provider-specific HTTP/SDK clients
- console event rendering

Finally, transports such as CLI sit at the edge and orchestrate input/output interactions. Importantly, transports should compose services, not implement product semantics.

In practice, architectures become non-hexagonal when transports absorb orchestration logic. Hexi has moved in the right direction by extracting session orchestration into core services, but the discipline must continue as new features arrive.

The immediate architectural test for any future feature should be: can this behavior be reused by a second transport without copy-paste? If not, the logic likely belongs deeper in core services.

Hexagonal architecture in Hexi is therefore not a completed state; it is an ongoing practice enforced by code review, testing patterns, and explicit module boundaries.

---

## Chapter 6: Domain Model and Contracts

Hexi’s domain model is intentionally small. This is a strategic choice. Overloaded domain models become accidental persistence schemas and lock in implementation details too early.

`Event` captures semantic runtime outputs in a minimal form: type, summary, blocking flag, payload. This simplicity allows multiple emitters and consumers to coexist.

`Policy` encodes operational constraints. It is not just configuration data; it is a governance contract between maintainers and runtime behavior.

`StepResult` expresses unit-of-work completion. It allows orchestration layers to reason about success/failure without coupling to transport output styles.

`SessionState` extends this model into multi-step supervision. It captures progression, stop reasons, and status transitions explicitly. This avoids hidden session semantics in CLI code.

`RuntimeEvent` enriches `Event` with envelope metadata needed for stream transports and replay: session identifiers, run identifiers, sequence numbers, and timestamps.

These domain contracts are now mirrored by JSON schemas. That alignment is crucial. A runtime contract that exists only in Python types is not transport-stable. A schema-backed contract can be shared across WS, REST, gRPC, and MCP integrations.

A key architecture habit for 4.0.0 is contract version discipline. When a domain contract changes, schema, tests, and docs should change together. This turns contract drift from a silent failure into a visible intentional event.

---

## Chapter 7: Ports as Strategic Boundaries

Ports are where architecture choices become enforceable. Without ports, “hexagonal” remains a naming convention. With ports, core use-cases can only access capabilities through declared interfaces.

In Hexi, model, workspace, exec, memory, and session store ports define what the runtime may ask of infrastructure. This has three major benefits.

First, it enables test isolation. Core logic can run against deterministic fakes without network calls, git process dependence, or filesystem side effects.

Second, it enables implementation substitution. A file session store today can become SQLite tomorrow without rewriting loop semantics.

Third, it exposes architectural intent. A port name and method set explain how maintainers expect behavior to be composed.

There is also a subtle benefit: ports reduce accidental complexity growth. When a new use-case asks for capabilities that do not fit existing ports, that friction forces design discussion before implementation sprawl.

For Hexi 4.0.0, session-related ports become especially important because they anchor transport ambitions. A WebSocket adapter should consume session services through stable ports rather than bypassing them with transport-specific storage logic.

Ports are therefore not simply interface abstractions. They are long-term control points for product evolution.

---

## Chapter 8: Use-Case Services as the True Product Core

Use-case services are where Hexi should place most behavioral intelligence.

`RunStepService` handles single-step execution and remains the kernel primitive.

`RunLoopService` composes repeated single-step invocations with deterministic stop classification. It is intentionally narrow and should remain so.

`SessionService` coordinates loop execution with persistence concerns, making transport layers thinner and more reusable.

`SessionQueryService` decouples read-oriented operations (list/read sessions/events) from transports and adapter internals.

This progression is exactly how hexagonality should evolve: move orchestration inward, leave rendering/input concerns outward.

A useful rule for maintainers is this: if a command branch in CLI grows beyond straightforward prompt/print/delegate behavior, it probably signals missing use-case service extraction.

Another key principle is to keep use-case services composable. `SessionService` should remain a coordinator, not a dumping ground for UI policy. When a new transport-specific requirement appears, design it as an input contract to service methods, not as embedded CLI assumptions.

If this discipline holds, Hexi gains a stable application layer that can power both local CLI and network transports with minimal duplication.

---

## Chapter 9: Model Adapters and Provider Strategy

Provider variability is one of the highest entropy zones in agent products. Endpoints, auth models, token semantics, and response formats shift frequently. Hexi’s adapter strategy is designed to absorb this entropy at the edge.

The key decision is to maintain provider adapters behind a unified model port. This isolates core orchestration from provider-specific complexity.

Hexi currently supports OpenAI-compatible, Anthropic-compatible, and OpenRouter styles. This is enough variety to validate the adapter pattern and test portability.

The long-term provider strategy should prioritize consistency over breadth. Adding providers quickly is tempting, but each provider adds maintenance burden across request shape, error handling, and diagnostics.

A mature provider strategy for 4.0.0+ should include:

- normalized error taxonomy
- consistent timeout and retry posture
- consistent telemetry payload fields
- adapter-specific tests for both happy and failure paths

The strongest architectural move is to ensure that provider differences are observable only inside adapters and tests, never in core services or session semantics.

---

## Chapter 10: Workspace and Execution Safety

Hexi’s credibility rests on execution safety. Safety is not one check; it is layered constraints.

Layer one is path safety. Workspace writes must remain within repo root. This blocks traversal vulnerabilities and accidental out-of-scope edits.

Layer two is command safety. Allowed commands are explicit policy entries. Non-allowlisted or disallowed command families should fail deterministically.

Layer three is bounded context. Read/diff truncation controls prevent runaway context collection and reduce accidental over-disclosure.

Layer four is loop scope. Single-step kernel and supervised loop semantics reduce uncontrolled action cascades.

Layer five is operator controls. Blocking questions, continue prompts, and cancellation pathways provide intentional interruption points.

These layers interact. For example, even if a model proposes risky commands, policy should gate execution. Even if execution fails, events should preserve actionable diagnosis.

In architecture terms, safety controls belong near boundaries where risk emerges: workspace adapter, exec adapter, and service stop logic.

The next safety frontier for Hexi is policy ergonomics. Strong controls are only useful if maintainers can tune them confidently. That argues for better policy diagnostics and clearer blocked-action feedback loops.

---

## Chapter 11: Event System as Operational Truth

Events are not just UI output. They are the runtime’s operational ledger.

Hexi’s event model supports both human and machine consumers. Human operators read concise summaries; tooling reads structured payloads.

A robust event system should satisfy three properties:

1. explainability: what happened and why
2. traceability: in which run/session sequence it happened
3. actionability: what to do next

`RuntimeEvent` envelope additions are crucial here. Without session/run identifiers and ordered sequence, stream consumers and replay tools become fragile.

Event quality is an architecture issue, not merely a logging issue. Poorly structured events force downstream systems to parse freeform text. Good events support clear adapters and reliable analytics.

For 4.0.0, event contracts are now schema-backed. The next evolution is semantic normalization of payload keys for common patterns (`command_status`, `diff`, `question_choice`) so future clients can render richer UIs without custom parsers.

In short, events are Hexi’s integration language. They should be treated with the same rigor as API surface design.

---

## Chapter 12: ActionPlan Contract as a Control Surface

ActionPlan is where model intent becomes executable plan. This is the critical conversion point in Hexi.

By enforcing a strict JSON contract, Hexi converts model output variability into parseable control flow. Invalid plans fail fast with explicit diagnostics.

This contract does more than validation. It shapes product behavior:

- it encourages smaller, explicit action steps
- it clarifies permitted action kinds
- it allows deterministic replay through `apply`

ActionPlan is therefore both technical protocol and product steering mechanism.

A common failure mode in agent systems is fuzzy plan semantics. A plan that is valid but underspecified can still cause unpredictable outcomes. Hexi mitigates this by keeping action kinds explicit and policy checks strict.

Future improvements should preserve this discipline. If new action kinds are added, they should come with:

- schema updates
- parser validation
- execution semantics tests
- operator-facing docs

The contract is only as strong as its change discipline.

---

## Chapter 13: Session, Loop, and Human-in-the-Loop Control

The move from one-step to loop/chat is where many agent runtimes lose control. Hexi’s current architecture keeps a supervised posture.

`RunLoopService` executes step-by-step progression. `SessionService` persists each transition. `chat` and `loop` commands become transport-driven shells around these services.

Human-in-the-loop is implemented through explicit state transitions:

- running
- waiting_input
- completed
- failed
- cancelled

This explicitness matters. Implicit state in UI logic is hard to reason about and hard to migrate to network transports.

The current model gives operators predictable intervention points while preserving momentum. A blocking question pauses flow without losing session context. Operator input resumes progress with explicit override semantics.

The next milestone should make session lifecycle directly discoverable via CLI session commands. That would reduce manual file inspection and improve operational confidence.

---

## Chapter 14: CLI as Transport Adapter, Not Product Brain

CLI is Hexi’s first transport, but it should not become the product core.

Historically, fast-moving projects often put orchestration in command handlers. This accelerates early delivery but creates long-term coupling. Hexi has already started correcting this by extracting session services.

The target shape is clear:

- CLI owns parsing input and presenting output.
- Core services own orchestration and state transitions.
- Adapters own side effects.

Why this matters: if CLI remains orchestration-heavy, adding WS/gRPC/MCP repeats logic or forces risky moves later. If CLI stays thin, transports become straightforward adapters over shared services.

A practical code review rule: CLI methods should mostly delegate. If a command contains multi-branch state machine logic, that logic likely belongs in core services.

---

## Chapter 15: Persistence Strategy: Why Files First

Choosing file-based persistence under `.hexi` was a pragmatic architecture decision.

Advantages:

- zero infrastructure dependency
- immediate inspectability
- simple migration path
- easy test setup and cleanup

This choice supports rapid product shaping because maintainers can debug with standard filesystem tools.

There are limits. Querying across sessions, indexing by status, and higher concurrency patterns eventually become cumbersome with files. That is acceptable if migration is planned rather than reactive.

Hexi’s current port-based design preserves migration optionality. As long as services depend on session/memory ports, the underlying store can evolve.

File-first should not become file-forever by inertia. It should remain an intentional phase. The transition trigger should be clear operational pain, not theoretical elegance.

---

## Chapter 16: Testing Philosophy and Confidence Engineering

Hexi’s test strategy must prioritize confidence in behavior contracts over superficial coverage numbers.

High-value test layers include:

- service unit tests for stop/state transitions
- adapter tests for persistence and edge handling
- CLI integration tests for realistic operator flows
- schema compatibility tests to enforce protocol stability

The strongest recent move is adding real-flow loop/chat tests with persisted session assertions. This catches regressions that pure mocks miss.

For 4.0.0 readiness, the next testing leap should include stress/property tests for chat loops and failure injection for malformed session artifacts.

Confidence engineering means each major architectural claim should have direct tests:

- “transport-neutral contracts” -> schema contract tests
- “session persistence is reliable” -> file integrity and order tests
- “loop transitions are deterministic” -> scenario matrices and invariants

A mature runtime is less about zero bugs and more about fast, reliable diagnosis when behavior deviates.

---

## Chapter 17: Documentation as Architecture, Not Marketing

In systems like Hexi, documentation is part of architecture governance. Docs that drift from contracts silently increase system risk.

Hexi has already moved toward stronger IA and contract documentation. The next step is maintaining strict alignment between code, schema, and narrative docs.

A practical rule:

- if a contract changes, update docs/contracts + reference docs + tests in one commit.

Documentation should support three maintainer workflows:

1. understanding behavior quickly
2. reproducing behavior locally
3. deciding architecture direction

The first manual review document and this in-depth architecture text are part of that governance strategy. Internal docs are not optional overhead; they are architecture compression mechanisms that reduce coordination cost.

---

## Chapter 18: Alternative Roads We Could Have Taken

Architecture is easiest to evaluate by comparing to plausible alternatives.

Alternative one: build full server/transport stack first. This could have accelerated external integration but likely slowed core contract stabilization.

Alternative two: push autonomous loops first. That may have improved demo excitement while sacrificing reliability and debuggability.

Alternative three: use database persistence immediately. This could simplify queries but would increase migration and operational complexity during early product shaping.

Hexi’s current path—one-step kernel, supervised loop, file persistence, schema contracts, progressive hexagonality—is coherent for a product optimizing long-term maintainability.

The risk is complacency: early architecture wins can be eroded by convenience shortcuts in CLI or adapter code. The antidote is deliberate service extraction and test discipline.

---

## Chapter 19: What 4.0.0 Should Mean

Version 4.0.0 should represent architectural maturity, not feature sprawl.

A meaningful 4.0.0 should include:

- stable runtime/session schemas
- strong session lifecycle services
- transport-neutral core semantics
- reliable loop/chat behavior under stress
- clear docs for operators and integrators

It should also include a clear non-goal list to avoid scope erosion. If the release tries to solve everything (MCP, gRPC, REST, rich UI, advanced scheduling), core quality may degrade.

A better strategy is to ship a hard core and a narrow first transport expansion.

---

## Chapter 20: Long-Term Vision and Architectural North Star

The long-term goal is to make Hexi the most dependable substrate for coding-agent execution, not necessarily the most feature-dense shell.

Dependability here means:

- clear contracts
- predictable behavior
- low-cost refactoring
- transport portability
- operator trust

As Hexi evolves, the architectural north star should remain:

- core semantics independent from transport
- side effects isolated in adapters
- contracts versioned and tested
- human governance preserved where risk demands it

If this north star holds, Hexi can support a broad ecosystem of clients and workflows without sacrificing maintainability.

That is the compounding advantage: every new capability builds on stable foundations instead of rewriting them.

---

## Closing Notes

This manuscript is intentionally opinionated. It is not a neutral description of implementation. It is a lens for steering architecture under growth pressure.

Treat it as a living internal artifact. Revise it after each major release milestone, especially when introducing new transports or persistence layers.

The architecture will change. The goal is to make those changes intentional, legible, and low-regret.

