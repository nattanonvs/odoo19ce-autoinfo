import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection, navItem, waitForAction } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Purchase Revision Tour
 *
 * Walks the user through the ISO-style revision control added to Purchase
 * Orders by od19_purchase_revision:
 *  1. Open Purchase > Orders > Purchase Orders
 *  2. Create and confirm a purchase order (approval → confirm)
 *  3. Create a revision (Create Revision) → the new document is /R00, /R01 ...
 *     while the previous document is locked as read-only.
 *
 * The revision fields come from views/purchase_order_views.xml:
 * od19_revision_no / od19_revision_status / od19_revision_of_id and the
 * "Revisions" stat button (od19_revision_count via action_view_revisions).
 */
registry.category("web_tour.tours").add("od19_purchase_revision_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "purchase.menu_purchase_root",
            markup(_t("Let's explore the <b>document revision control</b> system for purchase orders (creates /R00, /R01 ...)."))
        ),

        {
            trigger: navSection('Orders'),
            content: markup(_t("Open the <b>Orders</b> menu.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: navItem('Purchase Orders'),
            content: markup(_t("Open <b>Purchase Orders</b>.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        waitForAction("Purchase Orders"),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "In the list view, use the <b>Latest Only</b>, <b>Superseded</b> or " +
                "<b>Has Revision</b> filters to view the revision chain, and show the " +
                "<b>Revision No.</b> / <b>Revision Status</b> columns from Optional Columns."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_button_add",
            content: markup(_t(
                "Create a new purchase order and confirm it to start a revision."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='partner_id'] input",
            content: _t("Select the vendor."),
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='partner_id'] .o-autocomplete--dropdown-menu a.dropdown-item:not(.o_loading)",
            content: _t("Select the vendor from the suggestions."),
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='order_line'] .o_field_x2many_list_row_add a",
            content: _t("Add a product line."),
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='order_line'] .o_field_widget[name='product_id'] input",
            content: _t("Select the product to order."),
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='order_line'] .o-autocomplete--dropdown-menu a.dropdown-item:not(.o_loading)",
            content: _t("Select the product from the suggestions."),
            run: "click",
        },
        ...stepUtils.saveForm(),
        {
            trigger: "button[name='action_od19_submit_for_approval']",
            content: markup(_t(
                "Click <b>Submit</b> to send the purchase order for purchasing approval " +
                "(every purchase order must be approved before it can be confirmed)."
            )),
            tooltipPosition: "left",
            run: "click",
        },
        {
            trigger: "button[name='action_od19_approve']",
            content: markup(_t("The manager or purchase director clicks <b>Approve</b> to approve it.")),
            tooltipPosition: "left",
            run: "click",
        },
        {
            trigger: "button[id='draft_confirm']",
            content: markup(_t("Click <b>Confirm Order</b> to confirm the purchase order as a final document.")),
            tooltipPosition: "left",
            run: "click",
        },
        {
            trigger: "button[name='action_create_revision']",
            content: markup(_t(
                "Click <b>Create Revision</b> (Purchase Director group only); the system creates a " +
                "new document with a suffix number <b>/R00</b>, <b>/R01</b> ... and locks the previous " +
                "document as read-only."
            )),
            tooltipPosition: "left",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='od19_revision_no']",
            content: markup(_t(
                "The new document is version <b>/R00</b> of the original (Revised From) — " +
                "view all versions in the same chain from the <b>Revisions</b> stat button."
            )),
            tooltipPosition: "bottom",
        },
        ...stepUtils.discardForm(),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Revision tour complete! A confirmed document → <b>Create Revision</b> " +
                "gives a new version /R00, /R01 ... and the old document is locked as history."
            )),
            run: "click",
        },
    ],
});
