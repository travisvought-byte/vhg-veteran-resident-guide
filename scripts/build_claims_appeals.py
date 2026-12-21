"""Build va-claims-appeals.html: VA disability claims and the three decision reviews, in plain words.

Run by scripts/build_public.py. Written to the veteran filing a first claim or holding a decision letter they disagree
with, and to the family member helping. It covers the intent to file, evidence, the claim exam and the decision letter;
free help from accredited representatives and county veterans offices (never a paid claim consultant); the three
decision reviews under the Appeals Modernization Act (Supplemental Claim, Higher-Level Review, Board Appeal); keeping the
effective date by filing the next review in time; and the U.S. Court of Appeals for Veterans Claims after a Board decision.

Every fact on the page comes from a page in SOURCES (VA, the Code of Federal Regulations on eCFR and the Court), read on
CHECKED. A fact no official page stated was left out. VA's processing goals change: recheck them with the sources.
The page's layout, header and footer follow the topic pages in scripts/build_core_care.py; its symbols and figures are
added by scripts/page_visuals.py like the other topic pages.
"""
from html import escape

import visuals
from build_core_care import CSS, report_link

BASE_URL = 'https://guide.vethomeguard.org/'
SLUG = 'va-claims-appeals.html'
CHECKED = 'November 30, 2026'
# Mobility Talk's step-by-step Social Security disability page (the sister guide for people with disabilities).
MOBILITY_SSDI = 'https://mobilitytalk.org/social-security-disability.html'

# (label, address). Every fact on the page comes from one of these, read on CHECKED.
SOURCES = [
    ('VA: Your intent to file a VA claim', 'https://www.va.gov/resources/your-intent-to-file-a-va-claim/'),
    ('VA: Intent to file form (VA Form 21-0966)', 'https://www.va.gov/forms/21-0966/'),
    ('VA: How to file a VA disability claim', 'https://www.va.gov/disability/how-to-file-claim/'),
    ('VA: Disability compensation effective dates', 'https://www.va.gov/disability/effective-date/'),
    ('VA: VA claim exam (C&P exam)', 'https://www.va.gov/resources/va-claim-exam/'),
    ('VA: Get help from a VA accredited representative or VSO', 'https://www.va.gov/get-help-from-accredited-representative/'),
    ('VA: VA accredited representative FAQs', 'https://www.va.gov/resources/va-accredited-representative-faqs/'),
    ('VA, Veterans Benefits Administration: Fraud prevention (predatory claims practices)', 'https://benefits.va.gov/BENEFITS/fraud-prevention.asp'),
    ('VA News, November 14, 2023: VA shares tips to protect Veterans’ benefits from fraud', 'https://news.va.gov/126030/va-shares-tips-protect-benefits-from-fraud/'),
    ('VA press release, February 19, 2019: VA’s Appeals Modernization Act takes effect today', 'https://www.va.gov/opa/pressrel/includes/viewPDF.cfm?id=5207'),
    ('VA: Choosing a decision review option', 'https://www.va.gov/resources/choosing-a-decision-review-option/'),
    ('VA: Decision reviews FAQs', 'https://www.va.gov/resources/decision-reviews-faqs/'),
    ('VA: Supplemental Claims', 'https://www.va.gov/decision-reviews/supplemental-claim/'),
    ('VA: Higher-Level Reviews', 'https://www.va.gov/decision-reviews/higher-level-review/'),
    ('VA: Board Appeals', 'https://www.va.gov/decision-reviews/board-appeal/'),
    ('38 CFR 3.2500, Review of decisions (one review at a time, continuously pursued issues, effective dates)', 'https://www.ecfr.gov/current/title-38/section-3.2500'),
    ('38 CFR 3.2601, Higher-level review', 'https://www.ecfr.gov/current/title-38/section-3.2601'),
    ('38 CFR 20.202, Notice of Disagreement (Board dockets and changing them)', 'https://www.ecfr.gov/current/title-38/section-20.202'),
    ('U.S. Court of Appeals for Veterans Claims: Court process', 'https://www.uscourts.cavc.gov/court_process.php'),
    ('U.S. Court of Appeals for Veterans Claims: Finding a representative', 'https://www.uscourts.cavc.gov/representative.php'),
]

