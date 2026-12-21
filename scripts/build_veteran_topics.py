"""Build five topic pages for every veteran (November 30, 2026), laid out like va-claims-appeals.html:

  beneficiary-travel.html  VA travel pay: who qualifies, mileage and the deductible, filing in BTSSS within 30 days,
                           special mode transportation (ambulance, wheelchair van)
  community-care.html      VA community care: the eligibility standards, getting a referral, the urgent care benefit,
                           the MISSION Act
  women-veterans.html      Women veterans: the Women Veterans Call Center, Women Veteran Program Managers, maternity
                           care coordination, MST (links to mst.html)
  lgbtq-veterans.html      LGBTQ+ veterans: VA care coordinators, Don't Ask, Don't Tell discharge upgrades (DoD's
                           review, the Discharge Review Boards and Boards for Correction), VA benefits after an upgrade
  homeless-veterans.html   Homeless or about to be: the National Call Center for Homeless Veterans, HUD-VASH, SSVF,
                           Grant and Per Diem, Health Care for Homeless Veterans, stand downs, and each state guide's
                           housing list
  va-health-care.html      Getting VA health care (December 19, 2026): who qualifies, the four ways to apply (VA Form
                           10-10EZ), what to have ready, the 8 priority groups and what happens after you apply
  dental-care.html         Dental care (December 11, 2026): when Original Medicare pays for dental work (the "inextricably
                           linked" rule: transplants, heart valve surgery, cancer treatment, dialysis), Medicare
                           Advantage, Medicaid, nursing home duties under 42 CFR 483.55, VA dental classes, VADIP, and
                           the guide's state and county veteran dental programs
  diabetes.html            Diabetes (December 21, 2026): VA diabetes care (DSMES, MOVE!, PAVE foot care, eye exams and
                           TeleEye), type 2 diabetes and Agent Orange (38 CFR 3.309(e), the locations and dates), how VA
                           rates diabetes (diagnostic code 7913, 38 CFR 4.119), VA medication copays, insulin outside VA
                           (Medicare, two drugmakers, Ephraim's Law), caregivers, low blood sugar and DKA (CDC), and each
                           state's county veterans offices and VA locations

Run by scripts/build_public.py. Every fact on a page comes from a page in that page's sources (VA, DoD, HUD and the
Code of Federal Regulations on eCFR), read on CHECKED. A figure no official page stated was left out. VA changes the
mileage rate, the deductible and the call center hours: recheck them with the sources. The pages' symbols and figures
are added by scripts/page_visuals.py like the other topic pages; the crisis lines sit near the end of each page, never
as a banner at the top (Travis, November 28, 2026).
"""
import json
from html import escape
from pathlib import Path

import visuals
from build_core_care import CSS, report_link

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = 'https://guide.vethomeguard.org/'
CHECKED = 'November 30, 2026'
# The dental page's sources were read later than the first five pages'.
CHECKED_DENTAL = 'December 11, 2026'

# The sister guides' pages these topics route to (owner direction, November 28, 2026: guides link to each other by
# how visitors identify). Checked against the sister repositories on CHECKED.
MOBILITY = 'https://mobilitytalk.org/'
MOBILITY_TRAVEL = MOBILITY + 'accessible-travel.html'
MOBILITY_LOCAL = MOBILITY + 'local-help.html'
MOBILITY_HOUSING = MOBILITY + 'disability-housing.html'
MOBILITY_DENTAL = MOBILITY + 'dental-coverage.html'
YMT = 'https://www.yogamomtalk.com/'
YMT_PREGNANCY = YMT + 'help.html#pregnancy-baby'
YMT_HOUSING = YMT + 'help.html#housing'
YMT_MILITARY = YMT + 'help.html#military'
YMT_STATES = YMT + 'states.html'
SISTER = {MOBILITY_TRAVEL, MOBILITY_LOCAL, MOBILITY_HOUSING, MOBILITY_DENTAL, YMT_PREGNANCY, YMT_HOUSING, YMT_MILITARY, YMT_STATES}

# Official domains every outside link and source must sit on (tests/veteran_topics.py checks them).
OFFICIAL = ('va.gov', 'defense.gov', 'hud.gov', 'ecfr.gov', 'congress.gov', 'federalregister.gov', 'cms.gov', 'hhs.gov', 'medicare.gov', 'cdc.gov')


def tel(display, digits=None):
    digits = digits or ''.join(c for c in display if c.isdigit())
    return f'<a href="tel:{digits}">{escape(display)}</a>'


def a(url, label):
    return f'<a href="{escape(url)}" rel="noopener">{escape(label)}</a>'


def states():
    return json.loads((ROOT / 'states/registry.json').read_text())


# ---------------------------------------------------------------- VA travel pay
TRAVEL_SOURCES = [
    ('VA: Reimbursed VA travel expenses and mileage rate', 'https://www.va.gov/resources/reimbursed-va-travel-expenses-and-mileage-rate/'),
    ('VA: File and manage travel reimbursement claims (who is eligible, special mode transportation)', 'https://www.va.gov/health-care/file-travel-pay-reimbursement/'),
    ('VA: How to file a VA travel reimbursement claim online', 'https://www.va.gov/resources/how-to-file-a-va-travel-reimbursement-claim-online/'),
    ('38 CFR Part 70, Veterans Transportation Programs (the 30-day limit, deductible exemptions, special mode)', 'https://www.ecfr.gov/current/title-38/chapter-I/part-70'),
]


def travel_body():
    return f'''
<h2 id="who">Who can get travel pay</h2>
<p>Travel pay covers getting to <strong>care at a VA health facility</strong>, or to <strong>VA-approved care at a non-VA facility in your community</strong>. That is the first condition. At least one of these must also be true:</p>
<ul>
<li>You have a VA disability rating of 30% or higher.</li>
<li>You’re traveling for treatment of a service-connected condition, even if your rating is less than 30%.</li>
<li>You receive a VA pension.</li>
<li>Your income is below the maximum annual VA pension rate.</li>
<li>You can’t afford to pay for your travel, as VA’s guidelines define it.</li>
<li>You’re traveling for a scheduled VA claim exam (a compensation and pension, or C&amp;P, exam), to get a service dog, or for VA-approved transplant care.</li>
</ul>
<h3 id="caregivers">Caregivers and attendants</h3>
<p>VA may also pay travel, and related lodging and meals, for someone who is not a veteran when that person is your family caregiver under the National Caregiver Program (traveling for caregiver training or to support your care), your medically required attendant traveling with you, or your transplant care donor or support person.</p>

<h2 id="what">What VA pays</h2>
<ul>
<li><strong>Mileage:</strong> VA pays 41.5 cents ($0.415) per mile for approved, health-related travel.</li>
<li><strong>Tolls and parking:</strong> bridge, road and tunnel tolls, and parking.</li>
<li><strong>Only if approved before you go:</strong> taxi and plane fares, and meals and lodging. Meals and lodging are paid up to 50% of the local government employee rate.</li>
</ul>

<h2 id="deductible">The deductible</h2>
<p>VA takes a deductible from each trip: <strong>$3 one-way or $6 round-trip</strong> for each appointment, up to <strong>$18 total each month</strong>. After you pay $18 within 1 month, VA pays the full cost of your approved travel for the rest of that month.</p>
<ul>
<li><strong>No deductible at all</strong> on travel by special mode (an ambulance or wheelchair van), travel to a VA facility for a scheduled compensation and pension exam, and travel by someone who is not a veteran, such as a caregiver (38 CFR 70.31(b)).</li>
<li><strong>Waived for hardship:</strong> VA waives the deductible when it would cause severe financial hardship, for example when you receive a VA pension or your income is below VA’s threshold. If VA decides you qualify for a waiver, it waives the deductible automatically.</li>
</ul>

<h2 id="file">File within 30 days</h2>
<p>File your claim within <strong>30 days of your appointment</strong>. The regulation counts 30 calendar days after you complete the travel, and VA says claims filed after the 30-day limit are usually denied.</p>
<ol class="steps-list">
<li id="step-btsss"><strong>Online, in BTSSS.</strong> Sign in to VA’s Beneficiary Travel Self-Service System (BTSSS), choose your appointment, confirm your address, add any expenses and receipts, and submit. You must use BTSSS when the trip was one-way, when you started from an address other than the one VA has on file, or when you are an eligible caregiver.</li>
<li id="step-form"><strong>On paper.</strong> Fill out VA Form 10-3542, Veteran/Beneficiary Claim for Reimbursement of Travel Expenses, and mail it or take it, with your receipts, to the VA facility where you got care.</li>
<li id="step-deposit"><strong>Set up direct deposit for travel pay.</strong> Even if your other VA benefits already come by direct deposit, travel pay needs its own direct deposit set up.</li>
</ol>
<p>Questions about a claim? Ask the Beneficiary Travel office at your VA health care facility.</p>

<h2 id="special-mode">Ambulance or wheelchair van: special mode transportation</h2>
<p>Special mode means VA-initiated or preapproved transportation in a specially equipped vehicle, like an ambulance or wheelchair van. A private car fitted with adaptive equipment doesn’t count. All of these must be true:</p>
<ul>
<li>You’re a veteran traveling to a VA health facility or to approved care in your community.</li>
<li>You’re eligible for travel pay.</li>
<li>A VA provider decides your medical condition requires an ambulance or specially equipped vehicle.</li>
<li>VA approved the travel in advance, unless it was an emergency. Under the regulation you apply and get VA’s approval before the trip.</li>
</ul>
<div class="box"><h3>For families and facility staff</h3><p>If a veteran in a nursing home needs a wheelchair van or an ambulance to reach a VA appointment, ask the VA care team to approve special mode transportation before the appointment. Special mode trips carry no deductible.</p></div>

<h2 id="rides">Need a ride, not just the money back?</h2>
<p>Travel pay pays you back after the trip. For accessible rides, flying with a wheelchair, Amtrak and buses, see our sister guide Mobility Talk: <a href="{MOBILITY_TRAVEL}">accessible travel, step by step</a>, and <a href="{MOBILITY_LOCAL}">disability programs near you, by state and county</a>, including local transportation. Care in your community instead of a long drive? See <a href="community-care.html">VA community care</a>.</p>
'''


