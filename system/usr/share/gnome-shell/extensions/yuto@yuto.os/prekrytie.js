// Karta nad celou plochou, ktorá si vezme klávesnicu (Zadanie a Pauza).
import Atk from 'gi://Atk';
import Clutter from 'gi://Clutter';
import GObject from 'gi://GObject';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as Layout from 'resource:///org/gnome/shell/ui/layout.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

export const Prekrytie = GObject.registerClass({
    Signals: {'zatvorene': {}},
}, class YutoPrekrytie extends St.Widget {
    _init(trieda, karta, {clona = false, vyska = null} = {}) {
        super._init({style_class: 'yuto-prekrytie', visible: false, reactive: true, accessible_role: Atk.Role.DIALOG});
        this.add_constraint(new Clutter.BindConstraint({source: global.stage, coordinate: Clutter.BindCoordinate.ALL}));
        this._clona = new St.Widget({style_class: clona ? 'yuto-clona' : '', reactive: true});
        this._clona.add_constraint(new Clutter.BindConstraint({source: global.stage, coordinate: Clutter.BindCoordinate.SIZE}));
        const klik = new Clutter.ClickGesture();
        klik.connect('recognize', () => this.zatvor());
        this._clona.add_action(klik);
        this.add_child(this._clona);
        this._monitor = new Layout.MonitorConstraint();
        this._miesto = new St.Widget({layout_manager: new Clutter.BinLayout()});
        this._miesto.add_constraint(this._monitor);
        this.add_child(this._miesto);
        this.karta = karta;
        this._vyska = vyska;                // kde na výšku obrazovky má karta začínať; null = v strede
        karta.add_style_class_name(trieda);
        karta.set({reactive: true, x_expand: true, y_expand: true});
        this._miesto.add_child(karta);
        const klavesy = new Clutter.KeyController();
        klavesy.connect('key-press', () => {
            const [, symbol] = klavesy.get_key();
            if (symbol !== Clutter.KEY_Escape)
                return Clutter.EVENT_PROPAGATE;
            this.zatvor();
            return Clutter.EVENT_STOP;
        });
        this.add_action(klavesy);
        Main.layoutManager.uiGroup.add_child(this);
        global.focus_manager.add_group(karta);
        this._zaber = null;
        Main.layoutManager.connectObject('system-modal-opened', () => this.zatvor(), this);
        this.connect('destroy', () => {
            Main.layoutManager.disconnectObject(this);
            this._pustiZaber();
        });
    }

    get otvorene() {
        return this._zaber !== null;
    }

    otvor(fokus) {
        if (this._zaber)
            return;
        this._monitor.index = global.display.get_current_monitor();
        if (this._vyska !== null) {
            const {height} = Main.layoutManager.monitors[this._monitor.index];
            this.karta.y_align = Clutter.ActorAlign.START;
            this.karta.style = `margin-top: ${Math.round(height * this._vyska / St.ThemeContext.get_for_stage(global.stage).scale_factor)}px`;
        }
        Main.layoutManager.uiGroup.set_child_above_sibling(this, null);
        this.show();
        this._zaber = Main.pushModal(this, {actionMode: Shell.ActionMode.POPUP});
        this.remove_all_transitions();
        this.opacity = 0;
        this.karta.set_pivot_point(0.5, 0.2);
        this.karta.set({scale_x: 0.96, scale_y: 0.96, translation_y: 14});
        this.ease({opacity: 255, duration: 130, mode: Clutter.AnimationMode.EASE_OUT_QUAD});
        this.karta.ease({scale_x: 1, scale_y: 1, translation_y: 0, duration: 220, mode: Clutter.AnimationMode.EASE_OUT_QUINT});
        fokus?.grab_key_focus();
    }

    _pustiZaber() {
        if (this._zaber)
            Main.popModal(this._zaber);
        this._zaber = null;
    }

    zatvor(posun = 8) {
        if (!this._zaber)
            return;
        this._pustiZaber();
        this.karta.ease({translation_y: posun, duration: 160, mode: Clutter.AnimationMode.EASE_IN_QUAD});
        this.ease({opacity: 0, duration: 140, mode: Clutter.AnimationMode.EASE_OUT_QUAD, onComplete: () => this.hide()});
        this.emit('zatvorene');
    }
});
