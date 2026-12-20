"""The guide's sitemap dates (scripts/sitemap_dates.py): each page's lastmod is the newest source check date the page itself
shows, and a page that shows none carries no lastmod rather than a made-up one."""
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import sitemap_dates as sd  # noqa: E402

# The words and date forms the guide uses, in English and Spanish; scripts, styles and comments never count.
assert sd.lastmod('<p>Checked October 8, 2026</p><p>(Official source reviewed, December 2, 2026)</p>') == '2026-12-02'
assert sd.lastmod('<p>Source retrieved on 2026-11-23.</p><p>Verified as of November 30, 2026</p>') == '2026-11-30'
assert sd.lastmod('<p>Revisado el 8 de octubre de 2026</p>') == '2026-10-08'
assert sd.lastmod('<script>var x = "checked December 31, 2026"</script><p>Checked October 8, 2026</p>') == '2026-10-08'
assert sd.lastmod('<style>/* reviewed December 31, 2026 */</style><!-- checked December 30, 2026 --><p>About us</p>') is None
assert sd.lastmod('<p>Lists updated December 19, 2026. Next review January 4, 2027.</p>') is None, 'only check dates count'
assert sd.lastmod('<p>Checked <strong>November 5,</strong> 2026</p>') == '2026-11-05', 'markup inside the date'

sitemap = (ROOT / 'sitemap.xml').read_text()
base = 'https://guide.vethomeguard.org/'
rows = re.findall(r'<url><loc>([^<]+)</loc>(?:<lastmod>([^<]+)</lastmod>)?</url>', sitemap)
assert len(rows) == sitemap.count('<url>') and len(rows) > 5000, 'every entry reads'
dated = 0
for url, when in rows:
    key = url.replace('&amp;', '&')[len(base):]
    key = key + 'index.html' if key == '' or key.endswith('/') else key
    page = ROOT / key
    assert page.is_file(), key
    assert when == (sd.lastmod(page.read_text()) or ''), f'{key}: lastmod {when!r} is the newest check date the page shows'
    if when:
        dated += 1
        assert date.fromisoformat(when) <= date.today(), f'{key}: no future lastmod'
assert dated > len(rows) * 0.8, 'most pages show a check date'
print(f'PASS: guide sitemap lastmod is each page\'s newest shown source check date; pages that show none carry none ({dated} of {len(rows)} dated).')