FIND_REP = 'https://www.va.gov/get-help-from-accredited-representative/find-rep/'


def tel(display, digits):
    return f'<a href="tel:{digits}">{escape(display)}</a>'


def a(url, label):
    return f'<a href="{escape(url)}" rel="noopener">{escape(label)}</a>'


# Other pages of the guide that a veteran with a claim may need, and the sister guide's page for Social Security disability.
RELATED = [
    ('bad-paper/', 'Other-than-honorable or bad-conduct discharge', 'What VA can still do, how upgrades work and free help'),
    ('mst.html', 'Help after military sexual trauma', 'Free VA care and the evidence VA accepts for MST-related claims'),
    ('toxic-exposure.html', 'Agent Orange and the PACT Act', 'Conditions VA presumes, screening and survivor benefits'),
    ('diabetes.html', 'Diabetes: care, claims and insulin', 'The Agent Orange diabetes claim, how VA rates diabetes, and paying for insulin'),
    ('survivors.html', 'Gold Star and surviving families', 'Grief support, survivor payments, help from the branch'),
    ('va-pension-aid-attendance.html', 'VA pension and Aid and Attendance', 'Monthly help paying for care'),
    ('beneficiary-travel.html', 'VA travel pay', 'Mileage to a claim exam or VA appointment, and filing within 30 days'),
    ('lgbtq-veterans.html', 'LGBTQ+ veterans', 'Don’t Ask, Don’t Tell discharge upgrades and VA benefits'),
    (MOBILITY_SSDI, 'Social Security disability, step by step', 'SSDI and SSI on Mobility Talk, our sister guide for people with disabilities'),
]


def related():
    items = ''.join(f'<li><a href="{escape(h)}"><strong>{escape(t)}</strong></a> · {escape(line)}</li>' for h, t, line in RELATED)
    return f'<h2 id="related">More help in this guide</h2><ul class="related">{items}</ul>'


def sources():
    lis = ''.join(f'<li>{a(u, label)}</li>' for label, u in SOURCES)
    return (f'<h2 id="sources">Sources</h2><p class="small">Each fact on this page comes from one of these official pages, read on {CHECKED}. '
            'VA updates its forms, addresses and processing goals; the linked page is the final word.</p><ul class="sources">' + lis + '</ul>')


def chooser_table():
    """Which review fits: the same facts as the three sections below, side by side."""
    rows = [
        ('Supplemental Claim', 'You have new and relevant evidence VA has not seen', 'Yes, that is the point', 'No deadline; file within 1 year to keep your effective date',
         'VA Form 20-0995', 'Average of 125 days'),
        ('Higher-Level Review', 'You think VA made a mistake on the evidence it already had', 'No', 'Within 1 year of the date on your decision letter',
         'VA Form 20-0996', 'Average of 125 days'),
        ('Board Appeal', 'You want a Veterans Law Judge to decide, with or without new evidence or a hearing', 'Depends on the docket you choose',
         'Within 1 year of the date on your decision letter (60 days for a contested claim)', 'VA Form 10182', '365 to 730 days, by docket'),
    ]
    body = ''.join(f'<tr><th scope="row"><a href="#{ {"Supplemental Claim": "supplemental", "Higher-Level Review": "hlr", "Board Appeal": "board"}[n] }">{escape(n)}</a></th>'
                   + ''.join(f'<td>{escape(c)}</td>' for c in cells) + '</tr>' for n, *cells in rows)
    return ('<div class="table-wrap"><table><caption>The three decision reviews side by side</caption><thead><tr>'
            '<th scope="col">Option</th><th scope="col">Choose it when</th><th scope="col">New evidence?</th><th scope="col">Deadline</th>'
            '<th scope="col">Form</th><th scope="col">VA’s goal for a decision</th></tr></thead><tbody>' + body + '</tbody></table></div>')


