import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Operational Closure Tour
 *
 * Walks the user through the operational closure gating added by
 * od19_accounting_operational_closure:
 *  1. Accounting ▸ Accounting Entries ▸ Journal Entries — the closure fields carried
 *     on every account.move
 *  2. The same closure state exposed on Sales Orders and Purchase Orders
 *     (incl. the "Accept Service" button on PO service lines)
 */
registry.category("web_tour.tours").add("od19_operational_closure_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "account.menu_finance",
            markup(_t("Let's learn about <b>Operational Closure</b>."))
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
                "Every accounting document carries the operational closure state, " +
                "so you can tell whether it is fully closed."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_button_add",
            content: markup(_t("Click <b>New</b> to see the accounting document layout.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_form_view",
            content: markup(_t(
                "The document header has three control fields: <b>od19_operational_flow</b> " +
                "(operational flow), <b>od19_operational_closure_state</b> (closure state) and " +
                "<b>od19_source_document</b> (source document)."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_form_view",
            content: markup(_t(
                "The same closure state also appears on the <b>Sales Order</b> " +
                "(od19_invoice_closure_state) and <b>Purchase Order</b> " +
                "(od19_vendor_bill_closure_state), with the <b>Accept Service</b> " +
                "button on the purchase order service lines."
            )),
            run: "click",
        },
        ...stepUtils.discardForm(),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Operational Closure tour complete! Use the closure state to confirm that " +
                "sales, purchase and accounting documents are fully closed — invoicing, " +
                "service acceptance and accrual — before closing the accounting period."
            )),
            run: "click",
        },
    ],
});
