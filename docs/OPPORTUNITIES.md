# Veteran programs, grants and events

https://guide.vethomeguard.org/opportunities/ puts in one place the programs, grants, scholarships, events, discounts,
retreats and state benefits open to veterans and their families, one page per state, local ones first. Started
November 27, 2026 with Ohio, then Pennsylvania and Michigan, the two states that publish their programs most completely,
then New Jersey, Georgia and Florida on November 28, 2026, and West Virginia, Kentucky, Tennessee, Illinois and
Indiana on November 29, 2026, then Texas, California, Virginia, North Carolina and New York, Arizona, Washington
and South Carolina, Missouri, Colorado and Alabama, Maryland, Wisconsin, Minnesota, Oklahoma, Oregon and
Louisiana, Massachusetts, Nevada and Arkansas, Iowa, Connecticut and Kansas, Mississippi, New Mexico and Utah,
Idaho, Nebraska and Maine, New Hampshire, Hawaii and Montana, Alaska, Delaware and South Dakota, Rhode Island,
North Dakota and Wyoming, and Vermont and the District of Columbia the same day. Every state and the District now has
its own page (see "Next states" below).

## What a reader sees

- **A state page** (`opportunities/oh/`): pick your county and the page moves the programs that name it to the top,
  then programs elsewhere in your region, then statewide ones, then local ones in the rest of the state, then
  programs open in every state, then ones worth the trip. Pick a kind of help to see only that kind. Without
  scripts every program is still listed, statewide first. `?county=delaware&cat=education` opens a page already
  filtered; every Ohio county office page links to its state page that way.
- **Every listing**: what it is, who can apply, how and where to apply (with the program's own link and phone), the
  deadline or date, where it happens and what travel is covered, the cost, how many it serves and the odds of getting
  in, the source page and the date it was read. Each also has its own page (`opportunities/oh/<slug>.html`) for search.
- **Deadlines and dates coming up**: counted from the newest checked date in the data, not from the day the site is
  built, so a rebuild gives the same page.
- **The nationwide page** (`opportunities/us/`): full listings for programs open in every state and those worth the
  trip. Every state guide links to its own state's page, or to this page until its state is added.
- **Business funding** (`opportunities/business/`): every grant, pitch prize and fund for veteran and military
  spouse business owners (a `business` listing with an `award`), in a captioned table of award, equity and whether
  you can apply now, then as full listings grouped open now (nearest deadline first), open year-round, by invitation
  only and between rounds. Below them: what we could not confirm, and the training and help listings. The hub, the
  nationwide page, every state page and every business listing link to it. Added November 27, 2026 from a widely
  shared list of 12 veteran business grants; each was read on its own site, and figures the list gave that the
  programs don't publish are under "What we could not confirm".

## How many it serves, and the odds

Shown only when the program publishes the figure, with the page and the year it covers:

- `capacity.served`, `applicants`, `slots`, `waitlist`: the program's own words, figure by figure.
- `odds`: `{"text", "basis"}`. `published` when the program states its acceptance rate or that it funds every
  eligible applicant; `computed` when we divided its published awards by its published applicants (the page says
  "our arithmetic from the program's own figures").
- Nothing published means the listing says "not published by the program". We never estimate.

## Data

`data/opportunities/<st>.json` holds one state's statewide, county and regional programs;
`data/opportunities/national.json` holds programs open in every state (`scope: national`) and ones held in one place
(`scope: travel`). Each listing:

| Field | Meaning |
| --- | --- |
| `id` | `<st>-` or `us-` and a short slug; the page address drops the prefix |
| `name`, `organization`, `summary`, `eligibility`, `how_to_apply` | Plain text, in our words, from the program's page |
| `category` | `benefits`, `money`, `education`, `housing`, `jobs`, `business`, `health`, `recreation`, `tickets`, `events`, `family`, `volunteer` |
| `apply_url`, `phone` | The program's own application page and phone |
| `deadline`, `deadline_date` | The deadline or date in words, and as `YYYY-MM-DD` when there is one |
| `scope`, `state`, `counties`, `regions` | `state`, `county`, `region`, `national` or `travel`; the counties a local program names, or the region when it names none |
| `host` | For a travel program held in a state with a page: `{"state", "counties"}`, so it shows as local there (the Golden Age Games in Cleveland) |
| `location`, `travel`, `cost` | Where it happens, what travel is covered, what it costs |
| `award`, `equity` | Business funding only: what it pays, in the program's words, and `true`, `false` or `null` (not stated) for whether it takes a share of the business. On these listings `deadline_date` is the application deadline, never an event date |
| `invite_only` | `true` when you can't apply directly (you get in through the program's own course or boot camp) |
| `unconfirmed` | A figure or rule shared elsewhere, or conflicting on the program's own pages, that we could not confirm |
| `capacity`, `odds` | See above |
| `source_url`, `source_title`, `checked_on` | The page read and the day |
| `evidence` | The ladder in [MINING.md](MINING.md). Only **A** and **B** are published; **C** (search excerpt only) waits for a full read |
| `status` | `open`, `rolling`, `paused` or `closed`; `closed` is not published |
| `found_via` | `meta_ad_library:<ad id>` when an ad led us to it, `shared_funding_list_<date>` for the business funding list; the details still come from the program's own site |
| `notes` | What the page did not say, conflicts, what to recheck |

