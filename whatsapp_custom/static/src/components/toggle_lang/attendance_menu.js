/* @odoo-module */


import { Component, useState } from "@odoo/owl";
import { Dropdown } from "@web/core/dropdown/dropdown";
import { DropdownItem } from "@web/core/dropdown/dropdown_item";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { session } from "@web/session";

export class ActivityMenu extends Component {
    static components = {Dropdown, DropdownItem};
    static props = [];
    static template = "odoo_logistics.toggle_lang";

    setup() {
        this.rpc = useService("rpc");
        this.ui = useState(useService("ui"));
        this.userService = useService("user");
        this.employee = false;
        this.state = useState({
            checkedIn: false,
            isDisplayed: false
        });
        this.action = useService("action");
    }

    async onClickChangeLang(lang_str) {
        await this.rpc("/web/dataset/call_kw/res.users/web_save", {
            method: "web_save",
            model: "res.users",
            args: [session.user_id, {lang: lang_str}],
            kwargs: {context: session.user_context, specification: {}}
        });
        localStorage.clear();
        sessionStorage.clear();
        var expires = new Date();
        expires.setTime(expires.getTime() - 1);
        document.cookie = "cache_key=value; expires=" + expires.toUTCString();
        this.action.doAction({
            type: 'ir.actions.client',
            tag: 'reload',
        });

    }
}

export const toggleLang = {
    Component: ActivityMenu,
};

registry
    .category("systray")
    .add("odoo_logistics.toggle_lang", toggleLang, { sequence: 102 });
