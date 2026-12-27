import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Delivery Label Tour
 *
 * Walks the user through the printable delivery cover sheet (FM-PU-12) added
 * to delivery orders by od19_delivery_label:
 *  1. Open Inventory > Operations > Deliveries
 *  2. Open a delivery order and check the DEPT / Project fields
 *  3. Fill the "Delivery Label" tab (delivery reasons + contact)
 *  4. Print the report from the Print menu
 *
 * Fields come from views/stock_picking_views.xml (od19_department_code,
 * project_id, the delivery reasons and the contact block) and the report is
 * report/delivery_label_report.xml (Delivery Label (FM-PU-12)).
 */
registry.category("web_tour.tours").add("od19_delivery_label_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "stock.menu_stock_root",
            markup(_t("Let's look at the <b>Delivery Label (FM-PU-12)</b> on delivery orders."))
        ),

        {
            trigger: navSection("Operations"),
            content: markup(_t("Open the <b>Operations</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Deliveries"),
            content: markup(_t("Open <b>Deliveries</b> (outgoing deliveries).")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Deliveries"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t("This is the list of all delivery orders (outgoing transfers).")),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_list_renderer .o_data_row:first .o_data_cell:first",
            content: markup(_t("Click to open one delivery order and view the delivery label information.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_form_view",
        },
        {
            trigger: ".o_field_widget[name='od19_department_code']",
            content: markup(_t(
                "<b>DEPT</b> (department code) is printed on the FM-PU-12 label and is part " +
                "of the document reference WH/{DEPT}/OUT/... — required for outgoing deliveries."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='project_id']",
            content: markup(_t(
                "<b>Project</b> is pulled from the linked sales order and printed on the delivery label."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: `a.nav-link:contains('${_t("Delivery Label")}')`,
            content: markup(_t("Open the <b>Delivery Label</b> tab to fill in the delivery reasons and the contact.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='od19_reason_delivery']",
            content: markup(_t(
                "Tick the <b>delivery reasons</b> (claim / return / damaged / under warranty / " +
                "delivery / important document) then fill in the <b>delivery contact</b> (name + phone)."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_cp_action_menus button[data-hotkey='shift+u']",
            content: markup(_t(
                "Click the <b>Print</b> button (printer icon) then select " +
                "<b>Delivery Label (FM-PU-12)</b> to print the label."
            )),
            tooltipPosition: "bottom",
        },
        ...stepUtils.discardForm(),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Delivery Label tour complete! Delivery orders carry <b>DEPT</b> (required for " +
                "outgoing) and <b>Project</b>, plus the reasons/contact in the Delivery Label tab " +
                "— printable from the Print menu (FM-PU-12)."
            )),
            run: "click",
        },
    ],
});
