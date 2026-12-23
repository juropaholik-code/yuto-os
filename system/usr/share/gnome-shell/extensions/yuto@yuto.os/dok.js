// Dok: Zadanie a Na ťahu | aplikácie | všetky aplikácie a kôš. Keď naň zasahuje okno, uhne; spodný okraj ho vráti.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import Meta from 'gi://Meta';
import Mtk from 'gi://Mtk';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as Dash from 'resource:///org/gnome/shell/ui/dash.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

import {SUBORY, casovac, rad} from './nastroje.js';
import {preklad} from './jazyk.js';

const tr = preklad('dok');
const VELKOSTI = [52, 44, 36, 28];
const OKRAJ = 14;
const TERMINAL = 'os.yuto.Terminal.desktop';
const {CENTER} = Clutter.ActorAlign;

/** Ikona aplikácie, ktorá dáva prednosť oknám na ploche projektu, v ktorom práve si. */
const Ikona = GObject.registerClass(
class YutoIkona extends Dash.DashIcon {
    activate(tlacidloMysi) {
        const {app} = this;
        const plocha = global.workspace_manager.get_active_workspace();
        const stav = Clutter.get_current_event()?.get_state() ?? 0;
        const ine = tlacidloMysi === Clutter.BUTTON_MIDDLE || (stav & Clutter.ModifierType.CONTROL_MASK);
        const okna = app.get_windows().filter(w => w.located_on_workspace(plocha) && !w.skip_taskbar);
        if (app.id === SUBORY && !ine && !okna.length && this.plochy.otvorPriecinok()) {
            this.animateLaunch();
            Main.overview.hide();
            return;
        }
        if (ine || app.state !== Shell.AppState.RUNNING || Main.overview.visible && okna.length) {
            super.activate(tlacidloMysi);
            return;
        }
        if (!okna.length && app.can_open_new_window()) {
            this.animateLaunch();
            app.open_new_window(plocha.index());
        } else if (!okna.length) {
            app.activate();
        } else {
            const aktivne = global.display.focus_window;
            const i = okna.indexOf(aktivne);
            if (i >= 0 && okna.length === 1)
                aktivne.minimize();
            else
                Main.activateWindow(i >= 0 ? okna[okna.length - 1] : okna[0]);
        }
        Main.overview.hide();
    }

    zafarbi(claude) {
        this._dot[claude ? 'add_style_class_name' : 'remove_style_class_name']('claude');
    }
});

const Aplikacie = GObject.registerClass(
class YutoAplikacie extends Dash.Dash {
    _init(plochy) {
        super._init();
        this.plochy = plochy;
        this.set({y_align: CENTER, style_class: 'yuto-dok-aplikacie'});
        this.name = '';                 // pravidlá pre #dash patria pôvodnému doku
        this._background.hide();
        this._showAppsIcon.hide();
        this.ostatne = 4;
        this.claude = false;
    }

    _createAppItem(app) {
        const polozka = new Dash.DashItemContainer();
        const ikona = new Ikona(app);
        ikona.plochy = this.plochy;
        ikona.connect('menu-state-changed', (_i, otvorene) => {
            this._itemMenuStateChanged(polozka, otvorene);
            this.ponuka = otvorene;
            this.emit('icon-size-changed');
        });
        polozka.setChild(ikona);
        ikona.label_actor = null;
        polozka.setLabelText(app.get_name());
        ikona.icon.setIconSize(this.iconSize);
        ikona.zafarbi(this.claude && app.get_id() === TERMINAL);
        this._hookUpLabel(polozka, ikona);
        return polozka;
    }

    get ikony() {
        return this._box.get_children().filter(a => a.child?._delegate?.icon && !a.animatingOut).map(a => a.child._delegate);
    }

    _adjustIconSize() {
        const {ikony} = this;
        const volne = this._maxWidth / St.ThemeContext.get_for_stage(global.stage).scale_factor;
        const v = VELKOSTI.find(x => (ikony.length + this.ostatne) * (x + 12) + 80 <= volne) ?? VELKOSTI.at(-1);
        const zmena = v !== this.iconSize;
        this.iconSize = v;
        ikony.forEach(i => i.icon.setIconSize(v));
        if (this._separator)
            this._separator.height = v - 12;
        if (zmena)
            this.emit('icon-size-changed');
    }

    nastavClaude(ano) {
        this.claude = ano;
        this.ikony.forEach(i => i.zafarbi(ano && i.app.get_id() === TERMINAL));
    }
});

/** Tlačidlo v doku, ktoré nie je aplikácia. */
class Tlacidlo {
    constructor(dash, ikona, popis, urob) {
        this.ikona = new St.Icon({icon_name: ikona, icon_size: 52});
        this._vnutro = new St.Widget({layout_manager: new Clutter.BinLayout()});
        this._vnutro.add_child(this.ikona);
        this.tlacidlo = new St.Button({style_class: 'yuto-dok-tlacidlo', child: this._vnutro, can_focus: true, track_hover: true, button_mask: St.ButtonMask.PRIMARY | St.ButtonMask.SECONDARY});
        this.tlacidlo.connect('clicked', (_b, ktore) => urob(ktore));
        this.actor = new Dash.DashItemContainer();
        this.actor.setChild(this.tlacidlo);
        this.actor.setLabelText(popis);
        this.actor.show(false);
        dash._hookUpLabel(this.actor);
    }

