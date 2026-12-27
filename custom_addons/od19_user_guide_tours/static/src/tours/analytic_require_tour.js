import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Analytic Requirement Tour
 *
 * Walks the user through the analytic account requirement of
 * od19_accounting_analytic_require:
 *  1. Accounting ▸ Accounting Entries ▸ Journal Entries — Post is blocked when a
 *     configured account is missing its analytic account
 *  2. The info banner shown on the entry form
 *  3. Where to configure the required accounts / journals on the company
 */
registry.category("web_tour.tours").add("od19_analytic_require_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "account.menu_finance",
            markup(_t("Let's learn about <b>requiring an Analytic Account</b>."))
        ),

        // --- Journal Entries ---
        {
            trigger: navSection("Accounting Entries"),
            content: markup(_t("Open the <b>Accounting Entries</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Journal Entries"),
            content: markup(_t("Open <b>Journal Entries</b>.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Journal Entries"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "All journal entries are listed here — when you click <b>Post</b>, the " +
                "system checks that every configured account has its <b>Analytic Account</b>; " +
                "if any is missing, posting is blocked."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_button_add",
            content: markup(_t("Click <b>New</b> to see the warning on the document.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_form_view",
            content: markup(_t(
                "When the journal is not configured to require an analytic account, a warning " +
                "banner shows “Note: Analytic account may be required for some accounts in this " +
                "entry.” to remind the accountant to check before clicking Post."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        ...stepUtils.discardForm(),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Configure it under <b>Settings ▸ Users &amp; Companies ▸ Companies</b>, " +
                "on the <b>Accounting</b> tab, in the <b>Analytic Requirement</b> group — " +
                "select the <b>accounts that require an analytic account</b> " +
                "(od19_analytic_required_account_ids) and the <b>journals that enforce it</b> " +
                "(od19_analytic_require_journal_ids)."
            )),
            run: "click",
        },
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Analytic Requirement tour complete! Configure the accounts and journals " +
                "that require an analytic account, and the system blocks any missed posting " +
                "automatically."
            )),
            run: "click",
        },
    ],
});
