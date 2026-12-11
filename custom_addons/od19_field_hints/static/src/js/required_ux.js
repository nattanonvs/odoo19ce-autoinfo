/**
 * OD19 Field Hints — Required field UX (minimal)
 * หลักการ: silence = ไม่บังคับ · เฉพาะช่องบังคับที่ยังว่างเท่านั้นที่ได้สัญญาณภาพ
 *  - ป้าย "บังคับ" ใต้ Field Label เฉพาะช่องบังคับ 2 สถานะ (ยังว่าง=แดง / กรอกแล้ว=จาง)
 *  - ช่องบังคับที่ยังว่าง = เส้นใต้สีแบรนด์
 *  - ตัวบ่งชี้จำนวนช่องว่างบนแท็บ notebook (จาง ๆ)
 *  - Save-validation dialog ระบุช่องที่ยังว่าง + คลิก jump + flash
 * ไม่มี: ป้าย "ไม่บังคับ", chip "จำเป็น n/N", สีเขียว "ถูกต้อง"
 */
import { Component, xml } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { session } from "@web/session";
import { patch } from "@web/core/utils/patch";
import { Field, fieldVisualFeedback } from "@web/views/fields/field";
import { FormLabel } from "@web/views/form/form_label";
import { Notebook } from "@web/core/notebook/notebook";
import { Record } from "@web/model/relational_model/record";
import { Dialog } from "@web/core/dialog/dialog";
import { isScopedFieldUX } from "./od19_field_hints";

function isEnabled() {
    const config = session.od19_field_hints;
    return Boolean(config && config.enabled && config.required_ux);
}

/** ช่องว่างหรือไม่ — ใช้ isEmpty ของ widget ก่อน ถ้าไม่มีจึงตรวจจากค่าจริง */
function isFieldEmpty(field, record, name) {
    try {
        if (field && "isEmpty" in field) {
            return Boolean(field.isEmpty(record, name));
        }
    } catch {
        // ตกไปตรวจจากค่าจริงด้านล่าง
    }
    const value = record.data[name];
    return value === false || value === "" || value == null;
}

// ---- สถานะของช่อง (บน .o_field_widget) --------------------------------------
patch(Field.prototype, {
    get classNames() {
        const classNames = super.classNames;
        if (!isEnabled() || !isScopedFieldUX(this.env, this.props.record.resModel)) {
            return classNames;
        }
        // เฉพาะช่องบังคับที่แก้ไขได้ (boolean ไม่ต้องเน้น)
        if (
            classNames.o_required_modifier &&
            !classNames.o_readonly_modifier &&
            this.type !== "boolean"
        ) {
            const empty = isFieldEmpty(this.field, this.props.record, this.props.name);
            classNames.o_od19_fh_req_empty = empty;
            classNames.o_od19_fh_req_filled = !empty;
        }
        return classNames;
    },
});

// ---- สถานะของป้ายชื่อ (บน .o_form_label) ------------------------------
// เฉพาะช่องบังคับเท่านั้นที่ได้ป้าย "บังคับ" — ช่องไม่บังคับไม่มีป้ายอะไร (silence)
patch(FormLabel.prototype, {
    get className() {
        const className = super.className;
        if (!isEnabled() || !isScopedFieldUX(this.env, this.props.record.resModel)) {
            return className;
        }
        const { record, fieldName } = this.props;
        const fieldInfo = this.props.fieldInfo || {};
        const field = fieldInfo.field || {};
        const { required, readonly } = fieldVisualFeedback(
            field,
            record,
            fieldName,
            fieldInfo
        );
        if (!required || readonly) {
            return className;
        }
        const classes = className ? className.split(" ") : [];
        classes.push("o_od19_fh_lbl_req");
        const empty = isFieldEmpty(field, record, fieldName);
        classes.push(empty ? "o_od19_fh_lbl_empty" : "o_od19_fh_lbl_filled");
        return classes.join(" ");
    },
});

// ---- Notebook tab count (ตัวเลขจาง ๆ บนแท็บที่มีช่องบังคับว่าง) ------------
patch(Notebook.prototype, {
    setup() {
        super.setup();
        this.pageCounts = {};
    },

    computeInvalidPages() {
        this.invalidPages = new Set();
        this.pageCounts = {};
        const root = this.env.model?.root;
        if (!root || !isScopedFieldUX(this.env, root.resModel)) {
            return;
        }
        for (const page of this.navItems) {
            let count = 0;
            for (const fieldName of page[1].fieldNames || []) {
                const fieldInfo = root.activeFields[fieldName];
                if (!fieldInfo) {
                    continue;
                }
                // activeFields[name] เป็น active field descriptor ที่ไม่มี .field (widget descriptor)
                const field = fieldInfo.field || {};
                const { required, readonly } = fieldVisualFeedback(field, root, fieldName, fieldInfo);
                if (!required || readonly) {
                    continue;
                }
                if (isFieldEmpty(field, root, fieldName)) {
                    count += 1;
                }
            }
            if (count > 0) {
                this.invalidPages.add(page[0]);
                this.pageCounts[page[0]] = count;
            }
        }
    },
});

