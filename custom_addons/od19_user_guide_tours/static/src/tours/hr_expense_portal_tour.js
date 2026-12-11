import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 HR Expense Portal Tour
 *
 * Walks the employee through the two employee-facing entries that
 * od19_hr_expense_portal adds to the standard Expenses app:
 *  1. "Submit Expense Claim" — a single-dialog wizard to raise a new expense
 *     (category, employee, date, description, amount or mileage, submit now)
 *  2. "My Expense Claims" — a personal kanban of the employee's own expenses
 */
registry.category("web_tour.tours").add("od19_hr_expense_portal_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "hr_expense.menu_hr_expense_root",
            markup(_t("Let's explore the employee <b>Expense Claim</b> portal."))
        ),

        // --- 1. Quick create wizard ---
        {
            trigger: navSection("Submit Expense Claim"),
            content: markup(_t(
                "Open <b>Submit Expense Claim</b> to create a new claim in a single dialog."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='expense_category_id']",
            content: markup(_t(
                "Choose the <b>Category</b> — if it is a Mileage category, " +
                "the fields switch automatically to distance × rate per km."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='employee_id']",
            content: markup(_t("Confirm the <b>Employee</b> who owns the claim (defaults to yourself).")),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='expense_date']",
            content: markup(_t("Set the <b>Date</b> the expense was incurred.")),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='description'] input",
            content: markup(_t("Enter the expense <b>Description</b>.")),
            run: "edit " + _t("Client Visit - Transportation - OD19 Demo"),
        },
        {
            trigger: ".o_field_widget[name='analytic_account_id']",
            content: markup(_t(
                "Select an <b>Analytic Account</b> (required) to allocate this expense's " +
                "cost to a project or department."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='total_amount']",
            content: markup(_t(
                "The <b>Total</b> is computed automatically from the amount, or from " +
                "distance × rate for Mileage."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='submit_now']",
            content: markup(_t(
                "Tick <b>Submit Now</b> to submit for approval after creating, " +
                "or untick it to keep a draft first."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: "footer button[special='cancel']",
            content: markup(_t(
                "Click <b>Cancel</b> here to walk through the steps without creating real " +
                "demo data (the <b>Submit Claim</b> button creates and submits a real claim)."
            )),
            tooltipPosition: "top",
            run: "click",
        },

        // --- 2. My Expenses kanban ---
        {
            trigger: navSection("My Expense Claims"),
            content: markup(_t("Open <b>My Expense Claims</b> to see all your claims.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_kanban_view",
            content: markup(_t(
                "Each card is one claim, grouped by <b>Status</b> and showing " +
                "the employee, the owner and an approval hint."
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_kanban_view",
            content: markup(_t(
                "The <b>Expense Claim portal</b> tour is complete! Submit a claim through " +
                "the wizard, then track your own status from <b>My Expense Claims</b>."
            )),
            run: "click",
        },
    ],
});
