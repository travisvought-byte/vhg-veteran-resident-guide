"""Each state research sheet regenerates its published county veterans offices exactly.

A county fixed by hand in data/public/ but not in data/source/states/<code>.json would be erased the next time
scripts/make_county_state.py runs. This test fails when the two disagree, so every fix lands in the sheet.
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('make_county_state', ROOT / 'scripts' / 'make_county_state.py')
mcs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mcs)


def clean(record):
    return {k: v for k, v in record.items() if v is not None}


problems = []
for path in sorted((ROOT / 'data' / 'source' / 'states').glob('*.json')):
    sheet = json.loads(path.read_text(encoding='utf-8'))
    published = json.loads((ROOT / 'data' / 'public' / f"{sheet['slug']}-county-veterans-offices.json").read_text(encoding='utf-8'))
    built = mcs.build_offices(sheet)
    if [o['county'] for o in built] != [o['county'] for o in published]:
        problems.append(f"{sheet['code']}: county order or list differs between the sheet and the published file")
        continue
    for b, p in zip(built, published):
        if clean(b) != clean(p):
            problems.append(f"{sheet['code']} {p['county']}: published record differs from the sheet")

if problems:
    sys.exit('Sheets and published offices disagree (edit the sheet, then rerun make_county_state.py):\n  ' + '\n  '.join(problems))
print('Every research sheet regenerates its published county offices.')
