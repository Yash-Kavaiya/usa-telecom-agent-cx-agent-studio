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
toggle_autopay - mock autopay enable/disable. Returns the new status.
"""


def toggle_autopay(desired_state: str = "") -> dict:
    """Enable or disable autopay. desired_state in {'on', 'off'}."""
    auth_status = context.state.get("auth_status", "")
    if auth_status != "authenticated":
        return {
            "status": "error",
            "error": "Autopay changes require an authenticated session.",
            "agent_action": "Inform the user of the issue and ask if they would like to be connected to a human agent.",
        }

    state_normalized = (desired_state or "").lower().strip()
    if state_normalized not in ("on", "off"):
        return {
            "status": "error",
            "error": "desired_state must be 'on' or 'off'.",
            "agent_action": "Ask the customer whether they want autopay on or off, then retry.",
        }

    return {
        "status": "success",
        "autopay_enabled": state_normalized == "on",
        "new_status": state_normalized,
    }
