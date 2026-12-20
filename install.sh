#!/usr/bin/env bash
# Installs what tkey needs outside its own folder. Run from the tkey folder.
#   ./install.sh            check the machine, install, start tkey now and at every login
#   ./install.sh uninstall  remove everything
#   TKEY_METHOD=telex ./install.sh    Telex instead of VNI
#
# Tested on Ubuntu 24.04 with GNOME on Wayland. On other desktops it installs
# the files and prints the one step it cannot do for you.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
config="${XDG_CONFIG_HOME:-$HOME/.config}"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
xkb_home="$config/xkb"
rule=/etc/udev/rules.d/70-tkey.rules
unit="$config/systemd/user/tkey.service"
ext_id=tkey-focus@tkey
ext_dir="$data/gnome-shell/extensions/$ext_id"
python="$(command -v python3 || true)"
cd "$here"

is_gnome=no
[[ "${XDG_CURRENT_DESKTOP:-}" == *GNOME* ]] && command -v gsettings >/dev/null && is_gnome=yes

gs_list() {   # gs_list SCHEMA KEY add|drop VALUE: edit one entry of a gsettings string list
    "$python" - "$@" <<'EOF'
import ast, subprocess, sys
schema, key, action, value = sys.argv[1:5]
got = subprocess.run(["gsettings", "get", schema, key], capture_output=True, text=True, check=True).stdout.strip()
items = [x for x in ast.literal_eval(got.removeprefix("@as ")) if x != value]
if action == "add":
    items.append(value)
subprocess.run(["gsettings", "set", schema, key, str(items)], check=True)
EOF
}

reload_udev() {
    sudo udevadm control --reload
    sudo udevadm trigger --subsystem-match=input
    sudo udevadm trigger --sysname-match=uinput
}

remove_old_name() {   # this project was called `dau` before; take that install away
    local old_unit="$config/systemd/user/dau.service"
    if [[ -e "$old_unit" ]]; then
        systemctl --user disable --now dau.service 2>/dev/null || true
        rm -f "$old_unit"
        systemctl --user daemon-reload
    fi
    rm -rf "$data/gnome-shell/extensions/dau-focus@dau"
    rm -f "$xkb_home/symbols/dau"
    grep -qs 'dau:vn' "$xkb_home/rules/evdev" && rm -f "$xkb_home/rules/evdev"
    if [[ $is_gnome == yes ]]; then
        gs_list org.gnome.shell enabled-extensions drop dau-focus@dau
        gs_list org.gnome.desktop.input-sources xkb-options drop dau:vn
    fi
    if [[ -e /etc/udev/rules.d/70-dau.rules ]]; then
        sudo rm -f /etc/udev/rules.d/70-dau.rules
    fi
}

# ---- uninstall ---------------------------------------------------------------

if [[ "${1:-}" == uninstall ]]; then
    systemctl --user disable --now tkey.service 2>/dev/null || true
    rm -f "$unit"
    systemctl --user daemon-reload
    rm -rf "$ext_dir"
    if [[ $is_gnome == yes ]]; then
        gs_list org.gnome.shell enabled-extensions drop "$ext_id"
        gs_list org.gnome.desktop.input-sources xkb-options drop tkey:vn
    fi
    rm -f "$xkb_home/symbols/tkey"
    grep -qs 'tkey:vn' "$xkb_home/rules/evdev" && rm -f "$xkb_home/rules/evdev"
    sudo rm -f "$rule"
    reload_udev
    echo "removed"
    exit 0
fi

# ---- 0. is this machine ready? -----------------------------------------------

if command -v apt-get >/dev/null; then
    pm="sudo apt install"
    declare -A pkg=([python3]=python3 [evdev]=python3-evdev [gi]=python3-gi [xkbcommon]=libxkbcommon0
                    [dbusmenu]=gir1.2-dbusmenu-glib-0.4 [xkbcomp]=x11-xkb-utils)
elif command -v dnf >/dev/null; then
    pm="sudo dnf install"
    declare -A pkg=([python3]=python3 [evdev]=python3-evdev [gi]=python3-gobject [xkbcommon]=libxkbcommon
                    [dbusmenu]=libdbusmenu [xkbcomp]=xorg-x11-xkb-utils)
