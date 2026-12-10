import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Delivery Instruction Tour
 *
 * Explains the delivery instruction added by od19_delivery_instruction:
 * Sales issues an instruction to tell the inventory team what, how much and
 * when to deliver, based on a confirmed sales order, then links the delivery
 * transfers (stock.picking) and the billing requests (od19.billing.request):
 *  1. Open Sales > Orders > Delivery Instructions
 *  2. The instructions are grouped by status (Draft → Submitted → Received →
 *     In Progress → Completed, plus On Hold / Cancelled)
 *  3. Raise a new instruction: pick the confirmed Sales Order, set the
 *     requested delivery date and the assigned admin
 *  4. On the Lines tab set the Instructed Qty and the Billing Intent per line
 *  5. Header buttons: Submit / Receive / Start Delivery / Apply to Transfers /
 *     Mark Completed / Create Billing Request
 *
 * Fields and buttons come from views/delivery_instruction_views.xml and
 * views/sale_order_views.xml (inheriting sale.view_order_form).
 */
registry.category("web_tour.tours").add("od19_delivery_instruction_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "sale.sale_menu_root",
            markup(_t(
                "Let's explore the <b>Delivery Instruction</b> — how Sales tells the " +
                "inventory team <b>what, how much and when</b> to deliver."
            ))
        ),

        {
            trigger: navSection("Orders"),
            content: markup(_t("Open the <b>Orders</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Delivery Instructions"),
            content: markup(_t(
                "Open <b>Delivery Instructions</b>. Each record links a confirmed sales order " +
                "to the goods to deliver and the billing intent."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("All Instructions"),
        {
            trigger: ".o_kanban_view, .o_list_renderer",
            content: markup(_t(
                "The instructions are grouped by <b>status</b> — from <b>Draft</b> through " +
                "<b>Submitted</b> / <b>Received</b> / <b>In Progress</b> to <b>Completed</b> " +
                "(plus <b>On Hold</b> and <b>Cancelled</b>)."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o-kanban-button-new, .o_list_button_add",
            content: markup(_t("Click <b>New</b> to raise a delivery instruction.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='sale_order_id']",
            content: markup(_t(
                "<b>Sales Order</b> — the confirmed source order (state <b>Sales Order</b> or " +
                "<b>Done</b>). Its lines decide what can be instructed; it can no longer be " +
                "changed once the instruction leaves Draft."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='requested_delivery_date']",
            content: markup(_t(
                "<b>Requested Delivery Date</b> — when the goods must go out " +
                "(required as soon as the instruction leaves Draft)."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='assigned_admin_id']",
            content: markup(_t(
                "<b>Assigned Admin</b> — the inventory user responsible for fulfilling " +
                "the instruction."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: `a.nav-link:contains('${_t("Lines")}')`,
            content: markup(_t(
                "On the <b>Lines</b> tab set the <b>Instructed Qty</b> and the " +
                "<b>Billing Intent</b> (bill on delivered / on complete / now / hold) per product line."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='line_ids']",
            content: markup(_t(
                "Use the header buttons to run the flow: <b>Submit</b> → <b>Receive</b> → " +
                "<b>Start Delivery</b> → <b>Apply to Transfers</b> → <b>Mark Completed</b>, then " +
                "<b>Create Billing Request</b> to hand the delivery over to accounting."
            )),
            tooltipPosition: "bottom",
        },
        ...stepUtils.discardForm(),
        {
            trigger: ".o_kanban_view, .o_list_renderer",
            content: markup(_t(
                "Delivery Instruction tour complete! Sales raises the instruction from a confirmed " +
                "sales order, the inventory team executes the transfers, and billing requests follow " +
                "the chosen billing intent."
            )),
            run: "click",
        },
    ],
});