    odznak(n) {
        if (!this._odznak) {
            this._odznak = new St.Label({style_class: 'yuto-odznak', x_align: Clutter.ActorAlign.END, y_align: Clutter.ActorAlign.START, x_expand: true, y_expand: true});
            this._odznak.clutter_text.x_align = CENTER;
            this._vnutro.add_child(this._odznak);
        }
        this._odznak.text = `${n}`;
        this._odznak.visible = n > 0;
    }
}

class Kos {
    constructor(dash) {
        this._subor = Gio.File.new_for_uri('trash:///');
        this.prvok = new Tlacidlo(dash, 'user-trash', tr('Kôš'), k => k === Clutter.BUTTON_SECONDARY ? this._ponuka() : this._otvor());
        try {
            this._sleduj = this._subor.monitor_directory(Gio.FileMonitorFlags.NONE, null);
            this._sleduj.connect('changed', () => this._zisti());
        } catch {
            // bez gvfs kôš len otvára Súbory
        }
        this._zisti();
    }

    _zisti() {
        this._subor.query_info_async('trash::item-count', Gio.FileQueryInfoFlags.NONE, GLib.PRIORITY_LOW, null, (f, r) => {
            try {
                this.pocet = f.query_info_finish(r).get_attribute_uint32('trash::item-count');
                this.prvok.ikona.icon_name = this.pocet ? 'user-trash-full' : 'user-trash';
            } catch {
                this.pocet = 0;
            }
        });
    }

    _otvor() {
        Main.overview.hide();
        Gio.AppInfo.launch_default_for_uri('trash:///', global.create_app_launch_context(0, -1));
    }

    _ponuka() {
        if (!this._menu) {
            this._menu = new PopupMenu.PopupMenu(this.prvok.tlacidlo, 0.5, St.Side.BOTTOM);
            this._menu.actor.hide();
            Main.uiGroup.add_child(this._menu.actor);
            this._spravca = new PopupMenu.PopupMenuManager(this.prvok.tlacidlo);
            this._spravca.addMenu(this._menu);
            this._menu.addAction(tr('Otvoriť kôš'), () => this._otvor(), 'folder-symbolic');
            this._vysypat = this._menu.addAction(tr('Vysypať kôš…'), () => {
                Gio.DBus.session.call('org.gnome.Nautilus', '/org/gnome/Nautilus/FileOperations2', 'org.gnome.Nautilus.FileOperations2', 'EmptyTrash',
                    new GLib.Variant('(ba{sv})', [true, {}]), null, Gio.DBusCallFlags.NONE, -1, null, null);
            }, 'user-trash-full-symbolic');
        }
        this._vysypat.setSensitive(!!this.pocet);
        this._menu.open();
    }

    destroy() {
        this._sleduj?.cancel();
        this._menu?.destroy();
    }
}

export class Dok {
    constructor(cast) {
        Object.assign(this, cast);          // praca, lista, zadanie
        this._nastavenia = new Gio.Settings({schema_id: 'os.yuto.Shell'});
        this._aplikacie = new Aplikacie(cast.plochy);
        const d = this._aplikacie;
        this._zadanie = new Tlacidlo(d, 'os.yuto.Zadanie', tr('Zadanie'), () => this.zadanie.prepni());
        this._tah = new Tlacidlo(d, 'os.yuto.NaTahu', tr('Na ťahu'), () => this.lista.tah.prepni());
        this._vsetky = new Tlacidlo(d, 'yuto-mriezka', tr('Všetky aplikácie'), () => this._ukazVsetky());
        this._kos = new Kos(d);
        const ciara = () => new St.Widget({style_class: 'yuto-dok-ciara', y_align: CENTER});
        this.actor = rad('yuto-dok', [this._zadanie.actor, this._tah.actor, ciara(), d, ciara(), this._vsetky.actor, this._kos.prvok.actor],
            {reactive: true, track_hover: true, name: 'yuto-dok'});
        this._okraj = new St.Widget({name: 'yuto-dok-okraj', reactive: true, track_hover: true});
        Main.layoutManager.addChrome(this.actor, {trackFullscreen: true});
        Main.layoutManager.addChrome(this._okraj, {trackFullscreen: true});
        Main.overview.dash.hide();

        this._skryty = false;
        this._okna = new Set();
        d.connectObject('icon-size-changed', () => this._velkost(), this);
        this.actor.connectObject('notify::width', () => this._umiestni(), 'notify::height', () => this._umiestni(), 'notify::hover', () => this._naplanuj(), this);
        this._okraj.connect('notify::hover', () => this._naplanuj(this._okraj.hover ? 60 : 350));
        Main.layoutManager.connectObject('monitors-changed', () => this._umiestni(), this);
        Main.overview.connectObject('showing', () => this._skontroluj(), 'hiding', () => this._naplanuj(0), this);
        global.window_manager.connectObject('map', () => this._naplanuj(), 'minimize', () => this._naplanuj(), 'unminimize', () => this._naplanuj(), 'destroy', () => this._naplanuj(), 'switch-workspace', () => this._naplanuj(0), this);
        global.display.connectObject('restacked', () => this._naplanuj(), 'window-created', (_d, w) => this._sleduj(w), 'grab-op-end', () => this._naplanuj(0), this);
        global.get_window_actors().forEach(a => this._sleduj(a.meta_window));
        this._nastavenia.connectObject('changed::dok', () => this._naplanuj(0), this);
        this.praca.connectObject('zmena', () => this._stav(), this);
        this._umiestni();
        this._stav();
        this._naplanuj(0);
    }

