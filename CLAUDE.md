# Veteran Resource Guide: notes for Claude

Free public guide (guide.vethomeguard.org), created and maintained by Travis Vought and shared by Veteran Home
Guardians (VHG). Static site on GitHub Pages: HTML at the root and in folders, generated from canonical JSON.
Corrections contact: travis@vethomeguard.org.

## How data gets published

- Edit the canonical source, never a generated projection. Ohio: `prototype-data.json` (programs) and
  `data/public/ohio-county-veterans-offices.json`. Pennsylvania: see `docs/MAINTENANCE.md`. Other states:
  `data/source/states/<code>.json`, then `python3 scripts/make_county_state.py <code>` (it writes that state's
  `data/public/` files and `states/<code>/`). Programs and grants: `data/opportunities/*.json`.
- Then run `python3 scripts/build_public.py` (it rebuilds the embedded data, state pages, opportunities, world pages).
- `python3 scripts/build_public.py --check` must pass before a commit. CI (`.github/workflows/validate.yml`) runs it and
  the full test list; run the tests that touch what you changed, at least `python3 scripts/validate_public.py` and
  `node tests/feedback.cjs`.
- Details: `docs/MAINTENANCE.md`, `docs/ADDING-A-STATE.md`, `docs/MINING.md`, `docs/OPPORTUNITIES.md`.

## Evidence rules (docs/MINING.md)

- Every listing cites an official source and its retrieval date. Evidence ladder A to E; E (social posts, aggregators,
  AI output) is never published. Search results are leads, not reviews.
- A page that fails to load, asks for a bot check or refuses the request is not a review: note it and skip it.
  Never work around a block.
- Leave out personal names, personal emails, cell and fax numbers. One exception, by the owner's decision of
  December 14, 2026 ("it's a phone book... it gives somebody to reach out to"): a county or local veterans office may
  carry `contact_first_name`, the FIRST name only of the officer its official source prints, shown as "Ask for:" beside
  the office phone. Never a surname, never from LinkedIn, news or other unofficial pages; blank when the source names
  no one. `scripts/validate_public.py` enforces one given name. Keep record dates honest: record the date a source
  was actually read, not a scheduled date.
- `uncertain` and `phone_conflict` candidates wait for a person.

## Site rules

- Plain language for veterans, families and care teams; accessible (WCAG AA contrast, labels, alt text, keyboard use).
- No advertising code on the guide (it runs Google Ad Grants); AdSense belongs on findbingo.org only
  (`tests/adsense_scope.py`).
- The guide never collects personal information, submits applications or decides eligibility.
- Partners and featured nonprofits are listed only after they have accepted, and only confirmed 501(c)(3)s.

## Working in GitHub Actions

`.github/workflows/claude.yml` answers `@claude` in issues and PR comments; `mining-review.yml` reviews each monthly
mining branch. Both bill the VHG Claude Console organization, so keep runs short: one job at a time, read only the files
the task needs, and stop when the task is done.

## Owner standards (same in all of Travis's repos)

Owner: Travis Vought (travisvought-byte). Corrections contact: travis@vethomeguard.org.

**How to work**
- Standing permission: commit straight to `main`, no branch or pull request unless Travis asks. Keep going without asking at each step.
- Run this repo's build and checks before every push. Never push a failing build.
- If you notice something broken, fix it.
- Ask first only for things that cannot be undone, spend money, change a domain or DNS, or send a message on his behalf.
- Report in one batch: what changed, what was verified, what is still open. No repeated questions about old items.
- Keep sessions cheap: read only the files the task needs, and don't re-read the whole repo.

**Data**
- Every listing cites its official source and the date it was checked. Never invent a listing, price, phone or address.
- Keep every field a source gives (address, EIN, ZIP and so on), not just what the page shows.
- Map pins go on real street addresses, never city centers.
- List partners only after they have accepted. Skip organizations that aren't registered anywhere.

**Pages**
- Accessible: WCAG AA contrast, labels, alt text, keyboard use. Use visuals and symbols to break up text, each with a text alternative.
- GoatCounter visit counter on every page. Copy the snippet from an existing page.
- Read like a normal resource guide anyone can use. No crisis or help banners at the top of the screen unless this repo's notes say so.
- Plain, mainstream tone, with real sources linked instead of "look it up".
- Call Ohio "the Heart of America", never "the Heart of It All".

**Sister guides**: link to each other wherever relevant, and route people by how they identify:
travisvought.com (hub) · vethomeguard.org · guide.vethomeguard.org (veterans) · mobilitytalk.org (disability) ·
ninas-map.com (Native people) · afromaps.org (Black communities) · yogamomtalk.com / ohiomom.org (mothers) ·
earthrules.org (life skills) · findbingo.org / ohiobingo.org · ohioweed.org / the-reefer.com (cannabis) ·
whytesla.org · grantsforreal.org · libertarianenough.org · abuseofoffice.org.
Keep VHG branding off adult material (Strip Club Etiquette). Cannabis material may carry VHG branding.
