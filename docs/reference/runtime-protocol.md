# Runtime Protocol

Hexi's loop/chat/session features use a transport-ready JSON protocol contract.

## Schemas

- Runtime event envelope: `docs/contracts/runtime_event.schema.json`
- Session state: `docs/contracts/session_state.schema.json`

## RuntimeEvent fields

- `session_id`: stable session identifier
- `run_id`: identifier for one executed step
- `seq`: monotonic event index inside one run
- `ts`: UTC ISO-8601 timestamp
- `type`: event kind
- `one_line_summary`: compact human summary
- `blocking`: whether operator input is required
- `payload`: structured event details

## SessionState fields

- `session_id`
- `initial_task`
- `current_task`
- `step_index`
- `max_steps`
- `status`: `running | waiting_input | completed | failed | cancelled`
- `stop_reason`: `goal_reached | max_steps | blocking_question | error | cancelled | none`
- `last_success`: `true | false | null`
- `created_at`
- `updated_at`

## Compatibility rule

When changing either schema, update:

1. schema file in `docs/contracts/`
2. runtime dataclass definitions in `hexi.core.runtime`
3. compatibility tests (`tests/test_runtime_protocol.py`)
