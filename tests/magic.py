"""The Magic: The Gathering section of findbingo.org (scripts/findbingo_magic.py, scripts/magic/).

Offline: the naming rules that decide which store listing is which TCGplayer product, the built pages (sources,
the Fan Content Policy notice, no store counts, no card pictures, no ad code beyond findbingo.org's own), and the
published data (every store has a reason to be listed, every compared price points at a real store and product).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'scripts/magic'))
import findbingo_magic as fm  # noqa: E402
import match  # noqa: E402

# ---- Naming rules -------------------------------------------------------------------------------------------
KINDS = {
    'Duskmourn: House of Horror Play Booster Box': 'play booster box',
    'MTG Duskmourn Play Booster Display (36 packs)': 'play booster box',
    'Duskmourn Collector Booster Box': 'collector booster box',
    'Duskmourn: House of Horror - Bundle': 'bundle',
    'Magic: The Gathering Foundations Beginner Box': 'beginner box',
    'Foundations Starter Collection': 'starter collection',
    'Duskmourn Commander Deck - Death Toll': 'commander deck',
    'Death Toll Commander Deck Collector\'s Edition': 'commander deck collector',
    'Duskmourn Play Booster Pack': 'play booster pack',
    'Duskmourn Prerelease Pack': 'prerelease pack',
    'Duskmourn Play Booster Box (Japanese)': None,
    'Duskmourn Play Booster Box Case (6 boxes)': None,
    'Dragon Shield Matte Sleeves': None,
    'Sheoldred, the Apocalypse (Near Mint)': None,
    'Opened Duskmourn Bundle': None,
}
for title, kind in KINDS.items():
    assert match.kind_of(title) == kind, (title, match.kind_of(title), kind)

groups = [{'name': 'Duskmourn: House of Horror'}, {'name': 'Commander: Duskmourn'}, {'name': 'Foundations'}, {'name': 'Foundations Jumpstart'}]
names = match.set_names(groups)
assert match.set_of('Duskmourn Play Booster Box', names) == 'Duskmourn: House of Horror'
assert match.set_of('Foundations Jumpstart Booster Box', names) == 'Foundations Jumpstart', 'the longest set name wins'
market = match.index_market([
    {'id': 1, 'name': 'Duskmourn: House of Horror Play Booster Box'},
    {'id': 2, 'name': 'Duskmourn: House of Horror Bundle'},
    {'id': 3, 'name': 'Duskmourn: House of Horror Commander Deck - Death Toll'},
    {'id': 4, 'name': 'Duskmourn: House of Horror Commander Deck - Jump Scare!'},
    {'id': 5, 'name': 'Foundations Bundle'}, {'id': 6, 'name': 'Foundations Bundle (Gift Edition)'}, {'id': 7, 'name': 'Foundations Bundle Box'},
], names)
assert match.match('MTG Duskmourn Play Booster Display', names, market)['id'] == 1
assert match.match('Duskmourn Bundle', names, market)['id'] == 2
assert match.match('Death Toll - Duskmourn Commander Deck', names, market)['id'] == 3
assert match.match('Jump Scare Commander Deck', names, market)['id'] == 4
assert match.match('Duskmourn Collector Booster Box', names, market) is None, 'no TCGplayer product with that key: not compared'
assert match.match('Foundations Bundle', names, market) is None, 'two TCGplayer products share the key: not compared rather than guessed'

# ---- Built pages ------------------------------------------------------------------------------------------------
data = ROOT / fm.DATA
live = fm.load(ROOT)
built = ROOT / 'bingo-site/findbingo/magic'
if not live:
    assert not built.exists(), 'Magic pages are built only once a state has data'
    print('magic: no state data yet; naming rules checked')
    sys.exit(0)

pages = fm.pages_for(ROOT)
assert pages[:2] == ['magic/', 'magic/start/'], pages
sitemap = (ROOT / 'bingo-site/findbingo/sitemap.xml').read_text()
for p in pages:
    for base in ('bingo-site/findbingo/', 'findbingo-site/'):
        f = ROOT / base / p / 'index.html'
        assert f.exists(), f
    html = (ROOT / 'bingo-site/findbingo' / p / 'index.html').read_text()
    text = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', html, flags=re.S)
    text = re.sub(r'<[^>]+>', ' ', text)
    assert f'<loc>https://www.findbingo.org/{p}</loc>' in sitemap, ('in the sitemap', p)
    assert fm.FAN_NOTICE in text.replace('&amp;', '&'), ('Fan Content Policy notice', p)
    assert not fm.COUNT_WORDS.search(text), ('no store counts in page text', p, fm.COUNT_WORDS.search(text).group(0))
    assert '<img' not in re.sub(r'<img src="/assets/vhg-logo\.png"[^>]*>', '', html), ('no pictures but the logo (no card art)', p)
    assert html.count('<h1>') == 1 and '<main id="main">' in html and 'class="skip"' in html, p
    assert 'pagead2' not in (ROOT / 'findbingo-site' / p / 'index.html').read_text(), ('no AdSense on the guide host', p)
    assert 'mailto:travis@vethomeguard.org' in html, p
    for m in re.finditer(r'<input[^>]*id="([^"]+)"', html):
        assert f'for="{m.group(1)}"' in html or m.group(0).count('type="checkbox"'), ('every field has a label', p, m.group(1))

for s in live:
    stores = s['stores']['stores']
    assert stores, s['code']
    page = (ROOT / 'bingo-site/findbingo/magic' / s['folder'] / 'index.html').read_text()
    for st in stores:
        assert f'id="st-{st["id"]}"' in page, st['id']
        assert st.get('source_url') or st.get('osm'), ('every store names where it came from', st['name'])
    if fm.compared(s):
        prices = (ROOT / 'bingo-site/findbingo/magic' / s['folder'] / 'prices/index.html').read_text()
        items = {i['id']: i for i in s['prices']['items']}
        for o in fm.compared(s):
            assert f'id="i-{o["item"]}"' in prices and f'id="st-{o["store"]}"' in prices, o
            assert 0.2 < o['price'] / items[o['item']]['market'] < 5, ('a price this far from market is a wrong match', o)
print('magic: naming rules, pages and data checked')
