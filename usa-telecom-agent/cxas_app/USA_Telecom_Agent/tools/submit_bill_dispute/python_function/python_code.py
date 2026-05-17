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
submit_bill_dispute - mock dispute creation, returns a case ID.
"""


def submit_bill_dispute(
    period: str = "",
    line_item: str = "",
    amount: str = "",
    reason: str = "",
) -> dict:
    """Open a dispute case; returns case ID and SLA window."""
    auth_status = context.state.get("auth_status", "")
    if auth_status != "authenticated":
        return {
            "status": "error",
            "error": "Disputes require an authenticated session.",
            "agent_action": "Inform the user of the issue and ask if they would like to be connected to a human agent.",
        }

    if not period or not line_item:
        return {
            "status": "error",
            "error": "period and line_item are required.",
            "agent_action": "Ask the customer for the bill period and the line item being disputed.",
        }

    account_id = context.state.get("account_id", "ACC-000")
    case_id = "DSP-" + account_id.replace("ACC-", "") + "-" + period.replace("-", "")

    return {
        "status": "success",
        "case_id": case_id,
        "period": period,
        "line_item": line_item,
        "amount": amount,
        "reason": reason,
        "sla_business_days": 5,
    }
