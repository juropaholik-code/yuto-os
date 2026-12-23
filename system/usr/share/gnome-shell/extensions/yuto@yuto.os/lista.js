// Horná lišta: vľavo projekty, v strede kto je na ťahu, vpravo deň a noc, systém a čas.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GnomeDesktop from 'gi://GnomeDesktop';
import GObject from 'gi://GObject';
import St from 'gi://St';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

import {Listky} from './listky.js';
import {Tah} from './tah.js';
import {DOMOV, hodiny, male, napis, pocet, rad, spusti, symbol, tlacidlo} from './nastroje.js';
import {JAZYK, preklad} from './jazyk.js';

const tr = preklad('lista');

/** Jedna karta projektu. */
class Karta {
    constructor(lista, nazov) {
        this._lista = lista;
        this.nazov = nazov;
        this._listky = new Listky(16, 'ticho', {visible: false});
        this._napis = napis('yuto-karta-nazov', nazov);
        this.actor = tlacidlo('yuto-karta', rad('yuto-karta-vnutro', [this._listky, this._napis]), k => this._klik(k), nazov,
            {button_mask: St.ButtonMask.PRIMARY | St.ButtonMask.SECONDARY | St.ButtonMask.MIDDLE});
        this._menu = null;
    }

    _klik(tlacidloMysi) {
        if (tlacidloMysi === Clutter.BUTTON_SECONDARY)
            this._ponuka();
        else if (tlacidloMysi === Clutter.BUTTON_MIDDLE && this.nazov !== DOMOV)
            this._lista.plochy.zavri(this.nazov);
        else
            this._lista.plochy.ukaz(this.nazov);
    }

    _ponuka() {
        if (!this._menu) {
            this._menu = new PopupMenu.PopupMenu(this.actor, 0, St.Side.TOP);
            this._menu.actor.add_style_class_name('panel-menu');
            this._menu.actor.hide();
            Main.uiGroup.add_child(this._menu.actor);
            this._spravca = new PopupMenu.PopupMenuManager(this.actor);
            this._spravca.addMenu(this._menu);
        }
        this._menu.removeAll();
        const {praca, plochy} = this._lista;
        const p = praca.stav.projekty.find(x => x.nazov === this.nazov);
        const bez = f => () => {
            plochy.ukaz(this.nazov);
            plochy.ocakavajOkno();
            f();
        };
        this._menu.addAction(tr('Spustiť Claude v termináli'), bez(() => praca.volaj('Terminal', '(sb)', [this.nazov, true])), 'yuto-on-symbolic');
        this._menu.addAction(tr('Terminál'), bez(() => praca.volaj('Terminal', '(sb)', [this.nazov, false])), 'utilities-terminal-symbolic');
        if (p)
            this._menu.addAction(tr('Otvoriť priečinok'), bez(() => plochy.otvorPriecinok(p.cesta)), 'folder-symbolic');
        this._menu.addAction(tr('Čo tu Claude robil'), bez(() => spusti(['yuto-dennik', '--projekt', this.nazov])), 'yuto-dennik-symbolic');
        if (this.nazov !== DOMOV) {
            this._menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
            this._menu.addAction(tr('Zavrieť kartu'), () => plochy.zavri(this.nazov), 'window-close-symbolic');
        }
        this._menu.open();
    }

    aktualizuj(aktivna, stav, sirka) {
        if (aktivna)
            this.actor.add_style_pseudo_class('checked');
        else
            this.actor.remove_style_pseudo_class('checked');
        this._listky.visible = !!stav;
        if (stav)
            this._listky.stav = stav;
        this._napis.style = `max-width: ${sirka}px;`;
        this.actor.accessible_name = stav === 'ty' ? tr('{}, Claude na teba čaká', this.nazov) : stav === 'claude' ? tr('{}, Claude tu pracuje', this.nazov) : this.nazov;
    }

    destroy() {
        this._menu?.destroy();
        this.actor.destroy();
    }
}

/** Plus na konci kariet: otvorí projekt, ktorý ešte nemá kartu, alebo založí nový. */
class NovyProjekt {
    constructor(lista) {
        this._lista = lista;
        this.actor = tlacidlo('yuto-lista-tlacidlo', symbol('yuto-novy'), () => this._menu.toggle(), tr('Otvoriť alebo založiť projekt'));
        this._menu = new PopupMenu.PopupMenu(this.actor, 0, St.Side.TOP);
        this._menu.actor.add_style_class_name('panel-menu');
        this._menu.actor.hide();
        Main.uiGroup.add_child(this._menu.actor);
        this._spravca = new PopupMenu.PopupMenuManager(this.actor);
        this._spravca.addMenu(this._menu);
        this._vstup = new St.Entry({style_class: 'yuto-vstup', hint_text: tr('Názov nového projektu'), can_focus: true, x_expand: true});
        this._chyba = napis('yuto-chyba', '', {zalom: true, visible: false});
        this._vstup.clutter_text.connect('activate', () => this._zaloz());
        this._vstup.clutter_text.connect('text-changed', () => this._chyba.hide());
        this._sekcia = new PopupMenu.PopupMenuSection();
        this._menu.addMenuItem(this._sekcia);
        this._menu.box.add_child(new St.Bin({style_class: 'yuto-novy-projekt', child: rad('', [this._vstup, this._chyba], {orientation: Clutter.Orientation.VERTICAL, x_expand: true})}));
        this._menu.connect('open-state-changed', (_m, otvorene) => {
            if (otvorene) {
                this._napln();
                this._vstup.text = '';
                this._vstup.grab_key_focus();
            }
        });
    }

