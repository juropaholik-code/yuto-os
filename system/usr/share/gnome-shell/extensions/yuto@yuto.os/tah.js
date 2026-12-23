// Panel Na ťahu: čo čaká na človeka, čo Claude práve robí a čo je hotové.
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import St from 'gi://St';

import {BarLevel} from 'resource:///org/gnome/shell/ui/barLevel.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

import {Listky} from './listky.js';
import {klavesa, napis, odznova, pred, rad, spusti, stlpec, symbol, tlacidlo, trva} from './nastroje.js';
import {preklad} from './jazyk.js';

const tr = preklad('tah');

const {CENTER, START} = Clutter.ActorAlign;

class Riadok {
    constructor(tah, w) {
        this._tah = tah;
        this._podpis = '';
        this._dlazdica = new St.Bin({style_class: 'yuto-dlazdica', y_align: START, x_align: START});
        this._projekt = napis('yuto-riadok-projekt');
        this._zadanie = napis('yuto-riadok-cas', '', {x_expand: true});
        this._cas = napis('yuto-riadok-cas');
        this._akcie = rad('yuto-riadok-akcie');
        this._text = napis('yuto-riadok-text', '', {zalom: true, x_expand: true});
        this._prikaz = napis('yuto-prikaz', '', {zalom: true, visible: false, x_expand: true});
        this._tlacidla = rad('yuto-tlacidla');
        this.actor = rad('yuto-riadok', [
            this._dlazdica,
            stlpec('yuto-riadok-obsah', [rad('yuto-riadok-hlava', [this._projekt, this._zadanie, this._cas, this._akcie], {x_expand: true}), this._text, this._prikaz, this._tlacidla], {x_expand: true}),
        ], {x_expand: true});
        this.aktualizuj(w);
    }

    aktualizuj(w) {
        this.w = w;
        this._cas.text = w.stav === 'pracuje' ? trva(w.od) : pred(w.stav === 'caka' ? w.od : w.zmena);
        const podpis = JSON.stringify([w.stav, w.text, w.cinnost, w.ziadost, w.moznosti, w.druh, w.projekt, w.nazov, w.vypadok]);
        if (podpis === this._podpis)
            return;
        this._podpis = podpis;
        this._vstup = null;
        for (const s of ['caka', 'pracuje', 'hotovo', 'zlyhalo'])
            this.actor[s === w.stav ? 'add_style_class_name' : 'remove_style_class_name'](s);
        this._projekt.text = w.projekt;
        const n = w.vypadok ? w.nazov : '';          // pri prerušenej práci treba povedať, ktorá to bola
        this._zadanie.text = n.length > 44 ? `${n.slice(0, 43).trimEnd()}…` : n;
        this._dlazdica.child = w.stav === 'hotovo' ? symbol('check', 'yuto-dlazdica-symbol')
            : w.stav === 'zlyhalo' ? symbol('dialog-warning', 'yuto-dlazdica-symbol')
                : new Listky(26, w.stav === 'caka' ? 'ty' : 'claude');
        this._text.text = w.stav === 'pracuje' ? w.cinnost || w.nazov : w.text;
        const prikaz = w.stav === 'caka' && w.ziadost?.prikaz;
        this._prikaz.visible = !!prikaz;
        this._prikaz.text = prikaz || '';
        odznova(this._akcie, this._male());
        odznova(this._tlacidla, this._velke());
        this._tlacidla.visible = this._tlacidla.get_n_children() > 0;
    }

    _male() {
        const {w, _tah: t} = this;
        const b = (s, popis, f) => tlacidlo('yuto-male', symbol(s, 'yuto-symbol-maly'), f, popis);
        if (w.stav === 'pracuje')
            return [b('window-restore', tr('Ukázať prácu'), () => t.ukaz(w)), b('media-playback-stop', tr('Ukončiť prácu'), () => t.praca.volaj('Ukonci', '(s)', [w.id]))];
        const stoji = w.vypadok || !w.ziadost && w.moznosti.length;          // nič nebeží, takže sa to dá aj nechať tak
        return w.stav === 'caka' && !stoji ? [] : [b('window-close', tr('Odložiť'), () => t.praca.volaj('Skry', '(s)', [w.id]))];
    }

