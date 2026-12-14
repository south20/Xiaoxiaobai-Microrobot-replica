#!/usr/bin/env bash
# ARM64 Debian/Ubuntu, root, with uv, curl, xz, e2fsprogs, util-linux.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
out=${OUT:-"$here/../../build/image/zero3w"}
mkdir -p "$out"
out=$(cd "$out" && pwd)
work=$(mktemp -d "$out/.build.XXXXXX")
loop=
cleanup() {
    if mountpoint -q "$work/root/config"; then umount "$work/root/config"; fi
    if mountpoint -q "$work/root"; then umount "$work/root"; fi
    if [[ -n "$loop" ]]; then losetup -d "$loop"; fi
}
trap cleanup EXIT
[[ $EUID == 0 && $(uname -m) == aarch64 ]]
name=xiaoxiaobai-zero3w-hd1910.img.xz
if [[ ${XXB_AIC3X:-0} == 1 ]]; then name=xiaoxiaobai-zero3w-hd1910-aic3x.img.xz; fi
if [[ ${XXB_WIFI:-0} == 1 ]]; then
    name=${name%.img.xz}-wifi.img.xz
fi
[[ ! -e "$out/$name" ]] || { echo "Choose a new OUT directory" >&2; exit 1; }
base=$work/base.img.xz
curl -fL --retry 3 https://github.com/radxa-build/radxa-zero3/releases/download/rsdk-b1/radxa-zero3_bookworm_kde_b1.output_512.img.xz -o "$base"
echo "47b70ec81377f618505951fc9b4c40784e983c7fdff9706fdf79c13b6cd20730  $base" | sha256sum -c -
xz -dc "$base" > "$work/target.img"
curl -fL --retry 3 https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-arm64-static.tar.xz -o "$work/ffmpeg.tar.xz"
uv python install --install-dir "$work/python" cpython-3.12.16-linux-aarch64-gnu
runtime=$work/python/cpython-3.12.16-linux-aarch64-gnu
uv pip install --python "$runtime/bin/python3.12" --only-binary :all: --target "$work/site" -r "$here/requirements.txt"
loop=$(losetup --find --show --partscan "$work/target.img")
udevadm settle
mkdir -p "$work/root"
mount "${loop}p3" "$work/root"
mount "${loop}p1" "$work/root/config"
bash "$here/provision.sh" "$work/root" "$runtime" "$work/site" "$work/ffmpeg.tar.xz"
if [[ ${XXB_AIC3X:-0} == 1 ]]; then
    bash "$here/aic3x/package.sh" "$work"
    tar -xzf "$work/xxb-aic3x.tar.gz" -C "$work"
    bash "$work/xxb-aic3x/install.sh" "$work/root"
fi
if [[ ${XXB_WIFI:-0} == 1 ]]; then
    bash "$here/wifi/package.sh" "$work"
    tar -xzf "$work/xxb-wifi.tar.gz" -C "$work"
    bash "$work/xxb-wifi/install.sh" "$work/root"
    install -m600 -o "${SUDO_UID:-0}" "$work/root/etc/xiaoxiaobai-ap.key" "$out/$name.key"
fi
umount "$work/root/config"
umount "$work/root"
e2fsck -fn "${loop}p3"
losetup -d "$loop"; loop=
xz -T0 -2 -c "$work/target.img" > "$work/$name"
mv "$work/$name" "$out/$name"
(cd "$out" && sha256sum "$name" > "$name.sha256")
rm -rf "$work"
