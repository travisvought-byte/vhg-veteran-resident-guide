"""Weekly start times for the Ohio finder's "Add to my calendar" buttons (December 19, 2026).

Ohio game times are written as sentences ("Thursday: doors 4 p.m.; early bird 6:30 p.m.; regular games 7 p.m."), not
as fields. A calendar entry repeats every week, so a card gets one only when the record leaves no doubt:

- the game is weekly (session_days), with no monthly pattern, listed dates, skipped dates, one-off changes or end date;
- the times come from the organizer or the state's own list (no schedule_source: older or secondhand listings are left out);
- the wording has no hedge ("not every", "about", "call for", "varies", "holiday", "also listed" and so on);
- every game day has exactly one first-game time: doors, kitchen, lunch and sales times are not game times.

Anything else gets no calendar button. The start is the first game (early birds count); the end is given only when the
schedule gives a single time range for that day's games.
"""
import re

DAYS = ('Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday')
HEDGES = re.compile(r'not every|about|approx|call for|call to|times not|not posted|varies|vary|other weekday|some listings|also listed|'
                    r'holiday|except|no bingo|closed|through|until|reopen|confirm|ask |may |sometimes|usually|season|summer|winter|'
                    r'tbd|tba|\?', re.I)
NOT_GAMES = re.compile(r'door|kitchen|lunch|dinner|breakfast|meal|food|concession|packet|sales|sold|instant|pull|open\b|opens|cafe|café', re.I)
TIME = re.compile(r'(noon|(\d{1,2})(?::(\d{2}))?\s*(a\.m\.|p\.m\.|am|pm)?(?:\s*(?:[–-]|to)\s*(noon|(\d{1,2})(?::(\d{2}))?\s*(a\.m\.|p\.m\.|am|pm)))?)',
                  re.I)


def _minutes(hour, minute, ampm):
    hour = int(hour) % 12 + (12 if ampm.lower().startswith('p') else 0)
    return hour * 60 + int(minute or 0)


def _times(clause):
    """(start, end) pairs in minutes for each time in a clause; end is None without a range."""
    found = []
    for m in TIME.finditer(clause):
        whole = m.group(1)
        if whole.lower() == 'noon':
            found.append((720, None))
            continue
        end_ampm = m.group(8)
        ampm = m.group(4) or end_ampm
        if not ampm:
            continue  # a bare number ("20 games") is not a time
        if m.group(5):
            end = 720 if m.group(5).lower() == 'noon' else _minutes(m.group(6), m.group(7), end_ampm)
            start = _minutes(m.group(2), m.group(3), ampm)
            if not m.group(4) and start > end:  # "11–1 p.m.": the start is morning
                start = _minutes(m.group(2), m.group(3), 'am')
            found.append((start, end))
        else:
            found.append((_minutes(m.group(2), m.group(3), ampm), None))
    return found


def _first_game(text):
    """The first game's start (and stated end) in one day's wording, or None when it is not clear."""
    text = re.sub(r'\([^)]*\)', ' ', text)
    games = []
    for clause in re.split(r'[;,]|\.\s', text):
        if NOT_GAMES.search(clause):
            continue
        games += _times(clause)
    if not games:
        return None
    start = min(s for s, _ in games)
    # A closing time only when the day has one game time and it is a range ("bingo 7–10 p.m."): with more than one
    # (early birds, then regular games) a range belongs to one part of the evening, not to the whole session.
    end = games[0][1] if len(games) == 1 and games[0][1] and games[0][1] > start else None
    return start, end


def _clock(minutes):
    return f'{minutes // 60:02d}:{minutes % 60:02d}'


def weekly_starts(r):
    """[{'day': 0-6, 'start': 'HH:MM', 'end': 'HH:MM' or ''}] for a record that qualifies, else []."""
    text = r.get('schedule') or ''
    days = r.get('session_days') or []
    if (not text or not days or r.get('session_dates') or r.get('session_monthly') or r.get('session_excluded_dates')
            or r.get('session_exceptions') or r.get('schedule_valid_until') or r.get('schedule_source') or r.get('enforcement')
            or HEDGES.search(text)):
        return []
    # The days the wording names must be the record's game days, no more and no fewer.
    named = {i for i, d in enumerate(DAYS) if re.search(r'\b' + d + r's?\b', text)}
    if named != set(days):
        return []
    # "Tuesday: ...; Sunday: ..." gives each day its own times.
    parts = re.split(r'\b(' + '|'.join(DAYS) + r')s?:', text)
    if len(parts) > 3:
        per_day = {}
        for name, body in zip(parts[1::2], parts[2::2]):
            per_day.setdefault(DAYS.index(name), []).append(body)
        if parts[0].strip() or set(per_day) != set(days) or any(len(v) > 1 for v in per_day.values()):
            return []
        out = []
        for day in sorted(days):
            game = _first_game(per_day[day][0])
            if not game:
                return []
            out.append({'day': day, 'start': _clock(game[0]), 'end': _clock(game[1]) if game[1] else ''})
        return out
    game = _first_game(text)
    if not game:
        return []
    # More than one day sharing one sentence: only when the sentence gives a single game time.
    if len(days) > 1:
        stripped = re.sub(r'\([^)]*\)', ' ', text)
        starts = {s for clause in re.split(r'[;,]|\.\s', stripped) if not NOT_GAMES.search(clause) for s, _ in _times(clause)}
        if len(starts) != 1:
            return []
    return [{'day': d, 'start': _clock(game[0]), 'end': _clock(game[1]) if game[1] else ''} for d in sorted(days)]


def add_calendar(records):
    for r in records:
        starts = weekly_starts(r)
        if starts:
            r['calendar'] = starts
    return records
