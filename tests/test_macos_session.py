import unittest

from tests.test_engine import typed
from tkey.macos.keymap import BREAK_KEYCODES, char_for
from tkey.macos.session import Session


KEYS = dict(zip(
    "asdfhgzxcvbqweryt1234659780ouipljknm",
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16, 17,
     18, 19, 20, 21, 22, 23, 25, 26, 28, 29, 31, 32, 34, 35, 37, 38,
     40, 45, 46),
))


def replay(session, keys, caps=False):
    buffer = ""
    for ch in keys:
        result = session.on_key(
            keycode=51 if ch == "\b" else KEYS[ch.lower()],
            shift=ch.isupper() != caps if ch.isalpha() else False,
            caps=caps, cmd_ctrl_alt=False,
        )
        if result is None:
            buffer = buffer[:-1] if ch == "\b" else buffer + ch
        else:
            count, text = result
            buffer = buffer[:len(buffer) - count] + text
    return buffer


class SessionTest(unittest.TestCase):
    def test_backspace_replays_restored_vni_word(self):
        self.assertEqual(first=replay(session=Session(method="vni", restore=True),
                                      keys="khahn1\b\b\bnh1"), second="khánh")

    def test_backspace_relocates_vni_tone(self):
        self.assertEqual(first=replay(session=Session(method="vni"), keys="hoa2n\b"),
                         second="hòa")

    def test_backspace_after_tieng_passes_through(self):
        session = Session(method="vni")
        replay(session=session, keys="tie61ng")
        self.assertIsNone(session.on_key(
            keycode=51, shift=False, caps=False, cmd_ctrl_alt=False,
        ))
        self.assertEqual(first=session.engine.render(), second="tiến")

    def test_backspace_on_empty_word_passes_through(self):
        self.assertIsNone(Session(method="vni").on_key(
            keycode=51, shift=False, caps=False, cmd_ctrl_alt=False,
        ))

    def test_telex_digit_passes_through_and_resets(self):
        for digit in "0123456789":
            with self.subTest(digit=digit):
                session = Session(method="telex")
                replay(session=session, keys="tieesng")
                self.assertIsNone(session.on_key(
                    keycode=KEYS[digit], shift=False, caps=False, cmd_ctrl_alt=False,
                ))
                self.assertEqual(first=session.engine.render(), second="")

    def test_vni_tone_and_circumflex_rewrite(self):
        self.assertEqual(replay(session=Session(method="vni"), keys="tie61ng"), "tiếng")

    def test_telex_tone_and_circumflex_rewrite(self):
        self.assertEqual(replay(session=Session(method="telex"), keys="tieesng"), "tiếng")

    def test_break_keys_reset_previous_word_tone(self):
        for code in BREAK_KEYCODES:
            with self.subTest(keycode=code):
                session = Session(method="vni")
                self.assertEqual(replay(session=session, keys="a1"), "á")
                self.assertIsNone(session.on_key(
                    keycode=code, shift=False, caps=False, cmd_ctrl_alt=False,
                ))
                self.assertEqual(replay(session=session, keys="an"), "an")

    def test_delete_mid_word_matches_engine(self):
        session = Session(method="vni")
        buffer = replay(session=session, keys="tie61ng\b")
        self.assertEqual(buffer, session.engine.render())
        self.assertEqual(buffer, typed("tie61ng\b"))
        self.assertEqual(replay(session=session, keys="\b\b\b\b\b"), "")
        self.assertEqual(session.engine.render(), "")

    def test_command_passes_through_and_resets(self):
        session = Session(method="vni")
        replay(session=session, keys="a1")
        self.assertIsNone(session.on_key(
            keycode=0, shift=False, caps=False, cmd_ctrl_alt=True,
        ))
        self.assertEqual(replay(session=session, keys="an"), "an")

    def test_disabled_keys_pass_through_and_toggle_clears_word(self):
        session = Session(method="vni")
        replay(session=session, keys="a1")
        session.toggle()
        self.assertFalse(session.enabled)
        for code in list(KEYS.values()) + list(BREAK_KEYCODES) + [51, 999]:
            self.assertIsNone(session.on_key(
                keycode=code, shift=False, caps=False, cmd_ctrl_alt=False,
            ))
        session.toggle()
        self.assertTrue(session.enabled)
        self.assertEqual(replay(session=session, keys="an"), "an")

    def test_shift_and_caps_uppercase_and_cancel_each_other(self):
        for caps in (False, True):
            with self.subTest(caps=caps):
                self.assertEqual(replay(
                    session=Session(method="vni"), keys="VIE65T", caps=caps,
                ), "VIỆT")
        self.assertEqual(char_for(keycode=0, shift=True, caps=True), "a")

    def test_unmapped_keycode_passes_through(self):
        session = Session(method="vni")
        self.assertIsNone(session.on_key(
            keycode=999, shift=False, caps=False, cmd_ctrl_alt=False,
        ))
        self.assertIsNone(char_for(keycode=999, shift=False, caps=False))

    def test_shifted_digit_passes_through(self):
        session = Session(method="vni")
        self.assertIsNone(session.on_key(
            keycode=19, shift=True, caps=False, cmd_ctrl_alt=False,
        ))
        self.assertIsNone(char_for(keycode=19, shift=True, caps=False))

    def test_shifted_digit_resets_previous_word(self):
        session = Session(method="vni")
        replay(session=session, keys="tie")
        session.on_key(keycode=19, shift=True, caps=False, cmd_ctrl_alt=False)
        self.assertEqual(session.engine.render(), "")
        replay(session=session, keys="a")
        self.assertEqual(session.on_key(
            keycode=18, shift=False, caps=False, cmd_ctrl_alt=False,
        ), (1, "á"))
        self.assertEqual(session.engine.render(), "á")

    def test_comma_passes_through_and_resets_previous_word(self):
        session = Session(method="vni")
        replay(session=session, keys="tie")
        self.assertIsNone(session.on_key(
            keycode=43, shift=False, caps=False, cmd_ctrl_alt=False,
        ))
        self.assertEqual(session.engine.render(), "")
        self.assertEqual(replay(session=session, keys="a1"), "á")

    def test_unshifted_digit_still_applies_tone(self):
        session = Session(method="vni")
        replay(session=session, keys="a")
        self.assertEqual(session.on_key(
            keycode=18, shift=False, caps=False, cmd_ctrl_alt=False,
        ), (1, "á"))

    def test_delete_passes_through_without_resetting_nonempty_word(self):
        session = Session(method="vni")
        replay(session=session, keys="tien")
        self.assertIsNone(session.on_key(
            keycode=51, shift=False, caps=False, cmd_ctrl_alt=False,
        ))
        self.assertEqual(session.engine.render(), "tie")

    def test_keymap_matches_every_letter_and_digit(self):
        for ch, code in KEYS.items():
            for shift in (False, True):
                for caps in (False, True):
                    with self.subTest(ch=ch, shift=shift, caps=caps):
                        want = ch.upper() if ch.isalpha() and shift != caps else ch
                        if ch.isdigit() and shift:
                            want = None
                        self.assertEqual(char_for(keycode=code, shift=shift, caps=caps), want)

    def test_replay_matches_engine_for_ten_vni_and_five_telex_words(self):
        words = {
            "vni": ("tie61ng", "hoa2", "hoa2n", "thuy3", "nguoi72",
                    "ruou75", "d9uong72", "a11", "VIE65T", "a8n"),
            "telex": ("tieesng", "nguwowif", "dduowngf", "hoawjc", "quaans"),
        }
        for method, cases in words.items():
            for keys in cases:
                with self.subTest(method=method, keys=keys):
                    self.assertEqual(
                        replay(session=Session(method=method), keys=keys),
                        typed(keys=keys, method=method),
                    )

    def test_reset_and_new_style_are_forwarded(self):
        session = Session(method="vni", new_style=True)
        self.assertEqual(replay(session=session, keys="hoa2"), "hoà")
        session.reset()
        self.assertEqual(session.engine.render(), "")


if __name__ == "__main__":
    unittest.main()
