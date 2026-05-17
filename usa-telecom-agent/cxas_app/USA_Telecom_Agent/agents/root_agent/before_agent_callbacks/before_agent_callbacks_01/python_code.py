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
before_agent_callback - USA Telecom root_agent

Mock authentication. Looks up account_id in a fixed in-memory MOCK_ACCOUNTS table.
- Success: sets auth_status="authenticated", customer_name, account_tier, current_plan.
- Failure (unknown account): sets auth_status="unauthenticated" and api_failed="true".

Guarded so the lookup runs only once per session (truthy check on auth_status).
"""

from typing import Optional

# Mock customer profiles used in place of a real account lookup API.
# Profile C (ACC-003) is intentionally missing so the auth-failure path can be
# exercised by the auth_failure_escalation golden (G02).
MOCK_ACCOUNTS = {
    "ACC-001": {
        "customer_name": "Alex Johnson",
        "account_tier": "Gold",
        "current_plan": "Unlimited Pro",
    },
    "ACC-002": {
        "customer_name": "Bailey Rivera",
        "account_tier": "Silver",
        "current_plan": "Value Plus",
    },
}


def before_agent_callback(callback_context: CallbackContext) -> Optional[Content]:
    state = callback_context.state

    # Early-return guard: callback fires every turn; only derive on first call.
    if state.get("auth_status"):
        return None

    account_id = state.get("account_id", "")

    if account_id and account_id in MOCK_ACCOUNTS:
        profile = MOCK_ACCOUNTS[account_id]
        state["auth_status"] = "authenticated"
        state["customer_name"] = profile["customer_name"]
        state["account_tier"] = profile["account_tier"]
        state["current_plan"] = profile["current_plan"]
        state["api_failed"] = "false"
    else:
        # Unknown account_id or missing identifier => mock API "failure"
        state["auth_status"] = "unauthenticated"
        state["customer_name"] = ""
        state["account_tier"] = ""
        state["current_plan"] = ""
        state["api_failed"] = "true"

    return None
