// Malé pomôcky na skladanie plochy, aby ostatné súbory hovorili len o tom, čo robia.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Pango from 'gi://Pango';
import St from 'gi://St';

import {preklad, tvar} from './jazyk.js';

const tr = preklad('nastroje');

/** Rovnako ju volá aj služba (projekty.py), preto z jej časti slovníka. */
export const DOMOV = preklad('projekty')('Domov');
export const SUBORY = 'org.gnome.Nautilus.desktop';

export function rad(trieda, deti = [], ine = {}) {
    const b = new St.BoxLayout({style_class: trieda, ...ine});
    for (const d of deti) {
        if (d)
            b.add_child(d);
    }
    return b;
}

export function stlpec(trieda, deti = [], ine = {}) {
    return rad(trieda, deti, {orientation: Clutter.Orientation.VERTICAL, ...ine});
}

export function napis(trieda, text = '', {zalom = false, ...ine} = {}) {
    const l = new St.Label({style_class: trieda, text, y_align: zalom ? Clutter.ActorAlign.START : Clutter.ActorAlign.CENTER, ...ine});
    if (zalom) {
        l.clutter_text.line_wrap = true;
        l.clutter_text.line_wrap_mode = Pango.WrapMode.WORD_CHAR;
        l.clutter_text.ellipsize = Pango.EllipsizeMode.NONE;
    } else {
        l.clutter_text.ellipsize = Pango.EllipsizeMode.END;
    }
    return l;
}

export function symbol(meno, trieda = 'yuto-symbol', ine = {}) {
    return new St.Icon({icon_name: `${meno}-symbolic`, style_class: trieda, y_align: Clutter.ActorAlign.CENTER, ...ine});
}

/** Tlačidlo s textom alebo s ľubovoľným obsahom. `popis` číta čítačka obrazovky. */
export function tlacidlo(trieda, obsah, urob, popis = null, ine = {}) {
    const b = new St.Button({style_class: trieda, can_focus: true, track_hover: true, y_align: Clutter.ActorAlign.CENTER, ...ine});
    if (typeof obsah === 'string')
        b.label = obsah;
    else
        b.child = obsah;
    if (popis)
        b.accessible_name = popis;
    b.connect('clicked', (_b, ktore) => urob(ktore));
    return b;
}

export function klavesa(...mena) {
    return rad('yuto-klavesy', mena.map(m => new St.Label({style_class: 'yuto-klaves', text: m, y_align: Clutter.ActorAlign.CENTER})), {y_align: Clutter.ActorAlign.CENTER});
}

export function odznova(actor, deti) {
    actor.destroy_all_children();
    for (const d of deti) {
        if (d)
            actor.add_child(d);
    }
}

/** Počet slovom: jedna práca, dve práce, päť prác. */
const CISLA = tr('žiadna jedna dve tri štyri päť šesť sedem osem deväť desať').split(' ');
export function pocet(n, jedna, dve, pat) {
    return `${CISLA[n] ?? n} ${tvar(n, jedna, dve, pat)}`;
}

export function velke(s) {
    return s ? s[0].toLocaleUpperCase('sk') + s.slice(1) : '';
}

export function male(s) {
    // „Upravuje súbor“ → „upravuje súbor“, ale skratky a názvy nechá tak
    return s && s.length > 1 && s[1] === s[1].toLocaleLowerCase('sk') ? s[0].toLocaleLowerCase('sk') + s.slice(1) : s;
}

/** Čas tak, ako si ho človek vybral v Nastaveniach: 20:10 alebo 8:10 PM. */
export function hodiny(d) {
    return d.format(new Gio.Settings({schema_id: 'org.gnome.desktop.interface'}).get_string('clock-format') === '12h' ? '%-I:%M %p' : '%H:%M');
}

export function pred(sekundy) {
    const s = Math.max(0, Date.now() / 1000 - sekundy);
    if (s < 60)
        return tr('teraz');
    if (s < 3600)
        return tr('pred {} min', Math.floor(s / 60));
    if (s < 12 * 3600)
        return tr('pred {} h', Math.floor(s / 3600));
    const d = GLib.DateTime.new_from_unix_local(Math.floor(sekundy));
    return `${d.format(tr('%-d. %-m.'))} ${hodiny(d)}`;
}

export function trva(sekundy) {
    const s = Math.max(0, Date.now() / 1000 - sekundy);
    if (s < 60)
        return tr('teraz');
    return s < 3600 ? `${Math.floor(s / 60)} min` : `${Math.floor(s / 3600)} h ${Math.floor(s % 3600 / 60)} min`;
}

/** Bez dĺžňov, mäkčeňov a veľkých písmen, na hľadanie. */
export function holy(s) {
    return s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
}

export function zvuk(meno) {
    try {
        if (new Gio.Settings({schema_id: 'os.yuto.Shell'}).get_boolean('zvuky'))
            global.display.get_sound_player().play_from_theme(meno, 'YUTO OS', null);
    } catch (e) {
        logError(e, 'zvuk');
    }
}

export function spusti(argv) {
    try {
        Gio.Subprocess.new(argv, Gio.SubprocessFlags.NONE);
    } catch (e) {
        logError(e, argv[0]);
    }
}

export function casovac(ms, urob) {
    return GLib.timeout_add_once(GLib.PRIORITY_DEFAULT, ms, urob);
}
