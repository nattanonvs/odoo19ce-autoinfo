import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Quotation Document Sequence Tour
 *
 * Explains the department-based quotation numbering and quotation revision
 * added by od19_quotation_document_sequence:
 *  - department_id ("Department") picks the per-department sequence:
 *    QB (BA), QT (TA), QI (IA), QD (F/DES) + YY + MM + running number.
 *  - "Create Revision" (action_create_revision) creates a new revision of the
 *    quotation, "Revisions" (action_view_revisions) lists the revision chain.
 *
 * The field/buttons come from views/sale_order_views.xml (inherit
 * sale.view_order_form).
 */
registry.category("web_tour.tours").add("od19_quotation_document_sequence_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "sale.sale_menu_root",
            markup(_t("Let's explore the <b>quotation numbering by department</b> system (QB/QT/QI/QD) and <b>revision handling</b> in the <b>Sales</b> app."))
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
            trigger: ".o_list_renderer",
            content: markup(_t(
                "This is the quotation list — the document number is generated automatically by " +
                "<b>Department</b>. Open any quotation to see the details."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_renderer .o_data_row:first td.o_data_cell[name='name']",
            content: markup(_t("Open the first quotation to see its details.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='department_id']",
            content: markup(_t(
                "<b>Department</b> — the department of the quotation, which selects the sequence used " +
                "to run the number. The format is <b>department code + year (2 digits) + month (2 digits) " +
                "+ running number</b>, e.g. <b>QB</b> (BA), <b>QT</b> (TA), <b>QI</b> (IA), <b>QD</b> (F/DES)."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            isActive: ["button[name='action_create_revision']"],
            trigger: "button[name='action_create_revision']",
            content: markup(_t(
                "<b>Create Revision</b> — creates a new version of the quotation (available in " +
                "Draft/Sent status). The system generates a new document together with a revision chain."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            isActive: ["button[name='action_view_revisions']"],
            trigger: "button[name='action_view_revisions']",
            content: markup(_t(
                "<b>Revisions</b> — views all previous versions of this quotation " +
                "(the button only appears when an earlier version already exists)."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        ...stepUtils.discardForm(),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Quotation Number & Revision tour complete! Numbers are generated automatically by " +
                "<b>Department</b> (QB/QT/QI/QD + year + month + running number), and use " +
                "<b>Create Revision</b> / <b>Revisions</b> to revise a quotation while keeping its version history."
            )),
            run: "click",
        },
    ],
});
