// Len na testovanie v kontajneri a vo virtuálke; do hotového systému sa nedostane.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

const XML = `<node><interface name="os.yuto.Skuska">
  <method name="Js"><arg type="s" direction="in" name="kod"/><arg type="s" direction="out" name="vysledok"/></method>
</interface></node>`;

const pocka = ms => new Promise(r => GLib.timeout_add_once(GLib.PRIORITY_DEFAULT, ms, r));

class Ruky {
    constructor() {
        const seat = global.stage.context.get_backend().get_default_seat();
        this._mys = seat.create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
        this._klaves = seat.create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
    }

    async mys(x, y) {
        this._mys.notify_absolute_motion(GLib.get_monotonic_time(), x, y);
        await pocka(60);
    }

    async klik(x, y, tlacidlo = Clutter.BUTTON_PRIMARY) {
        await this.mys(x, y);
        this._mys.notify_button(GLib.get_monotonic_time(), tlacidlo, Clutter.ButtonState.PRESSED);
        await pocka(40);
        this._mys.notify_button(GLib.get_monotonic_time(), tlacidlo, Clutter.ButtonState.RELEASED);
        await pocka(80);
    }

    /** klikne na stred prvku */
    async naPrvok(a, tlacidlo) {
        const [x, y] = a.get_transformed_position();
        const [w, h] = a.get_transformed_size();
        await this.klik(x + w / 2, y + h / 2, tlacidlo);
    }

    async klaves(...mena) {
        const k = mena.map(m => Clutter[`KEY_${m}`]);
        for (const x of k) {
            this._klaves.notify_keyval(GLib.get_monotonic_time(), x, Clutter.KeyState.PRESSED);
            await pocka(15);
        }
        for (const x of k.reverse()) {
            this._klaves.notify_keyval(GLib.get_monotonic_time(), x, Clutter.KeyState.RELEASED);
            await pocka(15);
        }
        await pocka(80);
    }

    async pis(text) {
        for (const z of text) {
            const k = Clutter.unicode_to_keysym(z.codePointAt(0));
            this._klaves.notify_keyval(GLib.get_monotonic_time(), k, Clutter.KeyState.PRESSED);
            this._klaves.notify_keyval(GLib.get_monotonic_time(), k, Clutter.KeyState.RELEASED);
            await pocka(8);
        }
        await pocka(120);
    }
}

function najdi(koren, podmienka, von = []) {
    if (!koren.visible)
        return von;
    if (podmienka(koren))
        von.push(koren);
    koren.get_children().forEach(d => najdi(d, podmienka, von));
    return von;
}

export default class Skuska {
    enable() {
        global.context.unsafe_mode = true;
        this._ruky ??= new Ruky();
        const pomoc = {
            ruky: this._ruky, pocka, Main, St, Clutter, Gio, GLib, global,
            yuto: () => Main.extensionManager.lookup('yuto@yuto.os')?.stateObj,
            trieda: (t, koren = global.stage) => najdi(koren, a => a.has_style_class_name?.(t)),
            text: (s, koren = global.stage) => najdi(koren, a => (a instanceof St.Label || a instanceof St.Button) && (a.text ?? a.label) === s),
        };
        this._dbus = Gio.DBusExportedObject.wrapJSObject(XML, {
            JsAsync: ([kod], inv) => {
                const F = Object.getPrototypeOf(async () => {}).constructor;
                Promise.resolve().then(() => new F(...Object.keys(pomoc), kod)(...Object.values(pomoc)))
                    .then(v => inv.return_value(new GLib.Variant('(s)', [JSON.stringify(v) ?? ''])))
                    .catch(e => inv.return_value(new GLib.Variant('(s)', [`CHYBA ${e}\n${e.stack}`])));
            },
        });
        this._dbus.export(Gio.DBus.session, '/os/yuto/Skuska');
    }

    disable() {
        this._dbus.unexport();
    }
}
