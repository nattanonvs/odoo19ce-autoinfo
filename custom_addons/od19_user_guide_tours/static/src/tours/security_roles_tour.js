import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Security Roles Tour
 *
 * Walks the user through the central role / department-scope model managed by
 * od19_security_roles (Layer-1 security groups + the res.users "Role"):
 *  1. Open Settings > Users & Companies > Users
 *  2. Review the role and department columns
 *  3. Inspect a user's Access Rights: Role, department scope and OD19 Roles
 */
registry.category("web_tour.tours").add("od19_security_roles_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "base.menu_administration",
            markup(_t("Let's review <b>user roles and department scope</b>."))
        ),
        {
            trigger: navSection("Users & Companies"),
            content: markup(_t("Open the <b>Users & Companies</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Users"),
            content: markup(_t("Open <b>Users</b> to see all users.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Users"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "The user list shows the <b>Role</b> and the <b>Department</b> column, " +
                "mirrored automatically from the employee's department."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_list_renderer .o_data_row:first td.o_data_cell[name='name']",
            content: markup(_t("Open the first user to see their access details.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: "a.nav-link:contains('Access Rights')",
            content: markup(_t("Open the <b>Access Rights</b> tab that gathers roles and security groups.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='role']",
            content: markup(_t(
                "<b>Role</b> is the central OD19 role (e.g. Accounting/Sales Manager); " +
                "each role automatically implies the required security groups."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='od19_department_id']",
            content: markup(_t(
                "<b>Department</b> defines the data visibility scope (read-only), " +
                "together with the central <b>OD19 Department Scope / All Departments</b> group."
            )),
            tooltipPosition: "bottom",
        },
        ...stepUtils.discardForm(),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Security roles tour complete! Manage roles under Role and set the " +
                "department scope under Access Rights → OD19 Roles."
            )),
            run: "click",
        },
    ],
});
