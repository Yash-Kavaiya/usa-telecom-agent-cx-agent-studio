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
get_available_plans - mock plan catalog with pricing and key features.
"""


def get_available_plans() -> dict:
    """Return mock plan catalog."""
    auth_status = context.state.get("auth_status", "")
    if not auth_status:
        return {
            "status": "error",
            "error": "Session not initialized.",
            "agent_action": "Inform the customer you are having trouble retrieving plan information and offer to connect them to a human agent.",
        }
    return {
        "status": "success",
        "plans": [
            {
                "name": "Essential",
                "monthly_price": "$40.00",
                "data_gb": 5,
                "features": ["Unlimited talk", "Unlimited text"],
            },
            {
                "name": "Value Plus",
                "monthly_price": "$60.00",
                "data_gb": 20,
                "features": ["Unlimited talk", "Unlimited text", "5G access"],
            },
            {
                "name": "Unlimited Pro",
                "monthly_price": "$85.00",
                "data_gb": -1,
                "features": [
                    "Unlimited talk",
                    "Unlimited text",
                    "Unlimited 5G data",
                    "Mobile hotspot 25 GB",
                ],
            },
        ],
    }
