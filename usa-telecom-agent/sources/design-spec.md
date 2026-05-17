# USA Telecom Agent — Design Spec

**Date:** 2026-05-17  
**Author:** Yash Kavaiya  
**Status:** Approved  

---

## Overview

A production-grade USA telecom customer support agent built on Google CX Agent Studio (CXAS / GECX) using the `cxas-scrapi` toolchain. The agent handles 7 distinct customer user journeys (CUJs) via a flat multi-agent architecture with a root orchestrator and 7 specialized sub-agents.

---

## Project Configuration

| Key | Value |
|---|---|
| Project ID | `gen-ai-guru-gdg-pune` |
| Location | `us` |
| App Display Name | `USA Telecom Agent` |
| App Internal Name | `usa_telecom_agent` |
| Voice Model | `gemini-3.1-flash-live` |
| Text Model | `gemini-3-flash` |
| Primary Language | `en-US` |
| Timezone | `America/New_York` |
| Audio Evals Bucket | `gs://gen-ai-guru-gdg-pune-audio-evals` |
| Auth Mode | Mock (before_agent_callback simulates lookup) |
| Modality | Voice primary, text fallback |

---

## Architecture

### Agent Tree

```
usa_telecom_agent/
├── root_agent              ← greeting, mock auth, intent routing, silence handling
├── billing_agent           ← bill view, disputes, autopay, bill shock
├── payment_agent           ← one-time payment, payment methods, payment failures
├── troubleshooting_agent   ← network diagnostics, outage status, field tech scheduling
├── plan_agent              ← usage analysis, plan comparison, plan switching
├── roaming_agent           ← roaming activation, international rates, roaming status
├── device_agent            ← upgrade eligibility, device catalog, IMEI check
└── escalation_agent        ← warm transfer to human agent, reason/topic capture
```

**Design principles:**
- Root agent owns auth and routing only — no CUJ logic
- Each sub-agent owns its CUJ end-to-end — no sub-agent-to-sub-agent handoffs
- All escalation paths funnel through `_action_trigger = "escalate"` → callback-driven transfer
- `childAgents` entries use underscores matching directory names (not spaces)

---

## Session Variables

| Variable | Type | Default | Set By | Purpose |
|---|---|---|---|---|
| `account_id` | STRING | `""` | Telephony platform | Caller's account identifier |
| `customer_id` | STRING | `""` | Telephony platform | Caller's customer identifier |
| `auth_status` | STRING | `""` | `before_agent_callback` | `authenticated` or `unauthenticated` |
| `customer_name` | STRING | `""` | `before_agent_callback` | Display name from mock lookup |
| `account_tier` | STRING | `""` | `before_agent_callback` | `Bronze`, `Silver`, or `Gold` |
| `current_plan` | STRING | `""` | `before_agent_callback` | Current plan name from mock data |
| `channel` | STRING | `""` | `detect_channel` tool | `voice` or `text` |
| `no_input_counter` | STRING | `"0"` | `before_model_callback` | Consecutive silence count (voice) |
| `_action_trigger` | STRING | `""` | LLM via `set_session_state` | Internal: deterministic callback routing |
| `_escalation_reason` | STRING | `""` | LLM via `set_session_state` | Internal: human-readable escalation reason |
| `_escalation_topic` | STRING | `""` | LLM via `set_session_state` | Internal: department routing hint |
| `api_failed` | STRING | `"false"` | Callbacks | Internal: mock API failure flag |

**Conventions:**
- Underscore-prefixed variables (`_action_trigger`) are internal — never set in `session_parameters` in evals
- `auth_status` defaults to `""` so `before_agent_callback` uses truthy check on first run
- All values are strings (GECX session state is string-only)

---

## Tools

### Root Agent Tools

| Tool | File | Purpose |
|---|---|---|
| `set_session_state` | `tools/set_session_state/` | Write any session variable; used by LLM and callbacks |
| `detect_channel` | `tools/detect_channel/` | Reads request metadata, sets `channel` = `voice` or `text` |

### billing_agent Tools

| Tool | File | Purpose |
|---|---|---|
| `get_bill_summary` | `tools/get_bill_summary/` | Returns current + last 3 bills, amounts, due dates |
| `get_billing_details` | `tools/get_billing_details/` | Line-item breakdown for a specific bill period |
| `submit_bill_dispute` | `tools/submit_bill_dispute/` | Opens a dispute case, returns case ID |
| `toggle_autopay` | `tools/toggle_autopay/` | Enable/disable autopay, returns new status |

### payment_agent Tools

| Tool | File | Purpose |
|---|---|---|
| `get_payment_methods` | `tools/get_payment_methods/` | Lists saved cards/bank accounts on file |
| `process_payment` | `tools/process_payment/` | Executes payment, returns confirmation number |
| `get_payment_history` | `tools/get_payment_history/` | Last 6 payments with status |

### troubleshooting_agent Tools

