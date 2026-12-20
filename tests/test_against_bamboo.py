"""Compare with bamboo-core (the engine inside fcitx5-bamboo) on every
syllable of its dictionary, typed four ways each, in VNI and Telex.

Rule: whenever bamboo turns a key sequence into the dictionary word, we
must produce the same word. Skipped when fcitx5-bamboo is not installed.
"""

import unittest

from tools import bamboo_oracle

# Sequences bamboo completes only because it restores non-Vietnamese words.
KNOWN = {"telex": {"basoi"}, "vni": set()}


@unittest.skipUnless(bamboo_oracle.available(), "fcitx5-bamboo not installed")
class AgainstBamboo(unittest.TestCase):
    def check(self, method):
        from tools.diff_bamboo import Bamboo, ours, syllables, variants
        oracle = Bamboo(method)
        total, missed = 0, []
        for word in syllables():
            for keys in variants(word, method):
                total += 1
                if oracle.word(keys) == word and ours(keys, method)[-1] != word and keys not in KNOWN[method]:
                    missed.append((keys, word, ours(keys, method)[-1]))
        self.assertGreater(total, 15000)
        self.assertEqual(missed, [])

    def test_vni(self):
        self.check("vni")

    def test_telex(self):
        self.check("telex")


if __name__ == "__main__":
    unittest.main()
