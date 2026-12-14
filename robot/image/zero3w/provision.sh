#!/usr/bin/env bash
# Run on arm64 Linux against the mounted, verified ZERO 3 Bookworm b1 root.
set -euo pipefail
root=${1:?root mount}
runtime=${2:?standalone arm64 Python directory}
packages=${3:?arm64 site-packages}
ffmpeg_tar=${4:?static arm64 ffmpeg archive}
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
mountpoint -q "$root"
test -f "$root/boot/dtbo/rk3568-uart2-m0.dtbo.disabled"
test -f "$root/config/before.txt"
test "$(uname -m)" = aarch64
install -d "$root/opt/xxb-python" "$root/opt/xiaoxiaobai"
cp -a "$runtime"/. "$root/opt/xxb-python/"
cp -a "$packages"/. "$root/opt/xxb-python/lib/python3.12/site-packages/"
for entry in src calibration scripts systemd webui firmware image Makefile pyproject.toml uv.lock README.md LICENSE; do
    cp -a "$repo/$entry" "$root/opt/xiaoxiaobai/"
done
chroot "$root" /opt/xxb-python/bin/python3.12 -m venv --system-site-packages --without-pip /opt/xiaoxiaobai/.venv
echo 'f4149bb2b0784e30e99bdda85471c9b5930d3402014e934a5098b41d0f7201b1  '"$ffmpeg_tar" | sha256sum -c -
tar -xJf "$ffmpeg_tar" -C "$root/usr/local/bin" --strip-components=1 ffmpeg-7.0.2-arm64-static/{ffmpeg,ffprobe}
install -d "$root/usr/local/share/doc/xxb-ffmpeg"
tar -xJf "$ffmpeg_tar" -C "$root/usr/local/share/doc/xxb-ffmpeg" --strip-components=1 ffmpeg-7.0.2-arm64-static/GPLv3.txt

touch "$root/etc/xiaoxiaobai-zero3w"
echo '1 0 0 0' > "$root/etc/xiaoxiaobai-imu-mount"
echo i2c-dev > "$root/etc/modules-load.d/xiaoxiaobai.conf"
install -d "$root/etc/u-boot-menu/conf.d"
overlays=(rk3568-disable-fiq-debugger rk3568-uart2-m0 rk3568-i2c3-m0)
for o in "${overlays[@]}"; do
    cp "$root/boot/dtbo/$o.dtbo.disabled" "$root/boot/dtbo/$o.dtbo"
done
cat > "$root/etc/u-boot-menu/conf.d/99-xiaoxiaobai.conf" <<'EOF'
U_BOOT_PROMPT=0
U_BOOT_TIMEOUT=0
EOF
sed -i -E 's/console=(ttyFIQ0|ttyS2)[^ ]* //g;s/earlycon[^ ]* //g' "$root/etc/kernel/cmdline"
# Render with vendor generator, retaining board-revision specific fdtdir selection.
chroot "$root" u-boot-update
for o in "${overlays[@]}"; do grep -q "$o.dtbo" "$root/boot/extlinux/extlinux.conf"; done
for dev in ttyS2 ttyFIQ0; do
    ln -sfn /dev/null "$root/etc/systemd/system/serial-getty@$dev.service"
done

install -m755 "$here/prepare-account" "$root/usr/local/sbin/xxb-prepare-account"
units="$root/etc/systemd/system"
cat > "$units/xiaoxiaobai-account.service" <<'EOF'
[Unit]
Description=Prepare Xiaoxiaobai account on first boot
After=rsetup.service
ConditionPathExists=!/var/lib/xiaoxiaobai-account-ready
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/xxb-prepare-account
TimeoutStartSec=210
EOF
for name in api display; do
    unit="xiaoxiaobai-$name.service"
    sed -e 's@User=user@User=radxa@g' -e 's@/home/user/xiaoxiaobai@/opt/xiaoxiaobai@g' \
        -e '/^After=multi-user.target$/d' \
        -e '/^\[Unit\]/a Requires=xiaoxiaobai-account.service\nAfter=xiaoxiaobai-account.service' \
        "$repo/systemd/$unit" > "$units/$unit"
    ln -sfn "../$unit" "$units/multi-user.target.wants/$unit"
done
# Leave the multipurpose Pi image builder available as its own make target.
ln -sfn /lib/systemd/system/multi-user.target "$units/default.target"
# The head's direct Wi-Fi features read credentials via the existing privileged exporter.
install -m755 "$repo/systemd/xiaoxiaobai-wifi-export.py" "$root/usr/local/sbin/xiaoxiaobai-wifi-export"
cat > "$units/xiaoxiaobai-wifi-export.service" <<'EOF'
[Unit]
Description=Export saved networks for the XIAO USB head
Requires=xiaoxiaobai-account.service
After=xiaoxiaobai-account.service NetworkManager.service
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/xiaoxiaobai-wifi-export --group radxa
[Install]
WantedBy=multi-user.target
EOF
cat > "$units/xiaoxiaobai-wifi-export.path" <<'EOF'
[Unit]
Description=Watch for head network configuration changes
[Path]
PathChanged=/etc/NetworkManager/system-connections
PathChanged=/run/NetworkManager/system-connections
[Install]
WantedBy=multi-user.target
EOF
for suffix in service path; do
    ln -sfn "../xiaoxiaobai-wifi-export.$suffix" "$units/multi-user.target.wants/xiaoxiaobai-wifi-export.$suffix"
done
