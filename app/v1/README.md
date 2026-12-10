# Veteran Resource Guide app feed (guide-feed, version 1)

Built by `scripts/app_feed.py` on every `python3 scripts/build_public.py` run. Do not edit these files by hand.

The free Veteran Resource Guide phone app (the shared guide-app template) downloads them so a state's listings work
without a signal. Every guide in the family publishes the same format at its own `/app/v1/`.

- `manifest.json`: the guide, its groups and categories, and one entry per region with its file, listing count, size,
  SHA-1, a box around its points and the newest check date. `edition` changes whenever any region file changes.
- `regions/<code>.json`: every listing in one region (`oh`, the other states, D.C. and the territories, `us` for help
  open in every state, `world` for veterans outside the U.S.).

Each listing has `id`, `name`, `category`, `categories`, `group`, `region`, `place`, `summary`, `who`, `how_to_start`,
`notes` (short things to know: hours, limits, source status), `phone`, `email`, `web`, `address` (street address or
null), `points`, `source` (`url` and `checked` date), `page` (the listing on guide.vethomeguard.org) and `more` (every
other field the canonical record has). VA locations sit at VA's published latitude and longitude (`precision:
"address"`); offices, programs and grants for named counties sit at the middle of each county (`precision: "county"`),
which the app labels as approximate.
