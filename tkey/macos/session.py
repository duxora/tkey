from ..engine import Engine
from .keymap import BREAK_KEYCODES, DELETE, char_for


class Session:
    def __init__(self, method, new_style=False):
        self.engine = Engine(method=method, new_style=new_style)
        self.enabled = True

    def reset(self):
        self.engine.reset()

    def toggle(self):
        self.enabled = not self.enabled
        self.reset()

    def on_key(self, keycode, shift, caps, cmd_ctrl_alt):
        if not self.enabled:
            return None
        if cmd_ctrl_alt or keycode in BREAK_KEYCODES:
            self.reset()
            return None
        if keycode == DELETE:
            self.engine.backspace()
            return None
        ch = char_for(keycode=keycode, shift=shift, caps=caps)
        if ch is None:
            self.reset()
            return None
        old = self.engine.render()
        new = self.engine.feed(ch)
        if old == new:
            return 0, ch
        same = 0
        while same < min(len(old), len(new)) and old[same] == new[same]:
            same += 1
        return len(old) - same, new[same:]
