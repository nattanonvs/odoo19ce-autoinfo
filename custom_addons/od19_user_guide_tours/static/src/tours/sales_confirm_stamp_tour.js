import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Sales Confirm Stamp Tour
 *
 * Walks the user through the red <b>CONFIRMED</b> stamp of od19_sales_confirm_stamp:
 *  1. Open a sale order and its <b>Stamp</b> page
 *  2. Stamp Date (the switch that drives the stamp) and Stamp Code
 *  3. The printed "Quotation / Order (with Stamp)" report that paints the box
 *
 * The stamp is rendered only when the order is confirmed AND Stamp Date is
 * filled in (report_saleorder_stamp.xml).
 */
registry.category("web_tour.tours").add("od19_sales_confirm_stamp_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "sale.sale_menu_root",
            markup(_t("Let's learn about the <b>CONFIRMED</b> stamp on quotations."))
        ),

        {
            trigger: navSection("Orders"),
            content: markup(_t("Open the <b>Orders</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Quotations"),
            content: markup(_t("Open <b>Quotations</b>.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Quotations"),
        {
            trigger: ".o_list_renderer .o_data_row:first .o_data_cell:first",
            content: markup(_t("Click to open a quotation.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_notebook .nav-link:contains('Stamp')",
            content: markup(_t(
                "Open the <b>Stamp</b> tab at the bottom of the form. The <b>Confirmed Stamp</b> " +
                "group holds the data used to print the stamp."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='stamp_date']",
            content: markup(_t(
                "<b>Stamp Date</b> is the on/off switch for the stamp — if the date is empty, the " +
                "<b>CONFIRMED</b> stamp is not shown on the printed document."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='stamp_code']",
            content: markup(_t(
                "<b>Stamp Code</b> is the code shown in the CODE field of the stamp (e.g. the project code). " +
                "<b>DELIVERY ON</b> uses the Commitment Date, <b>JOB</b> uses the Project Job number, " +
                "and <b>SIGN</b> uses the user who confirmed the order."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_control_panel .o_cp_action_menus",
            content: markup(_t(
                "Once the order is <b>confirmed</b> and Stamp Date is filled in, use the <b>Print</b> menu " +
                "and pick <b>Quotation / Order (with Stamp)</b> to print a quotation bearing the red " +
                "<b>CONFIRMED</b> stamp."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },

        ...stepUtils.discardForm(),

        {
            trigger: ".o_list_renderer, .o_kanban_view, .o_form_view",
            content: markup(_t(
                "Confirm Stamp tour complete! Fill in <b>Stamp Date</b> and <b>Stamp Code</b> on the " +
                "Stamp tab, then print with <b>Quotation / Order (with Stamp)</b> to get the CONFIRMED stamp."
            )),
            run: "click",
        },
    ],
});
