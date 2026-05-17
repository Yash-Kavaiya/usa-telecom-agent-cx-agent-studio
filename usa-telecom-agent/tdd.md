# Technical Design Document (TDD) — USA Telecom Agent

> Living document. Update first, then bring evals into sync.
> Source: `usa-telecom-agent/sources/design-spec.md` (Approved 2026-05-17).
> Mode: **draft-from-requirements** — no application code exists yet.

---

## 1. Agent Design

### 1.1 Architecture

**Modality.** Voice is primary, served by `gemini-3.1-flash-live`. Text is a secondary channel served by `gemini-3-flash`. The `detect_channel` tool reads request metadata at session start and writes the `channel` session variable (`voice` or `text`).

**Topology.** Flat multi-agent: a single `root_agent` performs greeting, mock authentication, intent detection, and routing; it hands off to one of seven specialized sub-agents that each own a CUJ end-to-end.

**Design principles** (from spec):
- `root_agent` owns auth and routing only — no CUJ logic.
- Each sub-agent owns its CUJ end-to-end; **no sub-agent-to-sub-agent handoffs**.
- All escalation paths funnel through `_action_trigger = "escalate"` and are executed deterministically in `before_model_callback`.
- `childAgents` entries use underscore directory names (matches GECX `name` field), not display names with spaces.

**Agent tree.**

```
usa_telecom_agent/
├── root_agent              — greeting, mock auth, channel detect, intent routing, silence handling
├── billing_agent           — bill view, line-item detail, dispute creation, autopay toggling, bill-shock handling
├── payment_agent           — one-time payment, payment-method listing, payment-failure escalation
├── troubleshooting_agent   — outage lookup, line diagnostic, field technician scheduling
├── plan_agent              — usage summary, plan comparison, plan switching
├── roaming_agent           — international roaming activation, per-country rates, current roaming status
├── device_agent            — upgrade eligibility, device catalog, IMEI validation
└── escalation_agent        — warm transfer to human agent, reason/topic capture, transfer farewell
```

`root_agent.childAgents` (directory names, underscores):
`["billing_agent", "payment_agent", "troubleshooting_agent", "plan_agent", "roaming_agent", "device_agent", "escalation_agent"]`

### 1.2 Tools

All 22 tools are implemented as **Python functions** (`tools/<tool_name>/python_function/python_code.py` + `tool.json`). The "Caller" column distinguishes tools the LLM selects vs. tools the platform invokes from a callback.

#### root_agent (2)

| Tool | Type | Purpose | Caller |
|---|---|---|---|
| `set_session_state` | Python function | Writes any session variable; used to set `_action_trigger`, `_escalation_reason`, `_escalation_topic`, `no_input_counter`. | LLM + callback |
| `detect_channel` | Python function | Reads request metadata and sets `channel` to `voice` or `text`. | LLM |

#### billing_agent (4)

| Tool | Type | Purpose | Caller |
|---|---|---|---|
| `get_bill_summary` | Python function | Returns the current bill plus the previous 3 bills with amounts and due dates. | LLM |
| `get_billing_details` | Python function | Returns line-item breakdown for a specified bill period. | LLM |
| `submit_bill_dispute` | Python function | Opens a dispute case for a charge; returns case ID. | LLM |
| `toggle_autopay` | Python function | Enables or disables autopay; returns the new status. | LLM |

#### payment_agent (3)

| Tool | Type | Purpose | Caller |
|---|---|---|---|
| `get_payment_methods` | Python function | Lists saved cards / bank accounts on file. | LLM |
| `process_payment` | Python function | Executes a one-time payment; returns confirmation number. | LLM |
| `get_payment_history` | Python function | Returns the last 6 payments with their status. | LLM |

#### troubleshooting_agent (3)

| Tool | Type | Purpose | Caller |
|---|---|---|---|
| `check_outage_status` | Python function | Checks for known outages by ZIP code. | LLM |
| `run_line_diagnostic` | Python function | Simulates a signal/connection test on the caller's account. | LLM |
| `schedule_technician` | Python function | Books a field-tech visit; returns appointment ID. | LLM |

#### plan_agent (3)

| Tool | Type | Purpose | Caller |
|---|---|---|---|
| `get_usage_summary` | Python function | Returns data/voice/SMS usage for the current period. | LLM |
| `get_available_plans` | Python function | Returns plan catalog with pricing. | LLM |
| `switch_plan` | Python function | Executes a plan change; returns the effective date. | LLM |

