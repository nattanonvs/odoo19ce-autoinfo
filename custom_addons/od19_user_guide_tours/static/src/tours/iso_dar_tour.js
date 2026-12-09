import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 ISO DAR Tour
 *
 * The Document Action Request (DAR) drives every change to a controlled
 * document through the same 4-level approval used by ISO Document Control:
 *  Draft → To Review → To Approve → To Final Approve → Approved → Closed.
 *
 * The DAR menus live under ISO Management > Document Control, next to the
 * "Copy Register" and "DAR Summary Report" reports.
 *
 * Each approval step is guarded server-side by `_check_approval_role`: the
 * acting user must be the configured reviewer / approver / final approver (an
 * administrator bypasses the check), therefore the tour sets all three roles to
 * the same user before walking the workflow.
 */
registry.category("web_tour.tours").add("od19_iso_dar_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "od19_iso_document_control.menu_iso_root",
            markup(_t(
                "Let's raise a <b>Document Action Request (DAR)</b> and walk it through the " +
                "approval workflow."
            ))
        ),

        // --- Open the DAR Requests menu ---
        {
            trigger: navSection("Document Control"),
            content: markup(_t("Open the <b>Document Control</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("DAR Requests"),
            content: markup(_t(
                "Open <b>DAR Requests</b>: one request per change to a controlled document."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("DAR Requests"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "The list shows the <b>DAR Number</b>, <b>Request Type</b> " +
                "(New / Revision / Obsolete / Copy), the referenced document, " +
                "the department and the coloured <b>Status</b>."
            )),
            run: "click",
        },

        // --- Create a new request ---
        {
            trigger: ".o_list_button_add",
            content: markup(_t("Click <b>New</b> to create a request.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='reason'] textarea",
            content: markup(_t(
                "Explain the <b>Reason &amp; Justification</b> of the request."
            )),
            run: "edit " + _t("Request a new controlled document for the procurement process"),
        },
        // Approval roles: an empty Many2one input shows no usable suggestion, so
        // each role is typed first and then picked from the suggestion list.
        {
            trigger: ".o_field_widget[name='reviewer_id'] input",
            content: markup(_t("Set the <b>Reviewer</b>.")),
            run: "edit Administrator",
        },
        {
            trigger: ".o-autocomplete--dropdown-item:contains('Administrator')",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='approver_id'] input",
            content: markup(_t("Set the <b>Approver</b>.")),
            run: "edit Administrator",
        },
        {
            trigger: ".o-autocomplete--dropdown-item:contains('Administrator')",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='final_approver_id'] input",
            content: markup(_t("Set the <b>Final Approver</b>.")),
            run: "edit Administrator",
        },
        {
            trigger: ".o-autocomplete--dropdown-item:contains('Administrator')",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='effective_date'] .o_input",
            content: markup(_t("Set the <b>Effective Date</b>.")),
            run: "edit 2026-10-01",
        },
        ...stepUtils.saveForm(),

        // --- 4-level approval workflow ---
        {
            trigger: "button[name='action_submit_for_review']",
            content: markup(_t("Click <b>Submit for Review</b>.")),
            tooltipPosition: "left",
            run: "click",
        },
        {
            trigger: "button[name='action_review_approve']",
            content: markup(_t("The Reviewer clicks <b>Review Approve</b>.")),
            tooltipPosition: "left",
            run: "click",
        },
        {
            trigger: "button[name='action_approve']",
            content: markup(_t("The Approver clicks <b>Approve</b>.")),
            tooltipPosition: "left",
            run: "click",
        },
        {
            trigger: "button[name='action_final_approve']",
            content: markup(_t("The Final Approver clicks <b>Final Approve</b>.")),
            tooltipPosition: "left",
            run: "click",
        },
        {
            trigger: "button[name='action_close']",
            content: markup(_t(
                "Once approved, click <b>Close</b> to archive the request."
            )),
            tooltipPosition: "left",
            run: "click",
        },
        ...stepUtils.discardForm(),

        // --- Copy Register ---
        {
            trigger: navSection("Document Control"),
            content: markup(_t("Re-open the <b>Document Control</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Copy Register"),
            content: markup(_t(
                "Open <b>Copy Register</b>: the register of controlled and uncontrolled " +
                "copies issued for each document."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Copy Register"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Each row records the <b>Copy Type</b>, the <b>Recipient</b>, the " +
                "<b>Copy Number</b> and the <b>Issue Date</b>."
            )),
            run: "click",
        },

        // --- DAR Summary Report ---
        {
            trigger: navSection("Document Control"),
            content: markup(_t("Re-open the <b>Document Control</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("DAR Summary Report"),
            content: markup(_t(
                "Open <b>DAR Summary Report</b>: a pivot/graph view of all requests grouped by " +
                "<b>Status</b> and <b>Type</b>."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("DAR Summary Report"),
        {
            trigger: ".o_pivot_view, .o_graph_renderer, .o_list_renderer",
            content: markup(_t(
                "Use the pivot and graph views to monitor how many requests are pending, " +
                "approved or rejected across the organisation."
            )),
            run: "click",
        },
    ],
});
