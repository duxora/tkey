MARK = 0x746B6579


def send(backspaces, text, quartz=None):
    if quartz is None:
        import Quartz as quartz
    for code, value in [(51, "")] * backspaces + ([(0, text)] if text else []):
        for down in (True, False):
            event = quartz.CGEventCreateKeyboardEvent(None, code, down)
            if value:
                quartz.CGEventKeyboardSetUnicodeString(event, len(value), value)
            quartz.CGEventSetIntegerValueField(event, quartz.kCGEventSourceUserData, MARK)
            quartz.CGEventPost(quartz.kCGHIDEventTap, event)
