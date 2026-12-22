"""The ``od19_portal_home`` preference routes a user's login to the portal."""

from odoo import Command
from odoo.tests import HttpCase, TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPortalHomePreference(TransactionCase):
    def _create_user(self, login, **extra):
        return self.env["res.users"].create(
            {
                "name": login,
                "login": login,
                "group_ids": [Command.link(self.env.ref("base.group_user").id)],
                **extra,
            }
        )

    def test_default_is_backend(self):
        """New users keep landing on the backend."""
        self.assertFalse(self._create_user("od19_plain_user").od19_portal_home)

    def test_preference_can_be_enabled(self):
        user = self._create_user("od19_portal_user", od19_portal_home=True)
        self.assertTrue(user.od19_portal_home)


@tagged("post_install", "-at_install")
class TestPortalHomeRedirect(HttpCase):
    def _employee(self, login, **extra):
        return self.env["res.users"].create(
            {
                "name": login,
                "login": login,
                "password": login,
                "group_ids": [Command.link(self.env.ref("base.group_user").id)],
                **extra,
            }
        )

    def _login_redirect_path(self, login):
        """Log in as ``login`` and read the post-login destination path.

        ``/web/become`` bounces back through the same ``_login_redirect`` hook
        used after a real login, but as a plain ``auth='user'`` GET, so the
        test does not have to replay the login form and its CSRF token.
        """
        self.authenticate(login, login)
        response = self.url_open("/web/become", allow_redirects=False)
        self.assertIn(response.status_code, (302, 303))
        return self.parse_http_location(response.headers["Location"]).path

    def test_flagged_employee_lands_on_portal(self):
        self._employee("od19_portal_home_user", od19_portal_home=True)
        self.assertEqual(
            self._login_redirect_path("od19_portal_home_user"),
            "/employee-portal",
        )

    def test_regular_employee_lands_on_backend(self):
        self._employee("od19_regular_user")
        self.assertEqual(self._login_redirect_path("od19_regular_user"), "/odoo")
