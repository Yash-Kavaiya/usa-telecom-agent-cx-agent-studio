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
run_line_diagnostic - mock line diagnostic. Mode 'fail' simulates a fault
so the schedule-technician golden can exercise the fail path; default is pass.
"""


def run_line_diagnostic(mode: str = "") -> dict:
    """Run a mock diagnostic. mode='fail' to simulate a failed diagnostic."""
    auth_status = context.state.get("auth_status", "")
    if auth_status != "authenticated":
        return {
            "status": "error",
            "error": "Diagnostics require an authenticated session.",
            "agent_action": "Inform the user of the issue and ask if they would like to be connected to a human agent.",
        }

    if mode == "fail":
        return {
            "status": "success",
            "diagnostic_passed": False,
            "issue": "Signal degraded on tower segment 12-B.",
        }

    return {
        "status": "success",
        "diagnostic_passed": True,
        "signal_strength_dbm": -78,
        "issue": "",
    }
