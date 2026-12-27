import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils, navSection } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 Project Document Sequence Tour
 *
 * Explains the department / salesperson based Job (project) numbering added by
 * od19_project_document_sequence:
 *  - od19_project_type ("Project Type"): Job / Preventive Maintenance /
 *    Service / Sales — picks the sequence prefix.
 *  - od19_sale_person_id ("Salesperson"): its initials are inserted before the
 *    2-digit year of the generated job number.
 *
 * Format examples:
 *  - Job         : JB (dept) + initials + 26 (year) + -0001  e.g. JBNV26-0001
 *  - PM          : PMB + initials + 26 + -0001               e.g. PMBNV26-0001
 *  - Service     : SB  + initials + 26 + -0001               e.g. SBNV26-0001
 *  - Sales       : S   + initials + 26 + -0001               e.g. SNV26-0001
 *
 * The two fields are injected before `user_id` in project.edit_project
 * (views/project_project_views.xml).
 *
 * App root menu xmlid used by this tour: `project.menu_main_pm`
 * (odoo/addons/project/views/project_menus.xml -> menuitem id="menu_main_pm").
 */
registry.category("web_tour.tours").add("od19_project_document_sequence_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "project.menu_main_pm",
            markup(_t("Let's explore the automatic <b>Job No.</b> numbering by department and salesperson in the <b>Project</b> app."))
        ),
        {
            trigger: navSection("Projects"),
            content: markup(_t("Open the <b>Projects</b> menu to see all projects.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_switch_view.o_list",
            content: markup(_t("Switch to the <b>List</b> view to see project details more easily.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "This is the project list — the <b>Job No.</b> column is generated automatically " +
                "from the project type, department and salesperson initials. Open any project to see " +
                "the fields that control it."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_list_renderer .o_data_row:first td.o_data_cell[name='name']",
            content: markup(_t("Open the first project for details.")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='od19_project_type']",
            content: markup(_t(
                "<b>Project Type</b> — selects the project type: <b>Job</b> (JB/JT/JI/JD), " +
                "<b>Preventive Maintenance</b> (PMB/PMT/PMI/PMD), <b>Service</b> (SB/ST/SI/SD) " +
                "or <b>Sales</b> (S) — it determines the prefix of the job number."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='od19_sale_person_id']",
            content: markup(_t(
                "<b>Salesperson</b> — the salesperson's initials are inserted before the 2-digit year " +
                "of the job number, for example the initials <b>NV</b> combined with the department " +
                "code JB and the year 26 give <b>JBNV26-0001</b>."
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        ...stepUtils.discardForm(),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "Automatic job numbering tour complete! The format is " +
                "<b>Type prefix + Department</b> + <b>Salesperson initials</b> + <b>Year (2 digits)</b> + <b>Running number</b>, " +
                "e.g. JBNV26-0001 (Job), PMBNV26-0001 (PM), SBNV26-0001 (Service), SNV26-0001 (Sales)."
            )),
            run: "click",
        },
    ],
});
