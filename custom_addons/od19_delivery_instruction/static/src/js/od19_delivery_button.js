/** Smart Delivery stat-button widget for the Sales Order form.
 *
 * Reads the computed ``od19_delivery_summary_state`` and paints the button
 * (icon, colour, label) accordingly, plus the delivered/ordered progress
 * (e.g. "7/18"). The surrounding ``<button>`` in the view carries the click
 * and dispatches server-side via ``action_od19_delivery_smart``.
 */
import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

const STATE_CONFIG = {
    none: { icon: "fa-truck", color: "#6c757d", label: _t("Not Instructed") },
    draft: { icon: "fa-file-text-o", color: "#6c757d", label: _t("Draft") },
    in_progress: { icon: "fa-truck", color: "#17a2b8", label: _t("In Progress") },
    partial: { icon: "fa-truck", color: "#f0ad4e", label: _t("Partially Delivered") },
    done: { icon: "fa-check-circle", color: "#28a745", label: _t("Fully Delivered") },
    hold: { icon: "fa-pause-circle", color: "#dc3545", label: _t("On Hold") },
    cancelled: { icon: "fa-times-circle", color: "#6c757d", label: _t("Cancelled") },
};

function formatQty(value) {
    return Number((value || 0).toFixed(2)).toString();
}

export class DeliveryButtonField extends Component {
    static template = "od19_delivery_instruction.DeliveryButton";
    static props = { ...standardFieldProps };

    get state() {
        return this.props.record.data[this.props.name] || "none";
    }

    get config() {
        return STATE_CONFIG[this.state] || STATE_CONFIG.none;
    }

    get progressText() {
        const ordered = this.props.record.data.od19_delivery_ordered_qty || 0;
        const done = this.props.record.data.od19_delivery_done_qty || 0;
        if (!ordered) {
            return "";
        }
        return `${formatQty(done)}/${formatQty(ordered)}`;
    }
}

export const deliveryButtonField = {
    component: DeliveryButtonField,
    displayName: _t("Delivery Button"),
    supportedTypes: ["selection"],
    additionalClasses: ["o_field_od19_delivery_button"],
    isEmpty: () => false,
    extractProps: () => ({}),
    fieldDependencies: [
        { name: "od19_delivery_ordered_qty", type: "float" },
        { name: "od19_delivery_done_qty", type: "float" },
    ],
};

registry.category("fields").add("od19_delivery_button", deliveryButtonField);
