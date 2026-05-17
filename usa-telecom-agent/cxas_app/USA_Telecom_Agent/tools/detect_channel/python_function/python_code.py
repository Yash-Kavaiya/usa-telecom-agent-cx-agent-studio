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
detect_channel - sets the 'channel' session variable to 'voice' or 'text'
based on request metadata. Defaults to 'voice' when nothing identifies the
channel (mock heuristic for the scaffolded skeleton).
"""


def detect_channel(hint: str = "") -> dict:
    """Set channel session variable based on metadata hint or default to voice."""
    current = context.state.get("channel", "")
    if current in ("voice", "text"):
        return {
            "status": "success",
            "channel": current,
            "note": "channel already set",
        }

    detected = "voice"
    if hint:
        lowered = hint.lower()
        if "text" in lowered or "chat" in lowered or "sms" in lowered:
            detected = "text"

    context.state["channel"] = detected
    return {
        "status": "success",
        "channel": detected,
        "agent_action": f"Channel detected as '{detected}'. Proceed with appropriate modality.",
    }
