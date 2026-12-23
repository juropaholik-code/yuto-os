// Jazyk lišty: ten istý slovník a tie isté pravidlá ako v aplikáciách (yuto/jazyk.py).
import GLib from 'gi://GLib';

const SLOVNIK = '/usr/share/yuto/jazyk/en.json';
export const JAZYK = /^sk(?![a-z])/.test(GLib.getenv('YUTO_JAZYK') || GLib.get_language_names()[0]) ? 'sk' : 'en';

const slovnik = (() => {
    if (JAZYK === 'sk')
        return {};
    try {
        return JSON.parse(new TextDecoder().decode(GLib.file_get_contents(SLOVNIK)[1]));
    } catch (e) {
        logError(e, 'YUTO: slovník');
        return {};
    }
})();
const dopln = (t, a) => a.length ? t.replace(/\{(\d*)\}/g, (() => { let i = 0; return (_, n) => a[n === '' ? i++ : Number(n)]; })()) : t;

/** `tr('Pokračovať')` pre jednu časť lišty; tá môže mať pre text vlastný preklad, inak platí spoločný. */
export function preklad(cast = '') {
    const d = {...slovnik[''], ...slovnik[cast]};
    return (text, ...a) => dopln(d[text] ?? text, a);
}
const tr = preklad();

/** Tvar slova podľa počtu: 1 práca, 2 práce, 5 prác; angličtina má v slovníku len dva. */
export function tvar(n, jeden, dva, pat) {
    const f = tr(`${jeden}|${dva}|${pat}`).split('|');
    return n === 1 ? f[0] : f.length === 2 || n > 1 && n < 5 ? f[1] : f[2];
}

/** Správa od služby systému: hovorí vždy po slovensky, lebo beží pre všetkých naraz, a preloží sa až tu. */
export function prijate(text) {
    const d = slovnik.spravca ?? {};
    if (!text || d[text])
        return d[text] ?? text;
    for (const [sk, en] of Object.entries(d)) {
        const m = sk.includes('{}') && text.match(new RegExp(`^${sk.split('{}').map(x => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('([^]*)')}$`));
        if (m)
            return dopln(en, m.slice(1).map(x => d[x] ?? x));
    }
    return text;
}
