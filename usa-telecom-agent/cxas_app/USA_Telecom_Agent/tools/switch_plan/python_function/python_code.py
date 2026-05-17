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
switch_plan - mock plan change. Updates current_plan in session state and
returns the effective date.
"""

VALID_PLANS = {"Essential", "Value Plus", "Unlimited Pro"}


def switch_plan(target_plan: str = "") -> dict:
    """Switch the caller's plan to target_plan."""
    auth_status = context.state.get("auth_status", "")
    if auth_status != "authenticated":
        return {
            "status": "error",
            "error": "Plan changes require an authenticated session.",
            "agent_action": "Inform the user of the issue and ask if they would like to be connected to a human agent.",
        }

    if not target_plan:
        return {
            "status": "error",
            "error": "target_plan is required.",
            "agent_action": "Ask the customer which plan they want to switch to.",
        }

    if target_plan not in VALID_PLANS:
        return {
            "status": "error",
            "error": "Unknown plan: " + target_plan,
            "agent_action": "Tell the customer that plan is not available and offer the valid options.",
        }

    context.state["current_plan"] = target_plan

    return {
        "status": "success",
        "new_plan": target_plan,
        "effective_date": "2026-06-01",
    }
