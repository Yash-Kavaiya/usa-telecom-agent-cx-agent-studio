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
check_outage_status - mock outage lookup keyed by ZIP code.
'94110' is mocked as having an active outage; other ZIPs return clear.
"""


def check_outage_status(zip_code: str = "") -> dict:
    """Check whether the given ZIP has a known outage."""
    if not zip_code:
        return {
            "status": "error",
            "error": "zip_code is required.",
            "agent_action": "Ask the customer for their five-digit ZIP code.",
        }

    if zip_code == "94110":
        return {
            "status": "success",
            "outage": True,
            "zip_code": zip_code,
            "affected_services": ["data", "voice"],
            "eta_to_restore": "2026-05-17T18:30:00Z",
        }

    return {
        "status": "success",
        "outage": False,
        "zip_code": zip_code,
    }
