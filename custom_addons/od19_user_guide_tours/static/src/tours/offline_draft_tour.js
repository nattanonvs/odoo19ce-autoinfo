import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Offline Draft Tour
 *
 * Introduces the "Offline Drafts" feature (od19_offline_draft):
 * forms are autosaved as drafts and can be restored later.
 *  1. Open Settings > Technical > Offline Drafts
 *  2. Review the stored drafts and their states
 *  3. Learn how a draft is restored from the form banner
 *
 * The menu lives under Settings > Technical and is restricted to the
 * administrator group (base.group_system, and Technical itself to
 * base.group_no_one), so every step that targets it is guarded with
 * `isActive`: a non-administrator simply skips those steps.
 */
registry.category("web_tour.tours").add("od19_offline_draft_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "base.menu_administration",
            markup(_t("Let's explore the <b>Offline Drafts</b> system that saves form drafts for recovery."))
        ),

        // --- Settings > Technical > Offline Drafts (administrators only) ---
        {
            isActive: [navSection("Technical")],
            trigger: navSection("Technical"),
            content: markup(_t("Open the <b>Technical</b> menu (administrators only).")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            isActive: [navItem("Offline Drafts")],
            trigger: navItem("Offline Drafts"),
            content: markup(_t("Open <b>Offline Drafts</b> to see the saved drafts.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            ...waitForAction("Offline Drafts"),
            isActive: [navSection("Technical")],
        },
        {
            isActive: [navSection("Technical")],
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Each row is an <b>offline draft</b> of a form: it shows the name (e.g. <b>sale.order#new</b>), " +
                "<b>model</b>, <b>user</b>, <b>status</b> (Active / Applied / Discarded / Expired) " +
                "and <b>expiry date</b>."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            isActive: [navSection("Technical")],
            trigger: ".o_list_renderer",
            content: markup(_t(
                "The system autosaves a draft while you fill in the form (with a delay of about 2 seconds) " +
                "and keeps it for 7 days — when you reopen the same form, a banner " +
                "<b>Draft found</b> lets you click <b>Restore</b> or <b>Discard</b>."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_renderer, .o_form_view, .o_kanban_view, .o_web_client",
            content: markup(_t(
                "That's the end of the <b>Offline Drafts</b> tour! Saved drafts can be restored " +
                "from the banner in the form (this menu is visible to administrators only)."
            )),
            run: "click",
        },
    ],
});
