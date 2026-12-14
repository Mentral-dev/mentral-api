import unittest
from unittest.mock import Mock

from mentral_api import MentralAPI, APIError, ROLE, LEVEL


class TestLegacyCompatibility(unittest.TestCase):
    def setUp(self):
        self.api = MentralAPI(api_key="test")
        self.api._get = Mock()
        self.api._post = Mock(return_value={"ok": True, "tag": "#A", "enabled": True})

    def test_old_row_uses_tuple_indexes(self):
        row = [1, "Random_bot", "name", None, None, "#A", "developer", "today", None, 1, 4]
        self.api._get.return_value = {"data": row}
        assert self.api.get_id(1)[6] == "developer"
        assert self.api.get_id(1)[10] == 4

    def test_unknown_user(self):
        self.api._get.return_value = {"data": None}
        self.assertIsNone(self.api.get_id(1))

    def test_get_level_label(self):
        self.api._get.return_value = {"level": 3}
        self.assertEqual(self.api.get_user_level(1), "3 ур.")

    def test_is_banned(self):
        self.api._get.return_value = {"status": "frozen"}
        self.assertTrue(self.api.is_globally_banned(1))

    def test_admin_required_for_mutation(self):
        with self.assertRaises(APIError):
            self.api._request("/api/legacy/account/status", method="POST", payload={"user_id": 1}, admin=True)

    def test_role_metadata(self):
        self.assertIn("admin", ROLE)
        self.assertEqual(LEVEL[4], "4 ур.")


if __name__ == "__main__":
    unittest.main()
