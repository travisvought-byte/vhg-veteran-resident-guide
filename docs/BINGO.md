# Ohio bingo: coverage, evidence and statewide expansion

Updated October 9, 2026. Canonical venue records: `data/public/ohio-bingo.json`. Generated page: `bingo.html`, rebuilt by `scripts/build_public.py` through `scripts/bingo_edition.py`. The Ohio community section links to it; other states do not inherit Ohio venues. Bingo records remain separate from benefits resources and their counts.

## Six initial venues

Three charitable sessions: Marengo Legion 710, Cardington Legion 97 and Northmor Music Boosters at Hope Cabins (Morrow). Three senior-center programs: SourcePoint (Delaware), Station Break (Knox) and Marion Senior Center (Marion).

Travis confirmed Cardington and Marengo bingo activity from firsthand attendance/involvement. This confirms the activity exists, not the current schedule, prices, license or accessibility. Cardington's Saturday 6 p.m. time comes from Ohio Bingo Bugle and remains marked for confirmation. No Cardington public phone was invented.

Official organizer sources establish the other activities. Northmor's earlier full school page listed Tuesday 7 p.m.; the later page renders without this text. The venue still confirms Tuesday bingo, but the start time remains a recheck. SourcePoint's full Fall 2026 flyer was reviewed in the earlier research; later retrieval failed. Preserve its stated quarter and holiday inconsistency, and recheck before January 2, 2027. All six venues have unverified accessibility. Marion offers bingo but no current session time was established.

## Hidden listings

`data/hidden-listings.json` lists records that stay in the data with every field but are left off every page, map, game, list and download (bingo.html, Find Bingo's Ohio pages and every state's lists, hall pages and sitemap, the instant-ticket page, the games CSV and coverage counts). Mining, merges and state-list imports still see a hidden record, so a refresh of a state list does not add it back. It holds the owner's own calls and halls whose state license is no longer active (owner's rule, December 20, 2026: take down what has passed), each with its reason, the official source and the date read. To show one again, delete its entry (or set `"hidden": false`) and run `python3 scripts/build_public.py`. Hidden now (December 20, 2026): three Texas halls (see docs/FINDBINGO.md, "Lapsed-license check").

## Statewide source

Source: https://charitable.ohioago.gov/Charitable-Bingo/View-Authorized-Bingo-Locations

The user supplied the readable official 545-page report printed October 2, 2026. It is extracted with source hash, page and row provenance. All location and type entries reconcile; the Type I subset is public. Three existing charitable listings now include matching license information. See BINGO-REPORT-PARSING.md for validation and preserved source errors.

Type definitions: https://codes.ohio.gov/ohio-administrative-code/rule-109:1-4-08

- Type I: traditional bingo.
- Type II: instant/electronic instant games at bingo sessions; do not count as an additional traditional venue.
- Type III: instant/electronic instant games outside sessions; do not infer a traditional session.

Authorized days are licensing fields, not a confirmed current event calendar. Add organizer schedule links, admission, costs and accessibility separately. Senior-center activities remain separately categorized; this project has not assessed their individual licensing requirements.

## Next work

1. Add organizer details to state-listed locations as they become available.
2. Confirm Cardington session time, public contact, costs and attendance rules.
3. Resolve Marengo's conflicting door times and SourcePoint's holiday date inconsistency.
4. Confirm Northmor's current start time and Marion's session schedule.
5. Ask venues about step-free entry, accessible restrooms/parking, companions and group registration.

No agency or venue outreach was sent in this update. Inclusion is independent of VHG donations or sponsorships.

## Validation limits

Functional checks cover county/category/search boundaries, generated-data synchronization, unknown accessibility and license labels, firsthand scope, correction links and isolation from other state editions. Browser rendering and print pagination could not be reviewed in this environment: Chromium was absent and its download failed. The new page uses responsive single/two-column cards and keeps sources visible in print; visual QA remains a follow-up.

## Statewide Type I coverage

Added all 717 Type I entries from the October 2, 2026 official report. Three match existing researched venues and are shown once, giving 720 displayed records including three senior-center activities. State-listed days are labeled separately from organizer schedules; blank prices remain unknown. Listings remain separate from benefits/support resource counts. See BINGO-REPORT-PARSING.md for extraction checks and source limitations.

## Visitor details and schedule enrichment

Visitors can submit venue, county, schedule/prices, public source URL (including Facebook) and optional reply contact through a form. Each card prefills venue/county. Submission opens an email draft to travis@vethomeguard.org; it does not send automatically or require a server.

October 9: Ohio Bingo Bugle supplies updated Cardington/Northmor times and recurring schedules for Mansfield Firefighters, Tyger Boosters, Wyandot County Humane Society and WCAP. Early-bird times remain identified separately. Repeated unknown-field cautions are removed; sources and license information are collapsed, with one schedule-change note above the list. A session-time filter finds enriched cards.

## ZIP distance browsing

ZIP and radius are the primary search controls, with nearest-first results and distance on each card. Supported radii: 10, 25, 50, 100 and 200 miles, or any distance. County remains optional. ZIP/radius filters persist in shareable URLs and reset together. Distance uses ZIP centroids and the haversine formula; it is approximate straight-line mileage, not driving distance. Locations without a usable ZIP remain in the statewide list and are omitted from distance results.

ZIP lookup data is bundled in the page, so searches require no geocoding API or browser location permission. Coordinate source, hash, upstream commit and attribution are recorded in data/public/us-zip-centroids-source.json. Refresh with scripts/build_bingo_zip_data.py using upstream all_us_zipcodes.csv. Data attribution: GeoNames via Midwire free_zipcode_data, CC BY 3.0.

## October 9 nearby schedule update

Added organizer-published sessions for Delaware VFW Reed-Miller Post 3297 (Sunday 2 p.m., doors noon, public attendance) and Crawford Humane Society (Wednesday 6:30 p.m., doors 4 p.m., $29/$41 packets). The Crawford dedicated bingo page and October state report agree on PAWS Center; homepage mentions Wynford, retained as a location discrepancy in source details. State-authorized days remain separate and unchanged. Delaware Eagles gains a contact for Wednesday session questions; no start time was inferred. Twelve total listings now have session times.

## Full Bingo Bugle pull: October 2026

