/** Smart Billing stat-button widget for the Sales Order form.
 *
 * Companion of ``od19_delivery_button``: reads the computed
 * ``od19_billing_summary_state`` and paints the Billing Request button with a
 * matching icon, colour and label, plus the number of active requests. The
 * surrounding ``<button>`` (name="action_od19_create_billing_request") owns
 * the click and still creates the request server-side.
 */
import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

const STATE_CONFIG = {
    none: { icon: "fa-file-text-o", color: "#6c757d", label: _t("Billing Request") },
    draft: { icon: "fa-file-text-o", color: "#17a2b8", label: _t("Billing: Draft") },
    submitted: { icon: "fa-hourglass-half", color: "#f0ad4e", label: _t("Awaiting Billing") },
    invoiced: { icon: "fa-check-circle", color: "#28a745", label: _t("Invoiced") },
};

export class BillingButtonField extends Component {
    static template = "od19_billing_request.BillingButton";
    static props = { ...standardFieldProps };

    get state() {
        return this.props.record.data[this.props.name] || "none";
    }

    get config() {
        return STATE_CONFIG[this.state] || STATE_CONFIG.none;
    }

    get countText() {
        const count = this.props.record.data.od19_billing_request_count || 0;
        return count ? String(count) : "";
    }
}

export const billingButtonField = {
    component: BillingButtonField,
    displayName: _t("Billing Button"),
    supportedTypes: ["selection"],
    additionalClasses: ["o_field_od19_billing_button"],
    isEmpty: () => false,
    extractProps: () => ({}),
    fieldDependencies: [{ name: "od19_billing_request_count", type: "integer" }],
};

registry.category("fields").add("od19_billing_button", billingButtonField);
