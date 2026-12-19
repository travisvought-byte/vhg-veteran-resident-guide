import importlib.util, sys
from datetime import date
from pathlib import Path
root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('fresh', root / 'scripts/check_schedule_freshness.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
today = date(2026, 10, 29)
base = dict(county='Marion', phone='740-000-0000', reviewed_on='2026-10-20')
records = [
 dict(id='weekly', name='Weekly Hall', schedule='Tuesday 7 p.m.', session_days=[2], **base),
 dict(id='ended', name='Ended Event', schedule='Oct 18', session_dates=['2026-10-18'], **base),
 dict(id='soon', name='Soon Event', schedule='Nov 5', session_dates=['2026-11-05'], **base),
 dict(id='valid', name='Valid Until Past', schedule='Fall', session_days=[3], schedule_valid_until='2026-10-01', **base),
 dict(id='stale', name='Stale Hall', schedule='Friday', session_days=[5], **{**base, 'reviewed_on': '2026-08-01'}),
 dict(id='monthly', name='Monthly', schedule='First Thursday', session_monthly=[{'weekday': 4, 'weeks': [1]}], **base),
 dict(id='none', name='No Schedule', schedule=None, **base),
 dict(id='offer', name='Old Offer', schedule='Mon', session_days=[1], cost='$20', price_valid_until='2026-10-10', **base),
 dict(id='rechecked', name='Past Event Rechecked', schedule='Oct 10', session_dates=['2026-10-10'], cost='$20', price_valid_until='2026-10-10', ended_rechecked_on='2026-10-20', **base),
 dict(id='recheck-before-end', name='Rechecked Early', schedule='Oct 12', session_dates=['2026-10-12'], ended_rechecked_on='2026-10-01', **base),
 dict(id='offer-rechecked', name='Weekly Hall Old Special', schedule='Thu', session_days=[4], cost='$15', price_valid_until='2026-10-10', ended_rechecked_on='2026-10-12', **base),
 dict(id='offer-recheck-early', name='Weekly Hall Early Check', schedule='Sat', session_days=[6], cost='$15', price_valid_until='2026-10-10', ended_rechecked_on='2026-10-05', **base),
]
expired, soon, stale, offers = m.classify(records, today)
assert {r['id'] for r, _ in expired} == {'ended', 'valid', 'recheck-before-end'}, expired
# A past schedule rechecked after it ended (no newer date found) leaves the report, offer included.
assert 'rechecked' not in {r['id'] for r, _ in expired + offers}
assert {r['id'] for r, _ in soon} == {'soon'}
assert {r['id'] for r, _ in stale} == {'stale'}
# An ended offer on a schedule that keeps running leaves the list once it is rechecked on or after its last day.
assert {r['id'] for r, _ in offers} == {'offer', 'offer-recheck-early'}, offers
# Open-ended weekly and monthly schedules are never "ended", and a record with no schedule is ignored.
assert 'weekly' not in {r['id'] for r, _ in expired + soon} and 'monthly' not in {r['id'] for r, _ in expired + soon}
text = m.report(records, today)
assert '11 listings have a published schedule. 3 have ended, 1 end within 14 days, 1 were last reviewed more than 30 days ago.' in text, text
assert '1 more ended and were rechecked afterwards with no newer date found' in text
assert '**Stale Hall** (Marion) last reviewed 89 days ago. 740-000-0000' in text
# Veteran programs and events (data/opportunities/): anything not closed whose own date has passed is listed.
opps = [
 dict(id='oh-past-event', name='Past Event', state='OH', status='open', deadline_date='2026-10-28', checked_on='2026-10-20', source_url='https://example.org/a'),
 dict(id='oh-today', name='Today Event', state='OH', status='open', deadline_date='2026-10-29', checked_on='2026-10-20', source_url='https://example.org/b'),
 dict(id='oh-rolling-past', name='Rolling Past', state='OH', status='rolling', deadline_date='2026-09-30', checked_on='2026-09-01', source_url='https://example.org/c'),
 dict(id='oh-closed', name='Closed Event', state='OH', status='closed', deadline_date='2026-10-01', checked_on='2026-09-01', source_url='https://example.org/d'),
 dict(id='us-paused', name='Between Rounds', state='US', status='paused', deadline_date=None, checked_on='2026-09-01', source_url='https://example.org/e'),
]
assert [r['id'] for r, _ in m.past_date_opportunities(opps, today)] == ['oh-rolling-past', 'oh-past-event']
text = m.report(records, today, opportunities=opps)
assert '## Veteran programs and events still listed after their date (2)' in text, text
assert '- **Past Event** (OH, open) dated 2026-10-28, checked 2026-10-20. https://example.org/a' in text, text
assert 'Veteran programs' not in m.report(records, today), 'the bingo-only report is unchanged'
# The real data loads and produces a report without error.
real = m.report(m.load(), today, opportunities=m.load_opportunities())
assert real.startswith('Bingo schedule freshness, 2026-10-29') and '## Ended' in real and '## Veteran programs' in real
# December 8, 2026: every listing whose own date had passed was marked closed, paused or moved to its next listed date.
assert not m.past_date_opportunities(m.load_opportunities(), date(2026, 12, 8)), m.past_date_opportunities(m.load_opportunities(), date(2026, 12, 8))
# December 19, 2026 (owner: "take down everything that's passed"): the 15 one-day events of December 8 to 15 were
# closed and their pages removed, so nothing still listed is dated before that day.
assert not m.past_date_opportunities(m.load_opportunities(), date(2026, 12, 19)), m.past_date_opportunities(m.load_opportunities(), date(2026, 12, 19))
print('PASS: schedule freshness report classifies ended, ending soon, stale and expired offers, and veteran programs past their date.')
