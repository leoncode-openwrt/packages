#!/usr/bin/env python3
"""Stage signed OpenWrt runtime indexes for the offline APK solver."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import releases


def stage(arch, sdk):
    root = releases.ROOT
    lock = json.loads((root / 'release-lock.json').read_text())
    version = lock['release']
    releases.version(version)
    group = next(g for g in lock['groups'] if g['arch'] == arch)
    target = group['target']
    if (arch, target) not in {('x86_64', 'x86/64'), ('aarch64_cortex-a53', 'mediatek/filogic'),
                               ('mipsel_24kc', 'ramips/mt7621')}:
        raise ValueError('Unexpected package target')
    sums = group['checksums']
    releases.verify_signature(sums.encode(), group['checksums_signature'].encode())
    entries = {line.split()[1].lstrip('*'): line.split()[0] for line in sums.splitlines() if len(line.split()) == 2}
    kmods, = [name for name in entries if re.fullmatch(r'kmods/[0-9.]+-[0-9]+-[a-f0-9]{32}/packages.adb', name)]
    base = f'{releases.BASE}/releases/{version}'
    dest = sdk / 'usteer-indexes'
    dest.mkdir()
    key = root / 'tests/dependencies' / ('openwrt-' + version.rsplit('.', 1)[0] + '.pem')
    if not key.is_file():
        raise ValueError('Review the OpenWrt release APK key before building')
    (dest / key.name).write_bytes(key.read_bytes())
    indexes = [('base', None), ('target', 'packages/packages.adb'), ('kmods', kmods)]
    if arch == 'x86_64':
        indexes.extend([('packages', None), ('luci', None)])
    for name, path in indexes:
        url = f'{base}/targets/{target}/{path}' if path else f'{base}/packages/{arch}/{name}/packages.adb'
        data = releases.fetch(url)
        if path and hashlib.sha256(data).hexdigest() != entries[path]:
            raise ValueError('OpenWrt index digest mismatch')
        index = dest / (name + '.adb')
        index.write_bytes(data)
        subprocess.run([sdk / 'staging_dir/host/bin/apk', '--keys-dir', dest, 'verify', index], check=True)


if __name__ == '__main__':
    stage(sys.argv[1], Path(sys.argv[2]).resolve())
