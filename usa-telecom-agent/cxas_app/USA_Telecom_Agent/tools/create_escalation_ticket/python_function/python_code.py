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
create_escalation_ticket - mock escalation ticket creation.
Reads reason and topic from args (preferred) or from session state as fallback.
Returns a ticket number.
"""


def create_escalation_ticket(
    reason: str = "",
    topic: str = "",
) -> dict:
    """Create a mock escalation ticket; returns ticket number."""
    if not reason:
        reason = context.state.get("_escalation_reason", "")
    if not topic:
        topic = context.state.get("_escalation_topic", "general")

    if not reason:
        return {
            "status": "error",
            "error": "reason is required.",
            "agent_action": "Inform the user of the issue and ask if they would like to be connected to a human agent.",
        }

    account_id = context.state.get("account_id", "ACC-000")
    ticket_id = "ESC-" + account_id.replace("ACC-", "") + "-0001"

    return {
        "status": "success",
        "ticket_id": ticket_id,
        "reason": reason,
        "topic": topic,
        "queue": topic if topic else "general",
    }
