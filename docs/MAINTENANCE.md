# Public guide maintenance

Established October 8, 2026. Publisher and correction contact: Travis Vought, Veteran Home Guardians, travis@vethomeguard.org. Backup reviewer: not yet assigned. This documented process is not a scheduled reminder or a claim that all contacts have been directly confirmed.

## Review priorities

1. Handle reports of wrong numbers, closed programs and misleading application instructions first. If a route is unreliable, label or remove the affected advice while investigating.
2. Recheck ramp and home modification application instructions monthly and whenever a program announces a change. Check annual funding limits at the fiscal-year boundary before adding amounts.
3. Review county, aging agency and ombudsman contacts quarterly, beginning with the four pilot counties. Ask about current intake and assistance for people who cannot travel; a working website alone does not confirm this.
4. Recheck other program records at least every six months. Clear the lower-evidence queue before expanding low-priority listings.

These intervals are the intended maintenance standard. Record completed checks, not scheduled checks, as review dates.

## Automatic checks

- **Links, monthly.** `.github/workflows/link-check.yml` runs `scripts/check_links.py` on the 5th of each month. It requests every published link and opens (or updates) one issue, "Guide links to review (automated monthly check)", when a link is broken or now lands on a different website. Each line names the link and the records that use it. Correct the record in its source file, run `python3 scripts/build_public.py`, and the next clean run closes the issue. Sites that refuse robots are only counted. A page that loads for people but fails for the robot is recorded in `data/link-checks.json` with the date someone opened it in a browser; the report leaves it out for 180 days and then lists it again for another look. The test fails if the ledger names a link no record uses.
- **Bingo schedules, weekly.** `.github/workflows/schedule-freshness.yml` keeps one issue listing schedules that have ended or have not been reviewed in 30 days.

Neither check changes data, and neither can confirm a phone number, an intake process or current availability.

## Correction handling

Accept public corrections by email or GitHub issue. Ask for program name, county, affected field, official source and date. Do not request diagnoses, resident names, financial documents or claim identifiers. Track recipient-specific outreach and personal information in VHG's private systems.

Review the source and distinguish full source review, indexed excerpt, directory entry and direct agency confirmation. A failed fetch or a matching search excerpt does not justify upgrading a record to full-source-reviewed or agency-confirmed. Preserve unresolved conflicts and older evidence. Add public confirmation details only when actually obtained.

## Publishing a data change

For Ohio, edit `prototype-data.json` for programs or `data/public/ohio-county-veterans-offices.json` for county contacts. For Pennsylvania, edit `data/public/pa-programs.json` and `data/public/pennsylvania-county-veterans-offices.json`; the combined PA dataset and pages are generated. Shared federal records remain in `prototype-data.json`, with PA inclusion controlled by `data/public/federal-resource-ids.json`. Run `python3 scripts/build_public.py`, then all README checks. This generates both embedded data and the regional JSON from the canonical files; do not hand-edit those projections. It also rebuilds the phone app's offline data in `app/v1/` (`scripts/app_feed.py`, checked by `tests/app_feed.py`). Update the public edition date only for a substantive publication update, while keeping individual record dates honest.

Review the affected route in a browser and inspect printing when print content changes. Publish and verify the live result. Update `docs/VERIFICATION-QUEUE.md` when evidence statuses change; the queue is a dated snapshot, not an automatic status service.

## ZIP code box and "Text or email these contacts" (December 19, 2026)

Every guide page has a "Type your ZIP code" box (above the map on the home page, at the head of the county section on
state pages). It opens that county's first local contacts on this page, or on the right state's page with `?county=`.
A shared link with `?zip=12345` looks itself up.

- ZIP table: `data/public/zip-county/z<first digit>.json`, from the Census Bureau's 2020 ZCTA to County Relationship
  File as reduced by Yoga Mom Talk and Mobility Talk. Rebuild it after a state page's county list changes:
  `python3 scripts/build_zip_counties.py ../mobility` (a checkout of travisvought-byte/mobility). County names are the
  state page's own; a ZIP whose county the page names differently (Connecticut's planning regions, Valdez-Cordova)
  opens the state page without a county.
- Code: `scripts/zip_finder.py` (markup), `assets/zip-finder.js` (lookup and sending). The page fetches only the one
  file for the ZIP's first digit; the visit counter hears only the ZIP's state and whether a county was found
  (`search/guide-zip/county/mi`).
