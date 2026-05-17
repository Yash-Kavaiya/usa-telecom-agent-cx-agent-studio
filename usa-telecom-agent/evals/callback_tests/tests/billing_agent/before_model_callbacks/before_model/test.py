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
C05 — before_model_callback tests (billing_agent)

Covers:
  - No trigger → returns None (pass-through)
  - _action_trigger == 'escalate' → deterministic LlmResponse with
    create_escalation_ticket + transfer_to_agent, trigger cleared
"""

import os
import sys
from unittest.mock import MagicMock

# ---------------------------------------------------------------------------
# 1. Prepend the agents/…/python_code.py directory so it can be imported.
# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.join(
    os.path.dirname(__file__),
    "..", "..", "..", "..", "agents", "billing_agent",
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

def _make_ctx(state: dict) -> MagicMock:
    ctx = MagicMock()
    ctx.state = state
    return ctx


def _make_empty_request() -> MagicMock:
    req = MagicMock()
    req.contents = []
    return req


# ---------------------------------------------------------------------------
# Test classes
# ---------------------------------------------------------------------------

class TestNoOpPath:
    """When _action_trigger is not 'escalate', the callback returns None."""

    def test_no_trigger_returns_none(self):
        ctx = _make_ctx({"_action_trigger": ""})
        req = _make_empty_request()
        result = before_model_callback(ctx, req)
        assert result is None

    def test_missing_trigger_key_returns_none(self):
        ctx = _make_ctx({})
        req = _make_empty_request()
        result = before_model_callback(ctx, req)
        assert result is None

    def test_other_trigger_value_returns_none(self):
        ctx = _make_ctx({"_action_trigger": "something_else"})
        req = _make_empty_request()
        result = before_model_callback(ctx, req)
        assert result is None

    def test_no_trigger_does_not_call_from_parts(self):
        python_code.LlmResponse.from_parts.reset_mock()
        ctx = _make_ctx({"_action_trigger": ""})
        req = _make_empty_request()
        before_model_callback(ctx, req)
        python_code.LlmResponse.from_parts.assert_not_called()


class TestEscalationTrigger:
    """When _action_trigger == 'escalate', the callback returns a deterministic
    LlmResponse and clears the trigger."""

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
            "_escalation_reason": "payment_failed",
            "_escalation_topic": "late_fee",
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
            "_escalation_reason": "payment_failed",
            "_escalation_topic": "late_fee",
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

    def test_escalation_transfers_to_escalation_agent(self):
        python_code.Part.from_function_call.reset_mock()
        ctx = _make_ctx({
            "_action_trigger": "escalate",
            "_escalation_reason": "fraud",
            "_escalation_topic": "unauthorized_charge",
        })
        req = _make_empty_request()
        before_model_callback(ctx, req)
        fc_calls = python_code.Part.from_function_call.call_args_list
        transfer_call = next(
            c for c in fc_calls
            if (c[1].get("name") or c[0][0]) == "transfer_to_agent"
        )
        args_dict = transfer_call[1].get("args") or transfer_call[0][1]
        assert args_dict["agent"] == "escalation_agent"

    def test_escalation_with_empty_reason_and_topic(self):
        """Escalation fires even when reason/topic are absent."""
        ctx = _make_ctx({"_action_trigger": "escalate"})
        req = _make_empty_request()
        result = before_model_callback(ctx, req)
        assert result is not None
        assert ctx.state["_action_trigger"] == ""

    def test_escalation_calls_from_parts(self):
        python_code.LlmResponse.from_parts.reset_mock()
        ctx = _make_ctx({
            "_action_trigger": "escalate",
            "_escalation_reason": "r",
            "_escalation_topic": "t",
        })
        req = _make_empty_request()
        before_model_callback(ctx, req)
        assert python_code.LlmResponse.from_parts.called
