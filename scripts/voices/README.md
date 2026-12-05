# Site voices

Natural ElevenLabs voices for the talking features on Travis's sites, in place of the browser's robotic voice.

- `make.py` makes one MP3 per spoken line under `assets/voice/<job>/`, served from
  `https://guide.vethomeguard.org/assets/voice/<job>/`, with a `manifest.json` the pages read. A line is voiced again only
  when its text, voice or model changes, and a run stops before the plan runs out of characters (2,000 kept in reserve).
- `.github/workflows/voices.yml` (Site voices) runs it with the repository secret `ELEVENLABS_API_KEY` when the voiced
  text changes, weekly, or by hand, and commits the clips to main.
- `.github/workflows/voices-check.yml` (Check the ElevenLabs key) reports the plan's characters used and left and the
  account's voices. It spends nothing. Change `check-trigger.txt` on main to run it.

Jobs:

| Job | Feature | Voice |
|---|---|---|
| `bingo` | Find Bingo Live caller, findbingo.org/play/ (`templates/findbingo/live.js`): every ball, every ball with its nickname, and the caller's other lines | Bill (ElevenLabs premade), slightly slow |

Pages fall back to the browser's voice for any line without a clip, so a run cut short by the plan only leaves those
lines on the old voice.
