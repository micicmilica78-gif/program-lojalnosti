"""Protect the template tree and the order of shared front-end dependencies."""

import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from app import app
from tests.support import spaces
from tests import support as workspace


class PageAssets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = []

    def handle_starttag(self, tag, attrs):
        attribute = {"script": "src", "link": "href", "img": "src"}.get(tag)
        if attribute:
            path = urlsplit(dict(attrs).get(attribute) or "").path
            if path.startswith("/static/"):
                self.paths.append(path.removeprefix("/static/"))


class StructureTests(unittest.TestCase):
    def setUp(self):
        workspace.setup(self)

    def test_active_templates_compile(self):
        for name in app.jinja_env.list_templates(extensions=["html"]):
            with self.subTest(template=name):
                app.jinja_env.get_template(name)

    def test_page_dependencies(self):
        client = app.test_client()
        workspace.sign_in(client)
        self.addCleanup(client.get, "/logout")
        root = Path(app.static_folder)
        for rule in app.url_map.iter_rules():
            if (
                rule.arguments
                or "GET" not in rule.methods
                or rule.rule in ("/logout", "/account", "/manage")
            ):
                continue
            with self.subTest(page=rule.rule), client.get(rule.rule) as response:
                if rule.rule.startswith("/module/") and not rule.endpoint.startswith(
                    "legacy_"
                ):
                    self.assertEqual(response.status_code, 200)
                if response.mimetype != "text/html" or response.status_code != 200:
                    continue
                assets = PageAssets()
                assets.feed(response.get_data(as_text=True))
                paths = assets.paths
                for path in paths:
                    self.assertTrue((root / path).is_file(), path)
                    if path.endswith((".js", ".css")):
                        self.assertEqual(paths.count(path), 1, path)
                for dependency, consumer in (
                    ("css/core/layout.css", "css/core/sidebar_theme.css"),
                    ("css/core/sidebar_theme.css", "css/core/round_buttons.css"),
                    ("js/core/sidebar.js", "js/core/modal_scroll_lock.js"),
                    ("js/core/glass_select.js", "js/core/field_feedback.js"),
                    ("js/core/utils.js", "js/settings/integrations.js"),
                    ("js/core/utils.js", "js/payments/payments_shared.js"),
                ):
                    if consumer in paths:
                        self.assertIn(dependency, paths)
                        self.assertLess(paths.index(dependency), paths.index(consumer))

    def test_demo_workspaces_are_isolated_and_discarded_on_logout(self):
        first, second = app.test_client(), app.test_client()

        def sign_in(client):
            workspace.sign_in(client)
            with client.session_transaction() as session:
                return session["workspace"]

        self.addCleanup(first.get, "/logout")
        self.addCleanup(second.get, "/logout")
        first_key, second_key = sign_in(first), sign_in(second)
        self.assertNotEqual(first_key, second_key)
        first_member = spaces[first_key].members["LM-042"]
        second_member = spaces[second_key].members["LM-042"]
        original = second_member["welcome"]
        first_member["welcome"] = not original
        self.assertEqual(second_member["welcome"], original)
        first.get("/logout")
        self.assertNotIn(first_key, spaces)
        self.assertIn(second_key, spaces)
        fresh_key = sign_in(first)
        self.assertEqual(spaces[fresh_key].members["LM-042"]["welcome"], original)
