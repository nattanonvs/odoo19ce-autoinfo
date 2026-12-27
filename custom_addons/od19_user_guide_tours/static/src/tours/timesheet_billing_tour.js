import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Timesheet Billing Tour
 *
 * Walks the user through billing delivered time into an invoice
 * (od19_project_timesheet_billing):
 *  1. Open the "Invoice Timesheets" wizard from the Sales app
 *     (Sales → section "To Invoice" → "Invoice Timesheets",
 *     xmlid menu_od19_timesheet_invoice_wizard) and review it.
 *  2. Narrate the "Unbilled Timesheets" stat button added on the project form
 *     (action_od19_view_unbilled_timesheets), shown only when the project has
 *     billable, not-yet-invoiced timesheets — hence the isActive guard.
 *
 * The sale order form also exposes the matching "Unbilled Timesheets" stat
 * button plus an "Invoice Timesheets" button
 * (action_od19_open_timesheet_invoice_wizard).
 */
registry.category("web_tour.tours").add("od19_timesheet_billing_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "sale.sale_menu_root",
            markup(_t("Let's learn to <b>bill Timesheets</b>."))
        ),

        // --- Sales → To Invoice → Invoice Timesheets wizard ---
        {
            trigger: navSection("To Invoice"),
            content: markup(_t("Open the <b>To Invoice</b> menu in the Sales app.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Invoice Timesheets"),
            content: markup(_t(
                "Open <b>Invoice Timesheets</b> to bill Timesheets that have not been invoiced yet."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".modal .o_field_widget[name='sale_order_ids']",
            content: markup(_t(
                "This is the <b>Invoice Timesheets</b> wizard — select the confirmed <b>Sales Orders</b> to bill; " +
                "only Timesheets linked to sales lines billed &quot;on timesheets&quot; and not yet invoiced " +
                "are pulled in."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".modal .o_field_widget[name='date_start']",
            content: markup(_t(
                "Set the <b>Start Date</b> to restrict to Timesheets in the desired period (leave empty = all)."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".modal .o_field_widget[name='date_end']",
            content: markup(_t("Set the <b>End Date</b> to cover the full date range to bill.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".modal button[name='action_create_invoices']",
            content: markup(_t(
                "Click <b>Create Invoices</b> to generate invoices from the selected Timesheets automatically " +
                "(or click <b>Cancel</b> to close without doing anything)."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".modal-footer .btn-secondary",
            content: markup(_t("Close the wizard with the <b>Cancel</b> button.")),
            tooltipPosition: "bottom",
            run: "click",
        },

        // --- Project form: "Unbilled Timesheets" stat button ---
        ...stepUtils.goToAppSteps(
            "project.menu_main_pm",
            markup(_t("Next, let's look at the <b>stat button</b> on the project form."))
        ),
        {
            trigger: navSection("Projects"),
            content: markup(_t("Open the <b>Projects</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Projects"),
        {
            trigger: ".o_switch_view.o_list",
            content: markup(_t("Switch to the <b>List</b> view and open the desired project.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_renderer .o_data_row:first td.o_data_cell[name='name']",
            content: markup(_t("Open the first project.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            isActive: ["button[name='action_od19_view_unbilled_timesheets']"],
            trigger: "button[name='action_od19_view_unbilled_timesheets']",
            content: markup(_t(
                "The <b>Unbilled Timesheets</b> stat button on the project form appears when there are " +
                "Timesheets not yet billed; click it to view them (and on a confirmed <b>Sale Order</b>, " +
                "an <b>Unbilled Timesheets</b> button sits next to <b>Invoice Timesheets</b> to open the " +
                "wizard in one page)."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        ...stepUtils.discardForm(),

        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Timesheet billing tour complete! Use <b>To Invoice → Invoice Timesheets</b> to turn Timesheets " +
                "into an invoice, or check the unbilled count from the <b>Unbilled Timesheets</b> stat button."
            )),
            run: "click",
        },
    ],
});
