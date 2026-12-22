import os
import subprocess

from . import keymap, tap
from .session import Session


def plan_keys(text):
    codes = {value: code for code, value in {**keymap.LETTERS, **keymap.DIGITS}.items()}
    symbols = {".": (47, False), ",": (43, False), "@": (19, True), "!": (18, True)}
    result = []
    for char in text:
        if char in symbols:
            result.append(symbols[char])
        elif char.lower() in codes and char.isascii():
            result.append((codes[char.lower()], char.isupper()))
        else:
            raise ValueError(f"Unsupported character: {char!r}")
    return result


def run(method="vni"):
    processes = subprocess.run(args=["pgrep", "-f", "tkey.macos"],
                               capture_output=True, text=True, check=False)
    if processes.returncode not in (0, 1):
        print("Cannot check for another tkey.macos process")
        return False
    if any(pid not in (str(os.getpid()), str(os.getppid()))
           for pid in processes.stdout.split()):
        print("Stop the other tkey.macos process before running the self-test")
        return False
    import AppKit
    import Quartz

    app = AppKit.NSApplication.sharedApplication()
    window = AppKit.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
        AppKit.NSMakeRect(-10000, -10000, 400, 100),
        AppKit.NSWindowStyleMaskTitled, AppKit.NSBackingStoreBuffered, False)
    field = AppKit.NSTextField.alloc().initWithFrame_(AppKit.NSMakeRect(0, 0, 400, 100))
    window.contentView().addSubview_(field)
    window.makeKeyAndOrderFront_(None)
    app.activateIgnoringOtherApps_(True)
    window.makeFirstResponder_(field)
    session = Session(method=method, new_style=False)
    event_tap = None
    passed = True
    cases = [("vni tone", "vni", "tie61ng", False, "tiếng"),
             ("vni uppercase", "vni", "VIE65T", False, "VIỆT"),
             ("shifted symbols", method, "@", False, "@"),
             ("punctuation ends word", "vni", "tieng.a1", False, "tieng.á"),
             ("toggle off", "vni", "tie61ng", True, "tie61ng"),
             ("telex", "telex", "tieesng", False, "tiếng")]
    try:
        try:
            event_tap = tap.install(session=session, quartz=Quartz)
        except RuntimeError as error:
            raise RuntimeError(
                "grant Accessibility and Input Monitoring to the app running this command "
                "(your terminal), then retry"
            ) from error
        for name, case_method, keys, toggle_off, expected in cases:
            session.engine = Session(method=case_method, new_style=False).engine
            session.enabled = True
            if toggle_off:
                session.toggle()
            field.setStringValue_("")
            window.makeFirstResponder_(field)
            editor = field.currentEditor()
            if editor is not None:
                editor.setString_("")
            for code, shift in plan_keys(keys):
                for down in (True, False):
                    event = Quartz.CGEventCreateKeyboardEvent(None, code, down)
                    Quartz.CGEventSetFlags(event, Quartz.kCGEventFlagMaskShift if shift else 0)
                    Quartz.CGEventSetIntegerValueField(event, Quartz.kCGEventSourceUserData, 0)
                    Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)
                AppKit.NSRunLoop.currentRunLoop().runUntilDate_(
                    AppKit.NSDate.dateWithTimeIntervalSinceNow_(0.05))
            actual = field.stringValue()
            print(f"PASS {name}" if actual == expected else
                  f"FAIL {name}: got {actual!r} want {expected!r}")
            passed = passed and actual == expected
    finally:
        if event_tap is not None:
            Quartz.CFMachPortInvalidate(event_tap)
        window.close()
    return passed
