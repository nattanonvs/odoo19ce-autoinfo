import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Purchase Request Tour
 *
 * Walks the user through the OD19 extension of the OCA Purchase Request app
 * (od19_purchase_request_extend — app root `purchase_request.parent_menu_purchase_request`):
 *  1. Open the "Purchase Requests" app (register of every purchase request)
 *  2. Raise a request and fill the "Thai Info (OD19)" block
 *  3. See the line-level OD19 fields (asset + justification)
 *
 * The OD19 fields come from the module's views: the header group
 * "Thai Info (OD19)" (od19_priority / department_id / od19_budget_year /
 * od19_issue_id), the request reason (od19_request_reason) and the per-line
 * od19_asset_id / od19_justification columns (reached from Show Details).
 */
registry.category("web_tour.tours").add("od19_purchase_request_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "purchase_request.parent_menu_purchase_request",
            markup(_t("Let's get to know the <b>Purchase Requests</b> app along with the OD19-specific fields."))
        ),

        {
            trigger: navSection("Purchase Requests"),
            content: markup(_t("Open the <b>Purchase Requests</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem("Purchase Requests"),
            content: markup(_t("Open the full register of <b>Purchase Requests</b>.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Purchase Requests"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Each row is a purchase request; the system shows <b>Priority</b> as a badge and the " +
                "approval status of the request."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_button_add",
            content: markup(_t("Click <b>New</b> to create a new purchase request.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='od19_priority']",
            content: markup(_t("Select <b>Priority</b>: Normal, Urgent or Emergency.")),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='department_id']",
            content: markup(_t(
                "Set the <b>Requesting Department</b> " +
                "(the system fills it automatically from the requester's department)."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='od19_budget_year']",
            content: markup(_t("Enter the <b>Budget Year</b> (defaults to the current year in B.E.).")),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='od19_issue_id']",
            content: markup(_t(
                "Link the <b>Source Issue</b> " +
                "when this purchase request originates from a Helpdesk issue."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='od19_request_reason']",
            content: markup(_t(
                "Enter the <b>Request Reason</b> — mandatory when the priority is Urgent or Emergency; " +
                "otherwise the system will not allow submitting for approval."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='line_ids'] .o_field_x2many_list_row_add a",
            content: markup(_t(
                "Add a <b>purchase request line</b>, then click the line's <b>Show Details</b> button " +
                "to fill in <b>od19_asset_id</b> (asset) and <b>od19_justification</b> " +
                "(line-level reason)."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        ...stepUtils.discardForm(),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Purchase Request tour complete! Click <b>New</b> → fill in the Thai Info (OD19): " +
                "priority, department, budget year, source and reason → add a line → click <b>Submit</b> " +
                "to send for approval (the Create RFQ / Done buttons appear only after approval)."
            )),
            run: "click",
        },
    ],
});
