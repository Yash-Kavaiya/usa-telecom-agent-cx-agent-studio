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
C02 + C04 — before_model_callback tests (root_agent)

Covers:
  C02: Silence handling (no_input_counter increment and end_session at MAX)
  C04: Escalation trigger path (deterministic LlmResponse with tool calls)
"""

import os
import sys
from unittest.mock import MagicMock, patch

# ---------------------------------------------------------------------------
# 1. Prepend the agents/…/python_code.py directory so it can be imported.
# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.join(
    os.path.dirname(__file__),
    "..", "..", "..", "..", "agents", "root_agent",
    "before_model_callbacks", "before_model",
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
from python_code import before_model_callback  # noqa: E402
from cxas_scrapi.utils.callback_libs import (  # noqa: E402
    CallbackContext,
    Content,
    LlmRequest,
    LlmResponse,
    Part,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

SILENCE_TEXT = "<context>no user activity detected"


def _make_ctx(state: dict) -> MagicMock:
    ctx = MagicMock()
    ctx.state = state
    return ctx


def _make_request_with_silence() -> MagicMock:
    """Return an LlmRequest mock whose last content contains a silence part."""
    silence_part = MagicMock()
    silence_part.text = SILENCE_TEXT
    last_content = MagicMock()
    last_content.parts = [silence_part]
    req = MagicMock()
    req.contents = [last_content]
    return req


def _make_request_no_silence() -> MagicMock:
    """Return an LlmRequest mock with a normal (non-silence) user turn."""
    normal_part = MagicMock()
    normal_part.text = "Hello, I need help with my bill"
    last_content = MagicMock()
    last_content.parts = [normal_part]
    req = MagicMock()
    req.contents = [last_content]
    return req


def _make_empty_request() -> MagicMock:
    """Return an LlmRequest mock with empty contents."""
    req = MagicMock()
    req.contents = []
    return req


# ---------------------------------------------------------------------------
# C02: No-op path
# ---------------------------------------------------------------------------

class TestNoOpPath:
    """No escalation trigger, no silence — callback returns None."""

    def test_normal_turn_returns_none(self):
        ctx = _make_ctx({"_action_trigger": ""})
        req = _make_request_no_silence()
        result = before_model_callback(ctx, req)
        assert result is None

    def test_empty_contents_returns_none(self):
        ctx = _make_ctx({"_action_trigger": ""})
        req = _make_empty_request()
        result = before_model_callback(ctx, req)
        assert result is None

    def test_normal_turn_resets_counter_when_nonzero(self):
        """A real user turn after silences resets no_input_counter to '0'."""
        ctx = _make_ctx({"_action_trigger": "", "no_input_counter": "1"})
        req = _make_request_no_silence()
        before_model_callback(ctx, req)
        assert ctx.state["no_input_counter"] == "0"

    def test_normal_turn_leaves_zero_counter_untouched(self):
        ctx = _make_ctx({"_action_trigger": "", "no_input_counter": "0"})
        req = _make_request_no_silence()
        before_model_callback(ctx, req)
        assert ctx.state["no_input_counter"] == "0"


# ---------------------------------------------------------------------------
# C02: Silence increment
# ---------------------------------------------------------------------------

class TestSilenceIncrement:
    """Silence input increments no_input_counter without triggering end_session
    until MAX_SILENCES is reached."""

    def test_first_silence_increments_to_1(self):
        ctx = _make_ctx({"_action_trigger": "", "no_input_counter": "0"})
        req = _make_request_with_silence()
        result = before_model_callback(ctx, req)
        assert result is None
        assert ctx.state["no_input_counter"] == "1"

    def test_second_silence_increments_to_2(self):
        ctx = _make_ctx({"_action_trigger": "", "no_input_counter": "1"})
        req = _make_request_with_silence()
        result = before_model_callback(ctx, req)
        assert result is None
        assert ctx.state["no_input_counter"] == "2"

    def test_silence_from_missing_counter_starts_at_1(self):
        """Counter defaults to '0' when not set; first silence yields '1'."""
        ctx = _make_ctx({"_action_trigger": ""})
        req = _make_request_with_silence()
        result = before_model_callback(ctx, req)
        assert result is None
        assert ctx.state["no_input_counter"] == "1"


# ---------------------------------------------------------------------------
# C02: Silence end session
# ---------------------------------------------------------------------------

class TestSilenceEndSession:
    """Third consecutive silence (counter at '2' → increments to '3')
    causes the callback to return a deterministic LlmResponse containing
    an end_session tool call."""

    def test_third_silence_returns_llm_response(self):
        ctx = _make_ctx({"_action_trigger": "", "no_input_counter": "2"})
        req = _make_request_with_silence()
        result = before_model_callback(ctx, req)
        assert result is not None

    def test_third_silence_counter_becomes_3(self):
        ctx = _make_ctx({"_action_trigger": "", "no_input_counter": "2"})
        req = _make_request_with_silence()
        before_model_callback(ctx, req)
        assert ctx.state["no_input_counter"] == "3"

    def test_third_silence_response_contains_end_session(self):
        """The response's parts must include an end_session function call."""
        ctx = _make_ctx({"_action_trigger": "", "no_input_counter": "2"})
        req = _make_request_with_silence()
        result = before_model_callback(ctx, req)
        # result is produced by python_code.LlmResponse.from_parts (mocked);
        # verify that from_parts was called with a part containing 'end_session'.
        call_args = python_code.LlmResponse.from_parts.call_args
        assert call_args is not None
        parts_arg = call_args[1].get("parts") or call_args[0][0]
        # Check that Part.from_function_call was called with end_session
        fc_calls = [str(c) for c in python_code.Part.from_function_call.call_args_list]
        assert any("end_session" in c for c in fc_calls)

    def test_silence_at_count_exactly_3_also_triggers(self):
        """Any count >= MAX_SILENCES (3) should trigger end_session."""
        ctx = _make_ctx({"_action_trigger": "", "no_input_counter": "3"})
        req = _make_request_with_silence()
        result = before_model_callback(ctx, req)
        assert result is not None


