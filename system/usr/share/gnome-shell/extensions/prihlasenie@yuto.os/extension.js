// Prihlásenie na viacerých obrazovkách. Tapetu kreslí téma naraz cez celú plochu, takže by sa rozdelila medzi monitory;
// tu dostane každý vlastnú. Pri jednom monitore tento doplnok nerobí nič.
import St from 'gi://St';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

export default class Prihlasenie extends Extension {
    enable() {
        this._pozadia = [];
        Main.layoutManager.connectObject('monitors-changed', () => this._kresli(), this);
        this._kresli();
    }

    _kresli() {
        this._zmaz();
        const {monitors} = Main.layoutManager;
        const skupina = Main.screenShield?._lockDialogGroup;
        if (!skupina || monitors.length < 2)
            return;
        this._pozadia = monitors.map(m => new St.Widget({
            style_class: 'yuto-prihlasenie-pozadie', x: m.x, y: m.y, width: m.width, height: m.height,
        }));
        this._pozadia.forEach(p => skupina.insert_child_at_index(p, 0));
    }

    _zmaz() {
        this._pozadia.forEach(p => p.destroy());
        this._pozadia = [];
    }

    disable() {
        Main.layoutManager.disconnectObject(this);
        this._zmaz();
    }
}
