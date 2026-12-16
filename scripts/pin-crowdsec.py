"""Pin the in-tree LuCI application to a published commit and subtree."""
import json
import re
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
pin = root / 'sources/luci-crowdsec.json'
path = 'packages/luci-app-crowdsec'
repo = 'leoncode-openwrt/packages'


def output(*args):
    return subprocess.check_output(args, cwd=root, text=True).strip()


def update(commit):
    if not re.fullmatch('[0-9a-f]{40}', commit):
        raise ValueError('Full source commit required')
    tree = output('git', 'rev-parse', commit + ':' + path)
    remote = output('gh', 'api', f'repos/{repo}/contents/packages?ref={commit}',
                    '--jq', '.[] | select(.name=="luci-app-crowdsec") | .sha')
    if remote != tree or tree != output('git', 'rev-parse', 'HEAD:' + path):
        raise ValueError('Unexpected CrowdSec source tree')
    data = dict(repository=repo, commit=commit, tree=tree)
    if pin.exists() and json.loads(pin.read_text()) == data:
        return
    pin.write_text(json.dumps(data, indent=2) + '\n')
    subprocess.run(['git', 'add', str(pin)], cwd=root, check=True)
    subprocess.run(['git', 'commit', '-m', 'Pin LuCI CrowdSec source ' + commit, '--', str(pin)], cwd=root, check=True)


if __name__ == '__main__':
    if len(sys.argv) > 1:
        update(sys.argv[1])
    data = json.loads(pin.read_text())
    if (data['repository'] != repo or not re.fullmatch('[0-9a-f]{40}', data['commit'])
            or data['tree'] != output('git', 'rev-parse', 'HEAD:' + path)):
        raise ValueError('LuCI source pin does not match checkout')