Retrieved the complete public web game directory and 28-page October 2026 issue on October 9. Visually reviewed raster advertisements, not just PDF text. Source snapshot: `data/source/ohio-bingo-bugle-2026-10-09.json`; includes retrieval hashes, per-row matching outcomes, issue metadata and conflicts. No publisher PDF or page images are republished.

All 34 web rows are accounted for: 28 matched rows, one shared Valley Street hall listing explicitly naming three operators, three identity/location review rows, and two instant-ticket-hour rows. The printed directory additionally lists Fisher Catholic. The finder now has 38 entries with times (including three separate Valley Street authorizations), not 38 distinct halls.

Important corrections: Northmor’s October ad limits play to October 6 and 20; Vermilion’s ad gives November 4 and December 2 after October 7; Children’s Toy Fund closes October 31. Published date limits appear on cards. October-only Grove City prices carry an end date. Preserve state-authorized days separately. Massillon Knights, St. Clement and Tri-County remain in the source review queue due to license/address conflicts; do not publish a fuzzy match.

Monthly routine: download the public directory and full issue; run `python3 scripts/extract_bingo_bugle.py DIRECTORY.html --output CANDIDATES.json --reviewed-on YYYY-MM-DD`. The extractor handles malformed TH/TD rows but deliberately does not apply fuzzy matches. Check issue month, review ads visually, match licenses/addresses, compare existing provider information, record exceptions/offer expiry, and rerun validation before publication. Extracting a new issue does not automatically prove an old schedule has continued.


## Published-session day filter

October 9: added Bingo day (Today, Tomorrow, or a weekday) beside the activity filter. It combines with ZIP/radius, county and search, and is preserved in shareable links. Day matching uses `session_days` (Sunday=0 through Saturday=6) or exact ISO `session_dates`, never `authorized_days`. Every record with a published schedule requires one of these fields. `session_excluded_dates` records closures; `session_exceptions` supplies changed-time text on a selected date. SourcePoint November 25 shows the earlier-session exception instead of its usual start time.

Dated schedules with no upcoming dates, and schedules after `schedule_valid_until`, leave the day/session-time results. Expired `price_valid_until` offers are hidden. Venues remain in the full directory, with a short request for upcoming dates; source records remain intact for review. Dates use the visitor's local calendar day. A weekday result displays its next eligible date; Today and Tomorrow match only that exact date. Northmor October 6/20 and Vermilion November 4/December 2 remain date-specific. Children's Toy Fund October 31 closure is excluded. SourcePoint Fall schedule ends January 2, 2027. This change adds no new venues or inferred session times.

## October 11 usability update

Added shortcuts for published session times, today, tomorrow and senior centers. Cards show the next published date even without a day filter. Statewide bingo cards put upcoming published dates first; ZIP results retain distance ordering. Ohio's Eastern timezone controls Today/Tomorrow. Fixed future one-off sessions leaking into exact-date filters.

Added VHG branding, the existing donation page and a sponsorship inquiry link, plus an operator invitation to provide public session details. GoatCounter now uses the dedicated `vhg-guide` endpoint for page views, shared with the VHG guide. Bingo appears under `/vhg-veteran-resident-guide/bingo.html`. URL queries and fragments are excluded, including search and ZIP filters; no submission or contact events are sent. Dashboard totals require signed-in verification. Venue review dates and source records are unchanged.

## October 11 game research — two passes

Added published schedules to 16 existing state-listed entries and expanded ACO to include Thursday. The combined page now has 54 entries with schedule details, up from 38; total venue/entry count remains 732. All new additions came from full organizer pages matched to the state-listed organization and location. See `research/bingo-session-review-2026-10-11.json` for per-record changes, source URLs and deferred leads.

Pass 1: Willoughby South Boosters, Three Pits and a Lady (Circleville), Tiffin Moose, Saint Isidore at Sacred Heart of Mary (Louisville), St. Elizabeth Ann Seton (Milford), St. Mary School (Marietta), Saint Ambrose (Brunswick), Delphos Knights Council 1362 and Brightside (Salem). Pass 2: Massillon Knights Foundation, St. Teresa of Avila (Cincinnati), Lisbon Lions, Little Flower (Toledo), Bazetta Cortland Optimist, St. Lawrence (Cincinnati), St. Clement (Navarre) and ACO (Parma).

Saint Ambrose uses only its five published upcoming regular Friday dates. Brightside uses its five dated October–December events, including separate start times and prices for October 29 and December 3; generic fourth-Thursday wording is not treated as a recurrence. Massillon's 6:30 p.m. organizer time conflicts with Bugle's 7 p.m., and ACO's Tuesday early-bird time differs by 15 minutes; each discrepancy is disclosed. License authorization days were not converted into sessions.

Deferred: Hocking's address mismatch, St. Martin's explicitly expired 2025 recurrence, Fairborn's search-only organizer evidence, and an Arizona venue returned by search. No outreach was sent.

## October 11 game research — third pass

Six more existing listings now have organizer-published schedules: Holy Trinity Lutheran (Parma), St. Boniface (Piqua), Sylvania Bingo/Alano Step One, Belpre VFD, Greentown Athletic Club and St. Martin of Tours (Cheviot/Cincinnati). The directory now holds 60 schedule-bearing entries; 732 total records remain. Eight records were updated in this batch, with primary-source evidence in `research/bingo-session-review-2026-10-11-pass3.json`.

Added Saint Ambrose's October 24 Neon Bingo: doors 5:15 p.m., game 7:15 p.m., at Hilkert Hall. It remains a one-off dated exception. Canton St. Joan of Arc gains an organizer link and parish phone/package confirmation. Belpre's October 30 Monster Mash start is 7 p.m.; no package price is inferred from its reservation credit. Belpre's Friday schedule applies only to its VFD organizer, not every charity licensed at the address.

St. Martin's current homepage publishes Wednesday bingo, resolving the earlier deferred 2025 event page. Sylvania lists Wednesday/Thursday/Sunday, but only the Wednesday section supplies times; unknown days are labeled for a phone check. Greentown's 6 p.m. is labeled early birds. Genoa's monthly pattern remains deferred because the full newspaper PDF could not be retrieved. Search results from four other states were excluded.

## October 12 fourth research pass

Eight existing listings gained game schedules: Harrison Legion 199, Logan Elm boosters in Circleville, Hamilton Elks 93, Junior Achievement in Girard, Union County Humane Society in Marysville, Ovarian Cancer Alliance in Hilliard, Middletown Knights 1610, and Ontario boosters at Fairhaven Hall. North Lawrence VFD gained organizer package prices and attendance details. The directory now has 68 schedule-bearing entries and 732 total records. Evidence and deferred leads are recorded in `research/bingo-session-review-2026-10-12-pass4.json`.

