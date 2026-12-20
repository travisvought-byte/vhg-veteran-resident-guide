#!/usr/bin/env python3
"""Scratch reader (claude/bingo-listings-* branch only, never main): reads the Michigan and Wisconsin
official bingo lookups in a headless browser and saves what each page returns, unchanged, for the importers.

    python3 read_midwest.py michigan OUTDIR
    python3 read_midwest.py wisconsin OUTDIR

A page that fails, refuses the request or shows a human check is logged and skipped, never worked around.
"""
import json, pathlib, re, sys, time
from playwright.sync_api import sync_playwright

MI = 'https://www.michigan.gov/cg/panel-links-and-change-forms/links/find-a-weekly-bingo'
WI = 'https://charitable.wi.gov/bingooccasion/search'
CHECK = re.compile(r'verify you are human|captcha|access denied|are you a robot', re.I)


def log(out, msg):
    print(msg, flush=True)
    with open(out / 'LOG.txt', 'a') as f:
        f.write(msg + '\n')


def michigan(out):
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(channel='chrome', args=['--no-sandbox'])
        page = b.new_page()
        page.goto(MI, timeout=90000, wait_until='networkidle')
        if CHECK.search(page.content()):
            log(out, 'MI: human check or block page; stopped')
            return
        sel = page.get_by_label('Look Up Bingo Games by County')
        counties = [o for o in sel.locator('option').all_inner_texts() if o.strip() and not o.startswith('Search by')]
        log(out, f'MI: {len(counties)} counties in the lookup')
        result = {'read_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'url': MI, 'counties': {}}
        for county in counties:
            got = None
            for attempt in range(4):
                caught = []

                def keep(resp):
                    if 'api-proxy' in resp.url.lower() or 'findabingo' in resp.url.lower():
                        try:
                            caught.append({'url': resp.url, 'status': resp.status,
                                           'request': resp.request.post_data, 'body': resp.text()})
                        except Exception as e:  # noqa: BLE001
                            caught.append({'url': resp.url, 'status': resp.status, 'error': str(e)})
                page.on('response', keep)
                try:
                    sel.select_option(label=county)
                    page.get_by_role('button', name='Select County').click()
                    for _ in range(60):
                        page.wait_for_timeout(500)
                        if caught:
                            break
                    page.wait_for_timeout(1500)
                except Exception as e:  # noqa: BLE001
                    log(out, f'MI {county}: error {e}')
                page.remove_listener('response', keep)
                ok = [c for c in caught if c.get('status') == 200 and 'Unable to process' not in (c.get('body') or '')]
                if ok:
                    got = {'responses': caught, 'page_text': page.locator('main').inner_text()}
                    break
                log(out, f'MI {county}: attempt {attempt + 1} failed ({[c.get("status") for c in caught]})')
                page.wait_for_timeout(15000 * (attempt + 1))
            result['counties'][county] = got
            log(out, f'MI {county}: {"ok" if got else "FAILED"}')
            page.wait_for_timeout(2500)
        (out / 'michigan.json').write_text(json.dumps(result, indent=1))
        b.close()


def wisconsin(out, terms=('a', 'e', 'i', 'o', 'u', 'y', 'VFW', '#', '1', '2', '3', '4', '5', '6', '7', '8', '9', '0')):
    out.mkdir(parents=True, exist_ok=True)
    rows_js = """() => [...document.querySelectorAll('table tbody tr')].map(tr => [...tr.querySelectorAll('td')].map(td => td.innerText.trim())).filter(r => r.length === 7)"""
    allrows = []
    counts = {}
    with sync_playwright() as p:
        b = p.chromium.launch(channel='chrome', args=['--no-sandbox'])
        page = b.new_page()
        for term in terms:
            page.goto(WI, timeout=90000, wait_until='networkidle')
            if CHECK.search(page.content()):
                log(out, 'WI: human check or block page; stopped')
                break
            page.get_by_label('Organization').fill(term)
            page.get_by_role('button', name='Search').click()
            page.wait_for_load_state('networkidle')
            info = page.locator('.k-pager-info').inner_text() if page.locator('.k-pager-info').count() else ''
            m = re.search(r'of (\d+) items', info)
            total = int(m.group(1)) if m else 0
            got = []
            pg = 1
            prev = None
            while True:
                page.goto(f'{WI}?ActiveBingoOccasionGrid-page={pg}&ActiveBingoOccasionGrid-size=200', timeout=90000,
                          wait_until='networkidle')
                rows = page.evaluate(rows_js)
                if not rows or (got and rows[0] == prev):
                    break
                prev = rows[0]
                got += rows
                if len(got) >= total:
                    break
                pg += 1
                if pg > 200:
                    break
            counts[term] = {'site_total': total, 'read': len(got)}
            log(out, f'WI "{term}": site says {total}, read {len(got)} ({info!r})')
            allrows += got
            page.wait_for_timeout(1500)
        b.close()
    seen, uniq = set(), []
    for r in allrows:
        k = tuple(r)
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    with open(out / 'wi-occasions.csv', 'w') as f:
        import csv
        w = csv.writer(f)
        w.writerow(['organization', 'location', 'address', 'city', 'zip', 'date', 'time'])
        w.writerows(uniq)
    (out / 'wi-counts.json').write_text(json.dumps({'read_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                                                    'terms': counts, 'unique_rows': len(uniq)}, indent=1))
    log(out, f'WI: {len(uniq)} unique occasions')


if __name__ == '__main__':
    {'michigan': michigan, 'wisconsin': wisconsin}[sys.argv[1]](pathlib.Path(sys.argv[2]))
