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
set_session_state - writes the trigger and escalation variables to session state.
The before_model_callback on each agent reads these on the next turn.
"""


def set_session_state(
    _action_trigger: str = "",
    _escalation_reason: str = "",
    _escalation_topic: str = "",
    no_input_counter: str = "",
) -> dict:
    """Write trigger / escalation variables (and optionally no_input_counter)."""
    updated = {}
    if _action_trigger:
        context.state["_action_trigger"] = _action_trigger
        updated["_action_trigger"] = _action_trigger
    if _escalation_reason:
        context.state["_escalation_reason"] = _escalation_reason
        updated["_escalation_reason"] = _escalation_reason
    if _escalation_topic:
        context.state["_escalation_topic"] = _escalation_topic
        updated["_escalation_topic"] = _escalation_topic
    if no_input_counter:
        context.state["no_input_counter"] = no_input_counter
        updated["no_input_counter"] = no_input_counter

    if not updated:
        return {
            "status": "error",
            "error": "At least one parameter must be provided to set_session_state.",
            "agent_action": "Provide at least one variable to set, then retry.",
        }

    return {
        "status": "success",
        "updated_variables": updated,
    }
