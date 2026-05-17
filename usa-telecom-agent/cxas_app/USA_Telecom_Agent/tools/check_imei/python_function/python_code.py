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
check_imei - mock IMEI validation. Length 15 and not all zeros = pass.
"""


def check_imei(imei: str = "") -> dict:
    """Validate the IMEI for unlock and compatibility (mock)."""
    if not imei:
        return {
            "status": "error",
            "error": "imei is required.",
            "agent_action": "Ask the customer for the 15-digit IMEI of the device.",
        }

    cleaned = "".join(ch for ch in imei if ch.isdigit())

    if len(cleaned) != 15:
        return {
            "status": "error",
            "error": "IMEI must be exactly 15 digits.",
            "agent_action": "Ask the customer to read the IMEI again; it must be 15 digits.",
        }

    if cleaned == "0" * 15:
        return {
            "status": "success",
            "compatible": False,
            "unlock_eligible": False,
            "reason": "Invalid IMEI block.",
        }

    return {
        "status": "success",
        "compatible": True,
        "unlock_eligible": True,
        "reason": "Device cleared on network registry.",
    }
