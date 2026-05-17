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
get_roaming_rates - mock per-country roaming rates.
"""

RATES = {
    "Canada":   {"data_per_mb": "$0.05", "voice_per_min": "$0.10", "sms_each": "$0.05"},
    "Mexico":   {"data_per_mb": "$0.05", "voice_per_min": "$0.10", "sms_each": "$0.05"},
    "UK":       {"data_per_mb": "$0.12", "voice_per_min": "$0.20", "sms_each": "$0.10"},
    "France":   {"data_per_mb": "$0.12", "voice_per_min": "$0.20", "sms_each": "$0.10"},
    "Germany":  {"data_per_mb": "$0.12", "voice_per_min": "$0.20", "sms_each": "$0.10"},
    "India":    {"data_per_mb": "$0.18", "voice_per_min": "$0.40", "sms_each": "$0.15"},
    "Japan":    {"data_per_mb": "$0.18", "voice_per_min": "$0.40", "sms_each": "$0.15"},
}


def get_roaming_rates(country: str = "") -> dict:
    """Return rates for the requested country."""
    if not country:
        return {
            "status": "error",
            "error": "country is required.",
            "agent_action": "Ask the customer which country they are traveling to.",
        }

    if country not in RATES:
        return {
            "status": "success",
            "country": country,
            "supported": False,
            "rates": {},
            "agent_action": "Tell the customer roaming is not supported there and suggest a local SIM or Wi-Fi-only use.",
        }

    return {
        "status": "success",
        "country": country,
        "supported": True,
        "rates": RATES[country],
    }
