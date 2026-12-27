import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Partner Thai Fields Tour
 *
 * Walks the user through the Thai-specific fields that
 * od19_partner_thai_fields adds to the standard partner form:
 *  - tax_name, branch_code           (next to VAT — tax invoice / branch code)
 *  - od19_subdistrict, od19_amphoe    (next to City — subdistrict / amphoe)
 *  - name_en, fax                     (next to Website — name / fax)
 */
registry.category("web_tour.tours").add("od19_partner_thai_fields_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "contacts.menu_contacts",
            markup(_t("Let's look at the Thai fields for partners in the <b>Contacts</b> app."))
        ),
        {
            trigger: ".o_list_renderer",
            content: markup(_t("This is the full list of partners — open any record to see the Thai fields.")),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_list_renderer .o_data_row:first td.o_data_cell[name='complete_name']",
            content: markup(_t("Open the first partner to view the details.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='tax_name']",
            content: markup(_t(
                "<b>Tax Invoice Name</b> — the name printed on the tax invoice. " +
                "If left empty, the partner name is used instead."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='branch_code']",
            content: markup(_t(
                "<b>Branch Code</b> — the 5-digit branch code for tax reports " +
                "(use <b>00000</b> for the head office)."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='od19_subdistrict']",
            content: markup(_t("<b>Subdistrict</b> (Tambon) — the partner's address.")),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='od19_amphoe']",
            content: markup(_t("<b>District</b> (Amphoe) — part of the address.")),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='name_en']",
            content: markup(_t("<b>English name</b> for international contact or shipping.")),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='fax']",
            content: markup(_t("<b>Fax</b> of the partner (a standard field enabled by this module).")),
            tooltipPosition: "bottom",
        },
        ...stepUtils.discardForm(),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "That's the <b>partner Thai fields</b> tour! Fill in Tax Name, Branch Code, " +
                "subdistrict/district and the English name so Thai documents and tax invoices are accurate and complete."
            )),
            run: "click",
        },
    ],
});
