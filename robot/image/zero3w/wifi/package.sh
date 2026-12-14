#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
out=${1:-"$here/../../../build/image/zero3w"}
mkdir -p "$out"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/xxb-wifi"
cp "$here"/{portal.py,test_portal.py,index.html,joining.html,ui.js,install.sh,xxb-wifi-setup.service,README.md} "$work/xxb-wifi/"
(cd "$work/xxb-wifi"
 if command -v sha256sum >/dev/null; then sha256sum *; else shasum -a 256 *; fi > ../manifest
 mv ../manifest SHA256SUMS)
COPYFILE_DISABLE=1 tar czf "$out/xxb-wifi.tar.gz" -C "$work" xxb-wifi
