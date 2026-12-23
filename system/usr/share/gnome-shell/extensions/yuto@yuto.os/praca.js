// Spojenie so službami: os.yuto.Praca (čo robí Claude) a os.yuto.System (stavba novej verzie).
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

import * as Signals from 'resource:///org/gnome/shell/misc/signals.js';

import {prijate} from './jazyk.js';

const PRAZDNY = {
    stav: 'ticho', projekt: '', cinnost: '', pocet: {caka: 0, pracuje: 0, hotovo: 0, zlyhalo: 0}, pauza: false,
    projekty_stav: {}, zhrnutie: '', prace: [], projekty: [], karty: [], ucet: null, stary: '',
};

export class Praca extends Signals.EventEmitter {
    constructor() {
        super();
        this.stav = PRAZDNY;
        this.spojene = false;
        this._koniec = new Gio.Cancellable();
        this._bus = Gio.DBus.session;
        this._odbery = [
            this._bus.signal_subscribe('os.yuto.Praca', 'org.freedesktop.DBus.Properties', 'PropertiesChanged', '/os/yuto/Praca', null,
                Gio.DBusSignalFlags.NONE, (_c, _s, _p, _i, _n, v) => {
                    const [, zmenene] = v.recursiveUnpack();
                    if (zmenene.Stav)
                        this._prijmi(zmenene.Stav);
                }),
            this._bus.signal_subscribe('os.yuto.Praca', 'os.yuto.Praca', 'Udalost', '/os/yuto/Praca', null,
                Gio.DBusSignalFlags.NONE, (_c, _s, _p, _i, _n, v) => this.emit('udalost', ...v.deepUnpack())),
        ];
        this._sleduj = Gio.bus_watch_name_on_connection(this._bus, 'os.yuto.Praca', Gio.BusNameWatcherFlags.AUTO_START,
            () => this._nacitaj(), () => this._stratene());
    }

    _nacitaj() {
        this._bus.call('os.yuto.Praca', '/os/yuto/Praca', 'org.freedesktop.DBus.Properties', 'Get',
            new GLib.Variant('(ss)', ['os.yuto.Praca', 'Stav']), new GLib.VariantType('(v)'), Gio.DBusCallFlags.NONE, 5000, this._koniec, (c, r) => {
                try {
                    this._prijmi(c.call_finish(r).recursiveUnpack()[0]);
                } catch (e) {
                    if (!e.matches?.(Gio.IOErrorEnum, Gio.IOErrorEnum.CANCELLED))
                        console.warn(`YUTO: služba neodpovedá: ${e.message}`);
                }
            });
    }

    _prijmi(json) {
        try {
            this.stav = {...PRAZDNY, ...JSON.parse(json)};
        } catch (e) {
            logError(e, 'YUTO: nečitateľný stav');
            return;
        }
        this.spojene = true;
        this.emit('zmena');
    }

    _stratene() {
        // karty nechá tak, aby sa plochy nezrútili, kým sa služba znova rozbehne
        this.stav = {...PRAZDNY, karty: this.stav.karty, projekty: this.stav.projekty};
        this.spojene = false;
        this.emit('zmena');
    }

    /** Zavolá metódu a vráti pole výsledkov; pri chybe vráti null. */
    volaj(metoda, typ = null, hodnoty = [], limit = 60000) {
        return new Promise(hotovo => {
            this._bus.call('os.yuto.Praca', '/os/yuto/Praca', 'os.yuto.Praca', metoda, typ ? new GLib.Variant(typ, hodnoty) : null, null,
                Gio.DBusCallFlags.NONE, limit, this._koniec, (c, r) => {
                    try {
                        hotovo(c.call_finish(r).deepUnpack());
                    } catch (e) {
                        console.warn(`YUTO: ${metoda}: ${e.message}`);
                        hotovo(null);
                    }
                });
        });
    }

    destroy() {
        this._koniec.cancel();
        this._odbery.forEach(i => this._bus.signal_unsubscribe(i));
        Gio.bus_unwatch_name(this._sleduj);
        this.disconnectAll();
    }
}

/** Čo sa deje so systémom: stavba novej verzie beží aj vtedy, keď Claude medzitým robí iné. */
export class System extends Signals.EventEmitter {
    constructor() {
        super();
        this.stavba = null;        // {verzia, stav: stavia|hotovo|zlyhalo|vratene, podiel, text}
        try {
            this._bus = Gio.DBus.system;
            this._odber = this._bus.signal_subscribe('os.yuto.System', 'os.yuto.System', 'Postup', '/os/yuto/System', null,
                Gio.DBusSignalFlags.NONE, (_c, _s, _p, _i, _n, v) => {
                    const [verzia, stav, podiel, text] = v.deepUnpack();
                    if (stav === 'vracia')      // panel počká na výsledok, priebeh ukazuje Návrat
                        return;
                    this.stavba = ['ostava', 'zrusene'].includes(stav) ? null : {verzia, stav, podiel, text: prijate(text)};
                    this.emit('zmena');
                });
        } catch (e) {
            console.warn(`YUTO: systémová zbernica: ${e.message}`);
        }
    }

    zavri() {
        this.stavba = null;
        this.emit('zmena');
    }

    destroy() {
        if (this._odber)
            this._bus.signal_unsubscribe(this._odber);
        this.disconnectAll();
    }
}
