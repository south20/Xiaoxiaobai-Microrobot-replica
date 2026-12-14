#!/usr/bin/env bash
# Build a self-contained V2 upgrade, including the GPL driver sources.
set -eu
cd "$(dirname "$0")/../../.."
out=${1:-build/aic3x}
mkdir -p "$out"
out=$(cd "$out" && pwd)
work=$(mktemp -d "$out/.stage.XXXXXX")
T=$work/xxb-aic3x
mkdir -p "$T"/payload/{src/api,webui/js/pages}
cp -R image/zero3w/aic3x/. "$T/"
cp src/{aic3x_audio,esp32_link,hardware_profile,voice_chat}.py "$T/payload/src/"
cp src/api/{interaction,server}.py "$T/payload/src/api/"
cp webui/js/pages/{interaction,settings}.js "$T/payload/webui/js/pages/"
cd "$T"
test -s xxb-aic3x.dtbo && test -s snd-soc-xxb-aic3x.ko
if command -v sha256sum >/dev/null; then
    find . -type f ! -name SHA256SUMS -print0 | xargs -0 sha256sum >SHA256SUMS
else
    find . -type f ! -name SHA256SUMS -print0 | xargs -0 shasum -a 256 >SHA256SUMS
fi
cd "$work"
COPYFILE_DISABLE=1 tar czf "$out/xxb-aic3x.tar.gz" xxb-aic3x
rm -r "$work"
