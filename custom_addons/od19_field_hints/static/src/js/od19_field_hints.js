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
 * กติกา: ใช้ override ก่อน ถ้าไม่มีให้ใช้ required (สำคัญ:) หรือฟิลด์สำคัญ (auto)
 * หาก allFields = true จะคืนค่า auto hint สำหรับทุกฟิลด์ (ใช้สำหรับ hint ใต้ช่อง)
 * คืนค่า null เมื่อฟิลด์ไม่เข้าเงื่อนไข
 */
export function buildHint(config, model, name, fieldType, required, allFields = false) {
    if (!config || !config.enabled) {
        return null;
    }
    const isCustom = (config.custom_models || []).includes(model);
    if (!isCustom && !config.apply_core) {
        return null;
    }
    const override = config.overrides && config.overrides[model] && config.overrides[model][name];
    const important = ((config.important && config.important[model]) || []).includes(name);
    if (!override && !required && !important && !allFields) {
        return null;
    }
    const auto = (config.auto && config.auto[fieldType]) || config.default;
    const kind = override ? override.kind : required ? "warning" : auto[0];
    const body = override ? override.text : auto[1];
    const prefix = (config.prefixes && config.prefixes[kind]) || "";
    return `${prefix} ${body}`.trim();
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
            const meta = record.fields[this.props.name];
            const hint = buildHint(
                session.od19_field_hints,
                record.resModel,
                this.props.name,
                this.type,
                Boolean(meta && meta.required)
            );
            if (hint) {
                props.placeholder = hint;
            }
        }
        return props;
    },

    /** ข้อความตัวอย่างใต้ช่องกรอก — เปิด-ปิดด้วย setting example_hints */
    get hintText() {
        const config = session.od19_field_hints;
        if (!config || !config.enabled || !config.example_hints) {
            return null;
        }
        if (!isScopedFieldUX(this.env, this.props.record.resModel)) {
            return null;
        }
        const record = this.props.record;
        const meta = record.fields[this.props.name];
        return buildHint(
            config,
            record.resModel,
            this.props.name,
            this.type,
            Boolean(meta && meta.required),
            true
        );
    },
});
