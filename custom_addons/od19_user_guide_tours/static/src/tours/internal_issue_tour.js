import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Internal Issue Tour
 *
 * Walks the user through the internal-issue workflow that od19_internal_issue
 * layers on top of the OCA Helpdesk ticket. The 2026 revision replaced the old
 * tier-validation flow with a "fair queue":
 *  1. Report the issue in the IT Support queue (subject, description)
 *  2. Classify it: issue stream + reporter + visibility (public /
 *     department / private) + emergency flag
 *  3. Score it fairly — Impact × Urgency -> the Odoo priority is computed
 *  4. Follow the queue: open the "Fairness & Queue" tab to read the queue
 *     position / ahead count, the consent window and the Knowledge-Base handoff
 *  5. (optionally) ask to jump the queue, which needs a two-level approval
 *     (the reporter's department head -> the owning queue's team lead) and is tracked in the
 *     "Queue Jump Requests" queue
 */
registry.category("web_tour.tours").add("od19_internal_issue_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "helpdesk_mgmt.helpdesk_ticket_main_menu",
            markup(_t("Let's see how to handle <b>Internal Issues</b>."))
        ),

        {
            trigger: navSection("IT Support"),
            content: markup(_t("Open the <b>IT Support</b> queue — the organization's IT/systems team.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("IT Support"),
        {
            trigger: ".o_list_renderer, .o_kanban_view",
            content: markup(_t(
                "The internal queue shows <b>Issue Stream</b>, <b>Queue Position</b>, <b>Visibility</b> " +
                "and the <b>Emergency</b> flag — use the <em>Emergency / Public / Department / Private</em> " +
                "filters in the <b>Filters</b> menu to drill into the issues you need."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_list_button_add, .o-kanban-button-new",
            content: markup(_t("Click <b>New</b> to report a new internal issue.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='name'] input",
            content: markup(_t("Enter the issue <b>Subject</b>.")),
            run: "edit " + _t("Printer on the 3rd floor is not working"),
        },
        {
            trigger: ".o_field_widget[name='description'] .odoo-editor-editable",
            content: markup(_t("<b>Description</b> is required — describe the symptoms of the problem clearly.")),
            tooltipPosition: "bottom",
            run: "editor " + _t("Printer on the 3rd floor does not respond when printing from the ERP system"),
        },
        {
            trigger: ".o_field_widget[name='issue_stream']",
            content: markup(_t(
                "Select the <b>Issue Stream</b> — IT/Systems, Improvement Suggestion, Quality/ISO (CAPA) " +
                "or <em>Not sure</em> (the system routes it to the Triage team)."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='reported_by_id']",
            content: markup(_t(
                "<b>Reported by</b> — defaults to the current user; " +
                "it determines whose <b>My Issues</b> queue this issue appears in."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='visibility']",
            content: markup(_t(
                "Set the <b>Visibility</b>: Public (everyone) / Department (a <em>Visible Department</em> field appears) " +
                "/ Private (only the reporter and the assignee)."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='emergency']",
            content: markup(_t(
                "Tick <b>Emergency</b> to notify every channel immediately " +
                "(including the team lead and the Triage team), but jumping the queue still needs queue-jump approval."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='priority']",
            content: markup(_t(
                "<b>Priority</b> is computed automatically from <em>Impact × Urgency</em> " +
                "(managers can override it with an audit note)."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: `.o_notebook .nav-link:contains('${_t("Fairness")}')`,
            content: markup(_t(
                "Open the <b>Fairness &amp; Queue</b> tab to score the issue and read its queue position."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='impact']",
            content: markup(_t("Score the <b>Impact</b> — Just me / Several departments / Company-wide.")),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='urgency']",
            content: markup(_t(
                "Score the <b>Urgency</b> — No impact / Affects work but a workaround exists / Work stops immediately."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='queue_position']",
            content: markup(_t(
                "See the <b>Queue Position</b> and <b>Jobs Ahead</b> — the queue is ordered by priority, " +
                "then fairly by queue/ticket sequence (FIFO)."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='consent_state']",
            content: markup(_t(
                "<b>Consent State</b> — normally <em>Consented (queued)</em>; " +
                "the <em>Queue-jump open until</em> field sets the window during which a queue jump can be requested."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='kb_converted']",
            content: markup(_t(
                "When the fix is valuable, tick <b>Convert to KB</b> " +
                "and reference a knowledge-base article in the <em>KB Article Reference</em> field."
            )),
            tooltipPosition: "bottom",
        },
        ...stepUtils.saveForm(),
        {
            isActive: ["button[name='action_request_jump']:visible"],
            trigger: "button[name='action_request_jump']:visible",
            content: markup(_t(
                "If it must be more urgent, click <b>Request Queue Jump</b> — it needs two-level approval " +
                "(the reporter's department head → the owning queue's team lead)."
            )),
            tooltipPosition: "bottom",
        },
        ...stepUtils.discardForm(),

        // Track the queue-jump requests queue (shown only when the menu is in the navbar)
        {
            isActive: [navSection("Queue Jump Requests")],
            trigger: navSection("Queue Jump Requests"),
            content: markup(_t("Open the <b>Queue Jump Requests</b> queue to track and approve all requests.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            isActive: [navSection("Queue Jump Requests")],
            ...waitForAction("Queue Jump Requests"),
        },
        {
            isActive: [navSection("Queue Jump Requests")],
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Each request shows its <b>State</b> (Draft → Waiting for the department head → Waiting for the team lead → Approved/Rejected/Expired), " +
                "the <b>Approver</b> and the <b>Expiry</b>."
            )),
            tooltipPosition: "bottom",
        },

        {
            trigger: navSection("IT Support"),
            content: markup(_t("Go back to the <b>IT Support</b> queue.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("IT Support"),
        {
            trigger: ".o_list_renderer, .o_kanban_view",
            content: markup(_t(
                "That's the <b>Internal Issue</b> tour! Report it → classify and score it " +
                "→ the system computes the priority and orders the queue fairly → track it from the queue and the queue requests."
            )),
            run: "click",
        },
    ],
});
