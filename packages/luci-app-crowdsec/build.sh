#!/bin/sh
set -eu
cd "$(dirname "$0")"
out=${1:-"$PWD/dist"}
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/root/usr/libexec/rpcd"
cp -R files/. "$tmp/root/"
export GOTOOLCHAIN=go1.27.1
go mod verify
go test -mod=readonly ./...
CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -mod=readonly -buildvcs=false -trimpath -ldflags="-s -w" -o "$tmp/root/usr/libexec/rpcd/luci.crowdsec" .
mkdir -p "$tmp/lang/usr/lib/lua/luci/i18n"
cp compiler.sha256 "$tmp/checksums"
sh compile-po.sh "$tmp"
python3 tests/catalog.py "$tmp/lang/usr/lib/lua/luci/i18n/crowdsec.de.lmo"
cp reload-rpcd "$tmp/"
version=1.0.0-r2
package() {
 name=$1
 tree=$2
 shift 2
 set -- mkpkg -F "$tmp/$tree" -I "name:$name" -I "version:$version" -I arch:x86_64 -I license:MIT -o "$out/$name-$version.apk" "$@"
 if [ -n "${SDK_APK:-}" ]; then
  host=$(dirname "$(dirname "$SDK_APK")")
  STAGING_DIR_HOST="$host" "$host/bin/fakeroot" "$SDK_APK" "$@"
 else
  docker run --rm -v "$tmp:$tmp" -v "$out:$out" alpine:3.23@sha256:469c9ea410b9215eaee7976ba6c0639039b444be8e5d638f7abbada189971eb2 \
   sh -ec 'cp -R "$1" /pkg; chown -R root:root /pkg; shift 4; apk mkpkg -F /pkg "$@"' sh "$tmp/$tree" "$@"
 fi
}
package luci-app-crowdsec root -I "description:CrowdSec status and decisions for LuCI" -I depends:luci-base \
 -s "post-install:$tmp/reload-rpcd" -s "post-upgrade:$tmp/reload-rpcd" -s "post-deinstall:$tmp/reload-rpcd"
package luci-i18n-crowdsec-de lang -I "description:German translations for LuCI CrowdSec" \
 -I "depends:luci-app-crowdsec=$version luci-i18n-base-de"
