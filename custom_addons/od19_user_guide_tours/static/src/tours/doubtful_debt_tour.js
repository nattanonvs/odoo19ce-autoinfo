import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Doubtful Debt Tour
 *
 * Walks the user through the doubtful-debt module:
 *  1. Accounting > Customers > Doubtful Debt
 *  2. Provision and write-off documents
 *  3. Configuration > Aging Buckets
 */
registry.category("web_tour.tours").add("od19_doubtful_debt_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "account.menu_finance",
            markup(_t("Let's review <b>Doubtful Debt</b>."))
        ),
        {
            trigger: navSection("Customers"),
            content: markup(_t("Open the <b>Customers</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: `.dropdown-menu .dropdown-header:text('${_t("Doubtful Debt")}')`,
            content: markup(_t("Open the <b>Doubtful Debt</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },

        // --- Provisions ---
        {
            trigger: navItem("Provision for Doubtful Debt"),
            content: markup(_t("Open <b>Provision for Doubtful Debt</b>.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Provision for Doubtful Debt"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Each provision groups the open receivables by aging bucket and computes " +
                "the allowance to book."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_button_add",
            content: markup(_t("Click <b>New</b> to create a provision.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_form_view",
            content: markup(_t(
                "Set the <b>date</b>, the <b>journal</b> and the provision lines. " +
                "Use <b>Compute</b> to fill the aging buckets automatically."
            )),
            run: "click",
        },
        {
            trigger: ".o_form_statusbar",
            content: markup(_t(
                "Workflow: <b>Compute</b> → <b>Post</b>. Posting creates the allowance " +
                "journal entry; the <b>Journal Entry</b> button opens it."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_notebook .nav-link:text('Provision Lines')",
            content: markup(_t(
                "The <b>Provision Lines</b> tab lists the customers, the open balance and " +
                "the computed provision amount."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        ...stepUtils.discardForm(),

        // --- Write-offs ---
        {
            trigger: navSection("Customers"),
            content: markup(_t("Reopen the <b>Customers</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: `.dropdown-menu .dropdown-header:text('${_t("Doubtful Debt")}')`,
            content: markup(_t("Open <b>Doubtful Debt</b> again.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Bad Debt Write-off"),
            content: markup(_t("Open <b>Bad Debt Write-off</b>.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Bad Debt Write-off"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Write-offs follow <b>Draft → Approved → Write Off</b>: only an accounting " +
                "manager can approve, and posting creates the expense entry."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },

        // --- Aging buckets (Configuration) ---
        {
            trigger: navSection("Configuration"),
            content: markup(_t("Open the <b>Configuration</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Aging Buckets"),
            content: markup(_t(
                "Open <b>Aging Buckets</b> to define the aging ranges and " +
                "the provision rate applied to each bucket."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Aging Buckets"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Doubtful Debt tour complete! Tune the aging buckets once and every " +
                "provision is computed consistently."
            )),
            run: "click",
        },
    ],
});
