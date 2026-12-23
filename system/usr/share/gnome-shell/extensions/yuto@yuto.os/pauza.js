// Pauza (Super + Esc): všetko, čo Claude robí, zostane stáť uprostred pohybu.
import Clutter from 'gi://Clutter';
import Meta from 'gi://Meta';
import St from 'gi://St';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';

import {Prekrytie} from './prekrytie.js';
import {Listky} from './listky.js';
import {klavesa, napis, odznova, pocet, rad, stlpec, symbol, tlacidlo, zvuk} from './nastroje.js';
import {preklad, tvar} from './jazyk.js';

const tr = preklad('pauza');

const {CENTER} = Clutter.ActorAlign;
const EFEKT = 'yuto-siva';

export class Pauza {
    constructor(cast) {
        Object.assign(this, cast);        // praca
        this._popis = napis('yuto-pauza-popis', '', {zalom: true});
        this._prace = stlpec('yuto-pauza-prace', [], {x_expand: true});
        this._dalej = tlacidlo('yuto-tlacidlo velke hlavne', rad('yuto-s-ikonou', [symbol('media-playback-start', 'yuto-symbol-maly'), new St.Label({text: tr('Pokračovať'), y_align: CENTER})], {x_align: CENTER}), () => this.pokracuj(), null, {x_expand: true});
        this._koniec = tlacidlo('yuto-tlacidlo velke', '', () => this._ukonci(), null, {x_expand: true});
        const karta = stlpec('', [
            new Listky(74, 'stoji'),
            new St.Label({style_class: 'yuto-pauza-nadpis', text: tr('Všetko stojí'), x_align: CENTER}),
            this._popis, this._prace,
            rad('yuto-pauza-tlacidla', [this._dalej, this._koniec], {x_expand: true}),
            rad('yuto-pauza-pata', [klavesa('Super', 'Esc'), napis('', tr('zastaví aj pustí')), klavesa('Esc'), napis('', tr('len schová túto kartu'))], {x_align: CENTER}),
        ], {x_align: CENTER, y_align: CENTER});
        this._prekrytie = new Prekrytie('yuto-pauza', karta, {clona: true});
        this._prekrytie.connect('zatvorene', () => this._sivo(false));
        this.praca.connectObject('zmena', () => this._obnov(), this);
        // čo pod kartou pribudne, kým všetko stojí (okno, pozadie práve pripojeného monitora), nech je tiež sivé
        this._pribudne = [[Main.layoutManager, 'monitors-changed'], [global.window_group, 'child-added']];
        this._pribudne.forEach(([kto, kedy]) => kto.connectObject(kedy, () => this._prekrytie.otvorene && this._sivo(true), this));
    }

    prepni() {
        if (this.praca.stav.pauza)
            this.pokracuj();
        else
            this.zastav();
    }

    zastav() {
        this._snimka = this.praca.stav.prace.filter(w => ['pracuje', 'caka'].includes(w.stav));
        this.praca.volaj('Pozastav');
        zvuk('pauza');
        this._naplnene = null;
        this._napln(this._snimka);
        this._sivo(true);
        this._prekrytie.otvor(this._dalej);
    }

    pokracuj() {
        this.praca.volaj('Pokracuj');
        zvuk('pokracuj');
        this._prekrytie.zatvor();
    }

    _ukonci() {
        this.praca.volaj('UkonciVsetko');
        this._prekrytie.zatvor();
    }

    _obnov() {
        if (!this._prekrytie.otvorene)
            return;
        const {pauza, prace} = this.praca.stav;
        if (pauza)
            this._napln(prace.filter(w => ['pracuje', 'caka'].includes(w.stav)));
    }

    _napln(prace) {
        const podpis = JSON.stringify(prace.map(w => [w.id, w.stav, w.cinnost, w.text]));
        if (podpis === this._naplnene)
            return;
        this._naplnene = podpis;
        const n = prace.length;
        this._popis.text = n === 0 ? tr('Claude práve nič nerobil. Kým ho nepustíš, nezačne ani nič nové.')
            : n === 1 ? tr('Claude mal rozrobenú jednu prácu. Zastavila sa uprostred a pohne sa, až keď povieš.')
                : tr('Claude mal {} {}. Zastavili sa uprostred a pohnú sa, až keď povieš.', tvar(n, 'rozrobenú', 'rozrobené', 'rozrobených'), pocet(n, 'prácu', 'práce', 'prác'));
        odznova(this._prace, prace.slice(0, 4).map(w => rad('yuto-pauza-praca', [
            new Listky(24, 'stoji'),
            stlpec('', [napis('yuto-pauza-projekt', w.projekt), napis('yuto-pauza-cinnost', (w.stav === 'caka' ? w.text : w.cinnost) || w.nazov)], {x_expand: true, y_align: CENTER}),
        ], {x_expand: true})));
        this._prace.visible = n > 0;
        this._koniec.visible = n > 0;
        this._koniec.label = n === 1 ? tr('Ukončiť prácu') : n === 2 ? tr('Ukončiť obe') : tr('Ukončiť všetky');
    }

    /**
     * Všetko pod kartou. Okná a pozadia po jednom, nie celá skupina naraz: tá sa kreslí po obrazovkách,
     * efekt by si z nej zapamätal len prvú a na druhej by nebolo pod závojom nič.
     */
    _podKartou() {
        const skupina = a => a === global.window_group || a === global.top_window_group || a instanceof Meta.BackgroundGroup;
        const chod = a => skupina(a) ? a.get_children().flatMap(chod) : [a];
        return Main.layoutManager.uiGroup.get_children().filter(a => a !== this._prekrytie).flatMap(chod);
    }

    /** Plocha pod kartou stratí farbu, lebo sa na nej nič nehýbe. */
    _sivo(ano) {
        for (const a of this._podKartou()) {
            if (ano && !a.get_effect(EFEKT))
                a.add_effect_with_name(EFEKT, new Clutter.DesaturateEffect({factor: 0}));
            if (a.get_effect(EFEKT)) {
                a.ease_property(`@effects.${EFEKT}.factor`, ano ? 1 : 0, {
                    duration: 260, mode: Clutter.AnimationMode.EASE_OUT_QUAD,
                    onComplete: () => ano || a.remove_effect_by_name(EFEKT),
                });
            }
        }
    }

    destroy() {
        this.praca.disconnectObject(this);
        this._pribudne.forEach(([kto]) => kto.disconnectObject(this));
        this._sivo(false);
        this._prekrytie.destroy();
    }
}
