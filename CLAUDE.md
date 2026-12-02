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
- Leave out personal names, personal emails, cell and fax numbers. Keep record dates honest: record the date a source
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