Selected-date events expire after their last published date. Middletown's second/fourth-Wednesday description is not extrapolated beyond October 14 and 28; Fairhaven uses the four explicit November dates. Conflicting Delta recurrence and older Bellevue information remain unconfirmed. The next research checkpoint is 100 schedule-bearing listings, prioritizing underserved counties and full organizer calendars.

## October 12 fifth research pass

Three existing listings gained schedules: Lebanon Legion 186's October 18 calendar session, Ravenna VFW1055's first/third Thursday game, and Mantua St. Joseph's Council 3766 December 19 announcement (times/prices still TBD). Total: 71 schedule-bearing records, 732 venues. Three other listings gained organizer visitor/contact evidence, including Children's Toy Fund ramp and ground-level entrance descriptions. See `research/bingo-session-review-2026-10-12-pass5.json` for six updates and deferred leads.

`session_monthly` stores weekday plus ordinal weeks (1–5) separately from weekly `session_days` and explicit `session_dates`. Filters compute only matching monthly dates and honor closures and expiry; tests cover month rollover and fifth-week gaps. The badge now says published schedule rather than claiming that every announced event has a start time.

## October 14: five-listing research batch

Research batches now cover exactly five selected venues, including inconclusive results. Promotion focuses on advertised games supported by full-source review and a matched Ohio venue. Batch 1 reviewed Portsmouth’s 17th Street Bingo, Celina American Legion 210, Van Wert Council on Aging, Georgetown Legion 180 and West Alexandria Firemen. See `research/bingo-session-review-2026-10-14-batch1.json`.

Two games were added: Portsmouth’s organizer-published Wednesday/Thursday sessions at the 17th Street address, and Celina Lake Festival’s November 8 Designer Purse Bingo as reported in WCSM’s dated chamber announcement. The latter date matches the existing state authorization; its source attribution and ticket-contact scope are explicit. Only these two receive advertised game titles. Celina’s one-off date and ticket offer expire after November 8.

Van Wert and West Alexandria gained public inquiry routes. Van Wert’s 2025 public-event dates, separate senior penny/nickel activities, Georgetown’s undated directory times and West Alexandria’s old winter lead are not promoted as upcoming licensed games. No outreach or paid advertising was sent. Counts remain 732 venues and 717 Type I entries; 73 records now contain published schedules.

## October 14: second five-listing batch

Batch 2 reviewed Genoa Legion 324, Newark Catholic’s Green Wave Drive venue, Pierce’s Crew Foundation at the Hancock Hotel, Kno-Ho-Co’s Coshocton venue and St. John’s Wednesday bingo at the Delphos Knights hall. The full five-outcome audit is `research/bingo-session-review-2026-10-14-batch2.json`.

Two advertised games were added. Pierce’s Crew’s organizer and ticket pages match the November 6 state-listed date and Hancock Hotel address; doors/dinner are distinguished from an unpublished exact first-call time. The Delphos venue homepage with current October 2026 notices and dedicated bingo page advertise Wednesday bingo at the state-listed Knights hall, with early bird at 6:45 p.m. and regular games at 7 p.m. The campus festival authorization does not inherit this schedule. Published step-free entry is a venue statement, not an independent access assessment.

Newark Catholic and Kno-Ho-Co gained scoped inquiry contacts; no current licensed-game schedule was inferred from volunteer signups or old senior activities. Genoa’s older notice remains deferred. Records now contain 75 published schedules; venue and Type I totals remain 732 and 717. One-off event titles and ticket prices expire after their published event.

## October 29: activity-director view and facility flyer

Audience shift: nursing-home activity staff planning outings. Default listings now show only senior centers, researched venues and games with an active published schedule. State-licensed entries without a published schedule remain one click away ("Show them", `all=1` in shared links); choosing "State-listed Type I bingo" always shows all 717. The count line reports how many license-only listings are hidden for the current area.

Time of day filter (`time=afternoon|evening`): afternoon means a published game time before 5 p.m.; evening, 5 p.m. or later. Times come from the active schedule text. Door, dinner, concession, packet and instant-sale times are ignored. Schedules without a stated game time match neither option. It does not use authorization days.

Each card shows "Last checked" from `reviewed_on`. The facility flyer (`bingo.html?flyer=1&place=NAME&zip=ZIP&radius=10|25|50`) prints a one-page list of the ten nearest active-schedule games and senior centers. It includes phones, straight-line miles, group-outing call-ahead guidance and a QR code (`assets/bingo-qr.svg`) to this page. Print layout was checked at eight Ohio ZIPs: every flyer fit one Letter page. Keep `bingo.html` as a redirect if the finder moves, so printed QR codes keep working.

The page now embeds ZIP centroids only for Ohio and its neighboring states (OH, PA, WV, KY, IN, MI). That roughly halves the page size, from 1.95 MB to 0.96 MB. The full US source file and its provenance are unchanged.

Accessibility and group-admission filters were not added: only a handful of records hold that information. Collect it through operator submissions and research passes before building a filter.

## October 29: local research batch and state enforcement check

Seven listings in VHG's four operating counties were reviewed (see `research/bingo-session-review-2026-10-29-enforcement.json`). No new schedules met the publication standard: the Delaware Eagles source is an undated newspaper calendar, the newest available Marion Senior Center newsletter is from January 2025, and no 2026 details were found for Altrusa Marion (November 8) or East Knox Athletic Boosters (November 7). Knights of Columbus 671 gained a hall phone.

The Ohio Attorney General's Bingo Enforcement page was checked against every listing. Four listings now carry an `enforcement` record and a card notice: Marion County Athletic Booster Association, Harry Clevenger Scholarship Foundation, Knights of Columbus #1610 and Huber Heights Athletic Foundation. Each has a pending notice of intent affecting its Type I license. The card states the notice date and any scheduled hearing, says plainly that it is not a final decision, and links the notice. These listings are left off facility flyers. Remove or update a record when the page lists a settlement or adjudication order. Tiffin Moose 846 is on the list, but its notice could not be retrieved, so it is not flagged. Recheck after the November 18 and 24 hearings.

## October 29: organizer submissions and hall flyer