- Under a county's contacts, "Text or email these contacts" opens the visitor's own share sheet, or text and email
  links, with the names and phone numbers the panel shows (911 and 988 left out) and a link back. The guide sends
  nothing itself.
- Test: `tests/zip-finder.cjs` (part of `npm test`).

## Page weight on phones (December 19, 2026)

About half the guide's visitors are on phones, so the generated files carry the same content in fewer bytes
(`scripts/page_weight.py`):

- The state map on every guide page draws the same outlines from `data/map/us-states.json` written as short relative
  moves; the build checks that every point is unchanged.
- Each state's script file (`assets/editions/<state>.js`) keeps only the record fields that some page script reads,
  written without spaces. Full records stay in `data/public/`, which the pages link for download. A field is kept
  whenever its name appears anywhere in the page scripts, so a new field shows up again as soon as a script uses it.
- `flyers.html` shows each flyer as a 560-pixel WebP (`flyers/<id>-preview.webp`, written by
  `scripts/build_flyers_page.py` from the PNG) with the PNG as fallback.

## "Start here" and directions (December 19, 2026)

Benchmarked against VA's facility pages, findhelp.org, 211 sites and state veterans agency finders, which open with
the few needs most people come for and give each office call and directions buttons.

- Every state page (the Ohio front page included) opens with "Start here" between the heading and "I'm here as…": the
  three most common needs (claims and benefits help at the local veterans office, VA health care at the state's VA
  locations page, housing) and "On this page" jump links. Code: `scripts/state_start.py`; it only links pages and
  sections the build already makes, and it is navigation, not a crisis or help banner.
- Each county office card ends with "Directions to this office" when its record publishes a street address
  (`withDirections` in `assets/guide-runtime.js`, added to every state's `officeCard` by `scripts/unified_guide.py`,
  so no adapter changes). The link is read from the street number on; post office boxes, mailing addresses and
  "no local office" lines get none, and a missing state is added from the record. County office pages and VA
  location pages use the same rule (`directions_url` in `scripts/build_county_pages.py`). The office phone on each
  card is a 44-pixel tap target.
- "Open now" is not shown: county office hours are free text ("by appointment", "closed 12–1") and VA's data gives no
  time zone, so the guide prints the hours as published.
- Tests: `tests/state_start.py` (also checks that the browser and the county pages read every address the same way)
  and `tests/office-directions.cjs` (part of `npm test`).


## Sitemap dates (added December 20, 2026)

- `sitemap.xml` gives each page a `lastmod`: the newest date the finished page itself says one of its sources was checked,
  reviewed, verified or retrieved ("Checked October 8, 2026", "Revisado el 8 de octubre de 2026"), read by
  `scripts/sitemap_dates.py` after every other build step. Scripts, styles and comments are left out, so data a page carries
  but does not show never dates it. A page that shows no such date (sharing kits, hubs, About pages) gets no `lastmod`
  rather than a made-up one, as on findbingo.org. Rechecking a listing moves its pages' dates on the next build.
- Test: `tests/sitemap_dates.py` (in the Validate workflow).

## Each office's own page (December 21, 2026)

Find Bingo gives every hall its own page; the guide does the same for every county and local veterans office
(`counties/<st>/<county>.html`, `scripts/build_county_pages.py`, from the same office files the state pages use).

- The office card shows the phone, "Ask for:" where the record names a first name, the address, hours, website and
  note, then every source the record keeps (the listing, the office-details page, the street-address listing, the page
  naming who to ask for), each with the date it was checked. The sitemap's lastmod is the newest of the dates shown.
- A published street address gets "Directions to this office" and "See it on OpenStreetMap"; a post office box or a
  mailing address gets neither (`street_text`, the same rule as `directionsURL` in `assets/guide-runtime.js`).
- Branch offices (`other_offices`) and other published numbers (`alternate_offices`, `published_alternate_*`) show
  under "Other offices and numbers". Names of people other than the first name to ask for are never shown.
- "Veterans offices in counties near …" lists the five nearest other counties of the same state, measured between the
  county points in `data/public/us-county-points.json`.
- Structured data: GovernmentOffice with a PostalAddress (street, town, state, ZIP) where the address reads that way,
  the phone, an OpenStreetMap link and the county served.
- Every state page's office card links the office's page (`officePageURL` in `assets/guide-runtime.js`).
- Test: `tests/office_pages.py` (every record, in CI) and `tests/office-directions.cjs` (part of `npm test`).