| Tool | File | Purpose |
|---|---|---|
| `check_outage_status` | `tools/check_outage_status/` | Checks known outages by ZIP code |
| `run_line_diagnostic` | `tools/run_line_diagnostic/` | Simulates signal/connection test on account |
| `schedule_technician` | `tools/schedule_technician/` | Books a field tech visit, returns appointment ID |

### plan_agent Tools

| Tool | File | Purpose |
|---|---|---|
| `get_usage_summary` | `tools/get_usage_summary/` | Data, voice, SMS usage for current period |
| `get_available_plans` | `tools/get_available_plans/` | Returns plan catalog with pricing |
| `switch_plan` | `tools/switch_plan/` | Executes plan change, returns effective date |

### roaming_agent Tools

| Tool | File | Purpose |
|---|---|---|
| `get_roaming_rates` | `tools/get_roaming_rates/` | Per-country rates for data/voice/SMS |
| `activate_roaming` | `tools/activate_roaming/` | Enables international roaming on account |
| `get_roaming_status` | `tools/get_roaming_status/` | Current roaming enabled/disabled state |

### device_agent Tools

| Tool | File | Purpose |
|---|---|---|
| `check_upgrade_eligibility` | `tools/check_upgrade_eligibility/` | Returns eligible date + trade-in estimate |
| `get_device_catalog` | `tools/get_device_catalog/` | Returns available upgrade devices |
| `check_imei` | `tools/check_imei/` | Validates IMEI for unlock/compatibility |

### escalation_agent Tools

| Tool | File | Purpose |
|---|---|---|
| `create_escalation_ticket` | `tools/create_escalation_ticket/` | Logs reason + topic, returns ticket number |

**Total tools: 22**

---

## Callbacks

### root_agent

| Callback | Type | Logic |
|---|---|---|
| `before_agent_callbacks_01` | before_agent | Mock auth: if `auth_status` is empty, run mock lookup by `account_id`; set `auth_status`, `customer_name`, `account_tier`, `current_plan`. On mock API failure: set `api_failed = "true"`. |
| `before_model_callbacks_01` | before_model | (1) Silence handling: if no-input signal detected, increment `no_input_counter`; at 3, call `end_session`. (2) Escalation trigger: if `_action_trigger == "escalate"`, return transfer + `create_escalation_ticket` tool calls deterministically. |
| `after_model_callbacks_01` | after_model | Farewell injection: if LLM called `end_session` in this turn and no text was produced in a prior model call, prepend a farewell message before the session ends. |

### billing_agent / payment_agent / troubleshooting_agent / plan_agent / roaming_agent / device_agent

Each carries an identical `before_model_callbacks_01`:
- If `_action_trigger == "escalate"`: return `create_escalation_ticket` + `end_session` transfer tool calls, bypassing LLM.
- Otherwise: pass through.

### escalation_agent

| Callback | Type | Logic |
|---|---|---|
| `after_model_callbacks_01` | after_model | Inject warm-transfer farewell text before live-agent transfer tool fires. Prevents LLM from calling transfer silently without speaking. |

---

## Evals Coverage

### Goldens (~20 files)

| File | Agent | Scenario |
|---|---|---|
| `auth_success_routing.yaml` | root | Auth succeeds, intent detected, routes to billing_agent |
| `auth_failure_escalation.yaml` | root | Mock API fails, escalates immediately |
| `silence_end_session.yaml` | root | 3 consecutive silences → end_session |
| `profanity_escalation.yaml` | root | Profanity detected → escalate with reason |
| `greeting_text.yaml` | root | Deterministic greeting text on session start |
| `view_current_bill.yaml` | billing | User asks for current bill → get_bill_summary called |
| `submit_dispute.yaml` | billing | User disputes a charge → submit_bill_dispute, case ID returned |
| `enable_autopay.yaml` | billing | User enables autopay → toggle_autopay called |
| `bill_shock_escalation.yaml` | billing | Bill > 2× normal → escalation trigger fires |
| `payment_success.yaml` | payment | One-time payment processed, confirmation returned |
| `payment_failure_escalation.yaml` | payment | Payment fails → escalation trigger fires |
| `outage_found.yaml` | troubleshooting | ZIP has known outage → inform user, ETA given |
| `line_diagnostic_pass.yaml` | troubleshooting | Diagnostic passes → no action needed |
| `schedule_technician.yaml` | troubleshooting | No outage + diagnostic fail → schedule tech |
| `plan_switch_success.yaml` | plan | User switches plan → switch_plan called, effective date returned |
| `roaming_activate.yaml` | roaming | User activates roaming → activate_roaming called |
| `upgrade_eligible.yaml` | device | User is eligible → get_device_catalog offered |
| `upgrade_not_eligible.yaml` | device | User not yet eligible → eligible date returned |
| `imei_check_pass.yaml` | device | IMEI valid → unlock confirmed |
| `warm_transfer.yaml` | escalation | Escalation ticket created, farewell text injected before transfer |

### Simulations (1 file, 5 sims)