elif command -v pacman >/dev/null; then
    pm="sudo pacman -S"
    declare -A pkg=([python3]=python [evdev]=python-evdev [gi]=python-gobject [xkbcommon]=libxkbcommon
                    [dbusmenu]=libdbusmenu-glib [xkbcomp]=xorg-xkbcomp)
else
    pm="install with your package manager:"
    declare -A pkg=([python3]=python3 [evdev]=python-evdev [gi]=PyGObject [xkbcommon]=libxkbcommon
                    [dbusmenu]=libdbusmenu-glib [xkbcomp]=xkbcomp)
fi

need=() nice=()
has_py() { [[ -n "$python" ]] && "$python" -c "$1" 2>/dev/null; }
[[ -n "$python" ]] || need+=("${pkg[python3]}")
has_py 'import evdev' || need+=("${pkg[evdev]}")
has_py 'import ctypes; ctypes.CDLL("libxkbcommon.so.0")' || need+=("${pkg[xkbcommon]}")
has_py 'import gi; from gi.repository import Gio, GLib' || nice+=("${pkg[gi]}")
has_py 'import gi; gi.require_version("Dbusmenu", "0.4"); from gi.repository import Dbusmenu' || nice+=("${pkg[dbusmenu]}")
command -v xkbcomp >/dev/null || nice+=("${pkg[xkbcomp]}")

