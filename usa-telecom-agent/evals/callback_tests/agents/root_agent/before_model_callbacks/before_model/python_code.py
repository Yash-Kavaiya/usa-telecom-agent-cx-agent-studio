# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
before_model_callback - USA Telecom root_agent

Two deterministic behaviors:

1) Escalation trigger: if state["_action_trigger"] == "escalate" the callback
   short-circuits the model call and returns a deterministic LlmResponse with:
     - create_escalation_ticket(reason=_escalation_reason, topic=_escalation_topic)
     - transfer_to_agent(agent="escalation_agent")
   _action_trigger is cleared after consumption.

2) Silence handling (voice): when llm_request.contents shows a
   "<context>no user activity detected" signal, increment no_input_counter
   (string-encoded). At 3 consecutive silences, return an end_session tool call;
   the after_model_callback injects a farewell line.
"""

import re
from typing import Optional

SILENCE_PATTERN = re.compile(
    r"<context>no user activity detected", re.IGNORECASE
)
MAX_SILENCES = 3


def before_model_callback(
    callback_context: CallbackContext, llm_request: LlmRequest
) -> Optional[LlmResponse]:
    state = callback_context.state

    # ------------------------------------------------------------------
    # 1) Escalation trigger
    # ------------------------------------------------------------------
    if state.get("_action_trigger", "") == "escalate":
        state["_action_trigger"] = ""  # clear so it does not re-fire
        reason = state.get("_escalation_reason", "")
        topic = state.get("_escalation_topic", "")
        return LlmResponse.from_parts(parts=[
            Part.from_function_call(
                name="create_escalation_ticket",
                args={"reason": reason, "topic": topic},
            ),
            Part.from_function_call(
                name="transfer_to_agent",
                args={"agent": "escalation_agent"},
            ),
        ])

    # ------------------------------------------------------------------
    # 2) Silence handling
    # ------------------------------------------------------------------
    silence_detected = False
    if llm_request.contents:
        last_parts = llm_request.contents[-1].parts or []
        for part in last_parts:
            text = getattr(part, "text", None)
            if text and SILENCE_PATTERN.search(text):
                silence_detected = True
                break

    if silence_detected:
        count = int(state.get("no_input_counter", "0")) + 1
        state["no_input_counter"] = str(count)
        if count >= MAX_SILENCES:
            return LlmResponse.from_parts(parts=[
                Part.from_function_call(
                    name="end_session",
                    args={"session_escalated": False, "reason": "no_input_limit"},
                ),
            ])
    else:
        # User spoke - reset counter
        if state.get("no_input_counter", "0") != "0":
            state["no_input_counter"] = "0"

    return None
