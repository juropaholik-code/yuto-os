// Karta projektu = plocha. Poradie plôch drží poradie kariet, Domov je vždy prvý.
import Gio from 'gi://Gio';
import Meta from 'gi://Meta';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as Signals from 'resource:///org/gnome/shell/misc/signals.js';

import {DOMOV, casovac, spusti} from './nastroje.js';

export class Plochy extends Signals.EventEmitter {
    constructor(praca) {
        super();
        this._praca = praca;
        this._wm = global.workspace_manager;
        this._nastavenia = new Gio.Settings({schema_id: 'org.gnome.desktop.wm.preferences'});
        this.nazvy = [DOMOV];
        this._potom = null;
        this._vpusti = 0;
        praca.connectObject('zmena', () => this._zosulad(), this);
        this._wm.connectObject('active-workspace-changed', () => this.emit('zmena'), this);
        global.display.connectObject('window-demands-attention', (_d, okno) => {
            // okno, ktoré si človek práve vyžiadal, má prísť dopredu a nie len blikať
            if (Date.now() < this._vpusti)
                Main.activateWindow(okno);
        }, this);
        this._zosulad();
    }

    get aktivny() {
        return this.nazvy[this._wm.get_active_workspace_index()] ?? DOMOV;
    }

    /** Priečinok projektu, na ktorého ploche človek je; na Domove prázdny. */
    get cesta() {
        const nazov = this.aktivny;
        return nazov === DOMOV ? '' : this._praca.stav.projekty.find(p => p.nazov === nazov)?.cesta ?? '';
    }

    /** Súbory na ploche projektu začnú v jeho priečinku a vo vlastnom okne, inak by sa pripojili ako karta k oknu iného projektu.
     *  Terminál si priečinok zistí sám cez D-Bus. */
    otvorPriecinok(cesta = this.cesta) {
        if (!cesta)
            return false;
        this.ocakavajOkno();
        spusti(['nautilus', '--new-window', cesta]);
        return true;
    }

    _zosulad() {
        const chcem = this._praca.stav.karty;
        if (!this._praca.spojene || !chcem.length)
            return;
        const cas = global.get_current_time();
        for (let i = this.nazvy.length - 1; i > 0; i--) {
            if (!chcem.includes(this.nazvy[i]))
                this._zatvor(i, cas);
        }
        for (const n of chcem) {
            if (!this.nazvy.includes(n))
                this.nazvy.push(n);
        }
        while (this._wm.n_workspaces < this.nazvy.length)
            this._wm.append_new_workspace(false, cas);
        for (let i = this._wm.n_workspaces - 1; i >= this.nazvy.length; i--)
            this._presunOkna(i, 0), this._wm.remove_workspace(this._wm.get_workspace_by_index(i), cas);
        chcem.forEach((n, i) => {
            const t = this.nazvy.indexOf(n);
            if (t !== i) {
                this._wm.reorder_workspace(this._wm.get_workspace_by_index(t), i);
                this.nazvy.splice(i, 0, ...this.nazvy.splice(t, 1));
            }
        });
        if (this._nastavenia.get_int('num-workspaces') !== this.nazvy.length)
            this._nastavenia.set_int('num-workspaces', this.nazvy.length);
        if (this._potom && this.nazvy.includes(this._potom)) {
            const n = this._potom;
            this._potom = null;
            this._prepni(n);
        }
        this.emit('zmena');
    }

    _presunOkna(z, na) {
        const ciel = this._wm.get_workspace_by_index(na);
        for (const w of this._wm.get_workspace_by_index(z).list_windows()) {
            if (!w.is_on_all_workspaces())
                w.change_workspace(ciel);
        }
    }

    _zatvor(i, cas) {
        const plocha = this._wm.get_workspace_by_index(i);
        if (plocha) {
            if (plocha.active)
                this._wm.get_workspace_by_index(0).activate(cas);
            this._presunOkna(i, 0);
            this._wm.remove_workspace(plocha, cas);
        }
        this.nazvy.splice(i, 1);
    }

    _prepni(nazov) {
        this._wm.get_workspace_by_index(this.nazvy.indexOf(nazov))?.activate(global.get_current_time());
    }

    /** Prejde na plochu projektu; keď ešte nemá kartu, otvorí ju. */
    ukaz(nazov) {
        Main.overview.hide();
        if (this.nazvy.includes(nazov)) {
            this._prepni(nazov);
        } else {
            this._potom = nazov;
            this._praca.volaj('OtvorProjekt', '(s)', [nazov]);
        }
    }

    zavri(nazov) {
        this._praca.volaj('ZavriProjekt', '(s)', [nazov]);
    }

    /** Okno alebo karta terminálu, v ktorej daná práca beží. */
    ukazPracu(w) {
        this._vpusti = Date.now() + 5000;
        const okno = global.get_window_actors().map(a => a.meta_window)
            .find(o => o.window_type === Meta.WindowType.NORMAL && w.okna.includes(o.get_pid()));
        if (okno && !w.karta) {
            Main.activateWindow(okno);
            Main.overview.hide();
            return;
        }
        if (this._praca.stav.projekty.some(p => p.nazov === w.projekt))
            this.ukaz(w.projekt);
        // plocha sa stihne prepnúť skôr, než sa na nej otvorí okno
        casovac(150, () => this._praca.volaj('Otvor', '(s)', [w.id]));
    }

    ocakavajOkno() {
        this._vpusti = Date.now() + 5000;
    }

    destroy() {
        this._praca.disconnectObject(this);
        this._wm.disconnectObject(this);
        global.display.disconnectObject(this);
        this.disconnectAll();
    }
}
