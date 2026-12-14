import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from mentral_api import MentralAPI


class TestClientWriteCalls(unittest.TestCase):
    def setUp(self):
        self.api = MentralAPI(api_key="test")
        self.api._post = Mock(return_value={"tag": "#TEST", "ok": True})

    def test_create_without_admin_secret(self):
        self.assertEqual(self.api.create_id(123, "Alice"), "#TEST")
        self.assertEqual(self.api._post.call_args.kwargs, {})

    def test_activity_without_admin_secret(self):
        self.assertTrue(self.api.register_bot_activity(123, "Random_bot"))
        self.assertEqual(self.api._post.call_args.kwargs, {})

    def test_status_remains_admin_only(self):
        self.api.set_status(123, "user")
        self.assertTrue(self.api._post.call_args.kwargs["admin"])


class TestScopedKeyRegistry(unittest.TestCase):
    def test_scopes_and_revoke(self):
        source = Path(__file__).resolve().parents[1] / "server" / "api" / "api_keys.py"
        if not source.is_file():
            self.skipTest("Server-side api_keys.py not included in client source distribution")
        spec = importlib.util.spec_from_file_location("test_api_keys_scopes", source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            module.DB_PATH = Path(directory) / "keys.db"
            module.initialize()
            read_id, read_key = module.create_key(42, "readonly")
            self.assertTrue(module.key_is_active(read_key))
            self.assertFalse(module.key_has_scope(read_key, "bot_write"))
            write_id, write_key = module.create_key(42, "bot", "read,bot_write")
            self.assertTrue(module.key_has_scope(write_key, "bot_write"))
            self.assertTrue(module.revoke_key(write_id))
            self.assertFalse(module.key_has_scope(write_key, "bot_write"))
            self.assertTrue(any(row[0] == read_id for row in module.list_keys()))


if __name__ == "__main__":
    unittest.main()
