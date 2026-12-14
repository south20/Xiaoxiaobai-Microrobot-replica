#!/bin/bash
# Run from the packaged update directory on V2, or against a mounted image.
set -euo pipefail
cd "$(dirname "$0")"
K=6.1.84-10-rk2410-nocsf
root=${1:-}
app=$root/opt/xiaoxiaobai
units=$root/etc/systemd/system
test "$EUID" = 0
test -e "$root/etc/xiaoxiaobai-zero3w"
test -e "$root/lib/modules/$K/modules.dep"
test -e "$app/src/hd1910.py"
if [[ -z "$root" ]]; then
    [[ $(uname -r) == "$K" ]] || { echo "Wrong kernel, expected $K"; exit 1; }
    if [[ -e /etc/xiaoxiaobai-motion-enabled || -e /tmp/xiaoxiaobai_scheduler.pid ]]; then
        echo "Stop motion and disable the motion flag before updating."; exit 1
    fi
fi
sha256sum -c SHA256SUMS
if [[ -d payload ]]; then
    if [[ -z "$root" ]]; then
        backup=$(mktemp -d /var/backups/xxb-aic3x.XXXXXX)
        echo "Backup: $backup"
        (cd payload; find src webui -type f) | while read -r f; do
            if [[ -f "$app/$f" ]]; then
                install -D -m644 "$app/$f" "$backup/$f"
            fi
        done
    fi
    cp -R payload/src payload/webui "$app/"
fi
install -D -m644 snd-soc-xxb-aic3x.ko "$root/lib/modules/$K/extra/snd-soc-xxb-aic3x.ko"
install -m644 xxb-aic3x.dtbo "$root/boot/dtbo/xxb-aic3x.dtbo"
install -m755 xxb-aic3x-init "$root/usr/local/sbin/xxb-aic3x-init"
install -m644 xxb-aic3x.service "$units/"
install -D -m644 aic3x.conf "$units/xiaoxiaobai-display.service.d/aic3x.conf"
touch "$root/etc/xiaoxiaobai-aic3x-audio"
if [[ -n "$root" ]]; then
    chroot "$root" depmod -a "$K"
    chroot "$root" u-boot-update
else
    depmod -a "$K"
    u-boot-update
    systemctl daemon-reload
fi
for dt in xxb-aic3x rk3568-disable-fiq-debugger rk3568-i2c3-m0 rk3568-uart2-m0; do
    grep -q "$dt.dtbo" "$root/boot/extlinux/extlinux.conf"
done
echo 'AIC3X installed. Reboot to enable.'
