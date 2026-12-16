"""Look up every view string by its LuCI SuperFastHash in the LMO index."""
from pathlib import Path
import re
import struct
import sys


def key_hash(key):
    # LuCI sfh_hash uses unsigned 32-bit arithmetic and signed tail bytes.
    data = key.encode()
    mask = 0xffffffff
    h = len(data)
    end = len(data) & ~3
    for a, b in struct.iter_unpack('<HH', data[:end]):
        h = (h + a) & mask
        h = ((h << 16) ^ (b << 11) ^ h) & mask
        h = (h + (h >> 11)) & mask
    tail = data[end:]
    if tail:
        h = (h + int.from_bytes(tail[:2], 'little', signed=len(tail) == 1)) & mask
        left, right = {1: (10, 1), 2: (11, 17), 3: (16, 11)}[len(tail)]
        h ^= h << left
        if len(tail) == 3:
            h ^= int.from_bytes(tail[2:], 'little', signed=True) << 18
        h &= mask
        h = (h + (h >> right)) & mask
    for left, right in [(3, 5), (4, 17), (25, 6)]:
        h = (h ^ (h << left)) & mask
        h = (h + (h >> right)) & mask
    return h


root = Path(__file__).resolve().parents[1]
view = (root / 'files/www/luci-static/resources/view/crowdsec.js').read_text()
keys = set(re.findall(r"_\('([^']+)'\)", view))
po = (root / 'po/de/crowdsec.po').read_text()
catalog = dict(re.findall(r'msgid "(.+)"\nmsgstr "(.+)"', po))
if not keys or keys != catalog.keys():
    sys.exit(f'Catalog mismatch: {keys ^ catalog.keys()}')
lmo = Path(sys.argv[1]).read_bytes()
start, = struct.unpack('>I', lmo[-4:])
index = {}
for key, _, offset, size in struct.iter_unpack('>IIII', lmo[start:-4]):
    if (index and key <= previous) or offset + size > start:
        sys.exit('Invalid LMO index')
    index[key] = lmo[offset:offset+size]
    previous = key
for key, value in catalog.items():
    if index.get(key_hash(key)) != value.encode() or value.count('%s') != key.count('%s'):
        sys.exit(f'Invalid translation: {key}')
print(f'Validated {len(keys)} German translations')
