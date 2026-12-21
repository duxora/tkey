from . import inject


def flags_of(flags):
    return bool(flags & 0x20000), bool(flags & 0x10000), bool(flags & 0x1C0000)


class Toggle:
    def __init__(self):
        self.armed = False
        self.used = False
        self.held = 0

    def on_flags(self, flags):
        held = flags & 0xE0000
        self.held = held
        if held == 0xE0000:
            self.armed = True
        if held:
            return False
        fire = self.armed and not self.used
        self.armed = self.used = False
        return fire

    def on_key(self):
        if self.held:
            self.used = True


def handle(session, toggle, kind, keycode, flags, send):
    if kind == "mouse":
        session.reset()
    elif kind == "flags":
        if toggle.on_flags(flags):
            session.toggle()
    else:
        toggle.on_key()
        shift, caps, modifiers = flags_of(flags)
        result = session.on_key(keycode=keycode, shift=shift, caps=caps,
                                cmd_ctrl_alt=modifiers)
        if result is not None:
            backspaces, text = result
            send(backspaces=backspaces, text=text)
            return "swallow"
        return "pass"


def install(session, quartz=None, send=inject.send):
    if quartz is None:
        import Quartz as quartz
    toggle = Toggle()
    kinds = {quartz.kCGEventKeyDown: "key", quartz.kCGEventFlagsChanged: "flags"}
    for kind in (quartz.kCGEventLeftMouseDown, quartz.kCGEventRightMouseDown,
                 quartz.kCGEventOtherMouseDown):
        kinds[kind] = "mouse"

    def callback(proxy, kind, event, refcon):
        if kind in (quartz.kCGEventTapDisabledByTimeout,
                    quartz.kCGEventTapDisabledByUserInput):
            quartz.CGEventTapEnable(tap, True)
            return event
        if quartz.CGEventGetIntegerValueField(event, quartz.kCGEventSourceUserData) == inject.MARK:
            return event
        result = handle(session=session, toggle=toggle, kind=kinds[kind],
                        keycode=quartz.CGEventGetIntegerValueField(event, quartz.kCGKeyboardEventKeycode),
                        flags=quartz.CGEventGetFlags(event), send=send)
        return None if result == "swallow" else event

    tap = quartz.CGEventTapCreate(quartz.kCGSessionEventTap, quartz.kCGHeadInsertEventTap,
                                 quartz.kCGEventTapOptionDefault,
                                 sum(1 << kind for kind in kinds), callback, None)
    if tap is None:
        raise RuntimeError("grant Accessibility and Input Monitoring")
    source = quartz.CFMachPortCreateRunLoopSource(None, tap, 0)
    quartz.CFRunLoopAddSource(quartz.CFRunLoopGetCurrent(), source, quartz.kCFRunLoopCommonModes)
    return tap


def run(session, quartz=None, send=inject.send):
    if quartz is None:
        import Quartz as quartz
    install(session=session, quartz=quartz, send=send)
    quartz.CFRunLoopRun()
