// The guide's "Type your ZIP code" box (assets/zip-finder.js, scripts/zip_finder.py, scripts/build_zip_counties.py).
const assert = require('assert'), fs = require('fs'), path = require('path'), vm = require('vm');
const root = path.resolve(__dirname, '..');
const read = f => fs.readFileSync(path.join(root, f), 'utf8');

// Every guide page carries exactly one box; the home page's sits in "Where do you need help?" above the map.
const registry = JSON.parse(read('states/registry.json'));
for (const s of registry) {
  const html = read(s.page);
  assert.equal((html.match(/id="zip-start"/g) || []).length, 1, s.page);
  assert(/<script src="assets\/zip-finder\.js\?v=[0-9a-f]{10}" defer><\/script>/.test(html), s.page + ' loads the ZIP script');
  assert(html.includes('<label for="zip-q">ZIP code</label>') && html.includes('aria-describedby="zip-status"') && html.includes('role="status"'), s.page + ' label and status');
}
const home = read('index.html');
assert(home.indexOf('id="zip-start"') > home.indexOf('id="place-title"') && home.indexOf('id="zip-start"') < home.indexOf('class="usmap"'), 'home: ZIP box before the map');
assert(read('mi.html').indexOf('<section id="county-start" aria-labelledby="county-title"><form id="zip-start"') > 0, 'state page: ZIP box heads the county section');

// The ZIP tables: every county named is one the state's page lists, so ?county= opens it.
const counties = {};
for (const s of registry) counties[s.code] = new Set(JSON.parse(read(s.offices)).flatMap(c => [c.county, ...(c.county_aliases || [])]));
let zips = 0;
for (let d = 0; d < 10; d++) {
  const t = JSON.parse(read(`data/public/zip-county/z${d}.json`));
  assert(t.source.startsWith('https://www2.census.gov/') && t.asof);
  for (const [st, county] of t.c) { assert(counties[st], st); if (county) assert(counties[st].has(county), st + ' ' + county); }
  for (const z of Object.keys(t.z)) { assert(/^\d{5}$/.test(z) && z[0] === String(d)); zips++; }
}
assert(zips > 33000, 'nearly every ZIP code');

// The script, run against a small stand-in page.
function run(state, zip, search = '') {
  const el = id => nodes[id];
  const listeners = {};
  const options = [{value: '', textContent: 'Choose a county…'}, {value: 'Morrow', textContent: 'Morrow County'}, {value: 'Wayne', textContent: 'Wayne County'}];
  const nodes = {
    'zip-start': {addEventListener: (t, f) => (listeners['form-' + t] = f), requestSubmit() { listeners['form-submit']({preventDefault() {}}); }},
    'zip-q': {value: zip, addEventListener: (t, f) => (listeners['box-' + t] = f), focus() {}},
    'zip-status': {textContent: '', classList: {toggle(c, on) { nodes['zip-status'].bad = on; }}},
    county: {value: '', options, dispatchEvent(e) { nodes.county.changed = e.type; }},
    'county-start': {scrollIntoView() { nodes['county-start'].scrolled = true; }}
  };
  const location = {href: 'https://guide.vethomeguard.org/', search};
  const ctx = {
    document: {getElementById: el, dispatchEvent(e) { ctx.counted.push(e.detail.path); }},
    location, URLSearchParams, Event: class { constructor(t) { this.type = t; } }, CustomEvent: class { constructor(t, o) { this.detail = o.detail; } },
    fetch: url => Promise.resolve({ok: true, json: () => JSON.parse(read(url))}),
    STATE: state, STATE_PAGES: {OH: '', MI: 'mi.html', UT: 'ut.html', CT: 'ct.html'}, counted: []
  };
  vm.createContext(ctx);
  vm.runInContext(read('assets/zip-finder.js').replace("typeof STATE !== 'undefined' ? STATE : ''", 'STATE'), ctx);
  if (!search) listeners['form-submit']({preventDefault() {}});
  return new Promise(r => setTimeout(() => r({nodes, location, ctx}), 20));
}
(async () => {
  let r = await run('OH', '43334');
  assert.equal(r.nodes.county.value, 'Morrow');
  assert.equal(r.nodes.county.changed, 'change');
  assert(r.nodes['zip-status'].textContent.includes('Morrow County') && r.nodes['county-start'].scrolled);
  assert.deepEqual(r.ctx.counted, ['guide-zip/county/oh'], 'only the state and the outcome are counted');
  r = await run('OH', '48201');
  assert.equal(r.location.href, 'mi.html?county=Wayne#county-start', 'another state opens its page on the county');
  r = await run('MI', '43334');
  assert.equal(r.location.href, './?county=Morrow#county-start', 'Ohio is the home page');
  r = await run('OH', '4333');
  assert(r.nodes['zip-status'].textContent.includes('five numbers') && r.nodes['zip-status'].bad);
  r = await run('OH', '00000');
  assert(r.nodes['zip-status'].textContent.includes('could not find') && r.nodes['zip-status'].bad);
  r = await run('OH', '', '?zip=84101');
  await new Promise(res => setTimeout(res, 20));
  assert.equal(r.location.href, 'ut.html?county=Salt%20Lake#county-start', 'a shared ?zip= link looks itself up');
  console.log('PASS: ZIP box on every guide page, Census ZIP tables match each state page, same-state county, other-state page, shared links, bad ZIP and counting.');
})().catch(e => { console.error(e); process.exit(1); });
