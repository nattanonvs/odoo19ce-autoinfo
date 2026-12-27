import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Payment Fee Tour
 *
 * Walks the user through the payment fee / bank charges feature of
 * od19_accounting_payment_fee:
 *  1. Vendors ▸ Payments — create a payment
 *  2. Record the bank fee (`fee_amount`) and its expense account (`fee_account_id`)
 *  3. The fee is split out of the principal amount automatically
 */
registry.category("web_tour.tours").add("od19_payment_fee_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "account.menu_finance",
            markup(_t("Let's learn how to record the <b>Payment Fee</b>."))
        ),

        // --- Open a vendor payment ---
        {
            trigger: navSection("Vendors"),
            content: markup(_t("Open the <b>Vendors</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            // od19_accounting_payment_voucher_reports renames the core
            // Vendors ▸ Payments menu to "All Payments".
            trigger: navItem("All Payments"),
            content: markup(_t("Open <b>All Payments</b>.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Vendor Payments"),
        {
            trigger: ".o_list_button_add",
            content: markup(_t("Click <b>New</b> to create a payment.")),
            tooltipPosition: "bottom",
            run: "click",
        },

        // --- Amount + fee ---
        {
            trigger: ".o_field_widget[name='amount'] input",
            content: markup(_t("Enter the <b>Amount</b> to pay.")),
            run: "edit 10000",
        },
        {
            trigger: ".o_field_widget[name='fee_amount'] input",
            content: markup(_t(
                "The <b>Payment Fee</b> field records the bank charge " +
                "or the difference deducted from the payment amount."
            )),
            run: "edit 100",
        },
        {
            trigger: ".o_field_widget[name='fee_account_id'] input",
            content: markup(_t(
                "After entering the fee, select the <b>Fee Account</b> — " +
                "an expense-type account — and the fee lines are created automatically."
            )),
            run: "click",
        },
        {
            trigger: ".o-autocomplete--dropdown-menu a.dropdown-item:not(.o_loading)",
            content: markup(_t("Select the expense account for the fee.")),
            run: "click",
        },
        ...stepUtils.discardForm(),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Payment Fee tour complete! Set the payment amount → enter the <b>Fee</b> → " +
                "select the <b>Fee Account</b>, and the fee is split out of the principal " +
                "amount automatically."
            )),
            run: "click",
        },
    ],
});