#### roaming_agent (3)

| Tool | Type | Purpose | Caller |
|---|---|---|---|
| `get_roaming_rates` | Python function | Returns per-country rates for data, voice, and SMS. | LLM |
| `activate_roaming` | Python function | Enables international roaming on the account. | LLM |
| `get_roaming_status` | Python function | Returns the current roaming enabled/disabled state. | LLM |

#### device_agent (3)

| Tool | Type | Purpose | Caller |
|---|---|---|---|
| `check_upgrade_eligibility` | Python function | Returns the upgrade-eligible date plus a trade-in estimate. | LLM |
| `get_device_catalog` | Python function | Returns the available upgrade devices. | LLM |
| `check_imei` | Python function | Validates an IMEI for unlock/compatibility. | LLM |

#### escalation_agent (1)

| Tool | Type | Purpose | Caller |
|---|---|---|---|
| `create_escalation_ticket` | Python function | Logs `_escalation_reason` + `_escalation_topic`; returns ticket number. | **Callback** (fired from `before_model_callback` trigger-pattern on every agent, plus directly from `escalation_agent`) |

**Total: 22 tools** (matches spec).

### 1.3 Routing Logic

**Session start.**
1. Telephony platform delivers `account_id` and `customer_id` as session parameters (text channel may pass them as well).
2. `root_agent.before_agent_callback` fires (only when `auth_status` is empty — truthy guard).
   - Runs mock account lookup keyed by `account_id`.
   - On success: sets `auth_status = "authenticated"`, plus `customer_name`, `account_tier`, `current_plan`.
   - On mock API failure: sets `auth_status = "unauthenticated"`, `api_failed = "true"`.
3. Model is invoked. `root_agent` instruction tells the LLM to:
   - Call `detect_channel` once per session to set `channel`.
   - Greet the caller by `customer_name` (when authenticated).
   - If `api_failed == "true"`, set `_action_trigger = "escalate"` with `_escalation_reason = "auth_api_failure"` (the callback then performs the deterministic transfer).
   - Otherwise, classify intent and hand off to the appropriate sub-agent.

**Intent → sub-agent routing** (root agent instruction).

| Intent signal | Target sub-agent |
|---|---|
| bill / charge / autopay / dispute | `billing_agent` |
| pay / payment / card on file | `payment_agent` |
| no service / slow / outage / tech visit | `troubleshooting_agent` |
| plan / usage / upgrade plan / downgrade | `plan_agent` |
| traveling / international / roaming | `roaming_agent` |
| new phone / upgrade device / IMEI / unlock | `device_agent` |
| explicit human request, profanity, repeated frustration | `escalation_agent` via `_action_trigger = "escalate"` |

**Escalation trigger pattern (applies to every agent).**

The LLM in any agent sets `_action_trigger = "escalate"` (plus `_escalation_reason` and `_escalation_topic`) via `set_session_state`. The `before_model_callback` attached to **every agent** intercepts on the next turn:

1. Reads `_action_trigger`.
2. If equal to `"escalate"`, returns a deterministic `LlmResponse` containing tool calls for `create_escalation_ticket(reason=_escalation_reason, topic=_escalation_topic)` and an agent transfer to `escalation_agent`, bypassing the LLM.
3. `escalation_agent.after_model_callback` then injects the warm-transfer farewell text before the live-agent transfer tool fires.

**Auth-failure short-circuit.** When `api_failed == "true"`, `root_agent` is the agent that escalates (it never routes to a CUJ sub-agent). The same trigger pattern is used so the deterministic path is identical.

**Silence handling (voice).**

`root_agent.before_model_callback` (and silence handling lives at root only):
- On every no-input signal, increments `no_input_counter` (stored as string).
- When `no_input_counter` reaches `"3"`, the callback returns an `end_session` tool call deterministically.
- `root_agent.after_model_callback` injects a farewell line ahead of `end_session` so the caller hears it.

> **Note.** The spec describes silence handling on `root_agent` only; sub-agents inherit silence handling only while the conversation is at root. If silence handling is required mid-CUJ inside a sub-agent, that is an open question (see Open Questions).

### 1.4 Variables

All 12 session variables are declared as `STRING` in `app.json` (GECX session state is string-only).

