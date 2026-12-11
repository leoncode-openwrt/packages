"""Exercise the installed shell helper using a private mock network."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

FILES = Path(__file__).resolve().parents[1] / 'packages/usteer/files'


class WLAN(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.helper = self.root / 'helper'
        code = (FILES / 'usr/libexec/usteer-wlan').read_text()
        self.helper.write_text(code.replace('/var/run/', './').replace('/var/lock/', './'))
        mock = r'''#!/bin/sh
case "$(basename "$0")" in
uci) case "$3" in *.network) echo lan ;; *) echo "$OPTION" ;; esac ;;
ifstatus) echo lan ;;
jsonfilter) cat >/dev/null; echo "$BRIDGE" ;;
iw) cat radios ;;
flock|logger) : ;;
nft)
  case "$1" in
    list) test ! -f rules || echo "table bridge usteer_wifi_v4" ;;
    destroy) test "$2/$3/$4" = table/bridge/usteer_wifi_v4 && rm -f rules ;;
    -f) cat >pending; test "$REJECT" != 1 && mv pending rules ;;
    *) exit 1 ;;
  esac ;;
esac
'''
        for binary in 'uci ifstatus jsonfilter iw flock logger nft'.split():
            path = self.root / binary
            path.write_text(mock)
            path.chmod(0o755)
        self.rules = self.root / 'rules'
        self.radios = self.root / 'radios'
        self.radios.write_text('Interface wifi0\n type AP\nInterface sta0\n type managed\n'
                               'Interface mesh0\n type mesh point\nInterface legacy\n type AP\n'
                               'Interface bad*\n type AP\nInterface wifi0\n type AP\n')

    def invoke(self, action, success=True, **kwargs):
        env = dict(os.environ, PATH=str(self.root) + ':' + os.environ['PATH'])
        env.update({'OPTION': '1', 'BRIDGE': 'br-lan', 'REJECT': '0', **kwargs})
        p = subprocess.run(['sh', self.helper, action], cwd=self.root, env=env)
        self.assertEqual(p.returncode == 0, success)

    def test_scope_and_lifecycle(self):
        self.invoke('start', OPTION='0')
        self.assertFalse(self.rules.exists())
        self.invoke('start')
        rules = self.rules.read_text()
        self.assertEqual(rules.count('counter drop'), 2)
        for name in ('wifi0', 'legacy'):
            self.assertIn(f'meta obrname "br-lan" oifname "{name}" ether daddr ff:ff:ff:ff:ff:ff '
                          'ip daddr 255.255.255.255 udp sport 16720 udp dport 16720 counter drop', rules)
        self.radios.write_text('Interface new0\n type AP\n')
        self.invoke('refresh', False, REJECT='1')
        self.invoke('refresh', False, BRIDGE='br-*')
        self.assertEqual(self.rules.read_text(), rules)
        self.invoke('refresh')
        self.assertIn('new0', self.rules.read_text())
        self.assertNotIn('wifi0', self.rules.read_text())
        self.invoke('start', OPTION='0')
        self.assertFalse(self.rules.exists())
        self.invoke('start')
        self.invoke('stop')
        self.invoke('refresh')
        self.assertFalse(self.rules.exists())

    def test_no_takeover(self):
        self.rules.write_text('foreign')
        self.invoke('start', False)
        self.invoke('stop')
        self.assertEqual(self.rules.read_text(), 'foreign')
