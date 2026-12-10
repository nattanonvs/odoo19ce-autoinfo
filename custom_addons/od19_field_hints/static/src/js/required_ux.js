/**
 * OD19 Field Hints — Required field UX (v4)
 * ตาม mockup od19_form_ux_mockup_v4.html:
 *  - ป้าย "บังคับ" ใต้ Field Label 3 สถานะ (เทาแดง / เทาเข้มพื้นเทา / เขียว)
 *  - ป้าย "ไม่บังคับ" สำหรับช่องไม่บังคับ
 *  - ช่องบังคับที่ยังว่าง = เส้นใต้สีแบรนด์ (ไม่มีพื้นเหลือง)
 *  - ตัวบ่งชี้แท็บ = พื้นเทาแดง + ตัวเลขเทาแดง (หายเมื่อกรอกครบ)
 *  - ชิป "จำเป็น n/N" มุมขวาบน
 *  - Save-validation dialog ระบุช่องที่ยังว่าง + คลิก jump + flash
 */
import { Component, onMounted, onWillUnmount, useState, xml } from "@odoo/owl";
import { session } from "@web/session";
import { patch } from "@web/core/utils/patch";
import { Field, fieldVisualFeedback } from "@web/views/fields/field";
import { FormController } from "@web/views/form/form_controller";
import { FormLabel } from "@web/views/form/form_label";
import { Notebook } from "@web/core/notebook/notebook";
import { Record } from "@web/model/relational_model/record";
import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";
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

// ---- สถานะของป้ายชื่อ (บน .o_form_label) 3 สถานะ ---------------------------
patch(FormLabel.prototype, {
    get className() {
        const className = super.className;
        if (!isEnabled() || !isScopedFieldUX(this.env, this.props.record.resModel)) {
            return className;
        }
        const { record, fieldName } = this.props;
        const fieldInfo = this.props.fieldInfo || {};
        // fieldInfo.field ไม่มีในทุกบริบท (เช่น active field descriptor) — กันไว้ไม่ให้ส่ง undefined เข้า fieldVisualFeedback
        const field = fieldInfo.field || {};
        const { required, readonly, invalid } = fieldVisualFeedback(
            field,
            record,
            fieldName,
            fieldInfo
        );
        if (readonly) {
            return className;
        }
        const classes = className ? className.split(" ") : [];
        if (required) {
            classes.push("o_od19_fh_lbl_req");
            const empty = isFieldEmpty(field, record, fieldName);
            if (empty) {
                classes.push("o_od19_fh_lbl_empty");
            } else if (invalid) {
                classes.push("o_od19_fh_lbl_data");
            } else {
                classes.push("o_od19_fh_lbl_ok");
            }
        } else {
            classes.push("o_od19_fh_lbl_opt");
        }
        return classes.join(" ");
    },
});

// ---- ชิปความคืบหน้า "จำเป็น n/N" -------------------------------------------
export class RequiredProgress extends Component {
    static template = xml`
        <div class="o_od19_fh_progress" t-att-class="{ 'o_od19_fh_progress_ok': isComplete, 'd-none': !visible }">
            <span class="o_od19_fh_progress_ring"/>
            <span>จำเป็น <b><t t-esc="state.filled"/>/<t t-esc="state.total"/></b></span>
            <span t-if="state.total > state.filled" class="o_od19_fh_progress_badge">เหลือ <t t-esc="state.total - state.filled"/></span>
        </div>
    `;
    static props = {
        model: Object,
    };

    setup() {
        this.state = useState({ total: 0, filled: 0 });
        this._raf = null;
        this._observer = null;
        this._schedule = () => {
            if (this._raf) {
                return;
            }
            this._raf = requestAnimationFrame(() => {
                this._raf = null;
                this.recount();
            });
        };
        onMounted(() => {
            this.recount();
            const root = this.container();
            if (root) {
                this._observer = new MutationObserver(this._schedule);
                this._observer.observe(root, {
                    subtree: true,
                    childList: true,
                    attributes: true,
                    attributeFilter: ["class", "style"],
                });
            }
        });
        onWillUnmount(() => {
            if (this._observer) {
                this._observer.disconnect();
                this._observer = null;
            }
            if (this._raf) {
                cancelAnimationFrame(this._raf);
                this._raf = null;
            }
        });
    }

    get isComplete() {
        return this.state.total > 0 && this.state.filled >= this.state.total;
    }

    get visible() {
        const record = this.props.model.root;
        if (!record || !isEnabled() || !isScopedFieldUX(this.env, record.resModel)) {
            return false;
        }
        return Boolean(record.isInEdition) && this.state.total > 0;
    }

    container() {
        return this.el ? this.el.closest(".o_form_view_container") : null;
    }

    recount() {
        const root = this.container();
        if (!root) {
            return;
        }
        const widgets = root.querySelectorAll(
            ".o_field_widget.o_required_modifier:not(.o_readonly_modifier)"
        );
        let total = 0;
        let filled = 0;
        for (const widget of widgets) {
            // ข้ามฟิลด์ที่ซ้อนอยู่ใน field widget อื่น (เช่น เซลล์ใน o2m/m2m)
            const parent = widget.parentElement;
            if (parent && parent.closest(".o_field_widget")) {
                continue;
            }
            total += 1;
            if (!widget.classList.contains("o_od19_fh_req_empty")) {
                filled += 1;
            }
        }
        this.state.total = total;
        this.state.filled = filled;
    }
}

// ลงทะเบียน component ให้ template web.FormView เรียกใช้ได้
patch(FormController, {
    components: {
        ...FormController.components,
        RequiredProgress,
    },
});

// ---- Notebook tab count (พื้นเทาแดง + ตัวเลข) ------------------------------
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
        return "ข้อมูลทั่วไป";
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
    return "ข้อมูลทั่วไป";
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
        <Dialog title="'ยังไม่สามารถบันทึกได้'" size="'md'" contentClass="'o_od19_fh_save_dialog'" footer="true">
            <t t-set-slot="header">
                <span class="o_od19_fh_dialog_ic">!</span>
                <span>ยังไม่สามารถบันทึกได้</span>
            </t>
            <t t-set-slot="default">
                <p>พบช่องที่ต้องกรอกแต่ยังไม่ได้กรอกอีก <b><t t-esc="props.total"/></b> ช่อง — กรุณากรอกให้ครบก่อนบันทึก</p>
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
                <button class="btn btn-secondary" t-on-click="() => this.props.close()">ปิด</button>
                <button class="btn btn-primary" t-on-click="() => this.jumpFirst()">ไปที่ช่องแรกที่ว่าง</button>
            </t>
        </Dialog>
    `;
    static components = { Dialog };
    static props = {
        groups: { type: Array },
        total: { type: Number },
        close: { type: Function },
    };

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