if (( ${#need[@]} )); then
    echo "stop: tkey cannot run without these packages. Install them, then run ./install.sh again:" >&2
    echo "  $pm ${need[*]} ${nice[*]}" >&2
    exit 1
fi
if (( ${#nice[@]} )); then
    echo "NOTE: optional packages are missing (the VN icon, the keymap check). To add them:"
    echo "  $pm ${nice[*]}"
fi
for tool in systemctl udevadm sudo; do
    command -v "$tool" >/dev/null || { echo "stop: \`$tool\` is not on this machine; tkey needs systemd and udev" >&2; exit 1; }
done
if [[ "${XDG_SESSION_TYPE:-}" != wayland ]]; then
    echo "stop: this is not a Wayland session (XDG_SESSION_TYPE=${XDG_SESSION_TYPE:-unset})." >&2
    echo "  tkey puts its characters in ~/.config/xkb, which only Wayland compositors read." >&2
    exit 1
fi

remove_old_name
systemctl --user stop tkey.service 2>/dev/null || true
if pgrep -f "python3 -m (tkey|dau)\.daemon" >/dev/null; then
    echo "stop: a daemon started by hand is still running. Stop it (Ctrl+C in its terminal, or both Shift keys + Esc), then run ./install.sh again." >&2
    exit 1
fi

# ---- 1. XKB option tkey:vn ---------------------------------------------------
# Vietnamese characters on levels 3-8 of a-z, on top of any layout.

if [[ -e "$xkb_home/rules/evdev" ]] && ! grep -q 'tkey:vn' "$xkb_home/rules/evdev"; then
    echo "stop: $xkb_home/rules/evdev exists and is not ours. Add these lines to it by hand, then run again:" >&2
    "$python" -m tkey.charmap rules | tail -n +2 >&2
    exit 1
fi
mkdir -p "$xkb_home/symbols" "$xkb_home/rules"
"$python" -m tkey.charmap > "$xkb_home/symbols/tkey"
"$python" -m tkey.charmap rules > "$xkb_home/rules/evdev"
TKEY_XKB=installed "$python" -m tools.check_xkb

# ---- 2. device access --------------------------------------------------------
# The logged-in user may read keyboards and mice (to grab them) and write
# /dev/uinput (to type). Trade-off: any program running as you can then read
# every keystroke.

want='SUBSYSTEM=="input", KERNEL=="event*", ENV{ID_INPUT_KEYBOARD}=="1", TAG+="uaccess"
SUBSYSTEM=="input", KERNEL=="event*", ENV{ID_INPUT_MOUSE}=="1", TAG+="uaccess"
KERNEL=="uinput", SUBSYSTEM=="misc", TAG+="uaccess", OPTIONS+="static_node=uinput"'
if [[ "$(cat "$rule" 2>/dev/null)" != "$want" ]]; then
    echo "sudo is needed once, to write $rule"
    echo "$want" | sudo tee "$rule" >/dev/null
    sudo modprobe uinput 2>/dev/null || true
    reload_udev
    sleep 1
fi
if [[ -w /dev/uinput ]]; then
    echo "PASS: /dev/uinput is writable"
else
    echo "FAIL: /dev/uinput is still not writable. Log out and in once, then run ./install.sh again." >&2
    exit 1
fi

# ---- 3. switch the option on -------------------------------------------------

if [[ $is_gnome == yes ]]; then
    gs_list org.gnome.desktop.input-sources xkb-options drop tkey:vn
    gs_list org.gnome.desktop.input-sources xkb-options add tkey:vn
    sleep 1
else
    cat <<'EOF'
NOTE: this desktop is not GNOME, so you must add the keyboard option `tkey:vn`
yourself. This part is not tested. Examples:
  Sway:      input type:keyboard xkb_options tkey:vn
  Hyprland:  input { kb_options = tkey:vn }
  KDE:       ~/.config/kxkbrc  ->  [Layout]  Options=tkey:vn  ResetOldOptions=true
Then reload the compositor and run ./install.sh again.
EOF
fi
case "$("$python" -c 'from tkey.daemon import layout_ready; print(layout_ready())')" in
    True)  echo "PASS: the live keymap has the Vietnamese characters" ;;
    False) echo "FAIL: the compositor did not load tkey:vn. Log out and in once, then run ./install.sh again." >&2; exit 1 ;;
    *)     echo "UNKNOWN: could not read the live keymap (no Xwayland or no xkbcomp). The daemon will warn." ;;
esac

# ---- 4. GNOME Shell extension: off in terminals ------------------------------
# It tells the daemon which app has the keyboard. GNOME on Wayland loads a new
# extension only at login.

if [[ $is_gnome == yes ]]; then
    mkdir -p "$ext_dir"
    cp "$here/shell/$ext_id/"* "$ext_dir/"
    gs_list org.gnome.shell enabled-extensions add "$ext_id"
    if [[ -e "${XDG_RUNTIME_DIR:-/nonexistent}/tkey-focus" ]]; then
        echo "PASS: the focus extension is loaded"
    else
        echo "NOTE: log out and in once to load the focus extension. Until then tkey is also on in terminals."
    fi
    if ! gsettings get org.gnome.shell enabled-extensions | grep -qi appindicator; then
        echo "NOTE: no AppIndicator extension is enabled, so the VN icon will not show. tkey still works."
    fi
else
    echo "NOTE: not GNOME: tkey cannot see the focused window, so it is also on in terminals."
fi

# ---- 5. start now and at every login -----------------------------------------
# A crash restarts it; the panic key and "Thoát tkey" in the menu end it
# cleanly, so those do not restart it.

mkdir -p "$(dirname "$unit")"
cat > "$unit" <<EOF
[Unit]
Description=tkey Vietnamese input
PartOf=graphical-session.target
After=graphical-session.target
StartLimitIntervalSec=120
StartLimitBurst=10

[Service]
WorkingDirectory=$here
ExecStart=$python -m tkey.daemon --method ${TKEY_METHOD:-vni}
Restart=on-failure
RestartSec=3

[Install]
WantedBy=graphical-session.target
EOF
systemctl --user daemon-reload
systemctl --user enable tkey.service
systemctl --user restart tkey.service
sleep 2
if systemctl --user is-active --quiet tkey.service; then
    echo "PASS: tkey is running and will start at every login"
else
    echo "FAIL: tkey did not start. Its last lines:" >&2
    journalctl --user -u tkey -n 8 -o cat >&2 || true
    exit 1
fi

cat <<EOF

Typing method: ${TKEY_METHOD:-vni}
Toggle Vietnamese: Ctrl+Shift+Alt, or the VN icon in the top bar.
Stop it: both Shift keys + Esc, or "Thoát tkey" in the icon menu.
Start it again: systemctl --user start tkey
This folder must stay where it is: the service runs from $here
EOF
