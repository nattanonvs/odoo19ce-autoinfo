import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Thai Localization Tour
 *
 * Introduces the Thai localization defaults shipped by
 * od19_thai_localization_base, exposed on Settings > General Settings:
 *  1. Open Settings > General Settings
 *  2. Go to the "Thai Localization" block
 *  3. Review the "Use Buddhist Year (B.E.)" toggle (l10n_th_buddhist_year)
 *     and the company default font (Sarabun)
 */
registry.category("web_tour.tours").add("od19_thai_localization_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "base.menu_administration",
            markup(_t("Let's review the <b>Thai Localization</b> settings."))
        ),

        // --- Settings > General Settings ---
        {
            trigger: navSection("General Settings"),
            content: markup(_t("Open <b>General Settings</b>.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_settings_container",
            content: markup(_t("Scroll down to the <b>Thai Localization</b> section at the bottom of General Settings.")),
            tooltipPosition: "bottom",
            run: "click",
        },

        // --- Thai Localization block ---
        {
            trigger: "h2:contains('Thai Localization')",
            content: markup(_t(
                "This is the <b>Thai Localization</b> block added by OD19 to tune Thai usage — " +
                "it applies to reports and Thai documents across the system."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: "#thai_buddhist_year_setting",
            content: markup(_t(
                "The <b>Use Buddhist Year (B.E.)</b> toggle (field <b>l10n_th_buddhist_year</b>) " +
                "— when enabled, dates in Thai reports use the Buddhist era (e.g. 2568 instead of 2025), " +
                "and the company default is <b>enabled</b>."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: "#thai_buddhist_year_setting",
            content: markup(_t(
                "The company default font is already set to <b>Sarabun</b> so Thai documents and " +
                "reports render correctly — change it in the company font settings."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_settings_container",
            content: markup(_t(
                "Thai Localization tour complete! Adjust the Buddhist year and the Thai font under " +
                "General Settings → Thai Localization."
            )),
            run: "click",
        },
    ],
});
