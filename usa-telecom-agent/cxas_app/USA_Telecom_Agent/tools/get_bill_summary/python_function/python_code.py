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
get_bill_summary - mock summary of the current bill plus the prior 3 bills.
Returns total, due date, and a paid flag per bill.
"""


def get_bill_summary() -> dict:
    """Return mock current + prior-3 bills for the authenticated caller."""
    auth_status = context.state.get("auth_status", "")
    if auth_status != "authenticated":
        return {
            "status": "error",
            "error": "Bill lookup requires an authenticated session.",
            "agent_action": "Inform the user of the issue and ask if they would like to be connected to a human agent.",
        }

    return {
        "status": "success",
        "current_bill": {
            "period": "2026-05",
            "amount": "$78.45",
            "due_date": "2026-06-05",
            "paid": False,
        },
        "previous_bills": [
            {"period": "2026-04", "amount": "$74.20", "due_date": "2026-05-05", "paid": True},
            {"period": "2026-03", "amount": "$72.10", "due_date": "2026-04-05", "paid": True},
            {"period": "2026-02", "amount": "$73.80", "due_date": "2026-03-05", "paid": True},
        ],
    }
