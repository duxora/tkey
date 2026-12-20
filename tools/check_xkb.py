"""Prove the keymap: every character the daemon can emit comes out of
libxkbcommon as that exact character, caps lock off and on, on several
base layouts. Reads the repo's xkb/ folder, or ~/.config/xkb with TKEY_XKB=installed.
"""

import sys

from tkey.charmap import DIGIT_KEYCODE, KEY_LVL3, KEY_LVL5, LETTERS, VN_LOWER, plan
from tools.xkbsim import App

KEY_LEFTSHIFT, KEY_CAPSLOCK = 42, 58


def main():
    chars = list(LETTERS) + list(DIGIT_KEYCODE) + VN_LOWER
    chars += [c.upper() for c in list(LETTERS) + VN_LOWER]
    bad = total = 0
    for layout in ("us", "us,ru"):
        for caps in (False, True):
            app = App(layout)
            if caps:
                app.key(KEY_CAPSLOCK, 1)
                app.key(KEY_CAPSLOCK, 0)
            for ch in chars:
                code, shift, l3, l5 = plan(ch, caps)
                mods = [k for k, on in ((KEY_LEFTSHIFT, shift), (KEY_LVL3, l3), (KEY_LVL5, l5)) if on]
                app.text = ""
                for m in mods:
                    app.key(m, 1)
                app.key(code, 1)
                app.key(code, 0)
                for m in mods:
                    app.key(m, 0)
                total += 1
                if app.text != ch:
                    bad += 1
                    print(f"{layout} caps={caps} want {ch!r} got {app.text!r}")
    print(f"{total} checks, {bad} wrong")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
