#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
r=${1:-}
[[ $EUID == 0 && -f "$r/etc/xiaoxiaobai-zero3w" ]] || { echo 'Requires root and ZERO3W'; exit 1; }
for f in usr/bin/python3 usr/bin/nmcli usr/sbin/dnsmasq; do test -e "$r/$f"; done
if [[ -f SHA256SUMS ]]; then sha256sum -c SHA256SUMS; fi
dir="$r/usr/local/lib/xxb-wifi"
install -d -m755 "$dir"
install -m644 portal.py ui.js index.html joining.html "$dir/"
key="$r/etc/xiaoxiaobai-ap.key"
if [[ ! -s "$key" ]]; then
  umask 077
  python3 -c 'import secrets; print("".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(14)))' > "$key"
fi
chmod 600 "$key"
unit=xxb-wifi-setup.service
install -m644 "$unit" "$r/etc/systemd/system/$unit"
ln -sfn "../$unit" "$r/etc/systemd/system/multi-user.target.wants/$unit"
if [[ -z "$r" ]]; then
    systemctl daemon-reload
    systemctl enable --now "$unit"
    echo "SSID: XiaoXiaoBai-Setup   URL: http://192.168.4.1/"
    printf 'Hotspot password: '
    cat "$key"
fi
