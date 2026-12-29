// YUTO OS: prostredie pre dvoch. Tento súbor len skladá časti; čo ktorá robí, je v jej vlastnom súbore.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import St from 'gi://St';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

import {Praca, System} from './praca.js';
import {Plochy} from './plochy.js';
import {Lista} from './lista.js';
import {Zadanie} from './zadanie.js';
import {Pauza} from './pauza.js';
import {Dok} from './dok.js';
import {Povolenie} from './povolenie.js';
import {Zamok} from './zamok.js';
import {zvuk} from './nastroje.js';

const XML = `<node><interface name="os.yuto.Shell">
  <method name="UkazZadanie"><arg type="as" direction="in" name="subory"/></method>
  <method name="UkazZadanieV"><arg type="s" direction="in" name="projekt"/><arg type="s" direction="in" name="text"/></method>
  <method name="UkazTah"/>
  <method name="Pauza"/>
  <method name="Zvuk"><arg type="s" direction="in" name="meno"/></method>
  <property name="Projekt" type="s" access="read"/>
</interface></node>`;

/** Všetko, čo patrí na odomknutú plochu. */
class Plocha {
    constructor(praca, system) {
        const cast = {praca, system};
        cast.plochy = this.plochy = new Plochy(praca);
        cast.zadanie = this.zadanie = new Zadanie(cast);
        cast.pauza = this.pauza = new Pauza(cast);
        cast.lista = this.lista = new Lista(cast);
        this.dok = new Dok(cast);
        this._praca = praca;
        praca.connectObject('udalost', (_p, druh) => zvuk(druh === 'zlyhalo' ? 'dialog-warning' : druh), this);
        this._nastavenia = new Gio.Settings({schema_id: 'os.yuto.Shell'});
        const {NORMAL, OVERVIEW, POPUP} = Shell.ActionMode;
        for (const [meno, urob] of [
            ['zadanie', () => this.zadanie.prepni()],
            ['pauza', () => this.pauza.prepni()],
            ['na-tahu', () => this.lista.tah.prepni()],
        ])
            Main.wm.addKeybinding(meno, this._nastavenia, Meta.KeyBindingFlags.IGNORE_AUTOREPEAT, NORMAL | OVERVIEW | POPUP, urob);
    }

    destroy() {
        for (const k of ['zadanie', 'pauza', 'na-tahu'])
            Main.wm.removeKeybinding(k);
        this._praca.disconnectObject(this);
        for (const c of [this.dok, this.lista, this.pauza, this.zadanie, this.plochy])
            c.destroy();
    }
}

export default class Yuto extends Extension {
    enable() {
        // okná, prehľad aj všetko nižšie sa hýbe o tretinu kratšie než v GNOME; kto animácie vypne v nastaveniach, nemá ich vôbec
        St.Settings.get().slow_down_factor = 2 / 3;
        this._praca = new Praca();
        this._system = new System();
        this._zamok = new Zamok(this._praca);
        this._povolenie = new Povolenie();
        if (Main.layoutManager._startingUp)
            this._rovnoNaPlochu();
        Main.sessionMode.connectObject('updated', () => this._rezim(), this);
        this._rezim();
        const cesta = () => this._plocha?.plochy.cesta ?? '';
        this._dbus = Gio.DBusExportedObject.wrapJSObject(XML, {
            get Projekt() {
                return cesta();
            },
            UkazZadanie: subory => this._plocha?.zadanie.otvor(subory),
            UkazZadanieV: (projekt, text) => this._plocha?.zadanie.otvor([], {projekt, text}),
            UkazTah: () => this._plocha?.lista.tah.otvor(),
            Pauza: () => this._plocha?.pauza.prepni(),
            Zvuk: meno => zvuk(meno),
        });
        this._dbus.export(Gio.DBus.session, '/os/yuto/Shell');
    }

    /** Po prihlásení sa ide rovno na plochu, nie do prehľadu okien. */
    _rovnoNaPlochu() {
        const lm = Main.layoutManager;
        const uzSaOtvara = Main.overview.visible;       // Shell stihol prehľad začať otvárať skôr, než sa načítal tento doplnok
        Main.sessionMode.hasOverview = false;
        if (uzSaOtvara)
            lm.uiGroup.opacity = 0;
        lm.connectObject('startup-complete', () => {
            Main.sessionMode.hasOverview = true;
            if (!uzSaOtvara)
                return;
            const odkry = () => lm.uiGroup.ease({opacity: 255, duration: 260, mode: Clutter.AnimationMode.EASE_OUT_QUAD});
            Main.overview.hide();
            if (Main.overview.visible)
                Main.overview.connectObject('hidden', () => (Main.overview.disconnectObject(this), odkry()), this);
            else
                odkry();
        }, this);
    }

    _rezim() {
        const ano = Main.sessionMode.hasWindows && !Main.sessionMode.isLocked && !Main.sessionMode.isGreeter;
        if (ano && !this._plocha) {
            this._plocha = new Plocha(this._praca, this._system);
        } else if (!ano && this._plocha) {
            this._plocha.destroy();
            this._plocha = null;
        }
    }

    disable() {
        // beží aj na zamknutej obrazovke (unlock-dialog), aby ukázala, či Claude na niečo čaká
        St.Settings.get().slow_down_factor = 1;
        this._dbus.unexport();
        this._dbus = null;
        Main.sessionMode.disconnectObject(this);
        Main.layoutManager.disconnectObject(this);
        Main.overview.disconnectObject(this);
        Main.layoutManager.uiGroup.opacity = 255;
        this._plocha?.destroy();
        this._plocha = null;
        this._povolenie.destroy();
        this._zamok.destroy();
        this._system.destroy();
        this._praca.destroy();
    }
}
