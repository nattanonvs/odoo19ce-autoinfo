import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Sales Currency Amount Tour
 *
 * Walks the user through the extra currency column added by
 * od19_sales_currency_amount on the sale order list (sale.sale_order_tree,
 * shared by Quotations and Orders):
 *  - amount_untaxed      : untaxed total in the document currency (document currency)
 *  - amount_untaxed_curr : the same total converted to the company currency (company currency)
 *
 * The company-currency amount is converted with the order exchange rate, so it
 * matters whenever the order currency differs from the company currency.
 */
registry.category("web_tour.tours").add("od19_sales_currency_amount_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "sale.sale_menu_root",
            markup(_t("Let's look at the <b>dual-currency amounts</b> in the quotation list."))
        ),

        {
            trigger: navSection("Orders"),
            content: markup(_t("Open the <b>Orders</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Quotations"),
            content: markup(_t("Open the <b>Quotations</b> list.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Quotations"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "In the list view, the system shows the untaxed amount in both the " +
                "<b>document currency</b> and the <b>company currency</b>."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_renderer .o_data_cell[name='amount_untaxed']",
            content: markup(_t(
                "The <b>Untaxed Amount</b> column is the untaxed total in the " +
                "<b>document currency</b> (the currency the quotation was issued in)."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_renderer .o_data_cell[name='amount_untaxed_curr']",
            content: markup(_t(
                "The <b>Untaxed Amount (Company Currency)</b> column is the same total converted to " +
                "the <b>company currency</b> at the document exchange rate — when the document currency " +
                "differs from the company currency, the two columns will not match."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },

        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Sales Currency Amount tour complete! See the untaxed total in both the document currency " +
                "and the company currency together in the quotation list."
            )),
            run: "click",
        },
    ],
});
