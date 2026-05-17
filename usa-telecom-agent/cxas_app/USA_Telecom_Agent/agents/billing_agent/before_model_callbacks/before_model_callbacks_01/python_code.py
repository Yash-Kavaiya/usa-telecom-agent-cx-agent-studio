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
before_model_callback - billing_agent

Identical escalation trigger pattern shared by every CUJ sub-agent.
If state["_action_trigger"] == "escalate", short-circuits the model call and
deterministically calls create_escalation_ticket + transfer_to_agent.
"""

from typing import Optional


def before_model_callback(
    callback_context: CallbackContext, llm_request: LlmRequest
) -> Optional[LlmResponse]:
    state = callback_context.state

    if state.get("_action_trigger", "") == "escalate":
        state["_action_trigger"] = ""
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

    return None