    _napln() {
        this._sekcia.removeAll();
        const {stav} = this._lista.praca;
        const bez = stav.projekty.filter(p => !stav.karty.includes(p.nazov)).slice(0, 8);
        for (const p of bez)
            this._sekcia.addAction(p.nazov, () => this._lista.plochy.ukaz(p.nazov), 'yuto-projekt-symbolic');
        if (bez.length)
            this._sekcia.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
    }

    async _zaloz() {
        const n = this._vstup.text.trim();
        if (!n)
            return;
        const [chyba] = await this._lista.praca.volaj('NovyProjekt', '(s)', [n]) ?? [tr('Služba YUTO neodpovedá.')];
        if (chyba) {
            this._chyba.text = chyba;
            this._chyba.show();
        } else {
            this._menu.close();
            this._lista.plochy.ukaz(n);
        }
    }

    otvor() {
        this._menu.open();
    }

    destroy() {
        this._menu.destroy();
        this.actor.destroy();
    }
}

/** Stred lišty. Zafarbí sa, len keď Claude čaká na človeka. */
const Pilulka = GObject.registerClass(
class YutoPilulka extends PanelMenu.Button {
    _init() {
        super._init(0.5, tr('Kto je na ťahu'));
        this.add_style_class_name('yuto-pilulka-tlacidlo');
        this.listky = new Listky(19);
        this.nadpis = napis('yuto-pilulka-nadpis');
        this.popis = napis('yuto-pilulka-popis');
        this.add_child(rad('yuto-pilulka-vnutro', [this.listky, this.nadpis, this.popis]));
    }
});

export class Lista {
    constructor(cast) {
        Object.assign(this, cast);        // praca, system, plochy, zadanie, pauza
        this._karty = new Map();
        this._stare = {};
        this._vlavo();
        this._vstrede();
        this._vpravo();
        this.praca.connectObject('zmena', () => this._obnov(), this);
        this.plochy.connectObject('zmena', () => this._obnov(), this);
        this._obnov();
    }

    _vlavo() {
        this._novy = new NovyProjekt(this);
        this._lavy = rad('yuto-karty', [this._novy.actor], {y_align: Clutter.ActorAlign.CENTER});
        Main.panel._leftBox.insert_child_at_index(this._lavy, 0);
    }

    _vstrede() {
        this.pilulka = new Pilulka();
        this._ciara = new St.Widget({style_class: 'yuto-pilulka-ciara', y_align: Clutter.ActorAlign.CENTER});
        this._pauza = tlacidlo('yuto-pilulka-pauza', symbol('media-playback-pause', 'yuto-symbol-maly'), () => this.pauza.prepni(), tr('Pozastaviť Claude'));
        this._stred = rad('yuto-pilulka', [this.pilulka.container, this._ciara, this._pauza], {y_align: Clutter.ActorAlign.CENTER});
        Main.panel._centerBox.add_child(this._stred);
        Main.panel.menuManager.addMenu(this.pilulka.menu);
        this.tah = new Tah(this, this.pilulka.menu);
    }

    _vpravo() {
        this._rozhranie = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
        this._rezimSymbol = symbol('yuto-den');
        this._rezim = tlacidlo('yuto-lista-tlacidlo', this._rezimSymbol, () => {
            Main.layoutManager.screenTransition.run();
            this._rozhranie.set_string('color-scheme', this._noc ? 'default' : 'prefer-dark');
        }, tr('Deň a noc'));
        const pravy = Main.panel._rightBox;
        const qs = Main.panel.statusArea.quickSettings?.container;
        pravy.insert_child_at_index(this._rezim, qs?.get_parent() === pravy ? pravy.get_children().indexOf(qs) : 0);
        this._rozhranie.connectObject('changed::color-scheme', () => this._rezimZmena(), 'changed::clock-format', () => this._cas(), this);
        this._rezimZmena();
        const dm = Main.panel.statusArea.dateMenu;
        if (dm) {
            this._datum = napis('yuto-datum');
            this._hodiny = napis('yuto-hodiny');
            this._casBox = rad('yuto-cas-lista', [this._datum, this._hodiny]);
            dm._clockDisplay.hide();
            dm._clockDisplay.get_parent().insert_child_above(this._casBox, dm._clockDisplay);
            this._stena = new GnomeDesktop.WallClock({time_only: true});
            this._stenaId = this._stena.connect('notify::clock', () => this._cas());
            this._cas();
        }
    }

