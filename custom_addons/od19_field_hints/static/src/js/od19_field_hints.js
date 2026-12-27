import { session } from "@web/session";
import { patch } from "@web/core/utils/patch";
import { Field } from "@web/views/fields/field";

/**
 * ขอบเขตการแสดงผล: แสดงเฉพาะ "form view" (รวม wizard form) เท่านั้น
 * — ไม่แสดงใน list / kanban / view อื่น ๆ
 */
export function inScopedFormView(env) {
    return env?.config?.viewType === "form";
}

/** โมเดลในกลุ่มการตั้งค่า (เมนู Settings = res.config.settings) — ต้องไม่แสดง UX */
export function isSettingsModel(resModel) {
    return typeof resModel === "string" && resModel.startsWith("res.config");
}

/** อยู่ในขอบเขตที่ควรแสดง UX ของโมดูลหรือไม่ (form/wizard และไม่ใช่เมนู Settings) */
export function isScopedFieldUX(env, resModel) {
    return inScopedFormView(env) && !isSettingsModel(resModel);
}

/**
 * คำนวณข้อความ hint ของฟิลด์หนึ่ง ๆ
 * กติกา (minimal): คืนค่า hint เฉพาะฟิลด์ที่มีการ override เองเท่านั้น
 * — ไม่สร้าง auto hint สำหรับช่องบังคับ/ทุกช่อง (ลดความเยอะของข้อความ)
 * คืนค่า null เมื่อฟิลด์ไม่มี override
 */
export function buildHint(config, model, name) {
    if (!config || !config.enabled) {
        return null;
    }
    const override = config.overrides && config.overrides[model] && config.overrides[model][name];
    if (!override) {
        return null;
    }
    const prefix = (config.prefixes && config.prefixes[override.kind]) || "";
    return `${prefix} ${override.text}`.trim();
}

patch(Field.prototype, {
    get fieldComponentProps() {
        const props = super.fieldComponentProps;
        // แสดงเฉพาะใน form/wizard และไม่ใช่เมนู Settings
        if (!isScopedFieldUX(this.env, this.props.record.resModel)) {
            return props;
        }
        // เฉพาะช่องที่แก้ไขได้ และ widget รองรับ placeholder และยังว่างอยู่
        if (!props.readonly && "placeholder" in props && !props.placeholder) {
            const record = this.props.record;
            const hint = buildHint(
                session.od19_field_hints,
                record.resModel,
                this.props.name
            );
            if (hint) {
                props.placeholder = hint;
            }
        }
        return props;
    },

    /** ข้อความตัวอย่างใต้ช่องกรอก — เปิด-ปิดด้วย setting example_hints (เฉพาะฟิลด์ที่ override) */
    get hintText() {
        const config = session.od19_field_hints;
        if (!config || !config.enabled || !config.example_hints) {
            return null;
        }
        if (!isScopedFieldUX(this.env, this.props.record.resModel)) {
            return null;
        }
        const record = this.props.record;
        return buildHint(
            config,
            record.resModel,
            this.props.name
        );
    },
});
