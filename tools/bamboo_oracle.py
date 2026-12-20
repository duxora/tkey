"""Reference answers from bamboo-core, the engine inside fcitx5-bamboo.

Loads the engine straight out of the fcitx5 addon; no fcitx needed.
Used only by tests, to compare our composition with a shipping engine.
"""

import ctypes
import os

LIB = "/usr/lib/x86_64-linux-gnu/fcitx5/libbamboo.so"
DICT = "/usr/share/fcitx5/bamboo/vietnamese.cm.dict"
BACKSPACE = 0xFF08
NAMES = {"vni": b"VNI", "telex": b"Telex"}


def available():
    return os.path.exists(LIB) and os.path.exists(DICT)


class Bamboo:
    def __init__(self, method="vni"):
        lib = ctypes.CDLL(LIB)
        lib.NewDictionary.restype = ctypes.c_size_t
        lib.NewDictionary.argtypes = [ctypes.c_int]
        lib.NewEngine.restype = ctypes.c_size_t
        lib.NewEngine.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_size_t]
        lib.EngineProcessKeyEvent.argtypes = [ctypes.c_size_t, ctypes.c_uint32, ctypes.c_uint32]
        lib.EnginePullPreedit.restype = ctypes.c_char_p
        lib.EnginePullPreedit.argtypes = [ctypes.c_size_t]
        lib.EnginePullCommit.restype = ctypes.c_char_p
        lib.EnginePullCommit.argtypes = [ctypes.c_size_t]
        lib.ResetEngine.argtypes = [ctypes.c_size_t]
        lib.NewMacroTable.restype = ctypes.c_size_t
        lib.NewMacroTable.argtypes = [ctypes.POINTER(ctypes.c_char_p)]
        lib.Init()
        fd = os.open(DICT, os.O_RDONLY)
        self.lib = lib
        empty = (ctypes.c_char_p * 1)(None)
        self.engine = lib.NewEngine(NAMES[method], lib.NewDictionary(fd), lib.NewMacroTable(empty))

    def word(self, keys):
        """Type one word; '\\b' is Backspace. Returns what the user would see."""
        return (self.steps(keys) or [""])[-1]

    def steps(self, keys):
        """What the user sees after each key."""
        self.lib.ResetEngine(self.engine)
        shown, out = "", []
        for k in keys:
            self.lib.EngineProcessKeyEvent(self.engine, BACKSPACE if k == "\b" else ord(k), 0)
            commit = self.lib.EnginePullCommit(self.engine) or b""
            preedit = self.lib.EnginePullPreedit(self.engine) or b""
            shown = commit.decode() + preedit.decode()
            out.append(shown)
        return out


if __name__ == "__main__":
    import sys
    b = Bamboo(sys.argv[1])
    for w in sys.argv[2:]:
        print(w, "->", b.word(w))
