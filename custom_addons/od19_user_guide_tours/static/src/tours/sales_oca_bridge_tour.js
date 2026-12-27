import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Sales OCA Bridge Tour
 *
 * Explains the OCA "Required Now" bridge that
 * od19_sales_oca_bridge_workflow adds on the sale order form:
 *  1. Open the Sales app → Orders → Quotations and open any quotation.
 *  2. Switch to the "Other Info" tab that carries the
 *     "OCA Bridge (Required Now)" separator and its fields:
 *       - delivery_status      (OCA delivery state)
 *       - current_revision_id  (OCA sale order revision)
 *       - main_exception_id / exceptions_summary (OCA sale exception)
 *       - blanket_order_id     (OCA blanket order)
 *  3. Point out that approval thresholds are configured per company in
 *     Settings → Companies.
 */
registry.category("web_tour.tours").add("od19_sales_oca_bridge_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "sale.sale_menu_root",
            markup(_t("Let's learn about the <b>OCA bridge</b> added on the sale order."))
        ),

        // --- Sales → Orders → Quotations ---
        {
            trigger: navSection("Orders"),
            content: markup(_t("Open the <b>Orders</b> menu in the Sales app.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Quotations"),
            content: markup(_t("Select <b>Quotations</b> to open the quotation list.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Quotations"),
        {
            trigger: ".o_list_renderer .o_data_row:first .o_data_cell:first",
            content: markup(_t("Open any quotation.")),
            tooltipPosition: "bottom",
            run: "click",
        },

        // --- OCA Bridge (Required Now) on the "Other Info" tab ---
        {
            trigger: ".o_notebook .nav-link:contains('Other Info')",
            content: markup(_t(
                "The OCA bridge fields are on the <b>Other Info</b> tab; open it to see the linked information."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='delivery_status']",
            content: markup(_t(
                "In the <b>OCA Bridge (Required Now)</b> group, the <b>Delivery Status</b> field shows the " +
                "delivery state brought in from the OCA delivery-state feature."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='current_revision_id']",
            content: markup(_t(
                "<b>Current Revision</b> shows the current revision of the sale order (from OCA sale order revision)."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='main_exception_id']",
            content: markup(_t(
                "<b>Main Exception</b> shows the main exception detected by the system on the sale order " +
                "(from OCA sale exception)."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='exceptions_summary']",
            content: markup(_t(
                "<b>Exceptions Summary</b> summarizes all the exceptions that may block the sale order confirmation."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='blanket_order_id']",
            content: markup(_t(
                "<b>Blanket Order</b> refers to the blanket purchase order/contract this sale order is " +
                "linked to (from OCA blanket order)."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_form_statusbar",
            content: markup(_t(
                "<b>Approval</b> section: approval thresholds are configured <b>per company</b> in " +
                "Settings → Companies (<b>Sale Order Manager Approval Threshold</b> and " +
                "<b>Sale Order Director Approval Threshold</b>); a sale order that reaches the threshold " +
                "enters the <b>Waiting Approval</b> state before it can be confirmed."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        ...stepUtils.discardForm(),

        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "OCA Bridge tour complete! The sale order carries fields linked to the delivery status, " +
                "revision, exceptions and blanket order; the approval thresholds are configured in " +
                "Settings → Companies."
            )),
            run: "click",
        },
    ],
});
