"""End to end without hardware: physical key events -> daemon -> virtual
key events -> libxkbcommon -> the text an application would hold."""

import argparse
import os
import unittest

from evdev import ecodes as e

from tkey.charmap import DIGIT_KEYCODE, KEYCODE
from tkey.daemon import Daemon
from tkey.engine import Engine
from tools.xkbsim import App

EXTRA = {" ": e.KEY_SPACE, "\b": e.KEY_BACKSPACE, ".": e.KEY_DOT}


def make(method="vni"):
    d = Daemon.__new__(Daemon)
    d.args = argparse.Namespace(delay_us=0)
    d.engine = Engine(method)
    d.enabled, d.caps, d.combo = True, False, False
    d.held, d.swallowed, d.down = set(), set(), set()
    app = App()
    pressed = set()

    def write(code, value):
        """Like the kernel: a press of a key that is already down, or a
        release of one that is up, changes nothing and is dropped."""
        if (code in pressed) == bool(value):
            return
        (pressed.add if value else pressed.discard)(code)
        app.key(code, value)

    d._write = write
    d.toggle_calls = 0
    return d, app


def type_text(d, text):
    """Lowercase = plain key; uppercase = Shift held around the key."""
    for ch in text:
        low = ch.lower()
        code = KEYCODE.get(low) or DIGIT_KEYCODE.get(ch) or EXTRA[ch]
        if ch != low:
            d.on_key(e.KEY_LEFTSHIFT, 1)
        d.on_key(code, 1)
        d.on_key(code, 0)
        if ch != low:
            d.on_key(e.KEY_LEFTSHIFT, 0)


def roll(d, text):
    """Fast typing: each key goes down before the previous one comes up."""
    prev = None
    for ch in text:
        code = KEYCODE.get(ch) or DIGIT_KEYCODE.get(ch) or EXTRA[ch]
        d.on_key(code, 1)
        if prev is not None:
            d.on_key(prev, 0)
        prev = code
    d.on_key(prev, 0)


CASES_VNI = {
    "test tie6ng1 vie6t5": "test tiếng việt",
    "tie61ng vie65t": "tiếng việt",
    "Vie65t Nam": "Việt Nam",
    "d9uong72 pho61": "đường phố",
    "hoa2n ha3o": "hoàn hảo",
    "hoa2n\b": "hòa",
    "nguoi72 ta": "người ta",
    "a11 abc1 2025": "a1 abc1 2025",
    "NGUYE64N": "NGUYỄN",
    "toi6 d9i.": "tôi đi.",
}
CASES_TELEX = {
    "tieesng vieejt": "tiếng việt",
    "DDuowngf": "Đường",
    "nguwowif": "người",
    "ass aaa": "as aa",
}


