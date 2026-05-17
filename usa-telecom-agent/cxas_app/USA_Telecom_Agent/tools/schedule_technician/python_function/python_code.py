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
schedule_technician - mock field tech booking. Returns appointment ID and window.
"""


def schedule_technician(
    service_address: str = "",
    preferred_date: str = "",
) -> dict:
    """Book a mock field-tech appointment."""
    auth_status = context.state.get("auth_status", "")
    if auth_status != "authenticated":
        return {
            "status": "error",
            "error": "Tech scheduling requires an authenticated session.",
            "agent_action": "Inform the user of the issue and ask if they would like to be connected to a human agent.",
        }

    if not service_address or not preferred_date:
        return {
            "status": "error",
            "error": "service_address and preferred_date are required.",
            "agent_action": "Ask the customer for the service address and a preferred date.",
        }

    account_id = context.state.get("account_id", "ACC-000")
    appointment_id = "APT-" + account_id.replace("ACC-", "") + "-" + preferred_date.replace("-", "")

    return {
        "status": "success",
        "appointment_id": appointment_id,
        "scheduled_date": preferred_date,
        "scheduled_window": "10:00-14:00 local",
        "service_address": service_address,
    }
