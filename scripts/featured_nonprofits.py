"""Highlighted local nonprofits on county pages and state guide pages (data/featured-nonprofits.json).

Owner direction, November 29, 2026: registered 501(c)(3) nonprofits doing community good can ask to be highlighted
on the county or state page that fits. An entry shows only when its status is "confirmed" and it carries an EIN, the
date it was found on the IRS Tax Exempt Organization Search (irs_checked) and the date the organization confirmed
the listing. An entry with a county shows on that county's page; one with county null shows on its state's guide.
Every such page ends its main content with one plain line inviting nonprofits to ask; cards, when there are any,
sit just above that line.
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = 'data/featured-nonprofits.json'
ASK_URL = 'https://travisvought.com/grants/featured.html?from=vhg-veteran-resident-guide'
KEYS = ('name', 'ein', 'state', 'city', 'url', 'summary', 'irs_checked', 'confirmed', 'status')


def e(text):
    return html.escape(str(text or ''), quote=True)


def county_key(name):
    """A county name compared without case or a trailing County/Parish, so "Delaware" and "Delaware County" match."""
    return re.sub(r'\s+(county|parish)$', '', (name or '').strip().lower())


def shown(entry):
    return entry.get('status') == 'confirmed' and all(str(entry.get(k) or '').strip() for k in ('ein', 'irs_checked', 'confirmed'))


def load(root=ROOT):
    """Confirmed entries by (state code, county key), with county key None for state-level entries."""
    path = root / DATA
    if not path.is_file():
        return {}
    found = {}
    for entry in json.loads(path.read_text(encoding='utf-8'))['entries']:
        if shown(entry):
            county = entry.get('county')
            found.setdefault((entry['state'].upper(), county_key(county) if county else None), []).append(entry)
    return found


def ask_line(place):
    return (f'<p id="featured-nonprofits-ask" class="small">Registered 501(c)(3) doing good work in {e(place)}? '
            f'<a href="{ASK_URL}">Ask to be highlighted here</a>.</p>')


def block(entries, place):
    """The ask line alone when nothing is confirmed; otherwise a headed list of cards with the line under it."""
    if not entries:
        return ask_line(place)
    cards = ''.join(f'<li><article><h3><a href="{e(x["url"])}" rel="noopener">{e(x["name"])}</a></h3>'
                    f'<p class="small">{e(x["city"])}</p><p>{e(x["summary"])}</p>'
                    '<p class="small">Registered 501(c)(3)</p></article></li>' for x in entries)
    return (f'<section id="featured-nonprofits" aria-labelledby="featured-nonprofits-h"><h2 id="featured-nonprofits-h">'
            f'Highlighted local nonprofits in {e(place)}</h2><ul style="list-style:none;padding:0">{cards}</ul>'
            + ask_line(place) + '</section>')
