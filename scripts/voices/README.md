# Site voices

Natural ElevenLabs voices for the talking features on Travis's sites, in place of the browser's robotic voice.

- `make.py` makes one MP3 per spoken line under `assets/voice/<job>/`, served from
  `https://guide.vethomeguard.org/assets/voice/<job>/`, with a `manifest.json` the pages read. A line is voiced again only
  when its text, voice or model changes, and a run stops before the plan runs out of characters (2,000 kept in reserve).
- `.github/workflows/voices.yml` (Site voices) runs it with the repository secret `ELEVENLABS_API_KEY` when the voiced
  text changes, weekly, or by hand, and commits the clips to main.
- Each run leaves a note with the characters it used and how many the plan has left this period.

Jobs:

| Job | Feature | Voice |
|---|---|---|
| `bingo` | Find Bingo Live caller, findbingo.org/play/ (`templates/findbingo/live.js`): every ball, every ball with its nickname, and the caller's other lines | Bill (ElevenLabs premade), slightly slow |

Pages fall back to the browser's voice for any line without a clip, so a run cut short by the plan only leaves those
lines on the old voice.

## Earth Rules

`.github/workflows/narrate-earth-rules.yml` (Narrate Earth Rules) voices earthrules.org's Read aloud with the same key,
so the key stays in this repository. It runs Earth Rules' own `_build/narrate.py` on a fresh copy of that site, on
Turbo v2.5 (half a credit a character) with the Brian voice, and keeps the clips on this repository's
`voices/earth-rules` branch as one commit that each run replaces. Nothing on that branch is published on this site.
Earth Rules' Copy voice clips workflow checks the branch every hour and brings new clips into its `assets/audio`.
It shares the `site-voices` queue with Site voices, runs daily and when the workflow file changes, voices only new or
changed sections, and stops 5,000 credits short of the plan's limit.

## SCE training

`.github/workflows/narrate-sce.yml` (Narrate SCE training) voices the SCE site's dancer training
(`travisvought-byte/stripclubettiquette`) with the same key, kept here. It runs that site's own `_build/narrate.py`
on a fresh copy, on Turbo v2.5 with one warm premade voice, and keeps the recordings on this repository's `voices/sce`
branch as one commit that each run replaces. Nothing on that branch is published or linked on this site. The SCE
site's Copy training narration workflow checks the branch every hour and copies the MP3s and manifest in.
Earth Rules comes first: each run counts what Earth Rules still has to voice and keeps that many credits back (half a
credit a character) on top of a 5,000-credit reserve. It runs daily at 13:07 UTC, after Narrate Earth Rules, and
shares the `site-voices` queue.