Ohio regions (Northwest, Northeast, Central, Southwest, Southeast) are in `scripts/build_opportunities.py`; they order
programs, they are not official boundaries.

## Facebook and Instagram ads

The public [Meta Ad Library](https://www.facebook.com/ads/library/) opens without signing in and shows every active
ad for a search term. It is read in a browser (it loads by script) and logged as a `manual` source in
`data/mining/sources.json`. An ad is a lead (evidence E): we find the organization's own website by search, never
through the ad, read the program page and only then list it, with `found_via` naming the ad. Each pass's outcomes go
in `data/mining/opportunity-leads/meta-ad-library-<date>.json`: ads reviewed, how many were programs, commercial
or lead generation, and for each program ad whether it was listed, already covered, held or out of scope.

First pass, November 27, 2026: 466 ads across 20 search terms (Ohio cities, Honor Flight, stand downs, grants,
scholarships, retreats, job fairs, housing); 42 were about veteran programs and 15 of those led to 17 listings. Most of
the rest were for-profit schools, lenders and lead-generation forms, which are never listed.

## Rebuild and check

```
python3 scripts/build_public.py         # writes opportunities/, assets/opportunities.js, the state links, county blocks and sitemap
python3 tests/opportunities.py          # data rules, published-only figures, pages, links, sitemap
node tests/opportunities.cjs            # the county and kind-of-help picker (jsdom)
```

To add a state: write `data/opportunities/<st>.json` (same fields), add its regions to `REGIONS` if it has local
programs, rebuild. Its guide page then links to its own page instead of the nationwide one.

## When a date passes

A listing's `deadline_date` is the date its page shows. Once that date passes, a listing still marked `open` would
sit on its page as current, so:

- **A one-off event** (one date, or this year's run of a yearly event): set `status` to `closed`. It stays in the data
  with its date and a note, and its page is no longer built. The build does not delete pages, so remove the old
  `opportunities/<st>/<slug>.html` (`tests/opportunities.py` fails while it is there).
- **A series** whose page already listed later dates: drop the passed dates from `deadline` and move `deadline_date`
  to the next date listed.
- **A round, cycle or filing deadline that passed** with no next date in the data: set `status` to `paused` and
  `deadline_date` to `null`, and say in `deadline` when it closed and where to look for the next round. A scholarship
  that takes applications term by term stays `open` with its recurring term deadlines in `deadline` and
  `deadline_date` cleared until a fresh read dates the next one.
- Never add a date the program's page did not give, and leave `checked_on` alone: these changes are not a re-read.
  Say in `notes` what changed and when.

Between those hand updates the build guards the pages itself: any listing whose `deadline_date` is before the newest
`checked_on` in the data gets a "This date has passed" line on its card, and a funding round past its deadline is shown
as between rounds ("Last round closed ..."), never as open. Nothing is hidden or deleted by this.

`scripts/check_schedule_freshness.py`, which writes the weekly freshness issue (`.github/workflows/schedule-freshness.yml`),
lists every listing not marked `closed` whose `deadline_date` has passed; `tests/freshness.py` covers it.

December 8, 2026: 21 listings were still `open` after their own date. Closed: the Fort Smith Honors Ride and the VHSO
Holiday Gift and Toy Shop (Arkansas), KANSASWORKS Veteran Connection, the two December DVS outreach days in New York,
the December ODVA advisory committee meeting and town hall, and the Pearl Harbor Day ceremonies at Patriots Point and
the Virginia War Memorial. Moved to the next date already on their page: Operation Veteran Services (Anderson), Shelby
County's doughnuts with the CVSO, Wednesday's at WorkOne, the Massachusetts Women Veterans Network, WDVA's VTSC
workshops, the NMDVS Mobile Outreach Vehicle and Oregon National Guard State Tuition Assistance (March 1, 2027).
Paused: Texas Fund for Veterans' Assistance grants, Microsoft Software & Systems Academy, Warrior Expeditions and
West Virginia's homestead exemption. Term date cleared: the Iowa National Guard Service Scholarship and Idaho's Armed
Forces and Public Safety Officer Dependent Scholarship. No page was re-read; the paused and cleared listings need a
fresh read to date their next round.

## Next states

Ranked November 27, 2026 by how completely each state publishes its own programs on one official page or guide:
Pennsylvania and Michigan (done), New Jersey, Georgia and Florida (done November 28, 2026: 45, 40 and 45 listings, each
read on the program's own official page), West Virginia, Kentucky, Tennessee, Illinois and Indiana (done November 29,
2026: 39, 45, 42, 44 and 43 listings, each read on the program's own official page), Texas, California, Virginia, North
Carolina and New York (done November 29, 2026: 40, 35, 33, 32 and 42 listings, chosen next for their large veteran
populations), Arizona, Washington and South Carolina (done November 29, 2026: 31, 45 and 43 listings), Missouri,
Colorado and Alabama (done November 29, 2026: 43, 38 and 44 listings), Maryland, Wisconsin, Minnesota, Oklahoma,
Oregon and Louisiana (done November 29, 2026: 41, 41, 45, 40, 42 and 38 listings), Massachusetts, Nevada and
Arkansas (done November 29, 2026: 37, 41 and 35 listings), Iowa, Connecticut and Kansas (done November 29, 2026: 25,
35 and 24 listings), Mississippi, New Mexico and Utah (done November 29, 2026: 39, 45 and 44 listings), Idaho,
Nebraska and Maine (done November 29, 2026: 34, 43 and 32 listings), New Hampshire, Hawaii and Montana (done November
29, 2026: 35, 32 and 37 listings), Alaska, Delaware and South Dakota (done November 29, 2026: 33, 33 and 42
listings), Rhode Island, North Dakota and Wyoming (done November 29, 2026: 33, 39 and 33 listings), Vermont and the District
of Columbia (done November 29, 2026: 30 and 30 listings). All 50 states and the District are done. Next: fill the
gaps listed under "Still to check", thinnest states first (Iowa, Kansas, Vermont, the District of Columbia), and
re-read each listing before its dated deadline passes.

## Still to check

- Ohio's controlled hunts for hunters with mobility impairments: ohiodnr.gov and wildohio.gov refused every read.
  The Cuyahoga County homeless stand down (no 2026 or 2027 date or eligibility published) and Delaware County's
  visiting-veterans volunteer program (described only in a flyer image) wait for a readable page.
- Ad leads not yet read on their own sites: Warrior Bonfire Program, America's Warrior Partnership, the USAA and Alamo
  Bowl spouse scholarship, and 75th Ranger Adaptive Sports. The Semper Fi Buckeye Foundation is held until it runs its
  first experience (planned for 2027).
- Ohio programs rarely publish how many they serve; only 3 of 77 Ohio listings carry a figure.
- Texas: the Texas Veterans Commission site (tvc.texas.gov) refused every automated read, so the Hazlewood Act
  tuition exemption, TVC claims help, employment services, the Veteran Entrepreneur Program and the Military Veteran
  Peer Network are not listed yet; the Fund for Veterans' Assistance dates come from the Governor's release. Whether
  the TWU Veteran Entrepreneur Grant is open to men needs TWU's answer (its FAQ and guidelines disagree).
- California: almost every calvet.ca.gov page failed its robots check, so the eight Veterans Homes share one listing
  and the CalVet cemeteries, transition and women veterans programs wait for a readable page. Virginia: most DVS
  program pages would not load, so seven listings rest on DVS's own service overview (revised September 2024).
- Arizona: the ADVS home pages, Game and Fish veteran licenses and ADOT veteran plates and license designation could
  not be read, so they are not listed yet; the four veterans homes share one listing (no rates or admission rules),
  and the Military Family Relief Fund and Veterans' Donation Fund pages are dated (2018 and 2015), so both say to
  confirm with ADVS. Washington: the King, Thurston and Pierce county veterans program pages would not load, and
  Revenue's two pages disagree on the rating needed for the disabled veteran property tax exemption (80% and 40%).
  South Carolina: Greenville and Charleston county veterans pages and SCDOR's military page would not load; the
  military retirement income exemption rests on SCDVA's benefits booklet, and the booklet's home phones differ from
  SCDVA's live homes page (the live page is used).
- Missouri: the state's service-disabled veteran business page would not load, so there is no business listing, and
  MVC's events calendar is an embedded calendar with nothing readable. Colorado: Dependents Tuition Assistance and
  in-state tuition for veterans wait for a readable Higher Education page; the county listings come from the Division's
  FY2027 Veterans Assistance Grant list, and the nonprofit grantees on it wait until their own sites are read.
  Alabama: about 18 listings (plates, tax items, licenses, tuition waivers, job preference) rest on ADVA's 2026
  "Alabama Laws Affecting Veterans" booklet because the Revenue, ALEA and Outdoor Alabama pages do not describe them;
  the Adkins home reopened to residents September 30, 2026 after its April 2025 fire, so call before applying.
- Maryland: Calvert and Harford county veteran tax credit pages would not load; disabled veteran plates follow the
  MVA (free from 50%), not the department's page (100% only). Wisconsin: Milwaukee, Dane and Marathon county veterans
  pages and Revenue's military tax page would not load; the veterans homes follow their own admissions pages (no
  residency rule since 2013). Minnesota: no veteran license designation or plate page with veteran content could be
  read; home phones follow the admissions page where MDVA pages differ.
- Oklahoma: no page was found for the Oklahoma Veterans Financial Assistance Program or the Regents' veteran tuition
  waivers, and the military retirement exemption and park admission rest on ODVA's benefits page; hunting and fishing
  follow the Wildlife Department's fees, not ODVA's summary. Oregon: the service-disabled veteran business
  certification page refused automated reads; the veterans homes' daily rates are dated January 1, 2023. Louisiana:
  LaVetCorps rests on LDVA's 2026-2027 guidebook (no web page), and Title 29 follows LDVA's eligibility sheet (90 to
  100% rating) where its main page reads more broadly.
- Massachusetts runs veterans services by city and town, so county scope is used only for local providers; the
  property tax residency rule follows the Revenue guide (2 years) where the veterans office page says 5, and the
  North Shore Veterans Outreach Center site would not load. Nevada: the Wildlife, DMV and Office of the Military
  sites refused automated reads, so license terms come from NDVS pages and the Guard's state programs are not listed.
  Arkansas: the dependents' scholarship follows ADHE's current name and rules (Arkansas Heroes Scholarship), and the
  disabled veteran camping discount rests on ADVA's state benefits page.
- Iowa and Kansas are thinner. Iowa: IDVA's state benefits page shows program headings only, so the Children of
  Fallen Service Members scholarship, Operation Recognition, funeral honors reimbursement, War Orphans and the DNR
  veteran lifetime license wait for a readable page, and no county program could be verified. Kansas: the Office of
  Veterans Services site loads its links by script, so the Fort Dodge and Winfield homes and the cemeteries are
  listed from its facility directory only (no eligibility or cost), and the license designation, military retirement
  exemption and park discounts were not reached. Connecticut: the Soldiers', Sailors' and Marines' Fund site would
  not load, and state job veterans' preference had only a staging page.
- Mississippi: six listings rest on MSVA's 2024-2025 benefits guidebook, MDWFP's license and season PDFs refused
  automated reads, and the homestead exemption age follows the 2026 law (85) where Revenue's main page still says 90.
  New Mexico: the NMDVS event pages would not load, and the 2026 property tax exemption for 10 to 90% ratings was
  not on a page that could be read, so that listing says to ask. Utah: the disabled veteran property tax maximum
  follows the Tax Commission's Pub 36 ($535,459) where UDVMA's pages give older figures.
- Idaho: the Fish and Game military licenses page and the DOPL licensing page would not load. The disabled veteran
  big game tag follows Fish and Game (hunts with fewer than 10 tags excluded), and Gold Star plates follow ITD.
  Nebraska: the Douglas County veterans office and veterans treatment court pages would not load. The veterans homes'
  combined waitlist PDF is linked in notes because its numbers could not be tied to each home, and the CDL skills
  waiver follows DMV (24 months). Maine: the state benefits guide PDF failed, so the 2023 Legislature volume was used,
  the Marine Resources license pages failed, and no Military Family Relief Fund or Guard tuition page was found.
- New Hampshire: the Veterans Home site, Fish and Game licensing pages, NHES veteran pages and the professional
  licensing office would not load, so the DMV, Fish and Game and state park listings rest on the DMAVS benefits page
  and the statutes. Where DMAVS and the statute differ (the disability tax credit up to $5,000, the 100% permanent
  and total home exemption, the War on Terror bonus medals), the listing follows the statute. Hawaii: no Maui County
  or Hawaii County disabled veteran property tax exemption could be confirmed, the UH veterans pages and OVS events
  page would not load, and the Akaka home is listed as an interest list because its own site gives no opening date.
  Montana: no events are listed because the division's calendars are embedded, the state hiring preference listing
  rests on a rule copy last amended in 2003, and the county burial allowance follows the statute over DLI's page.
- Alaska: no borough property tax page could be read (Anchorage, Kenai, Mat-Su, Fairbanks, Juneau), so the disabled
  veteran exemption is one statewide listing from the State Assessor FAQ. The ferry discount and dependent tuition
  waiver rest on Office of Veterans Affairs pages, and the land discount follows DNR (25%) over OVA (20%). Delaware:
  seven listings rest on the Office of Veterans Services benefits page because the running agency's page was not
  read, the Veterans Home bed count follows the home (144) over OVS (150), and UD, DSU and Delaware Tech tuition were
  not checked. South Dakota: individual county veterans office pages were not read, and the lifetime park license
  follows GFP, which also covers POWs and Purple Heart recipients.
- Rhode Island: the vets.ri.gov benefits and calendar pages, DEM's hunting and fishing license pages, DLT's veterans
  page and URI's veterans page would not load, many listings rest on undated vets.ri.gov program pages, and Taxation
  had no text on the military retirement exclusion. North Dakota: NDDVA's events calendar is hosted off the state's
  domain, so no events are listed, and veterans' preference follows NDDVA (180 days of active duty, no wartime test)
  over Job Service. Wyoming: the UW veterans pages and Sweetwater County's Tri-County Veterans Services page would not
  load, the combat veteran tuition listings rest on Casper College and the state form, and the property tax
  exemption follows the Department of Revenue ($6,000) over the Military Department ($3,000).
- Vermont: the Fish and Wildlife license pages, the Department of Taxes veteran pages and the National Guard outreach
  pages would not load, so five listings rest on the statutes, and the Vietnam-era state pay listing says to confirm
  claims are still paid. The Vermont Veterans Fund grant round is listed as paused because no dates could be read.
  District of Columbia: no veterans treatment court page could be read, MOVA's events list was empty, and the
  homestead deduction's income test follows MOVA, which runs the application, over OTR's tax year.
- Texas, California, Virginia, North Carolina and New York conflicts are noted on each listing. Examples: Virginia's
  military retirement subtraction (Tax Tips page $30,000, FAQ $40,000 for 2025 on); New York's Veterans Tuition Award
  (DVS lists only combat and expeditionary service, HESC also accepts four years of active duty); North Carolina's
  Kernersville home phone (two numbers on NCDMVA pages); California's property tax amounts (BOE shows 2018 examples,
  the 2026 figures come from San Mateo County's assessor).
- New Jersey, Georgia and Florida sources that disagree are noted on each listing. The main ones: New Jersey's $250
  property tax deduction (Division of Taxation needs only honorable active service; NJ DVA's Gold Star page still says
  wartime service) and the Veterans Tuition Credit residency rule (two years on the benefits page, one on the form);
  Georgia's disabled veteran homestead amount (Revenue $126,526, GDVS $121,812 for 2025) and the veterans lifetime
  license age (DNR 18 to 49, GDVS 16 to 49); Florida's free disabled veteran hunting and fishing license (FWC says a
  50% rating, the 2025 guide says 100%) and whether the Florida Veterans Foundation dental program is taking
  applications. Florida's 2026 benefits guide PDF would not load, so Florida listings rely on each agency's page plus
  the 2025 guide.
- Held for a readable official page: New Jersey's free state park entry for veterans (only bills found), Bringing
  Veterans Home and the NJ Military Veterans Families Resource Guide (would not load); Georgia's veteran emergency
  financial assistance (aggregator sites only) and any dated 2027 Georgia stand down; Florida's Governor's Challenge
  and the Tallahassee and Jacksonville stand downs (no current dates).
- West Virginia, Kentucky, Tennessee, Illinois and Indiana conflicts are noted on each listing. The main ones:
  Kentucky's homestead exemption (Revenue $49,100 for 2025-2026, KDVA still $40,500); Tennessee's surviving spouse
  property tax cap (TDVS $100,000, Comptroller $175,000) and Helping Heroes spring deadline (TSAC rules Feb 1, THEC
  March 1); Illinois's 70% disabled veterans homestead (Revenue: first $250,000 exempt; the Attorney General's guide:
  fully exempt); Indiana's disabled veteran property tax (new 100% deduction and credits on the June 2026 DLGF FAQ,
  old deductions still on IDVA's summary pages); West Virginia's in-state tuition rule (WVDVA's three-year wording
  vs WVU's current rule).
- Held for a readable official page or a current date: the Illinois Warrior Assistance Program (its site would not
  load), Illinois Secretary of State plate pages (block automated reading), Tennessee State Parks veterans pages and
  the TDVS state veterans homes page (would not load), West Virginia's Charles Calvin Rogers nursing facility (under
  construction), and 2027 stand downs in all five states (none dated yet).
