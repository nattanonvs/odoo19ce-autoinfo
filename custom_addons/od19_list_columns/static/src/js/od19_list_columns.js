/** @odoo-module **/

import { onWillStart } from "@odoo/owl";
import { getCurrencyRates } from "@web/core/currency";
import { patch } from "@web/core/utils/patch";
import { getFieldFromRegistry } from "@web/views/fields/field";
import { makeActiveField } from "@web/model/relational_model/utils";
import { ListController } from "@web/views/list/list_controller";
import { ListRenderer } from "@web/views/list/list_renderer";
import {
    ColumnManager,
    od19GetSelection,
    od19SetSelection,
} from "./column_manager";

/** ธงกำกับ activeField ที่ถูกเพิ่มแบบไดนามิกโดยโมดูลนี้ */
const DYNAMIC_FLAG = "isOd19Dynamic";

patch(ListController, {
    components: {
        ...ListController.components,
        ColumnManager,
    },
});

patch(ListController.prototype, {
    setup() {
        super.setup();
        this.od19Selected = od19GetSelection(this.props.resModel, this.od19ViewId);
    },

    get od19ViewId() {
        return (this.env.config && this.env.config.viewId) || 0;
    },

    /** สร้าง fields/activeFields ส่วนเพิ่มจากรายชื่อคอลัมน์ที่ผู้ใช้เลือก */
    od19BuildExtraFields(names) {
        const fields = {};
        const activeFields = {};
        for (const name of names || []) {
            const meta = this.props.fields[name];
            if (!meta) {
                continue;
            }
            fields[name] = meta;
            const activeField = makeActiveField({});
            activeField[DYNAMIC_FLAG] = true;
            activeFields[name] = activeField;
        }
        return { fields, activeFields };
    },

    get modelParams() {
        const params = super.modelParams;
        this.od19Selected = od19GetSelection(this.props.resModel, this.od19ViewId);
        const { fields, activeFields } = this.od19BuildExtraFields(this.od19Selected);
        const config = params.config;
        config.fields = { ...config.fields, ...fields };
        config.activeFields = { ...config.activeFields, ...activeFields };
        return params;
    },

    getExportableFields() {
        const result = super.getExportableFields();
        const seen = new Set(result.map((field) => field.name));
        const extra = (this.od19Selected || [])
            .map((name) => this.props.fields[name])
            .filter((field) => field && !seen.has(field.name))
            .filter((field) => field.exportable !== false)
            .filter((field) => field.type !== "properties");
        return extra.length ? [...result, ...extra] : result;
    },

    /** อัปเดต config ของโมเดลให้ตรงกับรายชื่อคอลัมน์ที่เลือก (ก่อน reload) */
    od19RefreshModelConfig() {
        const config = this.model.config;
        const fields = { ...config.fields };
        const activeFields = { ...config.activeFields };
        for (const name of Object.keys(activeFields)) {
            if (activeFields[name] && activeFields[name][DYNAMIC_FLAG]) {
                delete activeFields[name];
                delete fields[name];
            }
        }
        const extra = this.od19BuildExtraFields(this.od19Selected);
        Object.assign(fields, extra.fields);
        Object.assign(activeFields, extra.activeFields);
        config.fields = fields;
        config.activeFields = activeFields;
    },

    /** เรียกจาก panel เมื่อกด "บันทึกเป็นของฉัน" */
    async od19ApplyColumns(names) {
        const normalized = (names || []).filter((name) => this.props.fields[name]);
        const saved = await this.orm.call("od19.list.column.pref", "set_columns", [
            this.props.resModel,
            this.od19ViewId,
            normalized,
        ]);
        const finalNames = Array.isArray(saved) ? saved : normalized;
        od19SetSelection(this.props.resModel, this.od19ViewId, finalNames);
        this.od19Selected = finalNames;
        this.od19RefreshModelConfig();
        await this.model.load();
        return finalNames;
    },
});

patch(ListRenderer.prototype, {
    setup() {
        super.setup();
        // ถ้ามีคอลัมน์ไดนามิกชนิด monetary ต้องมีอัตราแลกเปลี่ยนสำหรับ formatter
        // (guard เดิมของ core ตรวจเฉพาะคอลัมน์จาก arch)
        onWillStart(async () => {
            if (this.state.currencyRates) {
                return;
            }
            const { activeFields, fields } = this.props.list;
            const needsCurrencyRates = Object.keys(activeFields).some((name) => {
                if (!activeFields[name] || !activeFields[name][DYNAMIC_FLAG]) {
                    return false;
                }
                const field = fields[name];
                return field && field.type === "monetary";
            });
            if (needsCurrencyRates) {
                this.state.currencyRates = await getCurrencyRates();
            }
        });
    },

    /** ต่อท้ายคอลัมน์จาก arch ด้วยคอลัมน์ไดนามิกที่ผู้ใช้เลือก */
    processAllColumn(allColumns, list) {
        const columns = super.processAllColumn(allColumns, list);
        const existing = new Set(columns.map((column) => column.name));
        const dynamic = [];
        for (const name of Object.keys(list.activeFields)) {
            const activeField = list.activeFields[name];
            if (!activeField || !activeField[DYNAMIC_FLAG] || existing.has(name)) {
                continue;
            }
            const field = list.fields[name];
            if (!field) {
                continue;
            }
            dynamic.push(this.od19MakeColumn(name, field));
        }
        return dynamic.length ? [...columns, ...dynamic] : columns;
    },

    /** สร้าง column object ให้มี property ครบตามที่ renderer/Field ต้องใช้ */
    od19MakeColumn(name, field) {
        return {
            id: `od19_${name}`,
            name,
            string: field.string,
            label: field.string,
            type: "field",
            // Field (web.Field) อ่าน fieldInfo.field เพื่อคำนวณ classNames/isEmpty
            // จึงต้องแนบ field class จาก registry มิฉะนั้นจะ crash
            field: getFieldFromRegistry(field.type, undefined, "list"),
            options: {},
            attrs: {},
            decorations: {},
            required: "False",
            readonly: "False",
            invisible: "False",
            column_invisible: "False",
            hasLabel: true,
            onChange: false,
            forceSave: false,
            context: "{}",
            optional: false,
        };
    },
});