# ---------------------------------------------------------------- VA community care
COMMUNITY_SOURCES = [
    ('VA: Eligibility for community care outside VA', 'https://www.va.gov/resources/eligibility-for-community-care-outside-va/'),
    ('VA: How to get community care referrals and schedule appointments', 'https://www.va.gov/resources/how-to-get-community-care-referrals-and-schedule-appointments/'),
    ('VA: Getting urgent care at VA or in-network community providers', 'https://www.va.gov/resources/getting-urgent-care-at-va-or-in-network-community-providers/'),
    ('VA News: VA launches new health care options under MISSION Act', 'https://news.va.gov/press-room/va-launches-new-health-care-options-under-mission-act/'),
    ('VA: File and manage travel reimbursement claims (travel to approved community care)', 'https://www.va.gov/health-care/file-travel-pay-reimbursement/'),
]


def standards_table():
    rows = [('Primary care, mental health and extended outpatient care', '30-minute average drive time', '20-day wait time'),
            ('Specialty care', '60-minute average drive time', '28-day wait time')]
    body = ''.join(f'<tr><th scope="row">{escape(k)}</th><td>{escape(d)}</td><td>{escape(w)}</td></tr>' for k, d, w in rows)
    return ('<div class="table-wrap"><table><caption>VA’s access standards for community care</caption><thead><tr>'
            '<th scope="col">Kind of care</th><th scope="col">Drive time</th><th scope="col">Or wait time</th></tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


def community_body():
    return f'''
<h2 id="what">What community care is</h2>
<p>Community care is care from a provider in VA’s community care network, outside VA, that VA approves and pays for. VA launched its Veterans Community Care Program on June 6, 2019, under the VA MISSION Act, which ended the Veterans Choice Program and set up a new urgent care benefit. Being eligible doesn’t require you to get your care in the community.</p>

<h2 id="eligible">Who is eligible</h2>
<p>Two things must be true first: you are enrolled in VA health care or eligible for it, and you have approval from your VA health care team before you get care from a community provider (urgent and emergency care are exceptions). Then at least one of these six must apply:</p>
<ol class="steps-list">
<li>You need a service that VA doesn’t provide at any VA health facility.</li>
<li>You live in a state or territory without a full-service VA health facility.</li>
<li>You qualified under the 40-mile distance requirement as of June 6, 2018.</li>
<li>You and your VA provider agree that care from an in-network community provider is in your best medical interest.</li>
<li>VA can’t provide the service you need in a way that meets its quality standards.</li>
<li>VA can’t provide the care you need within its standards for drive and wait times (below).</li>
</ol>
<h3 id="standards">The drive time and wait time standards</h3>
{standards_table()}
<p class="small">An average drive time or a wait time beyond these can make you eligible. Ask your VA care team to check.</p>

<h2 id="referral">How to get a referral</h2>
<ol class="steps-list">
<li id="step-ask"><strong>Ask your VA health care team for a referral</strong> to the community provider.</li>
<li id="step-provider"><strong>Choose a provider.</strong> You can search for an in-network provider yourself, or your VA team can help, including when you can’t find a suitable one.</li>
<li id="step-schedule"><strong>Schedule the appointment.</strong> Schedule it yourself, or ask your VA team to schedule it for you. If you schedule it yourself, tell your VA team within 14 days.</li>
<li id="step-letter"><strong>Read your authorization letter.</strong> It says what care is approved and how long you can keep getting care without another referral. VA won’t cover services your authorization letter doesn’t include.</li>
</ol>

<h2 id="urgent">The urgent care benefit</h2>
<p>You can go to an urgent care clinic in VA’s network <strong>without a referral</strong>.</p>
<ul>
<li><strong>Who can use it:</strong> a veteran enrolled in VA health care who has received care at VA or from an in-network provider in the past 24 months (2 years). Family members can’t use it. To check your eligibility, call {tel('800-698-2411')} (TTY: 711).</li>
<li><strong>At the clinic:</strong> check that it is in VA’s network (look for a posted sign or ask the staff). Say you want to use your VA urgent care benefit, and bring a government-issued photo ID.</li>
<li><strong>Don’t pay at the visit.</strong> If you owe a copay, VA bills you. Urgent care copays are $30 in some cases, depending on your priority group and how many urgent care visits you make in a year.</li>
<li><strong>Prescriptions</strong> from the visit can be filled at an in-network community pharmacy.</li>
<li><strong>Not covered:</strong> the preventive services your primary care provider offers, and care at an out-of-network clinic: by law VA can’t pay claims for out-of-network providers.</li>
</ul>
<div class="box warn"><h3>In an emergency</h3><p>If you think your life or health is in danger, call {tel('911')} or go to the nearest emergency room. VA’s prior-approval rule has exceptions for urgent and emergency care.</p></div>

<h2 id="travel">Getting there</h2>
<p>VA travel pay can cover trips to VA-approved care at a non-VA facility in your community, if you qualify: see <a href="beneficiary-travel.html">VA travel pay, step by step</a>. For accessible rides and local programs, see Mobility Talk’s <a href="{MOBILITY_LOCAL}">disability programs near you</a>.</p>
'''


# ---------------------------------------------------------------- Women veterans
WOMEN_SOURCES = [
    ('VA Women Veterans Health Care: Women Veterans Call Center', 'https://www.womenshealth.va.gov/wvcc.asp'),
    ('VA: Women’s health care needs', 'https://www.va.gov/health-care/health-needs-conditions/womens-health-needs/'),
    ('VA Women Veterans Health Care: Maternity care', 'https://womenshealth.va.gov/WOMENSHEALTH/topics/maternity-care.asp'),
    ('VA Women Veterans Health Care: About us (Women Veterans Program Managers)', 'https://www.womenshealth.va.gov/about-us.asp'),
    ('VA Homeless Programs: National Call Center for Homeless Veterans', 'https://www.va.gov/homeless/nationalcallcenter.asp'),
]


def women_body():
    return f'''
<h2 id="call-center">The Women Veterans Call Center</h2>
<p>Call or text <strong>{tel('1-855-VA-WOMEN (855-829-6636)', '8558296636')}</strong>, or use the online chat on VA’s Women Veterans Health Care site. It is free and confidential.</p>
<ul>
<li><strong>Hours:</strong> Monday through Friday, 8:00 a.m. to 10:00 p.m. ET, and Saturday, 8:00 a.m. to 6:30 p.m. ET. Closed on federal holidays. If you call after hours, you get a call back the next day the center is open.</li>
<li><strong>Who answers:</strong> every representative is a woman, and some are veterans themselves.</li>
<li><strong>Who can call:</strong> any woman veteran, even if you aren’t enrolled in VA health care. A friend, relative or caregiver may call for you.</li>
<li><strong>What they help with:</strong> reconnecting with VA health care, finding the women’s health contacts near you, eligibility (including disability ratings), refilling prescriptions and scheduling appointments.</li>
</ul>

<h2 id="program-managers">Women Veteran Program Managers</h2>
<p>VA says designated women’s health staff are available at every VA, including <strong>Women Veterans Program Managers (WVPMs)</strong>, whose job is to help you get benefits and health care. Ask for the WVPM at your local VA medical center. Women’s Health Primary Care Providers give primary care, women-specific care and referrals for specialty care.</p>
<p>The number of women veterans using VA health care has tripled since 2001, from 159,810 to more than 600,000.</p>
<h3 id="services">Care you can ask for</h3>
<ul>
<li>Primary care, including cervical cancer screening (Pap smears) and breast cancer screening (mammograms).</li>
<li>Maternity care and other reproductive health services.</li>
<li>Care for conditions related to military sexual trauma (below).</li>
</ul>

<h2 id="maternity">Pregnancy and maternity care coordination</h2>
<p>Maternity care is covered by VA, and <strong>every VA offers maternity care coordination</strong>. A Maternity Care Coordinator answers questions about services and coverage through your pregnancy, helps you navigate care inside and outside VA, connects you with community resources, helps with billing questions, and helps you connect to care after delivery.</p>
<ul>
<li><strong>Covered:</strong> prenatal exams and lab tests, ultrasounds, genetic testing, labor and delivery, and mental health and social work support.</li>
<li><strong>Your newborn:</strong> VA covers newborn care on the date of birth plus 7 days immediately after birth.</li>
<li><strong>Supplies:</strong> VA covers nursing bras, breast and chest pumps, and maternity belts. Ask your Maternity Care Coordinator for them at least two weeks before your due date. Other supplies come through the VA pharmacy.</li>
<li><strong>After the birth:</strong> VA lists postpartum help with lactation, pelvic floor problems, postpartum depression and contraception.</li>
<li><strong>Ask first:</strong> VA benefits may not cover home deliveries, doulas or experimental procedures.</li>
</ul>
<p>For moms and families, our sister guide Yoga Mom Talk lists <a href="{YMT_PREGNANCY}">pregnancy and baby help</a>, such as WIC, health centers and diaper banks, and <a href="{YMT_STATES}">help for moms and families in your state</a>.</p>

<h2 id="mst">After military sexual trauma</h2>
<p>If you experienced military sexual trauma (MST), you can get help through VA. You don’t need a service-connected disability rating to get MST-related care, and you don’t need to have reported what happened. The guide’s page <a href="mst.html">Help after military sexual trauma</a> covers free VA care, MST coordinators, Vet Centers, claims and discharge help.</p>

<h2 id="housing">Housing help for women veterans</h2>
<p>Women veterans who are homeless or at risk can call VA’s National Call Center for Homeless Veterans at {tel('877-424-3838')}, any hour. The guide’s <a href="homeless-veterans.html">homeless veterans page</a> explains VA’s housing programs. Yoga Mom Talk lists <a href="{YMT_HOUSING}">shelters, housing and support for women and families</a>, and <a href="{YMT_MILITARY}">help for military and veteran families</a>.</p>
'''


# ---------------------------------------------------------------- LGBTQ+ veterans
LGBTQ_SOURCES = [
    ('VA Durham Health Care: Veteran Care Coordinators', 'https://www.va.gov/durham-health-care/health-services/lgbtq-veteran-care/'),
    ('U.S. Department of Defense: DOD finishes ‘Don’t Ask, Don’t Tell’ discharge reviews', 'https://www.defense.gov/News/News-Stories/Article/Article/3934894/dod-finishes-dont-ask-dont-tell-discharge-reviews/'),
    ('U.S. Department of Defense: Don’t Ask Don’t Tell resources', 'https://www.defense.gov/Spotlights/Dont-Ask-Dont-Tell-Resources/'),
    ('U.S. Department of Defense: Veterans have options to upgrade discharge characterization', 'https://www.defense.gov/News/News-Stories/Article/Article/3796077/veterans-have-options-to-upgrade-discharge-characterization/'),
    ('VA: Request a discharge upgrade or correction', 'https://www.va.gov/resources/request-a-discharge-upgrade-or-correction/'),
    ('VA News, October 13, 2022: VA closes gap in benefits for LGBTQ+ Veterans and their survivors', 'https://news.va.gov/press-room/va-closes-gap-in-benefits-for-lgbtq-veterans-and-their-survivors/'),
    ('VA News, April 25, 2024: VA expands access to care and benefits for some former service members who did not receive an honorable or general discharge', 'https://news.va.gov/press-room/va-rule-amending-regulations-discharge-determinations/'),
]


def lgbtq_body():
    return f'''
<h2 id="care">VA health care</h2>
<p>VA’s facility pages for LGBTQ+ veteran care now name a <strong>Veteran Care Coordinator (VCC)</strong>, backed by staff trained in care that responds to veterans’ own needs. VA Durham’s page says every VA facility has a local Veteran Care Coordinator who can connect you with services and help you navigate specialized resources. Ask your VA medical center for yours.</p>
<p>VA facility pages also say:</p>
<ul>
<li><strong>Family.</strong> “Family” may include people not legally related to you, such as a domestic partner or significant other. A partner or friend can be with you for support during a hospital stay.</li>
<li><strong>Who decides for you.</strong> In an advance directive you can name a decision-maker who isn’t a relative.</li>
<li><strong>Privacy.</strong> Information about sexual orientation is kept confidential like your other health information.</li>
<li><strong>Your name in your record.</strong> Records show your legal name; changes go through the facility’s VA Privacy Officer.</li>
</ul>

<h2 id="dadt">Discharged under Don’t Ask, Don’t Tell</h2>
<p>Don’t Ask, Don’t Tell was in effect from February 28, 1994, to September 20, 2011. DoD says more than 13,000 service members were separated under it, nearly 2,000 of them with a less than fully honorable characterization of service.</p>
<ul>
<li><strong>DoD’s own review:</strong> DoD looked at the records of all eligible former service members separated under the policy, without waiting for them to apply. When it announced the review was finished, DoD said more than 96 percent of the eligible individuals now have an honorable characterization of service.</li>
<li><strong>You can still apply.</strong> DoD urges anyone who believes their record still contains an error or injustice to come forward and request relief through the boards. DoD’s resources page says the only requirement to start a case is submitting the DD Form application, and that 84% of DADT veterans who applied to the review boards were granted some form of relief.</li>
</ul>

<h2 id="apply">How to ask for an upgrade or correction</h2>
<div class="table-wrap"><table><caption>Which board, which form</caption>
<thead><tr><th scope="col">Your situation</th><th scope="col">Board</th><th scope="col">Form</th></tr></thead>
<tbody><tr><th scope="row">Discharged less than 15 years ago</th><td>Your branch’s Discharge Review Board. It can change the basis for discharge, the characterization and the reentry code.</td><td>DD Form 293</td></tr>
<tr><th scope="row">Discharged 15 or more years ago, or you need another kind of record change</th><td>Your branch’s Board for Correction of Military Records or of Naval Records (BCMR or BCNR). It can make the same changes and others.</td><td>DD Form 149</td></tr></tbody></table></div>
<ul>
<li><strong>Get the right form and address:</strong> answer VA’s online discharge upgrade questions, or ask a VA regional office or a Veterans Service Organization. Use the address VA gives you, so your application goes to the right board.</li>
<li><strong>Each branch’s boards, step by step:</strong> the guide’s <a href="bad-paper/boards.html">discharge upgrade boards and forms</a> page.</li>
<li><strong>Free help:</strong> <a href="bad-paper/free-help.html">free legal and veterans service help</a> with an upgrade.</li>
</ul>

<h2 id="benefits">VA benefits, with or without an upgrade</h2>
<ul>
<li><strong>After an upgrade:</strong> DoD says changes to discharge characterizations may result in additional benefits through VA. File for the benefits you now qualify for: <a href="va-claims-appeals.html">VA claims and appeals, step by step</a>.</li>
<li><strong>Without an upgrade:</strong> VA said in 2022 that, the year before, it began providing benefits to veterans who were given other than honorable discharges because of their sexual orientation. In April 2024 VA removed a regulation that had barred benefits for “homosexual acts involving aggravating circumstances or other factors affecting the performance of duty.” VA encourages former service members with other than honorable or bad conduct discharges to apply, and those denied before may reapply. See <a href="bad-paper/va-without-upgrade.html">what VA can do without an upgrade</a>.</li>
<li><strong>Surviving spouses:</strong> since October 13, 2022, VA counts the length of a marriage for survivor benefits from when the surviving spouse can establish a “marriage-type” relationship, closing a gap for surviving spouses of LGBTQ+ veterans. The change is not retroactive.</li>
</ul>

<h2 id="mst">After military sexual trauma</h2>
<p>VA’s free MST-related care is for every veteran who experienced MST, men and women alike: see <a href="mst.html">Help after military sexual trauma</a>. Women veterans: <a href="women-veterans.html">care and help for women veterans</a>.</p>
'''


# ---------------------------------------------------------------- Homeless veterans
HOMELESS_SOURCES = [
    ('VA Homeless Programs: National Call Center for Homeless Veterans', 'https://www.va.gov/homeless/nationalcallcenter.asp'),
    ('VA Homeless Programs: Quick guide to VA programs and services for homeless and at-risk veterans', 'https://department.va.gov/homeless/quick-guide-va-programs-and-services-for-homeless-and-at-risk-veterans/'),
    ('HUD: HUD-Veterans Affairs Supportive Housing (HUD-VASH)', 'https://www.hud.gov/helping-americans/housing-choice-vouchers-homeless-veterans'),
    ('VA Homeless Programs: Supportive Services for Veteran Families', 'https://department.va.gov/homeless/supportive-services-for-veteran-families/'),
    ('VA Homeless Programs: Health Care for Homeless Veterans', 'https://department.va.gov/homeless/hchv/'),
    ('VA Homeless Programs: Stand down events', 'https://department.va.gov/homeless/stand-down-events/'),
]

# (program, what VA's quick guide says it gives). The anchor names the detail section below, where there is one.
PROGRAMS = [
    ('HUD-VASH', 'Intensive case management and long-term rental assistance', 'hud-vash'),
    ('Supportive Services for Veteran Families (SSVF)', 'Short-term rental assistance and supportive services', 'ssvf'),
    ('Grant and Per Diem (GPD)', 'Mid- to long-term transitional housing and supportive services', ''),
    ('Health Care for Homeless Veterans (HCHV)', 'Outreach to veterans not getting services, engaging them in treatment and rehabilitative programs', 'hchv'),
    ('Domiciliary care', 'Residential treatment for homeless veterans', ''),
    ('Homeless Patient Aligned Care Teams (H-PACT)', 'Primary care built around the barriers homeless veterans face', ''),
    ('Veterans Justice Outreach', 'Outreach to veterans in jails', ''),
    ('Compensated Work Therapy, Transitional Residence (CWT-TR)', 'Job development and counseling with transitional housing', ''),
    ('Community Resource and Referral Centers (CRRC)', 'One-stop access to community and VA services for housing, health and mental health care', ''),
]


def programs_table():
    def name(n, anc):
        return f'<a href="#{anc}">{escape(n)}</a>' if anc else escape(n)
    rows = ''.join(f'<tr><th scope="row">{name(n, anc)}</th><td>{escape(w)}</td></tr>' for n, w, anc in PROGRAMS)
    return ('<div class="table-wrap"><table><caption>VA’s homeless programs and what each gives</caption><thead><tr>'
            '<th scope="col">Program</th><th scope="col">What it gives</th></tr></thead>' f'<tbody>{rows}</tbody></table></div>')


def state_housing_links():
    """Each state guide's housing and homelessness list (the guide's housing view on that state's page)."""
    items = []
    for s in sorted(states(), key=lambda s: s['name']):
        page = './' if s.get('base') else s['page']
        items.append(f'<li><a href="{page}?view=housing#directory">{escape(s["name"])}</a></li>')
    return f'<ul class="state-links">{"".join(items)}</ul>'


def homeless_body():
    return f'''
<h2 id="call">Start with one call</h2>
<p>The <strong>National Call Center for Homeless Veterans</strong> is open 24/7: call {tel('1-877-4AID-VET (877-424-3838)', '8774243838')}. A trained VA counselor asks a few questions about your situation and connects you with local VA staff if you need ongoing help. You can also chat online with a counselor any time, free and confidential.</p>
<ul>
<li>Family members or friends helping a veteran, and community providers, can call too.</li>
<li>Or call or visit your local VA medical center and ask for the <strong>Homeless Coordinator</strong>.</li>
</ul>

<h2 id="programs">VA’s homeless programs</h2>
<p>Which program fits depends on your situation. The call center counselor or your VA’s Homeless Coordinator can connect you with the right one.</p>
{programs_table()}

<h2 id="hud-vash">HUD-VASH: a housing voucher with a VA case manager</h2>
<p>HUD-VASH combines HUD’s Housing Choice Voucher rental assistance for homeless veterans with case management and clinical services from VA. To start, contact a VA medical center near you and say you are interested in HUD-VASH, or call the National Call Center for Homeless Veterans. VA’s part is delivered through VA medical centers, community-based outpatient clinics and other VA-designated providers. HUD awards the vouchers to local public housing agencies that have the support of a partnering VA facility.</p>

<h2 id="ssvf">SSVF: help to keep or quickly get housing</h2>
<p>Supportive Services for Veteran Families gives housing stability services to low-income veteran families who are homeless or at imminent risk of becoming homeless. It combines rapid re-housing (getting back into housing quickly) with homelessness prevention (keeping the housing you have). The services come from organizations awarded SSVF grants; VA publishes a list of them so you can find one near you.</p>

<h2 id="hchv">Health Care for Homeless Veterans: outreach and a place to stay</h2>
<p>Outreach is the core of HCHV: VA staff go to the veterans who are not getting services. Its Contract Residential Services place veterans with serious mental health diagnoses in community-based supportive housing.</p>

<h2 id="stand-downs">Stand downs</h2>
<p>Stand downs are typically one- to three-day events where VA staff and volunteers give homeless and at-risk veterans food, clothing and health screenings, with referrals for health care, housing, employment, substance use treatment and mental health counseling. VA lists upcoming stand downs by date and place, and adds new ones regularly; to take part, contact the VA point of contact listed for the event.</p>

<h2 id="your-state">Housing help in your state</h2>
<p>Each state guide lists housing and homelessness help for that state: VA programs, local housing providers where we have mapped them, and the county veterans office. Choose a state:</p>
{state_housing_links()}

<h2 id="more">More help for some veterans</h2>
<ul>
<li><strong>Women veterans and moms:</strong> <a href="women-veterans.html#housing">housing help for women veterans</a>, and Yoga Mom Talk’s <a href="{YMT_HOUSING}">shelters, housing and support for women and families</a>.</li>
<li><strong>Veterans with disabilities:</strong> Mobility Talk’s <a href="{MOBILITY_HOUSING}">disability housing help</a>: Section 8, Mainstream vouchers and Section 811.</li>
<li><strong>Leaving jail or prison:</strong> <a href="justice.html">veterans in jail, prison or court</a>, including VA’s justice outreach.</li>
<li><strong>Other than honorable discharge:</strong> VA may still help. See <a href="bad-paper/">what VA can do and how upgrades work</a>.</li>
</ul>
'''


# ---------------------------------------------------------------- the pages

# ---------------------------------------------------------------- Dental care
DENTAL_SOURCES = [
    ('CMS: Medicare dental coverage (dental services inextricably linked to covered medical services)', 'https://www.cms.gov/MedicareDentalCoverage/'),
    ('42 CFR 483.55, Dental services (nursing homes)', 'https://www.ecfr.gov/current/title-42/chapter-IV/subchapter-G/part-483/subpart-B/section-483.55'),
    ('HHS: Does Medicaid cover dental care?', 'https://www.hhs.gov/answers/medicare-and-medicaid/does-medicaid-cover-dental-care/index.html'),
    ('VA: VA dental care (eligibility classes)', 'https://www.va.gov/health-care/about-va-health-benefits/dental-care/'),
    ('VA: VA Dental Insurance Program (VADIP)', 'https://www.va.gov/health-care/about-va-health-benefits/dental-care/dental-insurance/'),
    ('VA News: VA selects providers for dental insurance program', 'https://news.va.gov/press-room/va-selects-providers-for-dental-insurance-program/'),
]


def dental_programs():
    """The guide's own state and county veteran dental programs (data/opportunities), one line each, so this list
    never repeats or contradicts the program pages."""
    import re
    rows = []
    for f in sorted((ROOT / 'data/opportunities').glob('*.json')):
        for r in json.loads(f.read_text())['listings']:
            if not re.search(r'dental', r['id'] + ' ' + r.get('name', ''), re.I):
                continue
            st, _, rest = r['id'].partition('-')
            page = f'opportunities/{st}/{rest}.html'
            if (ROOT / page).is_file():
                rows.append((r.get('state') or st.upper(), r['name'], r.get('organization') or '', page))
    rows.sort()
    return ''.join(f'<li><a href="{escape(pg)}"><strong>{escape(n)}</strong></a> · {escape(o)} ({escape(stt)})</li>' for stt, n, o, pg in rows)


def dental_body():
    return f'''
<h2 id="medicare">Original Medicare does pay for some dental care</h2>
<p>Medicare leaves out routine dental care, such as cleanings, fillings and dentures. But since 2023, Medicare Part A and Part B pay for dental care when it is <strong>inextricably linked to the clinical success of another Medicare-covered treatment</strong>. In plain words: when your doctor’s treatment can’t safely go ahead until your mouth is cleared of infection, Medicare can pay the dentist too. Many people, and many dentists, still don’t know this.</p>
<h3 id="medicare-when">When Medicare pays for dental care</h3>
<ul>
<li>Before or with an <strong>organ transplant</strong>, including a stem cell or bone marrow transplant.</li>
<li>Before <strong>heart valve replacement</strong> or valvuloplasty.</li>
<li>With <strong>cancer treatment</strong>: chemotherapy, CAR T-cell therapy, or high-dose antiresorptive therapy used to treat cancer.</li>
<li>For <strong>head and neck cancer</strong> treated with radiation, chemotherapy, surgery or a combination, including treating dental problems caused by the cancer treatment afterward.</li>
<li>With <strong>dialysis for end-stage renal disease (ESRD)</strong>.</li>
<li>Rebuilding the jaw ridge during tumor removal surgery, stabilizing teeth when a broken jaw is set, and dental splints as part of treating a covered condition such as a dislocated jaw.</li>
</ul>
<h3 id="medicare-what">What Medicare pays for in those cases</h3>
<ul>
<li>A dental or oral exam as part of the workup before the medical treatment.</li>
<li>Diagnosis and treatment to get rid of a mouth or tooth infection before or during the treatment. Pulling infected teeth (extractions) is often how a dentist clears that infection.</li>
<li>The anesthesia, the x-rays and the operating room.</li>
<li>More than one visit, when the care needs it.</li>
</ul>
<p><strong>Still not covered:</strong> routine dental care, pulling an impacted tooth, and work to prepare the mouth for dentures.</p>
<h3 id="medicare-how">How to get Medicare to pay</h3>
<ol class="steps-list">
<li><strong>Tell the doctor running your treatment</strong> (the transplant, heart, cancer or dialysis team) that you need dental care first, and ask them to send you to a dentist.</li>
<li><strong>Use a dentist who is enrolled in Medicare.</strong> Ask before your visit. A hospital dental clinic or an oral surgeon is often the easiest place to find one.</li>
<li><strong>Your doctor and your dentist have to talk to each other</strong>, and that coordination has to be written in your medical record. Medicare won’t pay without it.</li>
<li><strong>Ask the dentist to bill Medicare first.</strong> If Medicare denies the claim, the dentist can then send it to your other coverage, such as Medicaid.</li>
</ol>

<h2 id="medicare-advantage">Medicare Advantage plans</h2>
<p>Some Medicare Advantage (Part C) plans cover routine dental care, such as cleanings, fillings or dentures, as an extra benefit. What they cover, and how much, differs from plan to plan. Check your plan’s coverage before you book.</p>

<h2 id="medicaid">Medicaid and dental care</h2>
<p>Medicaid dental coverage for adults is up to each state. Federal law sets no minimum for adults. Most states cover at least emergency dental care for adults, and fewer than half cover comprehensive dental care. Some states cover routine dental care for people who have both Medicare and Medicaid. Ask your state Medicaid agency what it covers.</p>

<h2 id="nursing-homes">If you live in a nursing home</h2>
<p>Federal rules (42 CFR 483.55) require every Medicare and Medicaid nursing home to help residents get dental care.</p>
<ul>
<li>The home <strong>must provide or obtain routine and 24-hour emergency dental care</strong> for residents.</li>
<li>If needed or asked, it must <strong>help make dental appointments and arrange transportation</strong>.</li>
<li>Lost or broken dentures: the home must <strong>refer the resident within 3 days</strong>, and it may not charge for dentures lost or damaged when its own policy says that was the home’s responsibility.</li>
<li>A Medicaid nursing facility must help residents apply to have dental bills counted as an <strong>incurred medical expense</strong> under the state Medicaid plan.</li>
<li>A skilled nursing facility may charge a Medicare resident for routine and emergency dental care, so ask about cost first.</li>
</ul>
<p>Concerns about care? See <a href="elder-abuse.html">abuse, neglect or money taken</a>.</p>

<h2 id="va-dental">VA dental care</h2>
<p>VA dental care has its own rules, separate from VA health care. Who qualifies, and for how much care, depends on your <strong>dental class</strong>. You need to be enrolled in VA health care first.</p>
<div class="table-wrap"><table><caption>VA dental classes</caption>
<thead><tr><th scope="col">If you</th><th scope="col">You can get</th><th scope="col">Class</th></tr></thead>
<tbody>
<tr><td>Have a service-connected dental disability or condition that VA pays compensation for</td><td>Any needed dental care</td><td>I</td></tr>
<tr><td>Are a former prisoner of war</td><td>Any needed dental care</td><td>IIC</td></tr>
<tr><td>Have service-connected disabilities rated 100%, or are paid at the 100% rate because you can’t work (TDIU). A temporary 100% rating doesn’t count.</td><td>Any needed dental care</td><td>IV</td></tr>
<tr><td>Have a service-connected dental condition VA doesn’t pay compensation for, or one from combat wounds or service trauma</td><td>Care needed to keep your teeth working</td><td>IIA</td></tr>
<tr><td>Have a dental condition that a VA dentist finds is making a service-connected condition worse</td><td>Treatment of that dental condition</td><td>III</td></tr>
<tr><td>Served 90 days or more on active duty in the Persian Gulf War era, applied within 180 days of discharge, and meet VA’s other conditions</td><td>One-time dental care</td><td>II</td></tr>
<tr><td>Are in a Veteran Readiness and Employment (Chapter 31) program</td><td>Care needed to reach your program goals</td><td>V</td></tr>
<tr><td>Are getting VA care for a health condition that a dental problem makes harder to treat</td><td>Treatment of that dental problem</td><td>VI</td></tr>
<tr><td>Are enrolled in the Homeless Veterans Dental Program</td><td>A one-time course of care</td><td>IIB</td></tr>
<tr><td>Are in a VA hospital, nursing home or domiciliary</td><td>Dental care needed to manage the condition you are being treated for</td><td>Inpatient</td></tr>
</tbody></table></div>
<p>Not sure of your class? Ask the enrollment office at your VA medical center, or a free accredited helper at your <a href="counties/">county veterans service office</a>.</p>

<h2 id="vadip">VADIP: lower-cost dental insurance through VA</h2>
<p>If you don’t qualify for VA dental care, the <strong>VA Dental Insurance Program (VADIP)</strong> lets you buy private dental insurance at a reduced cost.</p>
<ul>
<li><strong>Who can join:</strong> veterans enrolled in VA health care, and CHAMPVA beneficiaries.</li>
<li><strong>The insurers:</strong> Delta Dental and MetLife. You choose a plan and enroll with the insurer.</li>
<li><strong>The cost:</strong> you pay the whole premium and the copayments.</li>
<li><strong>Your VA dental care isn’t affected:</strong> joining VADIP doesn’t change whether you qualify for VA dental care.</li>
</ul>

<h2 id="programs">State and county veteran dental programs</h2>
<p>Some states and counties pay for dental care for veterans who don’t qualify for VA dental care. These are the programs in this guide so far:</p>
<ul class="related">{dental_programs()}</ul>
<p>Your <a href="counties/">county veterans service office</a> knows the local help, including emergency money some counties give for dental work. Not a veteran, or helping someone with a disability? Our sister guide Mobility Talk explains <a href="{MOBILITY_DENTAL}">Medicare and Medicaid dental coverage</a> for everyone.</p>
'''


# ---------------------------------------------------------------- Getting VA health care (December 19, 2026)
CHECKED_HEALTH = 'December 19, 2026'
HEALTH_SOURCES = [
    ('VA: Eligibility for VA health care', 'https://www.va.gov/health-care/eligibility/'),
    ('VA: How to apply for VA health care', 'https://www.va.gov/health-care/how-to-apply/'),
    ('VA: VA priority groups', 'https://www.va.gov/health-care/eligibility/priority-groups/'),
    ('VA: After you apply for VA health care', 'https://www.va.gov/health-care/after-you-apply/'),
]


def health_body():
    return f'''
<h2 id="who">Who can get VA health care</h2>
<p>You may be able to get VA health care if you served in the active military, naval or air service and didn’t receive a dishonorable discharge.</p>
<ul>
<li><strong>Minimum service:</strong> if you enlisted after September 7, 1980, or entered active duty after October 16, 1981, you must have served 24 continuous months or the full period for which you were called to active duty.</li>
<li><strong>The minimum may not apply</strong> if you were discharged for a disability caused or made worse by active-duty service, discharged for a hardship or an “early out,” or served before September 7, 1980.</li>
<li><strong>Reserve and National Guard:</strong> you qualify if you were called to active duty by a federal order and completed the full period you were called for. Active duty for training only doesn’t count.</li>
<li><strong>Toxic exposure and combat service:</strong> veterans who meet the service and discharge rules and were exposed to toxins or other hazards, and combat veterans discharged on or after September 11, 2001, have enhanced eligibility. The <a href="toxic-exposure.html">toxic exposure page</a> lists the places and dates.</li>
</ul>
<h3 id="discharge">If your discharge was other than honorable</h3>
<p>VA says you may not be eligible with an other than honorable, bad conduct or dishonorable discharge, and gives two ways forward: ask for a discharge upgrade, or ask VA for a Character of Discharge review. Our bad paper section explains <a href="bad-paper/va-without-upgrade.html">what VA can do without an upgrade</a> and <a href="bad-paper/free-help.html">where to get free help</a>.</p>

<h2 id="apply">Four ways to apply</h2>
<p>The application is <strong>VA Form 10-10EZ</strong>, the Application for Health Benefits.</p>
<ol class="steps-list">
<li id="apply-online"><strong>Online:</strong> apply on <a href="https://www.va.gov/health-care/how-to-apply/" rel="noopener">VA’s how to apply page</a>.</li>
<li id="apply-phone"><strong>By phone:</strong> call VA’s toll-free hotline, {tel("877-222-8387")} (TTY: 711), Monday through Friday, 8:00 a.m. to 8:00 p.m. ET.</li>
<li id="apply-mail"><strong>By mail:</strong> send a signed VA Form 10-10EZ to the Health Eligibility Center, PO Box 5207, Janesville, WI 53547-5207.</li>
<li id="apply-person"><strong>In person:</strong> bring a signed VA Form 10-10EZ to your nearest VA medical center or clinic.</li>
</ol>
<p>On paper, you or someone with your power of attorney must sign and date the form. If you sign with an “X,” two people you know must witness it and sign and print their names.</p>
<h3 id="free-help">Free help with the application</h3>
<p>An accredited Veterans Service Organization representative, attorney or claims agent can help, and your state’s veterans department can too. Your <a href="counties/">county veterans service office</a> helps for free.</p>

<h2 id="ready">What to have ready</h2>
<ul>
<li>Social Security numbers for you, your spouse and your qualified dependents.</li>
<li>Your military discharge papers (DD214 or other separation documents), your service history, and any toxin or hazard exposure.</li>
<li>Insurance cards for all your coverage, including Medicare, private insurance, and insurance through an employer or your spouse.</li>
<li>Your household’s gross income from the last calendar year, and deductible health care and education expenses from the past year.</li>
</ul>
<p>You don’t have to give income and expense information to apply. VA needs it only if you don’t qualify on other grounds.</p>

<h2 id="priority">Priority groups</h2>
<p>When you enroll, VA puts you in one of <strong>8 priority groups</strong>. Your group affects how quickly you are enrolled and may affect what you pay out of pocket.</p>
<ul>
<li><strong>Group 1:</strong> a service-connected disability rated 50% or more, a service-connected condition that makes you unable to work, or the Medal of Honor.</li>
<li><strong>Group 2:</strong> a service-connected disability rated 30% or 40%.</li>
<li><strong>Group 3:</strong> former prisoners of war, Purple Heart recipients, a discharge for a disability caused or made worse by active duty, or a service-connected rating of 10% or 20%.</li>
<li><strong>Group 4:</strong> VA aid and attendance or housebound benefits, or a VA finding that you are catastrophically disabled.</li>
<li><strong>Group 5:</strong> income below VA’s adjusted income limits for your area, a VA pension, or Medicaid eligibility.</li>
<li><strong>Group 6:</strong> among others, a 0% compensable rating, toxic exposure (including Agent Orange and ionizing radiation), Camp Lejeune, Gulf War service from August 2, 1990, to November 11, 1998, and combat service after November 11, 1998 for veterans discharged on or after October 1, 2013.</li>
<li><strong>Groups 7 and 8:</strong> income above VA’s limits, and you agree to pay copays.</li>
</ul>
<p>If your income is higher, it still pays to apply: VA decides each application, and the <a href="va-pension-aid-attendance.html">VA pension and aid and attendance page</a> explains the benefits that can move you to a higher group.</p>

<h2 id="after">After you apply</h2>
<ul>
<li><strong>Within about a week:</strong> VA says it will contact you in less than 1 week. If more than a week goes by, don’t apply again; call {tel("877-222-8387")}.</li>
<li><strong>If you’re approved:</strong> VA calls to welcome you, helps schedule your first appointment and mails your Veterans Health Benefits Handbook, which lists your benefits and copays for your priority group.</li>
<li><strong>Your ID card:</strong> you need a Veteran Health Identification Card (VHIC) to check in at appointments. Request it online or at your nearest VA medical center.</li>
<li><strong>If you’re not approved:</strong> VA sends a letter with the reason and how to ask for a decision review. The <a href="va-claims-appeals.html">claims and appeals page</a> explains the reviews.</li>
</ul>
<p>Once you’re enrolled: VA may pay for <a href="community-care.html">care near you outside VA</a>, and <a href="beneficiary-travel.html">travel pay</a> can cover mileage to your appointments. Living with a disability? Our sister guide Mobility Talk lists <a href="{MOBILITY_LOCAL}">local help</a> in every state.</p>
'''


# ---------------------------------------------------------------- Diabetes (December 21, 2026)
# Travis asked for help "for dealing with or supporting somebody with diabetes" across his guides. Every fact below
# comes from a page in DIABETES_SOURCES, read on CHECKED_DIABETES. Left out on purpose: any insulin or medicine dose,
# and a VA insulin copay cap (VA's copay page, read that day, names none). Ephraim's Law, Travis's insulin price guide,
# keeps the drugmaker programs and state copay caps current; this page summarizes two drugmaker programs from the
# drugmakers' own pages (MAKER) and links Ephraim's Law for the rest.
CHECKED_DIABETES = 'December 21, 2026'
EPHRAIMS_LAW = 'https://travisvought.com/ephraimslaw/'
EPHRAIMS_HELP = EPHRAIMS_LAW + 'help.html'
MOBILITY_VISION = MOBILITY + 'blind-low-vision.html'
MOBILITY_EQUIPMENT = MOBILITY + 'free-medical-equipment.html'
MOBILITY_RESPITE = MOBILITY + 'caregiver-respite.html'
YMT_TAKE_CARE = YMT + 'help.html#take-care'
EARTH_RULES = 'https://earthrules.org/'
EARTH_RULES_DIABETES = EARTH_RULES + 'diabetes.html'
MOBILITY_DIABETES = MOBILITY + 'diabetes-disability.html'
YMT_DIABETES = YMT + 'help/diabetes.html'
NINAS_MAP = 'https://ninas-map.com/'
AFROMAPS = 'https://afromaps.org/'
SISTER |= {EPHRAIMS_LAW, EPHRAIMS_HELP, MOBILITY, MOBILITY_VISION, MOBILITY_EQUIPMENT, MOBILITY_RESPITE, YMT, YMT_TAKE_CARE,
           EARTH_RULES, NINAS_MAP, AFROMAPS, EARTH_RULES_DIABETES, MOBILITY_DIABETES, YMT_DIABETES}
LILLY = 'https://insulinaffordability.lilly.com/'
NOVO = 'https://www.novocare.com/diabetes/help-with-costs/help-with-insulin-costs.html'
# A drugmaker's own page is the primary source for its own program (tests/veteran_topics.py allows these two).
MAKER = {LILLY, NOVO}
DIABETES_SOURCES = [
    ('VA Research: Diabetes (share of VA patients, complications)', 'https://www.research.va.gov/topics/diabetes.cfm'),
    ('VA Nutrition and Food Services: Diabetes Self-Management Education and Support', 'https://nutrition.va.gov/NUTRITION/Diabetes_Self_Management_Education_and_Support.asp'),
    ('VA Lexington Health Care: MOVE! weight management (VA’s national program, TeleMOVE!, MOVE! Coach)', 'https://www.va.gov/lexington-health-care/programs/move-weight-management-for-veterans/'),
    ('VHA Directive 1410: Prevention of Amputation in Veterans Everywhere (PAVE) Program, June 30, 2022', 'https://www.va.gov/vhapublications/ViewPublication.asp?pub_ID=9852'),
    ('VHA Directive 1121: VHA Eye and Vision Care (diabetic eye referrals, teleretinal screening)', 'https://www.va.gov/OPTOMETRY/docs/1121_D_2019-10-02.pdf'),
    ('VA TeleEye Screening Program brochure', 'https://www.va.gov/files/2025-03/TeleEye%20Care%20Brochure_SLC_508_BB_Final_2025_15746.pdf'),
    ('VA: Agent Orange exposure and disability compensation (locations, dates, how to file)', 'https://www.va.gov/disability/eligibility/hazardous-materials-exposure/agent-orange/'),
    ('VA: Is my type 2 diabetes a presumptive condition?', 'https://www.va.gov/resources/is-my-type-2-diabetes-a-presumptive-condition/'),
    ('VA Public Health: Diabetes mellitus type 2 and Agent Orange', 'https://www.publichealth.va.gov/exposures/agentorange/conditions/diabetes.asp'),
    ('38 CFR 3.309(e), Disease associated with exposure to certain herbicide agents', 'https://www.ecfr.gov/current/title-38/part-3/section-3.309'),
    ('38 CFR 4.119, Schedule of ratings, endocrine system (diagnostic code 7913, diabetes mellitus)', 'https://www.ecfr.gov/current/title-38/chapter-I/part-4/subpart-B/subject-group-ECFRef7fe30d7aad8d4/section-4.119'),
    ('VA: Current VA health care copay rates (outpatient medications, 2026)', 'https://www.va.gov/health-care/copay-rates/'),
    ('VA Caregiver Support Program: Program of General Caregiver Support Services', 'https://www.caregiver.va.gov/care_caregivers.asp'),
    ('Medicare: Insulin coverage', 'https://www.medicare.gov/coverage/insulin'),
    ('Lilly Insulin Value Program (the drugmaker’s own page)', LILLY),
    ('NovoCare: Find help with insulin costs (the drugmaker’s own page)', NOVO),
    ('CDC: Low blood sugar (hypoglycemia)', 'https://www.cdc.gov/diabetes/about/low-blood-sugar-hypoglycemia.html'),
    ('CDC: Treatment of low blood sugar', 'https://www.cdc.gov/diabetes/treatment/treatment-low-blood-sugar-hypoglycemia.html'),
    ('CDC: Diabetic ketoacidosis', 'https://www.cdc.gov/diabetes/about/diabetic-ketoacidosis.html'),
]


def state_claim_links():
    """Each state's county veterans offices (free claim help) and VA locations, from the pages the build already makes."""
    items = []
    for s in sorted(states(), key=lambda s: s['name']):
        code = s['code'].lower()
        if not (ROOT / f'counties/{code}/index.html').is_file():
            continue
        va = f' · <a href="va-locations/{code}/">VA locations</a>' if (ROOT / f'va-locations/{code}/index.html').is_file() else ''
        items.append(f'<li><a href="counties/{code}/">{escape(s["name"])}</a>{va}</li>')
    return f'<ul class="state-links">{"".join(items)}</ul>'


def diabetes_body():
    return f'''
<h2 id="va-care">Diabetes care at VA</h2>
<p>Diabetes is common among veterans: VA says it affects <strong>nearly 25 percent of VA’s patients</strong>, and it is a leading cause of blindness, end-stage kidney disease and amputation for VA patients. VA care is built to catch those problems early. If you aren’t enrolled yet, start with <a href="va-health-care.html">getting VA health care</a>.</p>
<ul>
<li><strong>Your primary care team</strong> manages your diabetes and sends you to the programs below. Ask them for each one by name.</li>
<li><strong>Diabetes Self-Management Education and Support (DSMES):</strong> VA diabetes educators help you with eating healthy, physical activity, taking medicines correctly, managing diabetes distress, setting goals and solving problems. For one-on-one help with food, ask to speak with a Registered Dietitian Nutritionist at your local VA.</li>
<li><strong>MOVE!</strong> is VA’s national weight management program. Ask your primary care team for a MOVE! consult. There is also an at-home version, TeleMOVE!, and a free MOVE! Coach app for Apple and Android phones.</li>
</ul>
<h3 id="feet">Foot care: VA’s amputation prevention program (PAVE)</h3>
<p>VA policy requires every VA medical facility to run <strong>PAVE, Prevention of Amputation in Veterans Everywhere</strong>. Your feet are checked when you enter VA care, then <strong>at least once a year</strong>, depending on your foot risk score. Diabetes puts you in the at-risk group. The score runs from 0 (normal risk) to 3 (high risk), and a higher score means closer follow-up with VA podiatry.</p>
<p>If you notice a sore, blister, color change or loss of feeling in your feet, tell your VA team rather than waiting for your yearly check.</p>
<h3 id="eyes">Eye exams</h3>
<p>VA eye care policy calls for an <strong>eye care referral every year</strong> for veterans with diabetes. If exams have shown no diabetic eye disease (retinopathy), your eye care provider can stretch that to every 2 years. Some veterans can be screened through VA’s <strong>TeleEye</strong> program, which takes pictures of the back of the eye instead of a full eye exam. VA says anyone with diabetes is at risk for retinopathy. Ask your VA provider for a TeleEye consult, or send the request by secure message.</p>
<p>Losing sight or a limb? Our sister guide Mobility Talk lists <a href="{MOBILITY_VISION}">blind and low vision help in every state</a> and <a href="{MOBILITY_EQUIPMENT}">free and low-cost wheelchairs and equipment</a>.</p>

<h2 id="agent-orange">Type 2 diabetes and Agent Orange</h2>
<p>Type 2 diabetes is on VA’s list of conditions caused by Agent Orange exposure (38 CFR 3.309(e)). Because it is <strong>presumptive</strong>, you don’t have to prove that your service caused your diabetes. You only have to meet the service requirement.</p>
<p>VA presumes type 2 diabetes is service connected if either is true:</p>
<ul>
<li>You meet VA’s Agent Orange exposure requirements, and your diabetes became at least 10% disabling at any time after you left service.</li>
<li>Your diabetes was at least 10% disabling within one year of leaving service.</li>
</ul>
<h3 id="where">Where and when VA presumes exposure</h3>
<ul>
<li><strong>Vietnam,</strong> January 9, 1962, to May 7, 1975: in the Republic of Vietnam, aboard a U.S. military vessel in Vietnam’s inland waterways, or on a vessel within 12 nautical miles of the Vietnam and Cambodia demarcation line.</li>
<li><strong>Korean DMZ,</strong> in or near it for any length of time, September 1, 1967, to August 31, 1971.</li>
<li><strong>Thailand,</strong> any U.S. or Royal Thai military base, January 9, 1962, to June 30, 1976.</li>
<li><strong>Laos,</strong> December 1, 1965, to September 30, 1969.</li>
<li><strong>Cambodia,</strong> at Mimot or Krek, Kampong Cham Province, April 16 to April 30, 1969.</li>
<li><strong>Guam or American Samoa,</strong> on land or in their territorial waters, January 9, 1962, to July 31, 1980.</li>
<li><strong>Johnston Atoll,</strong> or a ship that called there, January 1, 1972, to September 30, 1977.</li>
<li><strong>C-123 aircraft:</strong> an Air Force unit location where a C-123 with traces of Agent Orange was assigned, with repeated contact through flight, ground or medical duties.</li>
<li><strong>Handling Agent Orange:</strong> you transported, tested, stored or otherwise used it in service.</li>
</ul>
<p>The PACT Act added Thailand, Laos, Cambodia, Guam and American Samoa, and Johnston Atoll. If you served in Vietnam, the Korean DMZ or another place where Agent Orange was used, you may also qualify for a free Agent Orange Registry health exam. The <a href="toxic-exposure.html#agent-orange">Agent Orange and PACT Act page</a> lists every condition VA presumes.</p>
<h3 id="file">How to file the claim</h3>
<ol class="steps-list">
<li><strong>Gather your records:</strong> a medical record showing type 2 diabetes, and your DD214 or other separation papers showing where and when you served. For a C-123 claim, also USAF Form 2096, Form 5 or Form 781.</li>
<li><strong>Consider an intent to file first.</strong> It can protect your start date while you gather evidence. The <a href="va-claims-appeals.html#step-itf">claims page explains it</a>.</li>
<li><strong>File</strong> online, by mail, in person, or with a free accredited helper. Your county veterans service office helps for free; find yours in <a href="#your-state">your state</a> below.</li>
<li><strong>Denied before?</strong> File a Supplemental Claim so VA reviews it again. See <a href="va-claims-appeals.html#supplemental">how a Supplemental Claim works</a>.</li>
</ol>
<p><strong>Survivors:</strong> a surviving spouse, dependent child or dependent parent may qualify for survivor benefits if the veteran was exposed to herbicides in service and died from type 2 diabetes. See <a href="survivors.html">help for Gold Star and surviving families</a>.</p>

<h2 id="rating">How VA rates diabetes</h2>
<p>VA rates diabetes under <strong>diagnostic code 7913</strong> in 38 CFR 4.119. The rating depends on what your treatment requires. In the regulation’s own words:</p>
<div class="table-wrap"><table><caption>Diagnostic code 7913, diabetes mellitus (38 CFR 4.119)</caption>
<thead><tr><th scope="col">Rating</th><th scope="col">What the regulation says</th></tr></thead>
<tbody>
<tr><td>100%</td><td>Requiring more than one daily injection of insulin, restricted diet, and regulation of activities (avoidance of strenuous occupational and recreational activities) with episodes of ketoacidosis or hypoglycemic reactions requiring at least three hospitalizations per year or weekly visits to a diabetic care provider, plus either progressive loss of weight and strength or complications that would be compensable if separately evaluated</td></tr>
<tr><td>60%</td><td>Requiring one or more daily injection of insulin, restricted diet, and regulation of activities with episodes of ketoacidosis or hypoglycemic reactions requiring one or two hospitalizations per year or twice a month visits to a diabetic care provider, plus complications that would not be compensable if separately evaluated</td></tr>
<tr><td>40%</td><td>Requiring one or more daily injection of insulin, restricted diet, and regulation of activities</td></tr>
<tr><td>20%</td><td>Requiring one or more daily injection of insulin and restricted diet, or; oral hypoglycemic agent and restricted diet</td></tr>
<tr><td>10%</td><td>Manageable by restricted diet only</td></tr>
</tbody></table></div>
<p>In plain words: <strong>“regulation of activities”</strong> means your provider has told you to avoid strenuous work and exercise because of your diabetes. Put that in your medical record if it is true, because it separates 20% from 40%.</p>
<h3 id="complications">Complications are rated separately</h3>
<p>Diabetes can damage nerves (neuropathy), eyes (retinopathy) and kidneys. The regulation says to <strong>evaluate compensable complications of diabetes separately</strong>, unless they are part of the criteria used to support a 100% rating. Complications that wouldn’t be compensable on their own are counted as part of the diabetes. So list each complication on your claim, and ask your accredited helper to make sure VA rates each one. VA also won’t ask for a glucose tolerance test just for rating purposes once diabetes is clearly diagnosed.</p>

<h2 id="medicines">Paying for diabetes medicines and insulin</h2>
<h3 id="va-copays">At VA</h3>
<p>VA’s 2026 outpatient medication copays, for each 1 to 30 day supply:</p>
<ul>
<li><strong>Tier 1</strong> (preferred generics): $5. <strong>Tier 2</strong> (non-preferred generics and some over-the-counter medicines): $8. <strong>Tier 3</strong> (brand names): $11. Tier 0 medicines have no copay.</li>
<li><strong>Yearly cap:</strong> once you’ve been charged $700 in medication copays in a calendar year, you pay no more medication copays that year.</li>
<li><strong>No medication copays</strong> in priority group 1, which includes veterans rated 50% or more for a service-connected condition. Veterans rated 40% or less whose income is at or below VA’s national limits may also get free medicines if they give VA their income information.</li>
</ul>
<p>Ask your VA pharmacy which tier each of your diabetes medicines is in.</p>
<h3 id="outside-va">Outside VA</h3>
<ul>
<li><strong>Medicare:</strong> a one-month supply of each Part D- or Part B-covered insulin costs <strong>no more than $35</strong>, with no deductible. Part B covers insulin used in a pump covered as durable medical equipment.</li>
<li><strong>Lilly:</strong> all Lilly insulins are $35 a month at retail pharmacies for people with commercial insurance or no insurance, with a savings card from Lilly’s site. Lilly says government rules exclude people in federal insurance programs.</li>
<li><strong>Novo Nordisk (NovoCare):</strong> MyInsulinRx offers a monthly supply of covered Novo Nordisk insulins for as little as $35, for people with commercial insurance or none. Its Patient Assistance Program may give diabetes medicine free to people who are uninsured or on Medicare, and a one-time Immediate Supply helps people at risk of rationing insulin.</li>
</ul>
<p><strong>Ephraim’s Law</strong>, our sister guide on insulin prices, keeps the full list current: every drugmaker program, free insulin programs, state insulin copay caps, and how lawmakers voted on insulin prices. <a href="{EPHRAIMS_HELP}">See every way to get insulin you can afford</a>, or start at <a href="{EPHRAIMS_LAW}">Ephraim’s Law</a>.</p>

<h2 id="caregivers">Caring for a veteran with diabetes</h2>
<p>Family members, friends and neighbors who help a veteran can get support from VA. The <strong>Program of General Caregiver Support Services</strong> is open to caregivers of veterans enrolled in VA health care. A caregiver doesn’t have to be a relative or live with the veteran.</p>
<ul>
<li><strong>What it offers:</strong> peer support mentoring, skills training, coaching, telephone support, online programs, respite care and referrals.</li>
<li><strong>Who to call:</strong> the VA Caregiver Support Line, {tel("1-855-260-3274", "18552603274")}. Every VA facility has a Caregiver Support Team; ask for yours.</li>
<li><strong>Learn the emergencies below.</strong> CDC says the people around you should know the signs of low blood sugar, how to test blood sugar, what to do, and, if there’s a glucagon kit, how and when to use it and where it is kept.</li>
</ul>
<p>Our sister guide Mobility Talk has more <a href="{MOBILITY_RESPITE}">caregiver and respite help</a>, and for moms carrying a lot, Yoga Mom Talk lists <a href="{YMT_TAKE_CARE}">someone to talk to on the hard days</a>.</p>

<h2 id="emergencies">Know the emergencies</h2>
<p>Your VA care team can give you a plan made for you. These are the general signs CDC lists.</p>
<h3 id="low">Low blood sugar (hypoglycemia)</h3>
<p><strong>Common signs:</strong> fast heartbeat, shaking, sweating, nervousness or anxiety, irritability or confusion, dizziness and hunger. <strong>As it gets worse:</strong> feeling weak, trouble walking or seeing clearly, acting strange or confused, and seizures. Severe low blood sugar can make someone pass out, and they often need someone else’s help.</p>
<ol class="steps-list">
<li><strong>If the person is awake and can swallow:</strong> CDC’s 15-15 rule is to have 15 grams of carbs, wait 15 minutes, and check blood sugar again. If it is still below 70 mg/dL, repeat. Once it is back in range, eat a balanced snack or meal with protein and carbs.</li>
<li><strong>If the person passes out from severe low blood sugar:</strong> CDC says injectable glucagon is the best treatment. Use it if they have a kit and you know how. Then get emergency medical care right away: call {tel("911")}.</li>
<li><strong>Once they wake up and can swallow,</strong> give a fast-acting sugar such as regular (not diet) soda or fruit juice, then food with long-acting carbs and protein.</li>
</ol>
<h3 id="dka">Diabetic ketoacidosis (DKA)</h3>
<p>DKA happens when blood sugar is very high and insulin is low. It is a medical emergency. <strong>Early signs</strong> are being very thirsty and urinating much more than usual. Worse signs can come quickly: fast, deep breathing, dry skin and mouth, a flushed face, fruity-smelling breath, headache, muscle stiffness or aches, being very tired, nausea and vomiting, and stomach pain. Common causes are illness and missed insulin, a clogged insulin pump or the wrong insulin dose.</p>
<p><strong>Go to the emergency room or call {tel("911")} right away</strong> if blood sugar stays at 300 mg/dL or above, the breath smells fruity, the person is vomiting and can’t keep food or drinks down, has trouble breathing, or has several signs of DKA.</p>

<h2 id="your-state">Free claim help in your state</h2>
<p>A county or local veterans service office helps you file a diabetes or Agent Orange claim for free, and VA medical centers and clinics are where diabetes care starts. Choose your state for its veterans offices; the second link lists its VA locations, nearest first:</p>
{state_claim_links()}

<h2 id="more">More help for some veterans and families</h2>
<ul>
<li><strong>Amputation, vision loss or another disability:</strong> <a href="{MOBILITY_DIABETES}">Mobility Talk: Diabetes and disability</a>, from foot care and amputation to vision loss, Social Security and each state's job help, or <a href="{MOBILITY}">all of Mobility Talk</a>.</li>
<li><strong>Moms and families:</strong> <a href="{YMT_DIABETES}">Yoga Mom Talk: Diabetes in the family</a>, for a child with type 1, school rights, camps and gestational diabetes.</li>
<li><strong>Everyday adult life:</strong> <a href="{EARTH_RULES_DIABETES}">Earth Rules: Diabetes</a>, the everyday basics for any adult, from getting tested to work and travel rights.</li>
<li><strong>Native veterans and families:</strong> <a href="{NINAS_MAP}">Nina’s Map</a>, resources for Native American and Indigenous people.</li>
<li><strong>Black veterans and families:</strong> <a href="{AFROMAPS}">Afromaps</a>, a free guide for Black communities.</li>
<li><strong>Insulin prices and how lawmakers voted:</strong> <a href="{EPHRAIMS_LAW}">Ephraim’s Law</a>.</li>
</ul>
'''


PAGES = {
    'va-health-care.html': {
        'title': 'VA Health Care: Who Qualifies, How to Apply and Priority Groups | VHG',
        'description': 'Get VA health care: who qualifies, the four ways to apply with VA Form 10-10EZ, what to have ready, the 8 priority groups and what happens next.',
        'eyebrow': 'FOR EVERY VETERAN', 'h1': 'Getting VA health care, step by step',
        'intro': 'VA health care starts with one form. Here is who qualifies, how to apply in one sitting, what to have ready and what happens after.',
        'nav': [('#apply', 'How to apply'), ('#related', 'Other topics')],
        'toc': [('who', 'Who can get VA health care'), ('apply', 'Four ways to apply'), ('ready', 'What to have ready'),
                ('priority', 'Priority groups'), ('after', 'After you apply'), ('sources', 'Sources')],
        'body': health_body, 'sources': HEALTH_SOURCES, 'urgent': False, 'checked': CHECKED_HEALTH,
        'card': ('Getting VA health care', 'Who qualifies, the four ways to apply, priority groups and what happens next'),
    },
    'beneficiary-travel.html': {
        'title': 'VA Travel Pay: Who Qualifies, Mileage, Deductible and Filing in BTSSS | VHG',
        'description': 'VA travel pay in plain words: who qualifies, the mileage rate and deductible, filing in BTSSS within 30 days, and ambulance or wheelchair van rides.',
        'eyebrow': 'FOR EVERY VETERAN', 'h1': 'VA travel pay, step by step',
        'intro': 'Getting to VA appointments costs money. If you qualify, VA pays mileage and some other costs back. Here is who qualifies, what VA pays, and how to file in time.',
        'nav': [('#file', 'How to file'), ('#related', 'Other topics')],
        'toc': [('who', 'Who can get travel pay'), ('what', 'What VA pays'), ('deductible', 'The deductible'), ('file', 'File within 30 days'),
                ('special-mode', 'Ambulance or wheelchair van'), ('rides', 'Need a ride?'), ('sources', 'Sources')],
        'body': travel_body, 'sources': TRAVEL_SOURCES, 'urgent': False,
        'card': ('VA travel pay', 'Mileage to VA appointments, the deductible, and filing within 30 days'),
    },
    'community-care.html': {
        'title': 'VA Community Care: Eligibility, Referrals and the Urgent Care Benefit | VHG',
        'description': 'When VA pays for care outside VA: the six eligibility rules, drive and wait time standards, getting a referral, and urgent care without one.',
        'eyebrow': 'FOR EVERY VETERAN', 'h1': 'VA community care, step by step',
        'intro': 'Sometimes VA pays for care from a provider near you instead of at a VA facility. Here is who is eligible, how to get a referral, and how the urgent care benefit works.',
        'nav': [('#referral', 'Get a referral'), ('#related', 'Other topics')],
        'toc': [('what', 'What community care is'), ('eligible', 'Who is eligible'), ('standards', 'Drive and wait time standards'),
                ('referral', 'How to get a referral'), ('urgent', 'Urgent care benefit'), ('travel', 'Getting there'), ('sources', 'Sources')],
        'body': community_body, 'sources': COMMUNITY_SOURCES, 'urgent': False,
        'card': ('VA community care', 'Care outside VA: who qualifies, referrals, and urgent care without one'),
    },
    'women-veterans.html': {
        'title': 'Women Veterans: VA Call Center, Program Managers and Maternity Care | VHG',
        'description': 'For women veterans: the Women Veterans Call Center, Women Veteran Program Managers, VA maternity care coordination, newborn care and MST help.',
        'eyebrow': 'FOR WOMEN VETERANS', 'h1': 'Help for women veterans',
        'intro': 'The number of women veterans using VA health care has tripled since 2001. Here is who to call, who to ask for at your VA, and how VA covers pregnancy and a new baby.',
        'nav': [('#call-center', 'Call center'), ('#related', 'Other topics')],
        'toc': [('call-center', 'Women Veterans Call Center'), ('program-managers', 'Women Veteran Program Managers'), ('maternity', 'Pregnancy and maternity care'),
                ('mst', 'After military sexual trauma'), ('housing', 'Housing help'), ('sources', 'Sources')],
        'body': women_body, 'sources': WOMEN_SOURCES, 'urgent': True,
        'card': ('Women veterans', 'Call center, Women Veteran Program Managers, maternity care and newborn coverage'),
    },
    'lgbtq-veterans.html': {
        'title': 'LGBTQ+ Veterans: VA Care, Don’t Ask Don’t Tell Discharge Upgrades | VHG',
        'description': 'For LGBTQ+ veterans: VA care coordinators, upgrading a Don’t Ask, Don’t Tell discharge (DoD boards and forms), and VA benefits after an upgrade.',
        'eyebrow': 'FOR LGBTQ+ VETERANS', 'h1': 'Help for LGBTQ+ veterans',
        'intro': 'VA care that respects who you are, and how to correct a discharge given under Don’t Ask, Don’t Tell, with the VA benefits that can follow.',
        'nav': [('#dadt', 'DADT upgrades'), ('#related', 'Other topics')],
        'toc': [('care', 'VA health care'), ('dadt', 'Don’t Ask, Don’t Tell'), ('apply', 'Upgrade or correction'),
                ('benefits', 'VA benefits'), ('mst', 'After military sexual trauma'), ('sources', 'Sources')],
        'body': lgbtq_body, 'sources': LGBTQ_SOURCES, 'urgent': True,
        'card': ('LGBTQ+ veterans', 'VA care coordinators, Don’t Ask, Don’t Tell discharge upgrades and VA benefits'),
    },
    'homeless-veterans.html': {
        'title': 'Homeless Veterans: VA Call Center, HUD-VASH, SSVF and Stand Downs | VHG',
        'description': 'Homeless or about to lose housing? The 24/7 VA call center, HUD-VASH vouchers, SSVF, Grant and Per Diem, HCHV outreach, stand downs and help in your state.',
        'eyebrow': 'FOR EVERY VETERAN', 'h1': 'Homeless or about to be: VA housing help',
        'intro': 'No veteran should be without a safe place to sleep. One call starts the help; here are the programs behind it and the housing list for your state.',
        'nav': [('#call', 'Start with one call'), ('#related', 'Other topics')],
        'toc': [('call', 'Start with one call'), ('programs', 'VA’s homeless programs'), ('hud-vash', 'HUD-VASH'), ('ssvf', 'SSVF'),
                ('hchv', 'Health Care for Homeless Veterans'), ('stand-downs', 'Stand downs'), ('your-state', 'Help in your state'),
                ('more', 'More help'), ('sources', 'Sources')],
        'body': homeless_body, 'sources': HOMELESS_SOURCES, 'urgent': True,
        'card': ('Homeless or about to be', '24/7 VA call center, HUD-VASH, SSVF, stand downs and your state’s housing list'),
    },
    'dental-care.html': {
        'title': 'Dental Care for Veterans: Medicare, Medicaid, VA Dental and VADIP | VHG',
        'description': 'When Medicare pays for dental work and extractions, Medicaid and nursing home dental rules, VA dental classes, VADIP and veteran dental programs.',
        'eyebrow': 'FOR EVERY VETERAN AND FAMILY', 'h1': 'Dental care: Medicare, Medicaid and VA',
        'intro': 'Medicare does pay for some dental care, including pulling infected teeth before certain treatments. Here is when, plus Medicaid, nursing home rules, VA dental care and lower-cost insurance.',
        'nav': [('#medicare', 'Medicare'), ('#va-dental', 'VA dental'), ('#related', 'Other topics')],
        'toc': [('medicare', 'Original Medicare'), ('medicare-advantage', 'Medicare Advantage'), ('medicaid', 'Medicaid'),
                ('nursing-homes', 'In a nursing home'), ('va-dental', 'VA dental care'), ('vadip', 'VADIP insurance'),
                ('programs', 'State and county programs'), ('sources', 'Sources')],
        'body': dental_body, 'sources': DENTAL_SOURCES, 'urgent': False, 'checked': CHECKED_DENTAL,
        'card': ('Dental care: Medicare, Medicaid and VA', 'When Medicare pays for dental work, nursing home rules, VA dental and VADIP'),
    },
    'diabetes.html': {
        'title': 'Diabetes Help for Veterans: VA Care, Agent Orange Claims, Ratings and Insulin | VHG',
        'description': 'For veterans with diabetes and their families: VA diabetes care, Agent Orange claims, how VA rates diabetes, paying for insulin, caregivers and emergencies.',
        'eyebrow': 'FOR VETERANS, FAMILIES AND CAREGIVERS', 'h1': 'Living with diabetes, or helping someone who is',
        'intro': 'Practical help for veterans with diabetes and the people who support them: VA care that protects feet and eyes, the Agent Orange claim, how VA rates diabetes, paying for insulin, and the emergencies to know.',
        'nav': [('#agent-orange', 'Agent Orange claims'), ('#emergencies', 'Emergencies'), ('#related', 'Other topics')],
        'toc': [('va-care', 'Diabetes care at VA'), ('agent-orange', 'Type 2 diabetes and Agent Orange'), ('rating', 'How VA rates diabetes'),
                ('medicines', 'Paying for medicines and insulin'), ('caregivers', 'Caring for a veteran'), ('emergencies', 'Know the emergencies'),
                ('your-state', 'Free claim help in your state'), ('more', 'More help'), ('sources', 'Sources')],
        'body': diabetes_body, 'sources': DIABETES_SOURCES, 'urgent': False, 'checked': CHECKED_DIABETES,
        'card': ('Diabetes: care, claims and insulin', 'VA diabetes care, Agent Orange claims, ratings, insulin costs and help for caregivers'),
    },
}

# Other pages of the guide a reader of these pages may need. Each page lists the others, and these.
RELATED_MORE = [
    ('va-claims-appeals.html', 'VA claims and appeals, step by step', 'Intent to file, free help and the three decision reviews'),
    ('state-veterans-homes/', 'State veterans homes in every state', 'Address, phone, care, who can apply and cost for each home'),
    ('mst.html', 'Help after military sexual trauma', 'Free VA care, Vet Centers, claims and discharge help'),
    ('bad-paper/', 'Other-than-honorable or bad-conduct discharge', 'What VA can still do, how upgrades work and free help'),
    ('toxic-exposure.html', 'Agent Orange, the PACT Act and toxic exposure', 'Conditions VA presumes, screening and survivor benefits'),
]


def related(current):
    mine = [(slug, p['card'][0], p['card'][1]) for slug, p in PAGES.items() if slug != current]
    items = ''.join(f'<li><a href="{escape(h)}"><strong>{escape(t)}</strong></a> · {escape(line)}</li>'
                    for h, t, line in mine + [r for r in RELATED_MORE if r[0] != current])
    return f'<h2 id="related">More help in this guide</h2><ul class="related">{items}</ul>'


def sources(items, checked=CHECKED):
    lis = ''.join(f'<li>{a(u, label)}</li>' for label, u in items)
    return (f'<h2 id="sources">Sources</h2><p class="small">Each fact on this page comes from one of these official pages, read on {checked}. '
            'Agencies change their rates, hours and programs; the linked page is the final word.</p><ul class="sources">' + lis + '</ul>')


def page(slug):
    p = PAGES[slug]
    toc_html = '<nav class="toc" aria-label="On this page"><strong>On this page</strong><ul>' + ''.join(
        f'<li><a href="#{i}">{escape(label)}</a></li>' for i, label in p['toc']) + '</ul></nav>'
    # Crisis and urgent lines sit with the page's resources, just before its sources, never at the top
    # (Travis, November 28, 2026: the guide reads as a normal resource guide anyone can use).
    urgent = ''
    if p['urgent']:
        urgent = (f'<h2 id="urgent-lines">Crisis and urgent lines</h2><p>Veterans Crisis Line: call {tel("988")} and press 1, '
                  f'or text <a href="sms:838255">838255</a>. If someone is in danger right now, call {tel("911")}.</p>\n')
    checked = p.get('checked', CHECKED)
    content = p['body']() + related(slug) + urgent + sources(p['sources'], checked)
    nav = ''.join(f'<a href="{h}">{escape(t)}</a>' for h, t in p['nav'])
    extra = '.steps-list li{margin:10px 0;scroll-margin-top:12px}.state-links{columns:3 12em;padding-left:20px}.state-links li{break-inside:avoid}'
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(p['title'])}</title>
<meta name="description" content="{escape(p['description'])}">
<link rel="canonical" href="{BASE_URL}{slug}">
<meta property="og:type" content="article">
<meta property="og:title" content="{escape(p['h1'])}">
<meta property="og:description" content="{escape(p['description'])}">
<meta property="og:url" content="{BASE_URL}{slug}">
<meta property="og:image" content="{BASE_URL}assets/vhg-logo.png">
<link rel="stylesheet" href="assets/family-guide.css">
{visuals.stylesheet()}
<style>{CSS}{extra}</style>
<script src="assets/analytics.js" defer></script></head><body>
<a class="skip" href="#main">Skip to the page</a>
<header><nav aria-label="Main"><a href="./">Veteran Resource Guide</a>{nav}</nav>
<div class="hero"><p class="eyebrow">{escape(p['eyebrow'])}</p><h1>{escape(p['h1'])}</h1><p>{escape(p['intro'])}</p><p class="checked">Facts checked against official sources on {checked}.</p></div></header>
<main class="topic" id="main">
{toc_html}
{content}
{report_link(p['h1'])}
</main>
<footer class="topic"><p>Free from <a href="https://www.vethomeguard.org/">Veteran Home Guardians</a>, an independent 501(c)(3) nonprofit (EIN 33-4637180) that visits veterans in Ohio nursing homes. We are not the U.S. Department of Veterans Affairs. This page gives general information and referral routes. It does not decide eligibility, give legal advice or represent anyone in a claim. Nothing you read or click here is saved.</p>
<p><a href="./">Veteran Resource Guide</a> · <a href="counties/">County veterans offices</a> · <a href="privacy.html">Privacy</a></p></footer>
</body></html>
'''


def pages():
    return list(PAGES)


def outputs():
    # Full Open Graph and Twitter tags for shared links (scripts/landing.py); the title stays as written here.
    import landing
    return {slug: landing.complete_social(page(slug)) for slug in PAGES}
