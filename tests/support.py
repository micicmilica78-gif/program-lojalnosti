"""Inject test-only program fixtures and isolate clients without contacting MariaDB."""

from threading import RLock
from contextlib import nullcontext
from secrets import token_urlsafe
from flask import session, request, g, abort
from app import app
from workspace import OLD_LINKS as OLD_LINKS
from tests.fixtures.demo_fixtures import create_demo as factory
from unittest.mock import MagicMock, patch

spaces = {}
lock = RLock()


def authorize():
    if request.endpoint == "static":
        return
    if request.endpoint == "logout":
        spaces.pop(session.get("workspace"), None)
    elif request.endpoint == "qr_image" and not session.get("username"):
        abort(403)


def get_program():
    lock.acquire()
    g.test_lock = lock
    key = session["workspace"]
    g.test_commit = lambda d: spaces.update({key: d})
    d = spaces[key]
    d.tick()
    return d


def unlock(error):
    if "test_lock" in g:
        g.pop("test_lock").release()


def setup(case):
    staff_db = MagicMock()
    staff_db.cursor.fetchone.return_value = {'present': 1}
    staff_db.cursor.fetchall.return_value = []
    staff_patch = patch('staff_accounts.transaction', return_value=nullcontext(staff_db))
    staff_patch.start()
    case.addCleanup(staff_patch.stop)
    staff_schema = patch('staff_accounts.table_exists', side_effect=lambda db, table: table != 'staff_accounts')
    staff_schema.start()
    case.addCleanup(staff_schema.stop)
    patcher = patch.dict(
        app.config, TESTING=True, TEST_AUTH=authorize, TEST_PROGRAM=get_program
    )
    patcher.start()
    app.teardown_request_funcs.setdefault(None, []).append(unlock)
    case.addCleanup(app.teardown_request_funcs[None].remove, unlock)
    case.addCleanup(patcher.stop)
    case.addCleanup(spaces.clear)


def sign_in(client):
    key = token_urlsafe()
    spaces[key] = factory()
    with client.session_transaction() as s:
        s.update(username="demo", role="admin", identity_id=1, workspace=key)
    return key
