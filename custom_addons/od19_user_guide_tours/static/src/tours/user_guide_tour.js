import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 User Guide Tour
 *
 * Introduces the "User Guide" application: the user-facing hub from which every
 * interactive tour of the OD19 business modules can be browsed and started.
 *  1. Open the "User Guide" app (root menu menu_od19_user_guide_root)
 *  2. Open the "Interactive Tours" submenu
 *  3. Review the tour list (Tours) and how to start a tour
 */
registry.category("web_tour.tours").add("od19_user_guide_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "od19_user_guide_tours.menu_od19_user_guide_root",
            markup(_t("Welcome to the <b>User Guide</b> app — this is the hub for all interactive onboarding tours."))
        ),

        // --- Interactive Tours submenu ---
        {
            trigger: navSection("Interactive Tours"),
            content: markup(_t("Open the <b>Interactive Tours</b> submenu to see the available guided tours.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Tours"),

        // --- Tour list ---
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Every row in the <b>Tours</b> list is a guided tour: the <b>Name</b> column is the tour name " +
                "and the <b>URL</b> column is the starting point the tour opens."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Start a tour by clicking <b>Onboarding</b> at the end of the row " +
                "(the <b>Testing</b> button is reserved for developers). The tour then walks you through " +
                "each step with explanations."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_renderer, .o_kanban_view, .o_form_view",
            content: markup(_t(
                "That's the end of the <b>User Guide</b> introduction! Pick a tour and click <b>Onboarding</b> " +
                "to start learning step by step."
            )),
            run: "click",
        },
    ],
});
