import unittest
from collections import deque
from functools import partial
from unittest.mock import Mock

from tests.test_macos_tap import FakeQuartz
from tkey.macos import inject, tap
from tkey.macos.keymap import DELETE, LETTERS
from tkey.macos.session import Session


SEQUENCE = "Chuws chajy ddeem nguy hieemr lawms"
EXPECTED = "Chứ chạy đêm nguy hiểm lắm"
KEYS = {value: code for code, value in LETTERS.items()}
KEYS.update({" ": 49, ",": 43, "\b": DELETE})


class StreamQuartz(FakeQuartz):
    def __init__(self):
        super().__init__()
        self.queue = deque()
        self.buffer = ""
        self.proxy = object()
        self.injected = []
        self.mark_returns = []

    def CGEventPost(self, location, event):
        assert location == self.kCGHIDEventTap
        self.injected.append(event.copy())
        self.queue.append(event.copy())

    def CGEventTapPostEvent(self, proxy, event):
        assert proxy is self.proxy
        self.injected.append(event.copy())
        self.deliver(event=event)

    def deliver(self, event):
        if not event.get("down", True):
            return
        if event.get("code", event.get(self.kCGKeyboardEventKeycode)) == DELETE:
            self.buffer = self.buffer[:-1]
        else:
            self.buffer += event.get("unicode", (0, event.get("text", "")))[1]

    def enqueue(self, ch):
        self.queue.append({self.kCGKeyboardEventKeycode: KEYS[ch.lower()],
                           "flags": tap.SHIFT if ch.isupper() else 0, "text": ch})

    def drain(self):
        while self.queue:
            event = self.queue.popleft()
            before = self.session.on_key.call_count
            result = self.callback(proxy=self.proxy, kind=self.kCGEventKeyDown,
                                   event=event, refcon=None)
            if event.get(self.kCGEventSourceUserData) == inject.MARK:
                self.mark_returns.append((result is event,
                                          self.session.on_key.call_count == before))
            if result is not None:
                self.deliver(event=result)


def replay(keys, fast=True, hid=False):
    q = StreamQuartz()
    q.session = Session(method="telex")
    q.session.on_key = Mock(wraps=q.session.on_key)
    sender = partial(inject.send, quartz=q)
    if hid:
        def sender(backspaces, text, proxy=None):
            inject.send(backspaces=backspaces, text=text, quartz=q)
    tap.install(session=q.session, quartz=q, send=sender)
    for ch in keys:
        q.enqueue(ch=ch)
        if not fast:
            q.drain()
    q.drain()
    return q


class FastTypingTest(unittest.TestCase):
    def test_fast_typing_rewrite_is_not_overtaken_by_queued_real_keys(self):
        q = replay(keys=SEQUENCE)
        self.assertEqual(first=q.buffer, second=EXPECTED,
                         msg="wrong buffer: {!r}".format(q.buffer))

    def test_slow_typing_preserves_text_on_both_posting_paths(self):
        for hid in (False, True):
            with self.subTest(hid=hid):
                self.assertEqual(first=replay(keys=SEQUENCE, fast=False, hid=hid).buffer,
                                 second=EXPECTED)

    def test_marked_injections_are_not_processed_twice(self):
        for hid in (False, True):
            with self.subTest(hid=hid):
                q = replay(keys=SEQUENCE, fast=False, hid=hid)
                self.assertTrue(q.injected)
                self.assertTrue(all(e[q.kCGEventSourceUserData] == inject.MARK
                                    for e in q.injected))
                self.assertEqual(first=q.session.on_key.call_count, second=len(SEQUENCE))
                if hid:
                    self.assertEqual(first=q.mark_returns,
                                     second=[(True, True)] * len(q.injected))
                self.assertEqual(first=q.buffer, second=EXPECTED)

    def test_backspace_mid_word_preserves_rewrite_order(self):
        self.assertEqual(first=replay(keys="hieemr\bm").buffer, second="hiểm")

    def test_punctuation_after_word_is_not_deleted_by_rewrite(self):
        self.assertEqual(first=replay(keys="hieemr, chuws").buffer, second="hiểm, chứ")


if __name__ == "__main__":
    unittest.main()
