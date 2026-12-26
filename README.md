# LeonCode OpenWrt packages

Reproducible custom package builds using official OpenWrt release SDKs.
This is an independent packaging repository. Sources remain reviewable upstream forks:

| Source | Branch | Packages and architectures |
| --- | --- | --- |
| [ustp](https://github.com/leoncode-openwrt/ustp) | `main` | ustp / x86_64, aarch64_cortex-a53, mipsel_24kc |
| [usteer](https://github.com/leoncode-openwrt/usteer) | `main` | usteer / x86_64, aarch64_cortex-a53, mipsel_24kc |
| [odhcpd](https://github.com/leoncode-openwrt/odhcpd) | `main` | odhcpd-ipv6only / x86_64 |
| [cake-autorate](https://github.com/leoncode-openwrt/cake-autorate) | `master` | cake-autorate / x86_64 |
| [luci-app-crowdsec](https://github.com/leoncode-openwrt/luci-app-crowdsec) | `main` | luci-app-crowdsec, luci-i18n-crowdsec-de / x86_64 |

## LuCI CrowdSec

Revision 9 adds [luci-app-crowdsec](packages/luci-app-crowdsec) for x86_64.
Install `luci-i18n-crowdsec-de` for German translations. The English view under Status → CrowdSec uses the local CrowdSec CLI,
nftables counters and GeoLite2 database. Administrative users can add and
remove decisions. The app does not configure the engine or firewall.
Check the engine and bouncer configuration before use. Some OpenWrt builds
ship both packages with a conflicting /etc/config/crowdsec file.

The SDK APK tool packages the static Go helper and three LuCI files.
The reviewed source subtree is pinned in sources/luci-crowdsec.json.
After copying the exact git archive of the upstream commit into packages/luci-app-crowdsec, run python3 scripts/pin-crowdsec.py FULL_COMMIT
and advance the package and feed revisions before release.

## odhcpd relay

Recipe revision 11 pins odhcpd-ipv6only r3 to LeonCode commit 608720e.
Relayed DNSSL respects the outgoing MTU, explicit withdrawals and ra_dns.
The fork retains DHCPv6 domain rewriting and preserves Reconfigure Key
delivery in ordinary Replies. The r2 UCI migration stays unchanged.

## odhcpd defaults

Feed revision 10 ships odhcpd-ipv6only r2 with the same daemon as r1.
The UCI defaults script drops obsolete `dhcp.odhcpd.leasefile`,
`dhcp.odhcpd.leasetrigger` and `dhcp.lan.ra_useleasetime` on upgrade.
It preserves the dnsmasq lease file and existing LAN modes. New LAN sections
receive the usual defaults. Relay mode needs no local lease directory.
The migration only runs when the OpenWrt UCI defaults script is executed.

## CAKE Autorate

Feed revision 5 adds a router package from the pinned LeonCode source tree.
It uses Bash, fping and existing SQM shapers. The build ships the upstream
profile as an example under `/usr/share/cake-autorate/config.primary.sh.example`.
The managed procd service stays idle without a profile. No local router
configuration is included.

Feed revision 6 ships the [directional backoff option](https://github.com/leoncode-openwrt/cake-autorate/pull/1).
It defaults to zero. Set `enable_directional_backoff=1` in the managed
instance profile to opt in when using ping or fping with both shapers active.
Only the first cut on the quieter side may be softened. Sustained congestion
retains the regular reductions. CI runs the pinned controller regression tests
and verifies the installed default.

Feed revision 7 adds the [optional upload burst](https://github.com/leoncode-openwrt/cake-autorate/pull/2).
It defaults to zero independently of directional backoff. Set
`enable_upload_burst=1` in the managed profile and restart the running
`cake-autorate-managed` service to apply changes. Both shapers must have
rate adjustment enabled, with a regular maximum high-load step of 4%.
Three consecutive high-upload samples each need a clean probe response
before the next sample. Up to six upload steps may then reach 6%.
CI exercises both policies and checks both installed defaults.

For an intentional migration, back up SQM and the existing profile, stop and
disable any previous controller, and archive its init script outside
`/etc/init.d`. The managed service refuses to run while the old
`/etc/init.d/cake-autorate` exists. Verify both interfaces have CAKE queues.
Review the example and create `/etc/cake-autorate/config.primary.sh` as a
root-owned Bash file with mode 0600. Set the actual interfaces and rate limits.
Enable and start `cake-autorate-managed` only after review. Verify both
shapers, system logs and throughput under load. To revert, stop and disable
the managed service before restoring the original controller. Never run two
controllers on the same queues.

## USTP

Feed revision 14 packages USTP 2026.12.26~f6572bf9-r1 from LeonCode
commit f6572bf9. On orderly restart of a netifd-managed bridge, the
outgoing daemon preserves port states and waits up to three seconds for
its successor before requesting kernel STP. An upgrade from revision 13
still runs the old shutdown logic once. Switches already in legacy mode
may require separate protocol detection.

Feed revision 13 packages USTP 2026.12.25~7f78defb-r1 from LeonCode
commit 7f78defb. The worker reserves queue space for packet, link and
timer events. Bridge discovery skips ports that disappear during a scan.
When netifd omits the bridge priority, USTP tracks delayed kernel updates.
An explicit ubus priority takes precedence, including zero.

## Usteer configuration

Feed revision 15 packages Usteer 2026.12.26-r1 from LeonCode commit
[7e8e9f8](https://github.com/leoncode-openwrt/usteer/commit/7e8e9f88a1d7097e19811bb0cc70d3ac7063c27a).
Partial `update_config` calls retain the existing SSID, aggressiveness
MAC and event log lists when omitted. Explicit empty arrays still clear
lists. Full `set_config` calls keep their existing reset behavior.

## Usteer transport

Feed revision 12 packages Usteer 2026.12.25-r2 from LeonCode commit
dc8ed1a. Persistent local size warnings are suppressed per interface.
Socket errors remain visible, including EMSGSIZE.

AP packages require libzstd from the OpenWrt packages feed. The x86_64
package retains the optional runtime lookup. The default transmit mode
is `none`. Check `remote_zstd_available` in `ubus call usteer get_config`
on all receivers before enabling `option remote_compression 'zstd'` on
any sender. Discovery does not negotiate codecs. Level 1 compression
precedes splitting and peer delivery. Updates that do not shrink or fit
use the plain MTU-bounded sender. The WLAN filter works in either mode.

The packaged init script passes the optional UCI boolean `hybrid_ipv4` to
usteerd. The default continues to use broadcast. Opt in on a trusted IPv4
LAN to use discovery every five seconds and unicast state updates. Legacy
peers continue to broadcast. The source pin must reach the Usteer main
branch before the release check can pass. Snapshot builds are separate.

## Automatic release builds

Actions checks the official OpenWrt version inventory twice daily. Final releases
from 25.12.6 onward are eligible; release candidates and moving snapshots are
excluded. Missing releases are retried. Source pins never follow a moving branch.
OpenWrt 25.12.5 is additionally allowed as an explicitly requested manual backfill
(`workflow_dispatch` with `release: 25.12.5`). Automatic discovery never selects
25.12.5, including after recipe revisions change. Its published feed is retained.
Future incompatible SDKs fail validation instead of publishing partial packages.

Each release verifies the signed OpenWrt SDK checksum lists, runs regression tests,
builds all ten APKs, checks metadata, ELF architecture or shell payloads and dependencies, then
signs packages and one aggregate index per architecture. All targets must pass.
[GitHub Releases](https://github.com/leoncode-openwrt/packages/releases) contains
architecture archives, source and SDK manifests, checksums and validation evidence.
Actions artifacts are build candidates, not published or hardware-tested packages.

Each archive contains `packages.adb` and a public verification key. Builds are tied
to the exact OpenWrt release and APK architecture. A release build is not a snapshot
build, even when the processor architecture matches. The new LeonCode signing key
is independent of the historical JxnLexn feed. Verify `keys/` before trusting it.
No workflow installs packages, changes device configuration or flashes firmware.
Hardware boot and runtime acceptance remain separate from build verification.

## Using the APK feed

[GitHub Pages](https://leoncode-openwrt.github.io/packages/) publishes the signed
feed after each successful release publication. Scheduled and manual runs also
retry deployment when no new OpenWrt release needs building.

| APK architecture | OpenWrt 25.12.6 feed |
| --- | --- |
| x86_64 | https://leoncode-openwrt.github.io/packages/25.12.6/x86_64/packages.adb |
| aarch64_cortex-a53 | https://leoncode-openwrt.github.io/packages/25.12.6/aarch64_cortex-a53/packages.adb |
| mipsel_24kc | https://leoncode-openwrt.github.io/packages/25.12.6/mipsel_24kc/packages.adb |

Use only the feed matching the device's exact OpenWrt release and APK architecture
(`. /etc/openwrt_release; echo "$DISTRIB_RELEASE"; cat /etc/apk/arch`). These feeds
also support the manually built 25.12.5 release: replace `25.12.6` in the URLs
above with `25.12.5`. Snapshots are unsupported. Keep the official OpenWrt feeds enabled for
dependencies. Adding a feed does not itself install packages or ensure that an
Attended Sysupgrade server can include them.

For a deliberately approved device setup:

1. Download [leoncode-packages.pem](https://leoncode-openwrt.github.io/packages/leoncode-packages.pem).
   Verify its DER SHA-256 against the value below (for example on an administrator
   computer using `openssl pkey -pubin -in leoncode-packages.pem -outform DER | openssl dgst -sha256`).
   Then copy it to `/etc/apk/keys/leoncode-packages.pem` on the device.
2. Add the matching index URL above as a single line in
   `/etc/apk/repositories.d/customfeeds.list`, preserving existing entries.
3. Run `apk update`, then inspect `apk policy ustp usteer` or
   `apk policy ustp odhcpd-ipv6only`. Review the selected versions before any
   separate package installation. Never bypass signature verification.

Public key DER SHA-256:

```text
ef2cc07584ad56d57d494a924d7636937b0cbf8e65d3b2e81e7be667285a7e6c
```

Each deployment reconstructs all published versions from immutable GitHub release
assets, checks archive hashes and package signatures, and selects the highest
numeric recipe revision per OpenWrt version. Revision-qualified package paths
(`/<release>/<arch>/rN/`) keep cached older indices usable; the stable signed index
references the selected revision. Previously published paths cannot disappear,
and APK bytes at an existing path cannot change. Do not delete release assets.

Pages publication requires the repository signing secret only to sign the stable
indices. Package files are copied unchanged. The deployment is atomic; all feeds
are staged together. After deployment, CI downloads and checks every published
file and uses the pinned OpenWrt APK tool to update and fetch from all active feeds
in isolated temporary roots. No packages are installed and no devices are contacted.

## Traceable source maintenance

`sources/prepared-pins.json` preserves the reviewed archive/patch provenance.
`sources/organization-pins.json` links the resulting source trees to exact commits
in the LeonCode forks. Original authorship and licenses are preserved. The initial
inputs originate from the earlier JxnLexn work; publication branding is LeonCode.

All USTP builds use one recipe and the same source commit, including DSA reception
and shutdown fixes, regardless of device role. odhcpd retains the DNS relay patch on the updated upstream base.
Revision 8 adds x86_64 Usteer without WLAN dependencies. Leave the optional
WLAN filter disabled on wired routers. Build pins must be reachable from the branches in the table above.
The older role-specific USTP builds remain in release `openwrt-25.12.6-r1`.

Source updates require a reviewed commit/patch pin and tests. Changed package
bytes require a new package revision. Release assets are never overwritten.
Signing is isolated from compilation; pull requests receive no signing secrets.
SDKs and Actions are pinned, and OpenWrt checksum signatures are verified against
the committed build-system key. The private signing key is the repository secret
`APK_REPOSITORY_KEY`; it is never committed or included in artifacts.

GitHub may delay scheduled workflows and disables public-repository schedules
after 60 days without repository activity. Check Actions health periodically;
manual dispatch is available. No artificial keepalive commits are created.

The former fixed-version publication/source-tip workflows are retired here.
Existing JxnLexn repositories, device feeds and trust stores remain unchanged.

## Optional WLAN filter in Usteer r5

Use this only with wired AP backhaul. Add `option suppress_wlan_broadcast '1'`
to the Usteer section and reload Usteer. Leave the option unset or set it to
zero to disable it. The option belongs to the package service, so changing
the daemon configuration over ubus alone does not toggle the filter.

The package depends on iw, nftables and kmod-nft-bridge. Keep the matching
OpenWrt distribution repositories enabled. The installation checks use the
signed OpenWrt runtime indexes alongside SDK candidates. The 25.12 APK
verification key is scoped to the dependency solver and comes from the
OpenWrt 25.12 distribution.

The helper enumerates AP interfaces with iw, scopes them to the configured
network devices and replaces only its own bridge table (usteer_wifi_v4).
It drops only outgoing Ethernet broadcasts to 255.255.255.255 with UDP
source and destination port 16720. It also covers legacy client BSSs.
Station and mesh interfaces are excluded. Do not enable this on APs
carrying inter-AP traffic over a wireless AP interface. Net hotplug events
request a delayed refresh via procd. Service stop removes the table.
