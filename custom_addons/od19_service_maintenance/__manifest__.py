{
    "name": "Service Maintenance (Helpdesk to Maintenance)",
    "version": "19.0.1.1.0",
    "summary": "Integrated Helpdesk -> Maintenance service workflow "
    "(site/equipment context, diagnosis, root cause, testing, parts, service history)",
    "category": "After-Sales",
    "author": "Custom",
    "license": "LGPL-3",
    "depends": [
        "helpdesk_mgmt",
        "od19_service_site",
        "od19_service_equipment",
        "od19_security_roles",
        "maintenance",
        "stock",
        "mail",
    ],
    "data": [
        "security/od19_service_maintenance_security.xml",
        "security/od19_service_department_rule.xml",
        "security/ir.model.access.csv",
        "views/helpdesk_ticket_views.xml",
        "views/maintenance_request_views.xml",
        "views/maintenance_equipment_views.xml",
        "views/service_maintenance_menus.xml",
    ],
    "installable": True,
    "application": False,
}
