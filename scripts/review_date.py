"""Write each state page's review date into the page itself (owner direction, November 30, 2026).

The footer line "Most recent review of <state> veterans office contacts: <date>." used to be filled in only by
assets/guide.js after the page loaded, so search engines, AI assistants and anyone without scripts saw an empty
span. This fills the same span at build time from the same records (the newest reviewed_on in the state's
veterans office list), with the same wording, so the script's later rewrite changes nothing a visitor can see.

a11y_finish.finish_named() calls add() for every generated page.
"""
import datetime
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMPTY = '<span id="edition-updated"></span>'
_FILLED = re.compile(r'<span id="edition-updated">[^<]*</span>')
_cache = {}


def _edition(code):
    path = os.path.join(ROOT, 'assets', 'editions', f'{code}.js')
    if not os.path.exists(path):
        return None
    text = open(path, encoding='utf-8').read()
    name = re.search(r'\bname:"([^"]+)"', text)
    offices = re.search(r'"offices":\s*"([^"]+)"', text)
    if not (name and offices):
        return None
    return name.group(1), offices.group(1)


def sentence(code):
    """The footer sentence for one state, or '' when its records carry no review date."""
    if code in _cache:
        return _cache[code]
    out = ''
    ed = _edition(code)
    if ed:
        name, rel = ed
        path = os.path.join(ROOT, rel)
        if os.path.exists(path):
            rows = json.load(open(path, encoding='utf-8'))
            dates = sorted(r.get('reviewed_on') for r in rows
                           if re.fullmatch(r'\d{4}-\d{2}-\d{2}', r.get('reviewed_on') or ''))
            if dates:
                d = datetime.date.fromisoformat(dates[-1])
                out = (f'Most recent review of {name} veterans office contacts: '
                       f'{d.strftime("%B")} {d.day}, {d.year}.')
    _cache[code] = out
    return out


def add(name, html):
    if not isinstance(html, str) or 'id="edition-updated"' not in html:
        return html
    if name == 'index.html':
        code = 'oh'
    else:
        m = re.fullmatch(r'([a-z]{2})\.html', name)
        if not m:
            return html
        code = m.group(1)
    text = sentence(code)
    if not text:
        return html
    return _FILLED.sub(f'<span id="edition-updated">{text}</span>', html, count=1)
