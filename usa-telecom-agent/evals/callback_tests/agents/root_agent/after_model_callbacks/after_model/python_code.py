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
after_model_callback - USA Telecom root_agent

Farewell injection: when the model emits an `end_session` tool call, prepend
a fixed farewell utterance UNLESS a farewell-like line was already produced
earlier in the same turn (multi-model-call de-dup).
"""

from typing import Optional

FAREWELL_TEXT = "Thank you for calling USA Telecom. Have a great day!"
FAREWELL_FINGERPRINT = "thank you for calling"


def after_model_callback(
    callback_context: CallbackContext, llm_response: LlmResponse
) -> Optional[LlmResponse]:
    # ------------------------------------------------------------------
    # Detect end_session and any text already in this model call.
    # ------------------------------------------------------------------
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

    # ------------------------------------------------------------------
    # Multi-model-call de-dup: if the agent already produced a farewell-like
    # line in an earlier model call within this turn, do not inject again.
    # ------------------------------------------------------------------
    for event in reversed(callback_context.events):
        if event.is_user():
            break  # reached the last user message; no prior agent farewell
        if event.is_agent():
            for p in event.parts():
                content = p.text_or_transcript()
                if content and FAREWELL_FINGERPRINT in content.lower():
                    return None

    if has_text_this_call:
        # Some text already in this call - do not prepend a second utterance.
        return None

    new_parts = [Part.from_text(text=FAREWELL_TEXT)]
    new_parts.extend(llm_response.content.parts)
    return LlmResponse.from_parts(parts=new_parts)
