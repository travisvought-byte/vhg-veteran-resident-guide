// Travis's field comments (owner direction, December 7, 2026): short, plain notes on what usually happens, what to
// check and what nobody says, named for the collector's "field comment" on an intelligence report. Off until the
// reader turns them on with the switch under the page title. It stores nothing in the browser, so the switch starts
// off on every page. Nothing is read or sent. scripts/findbingo_site.py writes it into the pages listed below only,
// so each Find Bingo page stays one file.
//
// To add a comment: add an entry to COMMENTS with the page path as built (for example "pull-tabs/index.html"), a
// title, the text, and an official source for any factual claim, set CHECKED to the day you wrote it, and rebuild.
(function () {
  'use strict';
  if (window.fieldCommentsLoaded) return;
  window.fieldCommentsLoaded = true;

  var LABEL = "Travis's field comments", ONE = "Field comment:", KEY = "findbingo-field-comments", CHECKED = "2026-12-07";
  var HOSTS = /^(www\.)?(findbingo\.org|localhost|127\.0\.0\.1|[\w-]+\.github\.io)$/;
  var COMMENTS = [
    {"page": "how-to-play-bingo/index.html", "title": "Watch one game before you buy in", "text": "Every hall runs a little differently: how fast the caller goes, how winners are checked, which specials cost extra. Get there early, buy the smallest pack, and watch one game all the way through. Ask a regular how they play. Regulars know the hall better than any sign on the wall, and most of them are glad to explain.", "sources": []},
    {"page": "pull-tabs/index.html", "title": "A box of pull-tabs has a fixed number of winners", "text": "Each deal is printed with a set number of tickets and a set number of winners, listed on the flare. When the top prizes have already been pulled, what is left in the box is mostly losing tickets. Look at the flare and ask whether the big prizes are still in before you buy. Set your limit before you open the first one.", "sources": []},
    {"page": "bingo-age-by-state/index.html", "title": "The state sets the minimum. The hall can set its own.", "text": "A state's age rule is the floor, not a promise. A hall can be stricter, and some ask everyone for ID at the door. If you are bringing a younger player, call the hall before you drive over and ask what their rule is tonight.", "sources": []},
    {"page": "halls/index.html", "title": "Ask where the money goes", "text": "Charitable bingo exists to raise money for a cause. A good hall will tell you which group the games benefit and what the money pays for. If nobody at the hall can answer that, it tells you something about how the place is run.", "sources": []},
    {"page": "change-bingo-laws/index.html", "title": "Lead with your address, then one ask", "text": "Lawmakers' offices sort contacts by whether the person lives in the district. Put your town in the first line, say you play or volunteer there, and make one clear ask: a bill number and yes or no. Ask the staffer for the member's position and write down the answer and the date.", "sources": []}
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

  function saved() { return false; } // this site keeps nothing in the browser: the switch starts off on every page
  function show(on, say) {
    btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    state.textContent = on ? 'On' : 'Off';
    notes.forEach(function (n) { n.hidden = !on; });
    if (say) live.textContent = on ? LABEL + ' on: ' + notes.length + ' on this page.' : LABEL + ' off.';
  }
  show(saved(), false);
  btn.addEventListener('click', function () {
    var on = btn.getAttribute('aria-pressed') !== 'true';
    show(on, true);
  });
}());