- Business funding between rounds (Veteran Shark Tank, Founders First, VetsinTech, Clemson, Women Veterans Giving,
  Farmer Veteran Coalition, TWU, Warrior Rising): recheck for next-round dates; Rice's 2027 application deadline is
  not published yet.

December 19, 2026: 27 listings were still open or rolling after their own date. Moved to the next date already on
their page: Wednesdays at WorkOne, the Bemidji State Military Appreciation Games (women's game), NJ military retirement
transition seminars, the Legal Aid Society Operation Stand Down clinic and WDVA's VTSC workshops. Date cleared with a
note: the NMDVS Mobile Outreach Vehicle, SC National Guard College Assistance Program (fall window kept), the UNLV
Military and Veteran Services Center and the Massachusetts Women Veterans Network. Paused: the ADVA Veterans
Well-Being Grant, the Hiring Our Heroes small business grant and the Pennsylvania Veterans Trust Fund grants. The
15 one-day events left (December 8 to 15, 2026) were then closed the same day on the owner's direction ("take down
everything that's passed") and their pages removed: the DC VA mobile food pantry, the 287th Army Band holiday concerts,
the Delaware Commission of Veterans Affairs December meeting and the Brecknock Park mobile food bank (Delaware), the
Idaho State Veterans Cemetery wreath laying, the Wreaths Across America ceremony at the Kentucky State House, the NC
Military Hall of Firsts ceremony, the Northern NJ / Bergen County Stand Down and the Reserve and Guard transition
workshop (New Jersey), Nevada's dementia webinar, the Delaware County toy drive and Callsign ECHO (Ohio), the Bexar
County benefits workshop (Texas), and Highly Decorated at Snowbird and the veteran-owned business holiday market
(Utah). Passed dates were also dropped from the text of the NMDVS Mobile Outreach Vehicle, the Massachusetts Women
Veterans Network, Veteran Shark Tank and the We Defy athlete scholarship. An old link to a removed page lands on
404.html, which points it at that state's current list. `tests/opportunities.py` now fails when any published listing
is dated before the newest `checked_on` in the data, so a passed date cannot sit on a page again.