def body():
    return f'''
<h2 id="file">Filing a VA disability claim</h2>
<p>VA disability compensation is for illnesses and injuries caused or made worse by military service. These are the steps, in order.</p>
<ol class="steps-list">
<li id="step-itf"><strong>Start with an intent to file.</strong> An intent to file sets a possible start date (effective date) for your benefits. After you tell VA you intend to file, you have 1 year to complete and file the claim, and if VA approves it you may get retroactive payments. You can do it online, by phone, by mail with VA Form 21-0966, or in person. If you file the claim itself online, VA sets your effective date automatically when you start the form.</li>
<li id="step-evidence"><strong>Gather your evidence.</strong> VA looks at your discharge papers (DD214 or other separation documents) and service treatment records. Add what you have: VA and private medical and hospital records, and supporting statements from family members, friends, clergy, law enforcement or people you served with. You have up to 1 year from the date VA receives your claim to turn in evidence.</li>
<li id="step-file"><strong>File the claim.</strong> The application is VA Form 21-526EZ. VA takes it online, by mail, by fax, in person at a VA regional office, or through an accredited representative. By mail: Department of Veterans Affairs, Claims Intake Center, PO Box 4444, Janesville, WI 53547-4444.</li>
<li id="step-exam"><strong>Go to the claim exam if VA asks.</strong> VA schedules a claim exam (a compensation and pension, or C&amp;P, exam) only if it needs more information. Any tests the examiner orders are at no cost to you, and you don’t need to bring anything. Missing the exam delays your claim. To reschedule, call the number on your appointment letter at least 48 hours ahead; an exam with a VA contractor can be rescheduled only once. The examiner does not decide your claim.</li>
<li id="step-letter"><strong>Read the decision letter.</strong> VA decides the claim and sends you a decision letter. Keep it: the date on that letter starts the 1-year clock for a Higher-Level Review or a Board Appeal.</li>
</ol>
<div class="box"><h3>Leaving the service soon or recently?</h3><p>If VA gets your claim within 1 year of the day you left active service, the effective date can be as early as the day after you separated. VA also takes pre-discharge claims 180 to 90 days before you leave the military.</p></div>

<h2 id="help">Free help with a claim or a review</h2>
<p>You don’t have to do this alone, and you should not have to pay to file a first claim.</p>
<ul>
<li><strong>Veterans Service Organization (VSO) representatives.</strong> VA says the services an accredited VSO representative provides on your claim are always free. {a(FIND_REP, 'Find an accredited representative or VSO')} with VA’s search tool.</li>
<li><strong>Your county veterans office.</strong> VA names county and Tribal Veteran Service Officers as a safe place to get claim information and help. Find yours: <a href="counties/">county veterans offices in every state</a>, or <a href="./?view=claims#directory">claims help in your state</a> in this guide.</li>
<li><strong>Accredited attorneys and claims agents.</strong> Some help for free on first claims. Most take cases after VA has decided your first claim; VA permits them to charge fees at that stage.</li>
</ul>
<div class="box warn"><h3>Watch out for paid claim consultants</h3>
<p>VA’s fraud page warns about predatory claims practices: “Do not pay ANYONE to help you file an initial claim for benefits.” Do not sign a contract to pay an unauthorized company a fee to help with VA claims. Such companies may not be recognized by VA and may be trying to charge illegal fees. VA’s news service has called them “claim sharks”: professionals who use aggressive tactics by mail, phone and online.</p>
<ul><li>Before anyone helps you, check that they are accredited with VA’s Office of General Counsel search tool.</li>
<li>If someone who isn’t accredited tries to help you prepare or present a claim, you can file a complaint with VA.</li>
<li>Report fraud to VA at {tel('833-38V-SAFE', '8333887233')}, or call VA at {tel('800-827-1000', '8008271000')}.</li></ul></div>

<h2 id="reviews">If you disagree with the decision: three ways to ask for a new look</h2>
<p>Since the Appeals Modernization Act took effect on February 19, 2019, a veteran who disagrees with a VA claims decision has three decision review options. VA calls an appeal of a claim decided on or after that date a modernized appeal. If you already appealed a decision dated before February 19, 2019, you stay in VA’s legacy appeals process.</p>
<p>The same reviews cover more than disability pay: VA’s Supplemental Claim page also lists pension and survivor benefits, life insurance, VA health care benefits and the family caregiver program. Surviving families: see <a href="survivors.html">Gold Star and surviving families</a>.</p>
<h3 id="which">Which option fits?</h3>
<ul>
<li><strong>You have new evidence</strong> (for example a medical record or a supporting statement VA hasn’t seen): a <a href="#supplemental">Supplemental Claim</a>.</li>
<li><strong>No new evidence, but you think the decision has an error</strong>: a <a href="#hlr">Higher-Level Review</a>.</li>
<li><strong>You want a judge to decide</strong>, and perhaps to add evidence or have a hearing: a <a href="#board">Board Appeal</a>.</li>
<li><strong>The Board decided and you still disagree</strong>: the <a href="#after-board">Court of Appeals for Veterans Claims</a> within 120 days, or a Supplemental Claim with new and relevant evidence.</li>
</ul>
{chooser_table()}
<p class="small">The goals are VA’s averages as its review page stated them on {CHECKED}, not promises. Not sure? An accredited VSO representative can help you choose, free.</p>

<h2 id="supplemental">Supplemental Claim: add new and relevant evidence</h2>
<ul>
<li><strong>What it is:</strong> you add evidence that is new (VA hasn’t considered it before) and relevant (it proves or disproves something in your claim). A VA reviewer decides if it changes the decision.</li>
<li><strong>Form:</strong> VA Form 20-0995, Decision Review Request: Supplemental Claim. File online (disability compensation only), by mail, or in person at a VA regional office (not for health care benefits). Disability compensation by mail: Department of Veterans Affairs, Claims Intake Center, PO Box 4444, Janesville, WI 53547; other benefits use the address for that benefit.</li>
<li><strong>Deadline:</strong> there is none, but VA recommends filing within 1 year of the date on your decision letter to keep your effective date (see <a href="#effective-date">keep your effective date</a>).</li>
<li><strong>Getting the evidence:</strong> VA can help gather new evidence you identify. For records from a private doctor, add VA Form 21-4142.</li>
<li><strong>After you file:</strong> you don’t need to do anything unless VA writes to ask for more. Don’t miss any exam VA schedules.</li>
<li><strong>If you still disagree:</strong> ask for a Higher-Level Review or a Board Appeal.</li>
</ul>

<h2 id="hlr">Higher-Level Review: a new look at the same evidence</h2>
<ul>
<li><strong>Who reviews it:</strong> under the regulation, an experienced adjudicator who did not take part in the earlier decision, giving no deference to it. They decide whether an error or a difference of opinion changes the decision.</li>
<li><strong>No new evidence:</strong> you can’t add evidence. The review uses what VA had when it decided.</li>
<li><strong>Informal conference (optional):</strong> you can ask for one call with the reviewer, one per review, to point out the errors you see. It isn’t a formal hearing, and no new evidence can come in. If you have a representative, plan the call with them.</li>
<li><strong>Form and deadline:</strong> VA Form 20-0996, Decision Review Request: Higher-Level Review, within 1 year of the date on your decision letter (on an initial claim or a Supplemental Claim). File online (disability compensation only), by mail (disability compensation: Claims Intake Center, PO Box 4444, Janesville, WI 53547), or in person at a VA regional office (not for health care benefits).</li>
<li><strong>What can happen:</strong> you get a new decision letter. If the reviewer finds VA didn’t help you get evidence you needed (a “duty-to-assist error”), VA lists the steps to fix it, gathers the evidence and decides again.</li>
<li><strong>Limits:</strong> you can’t ask for a Higher-Level Review after an earlier Higher-Level Review or Board Appeal on the same issue.</li>
<li><strong>If you still disagree:</strong> file a Supplemental Claim with new evidence, or a Board Appeal.</li>
</ul>

<h2 id="board">Board Appeal: a Veterans Law Judge decides</h2>
<p>A Board Appeal goes to a Veterans Law Judge at the Board of Veterans’ Appeals in Washington, D.C. Use VA Form 10182, Decision Review Request: Board Appeal (Notice of Disagreement), within 1 year of the date on your decision letter on an initial claim, Supplemental Claim or Higher-Level Review. For a contested claim the limit is 60 days. File online, in person at a VA regional office, or by mail to Board of Veterans’ Appeals, PO Box 27063, Washington, DC 20038. On the form you choose one of three dockets (lists of cases):</p>
<div class="table-wrap"><table><caption>The three Board dockets</caption>
<thead><tr><th scope="col">Docket</th><th scope="col">Evidence and hearing</th><th scope="col">Board’s goal for a decision</th></tr></thead>
<tbody><tr><th scope="row">Direct Review</th><td>The judge reviews the evidence already in your case. No new evidence, no hearing.</td><td>Average of 365 days (1 year)</td></tr>
<tr><th scope="row">Evidence Submission</th><td>You can send new evidence within 90 days of the date the Board receives your request. No hearing.</td><td>Average of 550 days (1.5 years)</td></tr>
<tr><th scope="row">Hearing</th><td>A hearing with a judge: a virtual tele-hearing from your computer or phone, a videoconference at a VA location near you, or in person at the Board in Washington, D.C. You can add evidence at the hearing or within 90 days after it.</td><td>Average of 730 days (2 years)</td></tr></tbody></table></div>
<ul>
<li><strong>Changing the docket:</strong> you can switch by filing a new form within 1 year of the date VA mailed the decision you are appealing, or within 60 days of the Board receiving your first form, whichever is later, unless you have already sent evidence or testimony.</li>
<li><strong>Next:</strong> the Board writes when it has added your case to its docket. Usually you don’t need to do anything else unless the Board asks.</li>
</ul>

<h2 id="after-board">After a Board decision: the Court of Appeals for Veterans Claims</h2>
<p>If you disagree with the Board, you can file a Supplemental Claim with new and relevant evidence, or appeal to the U.S. Court of Appeals for Veterans Claims. The Court appeal is filed with the Court, not with VA.</p>
<ul>
<li><strong>Deadline:</strong> the Court’s Clerk must receive your Notice of Appeal within 120 days of the date the Board decision was mailed.</li>
<li><strong>Cost:</strong> a $50 filing fee, or a Declaration of Financial Hardship instead.</li>
<li><strong>What the Court looks at:</strong> the Board decision, the written record and both sides’ written arguments. The Court does not take new evidence.</li>
<li><strong>A lawyer:</strong> not required, and the Court will not appoint one. The Veterans Consortium Pro Bono Program, a nonprofit, finds and trains lawyers who represent some veterans before the Court free of charge; the Court’s {a('https://www.uscourts.cavc.gov/representative.php', 'finding a representative page')} links to it.</li>
</ul>

<h2 id="effective-date">Keep your effective date: file the next step in time</h2>
<p>Your effective date is the start date for your benefits. Under VA’s rules you keep the earlier date if you continuously pursue the issue: after each decision, you file one of the available reviews within 1 year (an appeal to the Court must be on time under the Court’s 120-day rule).</p>
<ul>
<li>After a decision on your first claim or a Supplemental Claim: a Supplemental Claim, a Higher-Level Review or a Board Appeal.</li>
<li>After a Higher-Level Review: a Supplemental Claim or a Board Appeal.</li>
<li>After a Board decision: a Supplemental Claim or an appeal to the Court.</li>
</ul>
<p>If you file a Supplemental Claim more than 1 year after the decision, the effective date can be no earlier than the day VA receives that Supplemental Claim.</p>
<p><strong>One review at a time:</strong> while one review of an issue is pending, you can’t file a different review of the same issue. You can change your mind by withdrawing the first request and filing the other one within 1 year of the decision.</p>

<h2 id="discharge">If your discharge is the problem</h2>
<p>If VA’s decision turned on your character of discharge, the guide’s <a href="bad-paper/">bad paper section</a> explains VA’s own review of your service, discharge upgrades and free help.</p>
'''


