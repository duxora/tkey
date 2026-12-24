import traceback

from . import inject

SHIFT, CAPS, CTRL, ALT, CMD = 0x20000, 0x10000, 0x40000, 0x80000, 0x100000
CHORD = SHIFT | CTRL | ALT
_app_switch_observers = []


def watch_app_switch(session, workspace=None):
    if workspace is None:
        try:
            import AppKit
        except ImportError:
            return None
        workspace = AppKit.NSWorkspace.sharedWorkspace()

    def callback(notification):
        session.reset()

    return workspace.notificationCenter().addObserverForName_object_queue_usingBlock_(
        "NSWorkspaceDidActivateApplicationNotification", None, None, callback)


def flags_of(flags):
    return bool(flags & SHIFT), bool(flags & CAPS), bool(flags & (CTRL | ALT | CMD))


class Toggle:
    def __init__(self):
        self.armed = self.used = False
        self.held = 0

    def on_flags(self, flags):
        self.held = flags & CHORD
        if self.held == CHORD:
            self.armed = True
        if flags & CMD:
            self.used = True
        if self.held:
            return False
        fire = self.armed and not self.used
        self.armed = self.used = False
        return fire

    def on_key(self):
        if self.held:
            self.used = True


def handle(session, toggle, kind, keycode, flags, send, proxy=None):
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
            if proxy is None:
                send(backspaces=backspaces, text=text)
            else:
                send(backspaces=backspaces, text=text, proxy=proxy)
            return "swallow"
        return "pass"


def install(session, quartz=None, send=inject.send, workspace=None):
    quartz = inject.quartz_api(quartz)
    toggle = Toggle()
    kinds = {quartz.kCGEventKeyDown: "key", quartz.kCGEventFlagsChanged: "flags"}
    for kind in (quartz.kCGEventLeftMouseDown, quartz.kCGEventRightMouseDown,
                 quartz.kCGEventOtherMouseDown):
        kinds[kind] = "mouse"

    def callback(proxy, kind, event, refcon):
        if kind in (quartz.kCGEventTapDisabledByTimeout,
                    quartz.kCGEventTapDisabledByUserInput):
            quartz.CGEventTapEnable(tap, True)
            session.reset()
            toggle.armed = toggle.used = False
            toggle.held = 0
            return event
        if quartz.CGEventGetIntegerValueField(event, quartz.kCGEventSourceUserData) == inject.MARK:
            return event
        try:
            result = handle(session=session, toggle=toggle, kind=kinds[kind],
                            keycode=quartz.CGEventGetIntegerValueField(event, quartz.kCGKeyboardEventKeycode),
                            flags=quartz.CGEventGetFlags(event), send=send, proxy=proxy)
            return None if result == "swallow" else event
        except Exception:
            session.reset()
            traceback.print_exc()
            return event

    tap = quartz.CGEventTapCreate(quartz.kCGSessionEventTap, quartz.kCGHeadInsertEventTap,
                                 quartz.kCGEventTapOptionDefault, sum(1 << kind for kind in kinds), callback, None)
    if tap is None:
        raise RuntimeError("grant Accessibility and Input Monitoring")
    source = quartz.CFMachPortCreateRunLoopSource(None, tap, 0)
    quartz.CFRunLoopAddSource(quartz.CFRunLoopGetCurrent(), source, quartz.kCFRunLoopCommonModes)
    observer = watch_app_switch(session=session, workspace=workspace)
    if observer is not None:
        _app_switch_observers.append(observer)
    return tap


def run(session, quartz=None, send=inject.send):
    quartz = inject.quartz_api(quartz)
    install(session=session, quartz=quartz, send=send)
    quartz.CFRunLoopRun()
