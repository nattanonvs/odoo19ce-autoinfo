/**
 * OD19 App Taskbar
 * ----------------
 * แถบไอคอนแอปแบบ "Taskbar ของ Windows" ตรึงไว้ด้านล่างของ Web Client
 * ผู้ใช้ปักหมุด (pin) แอปที่ใช้บ่อยไว้บนแถบได้เอง และรายการที่ปักหมุดจะถูก
 * เก็บแยกตามผู้ใช้ในฟิลด์ res.users.od19_taskbar_apps
 *
 * นอกจากนี้ยังมี "ช่องค้นหาข้อมูล" ชิดขวาสุดของแถบ ซึ่งค้นหาเฉพาะข้อมูลที่อยู่
 * ในเมนูปัจจุบันเท่านั้น (ไม่ค้นข้ามเมนู) โดยอ่านขอบเขตการค้นหาจากโมเดล
 * od19.taskbar.search.scope / od19.taskbar.search.scope.line
 *
 * mount point: registry "main_components" (ไม่แตะ Odoo core)
 */

import { browser } from "@web/core/browser/browser";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";

import {
    Component,
    onWillDestroy,
    onWillStart,
    useEffect,
    useRef,
    useState,
} from "@odoo/owl";

const HIDDEN_KEY = "od19_app_taskbar.hidden";
const OPACITY_KEY = "od19_app_taskbar.opacity";
const SEARCH_MODE_KEY = "od19_app_taskbar.searchmode";
const BODY_CLASS = "o_od19_taskbar_present";
const DEFAULT_OPACITY = 95;
const MIN_OPACITY = 30;

const SEARCH_SCOPE_MODEL = "od19.taskbar.search.scope";
const SEARCH_DEBOUNCE_MS = 350;
const MIN_TERM_LEN = 2;

/** อ่านระดับความทึบ (%) จาก localStorage แล้วจำกัดค่าให้อยู่ระหว่าง MIN_OPACITY ถึง 100 */
function clampOpacity(raw) {
    const value = Number.parseInt(raw, 10);
    if (Number.isNaN(value)) {
        return DEFAULT_OPACITY;
    }
    return Math.min(100, Math.max(MIN_OPACITY, value));
}

/** อ่านรูปแบบช่องค้นหาที่จดจำไว้ (inline = ฝังบนแถบ, expand = ปุ่มขยาย) */
function readSearchMode() {
    const mode = browser.localStorage.getItem(SEARCH_MODE_KEY);
    return mode === "expand" ? "expand" : "inline";
}

export class Od19AppTaskbar extends Component {
    static template = "od19_app_taskbar.Taskbar";
    static props = {};