The submission form now collects game days (checkboxes), doors and first-game times, price, public phone, link, public attendance, step-free entrance and whether care-facility groups are welcome. It also asks whether the sender is an organizer, a player or activity staff. Every field arrives as a labeled line in the email draft ("not given" when blank), so a submission can be entered without follow-up. "Add or update details" on a card prefills venue, county and address. Accessibility and group answers from organizers are the intended source for future filters; the role line helps weigh a player's report against an organizer's.

`bingo.html?organizer=1` prints a one-page "Is your bingo game listed?" flyer for halls, bulletin boards and Guardian drop-offs, with a large QR code (`assets/bingo-submit-qr.svg`) to the submission form. It is linked from the "Run a bingo game?" section.

The Bingo Bugle web directory was still the October edition on October 29 (same 34 rows as the October 9 pull). Rerun the monthly import when the November edition posts.

Google Maps listings and reviews can point to games (Knights of Columbus 671: reviewers describe Sunday-afternoon and Thursday-night bingo, consistent with its license days). Reviews are undated, and Google's terms bar copying Places data. Use them only to decide whom to ask, never as a published source.

## Keeping schedules current

The page hides an expired schedule or price offer at display time, so visitors never see a past date as upcoming. That alone does not keep the directory useful, because a listing that quietly loses its schedule falls back to "ask the venue."

`scripts/check_schedule_freshness.py` reports schedules that have ended, end within 14 days, or have not been reviewed in over 30 days, plus price offers that have ended. `.github/workflows/schedule-freshness.yml` runs it every Monday and writes the result into one open issue titled "Bingo schedule freshness (automated weekly report)", creating it if it does not exist. The report never changes data. Work it from the top: recheck the organizer page or call, update `reviewed_on` and the schedule, and rebuild. `tests/freshness.py` covers the classification and runs in CI.

When a dated event has passed and a recheck finds no newer date, keep the past schedule (the page already hides it, and the tests use some of these as date fixtures) and set `ended_rechecked_on` to the recheck date. The report then counts the listing in one line instead of listing it every week. A new schedule replaces the old one as usual. An ended price offer on a schedule that keeps running (an October special at a weekly hall) works the same way: once a recheck on or after the offer's last day finds no newer price, set `ended_rechecked_on` and the offer leaves the report. A recheck that did not look at prices (a game directory that lists only days and times) does not count.

The same weekly report ends with the guide's veteran programs and events (`data/opportunities/`) whose own date has passed while they are still marked open, rolling or paused. docs/OPPORTUNITIES.md, "When a date passes", says how to mark each kind.

## Facilities page paging

The facilities page draws 60 cards at a time with a "Show more" button. Drawing all 1,741 at once produced about 24,600 page elements and a 3.3 second load on a simulated phone; paging brought that to about 1,000 elements and 1.1 seconds. Filters and the ZIP search return to the first page. "Print this list" includes every match.

## Senior centers from the state association directory

