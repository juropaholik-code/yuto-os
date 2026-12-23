// Zadanie (Super + medzerník): z vety sa stane práca pre Claude. Kto chce len otvoriť aplikáciu či projekt, napíše jeho meno.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Pango from 'gi://Pango';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

import {Prekrytie} from './prekrytie.js';
import {Listky} from './listky.js';
import {DOMOV, SUBORY, holy, klavesa, napis, odznova, rad, stlpec, symbol, tlacidlo, zvuk} from './nastroje.js';
import {preklad, tvar} from './jazyk.js';

const tr = preklad('zadanie');

const {CENTER, START} = Clutter.ActorAlign;
const D = GLib.UserDirectory;
const MIESTA = [
    [D.DIRECTORY_DOCUMENTS, tr('v Dokumentoch')], [D.DIRECTORY_PICTURES, tr('v Obrázkoch')], [D.DIRECTORY_DOWNLOAD, tr('v Stiahnutých')],
    [D.DIRECTORY_MUSIC, tr('v Hudbe')], [D.DIRECTORY_VIDEOS, tr('vo Videách')], [D.DIRECTORY_DESKTOP, tr('na ploche')],
];
const HLBKA = 2, NAJVIAC = 4000;

/** Zoznam priečinkov človeka, aby sa dali pripojiť k zadaniu podľa mena. */
class Priecinky {
    constructor() {
        this._zoznam = [];
        this._cas = 0;
        this._koniec = new Gio.Cancellable();
        Gio._promisify(Gio.File.prototype, 'enumerate_children_async');
        Gio._promisify(Gio.FileEnumerator.prototype, 'next_files_async');
    }

    async _deti(cesta) {
        const von = [];
        try {
            const e = await Gio.File.new_for_path(cesta).enumerate_children_async('standard::name,standard::type,standard::is-hidden', Gio.FileQueryInfoFlags.NONE, GLib.PRIORITY_LOW, this._koniec);
            for (;;) {
                const kus = await e.next_files_async(200, GLib.PRIORITY_LOW, this._koniec);
                if (!kus.length)
                    break;
                for (const i of kus) {
                    if (!i.get_is_hidden())
                        von.push([i.get_name(), i.get_file_type() === Gio.FileType.DIRECTORY]);
                }
                if (von.length > NAJVIAC)
                    break;
            }
            e.close_async(GLib.PRIORITY_LOW, null, null);
        } catch {
            // priečinok, ktorý sa nedá čítať, v zozname jednoducho nebude
        }
        return von;
    }

    async obnov() {
        if (this._robi || Date.now() - this._cas < 60000)
            return;
        this._robi = true;
        const dom = GLib.get_home_dir(), zoznam = [];
        for (const [kod, kde] of MIESTA) {
            const koren = GLib.get_user_special_dir(kod);
            if (!koren || koren === dom)
                continue;
            zoznam.push({nazov: GLib.path_get_basename(koren), cesta: koren, popis: tr('Priečinok v Domove')});
            let vrstva = [koren];
            for (let h = 0; h < HLBKA && zoznam.length < NAJVIAC; h++) {
                const dalsia = [];
                for (const p of vrstva) {
                    for (const [n, jePriecinok] of await this._deti(p)) {
                        if (jePriecinok && zoznam.length < NAJVIAC) {
                            const cesta = GLib.build_filenamev([p, n]);
                            zoznam.push({nazov: n, cesta, popis: tr('Priečinok {}', kde)});
                            dalsia.push(cesta);
                        }
                    }
                }
                vrstva = dalsia;
            }
        }
        zoznam.forEach(p => (p.holy = holy(p.nazov)));
        this._zoznam = zoznam;
        this._cas = Date.now();
        this._robi = false;
    }

    /** Priečinky, ktorých meno (aj vyskloňované) je vo vete; naposledy napísané prvé. */
    hladaj(veta, uz) {
        const slova = holy(veta).split(/[^\p{L}\p{N}_-]+/u).filter(s => s.length > 2);
        const von = [];
        for (const p of this._zoznam) {
            if (uz.includes(p.cesta))
                continue;
            const prve = p.holy.split(/\s+/)[0];
            const i = slova.findLastIndex(s => {
                let z = 0;
                while (z < s.length && z < prve.length && s[z] === prve[z])
                    z++;
                return z >= Math.max(3, Math.min(prve.length, s.length) - 1) && s.length >= Math.min(4, prve.length) && Math.abs(s.length - prve.length) < 4;
            });
            if (i >= 0)
                von.push([i, p]);
        }
        return von.sort((a, b) => b[0] - a[0] || a[1].nazov.length - b[1].nazov.length).slice(0, 2).map(x => x[1]);
    }