# ---------------------------------------------------------------------------
# C04: Escalation trigger — root_agent
# ---------------------------------------------------------------------------

class TestEscalationTriggerRoot:
    """When state['_action_trigger'] == 'escalate', the callback skips the
    LLM and returns a deterministic two-part response with
    create_escalation_ticket + transfer_to_agent."""

    def test_escalation_returns_non_none(self):
        ctx = _make_ctx({
            "_action_trigger": "escalate",
            "_escalation_reason": "billing_dispute",
            "_escalation_topic": "overcharge",
        })
        req = _make_empty_request()
        result = before_model_callback(ctx, req)
        assert result is not None

    def test_escalation_clears_action_trigger(self):
        ctx = _make_ctx({
            "_action_trigger": "escalate",
            "_escalation_reason": "billing_dispute",
            "_escalation_topic": "overcharge",
        })
        req = _make_empty_request()
        before_model_callback(ctx, req)
        assert ctx.state["_action_trigger"] == ""

    def test_escalation_calls_create_escalation_ticket(self):
        python_code.Part.from_function_call.reset_mock()
        ctx = _make_ctx({
            "_action_trigger": "escalate",
            "_escalation_reason": "billing_dispute",
            "_escalation_topic": "overcharge",
        })
        req = _make_empty_request()
        before_model_callback(ctx, req)
        fc_calls = python_code.Part.from_function_call.call_args_list
        names = [c[1].get("name") or c[0][0] for c in fc_calls]
        assert "create_escalation_ticket" in names

    def test_escalation_calls_transfer_to_agent(self):
        python_code.Part.from_function_call.reset_mock()
        ctx = _make_ctx({
            "_action_trigger": "escalate",
            "_escalation_reason": "network_issue",
            "_escalation_topic": "outage",
        })
        req = _make_empty_request()
        before_model_callback(ctx, req)
        fc_calls = python_code.Part.from_function_call.call_args_list
        names = [c[1].get("name") or c[0][0] for c in fc_calls]
        assert "transfer_to_agent" in names

    def test_escalation_passes_reason_and_topic(self):
        python_code.Part.from_function_call.reset_mock()
        ctx = _make_ctx({
            "_action_trigger": "escalate",
            "_escalation_reason": "my_reason",
            "_escalation_topic": "my_topic",
        })
        req = _make_empty_request()
        before_model_callback(ctx, req)
        fc_calls = python_code.Part.from_function_call.call_args_list
        ticket_call = next(
            c for c in fc_calls
            if (c[1].get("name") or c[0][0]) == "create_escalation_ticket"
        )
        args_dict = ticket_call[1].get("args") or ticket_call[0][1]
        assert args_dict["reason"] == "my_reason"
        assert args_dict["topic"] == "my_topic"

    def test_no_escalation_without_trigger(self):
        """Escalation must NOT fire when _action_trigger is empty."""
        ctx = _make_ctx({"_action_trigger": ""})
        req = _make_request_no_silence()
        result = before_model_callback(ctx, req)
        assert result is None

    def test_escalation_with_empty_reason_and_topic(self):
        """Escalation fires even when reason/topic are empty strings."""
        ctx = _make_ctx({
            "_action_trigger": "escalate",
        })
        req = _make_empty_request()
        result = before_model_callback(ctx, req)
        assert result is not None
        assert ctx.state["_action_trigger"] == ""
