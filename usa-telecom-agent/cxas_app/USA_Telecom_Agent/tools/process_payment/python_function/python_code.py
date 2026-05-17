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
process_payment - mock one-time payment. Returns confirmation number.
Special-cases payment_method_id == 'pm_fail' to simulate a payment failure
so the payment-failure escalation golden can exercise the trigger path.
"""


def process_payment(
    amount: str = "",
    payment_method_id: str = "",
) -> dict:
    """Execute a one-time payment."""
    auth_status = context.state.get("auth_status", "")
    if auth_status != "authenticated":
        return {
            "status": "error",
            "error": "Payments require an authenticated session.",
            "agent_action": "Inform the user of the issue and ask if they would like to be connected to a human agent.",
        }

    if not amount or not payment_method_id:
        return {
            "status": "error",
            "error": "amount and payment_method_id are required.",
            "agent_action": "Ask the customer for the amount and confirm the payment method, then retry.",
        }

    if payment_method_id == "pm_fail":
        return {
            "status": "error",
            "error": "Payment declined by processor.",
            "agent_action": "Inform the user the payment failed and offer to escalate to a human agent.",
        }

    account_id = context.state.get("account_id", "ACC-000")
    confirmation = "PAY-" + account_id.replace("ACC-", "") + "-0001"

    return {
        "status": "success",
        "confirmation_number": confirmation,
        "amount": amount,
        "payment_method_id": payment_method_id,
    }
