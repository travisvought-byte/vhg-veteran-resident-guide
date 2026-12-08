// Travis's field comments (owner direction, December 7, 2026): short, plain notes on what usually happens, what to
// check and what nobody says, named for the collector's "field comment" on an intelligence report. Off until the
// reader turns them on with the switch under the page title; the choice is remembered in this browser only.
// Nothing is sent anywhere. Pages without comments are left untouched. Loaded on every page by assets/analytics.js.
//
// To add a comment: add an entry to COMMENTS with the page path (as served, "index.html" for the home page),
// a title, the text, and an official source for any factual claim, then bump CHECKED to the day you read the sources.
(function () {
  'use strict';
  if (window.fieldCommentsLoaded) return;
  window.fieldCommentsLoaded = true;

  var LABEL = "Travis's field comments", ONE = 'Field comment:', KEY = 'vhg-field-comments', CHECKED = '2026-12-07';
  var HOSTS = /^(guide\.vethomeguard\.org|localhost|127\.0\.0\.1|[\w-]+\.github\.io)$/;
  var COMMENTS = [
    {page: 'index.html', title: 'Treat every listing like a report with a date on it',
      text: 'Every listing in this guide was checked on the date shown beside it. Offices move, programs run out of money and phone trees change without anyone updating a website. Before you drive anywhere, call and confirm they are open, that they still do what you need, and what to bring. Write down the date, the name of the person you talked to and what they told you. When something goes sideways later, that note is worth more than anything you remember.'},
    {page: 'va-claims-appeals.html', title: 'A claim is decided on evidence, so build it like a case file',
      text: 'For each condition, VA needs three things: a current diagnosis, an event, injury or exposure in service, and a link between the two. Before you file, line every condition up with the page that proves each of those three parts. The part you leave empty is the part that gets denied. And no one may charge you to help with a first claim; county veterans offices and accredited service officers do it free.',
      sources: [['38 CFR 3.303: how service connection is decided', 'https://www.law.cornell.edu/cfr/text/38/3.303'],
        ['38 U.S.C. 5904: fees for VA claims help', 'https://www.law.cornell.edu/uscode/text/38/5904'],
        ['VA: find an accredited representative', 'https://www.va.gov/get-help-from-accredited-representative/find-rep/']]},
    {page: 'bad-paper/index.html', title: 'Get your whole file before you write a word',
      text: 'Discharge review boards decide on the record in front of them. Request your complete personnel and medical records first, read them end to end, and note anything wrong, missing or out of order. Then build your statement around what the file shows and what it leaves out. Medical evidence of PTSD, a brain injury or military sexual trauma changes how the boards must read the record, so get it on paper.',
      sources: [['National Archives: military service records (SF-180)', 'https://www.archives.gov/veterans/military-service-records']]},
    {page: 'va-pension-aid-attendance.html', title: 'Be wary of anyone who wants to move your money so you qualify',
      text: 'Some advisers sell annuities or trusts to "help" a veteran qualify for pension. VA looks back three years at money and property given away or moved, and a transfer it counts can block pension for up to five years. A free accredited representative can tell you where you stand before you move a dollar. Anyone who earns a commission on the fix has a reason to tell you that you need it.',
      sources: [['38 CFR 3.276: asset transfers and the look-back', 'https://www.law.cornell.edu/cfr/text/38/3.276'],
        ['VA: pension eligibility', 'https://www.va.gov/pension/eligibility/']]},
    {page: 'facilities.html', title: 'Read the inspection report, not the brochure',
      text: "A nursing home's tour shows you its best hour. Its federal inspection report shows you what inspectors found on an ordinary day: falls, medication errors, short staffing. Read it on Medicare's Care Compare before you visit. Then visit again unannounced in the evening or on a weekend, when staffing is thinnest, and watch how long call lights stay on. Ask how long the aides on the floor have worked there; turnover tells you more than any amenity.",
      sources: [['Medicare Care Compare', 'https://www.medicare.gov/care-compare/']]},
    {page: 'elder-abuse.html', title: 'Write it down the day you see it',
      text: "Reports of neglect or money being taken go further with specifics. Write down the date, the time, what you saw, who was there and what was said, the same day, and keep copies of bank statements or photos. You don't need proof to report; that is the investigator's job. But dated notes turn \"I have a bad feeling\" into something an agency can act on."},
    {page: 'guardianship.html', title: 'Guardianship is the heaviest tool, so try the lighter ones first',
      text: "A court guardianship takes decisions away from a person and is hard to undo. A power of attorney, a health care power of attorney or a VA fiduciary for VA money alone often solves the real problem with far less cost and court time. VA's fiduciary program is separate from a court guardianship; one does not create the other.",
      sources: [['VA: fiduciary help', 'https://www.va.gov/resources/fiduciary-help/']]},
    {page: 'homeless-veterans.html', title: 'Get the referral, then ask the question nobody volunteers',
      text: 'Call the National Call Center for Homeless Veterans and write down who you spoke with and where they referred you. Then ask each program straight out: is there a waiting list, how long is it, and what can I do while I wait. Programs rarely offer that answer, and it decides whether you need a backup plan tonight.',
      sources: [['VA: National Call Center for Homeless Veterans', 'https://department.va.gov/homeless/nationalcallcenter/']]},
    {page: 'justice.html', title: 'Say "I am a veteran" early, and get it on the record',
      text: 'VA has Veterans Justice Outreach specialists whose job is to reach veterans in jails and courts, and many courts run veterans treatment courts. They can only help someone they know about. Tell the jail at booking, tell the public defender, and ask the court whether a veterans docket exists. A DD214 in the hands of family speeds all of it up.',
      sources: [['VA: Veterans Justice Outreach', 'https://department.va.gov/homeless/veterans-justice-programs/veterans-justice-outreach/']]},
    {page: 'beneficiary-travel.html', title: 'File travel pay within 30 days',
      text: 'Travel pay claims have to be filed within 30 days of the appointment, and a late claim is usually denied no matter how far you drove. File the same day from your phone while you are still in the parking lot, and keep receipts for parking and tolls.',
      sources: [['VA: file a travel pay claim', 'https://www.va.gov/health-care/file-travel-pay-reimbursement/']]},
    {page: 'end-of-life-burial.html', title: 'Put the DD214 where the family can find it',
      text: 'When a veteran dies, the funeral home needs the discharge papers to schedule a national cemetery burial and claim burial benefits. Families lose days hunting for them in the worst week of their lives. Put a copy in a labeled folder at home, give one to the person who will make the calls, and tell them where the original is.',
      sources: [['VA: schedule a burial', 'https://www.va.gov/burials-memorials/schedule-a-burial/'],
        ['National Archives: military service records', 'https://www.archives.gov/veterans/military-service-records']]},
    {page: 'help-at-home/index.html', title: 'Ask for programs by name',
      text: 'Front desks answer the question you ask. "Can I get help at home?" gets a general answer; asking for Homemaker and Home Health Aide care or Veteran-Directed Care by name gets a referral. Ask the VA primary care team to put in the consult, and write down the date it was entered so you can follow up on it.',
      sources: [['VA: Homemaker and Home Health Aide care', 'https://www.va.gov/geriatrics/pages/Homemaker_and_Home_Health_Aide_Care.asp'],
        ['VA: Veteran-Directed Care', 'https://www.va.gov/geriatrics/pages/Veteran-Directed_Care.asp']]}
  ];

  if (!HOSTS.test(location.hostname)) return;
  var here = location.pathname.replace(/^\//, '');
  if (/\.github\.io$/.test(location.hostname)) here = here.replace(/^[^\/]+\//, ''); // project preview: drop the repo name
  if (here === '' || /\/$/.test(here)) here += 'index.html';
  var mine = COMMENTS.filter(function (c) { return here === c.page; });
  if (!mine.length) return;
  var h1 = document.querySelector('main h1') || document.querySelector('h1');
  if (!h1) return;

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  }
  var css = '.fc-bar{margin:12px 0 4px}' +
    '.fc-toggle{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:8px 16px;background:#fff;color:#1b2a4a;border:2px solid #1b2a4a;border-radius:999px;font:700 16px/1.2 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;cursor:pointer}' +
    '.fc-toggle:hover{background:#eef2f8}.fc-toggle:focus-visible{outline:3px solid #b3261e;outline-offset:3px}' +
    '.fc-state{font-size:13px;padding:2px 8px;border-radius:999px;background:#e8e8e8;color:#1a1a1a;text-transform:uppercase;letter-spacing:.05em}' +
    '.fc-toggle[aria-pressed=true] .fc-state{background:#1b2a4a;color:#fff}' +
    '.fc-note{margin:14px 0;padding:12px 16px;background:#fff;color:#1a1a1a;border:2px solid #1b2a4a;border-left:10px solid #1b2a4a;border-radius:8px;font-size:16px;line-height:1.55;text-align:left}' +
    '.fc-note[hidden]{display:none}.fc-note p{margin:.35em 0;color:#1a1a1a;max-width:none}' +
    '.fc-note .fc-k{font-weight:700;color:#b3261e;text-transform:uppercase;letter-spacing:.06em;font-size:13px}' +
    '.fc-note .fc-t{font-weight:700;font-size:18px;color:#1b2a4a}.fc-note .fc-src{font-size:14px;color:#4a4a4a}.fc-note .fc-src a{color:#1b4f9c}' +
    '.fc-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}' +
    '@media print{.fc-bar{display:none}}@media (forced-colors:active){.fc-note,.fc-toggle{border-color:CanvasText}}';
  var style = el('style');
  style.textContent = css;
  document.head.appendChild(style);

  var bar = el('p', 'fc-bar'), btn = el('button', 'fc-toggle'), live = el('span', 'fc-sr');
  btn.type = 'button';
  btn.setAttribute('aria-pressed', 'false');
  btn.appendChild(el('span', '', LABEL));
  var state = el('span', 'fc-state', 'Off');
  state.setAttribute('aria-hidden', 'true');
  btn.appendChild(state);
  live.setAttribute('role', 'status');
  bar.appendChild(btn);
  bar.appendChild(live);

  var notes = mine.map(function (c, i) {
    var box = el('div', 'fc-note'), id = 'fc-t-' + i;
    box.setAttribute('role', 'note');
    box.setAttribute('aria-labelledby', id);
    box.hidden = true;
    box.appendChild(el('p', 'fc-k', ONE));
    var t = el('p', 'fc-t', c.title);
    t.id = id;
    box.appendChild(t);
    box.appendChild(el('p', '', c.text));
    if (c.sources && c.sources.length) {
      var src = el('p', 'fc-src', 'Sources: ');
      c.sources.forEach(function (s, j) {
        if (j) src.appendChild(document.createTextNode(' · '));
        var a = el('a', '', s[0]);
        a.href = s[1];
        a.rel = 'noopener';
        src.appendChild(a);
      });
      src.appendChild(document.createTextNode('. Checked ' + CHECKED + '.'));
      box.appendChild(src);
    }
    return box;
  });

  // The switch goes under the title (after its lede paragraph, if one follows), the comments right after it.
  var anchor = h1.nextElementSibling && h1.nextElementSibling.tagName === 'P' ? h1.nextElementSibling : h1;
  anchor.insertAdjacentElement('afterend', bar);
  var after = bar;
  notes.forEach(function (n) { after.insertAdjacentElement('afterend', n); after = n; });

  function saved() { try { return localStorage.getItem(KEY) === 'on'; } catch (e) { return false; } }
  function show(on, say) {
    btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    state.textContent = on ? 'On' : 'Off';
    notes.forEach(function (n) { n.hidden = !on; });
    if (say) live.textContent = on ? LABEL + ' on: ' + notes.length + ' on this page.' : LABEL + ' off.';
  }
  show(saved(), false);
  btn.addEventListener('click', function () {
    var on = btn.getAttribute('aria-pressed') !== 'true';
    try { localStorage.setItem(KEY, on ? 'on' : 'off'); } catch (e) { /* private browsing: this page only */ }
    show(on, true);
  });
}());