    _velke() {
        const {w, _tah: t} = this;
        const b = (text, f, hlavne = false) => tlacidlo(`yuto-tlacidlo${hlavne ? ' hlavne' : ''}`, text, f);
        const ukaz = (text = tr('Otvoriť projekt'), hlavne = false) => b(text, () => t.ukaz(w), hlavne);
        if (w.vypadok)
            return w.druh === 'pozadie' ? [b(tr('Pokračovať'), () => t.praca.volaj('Odpis', '(ss)', [w.id, tr('Pokračuj')]), true), ukaz()] : [ukaz(tr('Pokračovať'), true)];
        if (w.stav === 'hotovo')
            return [b(tr('Pozrieť zmeny'), () => t.zmeny(w)), w.druh === 'pozadie' ? b(tr('Pokračovať'), () => this._pis()) : ukaz()];
        if (w.stav === 'zlyhalo')
            return [ukaz(tr('Pozrieť, čo sa stalo'))];
        if (w.stav !== 'caka')
            return [];
        const z = w.ziadost;
        const odpovedz = (ano, text = '') => t.praca.volaj('Odpovedz', '(sbs)', [z.id, ano, text]);
        if (z?.nastroj === 'AskUserQuestion')
            return [...w.moznosti.map((m, i) => b(m, () => odpovedz(true, m), i === 0)), b(w.moznosti.length ? tr('Inak…') : tr('Odpovedať'), () => this._pis(text => odpovedz(true, text)), !w.moznosti.length)];
        if (z?.nastroj === 'ExitPlanMode')
            return [b(tr('Schváliť plán'), () => odpovedz(true), true), b(tr('Ešte nie'), () => this._pis(text => odpovedz(false, text))), ukaz(tr('Prečítať plán'))];
        if (z)
            return [b(tr('Povoliť raz'), () => odpovedz(true), true), b(tr('Zamietnuť'), () => odpovedz(false)), ukaz()];
        if (w.druh === 'pozadie' && w.moznosti.length)          // otázka, ktorá prežila vypnutie: odpoveď prácu zároveň znova rozbehne
            return [...w.moznosti.map((m, i) => b(m, () => t.praca.volaj('Odpis', '(ss)', [w.id, tr('Na otázku „{}“ odpovedám: {}', w.text, m)]), i === 0)), b(tr('Inak…'), () => this._pis())];
        return w.druh === 'pozadie' ? [b(tr('Odpovedať'), () => this._pis(), true), ukaz()] : [ukaz(tr('Odpovedať'), true)];
    }

    /** Namiesto tlačidiel ukáže políčko na odpoveď. */
    _pis(posli = text => this._tah.praca.volaj('Odpis', '(ss)', [this.w.id, text])) {
        const e = new St.Entry({style_class: 'yuto-vstup', hint_text: tr('Napíš Claudovi'), can_focus: true, x_expand: true});
        const von = () => {
            if (e.text.trim()) {
                posli(e.text.trim());
                e.reactive = false;
            }
        };
        e.clutter_text.connect('activate', von);
        odznova(this._tlacidla, [e, tlacidlo('yuto-poslat', symbol('go-up'), von, tr('Poslať'))]);
        this._tlacidla.show();
        e.grab_key_focus();
    }

    destroy() {
        this.actor.destroy();
    }
}

