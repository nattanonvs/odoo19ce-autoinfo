# Part of Auto-Info Corporate Website. See LICENSE file for full copyright.
"""Defence-in-depth HTTP security headers for the public website.

Odoo core already sets ``X-Content-Type-Options: nosniff`` (and a
``default-src 'none'`` CSP for served images) from ``root.set_csp``.  This
override adds the remaining hardening headers that a public corporate site
wants — HSTS, clickjacking protection and a privacy-preserving referrer
policy — without touching any Odoo core file.

Headers are applied with ``setdefault`` so core (or another module) always
wins, and every value is idempotent: applying them repeatedly is safe.
"""

from odoo import models
from odoo.http import request

# Backend / API prefixes that must keep their permissive feature policy
# (the web client needs webcam, USB and other browser APIs).
_OD19_BACKEND_PREFIXES = (
    "/web",
    "/odoo",
    "/jsonrpc",
    "/longpolling",
    "/bus",
)


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    @classmethod
    def _post_dispatch(cls, response):
        super()._post_dispatch(response)
        headers = getattr(response, "headers", None)
        if headers is None:
            return

        # Clickjacking: block other origins from framing our pages.  The
        # legacy header covers older agents, ``frame-ancestors`` the CSP-aware
        # ones; ``setdefault`` keeps any CSP core already produced for images.
        headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        headers.setdefault("Content-Security-Policy", "frame-ancestors 'self'")

        # Force HTTPS for a year once a browser has seen the site over TLS.
        headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains",
        )

        # Do not leak full URLs (and query strings) to third-party origins.
        headers.setdefault(
            "Referrer-Policy", "strict-origin-when-cross-origin",
        )

        # Deny device capabilities the public brochure pages never use.  The
        # backend keeps the default policy so rich-client features still work.
        path = request.httprequest.path if request else ""
        if not (path or "").startswith(_OD19_BACKEND_PREFIXES):
            headers.setdefault(
                "Permissions-Policy",
                "camera=(), microphone=(), usb=()",
            )