    _ukazVsetky() {
        if (Main.overview.visible && !Main.overview.animationInProgress) {
            const t = Main.overview.dash.showAppsButton;
            if (t.checked)
                Main.overview.hide();
            else
                t.checked = true;
        } else {
            Main.overview.showApps();
        }
    }

    _stav() {
        const {pocet, prace} = this.praca.stav;
        this._tah.odznak(pocet.caka);
        this._aplikacie.nastavClaude(prace.some(w => w.stav === 'pracuje' && w.karta));
    }

    _velkost() {
        for (const t of [this._zadanie, this._tah, this._vsetky, this._kos.prvok])
            t.ikona.icon_size = this._aplikacie.iconSize;
        this._naplanuj();
    }

    _sleduj(w) {
        if (this._okna.has(w))
            return;
        this._okna.add(w);
        w.connectObject('position-changed', () => this._naplanuj(), 'size-changed', () => this._naplanuj(), 'unmanaged', () => {
            this._okna.delete(w);
            w.disconnectObject(this);
        }, this);
    }

    get _mierka() {
        return St.ThemeContext.get_for_stage(global.stage).scale_factor;
    }

    _umiestni() {
        const m = Main.layoutManager.primaryMonitor;
        if (!m)
            return;
        this._aplikacie.setMaxSize(m.width - 40 * this._mierka, 80 * this._mierka);
        const [w, h] = this.actor.get_size();
        this.actor.set_position(Math.round(m.x + (m.width - w) / 2), m.y + m.height - h - OKRAJ * this._mierka);
        this._okraj.set_position(Math.round(m.x + (m.width - w) / 2), m.y + m.height - 2);
        this._okraj.set_size(w, 2);
        this._naplanuj();
    }

    _prekazka() {
        const [w, h] = this.actor.get_size();
        const dok = new Mtk.Rectangle({x: this.actor.x, y: this.actor.y, width: w, height: h});
        const plocha = global.workspace_manager.get_active_workspace();
        const druhy = [Meta.WindowType.NORMAL, Meta.WindowType.DIALOG, Meta.WindowType.MODAL_DIALOG, Meta.WindowType.UTILITY];
        return global.get_window_actors().some(({meta_window: o}) => o && druhy.includes(o.window_type) && !o.minimized && o.located_on_workspace(plocha) &&
            o.get_monitor() === Main.layoutManager.primaryIndex && dok.overlap(o.get_frame_rect()));
    }

    _naplanuj(ms = 120) {
        if (this._cas)
            GLib.source_remove(this._cas);
        this._cas = casovac(ms, () => {
            this._cas = 0;
            this._skontroluj();
        });
    }

    _skontroluj() {
        const rezim = this._nastavenia.get_string('dok');
        const drzi = Main.overview.visible && !Main.overview._hideInProgress || this.actor.hover || this._okraj.hover || this._aplikacie.ponuka || this._kos._menu?.isOpen;
        const skry = !drzi && (rezim === 'skryty' || rezim !== 'vzdy' && this._prekazka());
        if (skry === this._skryty)
            return;
        this._skryty = skry;
        this.actor.ease({
            translation_y: skry ? this.actor.height + OKRAJ * this._mierka + 6 : 0,
            duration: skry ? 220 : 260, mode: skry ? Clutter.AnimationMode.EASE_IN_QUAD : Clutter.AnimationMode.EASE_OUT_QUINT,
        });
    }

    destroy() {
        if (this._cas)
            GLib.source_remove(this._cas);
        this.praca.disconnectObject(this);
        this._nastavenia.disconnectObject(this);
        Main.layoutManager.disconnectObject(this);
        Main.overview.disconnectObject(this);
        global.window_manager.disconnectObject(this);
        global.display.disconnectObject(this);
        this._okna.forEach(w => w.disconnectObject(this));
        this._kos.destroy();
        this.actor.destroy();
        this._okraj.destroy();
        Main.overview.dash?.show();
    }
}