export class Tah {
    constructor(lista, menu) {
        this._lista = lista;
        this.praca = lista.praca;
        this._system = lista.system;
        this._menu = menu;
        this._riadky = new Map();
        menu.actor.add_style_class_name('yuto-tah');
        this._sekcie = {};
        this._obsah = stlpec('yuto-tah-obsah', [], {x_expand: true});
        for (const [k, nadpis] of [['system', tr('Systém')], ['caka', tr('Čaká na teba')], ['pracuje', tr('Claude pracuje')], ['zlyhalo', tr('Nepodarilo sa')], ['hotovo', tr('Hotové')]]) {
            const riadky = stlpec('yuto-sekcia-riadky', [], {x_expand: true});
            const s = stlpec(`yuto-sekcia ${k}`, [napis('yuto-sekcia-nadpis', nadpis), riadky], {x_expand: true});
            this._sekcie[k] = {actor: s, riadky};
            this._obsah.add_child(s);
        }
        this._prazdno = stlpec('yuto-prazdno', [], {x_expand: true});
        this._obsah.add_child(this._prazdno);
        this._posuv = new St.ScrollView({style_class: 'yuto-tah-posuv', child: this._obsah, x_expand: true, overlay_scrollbars: true});
        menu.box.add_child(this._posuv);
        menu.box.add_child(rad('yuto-tah-pata', [
            tlacidlo('yuto-tlacidlo', rad('yuto-s-ikonou', [symbol('yuto-novy', 'yuto-symbol-maly'), new St.Label({text: tr('Nové zadanie'), y_align: CENTER})]), () => lista.zadanie.otvor()),
            klavesa('Super', tr('medzerník')),
            new St.Widget({x_expand: true}),
            tlacidlo('yuto-tlacidlo', rad('yuto-s-ikonou', [this._pauzaSymbol = symbol('media-playback-pause', 'yuto-symbol-maly'), this._pauzaText = new St.Label({text: tr('Pauza'), y_align: CENTER})]), () => lista.pauza.prepni()),
            klavesa('Super', 'Esc'),
        ], {x_expand: true}));
        this.praca.connectObject('zmena', () => this._obnov(), this);
        this._system.connectObject('zmena', () => this._obnov(), this);
        menu.connectObject('open-state-changed', (_m, otvorene) => this._otvorenie(otvorene), this);
        this._obnov();
    }

