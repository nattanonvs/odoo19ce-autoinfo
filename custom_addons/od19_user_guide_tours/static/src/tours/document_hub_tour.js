import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Document Hub Tour
 *
 * Walks the user through the central document centre ("Document Hub"), an
 * application whose root menu owns three leaf menus:
 *
 *  1. Document Library     - every stored document (ir.attachment + OD19 fields)
 *  2. Document Categories  - the category tree used to classify documents
 *  3. Retention Policies   - how long each document type is kept
 *
 * Because the app root has no sub-sections, the three entries render directly
 * in the navbar (`.o_menu_sections`); `navSection()` targets them.
 */
registry.category("web_tour.tours").add("od19_document_hub_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "od19_document_hub.menu_od19_document_root",
            markup(_t(
                "Let's explore the <b>Document Hub</b>: one central place that stores, " +
                "classifies and retains every document."
            ))
        ),

        // --- Document Library (central library) ---
        {
            trigger: navSection("Document Library"),
            content: markup(_t(
                "Open <b>Document Library</b>, the central library that lists every stored document."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        // Opening a menu entry switches the action asynchronously: waiting for
        // the breadcrumb guarantees the new list is really on screen.
        waitForAction("Document Library"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Each row is a document with its <b>Document Category</b>, <b>Source</b> " +
                "(External / System-generated), <b>Document Date</b> and " +
                "<b>Confidentiality Level</b>."
            )),
            run: "click",
        },
        {
            trigger: ".o_searchview_dropdown_toggler",
            content: markup(_t(
                "Use the search filters <b>External</b> / <b>System-generated</b> / " +
                "<b>Pending Text Extraction</b>, or group by <b>Document Category</b>, <b>Source</b> or " +
                "<b>Department</b> to find a document quickly."
            )),
            run: "click",
        },

        // --- Document Categories ---
        {
            trigger: navSection("Document Categories"),
            content: markup(_t(
                "Open <b>Document Categories</b> to organise documents into a category tree."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Document Categories"),
        {
            trigger: ".o_list_button_add",
            content: markup(_t("Click <b>New</b> to add a category.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='name'] input",
            content: markup(_t("Give the category a <b>name</b>.")),
            run: "edit " + _t("General Document"),
        },
        {
            trigger: ".o_field_widget[name='code'] input",
            content: markup(_t(
                "Set a short <b>code</b>: it is used as a prefix when documents are indexed."
            )),
            run: "edit GEN",
        },
        ...stepUtils.saveForm(),
        ...stepUtils.discardForm(),

        // --- Retention Policies ---
        {
            trigger: navSection("Retention Policies"),
            content: markup(_t(
                "Open <b>Retention Policies</b> to define how long each document type is kept."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Retention Policies"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "A policy sets the <b>Duration (months)</b>, the <b>Action</b> once it " +
                "expires (archive / destroy) and the <b>Start Counting</b>. Document Hub keeps " +
                "the whole document lifecycle traceable."
            )),
            run: "click",
        },
    ],
});
