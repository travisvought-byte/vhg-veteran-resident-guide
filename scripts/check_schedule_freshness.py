#!/usr/bin/env python3
"""Report bingo schedules that have expired, are about to, or have not been rechecked recently.

Usage: python3 scripts/check_schedule_freshness.py [--today YYYY-MM-DD] [--stale-days 30] [--soon-days 14]

Prints a Markdown report. It never changes data. The page already hides expired schedules at display time;
this report tells the maintainer which listings need a fresh look so the directory does not quietly decay.

It also lists the guide's veteran programs and events (data/opportunities/*.json) whose own date has passed while
they are still marked open, rolling or paused, so a past event or a closed round never sits on a page as current.
docs/OPPORTUNITIES.md ("When a date passes") says how to mark each kind.
"""
import argparse, json
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT / 'scripts'))
from hidden_listings import matcher  # noqa: E402
HIDDEN = matcher(ROOT)  # hidden listings need no recheck

def load():
    seen, out = set(), []
    for name in ('ohio-bingo-authorized.json', 'ohio-bingo.json', 'ohio-community-centers.json'):
        for r in json.loads((ROOT / 'data/public' / name).read_text()):
            if r['id'] not in seen and not HIDDEN(r):
                seen.add(r['id'])
                out.append(r)
    return out

def load_opportunities():
    """Every veteran program and event in data/opportunities/, each with its file's state (or US)."""
    out = []
    for path in sorted((ROOT / 'data/opportunities').glob('*.json')):
        data = json.loads(path.read_text())
        out.extend({**r, 'state': r.get('state') or data.get('state') or 'US'} for r in data['listings'])
    return out

def past_date_opportunities(listings, today):
    """Listings not marked closed whose own deadline_date is before today, oldest first."""
    return sorted(((r, r['deadline_date']) for r in listings
                   if r.get('status') != 'closed' and r.get('deadline_date') and r['deadline_date'] < today.isoformat()),
                  key=lambda x: (x[1], x[0]['id']))

def last_date(r):
    """Last date a published schedule runs through, or None for open-ended weekly schedules."""
    ends = []
    if r.get('schedule_valid_until'):
        ends.append(r['schedule_valid_until'])
    if r.get('session_dates') and not r.get('session_days') and not r.get('session_monthly'):
        ends.append(max(r['session_dates']))
    return min(ends) if ends else None

def rechecked_after_end(r, today):
    """An ended schedule that someone rechecked on or after its last date and found nothing newer.

    `ended_rechecked_on` records that recheck. The listing keeps its past schedule (the page hides it),
    so it no longer needs action; it drops off the report until a new schedule replaces it."""
    end = last_date(r)
    return bool(end and end < today.isoformat() and r.get('ended_rechecked_on') and r['ended_rechecked_on'] >= end)

def offer_rechecked(r):
    """An ended price offer that someone rechecked on or after its last day and found no newer price.

    The same `ended_rechecked_on` date covers an offer on a schedule that keeps running (an October special at a
    weekly hall): the page already hides the old price, so the listing leaves the offers list."""
    return bool(r.get('price_valid_until') and r.get('ended_rechecked_on') and r['ended_rechecked_on'] >= r['price_valid_until'])

def classify(records, today, stale_days=30, soon_days=14):
    expired, soon, stale, offers = [], [], [], []
    for r in records:
        if not r.get('schedule') or rechecked_after_end(r, today):
            continue
        end = last_date(r)
        if end and end < today.isoformat():
            expired.append((r, end))
            continue
        if end and end <= (today + timedelta(days=soon_days)).isoformat():
            soon.append((r, end))
        age = (today - date.fromisoformat(r['reviewed_on'])).days
        if age > stale_days:
            stale.append((r, age))
    for r in records:
        if (r.get('price_valid_until') and r['price_valid_until'] < today.isoformat() and r.get('cost')
                and not rechecked_after_end(r, today) and not offer_rechecked(r)):
            offers.append((r, r['price_valid_until']))
    return expired, soon, stale, offers

def line(r, note):
    contact = r.get('phone') or r.get('official_url') or 'no public contact'
    return f"- **{r['name'][:70]}** ({r['county']}) {note}. {contact}"

def opportunity_lines(listings, today):
    past = past_date_opportunities(listings, today)
    lines = [f"## Veteran programs and events still listed after their date ({len(past)})",
             'Mark a one-off event `closed`, move a series to the next date its page lists, or mark a round whose '
             'deadline passed `paused` with no date (docs/OPPORTUNITIES.md, "When a date passes").']
    lines.extend(f"- **{r['name'][:70]}** ({r['state']}, {r['status']}) dated {d}, checked {r['checked_on']}. "
                 f"{r.get('source_url') or 'no source'}" for r, d in past) if past else lines.append('None.')
    lines.append('')
    return lines

def report(records, today, stale_days=30, soon_days=14, opportunities=None):
    expired, soon, stale, offers = classify(records, today, stale_days, soon_days)
    total = sum(1 for r in records if r.get('schedule'))
    lines = [f"Bingo schedule freshness, {today.isoformat()}", '',
             f"{total} listings have a published schedule. {len(expired)} have ended, {len(soon)} end within {soon_days} days, "
             f"{len(stale)} were last reviewed more than {stale_days} days ago.", '']
    rechecked = sum(1 for r in records if r.get('schedule') and rechecked_after_end(r, today))
    if rechecked:
        lines[-1:-1] = [f"{rechecked} more ended and were rechecked afterwards with no newer date found; they are not listed below."]
    for title, items, fmt in [
        ('Ended: the page already hides these; they need a new schedule or removal of the old text', expired, lambda e: f"ended {e}"),
        (f'Ending within {soon_days} days', soon, lambda e: f"ends {e}"),
        (f'Not reviewed in over {stale_days} days: recheck the organizer page or call', sorted(stale, key=lambda x: -x[1]), lambda e: f"last reviewed {e} days ago"),
        ('Price offers that have ended', offers, lambda e: f"offer ended {e}")]:
        lines.append(f"## {title} ({len(items)})")
        lines.extend(line(r, fmt(e)) for r, e in items) if items else lines.append('None.')
        lines.append('')
    if opportunities is not None:
        lines.extend(opportunity_lines(opportunities, today))
    return '\n'.join(lines)

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--today', default=date.today().isoformat())
    p.add_argument('--stale-days', type=int, default=30)
    p.add_argument('--soon-days', type=int, default=14)
    a = p.parse_args()
    print(report(load(), date.fromisoformat(a.today), a.stale_days, a.soon_days, load_opportunities()))
