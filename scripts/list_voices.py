"""List ElevenLabs voices that could read a site aloud, to pick one by ear.

Prints the account's credits left, then voices from the shared Voice Library that match each search in SEARCHES
(name, ids, accent, use case, how much they are used, and the preview clip). Reading the library costs no credits.
Run by .github/workflows/elevenlabs-voices.yml with ELEVENLABS_API_KEY; VOICE_SEARCH adds one more search
(a query string such as "accent=african-american&gender=female").
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

API = 'https://api.elevenlabs.io/v1'
SEARCHES = [
    'accent=african-american&language=en&sort=usage_character_count_1y&page_size=30',
    'accent=african-american&language=en&use_cases=narrative_story&sort=usage_character_count_1y&page_size=20',
    'accent=african-american&language=en&use_cases=informative_educational&sort=usage_character_count_1y&page_size=20',
    'search=african%20american%20narrator&language=en&sort=usage_character_count_1y&page_size=20',
    'search=angelou&page_size=10',
    'category=famous&page_size=30',
]


def get(path):
    req = urllib.request.Request(API + path, headers={'xi-api-key': os.environ['ELEVENLABS_API_KEY'].strip(), 'accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def main():
    try:
        sub = get('/user/subscription')
        left = sub.get('character_limit', 0) - sub.get('character_count', 0)
        print(f"Plan {sub.get('tier')}: {left} credits left of {sub.get('character_limit')}; resets "
              + time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(sub.get('next_character_count_reset_unix') or 0)))
        print(f"Voice slots: {sub.get('voice_slots_used', '?')} of {sub.get('voice_limit', '?')}")
    except Exception as e:  # the list below still helps
        print('Subscription read failed:', e)
    seen = set()
    extra = os.environ.get('VOICE_SEARCH', '').strip()
    for q in SEARCHES + ([extra] if extra else []):
        print(f'\n## {q}')
        try:
            data = get('/shared-voices?' + q)
        except Exception as e:
            print('  failed:', e)
            continue
        for v in data.get('voices', []):
            key = v.get('voice_id')
            mark = ' (listed above)' if key in seen else ''
            seen.add(key)
            desc = ' '.join((v.get('description') or '').split())[:220]
            print(f"- {v.get('name')} | voice {key} | owner {v.get('public_owner_id')} | {v.get('gender')}, {v.get('age')}, "
                  f"{v.get('accent')} | {v.get('use_case')} / {v.get('descriptive')} | category {v.get('category')} | "
                  f"1y chars {v.get('usage_character_count_1y')} | cloned {v.get('cloned_by_count')} | "
                  f"free users {v.get('free_users_allowed')} | rate {v.get('rate')} | notice {v.get('notice_period')}{mark}")
            if not mark:
                print(f'    {desc}')
                print(f"    preview {v.get('preview_url')}")
    try:
        mine = get('/voices').get('voices', [])
        print('\n## In the account now')
        for v in mine:
            print(f"- {v.get('name')} | {v.get('voice_id')} | {v.get('category')} | {(v.get('labels') or {})}")
    except Exception as e:
        print('Account voices read failed:', e)
    return 0


if __name__ == '__main__':
    sys.exit(main())