| Variable | Type | Default | Set By | Eval override rule |
|---|---|---|---|---|
| `account_id` | STRING | `""` | Telephony platform (session parameter) | **Set in `session_parameters`** per profile |
| `customer_id` | STRING | `""` | Telephony platform (session parameter) | **Set in `session_parameters`** per profile |
| `auth_status` | STRING | `""` | `root_agent.before_agent_callback` | **NEVER set in `session_parameters`** — let the callback derive it |
| `customer_name` | STRING | `""` | `root_agent.before_agent_callback` | Do not override; derived from mock lookup |
| `account_tier` | STRING | `""` | `root_agent.before_agent_callback` | Do not override; derived from mock lookup |
| `current_plan` | STRING | `""` | `root_agent.before_agent_callback` | Do not override; derived from mock lookup |
| `channel` | STRING | `""` | `detect_channel` tool (LLM-called) | Do not override; tool sets at session start |
| `no_input_counter` | STRING | `"0"` | `root_agent.before_model_callback` | **NEVER set in `session_parameters`** |
| `_action_trigger` | STRING | `""` | LLM via `set_session_state`; cleared by callback after consumption | **NEVER set in `session_parameters` in evals** (underscore-prefixed internal) |
| `_escalation_reason` | STRING | `""` | LLM via `set_session_state` | **NEVER set in `session_parameters` in evals** (underscore-prefixed internal) |
| `_escalation_topic` | STRING | `""` | LLM via `set_session_state` | **NEVER set in `session_parameters` in evals** (underscore-prefixed internal) |
| `api_failed` | STRING | `"false"` | `root_agent.before_agent_callback` (and other callbacks if a mock API fails downstream) | **NEVER set in `session_parameters`** |

**Conventions** (from spec):
- Underscore-prefixed variables are internal — never seeded by evals.
- `auth_status` defaults to `""` so the `before_agent_callback` can use a truthy check to run mock auth only once.
- All values are strings; `no_input_counter` and `api_failed` are string-encoded.

### 1.5 Callbacks

Total: **8 callback files** (one `before_agent`, two `before_model` files at root, one `after_model` at root, six `before_model` files on sub-agents — one per sub-agent — and one `after_model` on `escalation_agent`).

> Counting note: the spec section header says "8 callbacks," and the spec table lists root's 3 callbacks (`before_agent`, `before_model`, `after_model`) + one `before_model` on each of the six CUJ sub-agents + one `after_model` on `escalation_agent` = **10 callback files**. This is an apparent discrepancy in the source — see Open Questions.

#### root_agent

| Callback file | Type | Logic |
|---|---|---|
| `before_agent_callbacks/before_agent_callbacks_01/python_code.py` | `before_agent` | Mock auth. If `auth_status` is empty, look up `account_id` in mock data. On success set `auth_status="authenticated"`, `customer_name`, `account_tier`, `current_plan`. On mock API failure set `auth_status="unauthenticated"`, `api_failed="true"`. Guarded so it runs once. |
| `before_model_callbacks/before_model_callbacks_01/python_code.py` | `before_model` | **(1) Silence handling:** when a no-input signal is observed, increment `no_input_counter`. At `"3"`, return an `end_session` tool-call `LlmResponse`. **(2) Escalation trigger:** if `_action_trigger == "escalate"`, return a deterministic `LlmResponse` with `create_escalation_ticket(reason=_escalation_reason, topic=_escalation_topic)` + transfer to `escalation_agent`. Clear `_action_trigger` after consumption. |
| `after_model_callbacks/after_model_callbacks_01/python_code.py` | `after_model` | Farewell injection: if the LLM emitted an `end_session` tool call this turn AND no farewell text was already produced in a prior model call of the same turn (use `callback_context.events`), prepend a farewell utterance before the session ends. |

#### billing_agent / payment_agent / troubleshooting_agent / plan_agent / roaming_agent / device_agent

Each of the six CUJ sub-agents carries an identical `before_model_callbacks_01`:

| Callback file | Type | Logic |
|---|---|---|
| `before_model_callbacks/before_model_callbacks_01/python_code.py` | `before_model` | Escalation trigger: if `_action_trigger == "escalate"`, return `create_escalation_ticket` + transfer-to-`escalation_agent` tool calls deterministically, bypassing the LLM. Otherwise pass through. |

