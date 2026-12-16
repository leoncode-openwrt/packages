#!/bin/sh
set -eu
po="$PWD/po/de/crowdsec.po"
cd "$1"
mkdir lib
base=https://raw.githubusercontent.com/openwrt/luci/a82301f7a96de8fa1e0ec120e63d83d0657477dc/modules/luci-base/src
for file in lib/lmo.h lib/lmo.c po2lmo.c; do
 curl --retry 3 -fsSL "$base/$file" -o "$file"
done
if command -v sha256sum >/dev/null; then set -- sha256sum; else set -- shasum -a 256; fi
"$@" -c checksums
# po2lmo only uses sfh_hash. Omit the runtime plural expression parser.
sed -e '/#include "plural_formula.h"/d' -e '/^uint32_t lmo_canon_hash/,$d' lib/lmo.c >lib/hash.c
cc -o po2lmo po2lmo.c lib/hash.c
./po2lmo "$po" lang/usr/lib/lua/luci/i18n/crowdsec.de.lmo
test -s lang/usr/lib/lua/luci/i18n/crowdsec.de.lmo
