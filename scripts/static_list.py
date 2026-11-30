"""A plain-text list of every resource on each state page (owner direction, November 30, 2026).

The interactive directory on each state page is drawn by assets/guide.js after the page loads, so search
engines, AI assistants and anyone without scripts saw a state page with no listings at all, even though each
state carries dozens to hundreds of reviewed resources. This writes the same records into the page as one
closed "every resource as a plain list" panel under the directory: one line to visitors, the full list to
anything that reads the page's text. Names, organizations, phones, links and review dates come from the
state's resources file, the same records the directory shows.

a11y_finish.finish_named() calls add() for every generated page; a rebuild replaces the panel between its
markers instead of adding a second one.
"""
import datetime
import html as H
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPEN, CLOSE = '<!--static-list-->', '<!--/static-list-->'
_OLD = re.compile(re.escape(OPEN) + '.*?' + re.escape(CLOSE), re.S)
ANCHOR = '<section id="results" class="grid" aria-label="Matching resources"></section>'
LABELS = {'official_source_reviewed': 'Official source reviewed'}


def _edition(code):
    path = os.path.join(ROOT, 'assets', 'editions', f'{code}.js')
    if not os.path.exists(path):
        return None
    text = open(path, encoding='utf-8').read()
    name = re.search(r'\bname:"([^"]+)"', text)
    res = re.search(r'"resources":\s*"([^"]+)"', text)
    if not (name and res):
        return None
    return name.group(1), res.group(1)


def _date(iso):
    try:
        d = datetime.date.fromisoformat(iso)
    except (TypeError, ValueError):
        return ''
    return f'{d.strftime("%B")} {d.day}, {d.year}'


def _safe_url(u):
    return u if isinstance(u, str) and u.startswith('https://') else ''


def panel(code):
    ed = _edition(code)
    if not ed:
        return ''
    name, rel = ed
    path = os.path.join(ROOT, rel)
    if not os.path.exists(path):
        return ''
    rows = [r for r in json.load(open(path, encoding='utf-8')) if r.get('name')]
    if not rows:
        return ''
    rows.sort(key=lambda r: r['name'].lower())
    e = H.escape
    items = []
    for r in rows:
        c = r.get('public_contact') or {}
        v = r.get('verification') or {}
        bits = [f'<strong>{e(r["name"])}</strong>']
        if r.get('organization') and r['organization'] != r['name']:
            bits.append(e(r['organization']))
        line = ' · '.join(bits)
        if r.get('description'):
            line += f'. {e(r["description"].rstrip("."))}.'
        links = []
        if c.get('phone'):
            digits = re.sub(r'[^0-9+]', '', c['phone'])
            links.append(f'<a href="tel:{e(digits)}">{e(c["phone"])}</a>')
        u = _safe_url(r.get('official_url'))
        if u:
            links.append(f'<a href="{e(u)}" rel="noopener noreferrer">Website</a>')
        if links:
            line += ' ' + ' · '.join(links)
        reviewed = _date(v.get('last_reviewed_on'))
        status = LABELS.get(v.get('record_status'), 'Needs confirmation')
        if reviewed:
            line += f' <span class="small">({status}, {reviewed})</span>'
        items.append(f'<li>{line}</li>')
    return (OPEN + f'<details class="static-list" style="max-width:1100px;margin:18px auto;padding:0 16px">'
            f'<summary>See every {e(name)} resource as a plain list ({len(rows)})</summary>'
            f'<ul style="padding-left:1.2em;line-height:1.5">{"".join(items)}</ul></details>' + CLOSE)


def add(name, html):
    if not isinstance(html, str) or ANCHOR not in html:
        return html
    if name == 'index.html':
        code = 'oh'
    else:
        m = re.fullmatch(r'([a-z]{2})\.html', name)
        if not m:
            return html
        code = m.group(1)
    snippet = panel(code)
    if not snippet:
        return html
    html = _OLD.sub('', html)
    return html.replace(ANCHOR, ANCHOR + snippet, 1)
