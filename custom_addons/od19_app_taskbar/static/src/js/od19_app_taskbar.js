/**
 * OD19 App Taskbar
 * ----------------
 * แถบไอคอนแอปแบบ "Taskbar ของ Windows" ตรึงไว้ด้านล่างของ Web Client
 * ผู้ใช้ปักหมุด (pin) แอปที่ใช้บ่อยไว้บนแถบได้เอง และรายการที่ปักหมุดจะถูก
 * เก็บแยกตามผู้ใช้ในฟิลด์ res.users.od19_taskbar_apps
 *
 * mount point: registry "main_components" (ไม่แตะ Odoo core)
 */

import { browser } from "@web/core/browser/browser";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";

import { Component, onWillDestroy, onWillStart, useEffect, useState } from "@odoo/owl";

const HIDDEN_KEY = "od19_app_taskbar.hidden";
const OPACITY_KEY = "od19_app_taskbar.opacity";
const BODY_CLASS = "o_od19_taskbar_present";
const DEFAULT_OPACITY = 95;
const MIN_OPACITY = 30;

/** อ่านระดับความทึบ (%) จาก localStorage แล้วจำกัดค่าให้อยู่ระหว่าง MIN_OPACITY ถึง 100 */
function clampOpacity(raw) {
    const value = Number.parseInt(raw, 10);
    if (Number.isNaN(value)) {
        return DEFAULT_OPACITY;
    }
    return Math.min(100, Math.max(MIN_OPACITY, value));
}

export class Od19AppTaskbar extends Component {
    static template = "od19_app_taskbar.Taskbar";
    static props = {};

    setup() {
        this.menuService = useService("menu");
        this.orm = useService("orm");

        this.state = useState({
            pinnedKeys: [],
            allAppsOpen: false,
            search: "",
            hidden: browser.localStorage.getItem(HIDDEN_KEY) === "1",
            opacity: clampOpacity(browser.localStorage.getItem(OPACITY_KEY)),
            tick: 0,
        });

        onWillStart(async () => {
            await this.loadPinned();
        });

        // โหลดรายการแอปใหม่ / เปลี่ยนแอปปัจจุบัน -> สั่ง render ใหม่
        const onMenusChanged = () => this.state.tick++;
        this.env.bus.addEventListener("MENUS:APP-CHANGED", onMenusChanged);
        onWillDestroy(() => this.env.bus.removeEventListener("MENUS:APP-CHANGED", onMenusChanged));

        // เว้นพื้นที่ด้านล่างของหน้าจอเท่าความสูงแถบ เพื่อไม่ให้ทับเนื้อหา
        useEffect(
            () => {
                document.body.classList.toggle(BODY_CLASS, !this.state.hidden);
                return () => document.body.classList.remove(BODY_CLASS);
            },
            () => [this.state.hidden]
        );
        onWillDestroy(() => document.body.classList.remove(BODY_CLASS));
    }

    // ------------------------------------------------------------------ data

    get allApps() {
        return this.menuService.getApps();
    }

    keyOf(app) {
        return app.xmlid || String(app.id);
    }

    isPinned(app) {
        return this.state.pinnedKeys.includes(this.keyOf(app));
    }

    isCurrent(app) {
        const current = this.menuService.getCurrentApp();
        return Boolean(current) && current.id === app.id;
    }

    get pinnedApps() {
        const byKey = new Map(this.allApps.map((app) => [this.keyOf(app), app]));
        return this.state.pinnedKeys.map((key) => byKey.get(key)).filter(Boolean);
    }

    get filteredApps() {
        const query = this.state.search.trim().toLowerCase();
        const apps = this.allApps;
        if (!query) {
            return apps;
        }
        return apps.filter((app) => (app.name || "").toLowerCase().includes(query));
    }

    /** ส่งระดับความโปร่งแสงให้ CSS ผ่าน custom property --o_od19_tb_alpha (0..1) */
    get rootStyle() {
        return `--o_od19_tb_alpha:${(this.state.opacity / 100).toFixed(2)}`;
    }

    // --------------------------------------------------------------- actions

    async loadPinned() {
        let keys = [];
        try {
            const [record] = await this.orm.read("res.users", [user.userId], ["od19_taskbar_apps"]);
            const raw = record && record.od19_taskbar_apps;
            if (raw) {
                const parsed = JSON.parse(raw);
                if (Array.isArray(parsed)) {
                    keys = parsed.filter((key) => typeof key === "string" || typeof key === "number");
                }
            }
        } catch (error) {
            console.error("OD19 App Taskbar: โหลดรายการแอปที่ปักหมุดไม่สำเร็จ", error);
        }
        this.state.pinnedKeys = keys;
    }

    async persist() {
        try {
            await this.orm.write("res.users", [user.userId], {
                od19_taskbar_apps: JSON.stringify(this.state.pinnedKeys),
            });
        } catch (error) {
            console.error("OD19 App Taskbar: บันทึกรายการแอปที่ปักหมุดไม่สำเร็จ", error);
        }
    }

    async togglePin(app) {
        const key = this.keyOf(app);
        const index = this.state.pinnedKeys.indexOf(key);
        if (index === -1) {
            this.state.pinnedKeys.push(key);
        } else {
            this.state.pinnedKeys.splice(index, 1);
        }
        await this.persist();
    }

    async unpin(app) {
        const index = this.state.pinnedKeys.indexOf(this.keyOf(app));
        if (index !== -1) {
            this.state.pinnedKeys.splice(index, 1);
            await this.persist();
        }
    }

    openApp(app) {
        this.state.allAppsOpen = false;
        if (app.actionID) {
            this.menuService.selectMenu(app);
        }
    }

    toggleAllApps() {
        this.state.allAppsOpen = !this.state.allAppsOpen;
        if (!this.state.allAppsOpen) {
            this.state.search = "";
        }
    }

    setSearch(ev) {
        this.state.search = ev.target.value;
    }

    setOpacity(ev) {
        this.state.opacity = clampOpacity(ev.target.value);
        browser.localStorage.setItem(OPACITY_KEY, String(this.state.opacity));
    }

    toggleHidden() {
        this.state.hidden = !this.state.hidden;
        browser.localStorage.setItem(HIDDEN_KEY, this.state.hidden ? "1" : "0");
        // ยืด/หดแถบ -> เก็บพาเนลเลือก/ปักหมุดแอปกลับอัตโนมัติ
        if (this.state.allAppsOpen) {
            this.state.allAppsOpen = false;
            this.state.search = "";
        }
    }
}

registry.category("main_components").add("od19_app_taskbar.Taskbar", {
    Component: Od19AppTaskbar,
});