47 centers were added from the Ohio Association of Senior Centers 2024 member directory (https://ohioasc.org/wp-content/uploads/2024/10/2024MemberDirectory-2.pdf), bringing the senior-center layer to 62. The PDF is scanned images, so it was read by OCR and each name, address and phone was checked by hand against the directory page. Only name, address and phone are published; the directory's contact names and email addresses are not. Entries that are not senior centers (an Area Office on Aging, a hospice, a meals-on-wheels office, a community action agency and a PO-box-only listing) and centers already in the file were left out. These records have no schedule or program detail yet, so they show the "call ahead" note until a center's own site is reviewed. Counties were assigned from the city. The directory covers member centers only, so Ohio has more centers than this list.

## Senior centers from Area Agency on Aging and county sources

37 more centers were added, bringing the layer to 99 centers in 72 of Ohio's 88 counties. Sources: the Area Agency on Aging District 7 county focal points (10 southern counties), the Buckeye Hills Regional Council center list (southeast), Ohio Supreme Court county resource guides (Erie, Montgomery, Wood), and the centers' own or local pages for Clermont, Warren, Lake, Hamilton, Lorain, Geauga, Shelby, Muskingum, Champaign and Stark. Each record carries its own source and a "call ahead" note; five have an address but no phone because none was found. Some sources are older (the Wood and Geauga listings), so the cards say to confirm by phone.

Counties still without a listed center: Clinton, Columbiana, Darke, Miami, Sandusky, Summit and Wayne. A 2026 local news item says Darke County has no dedicated senior center. For the others, the sources we could reach did not publish a center's address.

The Wood County centers' addresses and phones were checked against the Wood County Committee on Aging's own July 2025 games schedule, which corrected North Baltimore (210 N. 2nd Street), Walbridge (567-249-4921) and the Bowling Green main center (140 North Main Street), and added the Grand Rapids Area Senior Center.

## Publishing older schedules

Regular senior-center bingo rarely changes from year to year, so schedules from older sources are published with a call-ahead note and a review date rather than held back. Seven Wood County centers now show bingo days and times from the July 2025 schedule; Bluffton shows its second and third Monday games from an October 2021 article; and Minerva (added as a new center) shows Wednesday bingo from the village events calendar. Each card says where the time came from, the schedules carry a March 31, 2027 review date so the weekly freshness report flags them for a recheck, and the "Add or update details" link on each card is how corrections arrive. Yellow Springs lists a 4:00-5:30 p.m. bingo for ages 21 and over but no weekday, so it is not published until the day is known.

## Third collection pass (October 30, 2026)

Two passes ran before any edits: one for bingo times at listed centers, one for centers in the 16 empty counties. Findings were staged in one file and applied together. The result is 114 centers in 81 of 88 counties, and bingo days or times at 91 listings (it was 84).

New schedules: Preble County Council on Aging (second and fourth Wednesdays, plus first-Friday breakfast bingo, from the center's own events calendar), Girard (Wednesdays, 2016 listing), Austintown (Monday mornings, 2011-2019 listings, with its address corrected to 112 Westchester Drive), O'Neill in Marietta (Thursdays 9:30 a.m., 2023), Coshocton (Bingocize Thursdays 1 p.m.), Van Wert (Monday evenings) and Holmes County (Tuesday mornings). New centers: 15, in Holmes, Williams, Fulton, Defiance, Ottawa, Jefferson, Harrison, Logan and Madison counties. Four of them (Genoa, Prime Time, Edgerton, Delta) are known to offer bingo, but the days were not published, so their cards tell people to call.

Leads not yet published: Yellow Springs (a 4:00-5:30 p.m. bingo for ages 21 and over, weekday unknown), the Richland Voluntary Council on Aging (daily bingo, no address found), the Belmont County centers (a 2022 calendar shows bingo around 12:15 p.m. Wednesdays and Fridays), and Perkins Township's seasonal senior bingo in Erie County.

## Labeling schedules from older sources

Schedules taken from older calendars, newsletters or news stories carry a `schedule_source` field (for example "a 2016 Vindicator listing"). On those cards the page shows, in plain text on the card itself: "These times come from [source]. Please call [phone] to confirm before you go." The next date reads "Next game day, if unchanged," and the "Published dates through" and "Last checked" lines are left off, because neither would be true. Prices from those sources are written with their year ("Bingo cards were 25 cents each in 2016"). The printed flyer adds "(from [source]; call first)" next to the time. Games with no published start time now stay visible when someone filters by afternoon or evening, instead of quietly disappearing.

## Standalone site: bingo.vethomeguard.org

> **Moved November 16, 2026.** The finder now lives at **https://www.findbingo.org/ohio/**
> (`bingo-site/findbingo/ohio/`, served by Cloudflare). bingo.vethomeguard.org and the guide's
> `bingo.html` only forward there. New QR codes are `assets/findbingo-ohio-qr.svg` and
> `assets/findbingo-ohio-submit-qr.svg`; the older `assets/bingo-site-*.svg` codes are on printed
> material and keep working through the forward. See docs/FINDBINGO.md, "Ohio: one finder, one front
> door". The notes below describe the earlier setup.

November 10, 2026. The finder is also published on its own at **https://bingo.vethomeguard.org/**, the address used for advertising and partner outreach.

- `scripts/bingo_site.py` builds `bingo-site/` during `python3 scripts/build_public.py`, from the same page and records as `bingo.html`. Do not edit `bingo-site/` by hand; `--check` fails if it drifts.
- `bingo-site/index.html` is the finder with its own canonical address and social preview. Finder links point to the site root (`./?…`), guide pages and data files point to `https://guide.vethomeguard.org/`, and both printable flyers name `bingo.vethomeguard.org`.
- `partners.html` pitches the finder to bingo halls and organizers, nursing homes and activity directors, senior centers, libraries and churches, and sponsors. Its numbers come from the published records at build time. It repeats the rule that inclusion never depends on donations or sponsorship.
- `poster.html` is a one-page letter poster with a QR code to the site.
- QR codes: `assets/bingo-site-qr.svg` (site root) and `assets/bingo-site-submit-qr.svg` (submission form) are committed sources, copied into `bingo-site/assets/`. They are never regenerated automatically, so printed material stays valid. The guide's own `assets/bingo-qr.svg` is unchanged.
- The `travisvought-byte/Ohio-Bingo` repository mirrors `bingo-site/` with a scheduled workflow and serves it with GitHub Pages. Its `CNAME` is `bingo.vethomeguard.org`; DNS is a CNAME record for `bingo` pointing to `travisvought-byte.github.io`.
- `tests/bingo-site.cjs` checks the address, data parity with `bingo.html`, flyer addresses, local links, partner numbers and routes, the poster and the sitemap.

The guide's `bingo.html` stays live and gains the same "who it's for" links in its header, including the partner page.

## Organizer verification

When someone from a hall confirms its game days and times directly (email, phone or in person), set `hall_confirmed_on` on that record to the confirmation date (ISO `YYYY-MM-DD`). The finder then shows a "Verified" badge with the month and year. The badge disappears automatically 365 days after that date, so halls need to reconfirm yearly. Record who confirmed and how in `hall_confirmed_how`, which is not shown publicly (`notes` and `sources` are). Firsthand confirmation by VHG counts. A future date fails the build. Verification is free and never depends on partnership, donations or sponsorship.

## Kinds of bingo and instant bingo at posts and lodges (November 12, 2026)

`scripts/instant_bingo.py` reads the October 2, 2026 authorization report and separates the license types:

- Type I cards in the finder now say what else is sold during games (`also_sold`): instant bingo tickets (Type II paper) and electronic instant bingo (Type II electronic). Matched by license and address, or by license when it has one Type I location. Type III is never shown as sold during games.
- `bingo-site/instant.html` explains the three kinds of bingo and lists the 946 veterans posts, fraternal lodges and clubs licensed for Type III instant bingo. Framing is members and invited guests, 18+ (ORC 2915.13, 2915.14), never public play. The 4,840 Type III paper locations held by 501(c)(3) charities (bar and retail sales) are not published.
- Community partners: `data/public/ohio-bingo-partners.json` (`license_number`, `partner_since`). A listed license shows a "Community partner" badge in the finder and on the instant page, and sorts first there. The file is empty until a hall names VHG as a distribution recipient.
- Internal outreach list (not published, not committed): `python3 scripts/instant_bingo.py --prospects OUT.csv [--home-zip 43334]` lists every non-501(c)(3) location licensed for instant bingo (Type II or III), which owes a charity distribution under ORC 2915.101, sorted by distance.
- Two source rows with no usable county are corrected from the city (Riverside 45431: Montgomery; East Liverpool 43920: Columbiana).

Law check, November 12, 2026: HB 344 (136th GA; 501(c)(3) electronic instant bingo at bars, 16-hour days from 8 a.m., retailer VLTs) was referred to House Finance on June 11, 2025, with no later action found. The House version of the 2025 budget (HB 96) added longer hours, a new distribution formula, separate instant/electronic profit calculations and sporting-organization e-bingo; the Senate removed them and the enacted budget has none. Current rules stand. Recheck before relying on hours or distribution percentages.

## November 15, 2026: Bugle check, Northmor and finder usability

- **Ohio Bingo Bugle, November edition.** The web directory and the November game guide (`Ohio_Game_Guide_November_2026.pdf`) show the same times as October for every hall still listed. Southeast Athletic Boosters, St. Joan of Arc and Vermilion Boosters no longer appear; their existing listings and dates are kept, per "Publishing older schedules". The raw directory page could not be downloaded from this environment, so no new source snapshot was saved; nothing changed.
- **Northmor Music Boosters.** The October ad limited play to October 6 and 20, so the listing had dropped out of day searches. The November directory lists Tuesday, start 7 p.m. again (the November ad is an image and was not reviewed). The listing now uses `session_days: [2]` with `schedule_source`, so the card reads "Next game day, if unchanged" and asks people to call before they go, and the schedule text still says not every Tuesday is played. No November dates were inferred. Date-only test cases moved to Knights of Columbus #1610 and Vermilion.
- **Hall replies.** Van Wert County Council on Aging (November 13): no more Monday evening bingo; already applied in `ohio-community-centers.json`.
- **Finder usability for older players.**
  - A finder link that carries a ZIP code (for example from the ZIP box on ohiobingo.org) opens at the results.
  - A "Change ZIP code or distance" link under the result count returns to the search with the ZIP field ready.
  - A wrong or unknown ZIP gets a plain message in red, including one that arrived in a link.
  - No text in the page body is smaller than 16px, and the day checkboxes on the submission form are 24px with 44px rows.
  - Source dates read "Oct 8, 2026" instead of 2026-10-08.
  - On bingo.vethomeguard.org the top link returns to ohiobingo.org, and the guide link sits in the footer.

## November 15, 2026 (later): game times near Marengo, printed address, accessibility

**Facebook pass on untimed halls within about 30 miles of Marengo.** The pass covered recurring licenses only, read through a signed-in browser. All eight new schedules use `schedule_source`, so cards say "Next game day, if unchanged" and ask people to confirm:

| Hall | Schedule |
|---|---|
| Delaware Eagles #376 | Wednesday, doors 5 p.m., bingo 7 p.m. (August 2025 post; the club still promoted Wednesday bingo in August 2026) |
| Knights of Columbus #671, Marion | Thursday, doors 6 p.m., games 7 p.m., from players' 2024 comments |
| Bellville Legion #535 | Tuesday paper bingo, 6–8 p.m., open to the public (November 2026). Members-and-guests e-bingo is noted separately. |
| Utica Legion Post 92 | Sunday, public doors 5:30 p.m., bingo 6–8 p.m.; season began October 18, 2026 |
| Newark Eagles #387 | Friday, doors 4:30 p.m., bingo 6–8 p.m., open to the public (November 2026) |
| Newark VFW #1060 | Wednesday, doors 4:30 p.m., bingo 6:30 p.m., public welcome (November 2026 newsletter); phone added |
| Newark Catholic, One Green Wave Dr | First and third Sundays (`session_monthly`), per the athletic association that took over in May 2025. No start times; the earlier organizers' times are not carried over. |
| Watkins Memorial Athletic Association, Pataskala | First Sunday monthly, doors noon, regular bingo 2 p.m. (`session_monthly`) |

- **K of C #671 days:** players named Monday and Thursday; the license lists Sunday and Thursday. Only Thursday, which every source agrees on, is a game day.
- **No usable schedule found:** Abruzzi Club (occasional event nights), LV Athletic Boosters, The B.E.S.T. Wall, Marion County Athletic Boosters and Westerville North Music Boosters.
- **Source note wording:** the card note now says "This schedule comes from …". With no phone on file, it points to the hall's Facebook page instead of saying "Please call".
- **Test changes:** the license-only deep-link test now uses Palace Cultural Arts (Marion).

**Printed address.** Flyers, the poster and the share text give `ohiobingo.org` (or `ohiobingo.org/claim.html` on the organizer sign). QR codes still open the finder directly. The ZIP flyer's print styles were tightened so ten listings, the QR code and the address fit on one Letter page; before, the footer spilled onto a second page.

**Accessibility.** An axe-core scan (WCAG 2.2 AA plus best practices) of every ohiobingo.org page and the finder, at phone and desktop sizes, found:

- **On ohiobingo.org:** heading order on the contact and map pages, and low-contrast gold labels on the sample game sheet and map, fixed on the Wix site. The map's region buttons and county links were also enlarged to 44px.
- **In this repo:** a missing main landmark on the poster and on both printable flyers. The flyer container now takes the main role in flyer mode. A rescan is clean.

## November 15, 2026 (evening): halls 30–60 miles from Marengo

The Facebook pass continued to recurring licenses 30–60 miles out. Twelve new schedules:

| Hall | Schedule |
|---|---|
| Holy Trinity, Bucyrus | Thursday 6:30 p.m. (parish page, May 2025) |
| Coshocton Moose #935 | Monday and Wednesday 6 p.m. (lodge's weekly schedule, November 2026) |
| Geneva Hills Bingo at the Lancaster Moose | Monday and Friday: doors 5 p.m., early bird and speed ball 6:30 p.m., bingo 7 p.m. Open to the public, 18+ with ID; packet prices recorded. |
| West Salem Legion #499 | Wednesday: doors 5 p.m., bingo 6:30 p.m. (January 2026) |
| Zanesville Legion #29 | Wednesday and Friday, 7 p.m., public welcome, 18+ (October 2026 community thread with the post's flyer) |
| Wooster K of C #789 | Thursday: doors 4 p.m., instant 4:30 p.m., games 6:30 p.m., $20 admission (October 2026) |
| Bellefontaine Masons #209 | Thursday: doors 4:30 p.m., early bird 6:15 p.m., regular 7 p.m. (players' April 2025 comments) |
| Logan County Friendly Senior Center | Friday: doors 4:30 p.m., tickets 5 p.m., bingo 7 p.m., open to the public. The center's own website; no `schedule_source`. |
| Pantry Plus, Fostoria | Wednesday: doors 4 p.m., bingo 6 p.m. (the pantry's undated bingo page) |
| Seneca County Commission on Aging, Tiffin | Monday: doors 5 p.m., bingo 6:30 p.m. (Christmas Bingo flyer for December 7, 2026) |
| Duncan Falls VFD | Monday: doors 5 p.m., bingo 6:30 p.m. (October–November 2026) |
| MCABA, Marion | One dated event, Tuesday, November 17, 2026, at Cooper's Bowl: doors 4 p.m., first ball 6 p.m. Expires after that date. The state licensing notice stays on the card. |

- **Northmor update:** the boosters' own bingo page shows closures on October 13 and November 3, 2026 ("unforeseen circumstances"), with no reopening post by November 15. The schedule text now says so and asks people to call. The phone is now the bingo line (419-560-4257); the Hope Cabins number moved to the notes.
- **No usable schedule found:** Loudonville Eagles Auxiliary, the Omega Community Enrichment Foundation (OCEF) halls in Columbus, Ashland Legion #88, Friends For Life Animal Haven and Lithopolis Legion #677 (only music bingo found). Also Hardin County Humane Society, Our Lady of Consolation in Carey (Thursday bingo confirmed, but no times or address match) and Lancaster VFW #1516.
- **Not reached in this pass:** Teays Valley Boosters, West Muskingum Boosters, Muskingum County Senior Services, Wooster Elks, Junction City firemen, Bellevue Elks (bingo ended; a community center may restart it), Circleville Legion #134 (only euchre found) and New Lexington Legion #188 and Eagles #2070.

**ohiobingo.org advocacy page:** added one line under "Rules operators ask about". The electronic instant bingo rules (OAC Chapter 109:1-7) list a five-year review date of December 23, 2026. Veterans and fraternal groups report that changes are being drafted. The line points to the Register of Ohio for proposed rules and hearings. It takes no position.

## November 23, 2026: schedule recheck

All 74 listings that the freshness report flagged (ended, ending within 14 days or not reviewed in 30 days), plus the four with Attorney General enforcement records, were rechecked against organizer pages, venue calendars, the November 2026 Bingo Bugle and the Attorney General's enforcement page. The evidence is in `research/bingo-schedule-recheck-2026-11-23.json`. The two Ottawa County December calendars were read visually because their text layers lack the day numbers, and the Clevenger hearing order was read visually to check its license number.

- **Confirmed unchanged (50):** a dated recheck note was added to the source each one rests on, and `reviewed_on` moved to November 23.
- **New dates:** Post 186 in Lebanon (December 6 and 20), Ontario Boosters at Fairhaven Hall (Mondays and Tuesdays through January 26, 2027, none November 30 or December 1), Genoa Senior Center (Mondays through December 28) and Port Clinton Senior Center (November 25, December 9 and 23).
- **Changed:** Hamilton Elks and St. Clement in Navarre now open doors at 4 p.m.; St. Clement's link moved to the parish home page. W.C.A.P. doors moved to 4 p.m. (3 p.m. and Saturday 2 p.m. are now instant-ticket hours), closed November 26. St. Mary in Marietta lists Saturday only, with no times. ACO Bingo: the November Bugle lists Tuesday and Sunday only, so Thursday is off until the hall confirms it; the Tuesday early-bird time is shown with both sources.
- **Conflicts noted on the card, values left as they were:** Generous Donors (Bugle address 1500 Canton Road vs. organizer 2801 Copley Road; the unsourced 10 p.m. end time was dropped), Massillon Knights (6:30 vs. 7 p.m.), Columbiana County Humane Society (Bugle places the game at the Salem Saxon Club) and Marengo Legion (the post's page gives doors 4 and 4:30 p.m.). West Branch Boosters is closed November 26. Belpre Bingo's link moved to belprebingo.com.
- **Ended:** five one-day events had passed with no later date (Celina Legion #210, Junior Achievement Mahoning Valley, Ovarian Cancer Alliance, Pierce's Crew, Union County Humane Society), and Knights of Columbus #1610 says its bingo is shut down indefinitely. These carry `ended_rechecked_on`.
- **Not confirmed, left as they were:** Lisbon Lions (bot check), Logan Elm Boosters (only the county visitors bureau calendar), Southeast Boosters (dropped out of the Bugle), St. Boniface in Piqua (Monday confirmed; the Wednesday page stopped at a bot check), Orrville VFW #3446, Vermilion Boosters and Huber Heights Athletic Foundation.

**Enforcement.** Marion County Athletic Booster Association signed a settlement with the Attorney General on October 21, 2026. Its card now shows a settlement notice with the agreement's main condition (it runs its own games and lets no one else conduct or advertise them) and links the agreement; it stays off flyers. The state report lists December 15 as a licensed date, but no event was found, so none is published. For Harry Clevenger Scholarship Foundation, the Attorney General withdrew the notice on November 2 and a November 3 order cancelled the hearing because the license had expired; its enforcement record was removed and the card says so. The order gives the license number as 1026-24 and the notice date as July 27; the state report gives 1026-34. Knights of Columbus #1610's hearing was set for November 18 with no decision posted; once a hearing date passes, the card now says no decision had been posted as of the last check rather than calling it scheduled. Huber Heights' notice is unchanged.

## December 6, 2026: schedule recheck

Every Ohio listing that cites the Ohio Bingo Bugle was checked against the Bugle's December 2026 game directory, and 74 listings were checked against organizer, venue, county or newsletter pages. The evidence is in `research/bingo-schedule-recheck-2026-12-06.json`. The 16 listings that rest only on Facebook pages were not rechecked. A page that failed to load counts as not checked.

- **Confirmed unchanged:** 28 halls in the December Bugle and 34 on organizer or county pages. Each got a dated recheck note on the source it rests on, and `reviewed_on` moved to December 6.
- **Holidays:** West Branch Boosters is closed Thursday, December 24. Old Holy Trinity Serbian Church's December 31 game is a New Year's Eve Super Bingo (dinner 3 p.m., pregames 5 p.m., $50, $55 at the door). Generous Donors is open December 31 and January 1. Logan County Friendly Senior Center is closed December 25.
- **Changed:** Little Flower in Toledo now shows doors 4:30 p.m., Lightning Bingo 6:30 p.m., regular bingo 8 p.m. and $9 admission. Hamilton Elks gained the lodge phone. Port Clinton Senior Center's county page now gives 1 p.m. on second and fourth Wednesdays; the business-directory source was dropped. The five Wood County senior centers moved from the July 2025 games sheet to the September 2026 Committee on Aging newsletter: Wood County Committee on Aging shows a 1 p.m. start, Perrysburg's extra monthly games vary, Pemberville's pattern changed (household bingo first Thursday, bingo second Thursday, Name That Tune fourth Tuesday, all 12:30 p.m.), and Rossford no longer has a regular pattern, so its card asks people to call for the month's dates and it no longer counts as a published schedule. St. Joan of Arc left the Bugle; the parish calendar confirms its Tuesdays.
- **Ended, rechecked:** the four passed one-day events with readable organizer pages (Junior Achievement Mahoning Valley, Ovarian Cancer Alliance, Pierce's Crew, Union County Humane Society), Knights of Columbus #1610 (still shut down) and Vermilion Boosters (not in the December Bugle, no 2027 dates) carry `ended_rechecked_on: 2026-12-06`. Orrville VFW #3446 could not be rechecked (its newspaper notice did not load) and still needs a call.
- **Could not confirm:** where the last good check was more than 30 days old or new evidence disagreed, the card now says so in its notes and keeps its values: St. Boniface in Piqua and Fisher Catholic (both now name the older source on the card), and ten senior centers (Van Wert, Austintown, Girard, Darb Snyder, Preble, O'Neill, Northeast Walbridge, Wayne, Bluffton and Coshocton). Northmor Music Boosters is still in the December Bugle, but the boosters have not posted that games resumed. Listings last confirmed on November 23 whose pages failed to load this time were left as they were.
- **Conflict still open:** Massillon Knights (organizer 6:30 p.m., Bugle 7 p.m.).
- **License data:** refreshed from the Attorney General's December 4 report the same day; see the next section.

## December 6, 2026: state license refresh

`ohio-bingo-authorized.json` now matches the Attorney General's authorized bingo locations report printed December 4, 2026 (553 pages, 6,398 location rows, 737 Type I entries). The extract is `data/source/ohio-bingo-authorizations-2026-12-04.json`; it replaces the October 2 extract, and `scripts/instant_bingo.py` reads it too. Every Type I card now cites the December report page, and cards that rest only on the state report show December 6 as last checked.

- **Matched:** 701 listings are in both reports. Their record ids stay the same so shared links keep working.
- **Changed licensed days:** 12 (for example Eagles #2291 in Clyde now lists Sunday, Thursday and Saturday instead of Monday; several one-day licenses gained new dates).
- **Address changed on the license:** Christ Our Savior in Struthers (764 Fifth St), Friends of Columbia Library (27085 Royalton Road) and St. Mary's in Sandusky (1058 Cleveland Rd).
- **Added:** 33 Type I entries new to the report, mostly one-day fundraisers; they show as license-only listings until an organizer schedule is found.
- **Removed:** 13 entries no longer in the report: St. Blaise Parish (Youngstown), Amvets #1994 (Kenton), Greater Cleveland Football Foundation (Parma), Teen Start Program's six locations, the Jackson Street site of Fourteenth Street Community Center (Portsmouth; its 17th Street games stay), the West Street site of Our Lady of Consolation (Carey; Clay Street stays), and the duplicate address rows the state merged for American Legion Post 62 (Chillicothe) and Eagles #2222 (Blanchester). None had an organizer schedule. If a license comes back in a later report, add it back from the report.
- The extractor now drops the report's closing "Total Locations" line, which had been read into the last organization's name (Zenobia Shriners).

## December 8, 2026: ended items in the freshness report

Worked from the data already in the repository; no page was read.

- **Orrville VFW #3446** now carries `ended_rechecked_on: 2026-11-23`. Its listed schedule ran through November 18, and the November 23 recheck (`research/bingo-schedule-recheck-2026-11-23.json`, verdict `no_newer_source`) found nothing newer in the Bugle directory, the November Bugle or an organizer page. The page already hides the schedule and the card asks people to call. The August notice announced Wednesdays through April 28 with holiday breaks, so the post still needs a call to confirm December dates.
- **Grove City Kids Association:** the October special prices ended October 31 and the page hides them. The November 23 and December 6 rechecks confirmed the days and times from text sources but did not read the price ad, so the offer stays on the report until the current Bugle ad or a call gives the price. The report now lets `ended_rechecked_on` clear an ended offer on a schedule that keeps running, once a recheck covers the price.
- **Ending soon** (Post 186 in Lebanon December 20, St. Ambrose in Brunswick December 18, St. Joseph in Mantua December 19, Brightside in Salem December 10): all four are dated schedules. The Ohio finder (`bingo.html` and findbingo.org/ohio/) drops each date the day after it passes and hides each price after `price_valid_until`, by the visitor's own date, and the static town pages never list dated schedules as weekly games. No change was needed.
- **Not reviewed in 30 days:** nine senior centers and St. Boniface in Piqua still need their source pages re-read or a call (see the December 6 section).

## December 13, 2026: search for game times at licensed halls with none

The 194 Ohio Type I licenses with 26 or more weeks of play and no published schedule were searched for an organizer page, an official venue or county page, or the Ohio Bingo Bugle. Facebook, aggregators and search snippets counted as leads only. Evidence is in `research/bingo-schedule-search-2026-12-13.json`.

- **Published (4):** Knights of Columbus #3269 at Ragan Hall, Avon (Friday, doors 4 p.m., early bird 6 p.m.; the page reader served a copy dated October 5, 2026, so the card asks people to call first); Elks #1013, Bellevue (Wednesday 6:45 p.m., Ohio Elks Association lodge page); Huber Heights Senior Center (Tuesday 1 p.m., city newsletter for November 2026); Elks #510, New Philadelphia (Wednesday and Thursday, no times posted, Ohio Elks Association lodge page).
- **Held (2):** United Senior Services in Springfield (its newsletter does not print the weekday beside bingo) and Tri-County Auxiliary (the Bugle gives 1066 East State Street, Newcomerstown; the license gives 530 South College Street).
- **Not found:** 170. Most of these halls post only on Facebook. 18 halls were not searched because the search budget ran out; the research file names them.
- **Flag:** Huber Heights Athletic Foundation's revocation notice is already on its card (see the November enforcement notes).

## December 13, 2026: second search for game times

A second pass covered the 18 license-only halls the first pass ran out of searches for, plus the 45 Type I listings with no schedule whose organizations had the highest receipts in the Attorney General's FY2024 bingo financial report. Evidence is in `research/bingo-schedule-search-2026-12-13-pass2.json`.

- **Published:** American Legion #330, Wapakoneta: first and third Tuesdays (`session_monthly`), from the post's own events page; no time, price or building is posted, so the card says to call. Marengo Legion Post 710 was rechecked and is unchanged.
- **Contact details added (no schedule):** official website and phone, from the organizer's own or parent-organization page at the licensed address, for Lakewood Elks 1350, Legion 83 Sandusky, VFW 1079 Elyria, Eagles 2223 North Canton, Elks 1346 Wooster (website only), Eagles 471 Delphos, Chillicothe Moose 1626, AMVETS 45 Salem, AMVETS 148 Medway and Legion 677 Lithopolis.
- **Held (4):** Legion 677 (its only bingo page is a November 2024 event), Queen of Peace (a newsletter names a volunteer date only), Harry Clevenger Scholarship Foundation (license status after the revocation notice is unclear) and All Saints, Rossford (the parish says bingo is postponed).
- Most large halls post schedules only on Facebook, which stays a lead, not evidence.