class DaemonTest(unittest.TestCase):
    def test_vni(self):
        for keys, want in CASES_VNI.items():
            with self.subTest(keys=keys):
                d, app = make()
                type_text(d, keys)
                self.assertEqual(app.text, want)

    def test_telex(self):
        for keys, want in CASES_TELEX.items():
            with self.subTest(keys=keys):
                d, app = make("telex")
                type_text(d, keys)
                self.assertEqual(app.text, want)

    def test_rollover_keeps_every_letter(self):
        for keys, want in {"luc1 ": "lúc ", "ma6t1 ": "mất ", "cuoi61 ": "cuối ",
                           "moi71 ": "mới ", "tie6ng1 vie6t5 ": "tiếng việt ",
                           "nguoi72 ": "người "}.items():
            with self.subTest(keys=keys):
                d, app = make()
                roll(d, keys)
                self.assertEqual(app.text, want)

    def test_caps_lock(self):
        d, app = make()
        d.on_key(e.KEY_CAPSLOCK, 1)
        d.on_key(e.KEY_CAPSLOCK, 0)
        d.caps = True       # the real daemon learns this from the LED event
        type_text(d, "vie65t")
        self.assertEqual(app.text, "VIỆT")

    def test_shift_held_through_a_rewrite(self):
        d, app = make("telex")
        d.on_key(e.KEY_LEFTSHIFT, 1)
        for ch in "aa":
            d.on_key(KEYCODE[ch], 1)
            d.on_key(KEYCODE[ch], 0)
        d.on_key(KEYCODE["b"], 1)
        d.on_key(KEYCODE["b"], 0)
        d.on_key(e.KEY_LEFTSHIFT, 0)
        self.assertEqual(app.text, "ÂB")

    def test_shortcut_is_untouched_and_resets_the_word(self):
        d, app = make()
        type_text(d, "a")
        d.on_key(e.KEY_LEFTCTRL, 1)
        d.on_key(KEYCODE["a"], 1)
        d.on_key(KEYCODE["a"], 0)
        d.on_key(e.KEY_LEFTCTRL, 0)
        type_text(d, "1")
        self.assertTrue(app.text.endswith("1"))

    def test_ctrl_shift_alt_toggles(self):
        d, app = make()
        d.toggle = lambda: setattr(d, "enabled", not d.enabled)
        for code in (e.KEY_LEFTCTRL, e.KEY_LEFTSHIFT, e.KEY_LEFTALT):
            d.on_key(code, 1)
        for code in (e.KEY_LEFTALT, e.KEY_LEFTSHIFT, e.KEY_LEFTCTRL):
            d.on_key(code, 0)
        self.assertFalse(d.enabled)
        type_text(d, "a1")
        self.assertEqual(app.text, "a1")

    def test_two_of_the_three_keys_do_not_toggle(self):
        for pair in ((e.KEY_LEFTCTRL, e.KEY_LEFTSHIFT), (e.KEY_LEFTCTRL, e.KEY_LEFTALT),
                     (e.KEY_LEFTSHIFT, e.KEY_LEFTALT)):
            d, _ = make()
            d.toggle = lambda: setattr(d, "enabled", not d.enabled)
            for code in pair:
                d.on_key(code, 1)
            for code in pair:
                d.on_key(code, 0)
            self.assertTrue(d.enabled, pair)

    def test_hotkey_with_a_letter_is_a_shortcut_not_a_toggle(self):
        d, _ = make()
        d.toggle = lambda: setattr(d, "enabled", not d.enabled)
        for code in (e.KEY_LEFTCTRL, e.KEY_LEFTSHIFT, e.KEY_LEFTALT):
            d.on_key(code, 1)
        d.on_key(KEYCODE["t"], 1)
        d.on_key(KEYCODE["t"], 0)
        for code in (e.KEY_LEFTALT, e.KEY_LEFTSHIFT, e.KEY_LEFTCTRL):
            d.on_key(code, 0)
        self.assertTrue(d.enabled)

    def test_off_in_a_terminal_and_back_on_outside(self):
        import tempfile
        d, app = make()
        with tempfile.NamedTemporaryFile("w+", suffix="-tkey-focus") as f:
            d.focus_path = f.name

            def focus(cls):
                f.seek(0); f.truncate(); f.write(cls + "\n"); f.flush()

            focus("com.mitchellh.ghostty")
            type_text(d, "co1 ")
            self.assertTrue(d.blocked)
            focus("firefox")
            type_text(d, "co1 ")
            self.assertFalse(d.blocked)
            self.assertEqual(app.text, "co1 có ")

    def test_focus_change_starts_a_new_word(self):
        import tempfile
        d, app = make()
        with tempfile.NamedTemporaryFile("w+", suffix="-tkey-focus") as f:
            d.focus_path = f.name
            f.write("firefox\n"); f.flush()
            type_text(d, "co")
            f.seek(0); f.truncate(); f.write("slack\n"); f.flush()
            type_text(d, "1")
            self.assertEqual(app.text, "co1")

    def test_no_focus_file_never_blocks(self):
        d, app = make()
        d.focus_path = "/nonexistent/tkey-focus"
        type_text(d, "co1")
        self.assertEqual(app.text, "có")

    def test_watch_reports_a_rewritten_file(self):
        import select, tempfile
        from tkey.daemon import IN_CLOSE_WRITE, IN_MOVED_TO, Watch
        with tempfile.TemporaryDirectory() as folder:
            watch = Watch()
            self.assertTrue(watch.add(folder, IN_CLOSE_WRITE | IN_MOVED_TO))
            self.assertEqual(select.select([watch.fd], [], [], 0.2)[0], [])   # quiet: no wake-up
            path = os.path.join(folder, "tkey-focus")
            with open(path + ".tmp", "w") as f:
                f.write("firefox\n")
            os.rename(path + ".tmp", path)          # how GLib writes the file
            self.assertEqual(select.select([watch.fd], [], [], 2)[0], [watch.fd])
            self.assertIn(path, watch.read())
            os.close(watch.fd)

    def test_panic_key(self):
        d, _ = make()
        d.on_key(e.KEY_LEFTSHIFT, 1)
        d.on_key(e.KEY_RIGHTSHIFT, 1)
        with self.assertRaises(SystemExit):
            d.on_key(e.KEY_ESC, 1)


if __name__ == "__main__":
    unittest.main()
