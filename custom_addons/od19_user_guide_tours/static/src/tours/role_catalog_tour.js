import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Role Catalog Tour
 *
 * Introduces the OD19 business-role catalog (od19_role_catalog): the ~44
 * predefined ``res.users.role`` records grouped under the "OD19 Roles"
 * privilege and organised into families (Governance/IT, Sales, Purchase,
 * Inventory, Accounting, Service, HR, ISO, Reporting, Support).
 *  1. Open Settings > Users & Companies > User Roles
 *  2. Review the catalog list (name + default flag + user count)
 *  3. Inspect a role's "Groups" tab (the security groups it implies)
 */
registry.category("web_tour.tours").add("od19_role_catalog_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "base.menu_administration",
            markup(_t("Let's look at the <b>Role Catalog</b> that OD19 provides."))
        ),

        // --- Settings > Users & Companies > User Roles ---
        {
            trigger: navSection("Users & Companies"),
            content: markup(_t("Open the <b>Users & Companies</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("User Roles"),
            content: markup(_t("Open <b>User Roles</b> to see the full role catalog.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("User Roles"),

        // --- Role catalog ---
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "This is the <b>OD19 Role Catalog</b> (about 44 roles) grouped by job family: " +
                "<b>Governance/IT, Sales, Purchase, Inventory, Accounting/Finance, After-sales Service, " +
                "HR, ISO/Quality/Risk, Reporting and Support</b>"
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_renderer .o_data_row:first td.o_data_cell[name='name']",
            content: markup(_t(
                "Example roles include <b>System Manager</b>, <b>Salesperson</b>, <b>Warehouse Staff</b>, " +
                "<b>Accountant</b>, <b>HR Officer</b> — open the first role to see its details."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },

        // --- Role form: implied groups ---
        {
            trigger: ".o_field_widget[name='name']",
            content: markup(_t(
                "Each role has a <b>name</b> and an <b>is_default</b> flag — roles marked as default " +
                "(e.g. <b>Standard Employee</b>) are assigned automatically to new users."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='implied_ids']",
            content: markup(_t(
                "The <b>Groups</b> tab shows the security groups this role <b>implies</b> automatically — " +
                "when the role is assigned to a user, those group rights are granted immediately."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        ...stepUtils.discardForm(),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Role Catalog tour complete! Manage all roles under " +
                "Users & Companies → User Roles; each role already has its security groups wired up."
            )),
            run: "click",
        },
    ],
});
