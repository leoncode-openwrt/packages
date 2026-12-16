#!/bin/sh
set -eu
cd "$(dirname "$0")"
out=${1:-"$PWD/dist"}
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/root/usr/libexec/rpcd"
cp -R files/. "$tmp/root/"
go mod verify
go test -mod=readonly ./...
CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -mod=readonly -buildvcs=false -trimpath -ldflags="-s -w" -o "$tmp/root/usr/libexec/rpcd/luci.crowdsec" .
name=luci-app-crowdsec
version=1.0.0-r2
set -- mkpkg -F "$tmp/root" -I "name:$name" -I "version:$version" -I arch:x86_64 -I license:MIT \
 -I "description:CrowdSec status and decisions for LuCI" -I "depends:luci-base crowdsec crowdsec-firewall-bouncer" -o "$out/$name-$version.apk"
if [ -n "${SDK_APK:-}" ]; then
 fakeroot sh -ec 'chown -R root:root "$1"; shift; exec "$@"' sh "$tmp/root" "$SDK_APK" "$@"
else
 docker run --rm -v "$tmp:$tmp" -v "$out:$out" alpine:3.23@sha256:469c9ea410b9215eaee7976ba6c0639039b444be8e5d638f7abbada189971eb2 \
  sh -ec 'cp -R "$1" /pkg; chown -R root:root /pkg; shift 4; apk mkpkg -F /pkg "$@"' sh "$tmp/root" "$@"
fi
