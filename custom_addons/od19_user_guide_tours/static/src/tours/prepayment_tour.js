import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Prepayment Tour
 *
 * Walks the user through the "Prepare Payments" workflow of
 * od19_accounting_prepayment:
 *  1. Accounting ▸ Vendors ▸ Prepare Payments — the OCA `account.billing`
 *     document (renamed from "Billing" to the OD15 wording "Prepare Payments")
 *  2. The "Prepare Payments" smart button that back-links a Vendor Bill,
 *     a Purchase Order or a Payment to the prepayment batch
 */
registry.category("web_tour.tours").add("od19_prepayment_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "account.menu_finance",
            markup(_t("Let's learn about the <b>Prepare Payments</b> workflow."))
        ),

        // --- Prepare Payments register (Vendors) ---
        {
            trigger: navSection("Vendors"),
            content: markup(_t("Open the <b>Vendors</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Prepare Payments"),
            content: markup(_t(
                "Open <b>Prepare Payments</b> — the register that groups several vendor bills " +
                "to pay them together in a single batch."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Prepare Payments"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Each row is a <b>Prepare Payments</b> batch: select the vendor and the due date " +
                "range, then the system collects the outstanding vendor bills; click <b>Validate</b> " +
                "to confirm and <b>Register Payment</b> to pay the whole batch."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },

        // --- Back-link smart button on the source documents ---
        {
            trigger: navSection("Vendors"),
            content: markup(_t("Go back to the <b>Vendors</b> menu to see the vendor bill side.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Bills"),
            content: markup(_t("Open <b>Bills</b>.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Bills"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "When you open a vendor bill, a purchase order or a payment, a " +
                "<b>Prepare Payments</b> smart button shows the number of prepare-payment entries " +
                "linked to that document — click it to view them immediately."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Prepayment tour complete! Group vendor bills → <b>Prepare Payments</b> → " +
                "<b>Validate</b> → <b>Register Payment</b>, then review them from the " +
                "<b>Prepare Payments</b> button on the source document."
            )),
            run: "click",
        },
    ],
});
