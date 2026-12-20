// Find Bingo hall pages (December 20, 2026): one page per place with bingo days, at state/town/place/, so Google can show
// each hall's games as events. Google's event guidelines (developers.google.com/search/docs/appearance/structured-data/event):
// a page that focuses on one event, a unique URL with markup on that URL, a separate Event for each performance, startDate,
// location (Place) and its address required. Built by hall_pages in scripts/findbingo_site.py.
const assert = require('assert'), fs = require('fs'), path = require('path');
const {JSDOM} = require('jsdom');
const root = path.resolve(__dirname, '..');
const SITE = 'https://www.findbingo.org/';
const NAMES = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
const EVENT_DAYS = 14;
const read = f => fs.readFileSync(path.join(root, f), 'utf8');
const unescape = s => s.replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
const dayOf = iso => { const [y, m, d] = iso.split('-').map(Number); return new Date(y, m - 1, d).getDay(); };
const addDays = (iso, n) => { const [y, m, d] = iso.split('-').map(Number), x = new Date(Date.UTC(y, m - 1, d + n)); return x.toISOString().slice(0, 10); };

const data = JSON.parse(read('findbingo-site/data.json'));
const ohioFinder = read('bingo-site/findbingo/ohio/index.html');
const ohioHalls = JSON.parse(ohioFinder.match(/window\.FB_HALLS=(\{.*?\})<\/script>/)[1]);
const sitemap = read('bingo-site/findbingo/sitemap.xml');
const lastmod = Object.fromEntries([...sitemap.matchAll(/<loc>([^<]+)<\/loc>(?:<lastmod>([^<]+)<\/lastmod>)?/g)].map(m => [m[1], m[2]]));
const ohioAsOf = lastmod[SITE + 'ohio/'];
assert(ohioAsOf, 'the Ohio finder has a lastmod');

// Every national listing has a page, in both copies of the site, and every page address is unique and readable.
const paths = new Set();
for (const v of data.venues) {
  assert(/^[a-z-]+\/[a-z0-9-]+\/[a-z0-9-]+\/$/.test(v.page), 'readable address: ' + v.page);
  assert(!paths.has(v.page), 'one page per place: ' + v.page);
  paths.add(v.page);
  for (const copy of ['findbingo-site/', 'bingo-site/findbingo/'])
    assert(fs.existsSync(path.join(root, copy, v.page, 'index.html')), copy + v.page);
}
// Every Ohio record with bingo days that a town page could list has its page inside the Ohio finder's folder only.
assert(Object.keys(ohioHalls).length > 100, 'Ohio places have pages');
for (const p of Object.values(ohioHalls)) {
  assert(/^[a-z0-9-]+\/[a-z0-9-]+\/$/.test(p) && !paths.has('ohio/' + p), 'Ohio address: ' + p);
  paths.add('ohio/' + p);
  assert(fs.existsSync(path.join(root, 'bingo-site/findbingo/ohio', p, 'index.html')), 'ohio/' + p);
}
assert(!fs.existsSync(path.join(root, 'findbingo-site/ohio')), 'Ohio pages are only in the findbingo.org copy');

// The sitemap lists every hall page once, dated by its own listing's check; no hall page is missing from it.
const listed = Object.keys(lastmod).filter(u => /^https:\/\/www\.findbingo\.org\/[a-z-]+\/[a-z0-9-]+\/[a-z0-9-]+\/$/.test(u) && !u.includes('/magic/'));
assert.deepEqual(new Set(listed.map(u => u.slice(SITE.length))), paths, 'the sitemap lists exactly the hall pages');
for (const v of data.venues) assert.equal(lastmod[SITE + v.page], v.reviewed_on, 'lastmod is the listing\'s check date: ' + v.page);

