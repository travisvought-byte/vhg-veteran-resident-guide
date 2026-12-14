# Resource mining

How new listings are found, traced and checked before they reach a state edition. The pipeline lives in
`scripts/mining/` and `data/mining/`, follows the evidence rules in [Maintenance](MAINTENANCE.md), and can be rerun
from a cold start with the commands below.

## The pieces

| Piece | File | What it holds |
| --- | --- | --- |
| Source registry | `data/mining/sources.json` | Every discovery source: who publishes it, how it is read, what it yields, its evidence level, its recheck cadence and its status. |
| Harvest files | `data/mining/harvest/<source id>-<date>.json` | What one source said on one day, row by row, with how it was read. |
| Snapshots | `data/mining/snapshots/<source id>/<date>.json` | Raw open datasets fetched by the monthly workflow, with the download URL and a sha256. |
| Candidates | `data/mining/candidates.csv` | Every harvest row, normalized, deduplicated and matched against what is already published. |
| Source ledger | `data/mining/source-ledger.json` | Every source behind a published record, with its oldest review and the date it is due again. The recheck queue. |
| Coverage | `data/mining/coverage.json`, [COVERAGE.md](COVERAGE.md) | Each state's county reach, records and evidence strength, ranked thinnest first, plus the country pages. |

## Evidence ladder

Every harvest row and every published record maps to one level.

- **A**: the agency itself confirmed the contact, and the confirmation is recorded.
- **B**: the official source was read in full: page text, PDF, spreadsheet or open dataset.
- **C**: an official source seen only through a search excerpt, page metadata or a partial read.
- **D**: a secondary published directory, such as an association guidebook or a national directory.
- **E**: a lead only, such as a social post, an unofficial aggregator or AI output. Never published.

Search results are leads. A page that failed to load, asked for a bot check or refused the request is not a review:
note it in the source registry and skip it. Never work around a block.

## Source statuses

`active` is used in the pipeline. `benchmark` gives counts for the coverage report and no listings. `manual` is read
by a person or assistant and recorded as a harvest file. `to_verify` is named but not yet opened. `needs_owner` would
need an account, key or payment, which is the owner's decision (a keyed source the owner has set up, like the VA
Facilities API, is `active` with a `key_env` naming its secret). `rejected` is too old or not official.

## Rerun from a cold start

Offline steps, any machine:

```
python3 scripts/mining/coverage.py      # which states are thinnest
python3 scripts/mining/ledger.py --due  # which published sources are due for a recheck
python3 scripts/mining/candidates.py    # what the harvest files add, and what conflicts
python3 tests/mining.py                 # registry, harvest files and generated reports are consistent
```

Network step, run monthly by `.github/workflows/mine-sources.yml` (or by hand from Actions, "Run workflow"):

```
python3 scripts/mining/fetch_open_data.py
```

The workflow pushes its results to a `mining/run-<date>` branch for review. It never changes a published edition.
When the repository secret `ANTHROPIC_API_KEY` is set (the Veteran Home Guardians Claude Console organization's key),
`.github/workflows/mining-review.yml` then has Claude move the `new` candidates that hold up into their state editions
and open one draft PR from that branch for a person to review. It does not browse the web or publish sandbox VA data.

The committed coverage report, ledger and candidates table are snapshots: they are refreshed by that workflow and
whenever a harvest is added, so a change to a state's data does not have to regenerate them. `tests/mining.py` checks
that the builders run and that the registry and harvest files are sound; `--check` on each script compares against
the committed snapshot when you want that.

## Adding a harvest

1. Pick the thinnest state in [COVERAGE.md](COVERAGE.md), and its official source from `sources.json` (add one if it
   is new, with status `active` or `manual`).
2. Read the source itself in full. Write `data/mining/harvest/<source id>-<date>.json` with `source_id`, `source_url`,
   `source_title`, `retrieved_on`, `review_method` (a method on the evidence ladder) and `how_read`, then one row per
   listing: `state`, `county`, `category`, `name`, `organization`, `phone`, `other_phones`, `address`, `hours`,
   `confidence` (`clear` or `uncertain`) and `note`. A row with no phone, or a value the source does not tie to it, is
   `uncertain` and its note says why. Leave out personal names, personal emails, cell and fax numbers, except an
   office contact's first name (`contact_first_name`, owner's decision of December 14, 2026; never a surname).
