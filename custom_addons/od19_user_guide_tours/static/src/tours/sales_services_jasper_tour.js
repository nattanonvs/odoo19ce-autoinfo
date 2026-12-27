import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Sales Services Jasper (J-Report OD15) Tour
 *
 * Walks the user through the legacy Jasper print forms ported from Odoo 15
 * that live in od19_sales_services_jasper. Each form is bound to one record
 * model with `binding_type = "report"`, so it is reached from the record's
 * <b>Print</b> menu:
 *  - (J-Report OD15) Sales Services Form   (Service Card)
 *  - (J-Report OD15) Claim Form            (Warranty Claim)
 *  - (J-Report OD15) Product Return Form   (Product Return)
 *  - (J-Report OD15) Distribute Order Form (Transport Order)
 *
 * The tour starts in Sales (Product Return is a Sales menu) and then switches
 * to Inventory for the flagship Sales Services Form on the Service Card. Every
 * wizard opens with target="new" (a dialog), so the tour waits for
 * `.o_dialog .modal-title` instead of using waitForAction().
 */
registry.category("web_tour.tours").add("od19_sales_services_jasper_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "sale.sale_menu_root",
            markup(_t("Let's start printing service documents with the <b>(J-Report OD15)</b> report set."))
        ),

        // --- (J-Report OD15) Product Return Form ---
        {
            trigger: navSection("Orders"),
            content: markup(_t("Open the <b>Orders</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Product Returns"),
            content: markup(_t("From the Sales app, open the <b>Product Returns</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Product Returns"),
        {
            trigger: ".o_list_renderer .o_data_row:first .o_data_cell:first",
            content: markup(_t("Click to open one product return record.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_cp_action_menus .o_dropdown_title:text('Print')",
            content: markup(_t("Open the document's <b>Print</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".dropdown-menu .dropdown-item:text('(J-Report OD15) Product Return Form')",
            content: markup(_t("Select <b>(J-Report OD15) Product Return Form</b>.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_dialog .modal-title",
            timeout: 20000,
            content: markup(_t(
                "The print wizard opens as a dialog; choose the <b>language</b>, <b>date type</b>, " +
                "<b>date format</b> and then click <b>Generate</b>."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_dialog footer button[special='cancel']",
            content: markup(_t("Click <b>Close</b> to close the wizard (without printing).")),
            tooltipPosition: "top",
            run: "click",
        },

        // --- (J-Report OD15) Sales Services Form on the Service Card ---
        ...stepUtils.goToAppSteps(
            "stock.menu_stock_root",
            markup(_t("Switch to the <b>Inventory</b> app to see the service-card form <b>Sales Services Form</b>."))
        ),
        {
            trigger: navSection("Products"),
            content: markup(_t("Open the <b>Products</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Service Cards"),
            content: markup(_t("Open <b>Service Cards</b>.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_renderer .o_data_row:first .o_data_cell:first",
            content: markup(_t("Click to open one service card.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_cp_action_menus .o_dropdown_title:text('Print')",
            content: markup(_t("Open the <b>Print</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".dropdown-menu .dropdown-item:text('(J-Report OD15) Sales Services Form')",
            content: markup(_t("Select <b>(J-Report OD15) Sales Services Form</b>.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_dialog .modal-title",
            timeout: 20000,
            content: markup(_t("Set the report parameters and click <b>Generate</b> to produce the document.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_dialog footer button[special='cancel']",
            content: markup(_t("Close the wizard.")),
            tooltipPosition: "top",
            run: "click",
        },

        ...stepUtils.discardForm(),

        {
            trigger: ".o_list_renderer, .o_kanban_view, .o_form_view",
            content: markup(_t(
                "Sales Services Jasper tour complete! Every <b>(J-Report OD15)</b> report is reachable from " +
                "the source document's <b>Print</b> menu: Product Return Form, Sales Services Form, " +
                "Claim Form and Distribute Order Form."
            )),
            run: "click",
        },
    ],
});
