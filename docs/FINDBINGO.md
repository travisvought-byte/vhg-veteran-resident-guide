# FindBingo.org

FindBingo.org is the multi-state bingo finder. Players type a ZIP code (or pick a state) and see
bingo near them, closest first. It covers Michigan, Texas, Virginia, Missouri, Indiana, Mississippi, Montana
and New Mexico with state data, serves the Ohio Bingo
Finder at findbingo.org/ohio/, and lists organizer-published games in Pennsylvania, New York, Florida,
Utah, Kentucky and West Virginia ("starter" states). States without a list yet say so plainly. Every
listing has a "Report a change" email link, and every state has a free way for halls to send game times.

Started November 15, 2026, at Travis's direction: one national finder, neighboring states first.

## How it is built

| Piece | Where |
| --- | --- |
| State facts, regulators and sources | `data/public/bingo-states.json` |
| Michigan weekly bingo (venues, days, licensed hours) | `data/public/michigan-weekly-bingo.json` |
| Texas bingo halls (halls, phone, licensed days and times) | `data/public/texas-bingo-halls.json`, rebuilt by `scripts/read_texas_locator.py` then `scripts/import_texas_bingo.py` |
| Virginia bingo sessions (halls, days, doors-open and doors-close times) | `data/public/virginia-bingo-sessions.json`, rebuilt by `scripts/import_virginia_bingo.py` |
| Missouri bingo games (halls, phone, day, start time, weeks of the month) | `data/public/missouri-bingo-sessions.json`, rebuilt by `scripts/read_missouri_finder.py` then `scripts/import_missouri_bingo.py` |
| Wisconsin bingo games (place, groups, day, start time, weeks of the month) | `data/public/wisconsin-bingo-sessions.json`, rebuilt by `scripts/import_wisconsin_bingo.py` from the state's occasion search, read in a browser |
| Indiana groups with a current license that allows bingo | `data/public/indiana-bingo-licenses.json` |
| Mississippi halls licensed for bingo | `data/public/mississippi-bingo-licenses.json`, rebuilt by `scripts/import_mississippi_bingo.py` |
| Montana places with a live bingo permit | `data/public/montana-bingo-permits.json`, rebuilt by `scripts/import_montana_bingo.py` |
| New Mexico groups licensed for bingo, raffles or pull-tabs | `data/public/new-mexico-bingo-licenses.json`, rebuilt by `scripts/import_new_mexico_bingo.py` |
| ZIP code points the centroid file lacks | `data/public/zip-points-supplement.json` |
| Page template | `templates/findbingo/index.html` |
| Generator and validation | `scripts/findbingo_site.py` (run by `scripts/build_public.py`) |
| Generated site | `findbingo-site/index.html`, `data.json`, `zips.json`, and one page per state (`michigan/index.html` and so on) |
| Tests | `tests/findbingo.cjs` (part of `npm test`) |

`findbingo-site/index.html` is the whole page; it loads `data.json` and `zips.json` from beside
itself. The build writes the same three files to `bingo-site/findbingo/`. The Ohio-Bingo repository
mirrors `bingo-site/` every three hours, and **Cloudflare serves findbingo.org from the `findbingo`
folder of the Ohio-Bingo repository** (see "The domain" below), so list updates reach findbingo.org
within a few hours of a merge. A preview copy also runs on the Wix
site **Find Bingo** (site ID `9b3c0c21-b49d-45fa-9cb7-26a1a440afdf`); it reads the lists from
https://guide.vethomeguard.org/findbingo-site/. Upload `index.html` to Wix again
only when the page itself changes. Because the Wix page reads the lists from `main`, a page change
that needs new data (a new state, for example) shows only after its pull request merges; until then
the page hides state buttons the loaded data does not have.

**State pages (added November 16, 2026).** The finder draws its lists with JavaScript, so search engines
saw one page with no listings. Each covered state (except Ohio, whose page is the Ohio finder at /ohio/) now
also has a plain page, for example https://www.findbingo.org/michigan/, with its own title, description,
canonical address and heading, a ZIP search box that opens the finder, and every listing written out as
HTML by county with "Jump to your county" links. Indiana's page lists licenses current on the lists' date.
The home page's state buttons link to these pages (with the lists loaded, the finder still shows the state
in place), they are in `sitemap.xml`, and short addresses such as findbingo.org/mi or /FL forward to them
(`_redirects`). The home page carries WebSite markup naming Veteran Home Guardians as publisher; state
pages carry breadcrumb markup. Event markup is on the hall pages (one Event per game date) and the town and day pages, for weekly games only.

**No counts.** Travis's rule (November 16, 2026): never state how many halls, places, groups or counties
are listed, anywhere on the site. `tests/findbingo.cjs` checks the state pages and the finder's wording.

Ohio data is not copied into the national page. Ohio searches hand off to https://www.findbingo.org/ohio/
with the same ZIP code and distance, so Ohio has one source of truth.

## Few or no games nearby (added December 19, 2026)

Visit counts (November 19 to December 19, 2026) showed people searching ZIP codes in states with short lists (California,
Florida, Illinois, Pennsylvania, Minnesota, Georgia, Colorado, New Jersey) and getting nothing, or very little, back. The
finder no longer stops there:

- **The closest games anyway.** With no game in range, "The closest bingo we know of" lists up to six listed games
  within 250 miles, nearest first, after the state's card (who licenses bingo there and how to send game times). With
  one to four games in range, "A little farther away" adds up to four more within 150 miles. Where licensed groups
  without game days are in range (Indiana, Montana, Mississippi, New Mexico), the heading reads "The closest bingo with
  posted game days".
- **One tap to widen.** A note under the heading says how far the closest game is (when none is in range) and offers
  "Search within 50 miles" / "Search within 100 miles", only for distances that find more games. With a day picked and
  games in range on other days, it offers "Show games on any day". Each tap counts as a search event
  (`search/bingo-zip/widen/<miles>` or `widen/any-day`).
