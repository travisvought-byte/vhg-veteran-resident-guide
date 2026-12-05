"""Makes natural ElevenLabs voice clips for the talking features on Travis's sites.

The Site voices workflow (.github/workflows/voices.yml) runs this with the repository secret ELEVENLABS_API_KEY. Each job
below lists the lines it needs, and each line becomes one MP3 under assets/voice/<job>/, served from
https://guide.vethomeguard.org/assets/voice/<job>/. A line is voiced again only when its text, voice or model changes
(manifest.json keeps a hash of each), so a run with nothing new spends nothing. Before voicing anything it reads how many
characters the plan has left and stops before it would go past them, keeping a reserve. Pages play these files and fall
back to the browser's own voice when a file isn't there yet.

    python3 scripts/voices/make.py            # voice what's missing or changed
    python3 scripts/voices/make.py --plan     # show what it would voice; no API calls

Settings from the environment: ELEVENLABS_API_KEY, VOICES_JOBS (job names, comma separated; default every job) and
VOICES_RESERVE (characters to leave unused; default 2000).

Jobs:
- bingo: the Find Bingo Live caller (findbingo.org/play/, templates/findbingo/live.js): every ball, "B, 12.", every
  ball with its nickname, and the caller's other lines.
"""
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets/voice'
API = 'https://api.elevenlabs.io/v1'
FORMAT = 'mp3_44100_64'


