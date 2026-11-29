"""Local causes beside the bingo on Ohio town pages of findbingo.org (data/public/bingo-local-causes.json).

Owner direction, November 29, 2026: promote Gerald Moore Jr.'s nonprofits next to the local bingo where it is logical, so
halls looking for a cause to back (a benefit night, or part of the charitable distributions Ohio bingo already makes) and
players can find them. An entry shows only with an EIN, an IRS 501(c)(3) status and the day that was checked
(irs_checked), on the town pages its "towns" list names. Introductions go through Find Bingo's own contact address, so the
page promises nothing on the nonprofit's behalf.
"""
import html
import json
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
DATA = 'data/public/bingo-local-causes.json'
CONTACT = 'travis@vethomeguard.org'
# A leaf, drawn inline so the shared icon sprite on every page stays the same.
LEAF = ('<svg class="ic" aria-hidden="true" viewBox="0 0 24 24"><path d="M5 19c0-8 5-14 15-14 0 10-6 15-14 15"/>'
        '<path d="M5 19c3-4 6-6.5 10-8.5"/></svg>')


def e(text):
    return html.escape(str(text or ''), quote=True)


def shown(entry):
    return entry.get('irs') == '501(c)(3)' and all(str(entry.get(k) or '').strip() for k in ('name', 'ein', 'irs_checked', 'url', 'summary'))


def load(root=ROOT):
    """{(state code, town lower case): [entries]}."""
    path = Path(root) / DATA
    if not path.is_file():
        return {}
    found = {}
    for entry in json.loads(path.read_text(encoding='utf-8'))['entries']:
        if shown(entry):
            for town in entry.get('towns') or []:
                found.setdefault((entry['state'].upper(), town.strip().lower()), []).append(entry)
    return found


def block(entries, town, icon=''):
    """The section for a town page, or '' when the town has no cause listed."""
    if not entries:
        return ''
    cards = ''.join(
        f'<li><article class="cause"><h3><a href="{e(x["url"])}" rel="noopener">{e(x["name"])}</a></h3>'
        f'<p class="small">{e(x.get("city") or town)} · Registered 501(c)(3)</p><p>{e(x["summary"])}</p>'
        f'<p class="small"><a href="{e(x["url"])}" rel="noopener">Visit the website</a>'
        + (f' · <a href="{e(x["volunteer_url"])}" rel="noopener">Volunteer</a>' if x.get('volunteer_url') else '')
        + '</p></article></li>' for x in entries)
    subject = quote(f'Bingo benefit for a {town} cause')
    return (f'<section id="local-causes" aria-labelledby="local-causes-h"><h2 id="local-causes-h">{icon}A {e(town)} cause bingo can back</h2>'
            '<p>Ohio bingo is run by charities to raise money for good causes. If you play or run a game near '
            f'{e(town)}, this local nonprofit is worth knowing.</p>'
            f'<ul style="list-style:none;padding:0">{cards}</ul>'
            f'<p class="small">Run a game near {e(town)} and want to hold a benefit night or share your charitable distributions with a '
            f'local cause? <a href="mailto:{CONTACT}?subject={subject}">Email Find Bingo</a> and we will make the introduction.</p></section>')
