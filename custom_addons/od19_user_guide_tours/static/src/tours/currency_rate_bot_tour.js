import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Currency Rate BOT Tour
 *
 * Walks the user through the Bank of Thailand exchange rate provider of
 * od19_currency_rate_bot (built on the OCA `currency_rate_update` module):
 *  1. Accounting ▸ Configuration ▸ Currency Rates Providers
 *  2. Create a provider with Service = BOT (Bank of Thailand)
 *  3. The BOT token in Settings and the currency mini bar on documents
 */
registry.category("web_tour.tours").add("od19_currency_rate_bot_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "account.menu_finance",
            markup(_t("Let's learn how to fetch <b>exchange rates from the Bank of Thailand (BOT)</b>."))
        ),

        // --- Currency Rates Providers ---
        {
            trigger: navSection("Configuration"),
            content: markup(_t("Open the <b>Configuration</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Currency Rates Providers"),
            content: markup(_t("Open <b>Currency Rates Providers</b>.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Currency Rates Providers"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "This lists all exchange rate providers, including <b>BOT — Bank of Thailand</b> " +
                "added by this module to pull the reference rates from the Bank of Thailand based on THB."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_button_add",
            content: markup(_t("Click <b>New</b> to create a new provider.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='service'] .o_select_menu_toggler",
            content: markup(_t(
                "Choose <b>Service = BOT (Bank of Thailand)</b>, set the currencies to fetch " +
                "and the update schedule (click <b>Update Rates Now</b> to fetch immediately)."
            )),
            run: "click",
        },
        {
            trigger: ".o_select_menu_item:contains('Bank of Thailand')",
            content: markup(_t("Select the <b>Bank of Thailand</b> provider.")),
            run: "click",
        },
        {
            trigger: ".o_form_view",
            content: markup(_t(
                "Note: BOT only provides reference rates based on the Thai Baht (THB). If the " +
                "company's main currency is not THB, the system shows a warning that the converted rates may be inaccurate."
            )),
            run: "click",
        },
        ...stepUtils.discardForm(),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Configure the BOT token under <b>Configuration ▸ Settings</b>, section " +
                "<b>BOT Provider</b>. On documents (invoices / purchase orders / sales orders / " +
                "payments) a <b>currency mini bar</b> shows the latest exchange rate, " +
                "with a button to refresh it."
            )),
            run: "click",
        },
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Currency Rate BOT tour complete! Use the <b>BOT</b> provider to fetch exchange " +
                "rates automatically and see the latest rate in the currency mini bar on documents."
            )),
            run: "click",
        },
    ],
});
