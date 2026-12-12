import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src import auth

class AuthTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.users = Path(self.tmp.name) / 'users.json'
        self.notices = Path(self.tmp.name) / 'notifications.json'
        self.users.write_text('[]', encoding='utf-8')
        self.notices.write_text('[]', encoding='utf-8')
        self.p1 = patch.object(auth, 'USERS_FILE', self.users)
        self.p2 = patch.object(auth, 'NOTIFICATIONS_FILE', self.notices)
        self.p1.start(); self.p2.start()
        self.p3 = patch.object(auth, 'DATA_DIR', Path(self.tmp.name))
        self.p3.start()

    def tearDown(self):
        self.p1.stop(); self.p2.stop(); self.p3.stop(); self.tmp.cleanup()

    def test_register_login_and_change_password(self):
        auth.register('student1', 'secret1', 'Student One', 'SV001', 'sv001@example.com')
        self.assertIsNotNone(auth.login('student1', 'secret1'))
        auth.change_password('student1', 'secret1', 'secret2')
        self.assertIsNone(auth.login('student1', 'secret1'))
        self.assertIsNotNone(auth.login('student1', 'secret2'))

    def test_change_password_rejects_wrong_old_password(self):
        auth.register('student1', 'secret1', 'Student One', 'SV001', 'sv001@example.com')
        with self.assertRaises(ValueError):
            auth.change_password('student1', 'wrongpw', 'secret2')

if __name__ == '__main__':
    unittest.main()