    async pocet(p) {
        p.pocet ??= (await this._deti(p.cesta)).length;
        return `${p.pocet} ${tvar(p.pocet, 'položka', 'položky', 'položiek')}`;
    }

    destroy() {
        this._koniec.cancel();
    }
}

export class Zadanie {
    constructor(cast) {
        Object.assign(this, cast);          // praca, plochy
        this._priecinky = new Priecinky();
        this._koncept = '';
        this._subory = [];
        this._vyber = 0;
        this._postav();
    }

    _postav() {
        this._vstup = new St.Entry({style_class: 'yuto-zadanie-vstup', hint_text: tr('Čo má Claude spraviť?'), can_focus: true, x_expand: true});
        const t = this._vstup.clutter_text;
        t.set({single_line_mode: false, line_wrap: true, line_wrap_mode: Pango.WrapMode.WORD_CHAR, activatable: false});
        const klavesy = new Clutter.KeyController();
        klavesy.connect('key-press', () => this._klaves(klavesy));
        t.add_action(klavesy);
        t.connect('text-changed', () => this._hladaj());
        this._projektText = new St.Label({style_class: 'yuto-stitok-hodnota', y_align: CENTER});
        this._behText = new St.Label({style_class: 'yuto-stitok-hodnota', y_align: CENTER});
        this._behSymbol = symbol('yuto-noc', 'yuto-symbol-maly');
        const stitok = (s, popis, hodnota, f) => tlacidlo('yuto-stitok', rad('yuto-s-ikonou', [s, napis('yuto-stitok-popis', popis), hodnota, symbol('pan-down', 'yuto-symbol-maly')]), f, null);
        this._projektStitok = stitok(symbol('folder', 'yuto-symbol-maly'), tr('Projekt'), this._projektText, () => this._ponukaProjektov());
        this._behStitok = stitok(this._behSymbol, tr('Beží'), this._behText, () => this._nastavBeh(!this._terminal));
        this._prilohy = rad('yuto-prilohy');
        this._chyba = napis('yuto-chyba', '', {zalom: true, visible: false, x_expand: true});
        this._vysledky = stlpec('yuto-vysledky', [], {x_expand: true});
        const karta = stlpec('', [
            rad('yuto-zadanie-hore', [
                new St.Icon({icon_name: 'os.yuto.Zadanie', icon_size: 34, y_align: START}),
                stlpec('yuto-zadanie-text', [
                    this._vstup,
                    rad('yuto-stitky', [this._projektStitok, this._behStitok, this._prilohy]),
                    this._chyba,
                ], {x_expand: true}),
            ], {x_expand: true}),
            this._vysledky,
        ], {x_align: CENTER, y_align: START});
        this._prekrytie = new Prekrytie('yuto-zadanie', karta, {vyska: 0.21});
        this._prekrytie.connect('zatvorene', () => (this._koncept = this._vstup.text));
        this._menu = new PopupMenu.PopupMenu(this._projektStitok, 0, St.Side.TOP);
        this._menu.actor.add_style_class_name('panel-menu');
        this._menu.actor.hide();
        Main.uiGroup.add_child(this._menu.actor);
        this._spravca = new PopupMenu.PopupMenuManager(this._projektStitok);
        this._spravca.addMenu(this._menu);
    }

    prepni() {
        if (this._prekrytie.otvorene)
            this._prekrytie.zatvor();
        else
            this.otvor();
    }

    otvor(subory = [], {text = this._koncept, chyba = '', projekt = this.plochy.aktivny, terminal = false} = {}) {
        if (Main.overview.visible)
            Main.overview.hide();
        this._subory = [...subory];
        this._projekt = projekt;
        this._nastavBeh(terminal);
        this._vstup.text = text;
        this._vstup.clutter_text.set_selection(0, -1);
        this._chyba.text = chyba;
        this._chyba.visible = !!chyba;
        this._projektText.text = projekt;
        this._prilohyObnov();
        this._prekrytie.otvor(this._vstup);
        this._vyber = 0;
        this._hladaj();
        this._priecinky.obnov().then(() => this._prekrytie.otvorene && this._hladaj()).catch(logError);
    }

