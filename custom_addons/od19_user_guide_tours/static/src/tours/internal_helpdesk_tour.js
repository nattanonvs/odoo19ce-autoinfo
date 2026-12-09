import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Internal Helpdesk Tour
 *
 * App-level guide for the OCA Helpdesk application. Since the 2026 internal-issue
 * revision the internal queues are dedicated sections of the single Helpdesk app,
 * so the tour walks the whole cycle:
 *  1. Open the Helpdesk app and the "IT Support" queue
 *  2. Report a ticket: subject, description, issue stream,
 *     reported by, visibility and the emergency flag — the team is
 *     routed automatically from the issue stream / routing rules
 *  3. Read the "Fairness & Queue" tab: the fair-queue score (impact x urgency),
 *     the computed priority, the queue position and the consent / Knowledge-Base
 *     handoff
 *  4. Save the ticket and take it with "Assign to me"
 *  5. Follow your own reported issues from the "My Issues" queue
 */
registry.category("web_tour.tours").add("od19_internal_helpdesk_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "helpdesk_mgmt.helpdesk_ticket_main_menu",
            markup(_t("Let's see how to manage <b>Internal Helpdesk</b> tickets."))
        ),

        {
            trigger: navSection("IT Support"),
            content: markup(_t("Open the <b>IT Support</b> queue — the organization's IT/systems work queue.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("IT Support"),
        {
            trigger: ".o_list_renderer, .o_kanban_view",
            content: markup(_t(
                "The internal issue list shows <b>Issue Stream</b>, <b>Queue Position</b>, " +
                "<b>Visibility</b> and the <b>Emergency</b> flag — use the " +
                "<em>Emergency / Public / Department / Private</em> filters in the <b>Filters</b> menu to drill into the issues you need."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_list_button_add, .o-kanban-button-new",
            content: markup(_t("Click <b>New</b> to report a new issue.")),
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
                "(including the owning team's lead and the Triage team's lead)."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='team_id']",
            content: markup(_t(
                "The team is set <b>automatically</b> from the issue stream and the routing rules " +
                "(unclassified issues go to the Triage team)."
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
            content: markup(_t("Open the <b>Fairness &amp; Queue</b> tab to score the issue and read its queue position.")),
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
            isActive: ["button[name='assign_to_me']:visible"],
            trigger: "button[name='assign_to_me']:visible",
            content: markup(_t("Click <b>Assign to me</b> to take this issue.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        ...stepUtils.discardForm(),

        {
            trigger: navSection("My Issues"),
            content: markup(_t("Open the <b>My Issues</b> queue — every issue you reported.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("My Issues"),
        {
            trigger: ".o_list_view, .o_kanban_view",
            content: markup(_t(
                "That's the <b>Internal Helpdesk</b> tour! Report an issue → the system routes it to a team by stream " +
                "→ take it with <b>Assign to me</b> → follow it from <b>My Issues</b>, " +
                "and track/approve queue jumps in the <b>Queue Jump Requests</b> queue."
            )),
            run: "click",
        },
    ],
});
