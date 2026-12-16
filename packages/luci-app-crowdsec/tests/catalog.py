"""Check the compiled German catalog against all translatable view strings."""
from pathlib import Path
import re
import sys

view = Path('files/www/luci-static/resources/view/crowdsec.js').read_text()
keys = set(re.findall(r"_\('([^']+)'\)", view))
po = Path('po/de/crowdsec.po').read_text()
catalog = dict(re.findall(r'msgid "(.+)"\nmsgstr "(.+)"', po))
if not keys or keys != catalog.keys():
    sys.exit(f'Catalog mismatch: {keys ^ catalog.keys()}')
lmo = Path(sys.argv[1]).read_bytes()
for key, value in catalog.items():
    if value.encode() not in lmo or value.count('%s') != key.count('%s'):
        sys.exit(f'Invalid translation: {key}')
print(f'Validated {len(keys)} German translations')
