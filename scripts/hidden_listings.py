"""One switch for listings the owner has chosen not to show (data/hidden-listings.json).

The records stay in the data with every field. Every builder that turns bingo or venue data into pages, maps,
games, lists or downloads drops them through drop_hidden(), so removing an entry from the JSON file brings the
listing back on the next build. Match is by record id, or by Ohio license number plus state.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE = 'data/hidden-listings.json'


def _entries(root=ROOT):
    path = Path(root) / FILE
    if not path.is_file():
        return []
    return [e for e in json.loads(path.read_text())['hidden'] if e.get('hidden', True)]


def matcher(root=ROOT):
    entries = _entries(root)
    ids = {i for e in entries for i in e.get('ids', [])}
    licenses = {(e.get('state') or 'OH', e['license_number']) for e in entries if e.get('license_number')}

    def is_hidden(r):
        if r.get('id') in ids:
            return True
        lic = r.get('license_number')
        state = r.get('state') or 'OH'
        return bool(lic) and (state, lic) in licenses
    return is_hidden


def drop_hidden(records, root=ROOT):
    is_hidden = matcher(root)
    return [r for r in records if not is_hidden(r)]