// ---- Save-validation dialog ระบุช่องที่ยังว่าง -----------------------------
function getFieldGroupTitle(fieldName) {
    const el = document.querySelector(`.o_field_widget[name="${fieldName}"]`);
    if (!el) {
        return _t("General information");
    }
    // หา group separator ที่ใกล้ที่สุด
    const group = el.closest(".o_group");
    if (group) {
        const sep = group.querySelector(":scope > .o_horizontal_separator");
        if (sep && sep.textContent.trim()) {
            return sep.textContent.trim();
        }
    }
    // หา notebook page ที่อยู่
    const pane = el.closest(".o_notebook_content .tab-pane");
    if (pane) {
        const notebook = pane.closest(".o_notebook");
        if (notebook) {
            const panes = [...notebook.querySelectorAll(".o_notebook_content .tab-pane")];
            const idx = panes.indexOf(pane);
            const links = notebook.querySelectorAll(".o_notebook_headers .nav-link");
            if (links[idx]) {
                const txt = links[idx].textContent.trim();
                if (txt) return txt;
            }
        }
    }
    return _t("General information");
}

function buildMissingGroups(record) {
    const names = [...(record._unsetRequiredFields || [])];
    if (!names.length) {
        return [];
    }
    const groups = new Map();
    for (const fieldName of names) {
        const meta = record.fields[fieldName];
        const label = (meta && meta.string) || fieldName;
        const title = getFieldGroupTitle(fieldName);
        if (!groups.has(title)) {
            groups.set(title, []);
        }
        groups.get(title).push({ name: fieldName, label });
    }
    return [...groups.entries()].map(([title, fields]) => ({ title, fields }));
}

class MissingFieldsDialog extends Component {
    static template = xml`
        <Dialog title="this.dialogTitle" size="'md'" contentClass="'o_od19_fh_save_dialog'" footer="true">
            <t t-set-slot="header">
                <span class="o_od19_fh_dialog_ic">!</span>
                <span t-esc="this.dialogTitle"/>
            </t>
            <t t-set-slot="default">
                <p t-esc="this.missingMessage"/>
                <t t-foreach="props.groups" t-as="group" t-key="group.title">
                    <div class="o_od19_fh_miss_grp">
                        <span class="o_od19_fh_miss_grp_ttl"><t t-esc="group.title"/></span>
                        <div>
                            <t t-foreach="group.fields" t-as="f" t-key="f.name">
                                <button class="o_od19_fh_miss_btn" t-on-click="() => this.jump(f.name)">
                                    <t t-esc="f.label"/>
                                </button>
                            </t>
                        </div>
                    </div>
                </t>
            </t>
            <t t-set-slot="footer">
                <button class="btn btn-secondary" t-on-click="() => this.props.close()" t-esc="this.closeLabel"/>
                <button class="btn btn-primary" t-on-click="() => this.jumpFirst()" t-esc="this.firstLabel"/>
            </t>
        </Dialog>
    `;
    static components = { Dialog };
    static props = {
        groups: { type: Array },
        total: { type: Number },
        close: { type: Function },
    };

    get dialogTitle() {
        return _t("Cannot save yet");
    }

    get missingMessage() {
        return _t(
            "There are still %(count)s required field(s) not filled in — please complete them before saving.",
            { count: this.props.total }
        );
    }

    get closeLabel() {
        return _t("Close");
    }

    get firstLabel() {
        return _t("Go to first empty field");
    }

    jump(fieldName) {
        this.props.close();
        const el = document.querySelector(`.o_field_widget[name="${fieldName}"]`);
        if (el) {
            el.scrollIntoView({ behavior: "smooth", block: "center" });
            el.classList.remove("o_od19_fh_flash");
            void el.offsetWidth;
            el.classList.add("o_od19_fh_flash");
            setTimeout(() => el.classList.remove("o_od19_fh_flash"), 1400);
        }
    }

    jumpFirst() {
        const first = this.props.groups[0]?.fields[0];
        if (first) {
            this.jump(first.name);
        } else {
            this.props.close();
        }
    }
}

patch(Record.prototype, {
    _displayInvalidFieldNotification() {
        if (!isEnabled() || !isScopedFieldUX(this.model?.env, this.resModel)) {
            return super._displayInvalidFieldNotification();
        }
        const groups = buildMissingGroups(this);
        const total = groups.reduce((sum, g) => sum + g.fields.length, 0);
        if (!total) {
            return super._displayInvalidFieldNotification();
        }
        const close = this.model.dialog.add(MissingFieldsDialog, { groups, total });
        return close;
    },
});