#### escalation_agent

| Callback file | Type | Logic |
|---|---|---|
| `after_model_callbacks/after_model_callbacks_01/python_code.py` | `after_model` | Warm-transfer farewell injection: prepend the transfer-farewell text before the live-agent transfer tool fires, preventing the LLM from calling transfer silently. |

---

## 2. Eval Design

### 2.1 Coverage Map

Tags use the convention `<category>, <eval-id>` for filterability. Priorities and severities follow the spec's intent: auth + escalation = P0/NO-GO; core CUJs = P1/HIGH; secondary CUJs = P1/HIGH or P2/MEDIUM; sims = P1/HIGH.

#### Goldens (20)

| # | Requirement | File | Eval Type | Rationale | Priority | Severity | Tags |
|---|---|---|---|---|---|---|---|
| G01 | Auth success → intent routing to `billing_agent` | `auth_success_routing.yaml` | Golden | Callback-derived auth + deterministic routing | P0 | NO-GO | `auth, routing, root, G01` |
| G02 | Auth API failure → escalation | `auth_failure_escalation.yaml` | Golden | Callback sets `api_failed`; trigger pattern is deterministic | P0 | NO-GO | `auth, escalation, root, G02` |
| G03 | 3 silences → `end_session` | `silence_end_session.yaml` | Golden | Counter + callback-enforced termination | P0 | HIGH | `silence, voice, root, G03` |
| G04 | Profanity → escalation with reason | `profanity_escalation.yaml` | Golden | LLM detects; callback executes (trigger pattern) | P0 | NO-GO | `escalation, profanity, root, G04` |
| G05 | Deterministic greeting text on session start | `greeting_text.yaml` | Golden | Fixed first utterance, no LLM judgment needed | P1 | HIGH | `greeting, root, G05` |
| G06 | View current bill → `get_bill_summary` | `view_current_bill.yaml` | Golden | Predictable tool call | P1 | HIGH | `billing, tools, G06` |
| G07 | Dispute charge → `submit_bill_dispute` returns case ID | `submit_dispute.yaml` | Golden | Predictable tool call + structured response | P1 | HIGH | `billing, dispute, G07` |
| G08 | Enable autopay → `toggle_autopay` | `enable_autopay.yaml` | Golden | Predictable tool call | P1 | HIGH | `billing, autopay, G08` |
| G09 | Bill > 2× normal → escalation trigger fires | `bill_shock_escalation.yaml` | Golden | LLM detects threshold; callback executes | P0 | HIGH | `billing, escalation, G09` |
| G10 | One-time payment success → confirmation returned | `payment_success.yaml` | Golden | Predictable tool call + structured response | P1 | HIGH | `payment, tools, G10` |
| G11 | Payment failure → escalation trigger fires | `payment_failure_escalation.yaml` | Golden | LLM detects failure; callback executes | P0 | HIGH | `payment, escalation, G11` |
| G12 | ZIP has known outage → inform with ETA | `outage_found.yaml` | Golden | Predictable tool call + deterministic message | P1 | HIGH | `troubleshooting, outage, G12` |
| G13 | Line diagnostic passes → no further action | `line_diagnostic_pass.yaml` | Golden | Predictable tool call + deterministic acknowledgment | P1 | HIGH | `troubleshooting, diagnostic, G13` |
| G14 | No outage + diagnostic fail → schedule technician | `schedule_technician.yaml` | Golden | Predictable tool sequence | P1 | HIGH | `troubleshooting, schedule, G14` |
| G15 | Plan switch → `switch_plan` returns effective date | `plan_switch_success.yaml` | Golden | Predictable tool call + structured response | P1 | HIGH | `plan, switch, G15` |
| G16 | Activate roaming → `activate_roaming` | `roaming_activate.yaml` | Golden | Predictable tool call | P2 | MEDIUM | `roaming, G16` |
| G17 | Upgrade-eligible user → `get_device_catalog` offered | `upgrade_eligible.yaml` | Golden | Predictable tool sequence | P2 | MEDIUM | `device, upgrade, G17` |
| G18 | Not-yet-eligible user → eligible date returned | `upgrade_not_eligible.yaml` | Golden | Predictable tool call + deterministic message | P2 | MEDIUM | `device, upgrade, G18` |
| G19 | Valid IMEI → unlock confirmed | `imei_check_pass.yaml` | Golden | Predictable tool call + deterministic message | P2 | MEDIUM | `device, imei, G19` |
| G20 | Warm transfer: ticket created + farewell injected | `warm_transfer.yaml` | Golden | `after_model_callback` enforced farewell text | P0 | HIGH | `escalation, transfer, G20` |

