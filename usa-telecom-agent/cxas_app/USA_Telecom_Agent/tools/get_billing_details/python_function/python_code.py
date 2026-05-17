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
get_billing_details - mock line-item breakdown for a given billing period.
"""


def get_billing_details(period: str = "") -> dict:
    """Return mock line-item breakdown for the requested billing period."""
    auth_status = context.state.get("auth_status", "")
    if auth_status != "authenticated":
        return {
            "status": "error",
            "error": "Bill details require an authenticated session.",
            "agent_action": "Inform the user of the issue and ask if they would like to be connected to a human agent.",
        }

    if not period:
        return {
            "status": "error",
            "error": "period is required (format YYYY-MM).",
            "agent_action": "Ask the customer which billing period they want details for.",
        }

    return {
        "status": "success",
        "period": period,
        "line_items": [
            {"description": "Monthly plan charge", "amount": "$60.00"},
            {"description": "Device installment", "amount": "$12.45"},
            {"description": "Taxes and fees", "amount": "$6.00"},
        ],
        "total": "$78.45",
    }
