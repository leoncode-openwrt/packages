"""Verify the vendored application against its separate public repository."""
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
pin = root / 'sources/luci-crowdsec.json'
path = root / 'packages/luci-app-crowdsec'
repo = 'leoncode-openwrt/luci-app-crowdsec'
spec = importlib.util.spec_from_file_location('validation', root / 'scripts/validate-prepared.py')
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


def api(endpoint):
    return json.loads(subprocess.check_output(['gh', 'api', f'repos/{repo}/{endpoint}']))


def main():
    current = json.loads(pin.read_text())
    commit = sys.argv[1] if len(sys.argv) > 1 else current['commit']
    if not re.fullmatch('[0-9a-f]{40}', commit):
        raise ValueError('Full source commit required')
    tree = v.directory_tree(path)
    data = dict(repository=repo, commit=commit, tree=tree)
    if len(sys.argv) == 1 and current != data:
        raise ValueError('LuCI source pin does not match the package directory')
    if len(sys.argv) > 1:
        if api('git/commits/' + commit)['tree']['sha'] != tree:
            raise ValueError('Copy the exact upstream git archive into packages/luci-app-crowdsec')
        if api('compare/' + commit + '...main')['status'] not in ('identical', 'ahead'):
            raise ValueError('Source commit must be reachable from main')
        if current != data:
            pin.write_text(json.dumps(data, indent=2) + '\n')
            subprocess.run(['git', 'add', str(pin), str(path)], cwd=root, check=True)
            subprocess.run(['git', 'commit', '-m', 'Pin LuCI CrowdSec source ' + commit,
                            '--', str(pin), str(path)], cwd=root, check=True)


if __name__ == '__main__':
    main()
