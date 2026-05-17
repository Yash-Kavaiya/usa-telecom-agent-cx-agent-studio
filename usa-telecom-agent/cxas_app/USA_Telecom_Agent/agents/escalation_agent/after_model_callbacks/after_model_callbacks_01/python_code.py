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
after_model_callback - escalation_agent

Warm-transfer farewell injection. If the model emits an `end_session`
call, prepend a fixed warm-transfer farewell so the caller always hears it
before the session ends. De-dup against prior model calls in the same turn.
"""

from typing import Optional

TRANSFER_FAREWELL = (
    "Please hold while I connect you with a specialist who can assist you further."
)
FAREWELL_FINGERPRINT = "please hold"


def after_model_callback(
    callback_context: CallbackContext, llm_response: LlmResponse
) -> Optional[LlmResponse]:
    has_end_session = False
    has_text_this_call = False

    for part in llm_response.content.parts:
        if part.has_function_call("end_session"):
            has_end_session = True
            continue
        content = part.text_or_transcript()
        if content and len(content.strip()) > 0:
            has_text_this_call = True

    if not has_end_session:
        return None

    # De-dup across multi-model-call turn
    for event in reversed(callback_context.events):
        if event.is_user():
            break
        if event.is_agent():
            for p in event.parts():
                content = p.text_or_transcript()
                if content and FAREWELL_FINGERPRINT in content.lower():
                    return None

    if has_text_this_call:
        return None

    new_parts = [Part.from_text(text=TRANSFER_FAREWELL)]
    new_parts.extend(llm_response.content.parts)
    return LlmResponse.from_parts(parts=new_parts)
