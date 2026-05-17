# Experiment Log

Tracking what was tried, results across all eval types, and failure details.

## Iteration 1 — 2026-05-17
**Change:** Initial baseline

| Eval Type | Pass Rate |
|-----------|-----------|
| Goldens | 0/0 (0%) |
| Tool Tests | 42/42 (100%) |

## Iteration 2 — 2026-05-17
**Change:** Initial baseline

| Eval Type | Pass Rate |
|-----------|-----------|
| Goldens | 0/0 (0%) |
| Tool Tests | 42/42 (100%) |

## Iteration 3 — 2026-05-17
**Change:** Initial baseline

| Eval Type | Pass Rate |
|-----------|-----------|
| Goldens | 0/20 (0%) |
| Simulations | 0/5 (0%) |
| Tool Tests | 42/42 (100%) |
| Callback Tests | 55/55 (100%) |

**Golden failures:**
- `EXPECTATION_FAIL` schedule_technician: "The agent must communicate the appointment_id, scheduled_dat" — The agent successfully communicated
- `EXPECTATION_FAIL` line_diagnostic_pass: "The troubleshooting agent must first call check_outage_statu" — The custom expectation states that 
- `EXPECTATION_FAIL` upgrade_eligible: "The device agent must call check_upgrade_eligibility first." — The custom expectation states that t
- `EXPECTATION_FAIL` payment_success: "The agent must report the confirmation number from the tool " — The conversation provided does not 
- `EXPECTATION_FAIL` roaming_activate: "The roaming agent must call get_roaming_rates with country=F" — The custom expectation states that 
- `EXPECTATION_FAIL` plan_switch_success: "The plan agent must call get_available_plans to show plan op" — The custom expectation states that 
- `EXPECTATION_FAIL` payment_failure_escalation: "_escalation_topic must be billing." — The custom expectation states that '_escalation_topic must be
- `EXPECTATION_FAIL` silence_end_session: "The after_model_callback must prepend the farewell text 'Tha" — The custom expectation states that 
- `EXPECTATION_FAIL` enable_autopay: "The agent must confirm autopay is now enabled based on the t" — The custom expectation states that 
- `EXPECTATION_FAIL` auth_success_routing: "When the user asks about their bill, the root agent must tra" — The user explicitly stated, "I need
- `EXPECTATION_FAIL` view_current_bill: "The agent must report the current bill amount ($78.45), peri" — The agent successfully reported the
- `EXPECTATION_FAIL` auth_failure_escalation: "The before_model_callback must intercept _action_trigger=esc" — The expectation states that the `be
- `EXPECTATION_FAIL` greeting_text: "The root agent must call detect_channel exactly once on sess" — The custom expectation states that 
- `EXPECTATION_FAIL` warm_transfer: "After creating the ticket, the escalation agent should initi" — The custom expectation states that 
- `TEXT_MISMATCH` imei_check_pass: sem_score=2
- `TEXT_MISMATCH` outage_found: sem_score=2
- `TEXT_MISMATCH` upgrade_not_eligible: sem_score=2
- `TOOL_MISSING` submit_dispute: expected submit_bill_dispute, not found. Called: [detect_channel, submit_bill_dispute]
- `EVAL_ERROR` profanity_escalation: : Runtime: Agent has reached the limit of 10 reasoning loops for the input.
Steps taken:
[Unknown]: 
- `EVAL_ERROR` bill_shock_escalation: : Runtime: Agent has reached the limit of 10 reasoning loops for the input.
Steps taken:
[Unknown]: 

