import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Web Navigation Tour
 *
 * Highlights the global Back / Forward "unified segment" that
 * od19_web_navigation injects into the NavBar, just before the Home Menu:
 *  1. Open the Contacts app (this records a navigation history entry)
 *  2. Discover the segmented back / forward control
 *  3. Go back, then forward again
 *  4. Land back on the Contacts app
 */
registry.category("web_tour.tours").add("od19_web_navigation_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "contacts.menu_contacts",
            markup(_t("Let's start by opening the <b>Contacts</b> app."))
        ),
        {
            trigger: ".od19-nav-segmented",
            content: markup(_t(
                "This is the <b>navigation history</b> control (a unified segment) placed " +
                "just before the Home Menu. It contains the Back and Forward buttons and is " +
                "available from every screen."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: "button[data-od19-nav='back']",
            content: markup(_t(
                "Click <b>Back</b> to return to the previous page (or use the shortcut <b>Alt + ←</b>)."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: "button[data-od19-nav='forward']:not([disabled])",
            content: markup(_t(
                "<b>Forward</b> is now enabled — click it to go back to the page you came from " +
                "(or use the shortcut <b>Alt + →</b>)."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_menu_brand[data-menu-xmlid='contacts.menu_contacts']",
            content: markup(_t("We are back on the <b>Contacts</b> app.")),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_content",
            content: markup(_t(
                "That's the end of the <b>navigation buttons</b> tour! Use Back/Forward to " +
                "switch pages quickly from anywhere in the system."
            )),
            run: "click",
        },
    ],
});
