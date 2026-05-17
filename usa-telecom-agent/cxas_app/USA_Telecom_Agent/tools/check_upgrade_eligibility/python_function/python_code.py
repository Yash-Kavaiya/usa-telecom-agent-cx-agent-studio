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
check_upgrade_eligibility - mock upgrade eligibility. Gold tier eligible now;
Silver eligible later; everyone else eligible later.
"""


def check_upgrade_eligibility() -> dict:
    """Return mock upgrade eligibility based on account tier."""
    auth_status = context.state.get("auth_status", "")
    if auth_status != "authenticated":
        return {
            "status": "error",
            "error": "Upgrade eligibility requires an authenticated session.",
            "agent_action": "Inform the user of the issue and ask if they would like to be connected to a human agent.",
        }

    tier = context.state.get("account_tier", "")

    if tier == "Gold":
        return {
            "status": "success",
            "eligible_now": True,
            "next_eligible_date": "2026-05-17",
            "trade_in_estimate": "$280.00",
        }

    return {
        "status": "success",
        "eligible_now": False,
        "next_eligible_date": "2026-11-01",
        "trade_in_estimate": "$180.00",
    }
