"""Differential test: type every Vietnamese syllable several ways through
our engine and through bamboo-core, and compare the screen after each key.

Usage: python3 -m tools.diff_bamboo [vni|telex] [--show N]
"""

import sys
import unicodedata

from tkey.charmap import TONES
from tkey.engine import Engine
from tools.bamboo_oracle import DICT, Bamboo

TONE_OF = {c: (base, t) for base, row in TONES.items() for t, c in enumerate(row)}
MARK = {
    "vni": {"â": "a6", "ê": "e6", "ô": "o6", "ơ": "o7", "ư": "u7", "ă": "a8", "đ": "d9"},
    "telex": {"â": "aa", "ê": "ee", "ô": "oo", "ơ": "ow", "ư": "uw", "ă": "aw", "đ": "dd"},
}
TONE_KEY = {"vni": " 12345", "telex": " sfrxj"}


def variants(syllable, method):
    """Key sequences a person might use for one syllable."""
    plain, marks, tone, tone_at = [], [], 0, 0
    for ch in syllable:
        base, t = TONE_OF.get(ch, (ch, 0))
        if t:
            tone, tone_at = t, len(plain)
        seq = MARK[method].get(base, base)
        plain.append(seq[0])
        marks.append(seq[1:])
    tk = TONE_KEY[method][tone].strip()
    inline = [p + m for p, m in zip(plain, marks)]
    tail = "".join(dict.fromkeys(m for m in marks if m))     # one 7 / one w covers "ươ"
    out = {
        "".join(inline) + tk,                                   # tie6ng1
        "".join(inline[:tone_at + 1]) + tk + "".join(inline[tone_at + 1:]),  # tie61ng
        "".join(plain) + tail + tk,                             # tieng61
        "".join(plain) + tk + tail,                             # tieng16
    }
    return sorted(out)


def syllables():
    seen = set()
    with open(DICT, encoding="utf-8") as fh:
        for line in fh:
            for w in unicodedata.normalize("NFC", line.strip().lower()).split():
                if w.isalpha() and w not in seen:
                    seen.add(w)
                    yield w


def ours(keys, method):
    e = Engine(method)
    return [e.backspace() if k == "\b" else e.feed(k) for k in keys]


def compare(method, extra=()):
    oracle = Bamboo(method)
    total, bad = 0, []
    cases = [k for s in syllables() for k in variants(s, method)] + list(extra)
    for keys in cases:
        total += 1
        want, got = oracle.steps(keys), ours(keys, method)
        if want != got:
            step = next(i for i, (a, b) in enumerate(zip(want, got)) if a != b)
            bad.append((keys, keys[:step + 1], want[step], got[step]))
    return total, bad


if __name__ == "__main__":
    method = sys.argv[1] if len(sys.argv) > 1 else "vni"
    show = int(sys.argv[sys.argv.index("--show") + 1]) if "--show" in sys.argv else 40
    total, bad = compare(method)
    print(f"{method}: {total} key sequences, {len(bad)} differ from bamboo")
    for keys, upto, want, got in bad[:show]:
        print(f"  {keys:14} at {upto:12} bamboo={want!r} ours={got!r}")
    sys.exit(1 if bad else 0)