    setup() {
        this.menuService = useService("menu");
        this.orm = useService("orm");
        this.actionService = useService("action");

        this.expandInputRef = useRef("expandInput");

        this.state = useState({
            pinnedKeys: [],
            allAppsOpen: false,
            search: "",
            hidden: browser.localStorage.getItem(HIDDEN_KEY) === "1",
            opacity: clampOpacity(browser.localStorage.getItem(OPACITY_KEY)),
            tick: 0,
            // --- ช่องค้นหาข้อมูล ---
            dataMode: readSearchMode(),
            expandOpen: false,
            dataOpen: false,
            dataQuery: "",
            searching: false,
            searchToken: 0,
            scopes: [],
            scopeId: null,
            scopeMenuOpen: false,
            groups: [],
            activeIndex: -1,
        });

        onWillStart(async () => {
            await this.loadPinned();
        });

        // โหลดรายการแอปใหม่ / เปลี่ยนแอปปัจจุบัน -> สั่ง render ใหม่ + ล้างขอบเขตเดิม
        const onMenusChanged = () => {
            this.state.tick++;
            this.state.scopes = [];
            this.state.scopeId = null;
            this.state.groups = [];
            this.state.activeIndex = -1;
        };
        this.env.bus.addEventListener("MENUS:APP-CHANGED", onMenusChanged);
        onWillDestroy(() => this.env.bus.removeEventListener("MENUS:APP-CHANGED", onMenusChanged));

        // ปิดดรอปดาวน์ขอบเขตเมื่อคลิกที่อื่น
        const onDocClick = () => {
            if (this.state.scopeMenuOpen) {
                this.state.scopeMenuOpen = false;
            }
        };
        document.addEventListener("click", onDocClick);
        onWillDestroy(() => document.removeEventListener("click", onDocClick));

        // โฟกัสช่องค้นหาเมื่อเปิดโหมดขยาย
        useEffect(
            () => {
                if (this.state.expandOpen && this.expandInputRef.el) {
                    this.expandInputRef.el.focus();
                }
            },
            () => [this.state.expandOpen]
        );

        onWillDestroy(() => clearTimeout(this._searchTimer));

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

    // ------------------------------------------------------ data-search view

    get currentApp() {
        return this.menuService.getCurrentApp() || null;
    }

    get currentAppXmlid() {
        const app = this.currentApp;
        return (app && app.xmlid) || false;
    }

    get currentAppName() {
        const app = this.currentApp;
        return (app && app.name) || false;
    }

    get scopeLabel() {
        const scope = this.state.scopes.find((s) => s.id === this.state.scopeId);
        return scope ? scope.name : "—";
    }

    /** รวมผลลัพธ์ทุกกลุ่มเป็นแถวเดียว เพื่อรองรับการเลื่อนด้วยคีย์บอร์ด */
    get flatResults() {
        return this.state.groups.flatMap((group) => group.items);
    }

    isActive(item) {
        const current = this.flatResults[this.state.activeIndex];
        return Boolean(current) && current.model === item.model && current.id === item.id;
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
        if (this.state.allAppsOpen) {
            this.closeDataSearch();
        } else {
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
        this.closeDataSearch();
    }

    // ---------------------------------------------------------- data search

    /** สลับรูปแบบช่องค้นหา (ฝังบนแถบ ↔ ปุ่มขยาย) */
    toggleSearchMode() {
        this.state.dataMode = this.state.dataMode === "inline" ? "expand" : "inline";
        browser.localStorage.setItem(SEARCH_MODE_KEY, this.state.dataMode);
        if (this.state.dataMode === "expand") {
            this.state.expandOpen = false;
        }
        this.closeDataSearch();
    }

    openExpandSearch() {
        this.state.expandOpen = true;
        this.state.dataOpen = true;
    }

    onDataFocus() {
        this.state.dataOpen = true;
        if (!this.state.scopes.length) {
            this.loadScopes();
        }
        if (this.state.dataQuery.trim().length >= MIN_TERM_LEN) {
            this.runDataSearch();
        }
    }

    onDataInput(ev) {
        this.state.dataQuery = ev.target.value;
        this.state.dataOpen = true;
        this.state.activeIndex = -1;
        this.scheduleDataSearch();
    }

    onDataKeydown(ev) {
        if (ev.key === "Escape") {
            ev.stopPropagation();
            this.closeDataSearch();
            return;
        }
        const results = this.flatResults;
        if (!results.length) {
            return;
        }
        if (ev.key === "ArrowDown") {
            ev.preventDefault();
            this.state.activeIndex = (this.state.activeIndex + 1) % results.length;
        } else if (ev.key === "ArrowUp") {
            ev.preventDefault();
            this.state.activeIndex = (this.state.activeIndex - 1 + results.length) % results.length;
        } else if (ev.key === "Enter") {
            ev.preventDefault();
            const item = results[this.state.activeIndex >= 0 ? this.state.activeIndex : 0];
            if (item) {
                this.openResult(item);
            }
        }
    }

    clearDataQuery() {
        this.state.dataQuery = "";
        this.state.groups = [];
        this.state.activeIndex = -1;
        this.state.searching = false;
        clearTimeout(this._searchTimer);
        if (this.expandInputRef.el) {
            this.expandInputRef.el.value = "";
        }
    }

    closeDataSearch() {
        clearTimeout(this._searchTimer);
        this.state.dataOpen = false;
        this.state.expandOpen = false;
        this.state.scopeMenuOpen = false;
        this.state.dataQuery = "";
        this.state.groups = [];
        this.state.activeIndex = -1;
        this.state.searching = false;
    }

    /** ตัดคำค้นแบบ debounce — ไม่ยิง query ถี่เกินไป */
    scheduleDataSearch() {
        clearTimeout(this._searchTimer);
        const term = this.state.dataQuery.trim();
        if (term.length < MIN_TERM_LEN) {
            this.state.groups = [];
            this.state.searching = false;
            return;
        }
        this.state.searching = true;
        this._searchTimer = setTimeout(() => this.runDataSearch(), SEARCH_DEBOUNCE_MS);
    }

    async loadScopes() {
        try {
            const result = await this.orm.call(SEARCH_SCOPE_MODEL, "od19_get_scopes", [], {
                app_xmlid: this.currentAppXmlid,
                app_name: this.currentAppName,
            });
            this.state.scopes = result.scopes || [];
            const fallback = this.state.scopes.length ? this.state.scopes[0].id : null;
            this.state.scopeId = result.default_id || fallback;
        } catch (error) {
            console.error("OD19 App Taskbar: โหลดขอบเขตการค้นหาไม่สำเร็จ", error);
            this.state.scopes = [];
            this.state.scopeId = null;
        }
    }

    async runDataSearch() {
        const term = this.state.dataQuery.trim();
        if (term.length < MIN_TERM_LEN) {
            this.state.groups = [];
            this.state.searching = false;
            return;
        }
        const token = ++this.state.searchToken;
        this.state.searching = true;
        try {
            const result = await this.orm.call(SEARCH_SCOPE_MODEL, "od19_search", [], {
                term,
                scope_id: this.state.scopeId || false,
                app_xmlid: this.currentAppXmlid,
                app_name: this.currentAppName,
            });
            if (token !== this.state.searchToken) {
                return;
            }
            this.state.groups = result.groups || [];
            this.state.activeIndex = -1;
        } catch (error) {
            if (token === this.state.searchToken) {
                this.state.groups = [];
            }
            console.error("OD19 App Taskbar: ค้นหาข้อมูลไม่สำเร็จ", error);
        } finally {
            if (token === this.state.searchToken) {
                this.state.searching = false;
            }
        }
    }

    toggleScopeMenu() {
        this.state.scopeMenuOpen = !this.state.scopeMenuOpen;
    }

    setScope(scopeId) {
        if (this.state.scopeId === scopeId) {
            this.state.scopeMenuOpen = false;
            return;
        }
        this.state.scopeId = scopeId;
        this.state.scopeMenuOpen = false;
        this.state.activeIndex = -1;
        if (this.state.dataQuery.trim().length >= MIN_TERM_LEN) {
            this.runDataSearch();
        }
    }

    openResult(item) {
        this.actionService.doAction({
            type: "ir.actions.act_window",
            res_model: item.model,
            res_id: item.id,
            views: [[false, "form"]],
            target: "current",
            name: item.name,
        });
        this.closeDataSearch();
    }
}

registry.category("main_components").add("od19_app_taskbar.Taskbar", {
    Component: Od19AppTaskbar,
});
