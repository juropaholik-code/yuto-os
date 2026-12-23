// Zamknutá obrazovka: noc na kopci, veľké hodiny a jedna veta o tom, čo Claude medzitým robí.
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import St from 'gi://St';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {InjectionManager} from 'resource:///org/gnome/shell/extensions/extension.js';
import {UnlockDialog} from 'resource:///org/gnome/shell/ui/unlockDialog.js';
import {UserWidget} from 'resource:///org/gnome/shell/ui/userWidget.js';
import {AuthPrompt} from 'resource:///org/gnome/shell/gdm/authPrompt.js';

import {Listky} from './listky.js';
import {napis, rad, stlpec} from './nastroje.js';
import {preklad} from './jazyk.js';

const tr = preklad('zamok');

const {START} = Clutter.ActorAlign;

/** Všetko vľavo, aby vpravo zostal výhonok; upozornenia a tlačidlá v rohoch. */
const Rozlozenie = GObject.registerClass(
class YutoRozlozenieZamku extends Clutter.LayoutManager {
    _init(stlp, upozornenia, vlavoDole, vpravoDole) {
        super._init();
        Object.assign(this, {_stlp: stlp, _upozornenia: upozornenia, _vlavoDole: vlavoDole, _vpravoDole: vpravoDole});
    }

    vfunc_get_preferred_width() {
        return [0, 0];
    }

    vfunc_get_preferred_height() {
        return [0, 0];
    }

    vfunc_allocate(_c, box) {
        const [w, h] = box.get_size();
        const m = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        const daj = (a, x, y, sirka, vyska) => a.allocate(new Clutter.ActorBox({x1: x, y1: y, x2: x + sirka, y2: y + vyska}));
        const lavy = Math.round(Math.min(96 * m, w * 0.07));
        const [, , sirka] = this._stlp.get_preferred_size();
        const [, vyska] = this._stlp.get_preferred_height(sirka);
        const hore = Math.round(Math.max(48 * m, h * 0.17));
        daj(this._stlp, lavy, hore, Math.min(sirka, w - 2 * lavy), Math.min(vyska, h - hore));
        const [, , uw, uh] = this._upozornenia.get_preferred_size();
        const volne = Math.max(0, h - hore - vyska - 2 * lavy);
        daj(this._upozornenia, lavy, h - Math.min(uh, volne) - lavy / 2, uw, Math.min(uh, volne));
        for (const [a, vpravo] of [[this._vlavoDole, false], [this._vpravoDole, true]]) {
            const [, , aw, ah] = a.get_preferred_size();
            daj(a, vpravo ? w - aw : 0, h - ah, aw, ah);
        }
    }
});

export class Zamok {
    constructor(praca) {
        this._praca = praca;
        this._zmeny = new InjectionManager();
        const zamok = this;
        const p = UnlockDialog.prototype;
        this._zmeny.overrideMethod(p, '_createBackground', () => function (i) {
            const m = Main.layoutManager.monitors[i];
            this._backgroundGroup.add_child(new St.Widget({style_class: 'yuto-zamok-pozadie', x: m.x, y: m.y, width: m.width, height: m.height}));
        });
        this._zmeny.overrideMethod(p, '_updateBackgroundEffects', () => function () {});
        this._zmeny.overrideMethod(p, '_init', povodne => function (...a) {
            povodne.apply(this, a);
            zamok._prerob(this);
        });
        // malý obrázok s menom v riadku a pod ním heslo, všetko zarovnané na hodiny
        this._zmeny.overrideMethod(AuthPrompt.prototype, 'setUser', () => function (user) {
            this._userWell.get_child()?.destroy();
            this._userWell.set_child(new UserWidget(user, Clutter.Orientation.HORIZONTAL));
            this._userWell.x_align = START;
        });
        // tlačidlo Späť je len pri viacerých krokoch; inak by držalo miesto a heslo by nesedelo pod hodinami
        this._zmeny.overrideMethod(AuthPrompt.prototype, '_updateCancelButton', povodne => function () {
            povodne.call(this);
            this.cancelButton.visible = this.cancelButton.reactive;
            const vyvazenie = this._mainBox.get_last_child();
            if (vyvazenie && vyvazenie !== this.cancelButton)
                vyvazenie.visible = this.cancelButton.reactive;
        });
        this._zmeny.overrideMethod(p, '_ensureAuthPrompt', povodne => function (...a) {
            const novy = !this._authPrompt;
            povodne.apply(this, a);
            if (!novy || !this._authPrompt)
                return;
            const h = this._authPrompt;
            h.x_align = START;
            h.add_style_class_name('yuto-odomknutie');
            h._capsLockWarningLabel.x_align = START;
            h._message.x_align = START;
            h._updateCancelButton();
        });
        // hodiny ostávajú aj pri zadávaní hesla, heslo sa vysunie pod nimi
        this._zmeny.overrideMethod(p, '_setTransitionProgress', povodne => function (x) {
            povodne.call(this, x);
            this._clock.set({visible: true, opacity: 255, scale_x: 1, scale_y: 1, translation_y: 0});
            this._promptBox.set({scale_x: 1, scale_y: 1, translation_y: 12 * (1 - x)});
            this._yutoVyzva?.set({opacity: 255 * (1 - x), visible: x < 1});
        });
    }

    _prerob(d) {
        const {_clock: hodiny, _promptBox: heslo, _stack: stoh} = d;
        const hlavny = stoh.get_parent();
        for (const a of [hodiny, heslo])
            a.get_parent().remove_child(a);
        hodiny.set({x_align: START, x_expand: true});
        hodiny._time.x_align = START;
        hodiny._date.hide();
        hodiny._hint.hide();
        const datum = napis('yuto-zamok-datum', '', {x_align: START});
        const obnovDatum = () => (datum.text = GLib.DateTime.new_now_local().format(tr('%A %-d. %B')));
        hodiny._wallClock.connect('notify::clock', obnovDatum);
        obnovDatum();
        const veta = napis('yuto-zamok-veta');
        const listky = new Listky(18, 'spolu');
        const suhrn = rad('yuto-zamok-suhrn', [listky, veta], {x_align: START});
        const obnovSuhrn = () => {
            const {zhrnutie, stav} = this._praca.stav;
            veta.text = zhrnutie;
            listky.stav = stav === 'ticho' ? 'ticho' : stav === 'stoji' ? 'stoji' : 'spolu';
            suhrn.visible = !!zhrnutie;
        };
        this._praca.connectObject('zmena', obnovSuhrn, d);
        obnovSuhrn();
        d._yutoVyzva = napis('yuto-zamok-vyzva', tr('Klikni alebo stlač kláves'), {x_align: START});
        const dolu = new St.Widget({layout_manager: new Clutter.BinLayout(), x_align: START});
        heslo.x_align = START;
        dolu.add_child(d._yutoVyzva);
        dolu.add_child(heslo);
        const stlp = stlpec('yuto-zamok', [hodiny, datum, suhrn, dolu]);
        hlavny.add_child(stlp);
        hlavny.layout_manager = new Rozlozenie(stlp, d._notificationsBox, d._authIndicatorButton, d._bottomButtonGroup);
        stoh.hide();
    }

    destroy() {
        this._zmeny.clear();
    }
}
