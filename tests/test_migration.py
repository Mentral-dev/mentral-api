import os
import unittest
from unittest.mock import patch
from mentral_api import MentralAPI, MentralID, OpenbotAPI, OpenbotID, __version__

class MigrationTests(unittest.TestCase):
    def test_aliases_and_version(self):
        self.assertIs(MentralID, MentralAPI)
        self.assertIs(OpenbotAPI, MentralAPI)
        self.assertIs(OpenbotID, MentralAPI)
        self.assertEqual(__version__, '1.4.0')

    def test_legacy_environment(self):
        with patch.dict(os.environ, {'OPENBOT_API_KEY':'old', 'OPENBOT_ADMIN_API_KEY':'old-admin'}, clear=True):
            api = MentralAPI()
            self.assertEqual(api.api_key, 'old')
            self.assertEqual(api.admin_key, 'old-admin')

    def test_new_environment_priority(self):
        with patch.dict(os.environ, {'OPENBOT_API_KEY':'old', 'MENTRAL_API_KEY':'new', 'OPENBOT_ADMIN_API_KEY':'old-admin', 'MENTRAL_ADMIN_API_KEY':'new-admin'}, clear=True):
            api = MentralAPI()
            self.assertEqual(api.api_key, 'new')
            self.assertEqual(api.admin_key, 'new-admin')
