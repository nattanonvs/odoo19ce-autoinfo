import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Sale Jasper (J-Report OD15) Tour
 *
 * Walks the user through the legacy JasperReports of od19_sale_jasper, ported
 * from Odoo 15. They are all bound to sale.order with
 * `binding_type = "report"`, so they are reached the standard way: open a
 * (quotation / sale order) record and use its <b>Print</b> menu:
 *  1. (J-Report OD15) Sale Order Form    - Sale Order
 *  2. the Sales Reports wizard           - e.g. (J-Report OD15) Sale Order Values Report
 *
 * Each wizard opens with target="new" (a dialog), so the tour waits for
 * `.o_dialog .modal-title` instead of using waitForAction().
 */
registry.category("web_tour.tours").add("od19_sale_jasper_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "sale.sale_menu_root",
            markup(_t("Let's start printing sales documents with the <b>(J-Report OD15)</b> report suite."))
        ),

        // --- Open a sale order ---
        {
            trigger: navSection("Orders"),
            content: markup(_t("Open the <b>Orders</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Quotations"),
            content: markup(_t("Open <b>Quotations</b> to view a quotation.")),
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
            trigger: ".o_form_view .o_form_statusbar",
            content: markup(_t(
                "Every sales document has a <b>Print</b> menu (printer icon) in the control panel — " +
                "use it to print the reports ported from Odoo 15 JasperReports."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },

        // --- (J-Report OD15) Sale Order Form ---
        {
            trigger: ".o_cp_action_menus .o_dropdown_title:text('Print')",
            content: markup(_t("Open the <b>Print</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".dropdown-menu .dropdown-item:text('(J-Report OD15) Sale Order Form')",
            content: markup(_t("Select <b>(J-Report OD15) Sale Order Form</b> = Sale Order.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_dialog .modal-title",
            timeout: 20000,
            content: markup(_t(
                "The print wizard opens as a dialog — choose the <b>Language</b>, <b>Date Type</b> and " +
                "<b>Date Format</b>, then click <b>Generate</b>."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_dialog footer button[special='cancel']",
            content: markup(_t("Click <b>Close</b> to dismiss the wizard (the tour does not actually print).")),
            tooltipPosition: "top",
            run: "click",
        },

        // --- Sales Reports wizard ---
        {
            trigger: ".o_cp_action_menus .o_dropdown_title:text('Print')",
            content: markup(_t("Open the <b>Print</b> menu again to see the <b>Sales Reports</b> group.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".dropdown-menu .dropdown-item:text('(J-Report OD15) Sale Order Values Report')",
            content: markup(_t(
                "Select <b>(J-Report OD15) Sale Order Values Report</b> — a sales figures report by " +
                "date range and data group."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_dialog .modal-title",
            timeout: 20000,
            content: markup(_t(
                "This report requires a <b>Start / End Date</b> and a report <b>Group</b>, then click " +
                "<b>Generate</b> to produce the file."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_dialog footer button[special='cancel']",
            content: markup(_t("You can close the wizard.")),
            tooltipPosition: "top",
            run: "click",
        },

        ...stepUtils.discardForm(),

        {
            trigger: ".o_list_renderer, .o_kanban_view, .o_form_view",
            content: markup(_t(
                "Sale Jasper tour complete! All <b>(J-Report OD15)</b> reports are reached from the " +
                "<b>Print</b> menu of a sales document, using the same wizard UI."
            )),
            run: "click",
        },
    ],
});
