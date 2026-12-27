/**
 * OD19 Field Hints — Readiness Indicator (§8.3)
 * หลักการ: แสดง "สถานะความพร้อม" ระดับ Form (มุม header) และระดับ Line (ต่อแถว o2m)
 *  - 5 สถานะ: Ready (เขียว) · Warning (เหลือง) · Error (แดง) ·
 *             Waiting for Review (ฟ้า) · Missing Info (ส้ม)
 *  - ผู้ใช้เห็นจากหน้าหลักว่ารายการใดมีปัญหา โดยไม่ต้องเปิดทีละรายการ
 *  - ใช้เฉพาะ form view (รวม wizard) และไม่ใช่เมนู Settings — ตาม required_ux
 *  - ถ้าปิดสวิตช์ readiness ใน Settings จะไม่แสดงอะไรเลย (silence)
 */
import { _t } from "@web/core/l10n/translation";
import { session } from "@web/session";
import { patch } from "@web/core/utils/patch";
import { FormStatusIndicator } from "@web/views/form/form_status_indicator/form_status_indicator";
import { ListRenderer } from "@web/views/list/list_renderer";
import { isScopedFieldUX } from "./od19_field_hints";

// ไอคอนต่อสถานะ (§9): ✓ ready · ⚠ warning · ✕ error · ◌ waiting · ⧗ missing
const ICONS = {
    ready: "\u2713",
    warning: "\u26a0",
    error: "\u2715",
    waiting: "\u25cc",
    missing: "\u29d7",
};

// ป้ายข้อความ (EN msgid → แปลใน th.po)
const LABELS = {
    ready: () => _t("Ready"),
    warning: () => _t("Warning"),
    error: () => _t("Error"),
    waiting: () => _t("Waiting for Review"),
    missing: () => _t("Missing Info"),
};

// ชนิดฟิลด์ที่ค่า 0/ว่าง ถือว่า "มีค่า" (ไม่นับเป็น missing) — เหมือน Record._checkValidity
const NON_EMPTY_TYPES = new Set(["boolean", "float", "integer", "monetary"]);

/** อ่าน config readiness จาก session (คืน null เมื่อปิด) */
function readinessConfig() {
    const config = session.od19_field_hints;
    if (!config || !config.enabled) {
        return null;
    }
    const readiness = config.readiness;
    if (!readiness || !readiness.enabled) {
        return null;
    }
    return readiness;
}

/** ฟิลด์นี้ว่างอยู่หรือไม่ — ตามชนิดของ field (ใช้ logic เดียวกับ Record._checkValidity) */
function isMissingValue(record, name) {
    const type = (record.fields[name] || {}).type;
    const value = record.data[name];
    if (NON_EMPTY_TYPES.has(type)) {
        return false;
    }
    if (type === "html") {
        return !value || value.length === 0;
    }
    if (type === "one2many" || type === "many2many") {
        return !value || !value.count;
    }
    return !value;
}

/** รายชื่อฟิลด์บังคับที่ยังว่างของ record (ไม่แก้ state ของ record) */
function missingRequiredFields(record) {
    const names = [];
    const activeFields = record.activeFields || {};
    for (const name in activeFields) {
        let required = false;
        let invisible = false;
        try {
            required = record._isRequired(name);
            invisible = record._isInvisible(name);
        } catch {
            required = false;
        }
        if (!required || invisible) {
            continue;
        }
        if (isMissingValue(record, name)) {
            names.push(name);
        }
    }
    return names;
}

function fieldLabel(record, name) {
    return (record.fields[name] && record.fields[name].string) || name;
}

/**
 * สร้างออบเจ็กต์สถานะ — title/aria ใช้เป็น text alternative ให้ screen reader
 * @param {string} key สถานะ 1 ใน 5
 * @param {string} detail รายละเอียด (เช่น ชื่อฟิลด์ที่ขาด)
 */
function makeState(key, detail = "") {
    const label = LABELS[key]();
    return {
        key,
        icon: ICONS[key],
        label,
        detail,
        title: detail ? `${label}: ${detail}` : label,
    };
}

/** สถานะ Waiting/Warning จาก state_map ที่ตั้งไว้ (model → {field, values}) */
function configuredState(record, readiness) {
    const map = (readiness.state_map || {})[record.resModel];
    if (!map || !map.field) {
        return null;
    }
    const value = record.data[map.field];
    const mapped = map.values && map.values[value];
    return mapped && ICONS[mapped] ? mapped : null;
}

/**
 * คำนวณสถานะความพร้อมของ record (§8.3)
 * ลำดับความสำคัญ: Error → Waiting/Warning (config) → Missing → Ready
 * คืน null เมื่อปิดการใช้งาน (ไม่แสดงอะไร)
 */
export function computeReadiness(record) {
    if (!record) {
        return null;
    }
    const readiness = readinessConfig();
    if (!readiness) {
        return null;
    }
    // 1) Error — ฟิลด์ที่ framework ตรวจว่าไม่ผ่าน
    if (record._invalidFields && record._invalidFields.size) {
        return makeState("error");
    }
    // 2) Waiting / Warning — ตาม state_map
    const mapped = configuredState(record, readiness);
    if (mapped) {
        return makeState(mapped);
    }
    // 3) Missing — ฟิลด์บังคับที่ยังว่าง
    const missing = missingRequiredFields(record);
    if (missing.length) {
        const labels = missing.map((name) => fieldLabel(record, name)).join(", ");
        return makeState("missing", labels);
    }
    // 4) Ready
    return makeState("ready");
}

// ---- Form-level badge (มุม header) ------------------------------------------
patch(FormStatusIndicator.prototype, {
    get od19Readiness() {
        const root = this.props.model && this.props.model.root;
        if (!root || !isScopedFieldUX(this.env, root.resModel)) {
            return null;
        }
        return computeReadiness(root);
    },
});

// ---- Line-level status (ต่อแถว o2m) -----------------------------------------
patch(ListRenderer.prototype, {
    get od19ShowReadiness() {
        const list = this.props.list;
        if (!list || !list.resModel) {
            return false;
        }
        return Boolean(readinessConfig()) && isScopedFieldUX(this.env, list.resModel);
    },

    od19Readiness(record) {
        return computeReadiness(record);
    },
});