    _nastavBeh(terminal) {
        this._terminal = terminal;
        this._behText.text = terminal ? tr('v termináli') : tr('na pozadí');
        this._behSymbol.icon_name = terminal ? 'utilities-terminal-symbolic' : 'yuto-noc-symbolic';
        if (this._prekrytie?.otvorene)
            this._hladaj();
    }

    _ponukaProjektov() {
        this._menu.removeAll();
        for (const p of this.praca.stav.projekty.slice(0, 12)) {
            this._menu.addAction(p.nazov, () => {
                this._projekt = this._projektText.text = p.nazov;
                this._vstup.grab_key_focus();
            }, p.nazov === this._projekt ? 'object-select-symbolic' : p.nazov === DOMOV ? 'go-home-symbolic' : 'yuto-projekt-symbolic');
        }
        this._menu.open();
    }

    _prilohyObnov() {
        odznova(this._prilohy, this._subory.map(c => tlacidlo('yuto-stitok priloha', rad('yuto-s-ikonou', [
            symbol(GLib.file_test(c, GLib.FileTest.IS_DIR) ? 'folder' : 'text-x-generic', 'yuto-symbol-maly'),
            napis('yuto-stitok-hodnota', GLib.path_get_basename(c)), symbol('window-close', 'yuto-symbol-maly'),
        ]), () => {
            this._subory = this._subory.filter(x => x !== c);
            this._prilohyObnov();
            this._vstup.grab_key_focus();
        }, tr('Odobrať {}', GLib.path_get_basename(c)))));
    }

    // ------------------------------------------------------------ výsledky pod zadaním
    _hladaj() {
        const text = this._vstup.text.trim();
        const h = holy(text);
        const jednoSlovo = text && !/\s/.test(text);
        const claude = {druh: 'claude'};
        const projekty = h.length > 1 ? this.praca.stav.projekty.filter(p => holy(p.nazov).startsWith(h)).slice(0, 2).map(p => ({druh: 'projekt', ...p})) : [];
        const aplikacie = h.length > 1 && text.split(/\s+/).length < 4 ? Shell.AppSystem.search(text).flat().map(i => Shell.AppSystem.get_default().lookup_app(i))
            .filter(a => a?.app_info.should_show()).slice(0, 3).map(app => ({druh: 'aplikacia', app, nazov: app.get_name()})) : [];
        const priecinky = this._priecinky.hladaj(text, this._subory).map(p => ({druh: 'priecinok', ...p, p}));
        const presne = jednoSlovo ? [...projekty, ...aplikacie].filter(x => holy(x.nazov).startsWith(h)) : [];
        const zvysok = [...projekty, ...priecinky, ...aplikacie].filter(x => !presne.includes(x));
        this._polozky = [...presne, claude, ...zvysok].slice(0, 6);
        this._vyber = Math.min(this._vyber, this._polozky.length - 1);
        if (this._posledny !== text)
            this._vyber = 0;
        this._posledny = text;
        this._chyba.visible = !!this._chyba.text && text === this._textChyby;
        odznova(this._vysledky, this._polozky.map((x, i) => this._riadok(x, i)));
        this._oznac();
    }

