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
C01 — before_agent_callback tests (root_agent)

Covers:
  - Already-authenticated guard (early return)
  - Successful account lookup (ACC-001, ACC-002)
  - Failed / unknown account lookup (ACC-003)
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
    "before_agent_callbacks", "before_agent",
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
from python_code import before_agent_callback  # noqa: E402
from cxas_scrapi.utils.callback_libs import (  # noqa: E402
    CallbackContext,
    Content,
    Part,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_ctx(state: dict) -> MagicMock:
    """Return a minimal CallbackContext mock with the given state dict."""
    ctx = MagicMock()
    ctx.state = state
    return ctx


# ---------------------------------------------------------------------------
# Test classes
# ---------------------------------------------------------------------------

class TestAlreadyAuthenticated:
    """When auth_status is already truthy the callback must return None
    without touching any other state key."""

    def test_returns_none(self):
        ctx = _make_ctx({"auth_status": "authenticated", "account_id": "ACC-001"})
        result = before_agent_callback(ctx)
        assert result is None

    def test_does_not_overwrite_state(self):
        ctx = _make_ctx({
            "auth_status": "authenticated",
            "customer_name": "Original Name",
            "account_id": "ACC-001",
        })
        before_agent_callback(ctx)
        # State must be untouched — the guard returns early.
        assert ctx.state["customer_name"] == "Original Name"

    def test_partial_auth_status_still_guards(self):
        """Any truthy value (not just 'authenticated') should trigger the guard."""
        ctx = _make_ctx({"auth_status": "pending", "account_id": "ACC-001"})
        result = before_agent_callback(ctx)
        assert result is None


class TestAuthSuccess:
    """When account_id is found in MOCK_ACCOUNTS the callback sets the
    expected state keys and returns None."""

    def test_acc001_returns_none(self):
        ctx = _make_ctx({"auth_status": "", "account_id": "ACC-001"})
        assert before_agent_callback(ctx) is None

    def test_acc001_sets_auth_status(self):
        ctx = _make_ctx({"auth_status": "", "account_id": "ACC-001"})
        before_agent_callback(ctx)
        assert ctx.state["auth_status"] == "authenticated"

    def test_acc001_sets_customer_name(self):
        ctx = _make_ctx({"auth_status": "", "account_id": "ACC-001"})
        before_agent_callback(ctx)
        assert ctx.state["customer_name"] == "Alex Johnson"

    def test_acc001_sets_account_tier(self):
        ctx = _make_ctx({"auth_status": "", "account_id": "ACC-001"})
        before_agent_callback(ctx)
        assert ctx.state["account_tier"] == "Gold"

    def test_acc001_sets_current_plan(self):
        ctx = _make_ctx({"auth_status": "", "account_id": "ACC-001"})
        before_agent_callback(ctx)
        assert ctx.state["current_plan"] == "Unlimited Pro"

    def test_acc001_api_failed_false(self):
        ctx = _make_ctx({"auth_status": "", "account_id": "ACC-001"})
        before_agent_callback(ctx)
        assert ctx.state["api_failed"] == "false"

    def test_acc002_sets_correct_profile(self):
        ctx = _make_ctx({"auth_status": "", "account_id": "ACC-002"})
        before_agent_callback(ctx)
        assert ctx.state["auth_status"] == "authenticated"
        assert ctx.state["customer_name"] == "Bailey Rivera"
        assert ctx.state["account_tier"] == "Silver"
        assert ctx.state["current_plan"] == "Value Plus"
        assert ctx.state["api_failed"] == "false"


class TestAuthFailure:
    """When account_id is unknown (e.g. ACC-003) or missing, the callback
    sets auth_status='unauthenticated' and api_failed='true'."""

    def test_unknown_account_returns_none(self):
        ctx = _make_ctx({"auth_status": "", "account_id": "ACC-003"})
        assert before_agent_callback(ctx) is None

    def test_unknown_account_sets_unauthenticated(self):
        ctx = _make_ctx({"auth_status": "", "account_id": "ACC-003"})
        before_agent_callback(ctx)
        assert ctx.state["auth_status"] == "unauthenticated"

    def test_unknown_account_sets_api_failed(self):
        ctx = _make_ctx({"auth_status": "", "account_id": "ACC-003"})
        before_agent_callback(ctx)
        assert ctx.state["api_failed"] == "true"

    def test_unknown_account_clears_customer_fields(self):
        ctx = _make_ctx({"auth_status": "", "account_id": "ACC-003"})
        before_agent_callback(ctx)
        assert ctx.state["customer_name"] == ""
        assert ctx.state["account_tier"] == ""
        assert ctx.state["current_plan"] == ""

    def test_missing_account_id_sets_unauthenticated(self):
        ctx = _make_ctx({"auth_status": ""})
        before_agent_callback(ctx)
        assert ctx.state["auth_status"] == "unauthenticated"
        assert ctx.state["api_failed"] == "true"
