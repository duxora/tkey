"""The VN icon in the top bar (a StatusNotifierItem, shown by AppIndicator).

Started by the daemon as `python3 -m tkey.tray <daemon pid>`. The daemon
writes "1" or "0" lines on stdin; the icon signals the daemon to toggle
(SIGUSR1) or quit (SIGTERM). When stdin closes the daemon is gone, so the
icon leaves too.
"""

import os
import signal
import sys

import gi

gi.require_version("Dbusmenu", "0.4")
from gi.repository import Dbusmenu, Gio, GLib  # noqa: E402

ICONS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "icons")
WATCHER = "org.kde.StatusNotifierWatcher"
ITEM_PATH = "/StatusNotifierItem"
MENU_PATH = "/MenuBar"
# No Activate method on purpose: with one, the shell waits for a double
# click before it opens the menu.
XML = """
<node><interface name="org.kde.StatusNotifierItem">
  <property name="Category" type="s" access="read"/>
  <property name="Id" type="s" access="read"/>
  <property name="Title" type="s" access="read"/>
  <property name="Status" type="s" access="read"/>
  <property name="IconName" type="s" access="read"/>
  <property name="Menu" type="o" access="read"/>
  <property name="ItemIsMenu" type="b" access="read"/>
  <method name="SecondaryActivate"><arg type="i" direction="in"/><arg type="i" direction="in"/></method>
  <method name="XAyatanaSecondaryActivate"><arg type="u" direction="in"/></method>
  <signal name="NewIcon"/>
  <signal name="NewTitle"/>
</interface></node>
"""


class Tray:
    def __init__(self, daemon_pid):
        self.daemon_pid = daemon_pid
        self.enabled = True
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        self.loop = GLib.MainLoop()

        self.switch = Dbusmenu.Menuitem.new()
        self.switch.property_set(Dbusmenu.MENUITEM_PROP_LABEL, "Gõ tiếng Việt")
        self.switch.property_set(Dbusmenu.MENUITEM_PROP_TOGGLE_TYPE, Dbusmenu.MENUITEM_TOGGLE_CHECK)
        self.switch.connect("item-activated", lambda *_: self.signal_daemon(signal.SIGUSR1))
        hint = Dbusmenu.Menuitem.new()
        hint.property_set(Dbusmenu.MENUITEM_PROP_LABEL, "Phím tắt: Ctrl + Shift + Alt")
        hint.property_set_bool(Dbusmenu.MENUITEM_PROP_ENABLED, False)
        line = Dbusmenu.Menuitem.new()
        line.property_set(Dbusmenu.MENUITEM_PROP_TYPE, Dbusmenu.CLIENT_TYPES_SEPARATOR)
        leave = Dbusmenu.Menuitem.new()
        leave.property_set(Dbusmenu.MENUITEM_PROP_LABEL, "Thoát tkey")
        leave.connect("item-activated", lambda *_: self.signal_daemon(signal.SIGTERM))
        root = Dbusmenu.Menuitem.new()
        for item in (self.switch, hint, line, leave):
            root.child_append(item)
        self.menu = Dbusmenu.Server.new(MENU_PATH)
        self.menu.set_root(root)
        self.show_state()

        info = Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0]
        self.bus.register_object(ITEM_PATH, info, self.on_call, self.on_get, None)
        # The shell drops its item list when extensions reload (lock screen),
        # so register again each time the watcher comes back.
        Gio.bus_watch_name_on_connection(self.bus, WATCHER, Gio.BusNameWatcherFlags.NONE,
                                         self.register, None)
        GLib.io_add_watch(sys.stdin.fileno(), GLib.PRIORITY_DEFAULT,
                          GLib.IOCondition.IN | GLib.IOCondition.HUP, self.on_stdin)

    def register(self, *_):
        self.bus.call(WATCHER, "/StatusNotifierWatcher", WATCHER, "RegisterStatusNotifierItem",
                      GLib.Variant("(s)", (self.bus.get_unique_name(),)), None,
                      Gio.DBusCallFlags.NONE, -1, None, None)

    def icon(self):
        return os.path.join(ICONS, "tkey-on.svg" if self.enabled else "tkey-off.svg")

    def title(self):
        return "tkey: tiếng Việt" if self.enabled else "tkey: tắt"

    def on_get(self, _bus, _sender, _path, _iface, name):
        return {
            "Category": GLib.Variant("s", "ApplicationStatus"),
            "Id": GLib.Variant("s", "tkey"),
            "Title": GLib.Variant("s", self.title()),
            "Status": GLib.Variant("s", "Active"),
            "IconName": GLib.Variant("s", self.icon()),
            "Menu": GLib.Variant("o", MENU_PATH),
            "ItemIsMenu": GLib.Variant("b", False),
        }.get(name)

    def on_call(self, _bus, _sender, _path, _iface, method, _params, invocation):
        if method in ("SecondaryActivate", "XAyatanaSecondaryActivate"):   # middle click
            self.signal_daemon(signal.SIGUSR1)
        invocation.return_value(None)

    def show_state(self):
        self.switch.property_set_int(
            Dbusmenu.MENUITEM_PROP_TOGGLE_STATE,
            Dbusmenu.MENUITEM_TOGGLE_STATE_CHECKED if self.enabled else Dbusmenu.MENUITEM_TOGGLE_STATE_UNCHECKED,
        )

    def on_stdin(self, fd, condition):
        data = os.read(fd, 4096) if condition & GLib.IOCondition.IN else b""
        if not data:
            self.loop.quit()
            return False
        state = data.split()[-1:] or [b"1"]
        self.enabled = state[0] == b"1"
        self.show_state()
        for name in ("NewIcon", "NewTitle"):
            self.bus.emit_signal(None, ITEM_PATH, "org.kde.StatusNotifierItem", name, None)
        return True

    def signal_daemon(self, sig):
        try:
            os.kill(self.daemon_pid, sig)
        except OSError:
            self.loop.quit()


def main():
    signal.signal(signal.SIGINT, signal.SIG_IGN)     # Ctrl+C in a terminal is for the daemon
    Tray(int(sys.argv[1])).loop.run()


if __name__ == "__main__":
    main()
