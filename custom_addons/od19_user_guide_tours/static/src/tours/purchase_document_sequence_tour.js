import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Purchase Document Sequence Tour
 *
 * Explains the ISO-style document numbering per department added to Purchase
 * Orders by od19_purchase_document_sequence:
 *  - department_id     ("Department")    : selects the running sequence.
 *  - od19_purchase_type ("Purchase Type"): Local (PB/PT/PI/PF/PF-D),
 *    Indent/Import (IB/IT/II) or Bulk (BULK).
 *
 * The two fields are injected right after `partner_id` in
 * purchase.purchase_order_form (views/purchase_order_views.xml).
 */
registry.category("web_tour.tours").add("od19_purchase_document_sequence_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "purchase.menu_purchase_root",
            markup(_t("Let's explore the <b>ISO document numbering by department</b> for purchase orders in the <b>Purchase</b> app."))
        ),
        {
            trigger: navSection("Orders"),
            content: markup(_t("Open the <b>Orders</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Purchase Orders"),
            content: markup(_t("Open <b>Purchase Orders</b>.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Purchase Orders"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "This is the purchase order list — the <b>Reference</b> column is generated automatically " +
                "from the <b>Department</b> and <b>Purchase Type</b>. Open any purchase order to see the " +
                "fields that control it."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_renderer .o_data_row:first td.o_data_cell[name='name']",
            content: markup(_t("Open the first purchase order for details.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='department_id']",
            content: markup(_t(
                "<b>Department</b> — the department of the purchase order selects the running sequence " +
                "to use, for example the BA, TA, IA or F/DES department, so that document numbers are " +
                "split by department."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='od19_purchase_type']",
            content: markup(_t(
                "<b>Purchase Type</b> — the purchase type: <b>Local</b> uses the PB/PT/PI/PF series, " +
                "<b>Indent/Import</b> uses the IB/IT/II series and <b>Bulk</b> uses the BULK series; " +
                "it determines the format and prefix of the document number."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        ...stepUtils.discardForm(),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Purchase order document numbering tour complete! The Reference number is generated " +
                "automatically from the <b>Department + Purchase Type</b> (Local = PB/PT/PI/PF, " +
                "Indent = IB/IT/II, Bulk = BULK), with a separate number series per department to avoid collisions."
            )),
            run: "click",
        },
    ],
});