3. Run `python3 scripts/mining/candidates.py`. Rows marked `new` are ready to move into the state's source sheet
   (`data/source/states/<code>.json`, then `scripts/make_county_state.py`). `phone_conflict` and `uncertain` rows wait
   for a person.
4. Run the offline steps above and the repository checks, and commit the harvest, the edition and the regenerated
   reports together.

## The Claude harvest job

`.github/workflows/claude-harvest.yml` does step 2 above, on the Claude Console keys listed in
`data/mining/claude-accounts.json` (each a repository secret: `ANTHROPIC_API_KEY`, the Veteran Home Guardians
organization's key, then `ANTHROPIC_API_KEY_200`). It calls the Messages API directly, which the organizations' prepaid
credits cover; the `@claude` and mining-review jobs run Claude Code, which those credits do not.

- `data/mining/claude-accounts.json` lists each key with its `budget_usd`, kept under its credit, and `stop_on`, the
  credit's last day. Keys are used in that order; a state bills to the first key with room for `state_reserve_usd`,
  and when the API says a key's credit is used up the state is tried once on the next key. Find Bingo's Claude job
  (docs/BINGO-PIPELINE.md) shares the keys and the spend ledger. A key made at the organization level rather than inside
  a workspace needs that account's `workspace_id` (the Console's Settings, Workspaces page lists it; it is not a
  secret): the jobs send it as the `anthropic-workspace-id` header, which the API requires for such a key.
- `data/mining/claude-harvest.json` holds the model (Sonnet), each state's settings and the per-call cap
  (`max_cost_usd`: the job counts the tokens first and makes no listing call when the most it could cost is over it).
- For a state marked `discover`, Claude's web search names, for each county that still shows only the statewide line,
  the county government page that gives its veterans service officer, a dozen counties per call, looking first for
  one official list that covers many. Those are leads, never sources: addresses on a government host (`.gov`, `.us`,
  `.mil`, or a state agency host named under `official_hosts`) are read; a host that carries the county's name (many
  small counties use `.org`) is read but its rows are `uncertain` until a person confirms the site is the county's; the
  rest are listed as not taken. A state's search stops at `discover.max_cost_usd`. A state can also list fixed `pages`; one marked `skip` (Arizona, whose site refuses
  GitHub's servers) is not read.
- `scripts/mining/harvest_with_claude.py` reads every page on the runner. A page that fails to load, refuses the
  request, redirects to another site or shows a bot check is skipped and listed, never worked around. Claude lists the
  offices from the page text in a few calls; the script then checks each phone, address and hours value against the
  page text, drops fax and cell lines and emails, and marks a row `uncertain` when it has no phone or the page does not
  name its county. The harvest records every page read, skipped or not taken and says Claude did the search and the
  listing.
- `topic_queue` entries (`MI:legal_aid`) harvest one kind of program for one state, as set under `topics`
  (independent living centers, long-term care ombudsman programs, civil legal aid). A state that already publishes
  records of that kind (or, with the topic's `thin_below`, at least that many) is passed over at no cost. Each topic reads its fixed `pages` (the ILRU directory for centers
  for independent living, plus any `state_pages` for that state) and, when it is marked `discover` (unless the state
  is in `pages_only`) or none of them loads, searches for official pages. A
  topic marked `own_sites` also reads a program's own website (never a directory, social or review site); a row from
  one is `uncertain` unless the page is the program's own and prints its name. A row lists only the state's counties
  that the page prints, and is `uncertain` when the page names none and does not say the program is statewide.
