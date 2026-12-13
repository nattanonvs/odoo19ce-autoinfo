# -*- coding: utf-8 -*-
{
    'name': 'User Guide Manual (Full Handbook)',
    'version': '19.0.1.2.0',
    'category': 'Tools/User Guide',
    'summary': 'Full Odoo 19 handbook + process Screenbook served inside the system',
    'description': """
OD19 User Guide Manual
======================
Serves the AutoInfo Odoo 19 documentation inside the system under the
*User Guide* menu, alongside the interactive tours:

1) Full handbook — the complete handbook (all business domains, 19 parts,
   147 modules) as a single searchable HTML page, exposed to any internal
   user through the ``/od19/guide`` route. It is built offline from the
   modular sources under ``docs/od19_user_guide/`` (shell_head.html +
   parts/*.html + shell_foot.html) so each part can be edited independently
   and re-assembled with ``build.ps1``; the assembled file is copied to
   ``static/src/guide/index.html``.

2) Process Screenbook — a numbered, click-through walkthrough of every
   process in the system (18 process parts plus a system-setup section),
   with annotated screenshots and a "special cases & exceptions" box for
   each process. The static pages under ``static/src/screenbook/`` are
   served through the ``/od19/screenbook`` route (index at
   ``/od19/screenbook/index.html``).

Both are exposed to any internal user through authenticated routes and shown
under the existing *User Guide* menu.
    """,
    'depends': [
        'web',
        'od19_user_guide_tours',
    ],
    'data': [
        'views/guide_menus.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
    'author': 'OD19',
    'icon': '/od19_user_guide_manual/static/description/icon.svg',
}
