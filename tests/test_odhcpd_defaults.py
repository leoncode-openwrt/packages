"""Run the packaged first-boot script with a disposable UCI command stub."""
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'packages/odhcpd-stable/files/odhcpd.defaults'
STUB = r"""
json_load() { :; }
json_select() { :; }
json_get_vars() { protocol=static; }
uci() {
    [ "$1" != -q ] || shift
    case "$1" in
        get) [ -f "$2" ] && cat "$2" ;;
        set) printf '%s\n' "${2#*=}" > "${2%%=*}" ;;
        add_list) printf '%s\n' "${2#*=}" >> "${2%%=*}" ;;
        delete) rm "$2" ;;
        commit) echo "$2" >> commits ;;
        batch) while read -r op arg; do uci "$op" "$arg" || return 1; done ;;
        *) exit 2 ;;
    esac
}
"""


class OdhcpdDefaults(unittest.TestCase):
    def apply(self, initial):
        script = SCRIPT.read_text().replace('. /usr/share/libubox/jshn.sh', STUB)
        script = script.replace('/etc/config/dhcp', 'config').replace('/etc/board.json', 'board')
        script = script.replace('/proc/sys/net/ipv6', 'ipv6').replace('/usr/sbin/dnsmasq', 'dnsmasq')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('board', 'ipv6', 'dnsmasq'):
                (root / name).touch()
            for key, value in initial.items():
                (root / key).write_text(value)
            for _ in range(2):
                subprocess.run(['sh', '-c', script], cwd=root, check=True)
            self.assertEqual((root / 'commits').read_text(), 'dhcp\n')
            return {p.name: p.read_text().strip() for p in root.glob('dhcp.*')}

    def test_fresh_install(self):
        result = self.apply({})
        self.assertEqual(result['dhcp.lan.ra'], 'server')
        self.assertEqual(result['dhcp.lan.dhcpv6'], 'server')
        self.assertEqual(result['dhcp.odhcpd.maindhcp'], '0')
        self.assertEqual(result['dhcp.odhcpd.hostsdir'], '/tmp/hosts')
        for suffix in ('leasefile', 'leasetrigger', 'leasedir'):
            self.assertNotIn('dhcp.odhcpd.' + suffix, result)
        self.assertNotIn('dhcp.lan.ra_useleasetime', result)

    def test_upgrade_preserves_dnsmasq_and_custom_paths(self):
        keep = {'dhcp.odhcpd': 'odhcpd', 'dhcp.odhcpd.piodir': '/tmp/pio',
                'dhcp.odhcpd.hostsdir': '/tmp/hosts', 'dhcp.odhcpd.leasedir': '/tmp/custom',
                'dhcp.dnsmasq.leasefile': '/etc/dhcp.leases', 'dhcp.lan.ra': 'relay'}
        obsolete = {'dhcp.odhcpd.leasefile': '/tmp/hosts/odhcpd',
                    'dhcp.odhcpd.leasetrigger': '/usr/sbin/odhcpd-update',
                    'dhcp.lan.ra_useleasetime': '1'}
        self.assertEqual(self.apply({**keep, **obsolete}), keep)

    def test_existing_lan_without_global_section(self):
        lan = {'dhcp.lan': 'dhcp', 'dhcp.lan.ra': 'relay', 'dhcp.lan.dhcpv6': 'relay',
               'dhcp.lan.dhcpv4': 'disabled', 'dhcp.lan.ndp': 'relay'}
        result = self.apply({**lan, 'dhcp.lan.ra_useleasetime': '1'})
        self.assertEqual({k: v for k, v in result.items() if k.startswith('dhcp.lan')}, lan)
