# CrowdSec for LuCI

View CrowdSec decisions, recent alerts and firewall counters in **Status → CrowdSec**.
Search by IP address, reason or country code. Administrators can ban individual
public addresses and remove decisions by ID. The bouncer controls enforcement.

## Installation

Use the [signed LeonCode feed](https://github.com/leoncode-openwrt/packages)
for your exact OpenWrt release and architecture. The initial targets are
OpenWrt 25.12.5 and 25.12.6 on x86_64.

```sh
apk add luci-app-crowdsec
# Optional German translations
apk add luci-i18n-crowdsec-de
```

English is the default. Select German in LuCI to use the German catalog.
Installing or upgrading the app reloads rpcd. Sign in again if required.

Configure CrowdSec and its firewall bouncer separately. Some OpenWrt builds
ship both with conflicting ownership of /etc/config/crowdsec. The app
never installs those services or changes their configuration automatically.
It expects cscli 1.6.2 CSV fields and the nftables counters used by
crowdsec-firewall-bouncer 0.0.34. A missing counter appears as a dash.

## Data and access

The rpcd read ACL exposes status, capi, blocks and alerts. The write ACL
controls ban and unban. The app consults the local GeoLite2 City database
for missing country codes. Each request filters the full decision list
and returns up to 50 rows. Counters refresh every 15 seconds. Refresh
also updates decisions, alerts and Central API connectivity.

## Development

Run `go test ./...` and `./build.sh` with Go, Python 3, a C compiler, curl, Docker
and a SHA-256 utility. Local APKs under dist are unsigned. The feed
uses its verified SDK APK tool with fakeroot and signs in a separate job.
The build verifies the pinned upstream LuCI translation compiler sources.

For the optional browser test, install playwright-core and Chrome, copy
the target's luci.js, bootstrap/cascade.css and bootstrap/mobile.css next
to tests/view.cjs and run `node tests/view.cjs`. RPC calls are simulated.
