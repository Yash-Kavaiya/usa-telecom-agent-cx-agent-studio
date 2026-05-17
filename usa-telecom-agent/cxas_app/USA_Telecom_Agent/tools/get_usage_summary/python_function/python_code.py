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
get_usage_summary - mock data/voice/SMS usage for the current period.
"""


def get_usage_summary() -> dict:
    """Return mock usage summary for the current billing period."""
    auth_status = context.state.get("auth_status", "")
    if auth_status != "authenticated":
        return {
            "status": "error",
            "error": "Usage summary requires an authenticated session.",
            "agent_action": "Inform the user of the issue and ask if they would like to be connected to a human agent.",
        }

    return {
        "status": "success",
        "period": "2026-05",
        "data_gb_used": 18.4,
        "voice_minutes_used": 312,
        "sms_count": 168,
    }
