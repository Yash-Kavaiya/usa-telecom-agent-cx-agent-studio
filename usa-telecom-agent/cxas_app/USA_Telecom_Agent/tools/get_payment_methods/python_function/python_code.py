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
get_payment_methods - mock list of saved payment methods.
"""


def get_payment_methods() -> dict:
    """Return mock saved payment methods for the authenticated caller."""
    auth_status = context.state.get("auth_status", "")
    if auth_status != "authenticated":
        return {
            "status": "error",
            "error": "Payment methods require an authenticated session.",
            "agent_action": "Inform the user of the issue and ask if they would like to be connected to a human agent.",
        }

    return {
        "status": "success",
        "methods": [
            {"id": "pm_1", "type": "card", "brand": "Visa", "last4": "4242"},
            {"id": "pm_2", "type": "bank", "brand": "Chase Checking", "last4": "9981"},
        ],
    }
