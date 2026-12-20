# North Carolina referral edition

Published October 20, 2026. The 13th state covers all 100 counties with 79 resource records: 33 shared federal/national resources, 14 state programs, 16 aging agencies and 16 ombudsman regions. County veterans office contacts are separate from resource records.

## County routing and evidence

89 county contacts use the state’s full 2024–2025 county directory or current official county pages. Eleven use the current official state service-center map and phone table: Bertie, Camden, Caswell, Currituck, Forsyth, Graham, Lenoir, Pasquotank, Swain, Tyrrell and Wilson. These are regional offices, never represented as separate county offices. County names match the official NCDHHS DSS map; there are no independent cities or county/state-name collisions.

Current county pages correct Anson (704-465-0086), Guilford (336-641-4684) and Mecklenburg (704-336-2102). Older conflicting/malformed values remain in the source comparison. Lincoln (704-736-8506) is absent from the county extract and is sourced from its current county page. Forsyth is also absent and uses its assigned Clemmons state center. Bertie’s older county phone remains unresolved; its official Elizabeth City regional assignment provides the contact route. Durham uses the county office; no phone is invented for the Durham VAMC center mentioned only in the state map.

Aging and ombudsman maps each have 16 county groups (A–G and J–R), maintained as separate records and contacts. Aging phones are general agency routing numbers. The state-linked ombudsman DOCX (metadata modified May 7, 2026) supplies specific regional program routes. The former Isothermal and Triangle J names remain explained alongside the current Foothills and Central Pines names. Tribal service eligibility is not inferred from county membership.

## Practical limits

- Contacts are published-source referrals, not telephone confirmations. Most county veterans contacts have not been independently rechecked on every county website; their 2024–2025 source period is visible.
- Options counseling is a local service for people age 60+ and their representatives, not a verified all-age statewide ADRC hotline. It and caregiver support use county aging contacts rather than invented statewide intake numbers.
- The NCDHHS Customer Service Center is labeled general routing. NC 211 provides broader community navigation.
- CAP/DA requires its own financial, disability, care-level and NC Medicaid Direct rules. Policy 3K-2 (amended September 1, 2025) requires assessment, service-plan documentation and authorization. It excludes new-construction modifications and nonportable alterations to rented homes.
- As reviewed October 20, 2026, Independent Living has paused new/additional purchased services since August 1, 2026, with all four priority categories closed. Applications can still be processed for the waiting list; this is not a promise of ramp funding.
- Fayetteville State Veterans Home is closed for replacement according to its official page, despite remaining linked from the homes index. The guide explicitly notes this.
- Local providers, veterans posts, senior centers, hours, waitlists, funding balances and individual admissions are not exhaustively mapped.

The [research notes](../research/returns/R-06-NC/notes.md) contain the complete source table, conflicting values, boundaries and checker output. No agency was contacted.

## Validation

The research checker reports 0 errors and 2 explained warnings for programs routed through local agencies without a dedicated statewide intake number. Build synchronization, all-state routing tests and North Carolina browser, mobile, assistant and print checks are required before publication.

## Independent living, legal aid and VA health care (2026-11-04)

12 records were added to `data/public/nc-programs.json`, bringing the public resources to 97.

- **Centers for Independent Living (7 records, `nc-cil-*`).** Taken from the ILRU national directory for North Carolina, with full page text reviewed. The list covers 6 centers plus the Asheville branch of disABILITY Partners, with county lists as published. 42 counties are covered. The other 58 rely on statewide routing (NC Independent Living, the ADRC and aging agencies). Websites the directory lists only as http are given in the next step, and the card links to the ILRU page.
- **Legal aid (4 records, `nc-legal-*`).**
  - Legal Aid of North Carolina: statewide helpline 866-219-5262. The next step also names the Veterans Law Project voicemail line, 919-850-5959.
  - LANC Senior Legal Helpline for age 60+: 877-579-7562.
  - Pisgah Legal Services: Pisgah says it serves 18 counties and the Qualla Boundary but publishes no list. The card covers the 11 counties where it has offices, and the next step tells people in other western counties to call.
  - Charlotte Center for Legal Advocacy: Mecklenburg only, because the published area ("Charlotte metro and west-central NC") has no county list.
- **VA health care (`nc-vahealth-systems`).** One statewide card for the four medical centers (Asheville, Durham, Fayetteville, Salisbury) and their main phones. VA publishes county counts, not county lists, so no counties are assigned.

All records come from official pages or official search excerpts. None were telephone-confirmed.

## Office street addresses (December 20, 2026)

88 county records carry the office address and hours printed in NCDMVA's 2024–2025 Resource Guide county directory (milvets.nc.gov, pages 6–9; stored copy dated December 14, 2026), cited in `address_evidence`. Chatham, Edgecombe, Iredell, New Hanover and Pender also list their second office in `other_offices`; Edgecombe's main address is the Tarboro office, whose phone is the record's. Camden, Currituck and Pasquotank (Elizabeth City Veterans Service Center) and Lenoir (Kinston center) match the directory's office and phone. Left without an address for a person to decide: Anson, Bertie, Caswell, Graham, Guilford, Swain, Tyrrell and Wilson (record phone differs from the directory's office), Beaufort (directory prints ZIP 27983, which is Windsor's, for Washington), Mecklenburg (phone not readable), and Forsyth and Lincoln (not in the directory). Alexander's Bethlehem library site was not added because its printed ZIP does not match Hickory.