- Every run, with its searches, calls and cost, goes into `data/mining/claude-harvest-spend.json`. The job runs each
  state in `queue` and entry in `topic_queue` that the ledger does not yet show at its `pass` (raise `pass` to search again),
  and stops before a state when no key has room for `state_reserve_usd`, or after `max_minutes`.
  If the checks after a run fail, the job still commits the ledger and keeps the harvests as a run artifact, so
  nothing paid for is lost.
- Run it from Actions ("Run workflow", with a state code), which pushes a `mining/harvest-<state>-<date>` branch and
  opens a draft PR, or change `queue` in the config on a `claude/` branch, which commits the harvests and the ledger to
  that branch. `--dry-run` reads and sizes the fixed pages with no Claude call. A person checks every row before it
  moves into a state edition.

## The Claude mobility job

`.github/workflows/claude-mobility.yml` does the same for Mobility Talk's country pages (travisvought-byte/mobility),
on the same keys and spend ledger (job `mobility`). Each entry in `data/mining/claude-mobility-world.json`'s `queue` is
a country code and a section (`start`, `money`, `equipment-home`, `work`, `rights`); one the site already lists is
passed over at no cost. Claude's web search names the agency's or national body's own page (never social media, news,
an encyclopedia or a directory); `scripts/mining/mobility_world_with_claude.py` reads it once, skips a page that fails,
refuses or shows a bot check, and keeps a row only when the page prints the service's or organization's name as
Claude copied it, and a phone only when the page prints it. The rows, in the mobility repository's research format,
land in `data/mining/mobility-research/`; a person stages them there with `scripts/mining/stage.py`, looks them over
and promotes them. Raising `pass` reruns the queue as a second pass: the search is given the pages earlier passes read
(which failed or showed no service) and asked for different ones, those pages are never read again, and the research
file name ends in `-p<pass>`.

## Cadence

Monthly: the open-data fetch and coverage report (the workflow). Quarterly: veterans offices, aging agencies and
ombudsman contacts whose ledger `due_on` has passed (90 days). Twice a year: programs (180 days). Each pass starts
with the thinnest states.

## What is not mined

Paid data, anything behind a sign-in, and sites that block automated reading.

## The VA Facilities API key

The VA Facilities API is the one keyed source. The owner registers the free developer key at developer.va.gov and
adds it to this repository as the Actions secret `VA_FACILITIES_API_KEY` (Settings, Secrets and variables, Actions,
New repository secret). No one else handles the key: it is not written in any file, issue, note or message. The
workflow passes it to `fetch_open_data.py`, which sends it only in the `apikey` request header. The key is a sandbox key,
so the registry points the source at `sandbox-api.va.gov`. When the VA grants production access, set the repository
variable `VA_FACILITIES_API_BASE` (Settings, Secrets and variables, Actions, Variables) to
`https://api.va.gov/services/va_facilities/v1/facilities`; nothing else changes. If the configured host refuses the
key, the fetcher tries the other host once. Each snapshot records which environment answered. Sandbox data is a
benchmark: a listing built from it is checked against production or the facility's own page before it is published. Without the secret, the run marks the source as skipped and carries on. No advertising code is added to the guide.

## Publishing VA locations

The VA Facilities API snapshot lands on the monthly `mining/run-<date>` review branch. To publish a batch of states:

```
git fetch origin mining/run-<date>
git show FETCH_HEAD:data/mining/snapshots/va-facilities-api/<date>.json > /tmp/va.json
python3 scripts/mining/va_listings.py --snapshot /tmp/va.json --states AZ,MA,WY   # or --states all
python3 scripts/build_public.py
python3 tests/mining.py
```

`va_listings.py` writes `data/public/va-facilities/<st>.json`: closed and temporarily closed facilities are left out,
rows are unique by VA facility id (and by name, address and phone), phones already in the state's guide are marked
`also_in_guide`, and each row cites its VA page and the retrieval date. `build_public.py` then builds `va-locations/<st>/` and
links it from the state's guide. Rerunning with a newer snapshot replaces a state's file in full.
