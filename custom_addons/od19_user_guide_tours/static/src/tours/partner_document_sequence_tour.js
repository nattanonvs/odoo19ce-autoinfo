import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Partner Document Sequence Tour
 *
 * Walks the user through the automatic partner reference numbering added by
 * od19_partner_document_sequence:
 *  - customer -> ir.sequence "res.partner"        -> C#### (Customer Master)
 *  - supplier -> ir.sequence "res.partner.vendor" -> V#### (Vendor Master)
 *  - is_auto_running toggles auto-numbering (turned off when the partner is
 *    both a customer and a vendor).
 *
 * The three fields are injected right after `ref` inside the "Sales & Purchase"
 * tab of the Contact form
 * (views/res_partner_views.xml -> base.view_partner_form).
 */
registry.category("web_tour.tours").add("od19_partner_document_sequence_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "contacts.menu_contacts",
            markup(_t("Let's explore the automatic <b>partner reference numbering</b> (customer C / vendor V) in the <b>Contacts</b> app."))
        ),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "This is the list of all contacts — the <b>Reference</b> column is the code generated " +
                "automatically. Open any contact to see the fields that control numbering."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_renderer .o_data_row:first td.o_data_cell[name='complete_name']",
            content: markup(_t("Open the first contact for details.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: "a.nav-link:contains('Sales & Purchase')",
            content: markup(_t(
                "Open the <b>Sales &amp; Purchase</b> tab, which holds the partner reference fields " +
                "and the automatic numbering controls."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='ref']",
            content: markup(_t(
                "<b>Reference</b> — the partner code generated automatically. Customers start with " +
                "<b>C</b> and vendors start with <b>V</b>, followed by a 4-digit running number."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='customer']",
            content: markup(_t(
                "<b>Is a Customer</b> — when checked, the system issues a customer code in the form " +
                "<b>C####</b> (Customer Master)."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='supplier']",
            content: markup(_t(
                "<b>Is a Vendor</b> — when checked, the system issues a vendor code in the form " +
                "<b>V####</b> (Vendor Master)."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='is_auto_running']",
            content: markup(_t(
                "<b>Auto Running</b> — turns automatic numbering on or off. " +
                "If a partner is both a customer and a vendor, the system turns it off automatically " +
                "to avoid duplicate codes."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        ...stepUtils.discardForm(),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Partner numbering tour complete! Customers get a <b>C####</b> code " +
                "and vendors get a <b>V####</b> code, based on the sequences configured in the system, " +
                "which administrators can manage in Settings → Technical → Sequences."
            )),
            run: "click",
        },
    ],
});
