"""Check employee route isolation without a database server."""
import unittest
from contextlib import nullcontext
from unittest.mock import MagicMock, patch

from app import app


class StaffAccessTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.db = MagicMock()
        self.tx = patch('account_auth.transaction', return_value=nullcontext(self.db))
        self.tx.start()
        self.addCleanup(self.tx.stop)
        self.valid = patch('account_auth.valid_staff', return_value=True)
        self.valid.start()
        self.addCleanup(self.valid.stop)
        with self.client.session_transaction() as session:
            session.update(role='staff', identity_id=7, username='employee', csrf='token')

    def test_employee_cannot_open_admin_or_member_pages(self):
        for path in ('/manage', '/manage/Members', '/module/staff/team-members', '/staff-accounts', '/account', '/welcome-page'):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 403)

    def test_post_requires_csrf(self):
        self.assertEqual(self.client.post('/employee/tasks/1/complete').status_code, 400)

    def test_task_update_is_scoped_to_session_identity(self):
        self.db.session.execute.return_value.rowcount = 0
        with patch('staff_accounts.transaction', return_value=nullcontext(self.db)):
            response = self.client.post('/employee/tasks/99/complete', data={'csrf': 'token'})
        self.assertEqual(response.status_code, 404)
        statement = self.db.session.execute.call_args.args[0]
        compiled = statement.compile()
        self.assertIn("staff_tasks.staff_id = :staff_id_1", str(compiled))
        self.assertEqual(compiled.params["staff_id_1"], 7)
        self.assertEqual(compiled.params["task_id_1"], 99)
        self.assertEqual(compiled.params["status_1"], "Open")

    def test_disabled_employee_loses_access(self):
        with patch('account_auth.valid_staff', return_value=False):
            self.assertEqual(self.client.get('/employee').status_code, 302)