    _otvorenie(ano) {
        if (this._tik)
            GLib.source_remove(this._tik);
        this._tik = ano ? GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 20, () => this._obnov() ?? GLib.SOURCE_CONTINUE) : 0;
        if (ano)
            this._obnov();
    }

    otvor() {
        Main.overview.hide();
        this._menu.open();
    }

    prepni() {
        this._menu.toggle();
    }

    ukaz(w) {
        this._menu.close();
        this._lista.plochy.ukazPracu(w);
    }

    zmeny(w) {
        this._menu.close();
        this._lista.plochy.ocakavajOkno();
        spusti(['yuto-dennik', '--relacia', w.id]);
    }

    _obnov() {
        const s = this.praca.stav;
        this._pauzaText.text = s.pauza ? preklad('pauza')('Pokračovať') : tr('Pauza');
        this._pauzaSymbol.icon_name = s.pauza ? 'media-playback-start-symbolic' : 'media-playback-pause-symbolic';
        for (const [id, r] of this._riadky) {
            if (!s.prace.some(w => w.id === id)) {
                r.destroy();
                this._riadky.delete(id);
            }
        }
        const poradie = {caka: 0, pracuje: 0, zlyhalo: 0, hotovo: 0};
        for (const w of s.prace) {
            const k = w.stav;
            const kam = this._sekcie[k].riadky;
            let r = this._riadky.get(w.id);
            if (r) {
                r.aktualizuj(w);
            } else {
                r = new Riadok(this, w);
                this._riadky.set(w.id, r);
            }
            if (r.actor.get_parent() !== kam) {
                r.actor.get_parent()?.remove_child(r.actor);
                kam.add_child(r.actor);
            }
            kam.set_child_at_index(r.actor, poradie[k]++);
        }
        for (const k of Object.keys(poradie))
            this._sekcie[k].actor.visible = poradie[k] > 0;
        this._systemObnov();
        const nic = !s.prace.length && !this._sekcie.system.actor.visible;
        this._prazdno.visible = nic;
        if (nic)
            this._prazdnoObnov(s);
    }

    _prazdnoObnov(s) {
        const odhlaseny = s.ucet === false;
        odznova(this._prazdno, [
            new Listky(64, 'ticho'),
            new St.Label({style_class: 'yuto-prazdno-nadpis', text: odhlaseny ? tr('Druhý list je pre Claude') : tr('Nič na teba nečaká'), x_align: CENTER}),
            napis('yuto-prazdno-popis', odhlaseny ? tr('Claude Code ešte nie je prihlásený.') : tr('Povedz Claudovi, čo má spraviť, a choď si po svojom. Ozve sa, keď skončí.'), {zalom: true}),
            odhlaseny && tlacidlo('yuto-tlacidlo hlavne', tr('Prihlásiť sa'), () => {
                this._menu.close();
                this._lista.plochy.ocakavajOkno();
                spusti(['yuto-vitaj', '--ucet']);
            }, null, {x_align: CENTER}),
        ]);
    }

    _systemObnov() {
        const {actor, riadky} = this._sekcie.system;
        const s = this._system.stavba, {stary} = this.praca.stav;
        actor.visible = !!(s || stary);
        const podpis = JSON.stringify(s ? [s.verzia, s.stav] : [stary]);
        if (podpis !== this._systemPodpis) {          // nová karta pri každom kroku stavby by zahodila výber klávesnicou
            this._systemPodpis = podpis;
            odznova(riadky, [s ? this._stavba(s) : stary && this._aktualizacia(stary)]);
        }
        if (s) {
            this._krok.text = s.text;
            this._krok.visible = !!s.text;
            this._podiel.value = Math.max(0.02, s.podiel);
        }
    }

    _navrat(...argv) {
        this._menu.close();
        this._lista.plochy.ocakavajOkno();
        spusti(['yuto-navrat', ...argv]);
    }

    _kartaSystemu(stav, znak, nadpis, krizik, obsah) {
        return rad(`yuto-riadok system ${stav}`, [
            new St.Bin({style_class: 'yuto-dlazdica', y_align: START, child: symbol(znak, 'yuto-dlazdica-symbol')}),
            stlpec('yuto-riadok-obsah', [
                rad('', [napis('yuto-riadok-projekt', nadpis, {x_expand: true}), krizik && tlacidlo('yuto-male', symbol('window-close', 'yuto-symbol-maly'), krizik[1], krizik[0])], {x_expand: true}),
                ...obsah,
            ], {x_expand: true}),
        ], {x_expand: true});
    }

    /** Systém sa sám nemení, tak aspoň ticho pripomenie, že zostarol. */
    _aktualizacia(den) {
        return this._kartaSystemu('stary', 'view-refresh', tr('Čas na aktualizáciu'), [tr('Odložiť o týždeň'), () => this.praca.volaj('Skry', '(s)', ['system'])], [
            napis('yuto-riadok-text', tr('Fedora pod systémom je z {}. Nová prinesie opravy prehliadača aj zabezpečenia. Stiahne sa asi 3 GB a postaví vedľa tejto, spustíš ju reštartom, keď budeš chcieť.', den), {zalom: true}),
            rad('yuto-tlacidla', [
                tlacidlo('yuto-tlacidlo hlavne', tr('Aktualizovať'), () => this._navrat('--aktualizuj')),
                tlacidlo('yuto-tlacidlo', tr('Pozrieť'), () => this._navrat()),
            ]),
        ]);
    }

    _stavba(s) {
        const text = {stavia: tr('Stavia sa nová verzia systému'), hotovo: tr('Nová verzia systému je pripravená'), vratene: tr('Návrat je pripravený'), zlyhalo: tr('Nová verzia sa nepodarila')}[s.stav] ?? s.stav;
        this._krok = napis('yuto-riadok-text', '', {zalom: true});
        this._podiel = new BarLevel({style_class: 'yuto-postup', x_expand: true, visible: s.stav === 'stavia'});
        const hotovo = s.stav !== 'stavia';
        return this._kartaSystemu(s.stav, s.stav === 'zlyhalo' ? 'dialog-warning' : 'yuto-navrat', text, hotovo && [tr('Odložiť'), () => this._system.zavri()], [
            this._krok,
            this._podiel,
            rad('yuto-tlacidla', [
                ['hotovo', 'vratene'].includes(s.stav) && tlacidlo('yuto-tlacidlo hlavne', tr('Reštartovať'), () => {
                    this._menu.close();
                    spusti(['gnome-session-quit', '--reboot']);
                }),
                tlacidlo('yuto-tlacidlo', hotovo ? tr('Pozrieť') : tr('Podrobnosti'), () => this._navrat()),
            ]),
        ]);
    }

    destroy() {
        if (this._tik)
            GLib.source_remove(this._tik);
        this.praca.disconnectObject(this);
        this._system.disconnectObject(this);
        this._menu.disconnectObject(this);
        this._riadky.clear();
    }
}

