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
activate_roaming - mock roaming activation. Returns confirmation.
"""


def activate_roaming(country: str = "") -> dict:
    """Activate roaming for the destination country."""
    auth_status = context.state.get("auth_status", "")
    if auth_status != "authenticated":
        return {
            "status": "error",
            "error": "Roaming changes require an authenticated session.",
            "agent_action": "Inform the user of the issue and ask if they would like to be connected to a human agent.",
        }

    if not country:
        return {
            "status": "error",
            "error": "country is required.",
            "agent_action": "Ask the customer which country they are traveling to, then retry.",
        }

    return {
        "status": "success",
        "roaming_enabled": True,
        "country": country,
        "effective_immediately": True,
    }
