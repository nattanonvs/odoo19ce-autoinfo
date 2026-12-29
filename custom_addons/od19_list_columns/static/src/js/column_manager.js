/** @odoo-module **/

import { Component, reactive, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { session } from "@web/session";

/**
 * ค่ารวมที่ฝั่ง server ส่งมาให้ครั้งเดียวตอนสร้าง session
 * (ดู models/ir_http.py -> session_info)
 */
const SESSION_CONFIG = session.od19_list_columns || {};
const SESSION_PREFS = SESSION_CONFIG.prefs || {};

/** เพดานจำนวนคอลัมน์ (ต้องตรงกับ MAX_COLUMNS ฝั่ง Python) */
export const OD19_MAX_COLUMNS = SESSION_CONFIG.max_columns || 40;

/** ชนิดฟิลด์ที่ไม่เหมาะจะทำเป็นคอลัมน์ใน list view */
const OD19_EXCLUDED_TYPES = ["properties", "binary", "image"];
const OD19_EXCLUDED_RELATIONS = ["one2many", "many2many"];

/**
 * store กลางของส่วนขยายคอลัมน์ (reactive เพื่อให้ panel อัปเดตตาม)
 * selection: { "<res_model>|<view_id>": [ชื่อฟิลด์, ...] }
 */
export const od19Store = reactive({ selection: {} });

export function od19ViewKey(resModel, viewId) {
    return `${resModel}|${viewId || 0}`;
}

/** ค่าเริ่มต้นที่บันทึกไว้ของผู้ใช้ (session) ถ้ามี ไม่งั้นเป็นรายการว่าง */
export function od19GetSelection(resModel, viewId) {
    const key = od19ViewKey(resModel, viewId);
    if (!(key in od19Store.selection)) {
        od19Store.selection[key] = [...(SESSION_PREFS[key] || [])];
    }
    return od19Store.selection[key];
}

export function od19SetSelection(resModel, viewId, names) {
    od19Store.selection[od19ViewKey(resModel, viewId)] = [...names];
}

/** ฟิลด์นี้ควรถูกเสนอให้เลือกเป็นคอลัมน์หรือไม่ */
export function od19IsEligibleField(field) {
    if (!field || !field.name || field.relatedPropertyField) {
        return false;
    }
    if (OD19_EXCLUDED_TYPES.includes(field.type)) {
        return false;
    }
    if (OD19_EXCLUDED_RELATIONS.includes(field.type)) {
        return false;
    }
    return true;
}

/**
 * ปุ่ม "คอลัมน์" + แผงจัดการคอลัมน์ที่แทรกอยู่ใน control panel (slot layout-actions)
 */
export class ColumnManager extends Component {
    static template = "od19_list_columns.ColumnManager";
    static props = {
        resModel: String,
        fields: Object,
        archInfo: Object,
        viewId: { type: [Number, Boolean], optional: true },
        onApply: Function,
    };

    setup() {
        this.notification = useService("notification");
        const initial = od19GetSelection(this.props.resModel, this.props.viewId);
        this.state = useState({
            open: false,
            filter: "",
            selection: Object.fromEntries(initial.map((name) => [name, true])),
        });
    }

    get labels() {
        return {
            button: _t("Columns"),
            title: _t("Manage columns"),
            search: _t("Search columns…"),
            shown: _t("Showing"),
            remove: _t("Remove"),
            all: _t("Show all"),
            reset: _t("Reset to default"),
            save: _t("Save as mine"),
            computed: _t("Computed"),
            empty: _t("No column matches your search"),
            legendStored: _t("Stored (fast)"),
            legendComputed: _t("Computed (slower)"),
            count: (n) => _t("%s column(s) shown", n),
            warnComputed: (name) =>
                _t(
                    '"%s" is a computed field — enabling it may slow down the view when several are shown.',
                    name
                ),
            warnMax: (n) => _t("You can add at most %s columns.", n),
        };
    }

    /** ชื่อคอลัมน์ที่มาจาก arch อยู่แล้ว (ล็อกไว้ ไม่ให้เลือกซ้ำ) */
    get archFieldNames() {
        const names = new Set();
        for (const column of this.props.archInfo.columns || []) {
            if (column.type === "field" && column.name) {
                names.add(column.name);
            }
        }
        return names;
    }

    /** ฟิลด์ทั้งหมดของโมเดลที่เลือกได้ (ยังไม่กรองด้วยคำค้น) */
    get allItems() {
        const arch = this.archFieldNames;
        const items = [];
        for (const name of Object.keys(this.props.fields)) {
            if (arch.has(name)) {
                continue;
            }
            const field = this.props.fields[name];
            if (!od19IsEligibleField(field)) {
                continue;
            }
            items.push({
                name,
                label: field.string || name,
                stored: field.store !== false,
            });
        }
        items.sort((a, b) => a.label.localeCompare(b.label));
        return items;
    }

    get groups() {
        const query = (this.state.filter || "").trim().toLowerCase();
        const items = this.allItems.filter(
            (item) =>
                !query ||
                item.label.toLowerCase().includes(query) ||
                item.name.toLowerCase().includes(query)
        );
        return [{ name: _t("Fields"), items }];
    }

    get hasVisibleItems() {
        return this.groups.some((group) => group.items.length);
    }

    get countLabel() {
        const arch = this.archFieldNames.size;
        const extra = Object.values(this.state.selection).filter(Boolean).length;
        return this.labels.count(arch + extra);
    }

    /** คอลัมน์ที่มาจาก arch เสมอ (แกะออกไม่ได้) ใช้แสดงเป็นชิปด้านบน */
    get baseColumns() {
        const items = [];
        for (const column of this.props.archInfo.columns || []) {
            if (column.type !== "field" || !column.name) {
                continue;
            }
            const field = this.props.fields[column.name];
            items.push({
                name: column.name,
                label: (field && field.string) || column.string || column.name,
            });
        }
        return items;
    }

    /** ชิปสรุป "ที่กำลังแสดงอยู่" — arch ถอดไม่ได้, ที่เลือกเพิ่มถอดได้ */
    get shownItems() {
        const chips = this.baseColumns.map((col) => ({ ...col, removable: false }));
        const byName = new Map(this.allItems.map((item) => [item.name, item]));
        for (const name of this.selectedNames) {
            const item = byName.get(name);
            if (item) {
                chips.push({ name: item.name, label: item.label, removable: true });
            }
        }
        return chips;
    }

    /** คลิกชิปเพื่อถอดคอลัมน์ที่เลือกเพิ่มออก */
    onChip(chip) {
        if (chip && chip.removable) {
            this.state.selection[chip.name] = false;
        }
    }

    isOn(name) {
        return Boolean(this.state.selection[name]);
    }

    toggle(name) {
        if (this.state.selection[name]) {
            this.state.selection[name] = false;
            return;
        }
        const selected = Object.values(this.state.selection).filter(Boolean).length;
        if (selected >= OD19_MAX_COLUMNS) {
            this.notification.add(this.labels.warnMax(OD19_MAX_COLUMNS), { type: "warning" });
            return;
        }
        const field = this.props.fields[name];
        this.state.selection[name] = true;
        if (field && field.store === false) {
            this.notification.add(this.labels.warnComputed(field.string || name), {
                type: "warning",
            });
        }
    }

    get selectedNames() {
        return Object.keys(this.state.selection).filter((name) => this.state.selection[name]);
    }

    showAll() {
        const selection = {};
        for (const item of this.allItems.slice(0, OD19_MAX_COLUMNS)) {
            selection[item.name] = true;
        }
        this.state.selection = selection;
    }

    reset() {
        this.state.selection = {};
        this.state.filter = "";
    }

    togglePanel() {
        if (this.state.open) {
            this.closePanel();
            return;
        }
        const initial = od19GetSelection(this.props.resModel, this.props.viewId);
        this.state.selection = Object.fromEntries(initial.map((name) => [name, true]));
        this.state.filter = "";
        this.state.open = true;
    }

    closePanel() {
        this.state.open = false;
    }

    async save() {
        await this.props.onApply(this.selectedNames);
        this.state.open = false;
    }
}
