# -*- coding: utf-8 -*-
import os

from odoo import http
from odoo.http import request

_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

GUIDE_FILE = os.path.join(_BASE, 'static', 'src', 'guide', 'index.html')
SCREENBOOK_DIR = os.path.join(_BASE, 'static', 'src', 'screenbook')

_CTYPES = {
    '.html': 'text/html; charset=utf-8',
    '.css': 'text/css; charset=utf-8',
    '.js': 'text/javascript; charset=utf-8',
    '.svg': 'image/svg+xml',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.gif': 'image/gif',
}


class Od19UserGuideManual(http.Controller):
    """Serve the assembled handbook + the process screenbook to internal users."""

    @http.route('/od19/guide', type='http', auth='user', website=False, sitemap=False)
    def guide(self, **kw):
        if not os.path.exists(GUIDE_FILE):
            return request.not_found()
        with open(GUIDE_FILE, 'rb') as fh:
            content = fh.read()
        return request.make_response(
            content,
            headers=[('Content-Type', 'text/html; charset=utf-8')],
        )

    @http.route('/od19/screenbook', type='http', auth='user', website=False, sitemap=False)
    def screenbook_root(self, **kw):
        # Send the browser to the index so that its relative links resolve
        # under /od19/screenbook/<file> instead of /od19/<file>.
        return request.redirect('/od19/screenbook/index.html')

    @http.route(
        '/od19/screenbook/<string:filename>',
        type='http', auth='user', website=False, sitemap=False,
    )
    def screenbook_file(self, filename, **kw):
        # Only a flat file name inside the screenbook folder is served,
        # which also blocks any path traversal attempt (../, ..\).
        safe = os.path.basename(filename)
        if not safe or safe != filename:
            return request.not_found()
        path = os.path.join(SCREENBOOK_DIR, safe)
        if not os.path.isfile(path):
            return request.not_found()
        ext = os.path.splitext(safe)[1].lower()
        with open(path, 'rb') as fh:
            content = fh.read()
        return request.make_response(
            content,
            headers=[('Content-Type', _CTYPES.get(ext, 'application/octet-stream'))],
        )
