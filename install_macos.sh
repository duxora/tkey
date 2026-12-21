#!/bin/bash
set -eu

usage() {
    echo "Usage: $0 install [--method vni|telex] [--new-style] | uninstall" >&2
    exit 1
}

if [ "$(uname)" != Darwin ]; then
    echo "This installer requires macOS." >&2
    exit 1
fi

venv="$HOME/.local/share/tkey/venv"
plist="$HOME/Library/LaunchAgents/com.tkey.macos.plist"
domain="gui/$(id -u)"
action="${1:-}"
[ "$#" -gt 0 ] || usage
shift
case "$action" in
    uninstall)
        [ "$#" -eq 0 ] || usage
        launchctl bootout "$domain/com.tkey.macos" || true
        rm -f "$plist"
        rm -rf "$venv"
        exit 0
        ;;
    install) ;;
    *) usage ;;
esac

method=vni
new_style=false
while [ "$#" -gt 0 ]; do
    case "$1" in
        --method)
            [ "$#" -ge 2 ] || usage
            case "$2" in vni|telex) method="$2" ;; *) usage ;; esac
            shift 2
            ;;
        --new-style) new_style=true; shift ;;
        *) usage ;;
    esac
done

repo="$(cd "$(dirname "$0")" && pwd -P)"
python3 -m venv "$venv"
"$venv/bin/python" -m pip install pyobjc-framework-Quartz rumps
mkdir -p "$HOME/Library/LaunchAgents"
xml() {
    local value="$1"
    value="${value//&/&amp;}"
    value="${value//</&lt;}"
    value="${value//>/&gt;}"
    printf '%s' "$value"
}
{
    printf '%s\n' '<?xml version="1.0" encoding="UTF-8"?>' '<plist version="1.0"><dict>'
    printf '%s\n' '<key>Label</key><string>com.tkey.macos</string>' '<key>ProgramArguments</key><array>'
    printf '<string>%s/bin/python</string>\n' "$(xml "$venv")"
    printf '<string>-m</string><string>tkey.macos</string><string>--method</string><string>%s</string>\n' "$method"
    if "$new_style"; then printf '%s\n' '<string>--new-style</string>'; fi
    printf '</array><key>WorkingDirectory</key><string>%s</string>\n' "$(xml "$repo")"
    printf '%s\n' '<key>RunAtLoad</key><true/><key>KeepAlive</key><true/></dict></plist>'
} > "$plist"
launchctl bootstrap "$domain" "$plist"
echo "Grant Accessibility and Input Monitoring to $venv/bin/python in System Settings."
