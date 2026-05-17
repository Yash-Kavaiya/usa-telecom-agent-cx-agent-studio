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
C03 — after_model_callback tests (root_agent)

Covers:
  - No end_session in response → returns None (pass-through)
  - end_session present, no prior farewell → farewell injected as first part
  - end_session present, farewell already in prior event → no duplicate
  - end_session present, text already in same call → no prepend
"""

import os
import sys
from unittest.mock import MagicMock

# ---------------------------------------------------------------------------
# 1. Prepend the agents/…/python_code.py directory so it can be imported.
# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.join(
    os.path.dirname(__file__),
    "..", "..", "..", "..", "agents", "root_agent",
    "after_model_callbacks", "after_model",
))

# ---------------------------------------------------------------------------
# 2. Import module and inject GECX-provided globals BEFORE importing the fn.
# ---------------------------------------------------------------------------
import python_code  # noqa: E402

python_code.Part = MagicMock()
python_code.Content = MagicMock()
python_code.LlmResponse = MagicMock()
python_code.LlmRequest = MagicMock()
python_code.CallbackContext = MagicMock()

# ---------------------------------------------------------------------------
# 3. Import the function under test and real callback_libs types.
# ---------------------------------------------------------------------------
from python_code import after_model_callback  # noqa: E402
from cxas_scrapi.utils.callback_libs import (  # noqa: E402
    CallbackContext,
    Content,
    LlmResponse,
    Part,
)

# Constants from python_code (not mocked — they're plain strings).
FAREWELL_TEXT = "Thank you for calling USA Telecom. Have a great day!"
FAREWELL_FINGERPRINT = "thank you for calling"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_part_with_end_session() -> MagicMock:
    part = MagicMock()
    part.has_function_call.side_effect = lambda name: name == "end_session"
    part.text_or_transcript.return_value = None
    return part


def _make_text_part(text: str) -> MagicMock:
    part = MagicMock()
    part.has_function_call.return_value = False
    part.text_or_transcript.return_value = text
    return part


def _make_response_no_end_session(text: str = "Some response") -> MagicMock:
    """LlmResponse mock with no end_session tool call."""
    part = _make_text_part(text)
    content = MagicMock()
    content.parts = [part]
    resp = MagicMock()
    resp.content = content
    return resp


def _make_response_with_end_session(has_text: bool = False) -> MagicMock:
    """LlmResponse mock that includes an end_session part.

    If has_text=True, also includes a text part in the same call to simulate
    the 'already has text' branch.
    """
    parts = []
    if has_text:
        parts.append(_make_text_part("Goodbye from model"))
    parts.append(_make_part_with_end_session())
    content = MagicMock()
    content.parts = parts
    resp = MagicMock()
    resp.content = content
    return resp


def _make_ctx_no_prior_events() -> MagicMock:
    """CallbackContext with no prior agent events (fresh turn)."""
    ctx = MagicMock()
    ctx.events = []
    return ctx


def _make_ctx_with_farewell_event() -> MagicMock:
    """CallbackContext where a prior agent event contains farewell text."""
    farewell_part = MagicMock()
    farewell_part.text_or_transcript.return_value = FAREWELL_TEXT

    agent_event = MagicMock()
    agent_event.is_user.return_value = False
    agent_event.is_agent.return_value = True
    agent_event.parts.return_value = [farewell_part]

    ctx = MagicMock()
    ctx.events = [agent_event]
    return ctx


def _make_ctx_with_non_farewell_event() -> MagicMock:
    """CallbackContext where a prior agent event has unrelated text."""
    normal_part = MagicMock()
    normal_part.text_or_transcript.return_value = "Your bill is $45.00."

    agent_event = MagicMock()
    agent_event.is_user.return_value = False
    agent_event.is_agent.return_value = True
    agent_event.parts.return_value = [normal_part]

    ctx = MagicMock()
    ctx.events = [agent_event]
    return ctx


# ---------------------------------------------------------------------------
# Test classes
# ---------------------------------------------------------------------------

class TestNoEndSession:
    """When the response contains no end_session tool call, the callback
    must return None (original response passes through unchanged)."""

    def test_plain_text_response_returns_none(self):
        ctx = _make_ctx_no_prior_events()
        resp = _make_response_no_end_session("Your balance is $45.00.")
        result = after_model_callback(ctx, resp)
        assert result is None

    def test_empty_parts_returns_none(self):
        ctx = _make_ctx_no_prior_events()
        content = MagicMock()
        content.parts = []
        resp = MagicMock()
        resp.content = content
        result = after_model_callback(ctx, resp)
        assert result is None


class TestFarewellInjected:
    """When the response has end_session and no prior farewell, the callback
    prepends FAREWELL_TEXT as the first part and returns a new LlmResponse."""

    def test_returns_non_none(self):
        ctx = _make_ctx_no_prior_events()
        resp = _make_response_with_end_session(has_text=False)
        result = after_model_callback(ctx, resp)
        assert result is not None

    def test_from_parts_called(self):
        """LlmResponse.from_parts must be called (creates the new response)."""
        python_code.LlmResponse.from_parts.reset_mock()
        python_code.Part.from_text.reset_mock()
        ctx = _make_ctx_no_prior_events()
        resp = _make_response_with_end_session(has_text=False)
        after_model_callback(ctx, resp)
        assert python_code.LlmResponse.from_parts.called

    def test_farewell_text_prepended_as_first_part(self):
        """Part.from_text must be called with FAREWELL_TEXT."""
        python_code.Part.from_text.reset_mock()
        ctx = _make_ctx_no_prior_events()
        resp = _make_response_with_end_session(has_text=False)
        after_model_callback(ctx, resp)
        ft_calls = python_code.Part.from_text.call_args_list
        texts = [c[1].get("text") or c[0][0] for c in ft_calls]
        assert FAREWELL_TEXT in texts

    def test_original_parts_included_in_new_response(self):
        """The new response must include the original end_session part."""
        python_code.LlmResponse.from_parts.reset_mock()
        ctx = _make_ctx_no_prior_events()
        end_session_part = _make_part_with_end_session()
        content = MagicMock()
        content.parts = [end_session_part]
        resp = MagicMock()
        resp.content = content
        after_model_callback(ctx, resp)
        call_args = python_code.LlmResponse.from_parts.call_args
        if call_args:
            parts_arg = call_args[1].get("parts") or call_args[0][0]
            assert end_session_part in parts_arg

    def test_non_farewell_prior_event_still_injects(self):
        """A prior agent event with non-farewell text does not block injection."""
        python_code.Part.from_text.reset_mock()
        ctx = _make_ctx_with_non_farewell_event()
        resp = _make_response_with_end_session(has_text=False)
        after_model_callback(ctx, resp)
        ft_calls = python_code.Part.from_text.call_args_list
        texts = [c[1].get("text") or c[0][0] for c in ft_calls]
        assert FAREWELL_TEXT in texts


class TestFarewellNotDuplicated:
    """De-duplication: when a prior agent event already contains farewell-like
    text, or when the current model call already has text, the callback must
    return None (no second farewell)."""

    def test_prior_farewell_event_returns_none(self):
        ctx = _make_ctx_with_farewell_event()
        resp = _make_response_with_end_session(has_text=False)
        result = after_model_callback(ctx, resp)
        assert result is None

    def test_text_in_same_call_returns_none(self):
        """If the model already produced text in this call, no prepend."""
        ctx = _make_ctx_no_prior_events()
        resp = _make_response_with_end_session(has_text=True)
        result = after_model_callback(ctx, resp)
        assert result is None

    def test_prior_farewell_case_insensitive(self):
        """Fingerprint match is case-insensitive ('Thank You For Calling')."""
        upper_part = MagicMock()
        upper_part.text_or_transcript.return_value = "Thank You For Calling USA Telecom."
        agent_event = MagicMock()
        agent_event.is_user.return_value = False
        agent_event.is_agent.return_value = True
        agent_event.parts.return_value = [upper_part]
        ctx = MagicMock()
        ctx.events = [agent_event]
        resp = _make_response_with_end_session(has_text=False)
        result = after_model_callback(ctx, resp)
        assert result is None
