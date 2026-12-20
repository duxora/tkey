// Writes the focused window's application id to $XDG_RUNTIME_DIR/tkey-focus.
// The tkey daemon reads that file; it cannot ask the compositor itself.
import GLib from 'gi://GLib';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

export default class TkeyFocus extends Extension {
    enable() {
        this._path = GLib.build_filenamev([GLib.get_user_runtime_dir(), 'tkey-focus']);
        this._id = global.display.connect('notify::focus-window', () => this._write());
        this._write();
    }

    disable() {
        global.display.disconnect(this._id);
        this._id = null;
        GLib.unlink(this._path);
    }

    _write() {
        const win = global.display.focus_window;
        const cls = win ? win.get_wm_class() || '' : '';
        try {
            GLib.file_set_contents(this._path, `${cls}\n`);
        } catch (e) {
            console.error(`tkey-focus: ${e.message}`);
        }
    }
}
