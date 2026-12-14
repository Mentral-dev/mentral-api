import unittest
from unittest.mock import Mock

from mentral_api import MentralAPI, APIError


class TestCheckAccess(unittest.TestCase):
    def setUp(self):
        self.client = MentralAPI(api_key="dummy")
        self.client._get = Mock(return_value={
            "user_id": 7, "exists": True, "status": "developer", "level": 4, "global_ban": {"banned": False},
        })

    def test_multiple_statuses_accept_developer(self):
        self.assertTrue(self.client.check_access(7, ("tester", "developer"), level=2))

    def test_no_matching_status(self):
        self.assertFalse(self.client.check_access(7, ("tester", "admin"), level=1))

    def test_level_too_high(self):
        self.assertFalse(self.client.check_access(7, ("developer",), level=5))

    def test_case_insensitive_string(self):
        self.assertTrue(self.client.check_access(7, " DEVELOPER ", level=4))

    def test_not_existing_is_denied(self):
        self.client._get.return_value = {"exists": False, "status": "developer", "level": 4, "global_ban": {"banned": False}}
        self.assertFalse(self.client.check_access(7, ["developer"], level=1))

    def test_banned_is_denied(self):
        self.client._get.return_value = {"exists": True, "status": "banned", "level": 4, "global_ban": {"banned": False}}
        self.assertFalse(self.client.check_access(7, ["developer", "tester"], level=1))

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            self.client.check_access(7, [], level=1)
        with self.assertRaises(ValueError):
            self.client.check_access(7, "developer", level=0)

    def test_legacy_call(self):
        self.client._get.return_value = {"allowed": True}
        self.assertTrue(self.client.check_access(7))
        self.client._get.assert_called_once_with("/api/check_access/7")

    def test_fail_closed_on_bad_response(self):
        self.client._get.return_value = {"exists": True, "status": "developer", "level": "4"}
        with self.assertRaises(APIError):
            self.client.check_access(7, "developer", level=2)


if __name__ == "__main__":
    unittest.main()
