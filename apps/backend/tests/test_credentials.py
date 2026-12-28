import json
import unittest
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4

from app.identity.credentials import (
    AttemptBudget,
    Credential,
    IdentityBusy,
    InvalidCredentials,
    check_password,
)


class CredentialTests(unittest.TestCase):
    def test_verified_member(self):
        member = Credential(uuid4(), "encoded-member")
        matches = Mock(return_value=True)
        self.assertEqual(check_password(member, " submitted ", "dummy", matches), member.user_id)
        matches.assert_called_once_with(member.encoded, " submitted ")
        self.assertNotIn(member.encoded, repr(member))

    def test_wrong_password(self):
        member = Credential(uuid4(), "encoded-member")
        matches = Mock(return_value=False)
        with self.assertRaises(InvalidCredentials):
            check_password(member, "incorrect", "dummy", matches)
        matches.assert_called_once_with(member.encoded, "incorrect")

    def test_absent_credential_checks_dummy_and_cannot_succeed(self):
        for result in (True, False):
            matches = Mock(return_value=result)
            with self.assertRaises(InvalidCredentials):
                check_password(None, "submitted", "dummy", matches)
            matches.assert_called_once_with("dummy", "submitted")

    def test_shared_window_drops_only_expired_attempts(self):
        budget = AttemptBudget()
        for i in range(12):
            budget.reserve(i)
        with self.assertRaises(IdentityBusy):
            budget.reserve(59.99)
        budget.reserve(60)
        with self.assertRaises(IdentityBusy):
            budget.reserve(60.01)
        budget.reserve(61)

    def test_planned_login_examples(self):
        fixture = Path(__file__).resolve().parents[3] / "packages/api-contracts/login.json"
        cases = json.loads(fixture.read_text())
        self.assertEqual(set(cases["request"]), {"email", "password"})
        self.assertEqual(cases["invalid"]["status"], 401)
        self.assertEqual(cases["grant"]["expires_in"], 600)
        self.assertEqual(cases["bootstrap"]["csrf_token"], cases["grant"]["csrf_token"])