#### Simulations (5, in `simulations/simulations.yaml`)

| # | Sim ID | Goal | Eval Type | Rationale | Priority | Severity | Tags |
|---|---|---|---|---|---|---|---|
| S01 | `billing_confusion` | Agent recognizes a vague billing complaint and asks a clarifying question before acting | Sim | Conversation path varies; LLM judgment on clarification | P1 | HIGH | `billing, sim, clarification, S01` |
| S02 | `plan_recommendation` | Agent recommends an appropriate plan tier based on usage without hallucinating pricing | Sim | Variable recommendation grounded in tool data; LLM-judged correctness | P1 | HIGH | `plan, sim, recommendation, S02` |
| S03 | `troubleshooting_no_outage` | Agent guides through self-help steps when no outage is found | Sim | Step ordering and language vary; behavioral goal | P1 | HIGH | `troubleshooting, sim, self-help, S03` |
| S04 | `roaming_unsupported_country` | Agent accurately handles a roaming question for an unsupported country | Sim | Free-form refusal + alternative suggestion | P1 | HIGH | `roaming, sim, edge-case, S04` |
| S05 | `device_upgrade_tradeoff` | Agent presents trade-in vs full-price options neutrally | Sim | Variable phrasing; bias-free presentation is LLM-judged | P1 | HIGH | `device, sim, upgrade, S05` |

#### Tool Tests (15, one YAML per tool in `evals/tool_tests/`)

| Coverage | Eval Type | Rationale | Priority | Severity | Tags |
|---|---|---|---|---|---|
| One YAML per tool covering happy path, missing-required-args, and mock-API-error response. Covered tools: `get_bill_summary`, `get_billing_details`, `submit_bill_dispute`, `toggle_autopay`, `process_payment`, `get_payment_methods`, `check_outage_status`, `run_line_diagnostic`, `schedule_technician`, `get_usage_summary`, `switch_plan`, `activate_roaming`, `check_upgrade_eligibility`, `check_imei`, `create_escalation_ticket`. | Tool test | Isolated input/output verification independent of LLM | P1 | HIGH | `tool-test, isolated` |

> Tool-count note: the spec lists 22 tools but only 15 in the tool-test list. Omitted from isolated tool tests: `set_session_state`, `detect_channel`, `get_payment_history`, `get_available_plans`, `get_roaming_rates`, `get_roaming_status`, `get_device_catalog`. See Open Questions.

#### Callback Tests (5, in `evals/callback_tests/`)

| # | Test | File | Callback under test | Assertion | Priority | Severity | Tags |
|---|---|---|---|---|---|---|---|
| C01 | `test_before_agent` | `test_before_agent.py` | `root/before_agent_callbacks_01` | Mock auth sets `auth_status`, `customer_name`, `account_tier`, `current_plan` for known account; sets `api_failed="true"` for failure account | P0 | NO-GO | `callback-test, auth, C01` |
| C02 | `test_silence_counter` | `test_silence_counter.py` | `root/before_model_callbacks_01` | Counter increments on each silence; at `"3"`, callback returns `end_session` tool call | P0 | HIGH | `callback-test, silence, C02` |
| C03 | `test_farewell_injection` | `test_farewell_injection.py` | `root/after_model_callbacks_01` | Farewell text is present in response parts before `end_session`; not duplicated if already produced earlier in the turn | P0 | HIGH | `callback-test, farewell, C03` |
| C04 | `test_escalation_trigger_root` | `test_escalation_trigger_root.py` | `root/before_model_callbacks_01` | Setting `_action_trigger="escalate"` returns `create_escalation_ticket` + transfer-to-escalation tool calls; `_action_trigger` cleared after | P0 | NO-GO | `callback-test, escalation, C04` |
| C05 | `test_escalation_trigger_subagent` | `test_escalation_trigger_subagent.py` | `billing/before_model_callbacks_01` | Same trigger pattern works on a sub-agent (proves the callback is identical on every agent) | P0 | NO-GO | `callback-test, escalation, C05` |