    get _noc() {
        return this._rozhranie.get_string('color-scheme') === 'prefer-dark';
    }

    _rezimZmena() {
        this._rezimSymbol.icon_name = this._noc ? 'yuto-noc-symbolic' : 'yuto-den-symbolic';
    }

    _cas() {
        if (!this._hodiny)
            return;
        const d = GLib.DateTime.new_now_local();
        this._datum.text = JAZYK === 'sk' ? `${['po', 'ut', 'st', 'št', 'pi', 'so', 'ne'][d.get_day_of_week() - 1]} ${d.get_day_of_month()}. ${d.get_month()}.` : d.format('%a %-d %b');
        this._hodiny.text = hodiny(d);
    }

    _obnov() {
        const s = this.praca.stav;
        const nazvy = this.plochy.nazvy;
        for (const [n, k] of this._karty) {
            if (!nazvy.includes(n)) {
                k.destroy();
                this._karty.delete(n);
            }
        }
        const sirka = nazvy.length > 7 ? 64 : nazvy.length > 4 ? 104 : 170;
        nazvy.forEach((n, i) => {
            let k = this._karty.get(n);
            if (!k) {
                k = new Karta(this, n);
                this._karty.set(n, k);
                this._lavy.add_child(k.actor);
            }
            this._lavy.set_child_at_index(k.actor, i);
            k.aktualizuj(n === this.plochy.aktivny, s.pauza && s.projekty_stav[n] ? 'stoji' : s.projekty_stav[n], sirka);
        });
        this._pilulkaObnov(s);
    }

    _pilulkaObnov(s) {
        const nastroj = s.stav === 'ty' && s.prace.find(w => w.stav === 'caka')?.ziadost?.nastroj;
        const spolu = s.pocet.caka + s.pocet.pracuje;
        const [nadpis, popis] = {
            ticho: [tr('Ticho'), s.ucet === false ? tr('Claude nie je prihlásený') : s.pocet.zlyhalo ? pocet(s.pocet.zlyhalo, 'vec sa nepodarila', 'veci sa nepodarili', 'vecí sa nepodarilo') : s.stary ? tr('čas na aktualizáciu') : s.pocet.hotovo ? pocet(s.pocet.hotovo, 'vec je hotová', 'veci sú hotové', 'vecí je hotových') : tr('nič nečaká')],
            claude: [tr('Claude pracuje'), male(s.cinnost)],
            ty: [tr('Si na ťahu'), nastroj && !['AskUserQuestion', 'ExitPlanMode'].includes(nastroj) ? tr('{} žiada o povolenie', s.projekt) : s.projekt],
            stoji: [tr('Stojí'), spolu ? pocet(spolu, 'práca čaká', 'práce čakajú', 'prác čaká') : tr('nič sa nezačne')],
        }[s.stav];
        const p = this.pilulka;
        p.listky.stav = s.stav;
        p.nadpis.text = nadpis;
        p.popis.text = popis;
        p.accessible_name = `${nadpis}, ${popis}`;
        for (const x of ['ticho', 'claude', 'ty', 'stoji'])
            this._stred[x === s.stav ? 'add_style_class_name' : 'remove_style_class_name'](x);
        this._ciara.visible = this._pauza.visible = s.stav === 'claude';
        if (s.stav === 'ty' && this._stare.stav !== 'ty' && this._stare.stav) {
            // jediné vyrušenie: pilulka sa raz nadýchne
            this._stred.set_pivot_point(0.5, 0.5);
            this._stred.ease({
                scale_x: 1.08, scale_y: 1.08, duration: 160, mode: Clutter.AnimationMode.EASE_OUT_QUAD,
                onStopped: () => this._stred?.ease({scale_x: 1, scale_y: 1, duration: 260, mode: Clutter.AnimationMode.EASE_OUT_BACK}),
            });
        }
        this._stare = s;
    }

    destroy() {
        this.praca.disconnectObject(this);
        this.plochy.disconnectObject(this);
        this._rozhranie.disconnectObject(this);
        for (const k of this._karty.values())
            k.destroy();
        this._novy.destroy();
        this._lavy.destroy();
        this.tah.destroy();
        Main.panel.menuManager.removeMenu(this.pilulka.menu);
        this.pilulka.destroy();
        this._stred.destroy();
        this._stred = null;
        this._rezim.destroy();
        if (this._casBox) {
            this._stena.disconnect(this._stenaId);
            this._casBox.destroy();
            Main.panel.statusArea.dateMenu?._clockDisplay.show();
        }
    }
}