def page():
    title = 'VA Disability Claims and Appeals: Supplemental Claim, Higher-Level Review, Board | VHG'
    description = ('How to file a VA disability claim and get free help, then the three ways to appeal: Supplemental Claim, '
                   'Higher-Level Review and Board Appeal, with forms and deadlines.')
    h1 = 'VA disability claims and appeals, step by step'
    intro = ('How to file a claim, where to get free help, and what to do with a decision letter you disagree with: '
             'the three decision reviews, their forms and deadlines, and how to keep your effective date.')
    toc = [('file', 'Filing a claim'), ('help', 'Free help'), ('reviews', 'Which review fits'), ('supplemental', 'Supplemental Claim'),
           ('hlr', 'Higher-Level Review'), ('board', 'Board Appeal'), ('after-board', 'After a Board decision'),
           ('effective-date', 'Keep your effective date'), ('discharge', 'If your discharge is the problem'), ('sources', 'Sources')]
    toc_html = '<nav class="toc" aria-label="On this page"><strong>On this page</strong><ul>' + ''.join(
        f'<li><a href="#{i}">{escape(label)}</a></li>' for i, label in toc) + '</ul></nav>'
    # The crisis and urgent lines sit with the page's resources, just before its sources, never at the top
    # (Travis, November 28, 2026: the guide reads as a normal resource guide anyone can use).
    urgent = (f'<h2 id="urgent-lines">Crisis and urgent lines</h2><p>Veterans Crisis Line: call {tel("988", "988")} and press 1, '
              f'or text <a href="sms:838255">838255</a>. If someone is in danger right now, call {tel("911", "911")}.</p>\n')
    content = body() + related() + urgent + sources()
    extra = '.steps-list li{margin:10px 0;scroll-margin-top:12px}'
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<link rel="canonical" href="{BASE_URL}{SLUG}">
<meta property="og:type" content="article">
<meta property="og:title" content="{escape(h1)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{BASE_URL}{SLUG}">
<meta property="og:image" content="{BASE_URL}assets/vhg-logo.png">
<link rel="stylesheet" href="assets/family-guide.css">
{visuals.stylesheet()}
<style>{CSS}{extra}</style>
<script src="assets/analytics.js" defer></script></head><body>
<a class="skip" href="#main">Skip to the page</a>
<header><nav aria-label="Main"><a href="./">Veteran Resource Guide</a><a href="#help">Free claim help</a><a href="#related">Other topics</a></nav>
<div class="hero"><p class="eyebrow">FOR EVERY VETERAN</p><h1>{escape(h1)}</h1><p>{intro}</p><p class="checked">Facts checked against official sources on {CHECKED}.</p></div></header>
<main class="topic" id="main">
{toc_html}
{content}
{report_link(h1)}
</main>
<footer class="topic"><p>Free from <a href="https://www.vethomeguard.org/">Veteran Home Guardians</a>, an independent 501(c)(3) nonprofit (EIN 33-4637180) that visits veterans in Ohio nursing homes. We are not the U.S. Department of Veterans Affairs. This page gives general information and referral routes. It does not decide eligibility, give legal advice or represent anyone in a claim. Nothing you read or click here is saved.</p>
<p><a href="./">Veteran Resource Guide</a> · <a href="counties/">County veterans offices</a> · <a href="privacy.html">Privacy</a></p></footer>
</body></html>
'''


def pages():
    return [SLUG]


def outputs():
    # Full Open Graph and Twitter tags for shared links (scripts/landing.py); the title stays as written here.
    import landing
    return {SLUG: landing.complete_social(page())}
