// Dva lístky: ľavý si ty, pravý je Claude. Svieti ten, kto je na ťahu.
import Clutter from 'gi://Clutter';
import GObject from 'gi://GObject';
import St from 'gi://St';

const L = 'M54 96H46Q43 96 43 93C43 76 27 68 17 48C10 34 7.4 21 7.6 10.4Q7.7 7.6 10.4 8.2C32 13.4 57 41 57 74V93Q57 96 54 96Z';
const R = 'M46 96H54Q57 96 57 93C57 76 73 68 83 48C90 34 92.6 21 92.4 10.4Q92.3 7.6 89.6 8.2C68 13.4 43 41 43 74V93Q43 96 46 96Z';
const O = 'M50 44.01C54.34 53.04 57 63.23 57 74V93Q57 96 54 96H46Q43 96 43 93V74C43 63.23 45.66 53.04 50 44.01Z';

function rozober(d) {
    const v = [];
    let x = 0, y = 0;
    for (const [, p, zvysok] of d.matchAll(/([MHVQCZ])([^MHVQCZ]*)/g)) {
        const c = (zvysok.match(/-?\d*\.?\d+/g) ?? []).map(Number);
        switch (p) {
        case 'M': [x, y] = c; v.push(['moveTo', x, y]); break;
        case 'H': [x] = c; v.push(['lineTo', x, y]); break;
        case 'V': [y] = c; v.push(['lineTo', x, y]); break;
        case 'C': v.push(['curveTo', ...c]); [x, y] = c.slice(4); break;
        case 'Q': {
            const [a, b, m, n] = c;
            v.push(['curveTo', x + 2 / 3 * (a - x), y + 2 / 3 * (b - y), m + 2 / 3 * (a - m), n + 2 / 3 * (b - n), m, n]);
            [x, y] = [m, n];
            break;
        }
        case 'Z': v.push(['closePath']); break;
        }
    }
    return v;
}
const LAVY = rozober(L), PRAVY = rozober(R), SPOLOCNY = rozober(O);

// farba ľavého, pravého a spoločného kúska; `navrchu` je lístok, ktorý prekryje druhý
const STAVY = {
    ty: ['ty', 'bledy', null, 'lavy'],
    claude: ['bledy', 'claude', null, 'pravy'],
    spolu: ['ty', 'claude', 'spolu', 'pravy'],
    ticho: ['bledy', 'bledy', null, 'pravy'],
    stoji: ['sivy', 'sivy', null, 'pravy'],
};

export const Listky = GObject.registerClass(
class YutoListky extends St.DrawingArea {
    _init(velkost, stav = 'ticho', ine = {}) {
        const m = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        super._init({
            style_class: 'yuto-listky', width: velkost * m, height: velkost * m,
            x_align: Clutter.ActorAlign.CENTER, y_align: Clutter.ActorAlign.CENTER, ...ine,
        });
        this._stav = stav;
        this.connect('style-changed', () => this.queue_repaint());
    }

    get stav() {
        return this._stav;
    }

    set stav(s) {
        if (s === this._stav || !STAVY[s])
            return;
        this._stav = s;
        this.queue_repaint();
    }

    vfunc_repaint() {
        const cr = this.get_context();
        const [w, h] = this.get_surface_size();
        const k = Math.min(w, h) / 100;
        const node = this.get_theme_node();
        const [lavy, pravy, spolocny, navrchu] = STAVY[this._stav];
        const kresli = (cesta, meno) => {
            const [je, farba] = node.lookup_color(`-yuto-${meno}`, true);
            if (!je)
                return;
            for (const [f, ...a] of cesta)
                cr[f](...a);
            cr.setSourceColor(farba);
            cr.fill();
        };
        cr.translate((w - 100 * k) / 2, (h - 100 * k) / 2);
        cr.scale(k, k);
        if (navrchu === 'lavy') {
            kresli(PRAVY, pravy);
            kresli(LAVY, lavy);
        } else {
            kresli(LAVY, lavy);
            kresli(PRAVY, pravy);
        }
        if (spolocny)
            kresli(SPOLOCNY, spolocny);
        cr.$dispose();
    }
});
