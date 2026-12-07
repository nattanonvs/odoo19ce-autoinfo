/** @odoo-module **/

import { registry } from "@web/core/registry";

/**
 * OD19 Service Center — Department theme scope
 *
 * The menu engine injects a `sc_dept` key into each window action's context
 * (see `od19.sc.menu.node._materialize_action`). This service mirrors that key
 * on <body> as `data-sc-dept` so the generated theme CSS can scope each
 * department's design tokens (see `od19.sc.template._build_theme_css`).
 */
function applyDepartmentScope(action) {
    const dept = (action && action.context && action.context.sc_dept) || "";
    if (dept) {
        document.body.dataset.scDept = dept;
    } else {
        delete document.body.dataset.scDept;
    }
}

registry.category("services").add("od19_sc_dept_scope", {
    start(env) {
        env.bus.addEventListener("ACTION_MANAGER:UPDATE", ({ detail: info }) => {
            applyDepartmentScope(info && info.componentProps && info.componentProps.action);
        });
    },
});