| Sim ID | Goal |
|---|---|
| `billing_confusion` | Agent identifies vague billing complaint and asks clarifying question before acting |
| `plan_recommendation` | Agent recommends correct plan tier based on usage without hallucinating pricing |
| `troubleshooting_no_outage` | Agent guides through self-help steps when no outage found |
| `roaming_unsupported_country` | Agent accurately handles roaming question for unsupported country |
| `device_upgrade_tradeoff` | Agent presents trade-in vs full-price options neutrally |

### Tool Tests (~15 files)

One YAML per tool covering: happy path, missing required args, mock API error response. Tools covered:
`get_bill_summary`, `get_billing_details`, `submit_bill_dispute`, `toggle_autopay`,
`process_payment`, `get_payment_methods`, `check_outage_status`, `run_line_diagnostic`,
`schedule_technician`, `get_usage_summary`, `switch_plan`, `activate_roaming`,
`check_upgrade_eligibility`, `check_imei`, `create_escalation_ticket`

### Callback Tests (5 test.py files)

| Test | Callback | Assertion |
|---|---|---|
| `test_before_agent` | root/before_agent | Mock auth sets `auth_status`, `customer_name`, `account_tier`, `current_plan` |
| `test_silence_counter` | root/before_model | Counter increments to 3, then `end_session` fires |
| `test_farewell_injection` | root/after_model | Farewell text present before `end_session` in response parts |
| `test_escalation_trigger_root` | root/before_model | `_action_trigger == escalate` returns transfer tools |
| `test_escalation_trigger_subagent` | billing/before_model | Same trigger pattern works on sub-agent |

---

## Project Layout

```
usa-telecom-agent/
├── gecx-config.json
├── tdd.md
├── todo.md
├── cxas_app/
│   └── USA_Telecom_Agent/
│       ├── app.json
│       ├── agents/
│       │   ├── root_agent/
│       │   │   ├── root_agent.json
│       │   │   ├── instruction.txt
│       │   │   ├── before_agent_callbacks/before_agent_callbacks_01/python_code.py
│       │   │   ├── before_model_callbacks/before_model_callbacks_01/python_code.py
│       │   │   └── after_model_callbacks/after_model_callbacks_01/python_code.py
│       │   ├── billing_agent/
│       │   │   ├── billing_agent.json
│       │   │   ├── instruction.txt
│       │   │   └── before_model_callbacks/before_model_callbacks_01/python_code.py
│       │   ├── payment_agent/        (same structure)
│       │   ├── troubleshooting_agent/ (same structure)
│       │   ├── plan_agent/           (same structure)
│       │   ├── roaming_agent/        (same structure)
│       │   ├── device_agent/         (same structure)
│       │   └── escalation_agent/
│       │       ├── escalation_agent.json
│       │       ├── instruction.txt
│       │       └── after_model_callbacks/after_model_callbacks_01/python_code.py
│       └── tools/
│           └── [22 tool directories, each with tool.json + python_function/python_code.py]
├── evals/
│   ├── goldens/           (20 YAML files)
│   ├── simulations/       (simulations.yaml — 5 sims)
│   ├── tool_tests/        (15 YAML files)
│   └── callback_tests/    (5 test.py files + synced python_code.py)
└── eval-reports/
    └── iterations/
```

---

## Build Sequence (Gates 0–6)

| Gate | Action | Verify |
|---|---|---|
| 0 | Initialize `todo.md` from Build Steps checklist | File exists |
| 1 | Requirements captured (complete — this session) | Summary present |
| 2 | Dispatch `tdd-writer` sub-agent → `tdd.md`; user approves | `tdd.md` exists + user says yes |
| 3 | Dispatch `scaffolder` sub-agent → all ~60 files | Manifest matches TDD architecture |
| 4 | Dispatch `lint-fixer` sub-agent → zero warnings | Sub-agent returns `status: clean` |
| 5 | Dispatch `eval-writer` × 4 (goldens, sims, tool_tests, callback_tests) | Every CUJ in Coverage Map has entries |
| 6 | `cxas push` + `gate-check.py` + baseline eval run | `gate-check.py` exits 0 |

### GCS Bucket Setup (before gate 6)
```bash
gsutil mb -p gen-ai-guru-gdg-pune -l us gs://gen-ai-guru-gdg-pune-audio-evals
```

### Push Command (gate 6)
```bash
cxas push --app-dir usa-telecom-agent/cxas_app/USA_Telecom_Agent \
  --display-name "USA Telecom Agent" \
  --project-id gen-ai-guru-gdg-pune \
  --location us
```

### Baseline Eval Run (post gate 6)
```bash
python .agents/skills/cxas-agent-foundry/scripts/run-and-report.py \
  --message "Initial baseline" --runs 3
```

---

## Open Questions

- None — all requirements gathered and approved in this session.

---

## Pass Rate History

| Date | Run | Pass Rate | Notes |
|---|---|---|---|
| — | — | — | Not yet built |
