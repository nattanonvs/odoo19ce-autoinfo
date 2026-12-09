/**
 * OD19 Field Hints — Required field UX
 * เสริมสัญญาณภาพให้ "ช่องที่ต้องกรอก (Required)":
 *  - จุดแดง • นำหน้าป้ายชื่อช่องบังคับ + ป้าย "ไม่บังคับ" สำหรับช่องที่ไม่บังคับ
 *  - ช่องบังคับที่ยังว่าง = พื้นเหลืองอำพัน + แถบด้านซ้ายสีอำพัน
 *  - ช่องบังคับที่กรอกแล้ว = แถบด้านซ้ายสีเขียว + เครื่องหมายถูกหลังป้ายชื่อ
 *  - ชิปความคืบหน้า "จำเป็น n/N" บนแถบเครื่องมือของฟอร์ม
 */
import { Component, onMounted, onWillUnmount, useState, xml } from "@odoo/owl";
import { session } from "@web/session";
import { patch } from "@web/core/utils/patch";
import { Field, fieldVisualFeedback } from "@web/views/fields/field";
import { FormController } from "@web/views/form/form_controller";
import { FormLabel } from "@web/views/form/form_label";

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
        if (!isEnabled()) {
            return classNames;
        }
        // เฉพาะช่องบังคับที่แก้ไขได้ (boolean ไม่ต้องเน้นพื้น)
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

// ---- สถานะของป้ายชื่อ (บน .o_form_label) -----------------------------------
patch(FormLabel.prototype, {
    get className() {
        const className = super.className;
        if (!isEnabled()) {
            return className;
        }
        const { record, fieldName } = this.props;
        const field = this.props.fieldInfo && this.props.fieldInfo.field;
        const { required, readonly } = fieldVisualFeedback(
            field,
            record,
            fieldName,
            this.props.fieldInfo || {}
        );
        if (readonly) {
            return className;
        }
        const classes = className ? className.split(" ") : [];
        if (required) {
            classes.push("o_od19_fh_lbl_req");
            if (!isFieldEmpty(field, record, fieldName)) {
                classes.push("o_od19_fh_lbl_done");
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
        return isEnabled() && Boolean(record && record.isInEdition) && this.state.total > 0;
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
