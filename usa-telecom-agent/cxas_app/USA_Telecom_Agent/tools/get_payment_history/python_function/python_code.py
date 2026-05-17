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
get_payment_history - mock last 6 payments.
"""


def get_payment_history() -> dict:
    """Return the last six payments for the authenticated caller (mock)."""
    auth_status = context.state.get("auth_status", "")
    if auth_status != "authenticated":
        return {
            "status": "error",
            "error": "Payment history requires an authenticated session.",
            "agent_action": "Inform the user of the issue and ask if they would like to be connected to a human agent.",
        }

    return {
        "status": "success",
        "payments": [
            {"date": "2026-05-04", "amount": "$74.20", "status": "succeeded"},
            {"date": "2026-04-04", "amount": "$72.10", "status": "succeeded"},
            {"date": "2026-03-05", "amount": "$73.80", "status": "succeeded"},
            {"date": "2026-02-05", "amount": "$71.40", "status": "succeeded"},
            {"date": "2026-01-04", "amount": "$70.90", "status": "succeeded"},
            {"date": "2025-12-05", "amount": "$72.50", "status": "succeeded"},
        ],
    }