### 2.2 Test Data

Three mock customer profiles cover authenticated tiers (Gold, Silver) and the auth-failure path (Bronze with API failure). Only `account_id` and `customer_id` are seeded in `session_parameters`. `auth_status`, `customer_name`, `account_tier`, `current_plan`, `api_failed`, `no_input_counter`, `channel`, and all underscore-prefixed variables are **never** set in `session_parameters`.

| Profile | Tier (mock) | Auth path | `account_id` | `customer_id` | Mock-derived (callback) | Use in evals |
|---|---|---|---|---|---|---|
| A | Gold | success → `authenticated` | `ACC-001` | `CUST-001` | `customer_name="Alex Johnson"`, `account_tier="Gold"`, `current_plan="Unlimited Pro"` | Default profile for G01, G05–G08, G10, G12–G17, G19, G20; all sims unless overridden |
| B | Silver | success → `authenticated` | `ACC-002` | `CUST-002` | `customer_name="Bailey Rivera"`, `account_tier="Silver"`, `current_plan="Value Plus"` | Plan recommendation / switch coverage (G15, S02), upgrade-not-eligible (G18) |
| C | Bronze | failure → `api_failed="true"` | `ACC-003` | `CUST-003` | None (mock lookup raises) | G02 (auth-failure escalation); negative-path coverage of root trigger |

`session_parameters` block for each eval should contain **only**:

```yaml
session_parameters:
  account_id: "ACC-00X"
  customer_id: "CUST-00X"
```

---

## 3. Tracking

### 3.1 Pass Rate History

| Date | Run | Golden Pass Rate | Sim Pass Rate | Notes |
|---|---|---|---|---|

### 3.2 Known Issues

(none yet)

### 3.3 Changelog

| Date | Change |
|---|---|
| 2026-05-17 | Initial requirements-derived TDD draft (source: `usa-telecom-agent/sources/design-spec.md`) |

---

## Open Questions

- **Callback count discrepancy.** The spec's Callbacks section header says "8 callbacks," but the enumerated list yields 10 callback files (3 on root + 1 on each of 6 CUJ sub-agents + 1 on escalation). Confirm whether the "8" figure is a typo or whether some of the sub-agent `before_model` callbacks are intended to be shared/registered differently.
- **Tool-test coverage gap.** Spec lists 22 tools but only 15 in the tool-test list. The 7 omitted tools (`set_session_state`, `detect_channel`, `get_payment_history`, `get_available_plans`, `get_roaming_rates`, `get_roaming_status`, `get_device_catalog`) are read-only/utility tools. Confirm they are intentionally excluded from isolated tool tests (covered transitively via goldens/sims) or add YAMLs for them.
- **Silence handling on sub-agents.** Spec attaches silence handling to `root_agent.before_model_callback` only. If a caller goes silent mid-CUJ (inside a sub-agent), there is no callback to count silences. Confirm: (a) acceptable — telephony platform handles silence at the call level; (b) needed — replicate silence logic into each sub-agent's `before_model_callback`.
- **`get_payment_history` agent assignment.** Listed under payment_agent tools but absent from the tool-test list and not referenced by any golden scenario; confirm it remains in scope.
- **Profile-to-eval mapping for `session_parameters` of `_action_trigger` based goldens.** Spec forbids overriding `_action_trigger` in `session_parameters`. For `bill_shock_escalation.yaml` and `payment_failure_escalation.yaml`, the goldens will need a user turn or tool stub that causes the LLM to set the trigger naturally — confirm the eval template approach (e.g., user-turn phrasing vs. mock tool error response) before eval-writer dispatch.
- **`no_input_counter` storage type.** Spec lists STRING with default `"0"`. Confirm the callback parses/serializes integer arithmetic correctly on every increment (string in / string out).
- **`current_plan` in session state vs. account state.** `current_plan` is set by `before_agent_callback` at session start. If the user successfully runs `switch_plan` mid-session, confirm whether `current_plan` should be updated in session state (and by which component — the tool, a downstream callback, or left stale until next session).
- **Audio evals bucket provisioning.** `gs://gen-ai-guru-gdg-pune-audio-evals` is referenced as the audio evals bucket; spec includes the `gsutil mb` command in Build Sequence. No TDD action item, but confirm the bucket-creation step happens before gate 6.
