// Povolenie: práva správcu dostane len jeden presný príkaz, a to s dôvodom ľudskou rečou a s tvojím heslom.
import Clutter from 'gi://Clutter';
import St from 'gi://St';
import Gettext from 'gettext';

import {InjectionManager} from 'resource:///org/gnome/shell/extensions/extension.js';
import {ModalDialog} from 'resource:///org/gnome/shell/ui/modalDialog.js';

import {Listky} from './listky.js';
import {napis, rad, stlpec, symbol, zvuk} from './nastroje.js';
import {preklad, prijate} from './jazyk.js';

const tr = preklad('povolenie');

const {CENTER} = Clutter.ActorAlign;
const NASE = 'os.yuto.System.';
const ZLE_HESLO = Gettext.domain('gnome-shell').gettext('Sorry, that didn’t work. Please try again.');
const POPIS = {spusti: tr('Spustí sa presne tento príkaz a nič iné'), postav: tr('V systéme sa zmení presne toto'), vrat: tr('Po reštarte sa spustí táto verzia')};

export class Povolenie {
    constructor() {
        // Agenta na heslá si Shell vytvára na pozadí a niekedy vzniknú dvaja. Preto sa nečaká na agenta, ale na samotné okno.
        const my = this;
        this._zasahy = new InjectionManager();
        this._zasahy.overrideMethod(ModalDialog.prototype, 'open', povodne => function (...a) {
            try {
                my._prerob(this);
            } catch (e) {
                logError(e, 'YUTO: povolenie');
            }
            return povodne.apply(this, a);
        });
    }

    _prerob(d) {
        if (d._yuto || !d.actionId?.startsWith(NASE))
            return;
        d._yuto = true;
        const druh = d.actionId.slice(NASE.length);
        const [kto = '', projekt = '', dovod = '', ...prikaz] = d.message.split('\n');
        const claude = kto === 'claude';
        // čo sa má spustiť, ukáže presne tak, ako to prišlo; vety samotnej služby (stavba, návrat) preloží
        const presne = druh === 'spusti';
        const riadok = r => presne ? r : prijate(r).replace(/^([+-] (?:\[[^\]]*\] )?)\(binárny súbor\)$/, (_, z) => z + tr('(binárny súbor)'));
        const obsah = d.contentLayout;
        for (const c of obsah.get_children())
            c.hide();
        for (const a of [d._passwordEntry, d._errorMessageLabel, d._infoMessageLabel])
            a.get_parent()?.remove_child(a);
        d._passwordEntry.set({x_align: Clutter.ActorAlign.FILL, x_expand: true});
        d._passwordEntry.add_style_class_name('yuto-heslo');
        d._errorMessageLabel.add_style_class_name('yuto-chyba');
        d._errorMessageLabel.connect('notify::text', l => l.text === ZLE_HESLO && (l.text = tr('Heslo nesedí. Skús to znova.')));
        const heslo = napis('yuto-povolenie-popisok', tr('Tvoje heslo'));
        d._passwordEntry.bind_property('visible', heslo, 'visible', 2 /* hneď zosúladiť */);
        const okno = stlpec('yuto-povolenie-obsah', [
            rad('yuto-povolenie-hore', [
                new St.Bin({style_class: `yuto-dlazdica velka ${claude ? 'claude' : 'ty'}`, y_align: CENTER, child: claude ? new Listky(30, 'claude') : symbol('dialog-password', 'yuto-dlazdica-symbol')}),
                stlpec('', [
                    napis('yuto-povolenie-nadpis', claude ? tr('Claude chce práva správcu') : tr('Treba práva správcu')),
                    projekt && napis('yuto-povolenie-projekt', ['Systém', preklad('projekty')('Systém')].includes(projekt) ? tr('Zmena systému') : tr('Projekt {}', projekt)),
                ], {y_align: CENTER, x_expand: true}),
            ], {x_expand: true}),
            napis('yuto-povolenie-dovod', (presne ? dovod : prijate(dovod)) || tr('Dôvod neuviedol.'), {zalom: true, x_expand: true}),
            napis('yuto-povolenie-popisok', POPIS[druh] ?? ''),
            new St.ScrollView({style_class: 'yuto-prikaz-posuv', overlay_scrollbars: true, x_expand: true, child: rad('yuto-prikaz', [napis('', prikaz.map(riadok).join('\n'), {zalom: true, x_expand: true})], {x_expand: true})}),
            heslo, d._passwordEntry, d._errorMessageLabel, d._infoMessageLabel,
        ], {x_expand: true});
        obsah.add_child(okno);
        d.dialogLayout._dialog.add_style_class_name('yuto-povolenie');
        d._cancelButton.label = tr('Zamietnuť');
        d._okButton.label = druh === 'spusti' ? tr('Povoliť raz') : druh === 'vrat' ? (dovod.startsWith('Ostať') ? tr('Ostať') : tr('Vrátiť')) : tr('Povoliť');
        d._okButton.add_style_class_name('hlavne');
        zvuk('povolenie');
    }

    destroy() {
        this._zasahy.clear();
    }
}
