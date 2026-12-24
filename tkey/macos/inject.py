from .keymap import DELETE

MARK = 0x746B6579


def quartz_api(quartz):
    return quartz if quartz is not None else __import__("Quartz")


def send(backspaces, text, quartz=None, proxy=None):
    quartz = quartz_api(quartz)
    for code, value in [(DELETE, "")] * backspaces + ([(0, text)] if text else []):
        for down in (True, False):
            event = quartz.CGEventCreateKeyboardEvent(None, code, down)
            if value:
                quartz.CGEventKeyboardSetUnicodeString(event, len(value), value)
            quartz.CGEventSetIntegerValueField(event, quartz.kCGEventSourceUserData, MARK)
            if proxy is None:
                quartz.CGEventPost(quartz.kCGHIDEventTap, event)
            else:
                quartz.CGEventTapPostEvent(proxy, event)
