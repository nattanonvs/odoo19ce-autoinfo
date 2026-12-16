import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Payment Voucher Tour
 *
 * Walks the user through the payment voucher / receipt workflow of
 * od19_accounting_payment_voucher_reports:
 *  1. Vendors ▸ Payment Vouchers (outbound register)
 *  2. The Prepare → Approve → Override gate on the account.payment form
 *  3. Customers ▸ Prepare Receipt (inbound register)
 *  4. The Accounts Payable Prepare/Approve gate in Settings
 */
registry.category("web_tour.tours").add("od19_payment_voucher_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "account.menu_finance",
            markup(_t("Let's learn about <b>Payment Vouchers and Receipt Vouchers</b> together with the Prepare–Approve steps."))
        ),

        // --- Payment Vouchers register (Vendors) ---
        {
            trigger: navSection("Vendors"),
            content: markup(_t("Open the <b>Vendors</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Payment Vouchers"),
            content: markup(_t("Open the <b>Payment Vouchers</b> register.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Payment Vouchers"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "This register shows payment vouchers in every status: <b>Draft → Prepared → Approved → Paid</b>, " +
                "with the <b>Outstanding</b>, <b>Prepared</b> and <b>Approved</b> filters and a " +
                "<b>Print Register</b> button above the list."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_button_add",
            content: markup(_t("Click <b>New</b> to open a new payment voucher.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_form_statusbar",
            content: markup(_t(
                "The voucher has 3 control buttons: <b>Prepare</b> (the preparer clicks to submit it), " +
                "→ <b>Approve</b> (the approver clicks to confirm) and " +
                "<b>Override</b> (for supervisors when needed)."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        ...stepUtils.discardForm(),

        // --- Payment Receipt register (Customers) ---
        {
            trigger: navSection("Customers"),
            content: markup(_t("Open the <b>Customers</b> menu for the receipt side.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Receipt Vouchers"),
            content: markup(_t("Open the <b>Receipt Vouchers</b> register.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Receipt Vouchers"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "The receipt voucher is a customer collection (inbound) entry; it uses the same " +
                "Prepare–Approve steps and can be printed from the Print menu."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Payment Voucher tour complete! You can turn the control gate on or off in " +
                "<b>Configuration ▸ Settings</b> under " +
                "<b>Accounts Payable – Prepare/Approve Gate</b> " +
                "(it enforces Prepare → Approve before payment and separates the preparer and approver roles)."
            )),
            run: "click",
        },
    ],
});