- **Pages for this area.** "More bingo pages for this area" links the home state's page and the pages of states within
  60 miles (Ohio's goes to the Ohio finder). Ohio ZIP codes still hand off to the Ohio finder alone.
- **State lists for starter states.** Where a starter state publishes its own list or licensee lookup (Alaska, D.C.,
  Idaho, Kansas, Louisiana, Maine, North Dakota, Washington), its card now leads with that list, as the no-list states do.
- Distances only, never a count of places (the no-counts rule). `tests/findbingo.cjs` checks Key West, Denver, Atlanta
  on a Monday, Philadelphia and an Ohio ZIP.

**The Ohio finder (findbingo.org/ohio/) got the same help the same day** (`scripts/bingo_edition.py`):

- With fewer than five places in range, "The closest places we know of" (none in range) or "A little farther away" lists
  the nearest ones beyond the distance, and a box under the count says how far the closest is and offers "Search within
  N miles" for the next distances that find more, "Show any day and time" and "Clear the county and name search" when
  those filters hide places in range. Each tap counts as `search/ohio-zip/widen/...`.
- **No counts on the Ohio finder either** (Travis, December 19, 2026: "Take them out"). The line above the list says what
  and where, not how many ("Bingo within 25 miles of 43334 · closest first", "Nothing listed yet within 10 miles of ...",
  "Places with published schedules or senior-center details"); the section headings are "Bingo" and "Senior Centers"
  with no number; halls without posted game times are offered as "More bingo halls in this area haven't posted game
  times yet. Show them too". `tests/bingo.cjs` counts the cards itself and checks the page shows no count.
- A ZIP code outside Ohio (the finder reads neighboring states' ZIP codes too) gets a link to the national finder with
  the same ZIP; a short list in Ohio gets "Near a state line? See bingo in nearby states on Find Bingo".
- "Bingo this weekend" joins the quick searches and the day menu (the coming Saturday and Sunday; just Sunday on a
  Sunday). Quick searches now filter in place, keep the ZIP code and show which one is on.
- "Next game" reads "Today, ..." or "Tomorrow, ..." when it is.
- **Calendar buttons** ("Add Saturday's game to my calendar", Google Calendar) appear only on weekly games whose
  wording leaves no doubt: `scripts/bingo_calendar.py` reads the first-game time from the schedule sentence and gives
  none for monthly or listed-date games, skipped dates, end dates, older or secondhand sources, hedged wording ("not
  every", "about", "call for", "holiday"...) or more than one possible start time. Doors, kitchen and sales times are
  not game times. `tests/bingo.cjs` checks it.

## Calendar, share and quick days (added December 19, 2026)

Event finders (Eventbrite, Meetup, Google's event results) let people save and pass on a game in one tap. Find Bingo
cards now do the same, from what each listing already says:

- **Add to my calendar.** A card whose game runs every week (no schedule note, so no "some weeks" pattern) and has a
  posted start time gets "Add <weekday>'s game to my calendar": a calendar file made on the device for the next game
  (repeating weekly; an end time only where the list gives one; the place, address, phone, and "call ahead") and a
  "Google Calendar ↗" link with the same details. No price, no invented end time. Games that skip weeks get no button.
- **Share this game.** Every listing card: the device's share menu, or the link copied, pointing at the card (`#id`).
- **Where.** `templates/findbingo/card-actions.js`, written into the finder (after each search) and into every state,
  town and day page, Ohio's town and day pages included (`CARD_ACTIONS`). The cards carry `data-start` and `data-end` on
  weekly sessions for it. GoatCounter events: `search/bingo-card/calendar`, `google-calendar`, `share`. The privacy
  page says what each sends (`privacy/#calendar`).
- **Quick days.** Above the filters: Any day, Today, Tomorrow, This weekend (Saturday and Sunday; `day=weekend`), as
  buttons with `aria-pressed`, beside the existing "Which day?" list.
- The Ohio finder (findbingo.org/ohio/, built from the guide's `bingo.html` by `scripts/bingo_site.py`) gets Share on every
  card; the script watches the list and adds buttons after each search. It has no calendar button yet, because its
  cards do not carry one posted weekly start time per day (its town and day pages do).
- A shared finder link (`?zip=...#listing-id`) opens on that card once the list loads, outlined in gold.

## Next game, soonest first, closest to me and "search this area" (added December 19, 2026)

Visits (November 19 to December 19, 2026) put the state pages first (Virginia, Michigan, Pennsylvania, Missouri) and Ohio's
Youngstown town page. Event finders (Eventbrite, Meetup, Google's local results) and the state lookups (Texas, Missouri,
Virginia) answer "what's on next, near me?" first; Find Bingo now does too, from what each listing already says:

- **"Next game" on each card.** A weekly game with a posted start time reads "Next game: Today, 7 p.m.", "Tomorrow, ..."
  or "On now, started 6 p.m." (on until its end time, or three hours after it starts); a weekly day with no time reads
  "Next bingo day: ...". Games that skip weeks or come from a monthly or "usual days" source (Virginia's directory, the
  starter states, Missouri and Wisconsin patterns) keep "Usual bingo days" and get no date, as before. On the finder
  (`nextSlot`, `nextWords` in `templates/findbingo/index.html`) and on state, town and day pages
  (`templates/findbingo/list-tools.js`, `LIST_TOOLS`).
- **Coming up next** (state and town pages): the soonest weekly games with a posted start time, each linking to its
  card. Hidden where no game qualifies (Virginia and the starter states), so no date is ever promised.
- **Order the list** (state, town and day pages): By county / By name / By town, "Soonest first" (day by day from today,
  by usual days, with a note that some games skip dates) and "Closest to me" (only after the browser shares a location;
  distance worked out on the device from each card's pin; never sent; privacy page `#closest`). County and town jump
  links put the usual order back. Today's link in "Bingo by day" is tagged Today. GoatCounter: `bingo-list/sort/...`,
  `bingo-list/up-next`.
- **Finder order.** "Order: Closest first / Next game first" (By county on a state view), kept in the address as
  `sort=soon`; GoatCounter `bingo-zip/sort/...`.
- **Search this area.** Once the visitor moves the map (drag, zoom, wheel, pinch or keys; never the page's own moves),
  the map offers "Search this area" on the finder and the Ohio finder (searches the ZIP code nearest the map's middle)
  and "List only the places in this map area" on state, town and day pages (cards outside the view and empty county
  sections step aside; every pin stays; "Show the whole list again"). `place_map.box(..., area=...)`,
  `assets/map/place-map.js`.
- Tests: `tests/findbingo.cjs` (cards, Coming up next, the order buttons with a fake clock and location, the finder's
  `sort=soon`), `tests/place-map.cjs` (search this area on a state page and the Ohio finder).

## Right distances in big cities, pins on street addresses (added December 19, 2026)

The ZIP centroid file (GeoNames via Midwire) gives about 9,000 ZIP codes a point shared with two or more others, nearly
4,800 of them in metro groups of 20 or more with one county-wide point: all of Los
Angeles sat at one spot near Torrance (452 ZIP codes), all of Houston at another, and the same for Chicago, Phoenix, Dallas,
San Diego, El Paso and D.C. A Beverly Hills search measured miles from Torrance, and listings outside Ohio were pinned at
the middle of their ZIP code. Two U.S. Census Bureau sources fix both, read in GitHub Actions
(`.github/workflows/geocode-findbingo.yml`, Mondays or by hand), because census.gov is not reachable from every machine:

- **Metro ZIP points** (`scripts/import_zcta_points.py` → `data/public/zcta-points.json`): the Census ZCTA Gazetteer's
  internal point for each ZIP code whose centroid is shared by three or more ZIP codes, with the file's address, SHA-256
  and read date. `scripts/zip_points.py` (`fix`) swaps them in for zips.json and for the Ohio finder (`bingo_edition.py`).
  Census data is public domain; the footer credits it once the file exists.
- **Street addresses** (`scripts/geocode_findbingo.py` → `data/public/findbingo-geocodes.json`, the same form as
  `ohio-bingo-geocodes.json`): Census Geocoder matches for listings outside Ohio, kept only in the listing's own state and
  within 80 miles of its ZIP code. `data.json` gives those listings `point` ([lat, lon]); the finder measures miles from it
  and pins it there; the state, town and day pages pin it there too. Unmatched addresses keep the ZIP code point and are
  listed under `unmatched` with the date tried.
- The workflow rebuilds, runs `--check`, `validate_public.py`, `tests/zip_points.py` and the Find Bingo and Ohio finder
  tests, then commits to the branch it runs on (`main` on the Monday schedule; the geocode-bingo pattern). With
  `data_only`, it commits only the two data files, to review and fix tests on a branch first (how the first data landed,
  December 19, 2026: 3,411 ZCTA points; 1,647 of 1,883 addresses matched). `tests/zip_points.py` (in Validate) checks
  the swap rule and that every street point reaches `data.json`.

## Town pages and Event markup (added November 26, 2026)

Travis's direction (November 26, 2026): lean into Find Bingo, his best site on Google. Search Console showed people
searching "bingo near me", "bingo tonight", a weekday ("bingo tuesday night near me") and a hall plus its town.

- **Town pages.** Every town outside Ohio with at least three listings (`CITY_MIN`) gets a page such as
  https://www.findbingo.org/texas/san-antonio/: the ZIP box, the week chart for the town, "day by day" (each weekday,
  the places with a game and their hours, linking to the listing), every listing in the town, links to the state's
  other town pages and back to the state. Fewer than three would be a thin page, so those towns stay on the state page.
  State pages have a "Bingo by town" list. Town pages are in `sitemap.xml` (`indexed_city_pages`), carry breadcrumb
  markup and follow the no-counts rule. Built by `city_groups`, `_city_page` and `_towns_nav` in `scripts/findbingo_site.py`.
- **Event markup** (`game_events`) is written only for games that run every week: no schedule note on the listing
  and no label such as "Some Fridays" or "First Saturday of the month" on the session. It holds only what the list
  says: the place and its address, the group that runs the game, the weekday and hours (`eventSchedule`). No price,
  because the lists do not give one. The page never holds a fixed date: `EVENT_DATES_LD` fills `startDate` (and
  `endDate`) in the browser with the next listed weekday, as local time at the hall, so the date is never stale.
  Games that run only some weeks get no markup.
- `tests/findbingo.cjs` checks every town page (sitemap, canonical, title and description limits, no counts, at least
  three listings, day-by-day list, links, visit counter, the state page's link) and every Event (address, organizer,
  weekday, no fixed date or price, points at a listing on the page), and runs the date script.

## Hall pages (added December 20, 2026)

Find Bingo is the family's busiest site and search sends about a third of its visits. Google shows event results only for
"pages that focus on a single event", and "each event MUST have a unique URL (a leaf page) and markup on that URL"
([Google's event structured data guide](https://developers.google.com/search/docs/appearance/structured-data/event), read
December 20, 2026). Town and day pages list many games, so every place now has its own page.

- **Which places.** Every listing with game days: every national listing (`load_venues`) and every Ohio record a town page
  could list (`ohio_venues`: games and senior centers with bingo, and licensed halls with weekdays on their license). Licensed
  groups with no game days (Indiana, Mississippi, Montana, New Mexico) stay on their state pages.
- **Address.** `state/town/place/`, for example https://www.findbingo.org/michigan/mikado/mikado-township-hall/ and
  https://www.findbingo.org/ohio/marengo/american-legion-post-710/ (`hall_paths`). The place part is the name; two places of
  one name in a town add their street. National pages go to both copies like the town pages; Ohio's only to
  `bingo-site/findbingo/ohio/`. A town without a town page still gets the folder; its hall pages link the state page instead.
- **What a page shows** (`_hall_page`): the name, street address and county, Call (the published phone, else a phone
  lookup), Directions (Google Maps directions) and See it on a map, each game the list gives (day; the list's hours, a start
  time alone or "call for time"; the session's label and organizer), Ohio's posted schedule (doors, early birds), price, who
  can come, hours, access and rides where the record holds them, "Next game dates" for weekly games with a posted start, the
  sources with the date checked, Report a change (Ohio: the finder, claim), up to six other places within 40 miles, and links
  to the town page (if any), the state page or the Ohio finder, and the ZIP search. Share and Add to calendar come from
  `card-actions.js` (they now share and save the hall page). The page carries only the CSS rules it uses (`_prune_css`) and
  no map, so it stays light on phones; AdSense loads on the findbingo.org copy as on every page there.
- **Event markup** (`hall_events`): one Event per game date for the next two weeks ("add a separate Event element for each
  performance"), only for weekly games with a posted start time and no "some weeks" label, schedule note, secondhand source
  or state notice, at places whose who-may-come wording names no membership, joining or registration (Google: events that
  need a membership or invitation are ineligible). Each holds `name`, `description`, `startDate` (local time, ISO 8601),
  `endDate` only where the list gives an end, `eventStatus`, `eventAttendanceMode`, `location` (Place with PostalAddress,
  and `geo` only at a street-address point), `organizer` and `url` (the page). No price, image or performer: the lists give
  none. The build dates the events from its own "today" (the newest check date, so `--check` is stable), and
  `HALL_DATES_SCRIPT` moves the visible dates and the markup to the visitor's next two weeks. Town and day pages keep their
  `eventSchedule` markup, now with each game's `url` at its hall page, so a game is one event with one address.
- **Links in.** The name on every results card links the hall page: state, town and day pages in the HTML (`_hall_name`),
  the national finder from `data.json` (`page`), the Ohio finder from `FB_HALLS` (read by the card script).
- **Sitemap.** Every hall page, with `lastmod` from its own listing's check date (`hall_index`, `page_dates`).
- `tests/findbingo-halls.cjs` (part of `npm test`) checks every hall page (address, canonical, title and description
  lengths, phone, source and date, directions and map links, links that work, visit counter, size), every Event against
  the list, the sitemap, the date script, calendar and share, and the links from the finder and the cards.

## Ohio town pages (added November 27, 2026)

Travis's direction (November 27, 2026): Ohio is the core market (findbingo.org/ohio/ is the best page in Search
Console), so Ohio towns get pages like the other states'.

- **Which towns.** Every Ohio town with at least three bingo listings (`CITY_MIN`) gets a page such as
  https://www.findbingo.org/ohio/columbus/, inside the Ohio finder's folder (`bingo-site/findbingo/ohio/<town>/`; only
  that copy has `ohio/`, so `findbingo-site/` has no Ohio town pages). Built by `ohio_venues`, `ohio_town_groups` and
  `_city_page(..., ohio=True)` in `scripts/findbingo_site.py` from the Ohio finder's own records
  (`bingo_edition.ohio_records`), with the same layout, Event markup rules and sitemap entries as the other town pages.
- **What counts as a listing.** Researched games and senior centers with bingo, plus halls on the state's authorized
  bingo list with weekdays on their license. Halls licensed only for set dates (one-off fundraisers) and senior centers
  without bingo stay on the Ohio finder. The town comes from the address (the state's report has no town field; spellings
  in capitals or lower case are merged). The build uses the newest review date as "today", so it gives the same pages
  on any day.
- **Times.** A start time is shown only where the posted schedule gives exactly one game time for that day (doors,
  meals, instant sales and ticket sales are left out). Otherwise the day shows "see the listing for times" and the card
  has the whole posted schedule. Halls with no posted schedule show the days on their state license, never a time.
  Event markup is written only for a weekly game with one posted start time, no "some weeks" or monthly pattern, no
  published end date, and a schedule from the hall or its organizer (not a newspaper or listing site) at a hall with no
  state licensing notice.
- **Links.** The Ohio finder has a plain "Bingo by town" list (`towns_nav` in `scripts/bingo_site.py`); each town page
  links back to the finder (its ZIP box searches the finder), its other towns, and each card's place on the finder
  (`../#id`). Halls update a listing with the finder's form (`../#submit-details`) or claim it at
  https://www.ohiobingo.org/claim.html, as on the finder.
- `tests/findbingo.cjs` checks every Ohio town page (sitemap, canonical, title and description, no counts outside the
  listings, each card is a finder record and links to it, the finder's town list, Event markup only for listings with
  posted times).

## Local causes on Ohio town pages (added November 29, 2026)

Travis's direction (November 29, 2026): promote the nonprofits of Gerald Moore Jr. (Ohio Cannabis Report, Afromaps co-founder) next
to the local bingo where it is logical, so halls and players can back them with a benefit night or part of the charitable
distributions Ohio bingo already makes.

- `data/public/bingo-local-causes.json` lists each cause: name, EIN, `irs` ("501(c)(3)"), `irs_checked` (the day it was found on the
  IRS exempt list), the Ohio towns it serves (`towns`), link, volunteer link, a short summary and its sources. Only registered
  501(c)(3) organizations are added.
- `scripts/bingo_local_causes.py` draws the section "A <town> cause bingo can back" on each named town's page, after the
  listings. Halls that want an introduction email Find Bingo's own address, so the page promises nothing for the nonprofit.
- First entry: Green Environmental Outreach (GEO), Springfield (Gerald is president), on findbingo.org/ohio/springfield/.
- `tests/bingo_local_causes.py` (in the Validate workflow) checks the data and that each town page shows its causes.

## Day pages (added November 27, 2026)

Older players search "bingo tonight", "monday night bingo near me" and "bingo on sunday in <state>". Each state gets a page
per weekday, such as https://www.findbingo.org/texas/monday/ and https://www.findbingo.org/ohio/friday/.

- **Which days.** A state gets a day page when at least three of its listings (`DAY_MIN`) have a game that weekday; fewer
  would be a thin page. Built by `day_groups`, `ohio_day_groups` and `_day_page` in `scripts/findbingo_site.py`. Outside
  Ohio the listings are the state lists (`load_venues`); Ohio's come from the Ohio finder's records (`ohio_venues`) and
  only games with a posted schedule count. Halls known only from Ohio's license list have no game times, so they stay on
  the town pages and the finder, and the Ohio day pages say so with a link to the finder (`../?all=1`).
- **What a day page shows.** The heading ("Monday bingo in Ohio"), a ZIP box that opens the finder on that day's games
  (`day=` in the link; Ohio's searches the Ohio finder), "Bingo by day" links with the current day marked, "Jump to your
  town" when there are more than four towns, the map, then each town A to Z with its listings earliest start first. The
  cards are the town pages' cards (`_venue_html`, `_ohio_card` with `pick=`), showing only that day's games; national
  cards add a line naming the hall's other bingo days, and Ohio cards keep the posted schedule text. A town with its own
  page links to it. Titles read "Monday bingo in Texas: games, times and places | Find Bingo" (shorter forms when that
  passes 70 characters). No counts.
- **Event markup** follows the town pages' rules (`game_events(..., only_day=)`): weekly games with a start time, that
  weekday only, the next date filled in the browser. A game whose town has a town page points its `url` at the town page,
  so the same game is one event with one address on both pages.
- **Links.** Every state page and town page has a "Bingo by day in <state>" row (`_days_nav`) listing only the days with
  a page. The Ohio finder keeps its own "Which day?" filter and adds a plain "Bingo by day" row of links beside "Bingo by
  town" (`days_nav` in `scripts/bingo_site.py`; class `weekdays`, because the submission form already has a `days`
  fieldset). Day pages link back to the state page (or the Ohio finder) and to their town pages. They are in
  `sitemap.xml` (`indexed_day_pages`). National day pages are written to both copies like the town pages; Ohio's only to
  `bingo-site/findbingo/ohio/`. Google AdSense loads on them on findbingo.org as on every other page there.
- `tests/findbingo.cjs` checks that each state has a day page exactly for the weekdays with three or more listings, that
  each page holds exactly those listings (outside Ohio), the card contents, the town order and start-time order, the day
  links on state, town and day pages, the ZIP box, the sitemap, no counts, and each Event (that weekday only, no fixed
  date, pointing at a card on the page), and runs the date script. A town can never take a weekday's address: the
  builder stops if one would.

## Every page speaks to who lands there (added November 23, 2026)

Travis's direction: "Every landing page should be specific to who's there looking for it, so that we seem tailored to
everyone." Each page that search or a link can land someone on has its own title, description, heading, Open Graph tags
and a sentence or two written to that visitor.

- **State pages** read `data/findbingo-landing.json` (`h1`, `title`, `description`, `welcome`) for every state and DC.
  Each is written to that state's likely player and its own law and lists (Florida talks to a retiree looking for a game
  this week and gives the two-days-a-week and 18-and-older limits; Texas leads with the state Bingo Hall Locator; Montana
  says live bingo is run by licensed gambling businesses; states with no list say who to ask). `{towns}` (the most-listed
  towns, up to three), `{days}` (the weekdays with games, such as "every day of the week" or "Tuesday through Friday") and
  `{kinds}` ("halls and senior centers") are filled from the state's own listings at build time, so the words stay true as
  lists change. The welcome is the header's lead; the intro under the ZIP box names who oversees bingo there. The finder
  (ZIP box) is the first thing in every state page's main content.
- **Rules the build enforces** (`validate_landing`, `landing_words`): an entry for every state; every field different on
  every page; titles start with the state's name and "Bingo" and end "| FindBingo.org" (70 characters at most);
  descriptions 165, welcomes 330; every placeholder filled; and no counts (a number followed by halls, places, games and
  so on). Adding a state's listings never needs a copy change, but if a welcome names something the list no longer has
  (Pennsylvania names fire companies, posts and parishes; Washington names Elks and Eagles), update the welcome.
- **Ohio** (findbingo.org/ohio/) takes its title, description, heading and welcome from the same file's `OH` entry
  (`scripts/bingo_site.py`); the guide's own `bingo.html` keeps its wording.
- **Home page:** after the heading, "What brings you here?" offers four big choices that go only to pages that exist:
  Find a game near me (puts the cursor in the ZIP box), I run a bingo hall (`halls/`), I want to learn to play (`how-to-play-bingo/`)
  and My charity wants bingo support (`halls/#partners`, which opens with a paragraph for charities). Two across on phones.
- **Other pages:** the bingo class speaks to a first-timer nervous about the unwritten rules; the halls and advertise pages
  to a hall volunteer or manager trying to fill seats (suppliers and distributors have `halls/#suppliers`); about, privacy
  and terms answer the question that brings people there. Their words live in `scripts/findbingo_site.py`.
- `tests/findbingo.cjs` checks the chooser, that every state page's heading, title, description, welcome and og:title are
  its own, that the finder comes first, and the Ohio, halls, advertise and class wording.

## Privacy, advertising and ad places (added November 19, 2026)

Travis's direction (November 19, 2026): Find Bingo may carry advertising. Listings stay free and can never
be bought; ads are labeled and never decide which games are listed or their order.

- **Privacy** is at https://www.findbingo.org/privacy/ and **Advertise** at https://www.findbingo.org/advertise/.
  Both are built by `scripts/findbingo_site.py` (`PRIVACY`, `ADVERTISE`), linked from every footer (the Ohio
  finder's too) and listed in `sitemap.xml`. If the site's setup changes (another visit counter, an ad network
  goes live, the host changes), update the privacy page in the same pull request.
- **Ads** live in `data/findbingo-ads.json`, an empty list by default. With no ad running, the pages carry no
  ad markup at all. An ad is an object with `slot` (`home`; `state` for every state page; or `state:michigan`
  for one state), `sponsor`, `text` (200 characters at most) and an `https://` `url`; optionally `image` (a file
  under `assets/`, served from `ads/`) with `alt`, and `start` and `end` dates (`YYYY-MM-DD`, Eastern time,
  both days included). A dated ad is written hidden and shown only on its dates by a small script, so a page
  built earlier never shows it on the wrong day. The build refuses two ads that could show in one place at once.
- **Placement.** The home page's ad sits below the search results and state list, before "Run a bingo game?".
  A state page's ad sits after the listings, before "Run a bingo game in ...". Never inside a list of games or
  a card, never above the main content. Ads are left out of printed lists.
- Review every ad before it runs and turn down misleading ones (the Advertise page promises this). Remove an
  ad's entry once it ends; an ad picture removed from the list is not deleted from `findbingo-site/ads/` by the build.

## Google AdSense (added November 27, 2026)

Travis's direction (November 27, 2026): get findbingo.org ready for AdSense, publisher `ca-pub-9220804879239310`.

- **Where.** `adsense()` in `scripts/findbingo_site.py`, run by `scripts/build_public.py` after the other Find Bingo
  steps, puts Google's Auto ads code in the `<head>` of every page in `bingo-site/findbingo/` (the copy Cloudflare
  serves at findbingo.org) except page not found, the print-only Ohio poster, and the privacy, terms and about pages.
  It asks for non-personalized ads before the code loads, as Mobility Talk does. No visible ad slot is added; Google
  places Auto ads. `bingo-site/findbingo/ads.txt` holds the one line
  `google.com, pub-9220804879239310, DIRECT, f08c47fec0942fa0` and is served at https://findbingo.org/ads.txt and
  https://www.findbingo.org/ads.txt.
- **Never on the guide (HARD RULE).** guide.vethomeguard.org runs Google Ad Grants, which forbids AdSense. So the code
  and ads.txt are never in `findbingo-site/` (served at guide.vethomeguard.org/findbingo-site/) or anywhere else the
  guide publishes, and `_config.yml` keeps `bingo-site/` out of the guide's GitHub Pages build. `tests/adsense_scope.py`
  (run in CI) fails if the code or an ads.txt appears anywhere else in the repository or the build, or if `_config.yml`
  stops excluding `bingo-site`.
- The Ohio-Bingo repository also serves its own root at the retired bingo.vethomeguard.org (forwarding pages), and
  GitHub Pages there can serve the mirrored `findbingo/` folder too. AdSense serves ads only on sites approved in the
  AdSense account, so add only findbingo.org there.
- The privacy page says Google AdSense may show ads and set cookies, and that we ask for non-personalized ads. In the
  AdSense account: add findbingo.org, turn on Auto ads with ad labels, and keep ads out of the listings if Auto ads
  places them there (the Advertise page says ads we sell sit apart from the listings).

## Help for halls, state by state (added November 20, 2026)

Travis's direction: the people who run bingo are the ones who need information and advertising, and the
pitch has to match each state's own rules on bingo money.

- **State rules.** A state entry in `bingo-states.json` may carry `halls`: `money` (`must_give`, `may_give` or
  `own`), `money_note`, an optional `ad_note`, and `sources`. `must_give`: Ohio (veteran, fraternal and sporting
  groups must give part of their instant bingo profit to an outside charity, which is what the Veteran Home
  Guardians partnership asks a share of; the build requires Ohio to stay `must_give`) and Indiana (groups with at
  least 90% of receipts from gaming must donate 60% to a non-affiliated qualified recipient; outside Ohio the page
  offers help finding a local partner charity, never the VHG share). `may_give`: Virginia, Minnesota, West Virginia,
  North Dakota (we help find a local partner first). `own`: Kentucky, Michigan, Texas, Missouri, Pennsylvania, New
  York, Florida, Mississippi, New Mexico (the money stays with the group; we never ask for a share). Not yet
  summarized: New Hampshire (no clear rule found on November 21, 2026), Montana (live bingo is run by licensed
  gambling operators under a yearly permit, a different model) and the states without lists. The halls page groups
  states from this data, so adding a state's `halls` updates it. Research and figures are in
  `docs/BINGO-OPPORTUNITY.md`. Check a state's rule from its law or regulator before adding it.
- **State pages.** "Run a bingo game in ..." (`#run-a-game`) keeps the free listing email, then, where the state
  has `halls`, shows "What [state] law says about your bingo money" (`#money-rule`), any ad rule (`#ad-rule`),
  the sources and a "not legal advice" line, and the offer that fits the rule. A state without `halls` makes no
  claim about its rules.
- **https://www.findbingo.org/halls/** (`halls_page` in the generator): "How Find Bingo works for your hall" first
  (`HALL_HOW`, owner direction November 27, 2026, in Travis's words: every game is listed free, for every hall; halls can
  update or claim their listing; a hall can become a community partner by naming Veteran Home Guardians in Ohio, or the
  local partner on its state's page, as a charitable recipient of part of its bingo proceeds; halls that would rather pay
  can ask about a game website, a featured event or advertising help; no prices, no partner benefits), then the three ways
  states treat bingo money, every checked state's rules with sources, links to every other state's
  `#run-a-game`, and a line for suppliers and distributors. Linked from every footer (the Ohio finder's too) and
  in the sitemap.
- **Hall game sites: $100 a month** (`HALL_SITE_PRICE`, owner direction November 20, 2026). We build a game site
  for a hall, host it, and post the updates the hall sends by email or text, for one flat monthly fee; the hall
  can stop any time, and its free listing stays either way. The price appears only on the Advertise page
  (`#hall-site`); state pages and the halls page describe the service and link there.
- The Advertise page now names halls and the groups that run games as the first audience, and labels the
  partnership "Community partner (Ohio)".

## Local partners, state by state (added November 22, 2026)

Travis's direction: outside Ohio, bingo support should go to a local organization doing work like Veteran Home
Guardians, not into Ohio. Each state can name one partner, and Find Bingo makes a standing, voluntary ask of that
state's halls to consider supporting it. It is never a condition of being listed and never touches which games appear
or their order. The partnerships also spread the guide and highlight the groups already doing the work locally.

- **Current partners:** New York, the **Mobility Independence Foundation** (themif.org; Travis is MIF's Finance
  Officer). Washington, **Light Upon Light** (luul.org, Everett; Travis advises Ronahi Zebari on its programs, and its
  materials use "differently abled").
- **Data.** A state entry may carry `partner`: `name`, optional `the` (true to write "the Mobility Independence
  Foundation" mid-sentence), `url`, optional `donate_url`, `about`, `ways` (the ways to help, written to that state's
  rule on bingo money), optional `note`, `since` and `sources`. The build requires the state's `halls` rule first, so
  every ask is written against a checked rule, and refuses a partner for Ohio (its partner is VHG, on the Ohio finder).
- **Pages.** The state page shows "Our [state] partner" (`#partner`) after the listings and any ad, before "Run a bingo
  game"; `#run-a-game` points to it; the halls page lists every partner under "Local partners, state by state"
  (`#partners`) with a "Tell us about them" email for suggested partners. Left off printed lists.
- **Write the ask to the state's law.** New York (`own`): net proceeds go to the licensee's lawful purposes, so the
  page asks for a gift or a bingo night for the partner only where the group's license and lawful purposes allow, and
  says to ask the municipal clerk first. Washington (`own`, added the same day): RCW 9.46.0205 says no part of bingo
  proceeds may benefit anyone but the group running the game, and WAC 230-07-010 limits net income to the purposes in
  the license application (games for named recipients need prior approval). So the Washington ask is outside the game:
  announcements and flyers, gifts from money that is not bingo proceeds, members giving on their own, volunteering.
  It never asks for bingo money or a game run for the partner.
- **Adding a partner.** Only with the organization's agreement (Travis's relationship). Check the state's `halls` rule
  from its law first, then write `ways` to fit it. `tests/findbingo.cjs` checks the panel, its place, the link to the
  money rule, that no VHG share is asked, and Washington's wording.

## The map (added November 21, 2026)

Every list on Find Bingo has a map above it, in the style of Nina's Map: the home page after a ZIP code or state search,
each state page, and the Ohio finder at findbingo.org/ohio/. The same map sits on the guide's nursing home and assisted
living page (`facilities.html`). Source: `assets/map/place-map.js` (written into each page by `scripts/place_map.py`) and
Leaflet 1.9.4 with Leaflet.markercluster 1.5.3 in `assets/map/`, served from the site itself, never from a CDN.

- The list stays the page. The map shows exactly the cards in the list and follows it as the list changes; every card with a
  pin gets a "Show on the map" button, and every pin's box has Call (or the phone lookup), Directions and "See the full listing".
- No list has street-level coordinates, so each card is pinned at the middle of its ZIP code, using the same ZIP code points
  as the distance search (`zips.json`). Each pin's box and the note under the map say so. A card whose ZIP code has no point
  stays in the list without a pin. No coordinates are made up.
- Nearby pins gather under a group dot that shows how many places it holds, as on the guide's facilities page and Nina's Map
  (owner direction, November 23, 2026; until then the dots were plain). The page text still never states counts.
- "Use my location" (beside the ZIP code box) finds the nearest ZIP code on the visitor's device and searches it.
- Big buttons and text, one-finger page scrolling on phones until the map is tapped, no scroll-wheel zoom until the map is
  clicked, Tab and Enter on pins and groups, dark mode on findbingo.org, and a "Hide the map" button that is remembered
  on the device (a hidden map loads nothing). Without JavaScript the map stays hidden and the plain list is the page.
- Map pictures come from OpenStreetMap (tile.openstreetmap.org), which sees visitors' IP addresses and the area shown; the
  privacy pages (findbingo.org/privacy/ and the guide's privacy.html) say so. `tests/place-map.cjs` checks the behavior.

## Practice card and bingo class (added November 19, 2026)

Travis's direction: give people a reason to come and look around, and a bingo class for new and older players.

- **Practice game** (home page, `#play`, in `templates/findbingo/index.html`). Rebuilt November 28, 2026, at Travis's
  direction ("5 across is not how bingo works"): it plays like hall paper. A sheet holds 3 to 18 faces (6 to start), printed
  three across in strips. Each game picks a pattern at random (letters T, X, L, H, U, C, E, Z and N, crazy T, plus sign,
  four corners, postage stamp, kite, small and large picture frames, diamond, coverall), names it, explains it in words and
  pictures it before the first ball; a new game never repeats the last pattern. "Call a ball" draws a ball (with its
  traditional nickname when it has one); "Auto call" draws one every 6 seconds, about a hall's pace, and pauses on a
  second press. "Daub my faces for me" is on to start; turned off, players daub by hand and only called numbers take a
  daub. "Show hints" outlines the squares the pattern needs and counts down on each face ("needs 4", "1 away"). The
  first face to finish ends the game: it is ringed and labeled BINGO, its winning squares turn green, the caller bar
  names the face, the pattern and the number of balls, and the win points to the ZIP search. A board in "The board"
  lights every number called. Accessibility: the sheet is one Tab stop and the arrow keys move across it face to face;
  each square reads its letter, number, whether it was called, whether it is in the pattern and its face; calls and wins
  are announced; daubs are round, called-but-not-daubed squares get a thick ring and hint squares a dashed outline, so
  nothing depends on color alone. "Big squares" shows one face across, and very narrow screens do the same. The caller
  bar stays at the top of the screen while you scroll the sheet. Nothing is stored or sent, it is left off printed lists,
  and it sits below the search so the search stays first. The header links to it and to the class.
- **Logo** (November 28, 2026, owner direction): every Find Bingo page leads with the Veteran Home Guardians logo,
  linked to vethomeguard.org. It loads from `/assets/vhg-logo.png`, which the build writes beside the pages; on the
  guide's copy the same address is the guide's own logo.
- **Bingo class**, now at https://www.findbingo.org/how-to-play-bingo/ (see "Guides for new players" below; it
  was at `/learn/` until November 27, 2026): what happens on a bingo night, the card, the games, the unwritten rules,
  help for eyes, ears and hands, and what changes from state to state. It speaks in general terms and sends people to
  their state page and the hall for specifics.
- **Pictures** (added November 24, 2026). The home page shows "Find a game in three steps" under the search. Each
  state page with listed game times has a week chart: a ball where at least one listing begins in that part of the
  day, a dash where none does. It is a real table and never states a count (`week_chart`). The bingo class has a
  sample card, the common patterns, and its bingo-night steps numbered as bingo balls (`card_figure`,
  `patterns_figure`, `LEARN_CSS`). All are original SVG or CSS in the site's colors, and `tests/visuals.cjs` checks them.

## Find Bingo Live (added November 29, 2026)

Travis's direction (November 27 and 29, 2026): a real bingo game that works across whoever is on the site at the time,
a drawing every 15 minutes, "and give us some facts". It lives at https://www.findbingo.org/play/ (and the ad-free copy
at guide.vethomeguard.org/findbingo-site/play/). Free, just for fun, no money, nothing to buy and no prize.

- **One game for everyone.** Game n starts at n x 15 minutes (UTC). A ball is called 5 seconds in and every 7 seconds
  after, to 75. The pattern rotates (any line, postage stamp, four corners, two lines); the 11 AM, 3 PM and 7 PM Eastern
  games are featured. `templates/findbingo/live-core.js` works out the schedule, the cards and the ball order on the
  page; it is a copy of the server's `core.js`, and `tests/findbingo.cjs` checks both give the same numbers.
- **The server** is the `bingo-hall` Cloudflare Worker in ohio-cannabis-directory (`tools/bingo-hall`), one Durable
  Object per hall. It deals signed cards (up to four per player, for the next game only), seals each game's ball order
  in advance (the page shows the seal and checks it once the game ends, so nobody can change the balls, us included),
  checks every BINGO call against the called balls, and lists the winners once a game closes. A bingo is good until two
  more balls are called. Its `ORIGINS` list must name every host that serves the page (findbingo.org, www, and
  guide.vethomeguard.org). If the Worker is down, the page says so and points to the practice game.
- **The page** (`templates/findbingo/live.js`, `live.css`; built by `play_page` in `scripts/findbingo_site.py`): big
  BINGO button that lights gold and says so in words, three text sizes, high contrast, read-the-calls-aloud, daub for me
  (on) or by hand, call BINGO for me, 1 to 4 cards, a pattern picture, the called board, a "who's here" count by state,
  eight set hellos (no free text, so nothing to moderate), today's winners, and after each game the next start time and
  a ZIP box for a real game nearby. Keyboard and screen reader friendly: calls are announced politely, the sheet is
  reachable by Tab, nothing depends on color alone. GoatCounter events: `live/joined`, `live/bingo`, `live/find-game`.
- **"1 away" and the tab title** (December 19, 2026, after /play visits more than doubled in a week): each live card's
  caption says "needs 3", "needs 2" or "1 away" (outlined in gold) for this game's pattern, counted from the squares
  daubed so far (`toGo` in `live.js`; the practice game already said so). With the tab in the background (the page
  sends players to solitaire and the word search in a new tab), the tab's title follows the game: "Next game in 3:12",
  the ball just called, or "BINGO! Press the button". In the foreground the usual title stays, so search engines see it.
- **Facts** (`data/findbingo-facts.json`): one short fact for every ball (shown as it is called, and listed on the page)
  and history facts shown between games, each with its source link and the date it was checked. `load_facts` refuses a
  missing ball, a fact that runs long, a source that is not https or a count of halls or places. Readers can mail a
  correction from the page.
- **What it keeps** (privacy page, `#live`): a random device number, stored on the server only as a daily hash with the
  player's state, deleted after two days; winning cards for seven days. No names, no internet addresses, no cookies.
- **Links:** the home page chooser ("I want to play bingo right now"), the header teaser, a navy strip above the
  practice game with the next start time, every footer (`LIVE_LINE`, the Ohio finder too) and the sitemap. AdSense
  lands on findbingo.org/play/ by the usual rule; findbingo-site/ stays ad-free.

## Solitaire and the daily word search (added November 29, 2026)

Travis's direction (November 29, 2026): "Yeah, go ahead and add stuff ... we love facts." Two games that run entirely
on the page, for the wait between live games or any time: https://www.findbingo.org/solitaire/ and
https://www.findbingo.org/word-search/ (ad-free copies in findbingo-site/). No server, no accounts, nothing sent.

- **Solitaire** (`templates/findbingo/solitaire-core.js` for the rules, `solitaire.js` for the table; `solitaire_page`):
  Klondike with big cards that fill the screen's width. Tap a card and it moves to its foundation if it can, otherwise
  onto a pile (or turn off one-tap moves to pick a card, then its place). Draw one (default) or three, as many times
  through the deck as you like, unlimited undo, hints, "I can't find a move that helps" when stuck, and the rest put
  away automatically once every card is face up. A deal of the day (the same shuffle for everyone, from the local date)
  is the first deal of the day; New deal shuffles at random. Large print and four suit colors in Settings.
- **Word search** (`wordsearch-core.js`, `wordsearch.js`; `wordsearch_page`): one puzzle a day for everyone, made on
  the page from the local date. Sixteen themes take turns (`THEMES`; the page lists them from the script). Regular is 10
  by 10 with eight words across, down or on a slant; Big letters is 8 by 8 with six words across and down. Words always
  read forward and each is in the grid exactly once. Tap the first letter, then the last (either way round); arrow keys
  move around the grid. Hint shows where a word starts; "Show all the words" asks twice.
- **Facts** (`data/findbingo-games-facts.json`): one shown after each win or finished puzzle, all listed on the page with
  the page each was checked against. `load_game_facts` refuses a fact without an https source or with a count of places.
- **What it keeps** (privacy page, `#games`): the game in progress, settings and win counts in the browser
  (`fb-sol-*`, `fb-ws-*`). GoatCounter events: `games/solitaire-played`, `games/solitaire-won`, `games/word-search-finished`.
- **Links:** every footer (`LIVE_LINE`), a "While you wait" box on the live game (new tab, so the game keeps going),
  each game page's "More to play" and the sitemap. `tests/findbingo-games.cjs` plays the rules (a year of puzzles,
  whole solitaire games); `tests/findbingo.cjs` checks the pages and plays them with clicks and keys.

## Guides for new players (added November 27, 2026)

Travis's direction for the search push: evergreen pages for what people search before their first hall night. Built in
`scripts/findbingo_site.py` (`learn_page`, `glossary_page`, `pull_tabs_page`, `age_page`), written to both copies, with
AdSense only in `bingo-site/findbingo/` like the other findbingo.org pages, in the sitemap (`INFO_PAGES`), with
breadcrumb markup, and with FAQPage markup built from the very same questions and answers shown on the page.

- **How to play bingo** (`/how-to-play-bingo/`): the bingo class, moved from `/learn/` so the address matches what people
  search, and grown to cover buying in (packs, paper, electronics, hard cards), early birds, regular games, specials,
  progressives, calling, claiming, splitting, what to bring and etiquette. `/learn` and `/learn/` answer with a 301 in
  `_redirects` (`MOVED`), and `learn/index.html` is a small forwarding page (noindex, canonical to the new address, no
  AdSense, out of the sitemap) for any copy served without `_redirects`.
- **Bingo terms** (`/bingo-terms/`, `GLOSSARY`): A to Z, each word with its own address (`#term-dauber`); the build
  checks the order and that every "see" points to a defined word. The words that used to sit on the class page live here.
- **Pull tabs** (`/pull-tabs/`): what they are, how to read one against the flare, other kinds, and that whether a hall
  sells them depends on the state's law and the hall's license. Its under-18 examples cite Virginia's and Minnesota's
  rules from the age data.
- **Bingo age by state** (`/bingo-age-by-state/`): the `age` entry in `data/public/bingo-states.json` (`min`, a plain
  `rule`, and `sources` with `url`, `label`, `scope` and `reviewed_on`). Only for states with listings here, and only
  from the state's own statute, administrative rule or bingo regulator, fetched and checked November 27, 2026. `min` is
  null where the state's law sets no age, and the rule then starts "No": Iowa (Iowa Code chapter 99B, 725.19 and
  481—103.5 IAC: no state minimum, a hall may post its own limit for children) and Utah (Utah Constitution art. VI
  sec. 27 and Utah Code 76-9-1402, formerly 76-10-1102: no gambling, so no paid bingo; the bingo listed there is free).
  States without a confirmed age are named on the page as not yet confirmed (Arizona: its bingo age is in the
  administrative rules, R15-7-223, whose Secretary of State file could not be reached; A.R.S. title 5 chapter 4 has no
  age. New Mexico: no player age found in the Gaming Control Board's rules (15.4.1, 15.4.4 and 15.4.7 NMAC) or pages,
  and the current statute, NMSA 60-2F, was not found on an official site). To add a state, read its own law or
  regulator, add the entry and rebuild; `validate` and `age_page` check the shape.
- **Where they are linked:** the home page's "New to hall bingo?" panel under the practice card and its chooser; every
  footer, the Ohio finder's included (`GUIDE_LINKS`); each guide's "Keep learning" list; and a "New to hall bingo?"
  line under the intro on every state page (`newbie_line`), with a link to that state's age row when it is confirmed.
  The Ohio finder carries the same line under "Good to know".
- `tests/findbingo.cjs` checks titles, headings, canonicals, the sitemap, breadcrumbs, that question markup matches the
  page, the links, the age rows and their sources, the state-page lines and the forwarding page; `tests/visuals.cjs`
  checks the class's pictures at the new address.

## Sources and how they were read (November 15, 2026)

**Michigan.** (December 20, 2026: the lookup now returns the games that fall in roughly the next two weeks, so a
game or hall missing from one read, around holidays above all, is not a lapsed license; see the registry note.) The Michigan Lottery's Charitable Gaming Division publishes
[Find a Weekly Bingo](https://www.michigan.gov/cg/panel-links-and-change-forms/links/find-a-weekly-bingo).
The page's own lookup (a POST to `/api-proxy/CG-FindABingo-Reverse-Proxy` with a county name) was
read for every county in its list. Each row gives the licensed organization, location, day and
licensed begin and end time. Rows were grouped by street address into venues; each session keeps
its organization. The page tells players that hours come from the license list and to call ahead
for the first game time. The state lookup refuses some requests: it throttles bursts, and it returns
"Unable to process your request" for Clinton County every time (also when searched by city), so a
county that fails should be retried later rather than stopping the whole run. Counties not loaded
yet are listed in `pending_counties` in `bingo-states.json`, and the page names them and links the
state lookup. Two typos in the state list are fixed in the data with a note on the record (a
Manistique hall listed with Mason's ZIP code, and a street number written "1o1"). To finish them, read those counties the same way, add their venues and
remove them from `pending_counties` (the build refuses a county that is both listed and pending).

**Indiana.** The Indiana Gaming Commission's
[current licenses list](https://secure.in.gov/igc/charity-gaming/qualifiedorganizationswithcurrentlicenses)
(included as of November 13, 2026) was filtered to annual licenses whose allowed activities include
bingo, one record per license number with the latest expiration. Post office boxes are removed from
the address used for directions; `listed_address` keeps the state's wording. The list has no game days,
times or phone numbers, so these listings say so, offer a phone lookup and directions, and stay
behind a "Show them too" button wherever halls with game days are nearby. Licenses past their
expiration date drop off automatically.

**Florida.** Florida does not license bingo statewide: section 849.0931 lets charitable, nonprofit
and veterans' organizations (and some homeowners' and mobile home park associations) run bingo, sets
limits (two days a week, $250 jackpots, players 18 and older) and names no state license. Some
counties license it locally (Pinellas through Consumer Protection, Marion through its County
Administrator), but neither publishes a list. Florida is a "starter" state: listings come from
places that publish their own schedules, kept in `data/public/florida-bingo.json`, each with its own
source, phone and a note on how far to trust the days.

The first Florida listings are City of Jacksonville senior centers, read from the city's November
2026 monthly calendars
(https://www.jacksonville.gov/departments/parks-and-recreation/senior-services/senior-center-calendars).
Only centers with bingo on the same weekday most weeks are listed; one-off events (music bingo,
outings) are left out. The cards say the days come from the November calendar and can change month
to month. To refresh, read the newest month's calendars the same way. Next candidates: senior
centers and posts in the Tampa Bay, Orlando, Southwest and Southeast Florida areas, from organizer
pages or dated calendars only.

**Pennsylvania, New York, Utah (starter states, added November 16, 2026).** These came from the research
in the closed pull request #116 (branch `codex/bingo-multistate`, `data/bingo/venues.json`). Each
organizer's own page was read again on November 16, 2026 before listing; only places whose page gave a
regular day were kept. Files: `data/public/pennsylvania-bingo.json`, `new-york-bingo.json`,
`utah-bingo.json`, in the same shape as Florida's.

- Pennsylvania: bingo is licensed by each county treasurer, so there is no state list. Four listings
  (two American Legion posts, two fire companies). Added November 19, 2026, each from the fire company's own
  bingo page unless noted: Library VFC (Wednesday), Broughton VFD (Monday and Thursday) and Holiday Park VFD
  (Thursday) around Pittsburgh; Stockdale VFD (Tuesday, from its own bingo-night posts through January 2026);
  Bushkill Township VFC near Nazareth (Wednesday; the street address is from the fire company's own site
  footer); and the Carmichaels & Cumberland Township VFC (Tuesday, from a Greene County event page first
  posted in 2023, which its card says). Library VFC's page gives only a volunteer's personal phone, so its
  card offers a phone lookup. Left out: games known only from newspaper calendars (Klecknersville Rangers,
  Northampton Banquet Center, Pitcairn Hose Company, Castle Shannon VFD), a borough page that no longer
  mentions bingo (Conway VFD), and a 2021 township page (Riverside VFC, Johnstown).
- New York: a group gets a bingo identification number from the State Gaming Commission's Division of
  Charitable Gaming and its license from the city, town or village clerk; no public list of games was
  found. Three listings. Gates Center Bingo's page gives no phone, so its card offers a phone lookup
  (a phone is optional for starter listings).
- Utah: state law prohibits gambling (Utah Code 76-9-1402), so only free bingo is listed: three
  Washington County Council on Aging senior centers.
- November 23, 2026, first pipeline batch (`scripts/bingo_pipeline.py merge`): Minnesota 6, Illinois 4, Iowa 5,
  Oregon 6, Colorado 3, Arizona 8 and New Hampshire 8 listings, mostly senior and community centers plus a few
  Elks and Legion games, each from the group's or city's own page. Left out: games found only on
  recreation-registration sites (Denver College View, Commerce City, Glen Ellyn), and Elks lodges whose pages
  don't say the game is open to the public (Victor CO, Prescott #330, Sierra Vista #2065). Leads and next steps
  are in `data/bingo-sources/registry.json`.
- "1st and 3rd Thursday" style schedules use the session `label`; the card says so in its note. The day
  filter still treats them as weekly.
- Left out for now: Irishtown Fire Company (a single December date), and both Washington State venues
  from that research (no regular day published). Their source pages could not be read on November 16.

Travis's rule for these lists (November 16, 2026): use the best information available and make it easy
for people to send corrections. Listings are not held back for phone confirmation.

**Pennsylvania, more listings (added November 23, 2026).** No county treasurer checked publishes a list of bingo licensees
(Allegheny, Montgomery, Berks, Westmoreland, Cumberland, Butler and Monroe were read; each gives only applications and the
law), so Pennsylvania stays a starter state. Added from each organizer's own page, read November 23: Washington Township VFC
102 (Apollo, Friday), St. Bartholomew Parish in Crabtree (Sunday; the start time changes with the season, so the card gives
no single time), Marion VFC 8 and Franklin Fire Company in Chambersburg (Tuesday and Wednesday), West Deer Township VFC No. 3
(Gibsonia, Saturday), West View VFD at the West View Banquet Hall (Sunday), Our Lady of Hope Parish's St. Valentine Frawley
Hall (Bethel Park, Tuesday) and St. Gabriel Church Hall (Pittsburgh, first and third Thursday), and Our Lady of Perpetual
Help Parish's St. Ursula Social Hall (Allison Park, Tuesday). ZIP 17202 had no point; its point is the Census Geocoder match
for the Marion VFC 8 address. Left out: Saint Mark Parish (Cranberry Township; dated registrations, not a weekly game) and
pages that would not load (Archangel Gabriel Parish, St. John XXIII Parish, Safety First VFC).
Later the same day, from each organizer's or government's own page: the Borough of Folcroft's bingo at the Ethan Joner
Community Center (second Tuesday of the month, 11 a.m.), Circleville VFD in North Huntingdon (Friday Night Bingo; the
street is the one the page gives for the department's hall) and Portland Hook & Ladder Co. #1 at the William Pensyl Social
Hall (the Borough of Portland's page says every Tuesday night and gives no time, so the card gives none). The Portland page
gives no ZIP code; the ZIP is the U.S. Census Bureau geocoder's match for the street, and the record cites that match.
Left out: a family-center bingo that is partly online, and leads seen only on news, event or aggregator sites.

**Florida, New York, Utah, more listings (added November 23, 2026).** From government pages: the City of Palm Bay's page
for the Greater Palm Bay Senior Activity Center (Wednesday 11:30 a.m. and Friday 6 p.m.), the Town of Saugerties calendar
for bingo at St. Joseph's Church Hall in Glasco (Thursdays, calling 6:45 p.m.; the calendar names no organizer or phone),
and Salt Lake County's November 2026 calendars for the Magna Kennecott (Monday, Wednesday, Friday 12:30 p.m.) and Eddie P.
Mayne Kearns (Wednesday and Friday 1:30 p.m.) senior centers. Left out: Hillsborough County's monthly bingo at the Brandon
Rec Center (within 25 miles of the St. Petersburg test ZIP, and monthly), the Taylorsville Senior Center calendar (bingo
days could not be tied to dates), Kentucky's 2023 list of licensed charitable gaming facilities (its licenses ran out in
2023 and 2024 and it has no ZIP codes), and a New Windsor fire company bingo that turned out to be in Maryland.

**Second organizer pass (November 23, 2026).** Each from the organizer's own page, read November 23:
Pennsylvania: Cherryhill Township VFC (Penn Run, Wednesday and Saturday), Granville Fire Company Event Center (last Sunday
of the month), American Legion Post 26 (Dillsburg, Wednesday; members and their signed-in guests), Our Lady of the Valley
Parish at Holy Family Social Hall (New Brighton, Wednesday), Archangel Gabriel Parish at Weirauch Hall (Coraopolis,
Monday), Denver Fire Company Social Hall (Thursday) and Fairfield Fire Hall (Thursdays and the first Friday; no start
time posted). West Virginia: Middleway VFC (Saturday). Kentucky: Kosair Shriners at Charity Hall Bingo (Louisville, Friday
and Sunday afternoons) and the Lafayette Band Association's Lex Go Bingo (Lexington, Thursday, Friday and Sunday; its page
gives two Sunday times, so the card gives none). New York: Shawnee VFC (Sanborn, Thursday). Where a page gave a street
without a ZIP code (Granville, Holy Family, Lex Go Bingo), the ZIP is the U.S. Census Bureau geocoder's match and the
record cites it. Left out: St. John XXIII Parish (its site shows a bot check), Resurrection Parish (page not found), a
Butler County Historical Society bingo (one dated night), Duncansville's monthly bingo (event page from 2025 only), the
American Saddlebred Legacy Foundation (no street), Bushkill Township VFC (no street), and fire companies that turned out to
be in Maryland or Virginia (Halfway, Glen Burnie, Dunn Loring).

**Kentucky, West Virginia, Pennsylvania (no state list of games).** No public statewide list of games with days
and times was found: Kentucky's Office of Charitable Gaming (now part of Kentucky Horse Racing & Gaming)
publishes county totals in its annual report; West Virginia's Tax Division links no licensee list;
Pennsylvania bingo licenses are issued by each county treasurer. All three are now starter states.

**Washington (starter state, added November 23, 2026).** File: `data/public/washington-bingo.json`. The
Washington State Gambling Commission's licensee lookup (public, on its MyAccount site) can filter by a bingo
license type and city or county, but gives no addresses or game times, so it is a lead list only. Every listing
came from the organizer's own page, read November 23, 2026: Olympia and Shoreline Elks (Elks' Washington
lodge calendar, dated into 2027), Oak Harbor and Kelso-Longview Elks (lodge pages and their November
2026 calendars), Wenatchee Eagles Aerie #204 (public Sunday bingo) and Mid-City Concerns in Spokane (November and
December 2026 calendars). Wenatchee's county is Chelan, the county the city sits in. Left out: Bellingham Elks #194 (Tuesday 5 p.m. on the Elks calendar; its ZIP 98229 has no map point yet), Sequim Elks and Port
Orchard Eagles (no current dated schedule), Burlington Senior Center (newest newsletter August 2026), Yakima's
Harman Center (its own brochures disagree on the day), Lake Chelan and Burien Eagles (members and invited guests
only), Manson Grange (season ended November 19) and games published only on Facebook. Washington's partner panel
(Light Upon Light) is unchanged; partner states now sit with the listed states on the home page.

**Washington, second batch (November 27, 2026).** Sixteen more places, each from the organizer's own page read
November 27 (22 places, 46 weekly sessions, 13 of 39 counties): 220th Street Bingo in Mountlake Terrace (charity
hall for the Seattle Junior Hockey Association, nine sessions Thursday to Sunday), American Legion Post 176 in
Vancouver (nine sessions Tuesday to Saturday, open to the public), Elks lodges in Lakewood, Burien, Vancouver, Long
Beach, Sequim, Ballard (Seattle) and Forks, and senior centers in Spokane Valley, Spokane (Hillyard), Snohomish, Lake
Stevens, Ellensburg, Wenatchee (Foothills Community Center) and Oroville. Ballard, Forks and Vancouver's Thursday game
post no start time, so those sessions have none. Left out: Bellingham Elks #194 (current on the Elks calendar, but its
ZIP 98229 still has no map point), Bingo Boulevard in Kennewick (Columbia Center Rotary; only a news article, no page
of its own), Mother Aerie #1 in Seattle (third Saturday, no time or who may play), Mount Vernon Senior Center (newest
newsletter May 2026), Everett's Carl Gipson Center (calendar PDF unreadable), and games found only on Facebook,
radio-station calendars or directories (VFW 1045 Longview, Fruitland Grange, Roslyn Eagles). Tribal casino bingo
(Tulalip, Muckleshoot, Spokane Tribe and others) is outside this list. The Gambling Commission's licensee site
turned the reader away this time; its county and city licence notices on wsgc.wa.gov name current bingo licensees
and are the next lead list.

**Kentucky and West Virginia (starter states, added November 17, 2026).** Files:
`data/public/kentucky-bingo.json` and `west-virginia-bingo.json`, in the same shape as Florida's. Every
listing came from the organizer's own page, read on November 17, 2026; search results and directory
sites were used only to find leads.

- Kentucky: American Legion Post 12 (Thursday, at Jackpot Charity Bingo in Richmond; the post's page says
  bingo is there, not at the post home), Frankfort VFW Post 4075 (Thursday; the page gives no separate bingo
  address, so the card says to call), Hardin Post 113 in Elizabethtown (Friday and Sunday; the first time is
  the early bird game, the notes give doors and main game) and the Campbell County Senior & Wellness Center
  in Highland Heights (Friday, from the county's November 2026 calendar).
- West Virginia: Dunbar Athletic Boosters (Saturday), the City of Charleston's Martin Luther King Jr.
  Community Center (senior bingo, 3rd Thursday), the Westside Senior Center in Westover (Wednesday; the
  street address is the one in the City of Westover page footer, which a Dominion Post senior column also
  gives for the center), the Putnam County Aging Program's Buffalo, Hometown and John Henson (Hurricane)
  centers, and the Marion County senior centers in Fairmont and Mannington (North Marion says "most"
  Mondays and Thursdays).
- Left out: Middleway Volunteer Fire Company (Saturday bingo, but its site gives only a post office box),
  Owensboro Catholic Schools at Big Blue Bingo Hall (says "each weekend" without naming the days), the
  Lafayette Band Association's Lexington games (the page gives two addresses and no ZIP code for the hall),
  St. Stanislaus (no state on the page), Lexington Parks and Recreation bingo (single dated events), the
  Brooke County Senior Center (bingo named but no day) and news or tourism listings without an organizer page.
- Next leads: Kentucky's Office of Charitable Gaming has published a licensed facility list (a June 2023
  PDF on dcg.ky.gov, with facility name, county, address and city, but no game days). A current copy would
  give Kentucky a `licenses`-style backbone like Indiana's. **Checked November 19, 2026:** the listings page
  still offers only the June 2023 files, and House Bill 904 (effective July 15, 2026) required facilities
  licensed before that date to transfer their licenses, so the 2023 list is likely out of date. Not loaded.

**ZIP codes.** The guide's GeoNames/Midwire centroids (CC BY 3.0, attributed in the footer), limited
to the covered states' ZIP prefixes (Florida's military 340 prefix excluded). ZIP 49037 (Battle Creek) is missing there; its point comes from the
U.S. Census Geocoder match for the bingo hall at 228 N 20th St.

## Refreshing the lists

The data pipeline (`scripts/bingo_pipeline.py`, `docs/BINGO-PIPELINE.md`) shows what is due for a recheck and
which states are thinnest (`docs/BINGO-COVERAGE.md`), and checks a researched batch before it is merged.

1. Re-read the Michigan lookup and the Indiana list as above. For Virginia, download the state's current
   directory and run `python3 scripts/import_virginia_bingo.py bingo_events.pdf --reviewed <today> --geocode`,
   then set Virginia's `list_as_of` in `bingo-states.json` to the listing date the script prints.
   For Mississippi, run `python3 scripts/import_mississippi_bingo.py --reviewed <today>` (opens the map in a
   headless browser), then set `list_as_of` to the map date it prints.
   For Montana, download the current list and run `python3 scripts/import_montana_bingo.py mtR35.pdf --reviewed <today>`,
   then set `list_as_of` to the date it prints.
   For New Mexico, run `python3 scripts/import_new_mexico_bingo.py --reviewed <today>` (it downloads the page).
   For Texas, run `python3 scripts/read_texas_locator.py texas-locator.json` (needs Python Playwright
   and Chrome), then `python3 scripts/import_texas_bingo.py texas-locator.json --reviewed <today> --geocode`.
   For Missouri, run `python3 scripts/read_missouri_finder.py missouri-finder.json` (needs Python Playwright
   and Chrome), then `python3 scripts/import_missouri_bingo.py missouri-finder.json --reviewed <today>`.
   For Wisconsin, read the Department of Administration's Active Bingo Occasion Search
   (https://charitable.wi.gov/bingooccasion/search) in a browser. A blank organization filter is refused, so
   search by letters of the group name (each vowel, plus "VFW" and "#"), set 200 rows a page, and save every row as
   `organization,location,address,city,zip,date,time`; check each filter's row count against the site's. The
   shell proxy refuses the host, so this step is done in a browser. Then run
   `python3 scripts/import_wisconsin_bingo.py wi-occasions.csv --reviewed <today>`. It groups the dated
   occasions by street address, weekday and start time: a pattern held on most of those weekdays between its
   first and last date is weekly, one held on the same weeks of each month gets that label, other repeats are
   "some weeks", and single dates are left out.
2. Update the JSON files and each record's `reviewed_on`.
3. Run `python3 scripts/build_public.py` and `node tests/findbingo.cjs`, then open a pull request.

## Every state (added November 17, 2026)

Travis's direction: populate findbingo.org across the whole country. The build is top-down: every
state and DC has an entry in `data/public/bingo-states.json` (alphabetical by name), so every ZIP code
works and every state has a page and a free way to send game times.

**As of November 17, 2026 every state and DC is researched; none is `pending`.** Each entry names who
licenses or oversees bingo there (or says plainly that licensing is local, or that the state does not
license bingo), gives at least one official source, and links the state's own list, map or finder
where one is published. The tests refuse a `pending` state, so coverage cannot slip back.

| coverage | meaning |
|---|---|
| `pending` | Not researched. Only `code`, `name`, `coverage`, `about`, `reviewed_on`. Kept in the build for completeness; no state uses it now. Such a page carries `noindex` and stays out of `sitemap.xml`. |
| `none` | Researched: regulator named and sourced, no list loaded on this site. If the state publishes a list or finder, `list_url` and `list_label` point to it and the state page and the search card lead with that button. |
| `starter` | Organizer-published schedules, one file per state (`STARTER_FILES`). |
| `licenses` | A state list of licensed groups or permitted places without game days (Indiana, Mississippi, Montana, New Mexico), one file per state (`LICENSE_FILES`). |
| `times` | A state list with days and hours (Michigan, Texas, Virginia, Missouri), one file per state (`TIMES_FILES`). |

The home page shows a button for each state with a list on the site (`LISTED` in the generator) and keeps
every other state behind "More states, A to Z". "Where these lists come from" on the home page gives
sources for the listed states only; every other state is linked there and sourced on its own page.

Kentucky and West Virginia are `starter` states (November 17, 2026): neither publishes a list of games with
days and times, so their files hold schedules that halls and organizers publish themselves.

Each state page's heading, title, description and opening come from `data/findbingo-landing.json` (see
"Every page speaks to who lands there" below), so no state needs special wording in `bingo-states.json`.

How the states fall out (all checked November 17, 2026; each entry's `sources` has the detail):

- **Licensing is local, so there is no state list:** Alabama (local constitutional amendments),
  California (city and county ordinances), Connecticut (each municipality), Maryland (county by county),
  South Dakota (notice to the county or city), Vermont (no license; nonprofits may run games of chance).
  New Jersey and Rhode Island register or approve at the state level and license locally.
- **Hawaii** does not license bingo. **Tennessee** allows it only at yearly nonprofit events.
- **Everywhere else** a state office licenses bingo and is named with its phone number where the
  office publishes one.

### Virginia (loaded November 17, 2026)

Virginia's Office of Charitable and Regulatory Programs (VDACS) publishes a directory of bingo sessions as
a PDF, "Registered Gaming Activity", grouped by locality: organization, location, address, permit dates,
the day, and the times the doors open and close. The copy read was generated September 1, 2026
(`list_as_of`). `scripts/import_virginia_bingo.py` reads it by column position and keeps the weekly
sessions. It leaves out one-day dated events, cancelled rows and rows that ended before the review date.
Organizations at one address become one hall, as with Michigan.

- **Hours are door times**, not the first game. The state note and each card say so.
- **No promised dates.** The directory lists dates each game skips, so every Virginia card shows
  "Usual bingo days" and tells people to call, instead of a next date.
- **Social quarters.** Rows the state marks "[Social Quarters]" carry that label and a note that the game
  may be for members and their guests.
- **Counties.** The directory has no county. The script asks the U.S. Census Geocoder: the address first,
  then another hall in the same ZIP code, then the centre of the ZIP code (it prints which halls used a
  fallback). Independent cities are stored the Census way ("Richmond city") and shown as "City of Richmond".
- **One correction.** The directory gives ZIP code 23224 for a Castlewood address; Castlewood is 24224.
  The fix is in `ZIP_FIXES` and explained on the listing.

### Texas (loaded November 17, 2026)

The Texas Department of Licensing and Regulation runs the
[Bingo Hall Locator](https://bsc.txbingo.org/bsp/faces/bspBingoHallLocator.jsf). Each row is a licensed
organization with its hall, the hall's phone, the address and the licensed days and times. The page is
script-driven and shows a screenful of results at a time, so `scripts/read_texas_locator.py` reads it in
a headless browser: one empty search, then the results table is scrolled to the end. On November 17 it
read every row but three of those the locator reported; identical rows count once.

`scripts/import_texas_bingo.py` makes one hall per address (the organizations that share it are listed
with their own times), keeps the hall's phone, writes names in capitals only where the locator does
or for short forms such as VFW, and finds counties with the shared Census helper
(`scripts/bingo_counties.py`), which Virginia's importer uses too. Hours are licensed times, so Texas
cards show the next bingo day, as Michigan's do.

### Missouri (loaded November 19, 2026)

The Missouri Gaming Commission's [Find Local Bingo Games](https://www.mgc.dps.mo.gov/BingoWebLocal/frmWebFindLocalBingoGame.aspx)
page lists each licensed game: the location of play with its street and phone, city, county, start time, the
weekday, and which weeks of the month it is played ("Every", "1st & 3rd" and so on). Use the `www.` address:
`mgc.dps.mo.gov` without it fails certificate checks. The page is a script-driven grid ten rows at a time, so
`scripts/read_missouri_finder.py` reads it in a headless browser, clicking Next to the last page and checking
the row total the page reports. On November 19 it read every row.

`scripts/import_missouri_bingo.py` makes one hall per street address, keeps the hall's phone, and turns the
weeks column into a session `label` ("First and third Saturday of the month"). A hall with any such game carries
a `schedule_note`, so its card shows "Usual bingo days" instead of promising a next date; weekly-only halls show
the next bingo day, as Texas does.

- **Start times only.** The page gives no end time, so Missouri is in `START_ONLY` in the generator and its
  sessions have no `end`. The state note says the times are start times.
- **ZIP codes.** The page gives none. The U.S. Census Geocoder supplies the ZIP code from the street address.
  Where it cannot match the address (highway corners, county roads, and some town streets), the importer uses
  the town's ZIP code from the same Midwire/GeoNames file as the site's ZIP points (checksum checked), and the
  listing says so. A town filed in that file under another post office name goes in `TOWN_ZIPS` with a reason
  (Shrewsbury: 63119). Halls already in the data file keep their ZIP code on a refresh.
- **Counties** come from the state page itself ("St. Louis City" is stored the Census way, "St. Louis city").
  Michigan's pending-county check is per state now, because Missouri also has a Clinton County.
- **Week ranges.** "2nd -5th" in the Occur column means every week from the second to the fifth, and the importer
  writes it that way (fixed December 20, 2026; it had read only the two ends).

### Kansas (ready, held out November 23, 2026)

**Not published.** Kansas stays `none` (link to the state's PDF only). An earlier note (November 17) recorded that the
posted list dates from July 2022, so its licenses would have lapsed, and nothing on November 23 showed it is current. The
importer and the checks below are kept so Kansas can be loaded once the list is confirmed current: add
`'KS': 'kansas-bingo-licenses.json'` to `LICENSE_FILES`, run the importer on a fresh download, set the state entry to
`licenses` with a `license_note` that says the list is undated, and add the Kansas checks back to `tests/findbingo.cjs`.

The Department of Revenue's "Bingo Organizations" PDF (https://www.ksrevenue.gov/pdf/BingoOrganizations.pdf, linked from
https://www.ksrevenue.gov/bustaxtypesbingo.html) gives one block per licensed organization: license number (BNG...), name,
street, city and ZIP, and phone. It carries no date, county, game days or license end date; the bingo page says the license
year runs July 1 to June 30, but the list does not say which year, so no end date is shown. `scripts/import_kansas_bingo.py`
reads `pdftotext` output of the PDF. It leaves out a block whose street is only a post office box, drops a box written beside
a street (the state's wording stays in `listed_address`), and leaves out a street it cannot read without guessing
("3381 326 N Kansas Ave") and a block with a Missouri ZIP code. The county comes from the ZIP code's county in the same
Midwire/GeoNames file as the site's ZIP points (checksum checked). The addresses are the ones the state lists for each
organization, which may not be where it plays, so the state note must say to call. On November 23 the PDF host refused this
session's downloader, so the list was read through a page reader, then every one of the 181 blocks was checked against the
PDF field by field (name, street, city, ZIP, phone) and the first page by eye. Two blocks run to six lines: BNG000219 puts its
post office box on its own line (kept, box dropped), and BNG000422 gives the same street with two ZIP codes (left out). The
next refresh should run the importer on a fresh download.

### Montana (loaded November 17, 2026)

Montana's Gambling Control Division publishes "Establishments Offering Live Keno and/or Bingo" by county
and city (fiscal year 2027, dated October 30, 2026). `scripts/import_montana_bingo.py` keeps places whose
permit covers bingo. It leaves out places whose listed address is a post office box or in another town or
state: the list then shows a mailing address, not the door to walk in, and the state note on the site
says so. A live bingo or keno permit is annual and expires June 30 (Montana Code 23-5-407 and the
division's FAQ), so the fiscal year 2027 permits show as current through June 30, 2027. The list has no
game days and no phones, so Montana is a `licenses` state like Indiana.

### New Mexico (loaded November 17, 2026)

The Gaming Control Board's "Bingo, Raffle, & Pull-Tab Map Locations and Info" page lists each licensed
group by town with its address and phone, below the map. It does not say which of bingo, raffles or
pull-tabs a group holds, and gives no license number, end date or list date. So New Mexico cards say
"Licensed for bingo, raffles or pull-tabs · call to ask about bingo" (`license_badge`), the results
heading says the same (`license_heading`), and no end date or list date is shown. The town comes from
the page's town headings, because one address line misspells Alamogordo.

### Mississippi (loaded November 17, 2026)

The Gaming Commission's "Locate Charitable Gaming Licensees" map (a Mapline map linked from its Charitable
Gaming page) loads each licensee's charity, bingo hall, physical address, license number and expiration,
and games played. `scripts/import_mississippi_bingo.py` opens the map in a headless browser, keeps
licensees whose games include bingo, and leaves out any whose license on the map has passed its end date
(ten on November 17, which may have renewed without the map catching up; the state note says such halls
are not shown). The contact person, email and phone are not republished: they sit together on the map
and may be personal, so cards offer a phone lookup. The map was last updated September 29, 2026.

### Official lists to import next

Which states to build first, by how much money charitable gaming raises there, is in
`docs/BINGO-OPPORTUNITY.md` (November 20, 2026).

These states publish something better than we show today. Import them in this order, best first. Do
the collection for several states first, then one build and one pull request.

| state | what the state publishes | where |
|---|---|---|
| Idaho | A search box over charitable gaming licenses, read only in a browser. Each result gives name, game type (Bingo, Raffle or both), street, county, phone, license number and renewal date, but no city or ZIP. **Not loaded (November 23, 2026):** the County, City and Zip boxes match exactly (a partial ZIP finds nothing), so a city and ZIP from the state's own data would take one search per candidate ZIP for each county. | `https://www.idaholottery.com/charitable-gaming/licensed-organizations` |
| Kansas | Licensed bingo organizations with address and phone. PDF. No days, no date. **Held out (November 23, 2026):** the November 17 check found the file is from July 2022, and Kansas licenses run July to June, so the licenses on it may have lapsed. The document shows no date and the host refused this session's downloader. `scripts/import_kansas_bingo.py` is ready (all 181 blocks were checked against the PDF on November 23); load it once the state's list is confirmed current. | `https://www.ksrevenue.gov/pdf/BingoOrganizations.pdf` |
| Maine | Charitable gaming organizations (January 16, 2026). PDF. **Not loaded (November 23, 2026):** an NPO on the list is authorized for bingo, raffles and games of chance together, so the list cannot say which groups hold bingo, unlike New Mexico's bingo licenses; many addresses are post office boxes, and the PDF would not load on November 23. | linked from `https://www.maine.gov/dps/gcu/charitable-gaming` |
| North Dakota | Licensed gaming organizations and gaming sites. PDFs. **Not loaded (checked November 19, 2026):** the sites list (August 2026) is mostly bars and restaurants where organizations sell pull-tabs, with no column for the games played, so it is not a list of places to play bingo. | `https://attorneygeneral.nd.gov/gaming-licensees/` |
| Minnesota | Licensed organizations and the sites where they operate ("Find Gaming Sites", with a tab-separated download dated November 2026). **Not loaded (read in a browser November 23, 2026):** the site list has site, organization, city, county, license and site numbers and address, but no column for the games played, and most sites are bars selling pull-tabs. Per-site game types are only in the Power BI "Site Financial Data" tool, one site at a time. | `https://mn.gov/gcb/data/` |
| Louisiana | The Office of Charitable Gaming's game sites search: a results table with location, charity, date, time, street and city, filled only after a date or parish search (a plain read on December 6, 2026 showed no rows). Could become a list with days and times. Its commercial lessors page (2026) names the licensed commercial bingo halls by parish, with addresses but no days: a lead list. | `https://www.ocg.louisiana.gov/quick-links/game-sites/` |
| New Hampshire | The Lottery's commercial bingo hall locations. **Blocked (December 6, 2026):** the site refused this session's browser (Access Denied); not worked around. | `https://compliance.lottery.nh.gov/resources-guidance/commercial-bingo-hall-locations` |
| District of Columbia | Calendar of licensed charitable events. | `https://dclottery.com/events?type=8&month=all&year=all` |
| Alaska, Louisiana, Washington | Permit or license lookups by name; not lists. | see each entry |

A state list with days and hours goes in `TIMES_FILES` (Michigan, Texas, Virginia and Missouri); one that gives
start times only is also in `START_ONLY` (Missouri). A list of
licensed groups or permitted places without days goes in `LICENSE_FILES` (Indiana, Mississippi,
Montana and New Mexico); each record needs `license_type` and may carry `license_number`, `license_expires` and `phone`.
A state may set `license_badge` and `license_heading` when "licensed for bingo" would overstate its list.

Some state sites turn away automated readers (Minnesota's Gambling Control Board, Montana's Department of
Justice pages, the Rhode Island State Police, New Jersey Consumer Affairs, Georgia's Secretary of State
and California's legislative code site). Read those in an ordinary browser. Do not try to get around the
block.

ZIP code to state comes from `data/public/zip-states.json`, built from the state column of the same
Midwire/GeoNames file as the ZIP centroids (checksum recorded there): `zip3` maps the first three digits
to a state and `exceptions` lists the few ZIP codes that sit in another state. The file covers the 50
states and DC only, so territories and military mail are not found. `zips.json` now holds every one of
those ZIP codes (about 1 MB before compression).

### Organizer schedules, December 6, 2026

Researched by hand from groups' own pages and city, town and county pages (read December 6, 2026), with the same
evidence rules as the Claude bingo job: a game is listed only when the page shows it is current, the place has a street
address with ZIP, and the game is open to the public. Arkansas and Maine became starter states.

- Added: Alabama (Auburn, Moody, Florence, Gulf Shores, Tuscaloosa, McCalla), Arkansas (Bryant, Mayflower), Delaware
  (Camden-Wyoming Fire Company), Maine (Rockland Elks, Bucksport senior center), Massachusetts (Somerville's two
  Council on Aging centers, Everett, Braintree, Dorchester's Grove Hall, Whitman Knights of Columbus, Winchendon),
  Nebraska (four Lincoln senior centers), South Carolina (Batesburg-Leesville), South Dakota (Redfield), Vermont
  (Heineberg, Burlington) and Wyoming (Casey's Club, Cheyenne).
- Held out: Maine Elks lodges whose pages do not say bingo is open to the public (Augusta, Saco, Portland, Farmington,
  Presque Isle), a Bella Vista parish game whose pattern came only from a 2020 listing, a Berkley game known from one
  February newsletter, and the Pierre and Lafayette senior centers until their pages are read again.
- No statewide list: Arkansas (the Department of Finance and Administration posts revenue totals only), Delaware,
  Vermont (no license needed), South Carolina, Maine (license-fee summaries only) and Rhode Island (forms only).
- Leads for the next pass are in each state's `next` step in the registry: the American Legion Department of Maine's
  2026 events list (weekly bingo at about a dozen posts, no street addresses), Prairie Grove American Legion Post 146 in
  Arkansas, and Connecticut and Rhode Island, which this pass did not reach.

Second pass the same day added 39 places in 9 states, and Rhode Island and Washington, DC became starter states:

- Added: Connecticut (11 town senior centers in Storrs Mansfield, West Hartford, Woodbridge, New Milford, three in
  Bridgeport, Seymour, Bristol, Glastonbury and Bloomfield), Rhode Island (East Providence, Coventry, North Scituate),
  Washington, DC (Hayes Senior Wellness Center and two Iona dining sites), Delaware (Lewes), Vermont (East Montpelier,
  White River Junction), Idaho (Caldwell, Coeur d'Alene Casino in Worley, Shoshone-Bannock Casino in Fort Hall),
  Louisiana (Gretna Bingo Palace and the two Lafayette senior centers, read again), Nevada (ten casino bingo rooms and
  the Eureka senior center) and South Carolina (Marion, Mauldin, New Ellenton).
- Casino bingo rooms count as licensed halls when their own page prints session times. Where a page lists times
  without days (Edgewater, Plaza), the listing says so.
- Held out: Pierre (its page gives no bingo time and no current date), St. Matthew in Norwalk (its calendar series ended
  in June), a Meridian page that does not name the center, and leads with no street address or ZIP (North Charleston,
  Anderson County, West Baton Rouge).
- Not reached: Alaska and Wyoming (shared search budget ran out); the DC Lottery charitable events calendar showed no
  upcoming events.

A third pass added 14 more: Kansas (Bingo Casino's three Wichita halls; Sac & Fox, Golden Eagle and Prairie Band
casinos), Oklahoma (Creek Nation Casino Muskogee, Indigo Sky, Little Axe Community Center in Norman), Kentucky (St.
Henry in Elsmere, Bingo City Breckenridge in Louisville, Boone County Senior Center), North Dakota (Mayville) and
Wyoming (Alpine). Held out: a casino bar's bingo promotion in McAlester and Kodiak's once-a-month game after a
birthday lunch.

A fourth pass added 12: New York (Turning Stone's bingo hall in Verona; senior centers in Saugerties, Batavia, Mahopac,
Youngstown and Deerfield; Elks lodges in Ballston Lake, East Greenbush and Yorktown Heights, each saying the public may
play) and Iowa (National Cattle Congress in Waterloo, WinnaVegas in Sloan, Meskwaki in Tama). Held out: North Platte,
Nebraska (no year on the page, and the December 2026 newsletter lists no bingo), Rosebud Casino (it is in South
Dakota, not Nebraska), members-only senior club games, and pages with no day, time or street address. New York, Iowa
and Nebraska publish no statewide list of licensed games with places and times.

A fifth pass added 6: Louisiana (Zachary and Jewel J. Newman senior centers in East Baton Rouge Parish), Utah (Lehi,
Murray and Ogden senior centers) and Delaware (CHEER Community Center in Georgetown). Four more East Baton Rouge
centers were held out because their calendar PDFs gave different weekdays on two readings. South Dakota, Vermont,
Wyoming, Alaska and Idaho gave nothing new this pass; the shared search budget ran out partway through.

### Thin-result states, December 19, 2026

Visit counts showed ZIP searches with no or few games in California, Florida, Illinois, Pennsylvania, Minnesota, Georgia,
Colorado and New Jersey. Each regulator was checked again for a list of licensed games or licensees; none publishes one
this site can load (details and dates in each state's registry entry, `data/bingo-sources/registry.json`):

- **Colorado.** The Secretary of State's quarterly "Revenue by licensee" spreadsheet names every bingo-raffle licensee
  with its county and the number of bingo occasions it held, but no address, hall or days. It is a lead list: a charity
  with weekly occasions usually posts its hall and session on its own page. Recorded as `lead_only`.
- **New Jersey** (Active Registered Organizations PDF) refused the reader (HTTP 403). **Minnesota**'s site list sent the
  reader to a bot check. **Georgia**'s license verification did not load. None was worked around.
- **Illinois** offers a license lookup by name only. **California**, **Pennsylvania** and **Florida** license locally,
  and the city, county and treasurer offices checked (Los Angeles, San Diego, Stanislaus, Beaver, Berks, Philadelphia,
  Pinellas) publish forms and rules, not lists.

So the new listings are organizer schedules, read December 19, 2026 from the hall's, charity's or government's own page,
with the same evidence rules as before (a game is listed only when its page shows it is current, with a street address
and ZIP): Slammers Bingo (Lakewood) and The Bingo Company (Arvada), the two charity halls nearest Denver, each with its
full weekly session list, the Bingo Company's corroborated by the Secretary of State's 2026 report; Lankershim Bingo
(North Hollywood), the Mission Viejo Elks and Aquamaids Bingo (Santa Clara) in California; Seminole Brighton Bay's bingo
hall (Okeechobee) and the Gainesville Senior Recreation Center in Florida; American Legion Post 264 (Mableton), two City
of Savannah centers, Port Wentworth and the Bartow County Senior Center in Georgia; Crestwood's Biela Center in Illinois
(ZIP 60418 added to `zip-points-supplement.json` from the Census Geocoder); and the Parish of St. John Neumann (North
Cape May) in New Jersey. Held out: Barry's Bingo in Denver (open, per a licensee's page, but no session times found and
its site did not load), pages with no street address or ZIP (Miami Beach's North Beach Senior Center, Secaucus, whose
page gives two addresses), one-off events, and senior calendars whose bingo days change week to week.

Pages this session's network could not reach were read through `.github/workflows/fetch-bingo-sources.yml`, which
downloads a URL list on a `claude/bingo-listings-*` branch and commits the files there for reading; the raw files are
deleted before merge.

**Second pass, same day (29 places).** Aggregator lists (bingonearmetoday.com, bingo-nj.com, old CBS and Time Out
round-ups) were used only as leads; each place below was confirmed on its own current page, read December 19, 2026:

- **Minnesota (7):** Foxhole Bingo Lounge in Maplewood (Hill-Murray Fathers Club, license 04098-012; four sessions
  Tuesday to Sunday), Mystic Lake (Prior Lake), Seven Clans Red Lake, Lino Lakes Legion Post 566, Pine Island Legion
  Post 184, and the Rochester Elks' Wednesday game at Broadway Bar & Pizza and Thursday and Saturday games at Charlie's
  Eatery & Pub (each confirmed on the bar's own page too). The Gambling Control Board's downloadable site list hit the
  same bot check as its page and was left alone.
- **Pennsylvania (5):** Lutheran Settlement House's Wednesday morning bingo for 55+ in Fishtown (Philadelphia's first
  listing), Leesport Fire Company (Berks), Visitation BVM Parish in Dickson City (Lackawanna), Castle Shannon VFD and
  Legion Post 980 Plum (Allegheny).
- **Illinois (2):** St. Julie Billiart in Tinley Park (third Sundays) and Legion Post 208 in Arlington Heights (second
  and fourth Fridays, no posted start time). Chicago itself still has none: Copernicus Center's games say "cancelled
  until further notice", and no current own page was found for the other city leads.
- **New Jersey (2):** St. Thomas the Apostle, Old Bridge (five sessions, holiday closures noted) and Prospect Heights
  Volunteer Fire Company, Ewing.
- **Florida (4):** Bahia Shrine (Apopka), Miccosukee Casino (Miami), Legion Posts 274 (Fort Myers Beach) and 336
  (North Fort Myers). **California (2):** Viejas (Alpine, seven days) and Table Mountain (Friant, Sundays except the
  first). **Colorado (1):** Ute Mountain Casino (Towaoc). **Georgia (1):** VFW Post 5408 (Acworth).
- **Other thin states (5):** Legion posts in Avondale AZ, Newton MA, Little River SC, Vernon CT and McPherson KS.

Many American Legion posts publish a `/bingo` page on Legionsites with a dated footer; that network is now in the
registry's `organizer_networks`. Pages whose Legionsite subscription has expired, pages with no year, seasonal
(summer-only) games, military-installation halls and pages giving no street address were held out; each is named in
its state's `next` note in the registry.

**Third pass, same day (24 places, 2 of them "call for time").** The owner decided on December 19 that games whose own
page gives the days but no start time are listed with "call for time" (as Arlington Heights and Vernon were). Seasonal
games, undated pages, irregular week-to-week calendars and pages with conflicting addresses stay out. The Elks network
was the most productive source this time: the elks.org events list for each state (`events.cfm?State=XX`) shows weekly
bingo series with dates into 2027, and each lodge's facilities page gives its street address. Each place was read
December 19, 2026 on its own page:

- **Colorado (3):** Pop's Bingo Hall and Turn Of The Century Bingo in Aurora, the two big charity halls east of Denver,
  each with its full week of sessions and the charity that runs each one, and Summit County Elks 2561 (Silverthorne).
- **California (7):** Elks lodges in Ontario, Santa Barbara, Porterville, Yreka, Merced (Tuesdays, call for time) and
  San Bernardino (Thursdays on posted dates), and VFW Post 3261 in Gardena.
- **Minnesota (2):** West St. Paul Bingo Palace (two sessions daily, call for time) and Waconia Legion Post 150.
- **Pennsylvania (3):** Franklin Township Dist. 4 VFC (Lehighton), Ephrata-Reading Elks 115 and Bristol Elks 970.
- **New Jersey (3):** Elks lodges in Bridgewater (Somerville 1068), Brick and Millville.
- **Georgia (2):** Legion Post 40 (Ringgold) and Legion Auxiliary Unit 239 (Dahlonega).
- **Illinois (1):** T.H.B. Legion Post 187 (Elmhurst). Chicago itself still has no listing: no parish, post, lodge or
  senior center in the city was found with a current own page (leads checked are named in the registry).
- **Florida (1):** Tarpon Springs Elks 1719. **North Carolina (1):** Shallotte Elks 2854. **Iowa (1):** Des Moines Elks
  98 (Pleasant Hill).

Held out this pass (named in each state's registry note): pages dated only 2023 to 2025 (Hoggsbreath bar bingo in St.
Paul, Kankakee's Cameo Room, K of C 2112 Orlando), event listings that do not say where the game is played (Pueblo Elks
"Bingo Casino"), two posted dates with no stated pattern (Victor Elks), a county event page with no street address
(Brandon Rec Center) and news articles or third-party calendars with no own page behind them.

**Fourth pass, same day (9 places, 1 of them "call for time").** The productive source this time was charity bingo
halls run by drum and bugle corps, which post full weekly schedules on the corps' own sites. Each place was read
December 19, 2026 on its own page:

- **California (6):** Vanguard Bingo in Santa Clara and Redwood City (Santa Clara Vanguard), BD Bingo in Concord and
  Suisun City (Blue Devils; Concord's Tuesday and Sunday night games benefit the Aquanuts), U.P.S.E.S. in San Diego
  (Thursdays) and Santa Ana Elks 794 (Mondays, from the lodge's August 24, 2026 newsletter).
- **Colorado (1):** Bingo Oasis in Northglenn, with the charity for each session; the two slots the hall lists as
  "Available" are left out.
- **Georgia (1):** American Legion Post 9 in Brunswick (Mondays and Saturdays; ZIP from the post's own Zeffy page).
- **New Jersey (1):** St. Mary Byzantine Catholic Church in Hillsborough (Wednesdays and Saturdays, call for time: the
  page prints "10:30 p.m." while its kitchen volunteers work 8:30 a.m. to 1:15 p.m.).

Chicago, Illinois, Pennsylvania, Florida and Minnesota gained nothing: the leads found were Patch posts from 2010 to
2014, a 2015 CBS list, pages with no date, monthly or seasonal games, residents-only senior programs and sites that did
not load. Each is named in its state's registry note so the next pass does not repeat it.

**Fifth pass, same day (5 places, Illinois and Pennsylvania).** New source kinds were tried: Chicago and suburban
parish pages, park district and township senior programs, Moose, Eagles and Elks lodges, and county firemen's
association calendars. Each place was read December 19, 2026:

- **Illinois (2):** Worth Township's Early Bird Bingo at the township hall in Alsip (Wednesday mornings; event page last
  modified July 2026 with a December 23, 2026 date) and North Berwyn Park District's free Club 55 bingo in Berwyn
  (Mondays and Wednesdays, ages 55 and up; the page lists 2026 closures).
- **Pennsylvania (3):** American Legion Cloister Post 429 in Ephrata (Wednesdays, from the post's own August and
  September 2026 newsletters; ZIP from the Census geocoder), and Paradise Leaman Place Fire Company (Thursdays) and
  Columbia Borough Fire Department (Sundays), both weekly entries on the Lancaster County Firemen's Association
  calendar (lcfa.com/event/), a source worth checking for other counties' associations.

Chicago itself still has no listing: parish pages found only one-off or undated events, the Copernicus annex bingo says
"Schedule is TBA", and city senior centers post no bingo schedule. Residents-only (Orland Township), seasonal
(Leyden United Senior Club), members' (Elmhurst Park District) and address-less listings (Tuscola Moose, Mendota Moose,
Pleasant Hall VFC) are named in the registry notes.

**Metro pass, December 20, 2026 (17 places, California and New York).** Visitors' ZIP searches in both states still
came back empty or thin, so this pass looked in the big metro areas. Each place was read December 20, 2026:

- **California (12):** Sacramento area: Optimist Bingo Sacramento Hall and Optimist Bingo Grand Oaks (Citrus Heights),
  Thunder Valley (Lincoln) and Red Hawk (Placerville). Bay Area: Durant Square Bingo Hall (Oakland; the schedule gives
  door times only, so it is listed "call for time"), Santa Clara County Fairgrounds Bingo (San Jose) and the San Rafael
  Community Center's Wednesday bingo. San Diego: American Legion Post 6 (Wednesdays) and Sycuan's Saturday BAD Bingo
  (its daily session sheet is still from 2022). Inland and Central Valley: Morongo (Cabazon), Fantasy Springs (Indio)
  and Tachi Palace (Lemoore).
- **New York (5):** St. Charles Church (Staten Island), Blessed Trinity's St. Charles Hall (Buffalo), Fourteen Holy
  Helpers (West Seneca), Knights of Columbus Council 3481 (Oceanside) and Akwesasne Mohawk Casino Resort (Hogansburg).

The most productive new source was bingo halls' own websites in the cities (Optimist Bingo, Durant Square, the
Fairgrounds), found from bingonearmetoday.com's state guides, which are used as lead lists only. Two ZIP codes the
pages do not print (Buffalo's St. Charles Hall, San Diego Post 6) come from the U.S. Census Bureau geocoder, read
through the fetch tool. Leads held out are named in each state's registry note.

**East pass, December 20, 2026 (11 places, Massachusetts, New Jersey and Pennsylvania).** Visitors' ZIP searches in
Pennsylvania, New Jersey, Illinois, Colorado, Massachusetts and Texas came back thin or empty in the week before. Parish
bulletins (sponsors.bonventure.net, files.ecatholic.com, church-bulletin.org) and town council-on-aging pages gave the
most; discovermass.com gives each parish's own site. Each place was read December 20, 2026:

- **Massachusetts (3):** Concord Council on Aging at the Harvey Wheeler Community Center (Wednesdays at 1 p.m.), the
  Upton Center (Thursdays 1 to 3 p.m.) and Sacred Heart-St. Catherine of Sweden Parish, Worcester (Fridays).
- **New Jersey (6):** Church of the Visitation, Brick (Tuesdays 11 a.m.); Our Lady of Mount Carmel, Lyndhurst (Thursdays
  and Sundays); St. Helena, Edison (Thursday, Saturday and Sunday); St. Ambrose, Old Bridge (Wednesday morning, and
  Saturday, Sunday and Monday nights); St. Elizabeth Ann Seton, Whiting (Mondays 12:30 p.m.); Church of the Holy
  Trinity, Bridgewater (Fridays).
- **Pennsylvania (2):** Our Lady of Perpetual Help's Wednesday afternoon 55+ bingo at St. Mary of the Assumption,
  Glenshaw (call for time: the parish's bingo page and calendar give different times), and Holy Guardian Angels,
  Reading (Sundays; back January 17, 2027 after a holiday break).

Illinois (Chicago still has none), Colorado and Texas gained nothing; Texas already loads the state's hall locator. The
Massachusetts Lottery's bingo locations page needs a browser. Leads held out or still to check are named in
data/bingo-sources/registry.json. The new listings use their ZIP code point until the street-address geocode workflow
next runs.

**Chicago and Massachusetts Lottery pass, December 20, 2026 (65 places, Illinois and Massachusetts).** Two sources that
the text reader could not open were read in a browser. Each place was read December 20, 2026:

- **Chicago (9), the city's first listings:** Chicago Park District bingo programs from the district's own activity pages
  (ActiveNet), Winter 2027 session (January to March 2027): Amundsen, Bessemer (Tuesdays and Thursdays), Kosciuszko,
  Mozart, Scottsdale Playground, Smith, McKinley (second Fridays) and Tilton (second and fourth Fridays) parks, free for
  ages 60 and up, and Brooks Park (Thursday evenings, ages 18 and up, $11.50 for the session). Each page gives the park's
  street address and phone; ZIP codes are from the Census geocoder. Sign-up is through the park district, and each
  listing says so. Recheck them each season.
- **Massachusetts (56):** the Massachusetts Lottery's list of licensed bingo games by town
  (masslottery.com/about/charitable-games/bingo/bingo-locations-by-town-city), the state's own list, which marks inactive
  and seasonal games. Inactive, winter-closed and summer-only games were left out. The list has no ZIP codes, so each
  street address was matched with the Census geocoder; one that did not match (Chelmsford) was left out.

The Illinois Department of Revenue's license search (by city or county) now shows an hCaptcha check and was not used.
Rhine VFW Post 2729 and St. Turibius in Chicago hold bingo licenses but have no schedule on an own page found yet; the
Irish American Heritage Center's bingo is monthly with no fixed day. Details are in data/bingo-sources/registry.json.
Colorado and Texas were not reached this pass.

**Colorado and Texas pass, December 20, 2026 (1 new place, 1 hall expanded).** Visitors in Colorado found few results.
Both states' official lists were read through the fetch workflow (`.github/workflows/fetch-bingo-sources.yml`):

- **Texas:** the Department of Licensing and Regulation's open dataset of bingo conductor locations (data.texas.gov
  `vwqp-9wj8`, rows updated December 14, 2026) confirms the Hall Locator load is close to complete: 273 of the 284 street
  addresses with a regular conductor license are already listed. The 944 non-regular (occasional) licenses are one-off
  events and stay out. Two regular halls are new (Daytime Bingo in Midland, Salon San Martin in San Antonio), but the
  dataset has no days or times and the Hall Locator returned 502 Bad Gateway all day, so they wait for the next locator
  read. Nine others have every licensee on administrative hold and stay out.
- **Colorado:** the Secretary of State's list of 16 licensed landlords (the commercial halls) shows which halls are
  still missing. Carefree Bingo (Colorado Springs) now carries its full daily session list and the charity for each
  session from the hall's own site, with its own ZIP code (80917) and phone. Victor Elks Lodge 367 was added from its
  facilities page (first and third Saturdays at 6 p.m., "open to all"), confirmed by six dated sessions on elks.org.
  Barry's Bingo and Turn II Bingo (Denver) no longer have working websites, Gold Mine Bingo's site shows a bot check, and
  Bingo World, the Evans Moose hall and the Pueblo Eagles hall have no own page found; the registry lists them as leads.

**Lapsed-license check, December 20, 2026 (3 Texas halls hidden).** The owner's rule: take down what has passed, so a hall
whose state license is no longer active comes off Find Bingo. Each state list that is public and readable was compared with
every listing, through the fetch workflow; only clear official evidence takes a hall down, and ambiguous cases stay listed and
are named in the registry. A hall taken down is hidden, not deleted (`data/hidden-listings.json`, now applied to every state's
lists, hall pages and sitemap as well as Ohio's), with its reason, source and date, so a state list's next import does not
bring it back and it can return in one edit.

- **Texas** (TDLR conductor locations, rows updated December 14): hidden American Legion Post 547 (Nixon) and St Ambrose
  Catholic Church Auditorium (Houston), which hold no license of any kind, and Daytime Bingo at 3303 W Illinois Ave
  (Midland), whose charities moved their licenses to 1001 Austin St. No listed hall is on administrative hold. Twelve halls
  whose only licenses are in their grace period stay listed (the registry names them).
- **Indiana** (list as of December 18): every license still listed; six that expired November 30 were renewed to
  November 30, 2027 and show again.
- **Ohio** (AG report printed December 18), **Virginia** (still the September 1 directory), **New Mexico**, **Montana**
  (November 30 list) and **Colorado** (2026 landlord licenses): nothing to take down. Montana's Reno Club now shows a
  Laurel address on the list and stays listed at its Billings hall.
- **Not rechecked:** Michigan, Wisconsin and Missouri (their lookups need a browser), Mississippi (map), Minnesota and New
  Jersey (blocked), and the Texas Hall Locator (502 Bad Gateway all day). Massachusetts was read the same day in its own pass.

## The domain

findbingo.org is registered and hosted on Cloudflare (set up November 16, 2026). The Cloudflare
project is the Worker **ohio-bingo** (static assets only), connected to the Ohio-Bingo repository:
production branch `main`, no build command, root directory `/`, and the deploy command

    npx wrangler deploy --name ohio-bingo --assets ./findbingo --compatibility-date 2026-11-13

so only the `findbingo` folder is published (the national page, and the Ohio finder in `ohio/`). `findbingo.org` and `www.findbingo.org` are attached
under the Worker's **Domains** tab, and Cloudflare creates the DNS records for them.

## Ohio: one finder, one front door

Travis's direction (November 16, 2026): findbingo.org holds every finder, state by state, and
ohiobingo.org is the Ohio front door where Veteran Home Guardians operates.

- The Ohio Bingo Finder is served at https://www.findbingo.org/ohio/ from `bingo-site/findbingo/ohio/`
  (built by `scripts/bingo_site.py`). `_redirects` forwards /oh, /OH and /Ohio to it. No rule matches
  `/ohio/` itself, because that would loop.
- https://www.ohiobingo.org/ (Wix) is for halls, claims, Ohio law and partnering with Veteran Home
  Guardians. Its "Find a Game" links go to findbingo.org/ohio/.
- bingo.vethomeguard.org is retired. GitHub Pages still answers there from the root of the Ohio-Bingo
  repository, but every page is a forwarding page that keeps the ZIP search and #anchor, so printed
  posters and QR codes still work. The `CNAME` file and the DNS record are what keep those forwards
  answering.
- The guide's `bingo.html` is the build source and test fixture. On guide.vethomeguard.org it forwards
  to findbingo.org/ohio/ and names it as canonical; it is not in the guide's sitemap.
- Other states are plain directories. Partnerships there are meant for local organizations in each
  state, not Veteran Home Guardians.

## The other free guides (added November 28, 2026)

Every Find Bingo page, the Ohio finder's included, ends its footer with a "More free guides" line naming the
Veteran Resource Guide, Mobility Talk, Yoga Mom Talk, Nina's Map, Abuse of Office, The Reefer and Earth Rules, each
with who it is for (owner direction: the guides promote each other). It is added by `scripts/related_guides.py`
through the build's finishing step, so `bingo-site/findbingo/` and `findbingo-site/` stay identical, and it is kept
off paper like the footer's other lines. The print-only poster has no footer and no line.

## Related work

Open draft PR #116 (`codex/bingo-multistate`) adds starter pages for Pennsylvania, New York,
Washington and Utah under bingo.vethomeguard.org/states/. It does not overlap these files. If it is
merged, its Pennsylvania records can be folded into FindBingo.org so there is one national finder.

## Featured bingo events ($100)

Owner direction, November 20, 2026. A hall or group can have a dated bingo event (a special bingo night, a
fundraiser, a holiday game) featured for $100. It shows in its own box labeled "Featured events · paid listings":

- on the home page, for ZIP searches within the chosen distance of the event and when its state is picked;
- on its state's page, above the county list;
- on the Ohio finder (findbingo.org/ohio/) for Ohio events.

It shows from the day it is added until the day of the event (Eastern time), then hides itself. It never adds
to, removes or reorders the free listings, and the event's own link is marked `rel="sponsored"`.

To add one, after it is paid: add an entry to `data/findbingo-events.json`, then run
`python3 scripts/build_public.py`.

```json
{"id": "oh-marengo-fire-dec", "title": "Fire Department Fundraiser Bingo", "host": "Marengo Volunteer Fire Department",
 "address": "1 Firehouse Road", "city": "Marengo", "state": "OH", "zip": "43334", "date": "2026-12-05",
 "start": "18:30", "end": "21:00", "details": "Early bird at 6 p.m. Proceeds buy new turnout gear.",
 "phone": "419-555-0100", "url": "https://example.org/event", "paid_on": "2026-11-20"}
```

Required: `id`, `title` (90 characters at most), `host`, `address`, `city`, `state`, `zip` (in that state),
`date`, `start` (24-hour HH:MM), `details` (200 characters at most) and `paid_on`. Optional: `end`, `phone`
(555-555-5555 form) and `url` (https). `paid_on` stays in this file and is not published. The event must be run by a
group allowed to hold bingo where it takes place. `tests/findbingo-events.cjs` checks all of this.

## Shop: bingo gear and gifts (draft, November 25, 2026)

findbingo.org/shop/ lists hand-picked bingo gear and gifts (daubers, bags, large-print and no-ink options, home and
party sets, lucky charms, sweatshirts), from `data/findbingo-shop.json`, built by `shop_page` in `scripts/findbingo_site.py`.
Each pick links to a store search with **no affiliate ID** until Travis joins a program and fills in `AFFILIATE_TAGS`
(a tagged link is then marked `rel="sponsored"`). The page discloses commissions, shows no prices or star ratings
(they change, and Amazon's terms limit showing its ratings), never ties a purchase to a donation (Amazon's operating
agreement bars that), and names no brand as a partner until it has agreed. Halls are reminded that paper and cages for
a licensed game come from a licensed distributor in most states.

## Hall books for Ohio (first version, December 3, 2026)

findbingo.org/halls/books/ keeps an Ohio bingo hall's records for paper bingo: traditional games and paper instant
tickets. Travis asked for it on December 3, 2026 ("Build it"), simple like the rest of the sites: the page asks "What do
you want to do?", a search box takes people to the answer or the task, and the usual tasks are one tap away.

- **Files:** `templates/findbingo/books-core.js` (the math and Ohio's rules, no page code), `books.js` (the screens),
  `books.css`; `books_page` and `nested` in `scripts/findbingo_site.py`. Tests: `tests/findbingo-books.cjs`.
- **What it does:** the Attorney General's Bingo Daily Session Summary (money in, instant bingo gross profit, prizes,
  deposit check), the Instant Ticket Tracker (columns A to P with the form's math, distributor fees, sales tax, print and
  CSV), bills from the 2915.01 expense list, bank deposits and a check register, gifts of net profit with the 2915.101
  share for veteran, fraternal and sporting groups, flags (cash payments, rent caps, $600 and W-2G prizes, deposit
  mismatches, over or short deals, more than 9 sessions a week, the November 1 inventory), and the year's totals.
- **Privacy:** everything stays in the browser's own storage on the hall's device (`fb-books`, `fb-books-meta`). Nothing
  is sent anywhere; people back up to a JSON file and open it on another device. Winners' names and Social Security
  numbers are never typed in: the page asks only that they are on the paper record.
- **Not covered:** electronic instant bingo (a licensed, lab-tested system in Ohio), filing anything with the state,
  other states.
- **Held back until Travis says:** `noindex`, not in the sitemap, not linked from the halls page or anywhere else, no
  AdSense (`NO_ADSENSE`), no prices, nothing sent to the Attorney General. Which company sells it is his call.
- Rules as read December 3, 2026: Ohio Revised Code 2915.01, 2915.09, 2915.10, 2915.101; OAC 109:1-4; the AG's Instant
  Ticket Tracker (Rev. 7/26) and Bingo Daily Session Summary.

## Magic: The Gathering stores and prices (December 4, 2026)

findbingo.org/magic/ helps people start playing Magic: The Gathering without the marketing: a plain beginner's guide
(`magic/start/`), a store finder by state (`magic/ohio/`) with a map, ZIP search and filters (runs Magic events, has
an online shop, ships), and a price page (`magic/ohio/prices/`) comparing what local stores with public online shops
charge for sealed product against TCGplayer's market price. Travis asked for it on December 3, 2026 ("the perfect guide
that somebody would want if they wanted to start playing Magic the Gathering and didn't want to deal with the corporate
bullshit"); he said findbingo.org or a new site were both fine, and it went into findbingo.org because he prefers no new
sites.

- **Files:** `scripts/findbingo_magic.py` (pages, called from `findbingo_site.py`), `scripts/magic/mine.py` (the
  monthly read), `scripts/magic/wpn.py` (Wizards' store locator), `scripts/magic/match.py` (naming rules that decide
  which store listing is which TCGplayer product), `tests/magic.py`, `.github/workflows/magic-index.yml`. Data:
  `data/magic/<st>-stores.json`, `<st>-prices.json`, and `<st>-run.json` (what was read and skipped). Pages are built only
  for states with data (`LIVE` and `BOUNDS` in `findbingo_magic.py`).
- **Sources:** Wizards Play Network stores from the Wizards Store & Event Locator's public search pages (listed in its
  sitemap; robots.txt closes only `/api/` and `/auth/`, which are never read). Other game, hobby and comic shops come from
  OpenStreetMap as leads only and are listed only when their own website mentions Magic. Each store's own home page
  says which shop platform it runs. Shopify and BinderPOS stores publish their catalogs as JSON: only their Magic
  collections are read (their `/search` pages are closed by robots.txt and never read), and `meta.json` says which
  countries they ship to. The baseline is TCGplayer's market price from tcgcsv.com's daily copy. Pins come from
  OpenStreetMap, else the Census Bureau's address finder, else the middle of the ZIP code (`pin` says which).
- **Rules:** robots.txt respected on every host, one request at a time per site with a per-site budget; a site that
  refuses or asks for a bot check is skipped and noted, never worked around. No store is contacted. Big chains
  (GameStop, Target) are left out: this is a guide to local game stores. A listing is compared with TCGplayer only when
  its title names one kind of sealed product and one set (or one Commander deck) and exactly one TCGplayer product has
  that key; anything less certain is left out rather than guessed. No card pictures. The Fan Content Policy notice is
  on every page. No store counts in page text.
- **Refresh:** the 6th of each month at 09:17 UTC, or by hand (Actions, "Refresh the Magic store and price index",
  states `OH`). It commits to main only after the build, `--check`, `validate_public.py`, `tests/magic.py` and the AdSense
  scope test pass. If a run finds under 60% of last month's stores (the locator down, a block), it keeps last month's
  lists and stops.
- **Gaps:** single cards (stores' search pages are closed, and catalogs mix thousands of singles); shops on platforms
  without a public catalog (Square, Wix, TCGplayer Pro, Crystal Commerce) are listed but not priced; stores with no
  website, or only social media, are listed from Wizards or not at all; WPN Premium status is not on the locator pages.
- **Next states:** add the state to `LIVE`, `BOUNDS`, `wpn.TOWNS`, `wpn.STATE_ZIP` and `mine.STATE_NAMES`, then run the
  workflow with that state code.