    _riadok(x, i) {
        let ikona, nadpis, popis;
        const {pauza, ucet} = this.praca.stav;
        switch (x.druh) {
        case 'claude':
            ikona = new Listky(30, 'spolu');
            nadpis = this._terminal ? tr('Otvoriť s Claudom v termináli') : tr('Zadať Claudovi');
            popis = pauza ? tr('Claude teraz stojí. Najprv ho pusti ďalej, Super a Esc.')
                : ucet === false ? tr('Najprv ťa prevedie prihlásením, zadanie počká')
                    : this._terminal ? tr('Budeš vidieť každý krok a vieš mu do toho hovoriť') : tr('Začne hneď a ozve sa, až keď skončí alebo ťa bude potrebovať');
            break;
        case 'projekt':
            [ikona, nadpis, popis] = [new St.Icon({icon_name: x.nazov === DOMOV ? 'user-home' : 'folder-yuto', icon_size: 32}), x.nazov, tr('Projekt')];
            break;
        case 'priecinok':
            [ikona, nadpis, popis] = [new St.Icon({icon_name: 'folder', icon_size: 32}), x.nazov, x.popis];
            break;
        case 'aplikacia':
            [ikona, nadpis, popis] = [x.app.create_icon_texture(32), x.nazov, tr('Aplikácia')];
            break;
        }
        const druhy = napis('yuto-vysledok-popis', popis);
        if (x.druh === 'priecinok')
            this._priecinky.pocet(x.p).then(n => (druhy.text = `${x.popis}, ${n}`)).catch(() => {});
        const klaves = klavesa('Enter');
        const b = tlacidlo('yuto-vysledok', rad('yuto-vysledok-vnutro', [
            new St.Bin({style_class: 'yuto-vysledok-ikona', child: ikona, y_align: CENTER}),
            stlpec('', [napis('yuto-vysledok-nadpis', nadpis), druhy], {x_expand: true, y_align: CENTER}), klaves,
        ], {x_expand: true}), () => this._sprav(i), `${nadpis}. ${popis}`, {x_expand: true});
        b._klaves = klaves;
        b.connect('notify::hover', () => {
            if (b.hover && this._vyber !== i) {
                this._vyber = i;
                this._oznac();
            }
        });
        return b;
    }

    _oznac() {
        this._vysledky.get_children().forEach((b, i) => {
            b[i === this._vyber ? 'add_style_pseudo_class' : 'remove_style_pseudo_class']('selected');
            b._klaves.visible = i === this._vyber;
        });
    }

    _klaves(k) {
        const [, symbolKlavesu] = k.get_key();
        const [, stlacene] = k.get_state();
        const posun = {[Clutter.KEY_Down]: 1, [Clutter.KEY_Up]: -1}[symbolKlavesu];
        if (posun && this._polozky?.length > 1) {
            this._vyber = (this._vyber + posun + this._polozky.length) % this._polozky.length;
            this._oznac();
            return Clutter.EVENT_STOP;
        }
        if ([Clutter.KEY_Return, Clutter.KEY_KP_Enter, Clutter.KEY_ISO_Enter].includes(symbolKlavesu)) {
            if (stlacene & Clutter.ModifierType.SHIFT_MASK)
                this._vstup.clutter_text.insert_unichar('\n');
            else
                this._sprav(this._vyber);
            return Clutter.EVENT_STOP;
        }
        return Clutter.EVENT_PROPAGATE;
    }

    _sprav(i) {
        const x = this._polozky[i];
        switch (x?.druh) {
        case 'claude':
            this._zadaj().catch(logError);
            break;
        case 'projekt':
            this._hotovo();
            this.plochy.ukaz(x.nazov);
            break;
        case 'aplikacia':
            this._hotovo();
            if (x.app.id !== SUBORY || !this.plochy.otvorPriecinok())
                x.app.activate();
            break;
        case 'priecinok':
            this._subory.push(x.cesta);
            this._prilohyObnov();
            this._hladaj();
            this._vstup.grab_key_focus();
            break;
        }
    }

    _hotovo() {
        this._vstup.text = '';
        this._prekrytie.zatvor(-24);
    }

    async _zadaj() {
        const text = this._vstup.text.trim();
        if (!text)
            return;
        const moznosti = {text, projekt: this._projekt, terminal: this._terminal};
        const subory = this._subory;
        this._hotovo();
        zvuk('zadane');
        this.plochy.ocakavajOkno();
        const [vysledok, podrobnosti] = await this.praca.volaj(this._terminal ? 'ZadajOkno' : 'Zadaj', '(ssas)', [text, this._projekt, subory]) ?? ['chyba', tr('Služba YUTO neodpovedá. Skús to o chvíľu.')];
        if (vysledok === 'chyba') {
            this._textChyby = text;
            this.otvor(subory, {...moznosti, chyba: podrobnosti});
        } else {
            if (vysledok === 'ucet')
                this._koncept = text;       // po prihlásení tu bude čakať
            if (moznosti.projekt !== DOMOV)
                this.praca.volaj('OtvorProjekt', '(s)', [moznosti.projekt]);
        }
    }

    destroy() {
        this._priecinky.destroy();
        this._menu.destroy();
        this._prekrytie.destroy();
    }
}
