#!/bin/sh
# Copies the game into a checkout of Rawr X14U as its module "doom" (everything but the standalone entrance).
# Usage: tools/export_to_rawr.sh RAWR_CHECKOUT
set -e
cd "$(dirname "$0")/.."; D="$1/doom"; A=app/src/main
[ -f "$1/settings.gradle.kts" ] || { echo "not a Rawr checkout: $1"; exit 1; }
mkdir -p "$D/native" "$D/src/main/res/drawable-nodpi" "$D/src/main/res/values" "$D/src/main/java/com/rawr/doom" "$D/src/main/assets"
cp -r native/doom native/rawr "$D/native/"
cp -r "$A/cpp" "$D/src/main/"
for f in "$A"/java/com/rawr/doom/*.kt; do [ "$(basename "$f")" = IntroActivity.kt ] || cp "$f" "$D/src/main/java/com/rawr/doom/"; done
cp "$A"/res/drawable-nodpi/*_*[0-9tn].png "$D/src/main/res/drawable-nodpi/"; rm -f "$D/src/main/res/drawable-nodpi/ic_fg.png"
cp -r "$A/res/raw" "$D/src/main/res/"; cp "$A/res/values/styles.xml" "$D/src/main/res/values/"
cp "$A/assets/rawr.wad" "$D/src/main/assets/"; cp LICENSE "$D/"
git rev-parse HEAD > "$D/VERSION"