def letter(n):
    return 'BINGO'[(n - 1) // 15]


def bingo_lines():
    """Every line the Find Bingo Live caller says, keyed by the clip name live.js asks for."""
    src = (ROOT / 'templates/findbingo/live.js').read_text()
    names = {}
    m = re.search(r'const NAMES = \{(.*?)\};', src, re.S)
    if m:
        for num, q, name in re.findall(r'(\d+):\s*(["\'])(.*?)\2', m.group(1)):
            names[int(num)] = name
    lines = {}
    for n in range(1, 76):
        lines[f'n{n}'] = f'{letter(n)}, {n}.'
        if n in names:
            lines[f'n{n}-name'] = f'{letter(n)}, {n}. {names[n]}!'
    lines['bingo'] = 'Bingo!'
    lines['you-have-bingo'] = 'You have bingo!'
    lines['voice-on'] = 'The caller’s voice is on.'
    return lines


# Each job: its lines, the voice (first name on the account found from this list), the model and voice settings.
JOBS = {
    'bingo': {
        'lines': bingo_lines,
        'voices': ['Bill', 'Brian', 'Chris', 'Eric'],
        'fallback_voice': 'pqHfZKP75CvOlQylNhV4',  # Bill, an ElevenLabs premade voice
        'model': 'eleven_multilingual_v2',
        'settings': {'stability': 0.6, 'similarity_boost': 0.75, 'style': 0.15, 'speed': 0.92},
    },
}


def call(path, key, body=None, raw=False):
    req = urllib.request.Request(API + path, headers={'xi-api-key': key, 'Accept': 'application/json'})
    if body is not None:
        req.data = json.dumps(body).encode()
        req.add_header('Content-Type', 'application/json')
        if raw:
            req.add_header('Accept', 'audio/mpeg')
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = resp.read()
    return data if raw else json.loads(data)


def left_this_period(key):
    """Characters the plan has left this period, or None if the key can't read it."""
    try:
        sub = call('/user/subscription', key)
        return sub['character_limit'] - sub['character_count']
    except (urllib.error.HTTPError, KeyError, TypeError) as err:
        print(f"Couldn't read the plan's character count ({getattr(err, 'code', err)}).")
        return None


def plan_report(key):
    """One note with the plan's figures: tier, characters used and allowed, rolled-over characters and the reset date.
    Leaves out invoices and anything about payment."""
    import datetime
    out = {}
    for path in ('/user/subscription', '/user'):
        try:
            data = call(path, key)
        except (urllib.error.HTTPError, urllib.error.URLError) as err:
            out[path] = f"unreadable ({getattr(err, 'code', err)})"
            continue
        if path == '/user':
            data = dict(data.get('subscription_extras') or {}, **{'is_new_user': data.get('is_new_user')})
        for k, v in data.items():
            if 'invoice' in k or k in ('currency', 'billing_period_amount') or isinstance(v, (dict, list)):
                continue
            if any(w in k for w in ('character', 'credit', 'roll', 'tier', 'status', 'period', 'reset', 'extend')):
                out[k] = v
    reset = out.get('next_character_count_reset_unix')
    if isinstance(reset, (int, float)):
        out['next_reset'] = datetime.datetime.fromtimestamp(reset, datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    print('::notice title=ElevenLabs plan::' + json.dumps(out, sort_keys=True))


def pick_voice(key, job, manifest, cache):
    """The voice already used for this job, else the first of the job's voices on the account, else its fallback."""
    if manifest.get('voice_id'):
        return manifest['voice_id'], manifest.get('voice') or 'the earlier voice'
    if 'voices' not in cache:
        try:
            cache['voices'] = call('/voices', key).get('voices', [])
        except urllib.error.HTTPError as err:
            print(f"Couldn't list voices ({err.code}).")
            cache['voices'] = []
    for name in job['voices']:
        for v in cache['voices']:
            if v.get('name', '').split(' ')[0] == name:
                return v['voice_id'], name
    return job['fallback_voice'], job['voices'][0]


def main():
    plan_only = '--plan' in sys.argv
    key = os.environ.get('ELEVENLABS_API_KEY', '').strip()
    if not key and not plan_only:
        print('::notice title=ElevenLabs::No ELEVENLABS_API_KEY secret is set, so nothing was voiced.')
        return
    wanted = [j.strip() for j in (os.environ.get('VOICES_JOBS') or '').split(',') if j.strip()] or list(JOBS)
    reserve = int(os.environ.get('VOICES_RESERVE') or 2000)
    if not plan_only:
        plan_report(key)
    left = None if plan_only else left_this_period(key)
    if left is not None:
        print(f'The plan has {left:,} characters left this period; keeping {reserve:,} in reserve.')
    cache = {}
    spent = 0
    for name in wanted:
        job = JOBS[name]
        folder = OUT / name
        man_path = folder / 'manifest.json'
        manifest = json.loads(man_path.read_text()) if man_path.exists() else {}
        clips = manifest.setdefault('clips', {})
        if plan_only:
            voice_id, voice = manifest.get('voice_id', 'VOICE'), manifest.get('voice', 'planned')
        else:
            voice_id, voice = pick_voice(key, job, manifest, cache)
        lines = job['lines']()
        todo = []
        for cid, text in lines.items():
            h = hashlib.sha256(f"{voice_id}|{job['model']}|{json.dumps(job['settings'], sort_keys=True)}|{text}".encode()).hexdigest()[:16]
            if clips.get(cid, {}).get('hash') == h and (folder / f'{cid}.mp3').exists():
                continue
            todo.append((cid, text, h))
        need = sum(len(t) for _, t, _ in todo)
        print(f'{name}: {len(lines)} lines, {len(todo)} to voice, {need:,} characters.')
        if plan_only or not todo:
            continue
        folder.mkdir(parents=True, exist_ok=True)
        manifest.update({'voice': voice, 'voice_id': voice_id, 'model': job['model'], 'format': FORMAT})
        for cid, text, h in todo:
            if left is not None and spent + len(text) > left - reserve:
                print(f'Stopped: the next line would go past the plan\'s characters ({spent:,} used this run).')
                break
            body = {'text': text, 'model_id': job['model'], 'voice_settings': job['settings']}
            try:
                audio = call(f'/text-to-speech/{voice_id}?output_format={FORMAT}', key, body, raw=True)
            except urllib.error.HTTPError as err:
                print(f'{name}/{cid}: ElevenLabs said {err.code}: {err.read().decode(errors="ignore")[:200]}')
                break
            (folder / f'{cid}.mp3').write_bytes(audio)
            clips[cid] = {'hash': h, 'chars': len(text)}
            spent += len(text)
        for cid in [c for c in clips if c not in lines]:
            clips.pop(cid)
            (folder / f'{cid}.mp3').unlink(missing_ok=True)
        manifest['clips'] = dict(sorted(clips.items()))
        man_path.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + '\n')
    if not plan_only:
        print(f'Characters used this run: {spent:,}.')
        after = left_this_period(key) if spent else left
        if after is not None:
            print(f'::notice title=ElevenLabs characters::used {spent:,} this run; {after:,} left this period')


if __name__ == '__main__':
    main()
