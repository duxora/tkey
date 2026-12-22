import io
import unittest
from contextlib import redirect_stderr
from unittest.mock import Mock, patch

from tkey.macos import inject, tap
from tkey.macos.session import Session


class FakeQuartz:
    def __init__(self, denied=False):
        names = ("kCGEventSourceUserData", "kCGHIDEventTap", "kCGEventKeyDown",
                 "kCGEventFlagsChanged", "kCGEventLeftMouseDown", "kCGEventRightMouseDown",
                 "kCGEventOtherMouseDown", "kCGEventTapDisabledByTimeout",
                 "kCGEventTapDisabledByUserInput", "kCGKeyboardEventKeycode",
                 "kCGSessionEventTap", "kCGHeadInsertEventTap", "kCGEventTapOptionDefault",
                 "kCFRunLoopCommonModes")
        for value, name in enumerate(names):
            setattr(self, name, value)
        self.posts = []
        self.denied = denied
        self.CGEventTapEnable = Mock()
        self.CFMachPortCreateRunLoopSource = Mock()
        self.CFRunLoopAddSource = Mock()
        self.CFRunLoopGetCurrent = Mock()
        self.CFRunLoopRun = Mock()

    def CGEventCreateKeyboardEvent(self, source, code, down):
        return {"code": code, "down": down}

    def CGEventKeyboardSetUnicodeString(self, event, length, text):
        event["unicode"] = (length, text)

    def CGEventSetIntegerValueField(self, event, field, value):
        event[field] = value

    def CGEventPost(self, location, event):
        self.posts.append((location, event.copy()))

    def CGEventTapCreate(self, location, placement, options, mask, callback, context):
        self.callback = callback
        self.mask = mask
        return None if self.denied else "tap"

    def CGEventGetIntegerValueField(self, event, field):
        return event.get(field, 0)

    def CGEventGetFlags(self, event):
        return event.get("flags", 0)


class TapTest(unittest.TestCase):
    def test_callback_send_failure_resets_and_fails_open(self):
        q, session = FakeQuartz(), Session(method="vni")
        session.on_key(keycode=0, shift=False, caps=False, cmd_ctrl_alt=False)
        tap.install(session=session, quartz=q, send=Mock(side_effect=RuntimeError("send failed")))
        event = {q.kCGKeyboardEventKeycode: 18}
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            result = q.callback(proxy=None, kind=q.kCGEventKeyDown, event=event, refcon=None)
        self.assertIs(expr1=result, expr2=event)
        self.assertEqual(first=session.engine.render(), second="")
        self.assertIn(member="send failed", container=stderr.getvalue())

    def test_disabled_tap_resets_composition_and_all_toggle_state(self):
        for reason in ("kCGEventTapDisabledByTimeout", "kCGEventTapDisabledByUserInput"):
            with self.subTest(reason=reason):
                q, session, toggle = FakeQuartz(), Session(method="vni"), tap.Toggle()
                with patch(target="tkey.macos.tap.Toggle", return_value=toggle):
                    tap.install(session=session, quartz=q)
                session.on_key(keycode=0, shift=False, caps=False, cmd_ctrl_alt=False)
                toggle.on_flags(tap.CHORD)
                toggle.on_key()
                event = {}
                self.assertIs(expr1=q.callback(
                    proxy=None, kind=getattr(q, reason), event=event, refcon=None,
                ), expr2=event)
                self.assertEqual(first=session.engine.render(), second="")
                self.assertEqual(first=(toggle.armed, toggle.used, toggle.held),
                                 second=(False, False, 0))
                q.CGEventTapEnable.assert_called_with("tap", True)

    def test_command_at_any_chord_stage_prevents_toggle(self):
        for flags in ((tap.CMD, tap.CMD | tap.CHORD, tap.CMD, 0),
                      (tap.CHORD, tap.CHORD | tap.CMD, tap.CHORD, 0),
                      (tap.CHORD, tap.CMD, 0)):
            with self.subTest(flags=flags):
                toggle = tap.Toggle()
                for value in flags:
                    self.assertFalse(toggle.on_flags(value))
                self.assertFalse(toggle.on_flags(tap.CHORD | tap.CAPS))
                self.assertTrue(toggle.on_flags(tap.CAPS))
                self.assertFalse(toggle.on_flags(0))

    def test_inject_orders_backspaces_before_unicode_and_tags_every_event(self):
        q = FakeQuartz()
        inject.send(backspaces=2, text="á", quartz=q)
        self.assertEqual(first=[(e["code"], e["down"]) for _, e in q.posts],
                         second=[(51, True), (51, False)] * 2 + [(0, True), (0, False)])
        for location, event in q.posts:
            self.assertEqual(first=location, second=q.kCGHIDEventTap)
            self.assertEqual(first=event[q.kCGEventSourceUserData], second=inject.MARK)
        self.assertEqual(first=[e["unicode"] for _, e in q.posts[-2:]], second=[(1, "á")] * 2)

    def test_empty_text_posts_only_backspaces(self):
        q = FakeQuartz()
        inject.send(backspaces=1, text="", quartz=q)
        self.assertEqual(first=len(q.posts), second=2)
        self.assertTrue(all("unicode" not in e for _, e in q.posts))

    def test_toggle_fires_once_after_clean_chord_release(self):
        toggle = tap.Toggle()
        toggle.on_key()
        for flags in (0x40000, 0xE0000, 0x60000):
            self.assertFalse(toggle.on_flags(flags))
        self.assertTrue(toggle.on_flags(0))
        self.assertFalse(toggle.on_flags(0))

    def test_toggle_rejects_intervening_key_and_two_modifiers(self):
        toggle = tap.Toggle()
        toggle.on_flags(0xE0000)
        toggle.on_key()
        self.assertFalse(toggle.on_flags(0))
        toggle.on_flags(0x60000)
        self.assertFalse(toggle.on_flags(0))

    def test_handle_rewrites_tone_passes_unmapped_and_resets_on_mouse(self):
        session, toggle, send = Session(method="vni"), tap.Toggle(), Mock()
        def handle(kind="key", code=0):
            return tap.handle(session=session, toggle=toggle, kind=kind,
                              keycode=code, flags=0, send=send)
        handle()
        self.assertEqual(first=handle(code=18), second="swallow")
        send.assert_called_with(backspaces=1, text="á")
        self.assertEqual(first=handle(code=999), second="pass")
        self.assertIsNone(handle(kind="mouse"))
        self.assertEqual(first=session.engine.render(), second="")

    def test_run_reports_missing_permissions(self):
        with self.assertRaisesRegex(expected_exception=RuntimeError,
                                    expected_regex="grant Accessibility and Input Monitoring"):
            tap.run(session=Session(method="vni"), quartz=FakeQuartz(denied=True))

    def test_callback_ignores_mark_and_recovers_disabled_tap(self):
        q, session = FakeQuartz(), Mock()
        tap.run(session=session, quartz=q)
        event = {q.kCGEventSourceUserData: inject.MARK}
        self.assertIs(expr1=q.callback(proxy=None, kind=q.kCGEventKeyDown, event=event, refcon=None), expr2=event)
        session.on_key.assert_not_called()
        for kind in (q.kCGEventTapDisabledByTimeout, q.kCGEventTapDisabledByUserInput):
            q.callback(proxy=None, kind=kind, event={}, refcon=None)
            q.CGEventTapEnable.assert_called_with("tap", True)
