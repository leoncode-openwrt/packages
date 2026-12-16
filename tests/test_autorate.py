import hashlib
import importlib.util
import io
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('pages', ROOT / 'scripts/pages.py')
pages = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pages)


class Autorate(unittest.TestCase):
    def test_service_guards_and_command(self):
        init = (ROOT / 'packages/cake-autorate/files/cake-autorate-managed.init').read_text()
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp) / 'config.primary.sh'
            legacy = Path(tmp) / 'legacy'
            script = init.replace('/etc/cake-autorate/config.primary.sh', str(profile))
            script = script.replace('/etc/init.d/cake-autorate', str(legacy))
            script += """
logger() { :; }
procd_open_instance() { echo open; }
procd_set_param() { echo "$@"; }
procd_close_instance() { echo close; }
start_service
"""
            def start():
                return subprocess.run(['sh', '-c', script], text=True, capture_output=True)
            idle = start()
            self.assertEqual((idle.returncode, idle.stdout), (0, ''))
            profile.write_text('if then\n')
            self.assertNotEqual(start().returncode, 0)
            profile.write_text('dl_if=ifb-wan\n')
            legacy.touch()
            conflict = start()
            self.assertNotEqual(conflict.returncode, 0)
            self.assertNotIn('open', conflict.stdout)
            legacy.unlink()
            active = start()
            self.assertEqual(active.returncode, 0, active.stderr)
            self.assertIn(f'command /bin/bash /usr/lib/cake-autorate/cake-autorate.sh {profile}', active.stdout)
            self.assertIn('CAKE_AUTORATE_SCRIPT_PREFIX=/usr/lib/cake-autorate', active.stdout)
            # Early profile validation writes to stderr before the controller
            # has installed its own log handler.
            self.assertIn('stderr 1', active.stdout.splitlines())

    def test_archived_and_current_feeds(self):
        for arch, rev, include, ok in [('x86_64', 4, False, True), ('x86_64', 5, True, True),
                                        ('x86_64', 8, True, True), ('x86_64', 9, True, True), ('x86_64', 10, True, False),
                                        ('x86_64', 5, False, False), ('mipsel_24kc', 5, True, False)]:
            with self.subTest(arch=arch, revision=rev, include=include), tempfile.TemporaryDirectory() as tmp:
                archive = Path(tmp) / 'feed.tar'
                target = Path(tmp) / 'output'
                files = {'first.apk': b'one', 'second.apk': b'two', 'packages.adb': b'index',
                         'leoncode-packages.pem': (ROOT / 'keys/leoncode-packages.pem').read_bytes()}
                if rev >= 8:
                    files['usteer-1.apk'] = b'usteer'
                if include:
                    files['cake-autorate-1.apk'] = b'cake'
                if rev == 9:
                    files['luci-i18n-crowdsec-de-1.0.0-r2.apk'] = b'de'
                    files['luci-app-crowdsec-1.0.0-r2.apk'] = b'crowdsec'
                files['SHA256SUMS'] = ''.join(hashlib.sha256(data).hexdigest() + '  ' + name + '\n'
                                               for name, data in files.items()).encode()
                with tarfile.open(archive, 'w') as tar:
                    for name, data in files.items():
                        info = tarfile.TarInfo(arch + '/' + name)
                        info.size = len(data)
                        tar.addfile(info, io.BytesIO(data))
                if ok:
                    self.assertEqual(len(pages.unpack(archive, arch, target, rev)), 2 + int(include) + int(rev >= 8) + 2 * int(rev == 9))
                else:
                    with self.assertRaises(ValueError):
                        pages.unpack(archive, arch, target, rev)