// Each page: who, where, how to get there, the games, the source and the date checked; markup only for what the list says.
let marked = 0, unmarked = 0, pages = 0;
const byId = Object.fromEntries(data.venues.map(v => [v.id, v]));
function checkPage(rel, v, asOf) {
  const text = read(rel), url = SITE + rel.replace(/^(findbingo-site|bingo-site\/findbingo)\//, '').replace(/index\.html$/, '');
  pages++;
  assert(text.length < 90000, rel + ': light for phones (' + text.length + ' bytes)');
  assert(text.includes(`<link rel="canonical" href="${url}">`), rel + ': canonical');
  const title = unescape(text.match(/<title>([^<]*)<\/title>/)[1]), desc = unescape(text.match(/<meta name="description" content="([^"]*)">/)[1]);
  assert(title.length <= 70 && desc.length <= 165, rel + ': title and description lengths');
  assert(/gc\.zgo\.at|goatcounter|vhgAnalyticsLoaded/.test(text), rel + ': visit counter');
  assert(text.includes('prefers-color-scheme:dark'), rel + ': dark mode');
  assert.equal((text.match(/<article class="hall"/g) || []).length, 1, rel + ': one place');
  const name = unescape(text.match(/<h1>([^<]*)<\/h1>/)[1]);
  if (v) {
    assert.equal(name, v.name, rel + ': the heading is the place');
    assert(text.includes(`id="${v.id}"`), rel + ': the card keeps the listing id');
    if (v.phone) assert(text.includes(`href="tel:${v.phone.replace(/\D/g, '')}"`), rel + ': the published phone');
    const src = v.source_url || (data.states.find(s => s.code === v.state) || {}).list_url;
    if (src) assert(text.includes(`href="${src.replace(/&/g, '&amp;')}"`), rel + ': links its source');
  }
  assert(/<p>Checked [A-Z][a-z]+ \d{1,2}, \d{4}\.<\/p>/.test(text), rel + ': the date checked');
  assert(/href="https:\/\/www\.google\.com\/maps\/dir\/\?api=1&amp;destination=[^"]+"[^>]*>.*Directions ↗<\/a>/.test(text), rel + ': a Directions button');
  assert(/href="https:\/\/www\.google\.com\/maps\/search\/\?api=1&amp;query=[^"]+"[^>]*>See it on a map ↗/.test(text), rel + ': a map link');
  // Links back up: Find Bingo, the state (or the Ohio finder), and the town page where the town has one.
  const up = rel.split('/').length - (rel.startsWith('bingo-site') ? 3 : 2);
  for (const m of text.matchAll(/<a (?:class="[^"]*" )?href="(\.\.\/[^"#?]*)"/g)) {
    const target = path.normalize(path.join(path.dirname(path.join(root, rel)), m[1]));
    assert(fs.existsSync(target.endsWith('/') || !path.extname(target) ? path.join(target, 'index.html') : target), rel + ': link works: ' + m[1]);
  }
  assert(up >= 3);
  // Event markup: Google's rules, from the list only.
  const ld = text.match(/<script type="application\/ld\+json" id="games-ld">(.*?)<\/script>/s);
  const crumbs = JSON.parse(text.match(/<script type="application\/ld\+json">(\{"@context": "https:\/\/schema\.org", "@type": "BreadcrumbList".*?)<\/script>/s)[1]);
  assert.equal(crumbs.itemListElement.at(-1).item, url, rel + ': breadcrumb ends at the page');
  const shown = [...text.matchAll(/<li data-wd="(\d)" data-s="(\d\d:\d\d)" data-f="([\d:]*)" data-o="[^"]*"><time datetime="(\d{4}-\d\d-\d\d)T(\d\d:\d\d)">/g)];
  if (!ld) {
    unmarked++;
    assert(!shown.length, rel + ': no game dates without markup');
    if (v) assert(v.schedule_note || v.sessions.every(x => x.label || !x.start) || /member|join|register/i.test(v.audience || ''), rel + ': unmarked only when the list gives no weekly start time');
    return;
  }
  const events = JSON.parse(ld[1]);
  assert(events.length && events.length === shown.length, rel + ': one Event for each game date shown');
  if (v) assert(!v.schedule_note, rel + ': no markup for listings that skip weeks');
  for (const [i, e] of events.entries()) {
    marked++;
    assert.equal(e['@type'], 'Event');
    assert.equal(e.url, url, rel + ': each event\'s address is this page');
    assert(/^\d{4}-\d\d-\d\dT\d\d:\d\d$/.test(e.startDate), rel + ': startDate in ISO 8601, local time');
    const [d, t] = e.startDate.split('T');
    assert(d >= asOf && d < addDays(asOf, EVENT_DAYS), rel + ': dates within the two weeks after the lists\' date: ' + d);
    assert.equal(shown[i][4], d, rel + ': the shown date matches the markup');
    assert.equal(shown[i][5], t);
    assert(e.location['@type'] === 'Place' && e.location.name && e.location.address['@type'] === 'PostalAddress', rel + ': location');
    const a = e.location.address;
    assert(a.streetAddress && a.addressLocality && a.addressRegion && a.addressCountry === 'US', rel + ': full address');
    assert(e.organizer && e.organizer['@type'] === 'Organization' && e.organizer.name, rel + ': organizer');
    for (const k of ['offers', 'price', 'image', 'performer', 'eventSchedule']) assert(!(k in e), rel + ': no ' + k + ' (the lists give none)');
    if (v) {
      const s = v.sessions.find(x => x.day === dayOf(d) && x.start === t && x.organization === e.organizer.name);
      assert(s && !s.label, rel + ': each date is a weekly session the list gives: ' + e.startDate);
      assert.equal(a.addressRegion, v.state);
      if (s.end) assert(e.endDate && e.endDate.endsWith('T' + s.end), rel + ': end time from the list'); else assert(!e.endDate, rel + ': no invented end time');
    }
  }
}
for (const v of data.venues) checkPage('findbingo-site/' + v.page + 'index.html', v, data.generated_on);
for (const p of Object.values(ohioHalls)) checkPage('bingo-site/findbingo/ohio/' + p + 'index.html', null, ohioAsOf);
assert(marked > 500 && unmarked > 100, `weekly games are marked up and others are not (${marked} events, ${unmarked} pages without)`);
// The two copies of a national page are the same apart from AdSense, which only findbingo.org's copy carries.
const pick = data.venues[0].page;
assert.equal(read('bingo-site/findbingo/' + pick + 'index.html').replace(/<meta name="google-adsense-account".*?crossorigin="anonymous"><\/script>/, ''),
             read('findbingo-site/' + pick + 'index.html'), 'the guide copy matches');
assert(!read('findbingo-site/' + pick + 'index.html').includes('adsbygoogle'), 'no AdSense on the guide copy');

// The date script moves the dates (shown and marked up) to the visitor's own next two weeks; calendar and share buttons work.
const weekly = data.venues.find(v => !v.schedule_note && v.sessions.length > 1 && v.sessions.every(x => x.start && !x.label));
const dom = new JSDOM(read('findbingo-site/' + weekly.page + 'index.html'), {runScripts: 'dangerously', url: SITE + weekly.page});
const doc = dom.window.document;
const today = new Date(), iso = x => x.getFullYear() + '-' + String(x.getMonth() + 1).padStart(2, '0') + '-' + String(x.getDate()).padStart(2, '0');
const from = iso(today), to = iso(new Date(today.getFullYear(), today.getMonth(), today.getDate() + EVENT_DAYS));
const filled = JSON.parse(doc.getElementById('games-ld').textContent), items = [...doc.querySelectorAll('#next-dates li')];
assert(filled.length && filled.length === items.length, 'the script keeps one Event per shown date');
for (const [i, e] of filled.entries()) {
  const d = e.startDate.slice(0, 10);
  assert(d >= from && d < to, 'dates from today on: ' + d);
  assert.equal(items[i].querySelector('time').getAttribute('datetime'), e.startDate);
  assert(items[i].querySelector('time').textContent.startsWith(NAMES[dayOf(d)] + ', '), 'the shown day matches');
  assert(weekly.sessions.some(x => x.day === dayOf(d) && x.start === e.startDate.slice(11)), 'a listed weekly session');
}
const article = doc.querySelector('article.hall');
assert(article.querySelector('[data-act="share"]'), 'Share this game');
assert(article.querySelector('[data-act="ics"]') && article.querySelector('[data-act="google"]').href.includes('calendar.google.com'), 'Add to calendar');
assert(decodeURIComponent(article.querySelector('[data-act="google"]').href).includes(SITE + weekly.page), 'the calendar entry links the hall page');

// Results cards link each listing's page: state, town and day pages (in the HTML), the national finder (data.json "page")
// and the Ohio finder (FB_HALLS, read by the card script).
const statePage = new JSDOM(read('findbingo-site/' + weekly.page.split('/')[0] + '/index.html')).window.document;
const link = statePage.querySelector(`article[id="${weekly.id}"] h3 a.hall-link`);
assert(link && link.getAttribute('href') === '../' + weekly.page, 'the state page card links the hall page');
const finder = read('findbingo-site/index.html');
assert(finder.includes("'<a class=\"hall-link\" href=\"'+esc(v.page)+'\">'"), 'the finder\'s cards link the hall page');
const ohioDom = new JSDOM(ohioFinder.replace(/<script[^>]*src=[^>]*><\/script>/g, ''), {runScripts: 'dangerously', url: SITE + 'ohio/'});
const [oid, opath] = Object.entries(ohioHalls)[0];
const ocard = ohioDom.window.document.createElement('article');
ocard.id = oid; ocard.innerHTML = '<h3>Name</h3><p class="address">1 Main St · X County</p><p class="small-links"></p>';
ohioDom.window.document.querySelector('main').appendChild(ocard);
ohioDom.window.fbCardActions();
assert.equal(ocard.querySelector('h3 a.hall-link').getAttribute('href'), opath, 'the Ohio finder card links its hall page');

console.log(`PASS findbingo hall pages: ${pages} pages (state/town/place), canonical, phone, source and check date, directions and map, `
  + 'links up and nearby, sitemap lastmod from each check, one Event per game date with startDate, Place and PostalAddress and no price, '
  + 'dates moved to the visitor\'s next two weeks, calendar and share, linked from every results card.');
