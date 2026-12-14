#!/bin/bash
# On ARM64 Linux with the V2 headers, GNU make, gcc, binutils, kmod and dtc.
set -euo pipefail
cd "$(dirname "$0")"
k=6.1.84-10-rk2410-nocsf
headers=${HEADERS:-/usr/src/linux-headers-$k}
test "$(uname -m)" = aarch64
tmp=$(mktemp -d)
cp driver/* "$tmp/"
make -C "$headers" M="$tmp" modules
modinfo -F vermagic "$tmp/snd-soc-xxb-aic3x.ko" |grep -F "$k "
dtc -@ -I dts -O dtb -o xxb-aic3x.dtbo xxb-aic3x.dts
cp "$tmp/snd-soc-xxb-aic3x.ko" .
rm -r "$tmp"
