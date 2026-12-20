"""A stand-in for an application: turns key events into text with the
same libxkbcommon the compositor uses. Backspace deletes one character."""

import ctypes
import os
import tempfile

KEY_BACKSPACE = 14
# The repo's own xkb/ folder by default, so tests run before anything is
# installed. TKEY_XKB=installed checks the files in ~/.config/xkb instead.
if os.environ.get("TKEY_XKB") != "installed":
    _home = tempfile.mkdtemp(prefix="tkey-xkb-")
    os.symlink(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "xkb"),
               os.path.join(_home, "xkb"))
    os.environ["XDG_CONFIG_HOME"] = _home
xkb = ctypes.CDLL("libxkbcommon.so.0")


class Names(ctypes.Structure):
    _fields_ = [(n, ctypes.c_char_p) for n in ("rules", "model", "layout", "variant", "options")]


xkb.xkb_context_new.restype = ctypes.c_void_p
xkb.xkb_context_include_path_append.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
xkb.xkb_keymap_new_from_names.restype = ctypes.c_void_p
xkb.xkb_keymap_new_from_names.argtypes = [ctypes.c_void_p, ctypes.POINTER(Names), ctypes.c_int]
xkb.xkb_state_new.restype = ctypes.c_void_p
xkb.xkb_state_new.argtypes = [ctypes.c_void_p]
xkb.xkb_state_update_key.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int]
xkb.xkb_state_key_get_utf8.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_size_t]


class App:
    def __init__(self, layout="us", options="tkey:vn"):
        ctx = xkb.xkb_context_new(0)
        names = Names(layout=layout.encode(), options=options.encode())
        keymap = xkb.xkb_keymap_new_from_names(ctx, ctypes.byref(names), 0)
        if not keymap:
            raise RuntimeError(f"keymap {layout!r} + {options!r} does not compile")
        self.state = xkb.xkb_state_new(keymap)
        self.text = ""

    def key(self, code, value):
        if value == 1:
            if code == KEY_BACKSPACE:
                self.text = self.text[:-1]
            else:
                buf = ctypes.create_string_buffer(16)
                xkb.xkb_state_key_get_utf8(self.state, code + 8, buf, 16)
                self.text += buf.value.decode()
        xkb.xkb_state_update_key(self.state, code + 8, value)
