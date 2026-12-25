"""Check compression forwarding without an OpenWrt installation."""
from pathlib import Path
import shlex
import subprocess
import unittest


ETC = Path(__file__).resolve().parents[1] / 'packages/usteer/files/etc'


class Usteer(unittest.TestCase):
    def test_compression_defaults_to_plain(self):
        for line in (ETC / 'config/usteer').read_text().splitlines():
            fields = shlex.split(line, comments=True)
            if fields[:2] == ['option', 'remote_compression']:
                self.assertEqual(fields[2:], ['none'])

    def test_compression_is_an_optional_string(self):
        code = (ETC / 'init.d/usteer').read_text()
        # Load the init functions with just the UCI and JSON helpers they use.
        functions = '\n'.join(line for line in code.splitlines() if not line.startswith('. /'))
        mocks = r"""
config_get() { val=; if [ "$3" = remote_compression ]; then val="$mode"; fi; }
config_get_bool() { val=; if [ "$3" = hybrid_ipv4 ]; then val=1; fi; }
config_list_foreach() { :; }
json_add_boolean() { echo "bool $1 $2"; }
json_add_string() { echo "string $1 $2"; }
json_add_int() { echo "int $1 $2"; }
json_add_array() { :; }
json_close_array() { :; }
mode=$1
uci_usteer test
exit 0
"""
        for mode in ('', 'none', 'zstd'):
            with self.subTest(mode=mode):
                output = subprocess.check_output(
                    ['sh', '-c', functions + mocks, 'test', mode], text=True)
                expected = ['bool hybrid_ipv4 1']
                if mode:
                    expected.append('string remote_compression ' + mode)
                self.assertCountEqual(output.splitlines(), expected)
