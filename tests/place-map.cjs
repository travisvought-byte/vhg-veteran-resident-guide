// The map beside the lists (assets/map/place-map.js), run in jsdom with a small stand-in for Leaflet:
// pins come only from cards with a known ZIP code point, Find Bingo's group dots show how many places they hold, every pin's box offers
// Call, Directions and the full listing, the list gets "Show on the map" buttons, hiding the map is remembered and stops
// loading it, and "Use my location" picks the nearest ZIP code on the device.
const assert = require('assert'), fs = require('fs'), path = require('path');
const {JSDOM} = require('jsdom');
const root = path.resolve(__dirname, '..');
const read = f => fs.readFileSync(path.join(root, f), 'utf8');

function fakeLeaflet(w, log) {
  class MarkerCluster {}
  const layer = () => { const items = []; return {items, clearLayers() { items.length = 0 }, addLayer(m) { items.push(m); return this }, addTo(map) { map.layers.push(this); return this }} };
  w.L = {
    Browser: {mobile: false},
    MarkerCluster,
    map(el, opts) {
      const handlers = {};
      const map = {el, opts, layers: [], views: [], fits: [],
        on(names, fn) { names.split(' ').forEach(n => (handlers[n] = handlers[n] || []).push(fn)); return map },
        fire(n, e) { (handlers[n] || []).forEach(fn => fn(e || {})) },
        setView(at, z) { map.views.push([at, z]); return map }, fitBounds(b, o) { map.fits.push([b, o]); return map },
        addLayer(l) { map.layers.push(l); return map }, invalidateSize() {}, closePopup() { map.closed = true },
        view: {box: null, center: {lat: 39.5, lng: -96}},
        getBounds() { const b = map.view.box; return {contains: ll => !b || (ll.lat >= b[0] && ll.lat <= b[2] && ll.lng >= b[1] && ll.lng <= b[3])} },
        getCenter() { return map.view.center },
        scrollWheelZoom: {on: false, enabled() { return this.on }, enable() { this.on = true }},
        dragging: {on: !opts.dragging === false, enabled() { return this.on }, enable() { this.on = true }}};
      map.dragging.on = opts.dragging;
      log.maps.push(map);
      return map;
    },
    tileLayer(url, opts) { log.tiles.push(url); return {addTo() { return this }} },
    divIcon: o => o,
    layerGroup: layer,
    markerClusterGroup(opts) { const g = layer(); g.opts = opts; g.addLayers = list => list.forEach(m => g.items.push(m)); g.zoomToShowLayer = (m, cb) => cb(); log.clusters.push(g); return g },
    marker(at, opts) {
      const m = {at, options: opts, _icon: w.document.createElement('div'),
        bindPopup(fn) { m.popup = fn; return m }, bindTooltip(t) { m.tooltip = t; return m }, addTo(l) { l.addLayer(m); return m },
        openPopup() { m.opened = m.popup(); return m }, getLatLng() { return {lat: at[0], lng: at[1]} }};
      m._icon.tabIndex = 0;
      return m;
    },
    latLngBounds: pts => ({pts, pad() { return this }}),
  };
  w.L.markerClusterGroup.bind(w.L);
}

const opened = [];
function run(file, url, {storage = {}, before} = {}) {
  const log = {maps: [], tiles: [], clusters: []};
  const dom = new JSDOM(read(file), {url, runScripts: 'dangerously', pretendToBeVisual: true, beforeParse(w) {
    fakeLeaflet(w, log);
    for (const [k, v] of Object.entries(storage)) w.localStorage.setItem(k, v);
    w.HTMLElement.prototype.scrollIntoView = () => {};
    w.print = () => {};
    if (before) before(w);
  }});
  opened.push(dom);
  return {dom, w: dom.window, d: dom.window.document, log};
}
const settle = () => new Promise(r => setTimeout(r, 120));

(async () => {
  // Find Bingo's Michigan page: plain HTML cards, each pinned at its street address (Census geocoder) or, unmatched, at
  // the middle of its ZIP code, and the pin's box says which.
  let p = run('findbingo-site/michigan/index.html', 'https://www.findbingo.org/michigan/');
  await settle();
  const box = p.d.getElementById('map-box');
  const pinned = [...p.d.querySelectorAll('#listings article[data-pm-lat]')];
  assert(!box.hidden, 'the map shows once its files are loaded');
  assert.equal(p.log.maps.length, 1);
  assert.deepEqual(p.log.tiles, ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'], 'map pictures from OpenStreetMap only');
  const cluster = p.log.clusters[0];
  assert.equal(cluster.items.length, pinned.length, 'one pin for each card with a ZIP code point');
  assert.deepEqual(cluster.items.map(m => m.at), pinned.map(a => [Number(a.dataset.pmLat), Number(a.dataset.pmLon)]));
  assert.equal(cluster.opts.iconCreateFunction, undefined, 'Find Bingo groups show how many places they hold (owner direction, November 23, 2026)');
  assert.equal(p.d.querySelectorAll('#listings .pm-show').length, pinned.length, 'each pinned card has a Show on the map button');
  // The pin's box: the name, the ZIP code note, Call or a phone lookup, Directions and the full listing.
  const first = pinned[0], pop = cluster.items[0].popup();
  assert.equal(pop.querySelector('strong').textContent, first.querySelector('h3').textContent.trim());
  pinned.forEach((a, i) => { const note = /middle of the ZIP code/.test(cluster.items[i].popup().textContent); assert.equal(note, a.dataset.pmAt === 'zip', a.id + ': a ZIP code pin says so, a street pin does not'); });
  assert.match(pop.textContent, /Directions/);
  assert.equal([...pop.querySelectorAll('a')].find(a => /Directions/.test(a.textContent)).href,
    [...first.querySelectorAll('a')].find(a => /Directions/.test(a.textContent)).href, 'Directions go to the listed address');
  if (first.querySelector('a[href^="tel:"]')) assert.equal(pop.querySelector('a.pm-call').getAttribute('href'), first.querySelector('a[href^="tel:"]').getAttribute('href'));
  assert(!/\b\d+ (halls|games|places|locations|counties)\b/i.test(pop.textContent), 'no counts in a pin box');
  // Show on the map opens that card's pin; See the full listing goes back to the card.
  p.d.querySelector('#listings .pm-show').click();
  assert(cluster.items[0].opened, 'Show on the map opens the pin');
  cluster.items[0].opened.querySelector('button').click();
  assert.equal(p.d.activeElement, first.querySelector('h3'), 'See the full listing moves to the card');
  // Every pin and group has a name for screen readers.
  const map = p.log.maps[0];
  map.fire('layeradd', {layer: cluster.items[0]});
  assert.equal(cluster.items[0]._icon.getAttribute('aria-label'), first.querySelector('h3').textContent.trim());
  const group = Object.assign(new p.w.L.MarkerCluster(), {_icon: p.d.createElement('div')});
  map.fire('layeradd', {layer: group});
  assert(/zoom in/.test(group._icon.getAttribute('aria-label')) && !/\d/.test(group._icon.getAttribute('aria-label')));
  // A group that shows its number says the same number first, so its name matches what is drawn (WCAG 2.5.3).
  const counted = Object.assign(new p.w.L.MarkerCluster(), {_icon: p.d.createElement('div'), getChildCount: () => 7});
  map.fire('layeradd', {layer: counted});
  assert.equal(counted._icon.getAttribute('aria-label'), '7 places close together. Press to zoom in.');
  // The page does not scroll-zoom or drag-trap until the map is used.
  assert.equal(map.opts.scrollWheelZoom, false);
  map.fire('click');
  assert(map.scrollWheelZoom.enabled());
  // Hiding the map is remembered, and a later visit loads no map at all.
  p.d.querySelector('#map-box .pm-toggle').click();
  assert(p.d.getElementById('map-area').hidden && p.d.querySelector('#map-box .pm-toggle').getAttribute('aria-expanded') === 'false');
  assert([...p.d.querySelectorAll('.pm-show')].every(b => b.hidden), 'Show on the map buttons go with the map');
  assert.equal(p.w.localStorage.getItem('pm-hidden:/michigan/'), '1');
  p = run('findbingo-site/michigan/index.html', 'https://www.findbingo.org/michigan/', {storage: {'pm-hidden:/michigan/': '1'}});
  await settle();
  assert(!p.d.getElementById('map-box').hidden && p.d.getElementById('map-area').hidden && p.log.maps.length === 0, 'a hidden map is not loaded');
  p.d.querySelector('#map-box .pm-toggle').click();
  await settle();
  assert.equal(p.log.maps.length, 1, 'Show the map loads it');

  // A page without places keeps the box hidden (Find Bingo's home page before a search).
  p = run('findbingo-site/index.html', 'https://www.findbingo.org/', {before(w) { w.fetch = () => new Promise(() => {}) }});
  await settle();
  assert(p.d.getElementById('map-box').hidden && p.log.maps.length === 0, 'no map until there are places');

  // Facilities: the map follows the list as it changes; groups show numbers here; the searched ZIP code is marked.
  p = run('facilities.html', 'https://guide.vethomeguard.org/facilities.html?zip=43334&radius=25');
  await settle();
  let cards = [...p.d.querySelectorAll('#listings article[data-pm-zip]')];
  const zips = p.w.eval('ZIPS');
  assert(cards.length && cards.length === p.d.querySelectorAll('#listings article').length);
  assert.deepEqual(p.log.clusters[0].items.map(m => m.at), cards.map(a => zips[a.dataset.pmZip]), 'facilities pinned at their ZIP codes');
  assert.equal(p.log.clusters[0].opts.iconCreateFunction, undefined, 'the guide shows group counts, like Nina’s Map');
  const you = p.log.maps[0].layers.find(l => l.items && l.items.some(m => m.tooltip));
  assert(you && /43334/.test(you.items[0].tooltip), 'the searched ZIP code is marked');
  p.d.getElementById('fac-county').value = 'Knox';
  p.d.getElementById('fac-county').dispatchEvent(new p.w.Event('change'));
  await settle();
  cards = [...p.d.querySelectorAll('#listings article[data-pm-zip]')];
  assert.equal(p.log.clusters[0].items.length, cards.length, 'the map follows a new list');

  // Use my location: the nearest ZIP code is found on the device and searched like a typed one.
  p = run('facilities.html', 'https://guide.vethomeguard.org/facilities.html', {before(w) {
    Object.defineProperty(w.navigator, 'geolocation', {value: {getCurrentPosition(ok) { ok({coords: {latitude: 40.552, longitude: -82.83}}) }}});
  }});
  await settle();
  const locate = p.d.querySelector('[data-pm-locate]');
  assert(!locate.hidden);
  locate.click();
  await settle();
  const expected = p.w.PlaceMap.nearestZip(p.w.eval('ZIPS'), [40.552, -82.83]).zip;
  assert.equal(p.d.getElementById('fac-zip').value, expected);
  assert.equal(new URL(p.w.location.href).searchParams.get('zip'), expected, 'the page searched that ZIP code');
  // Without location support the button stays hidden.
  p = run('facilities.html', 'https://guide.vethomeguard.org/facilities.html', {before(w) { Object.defineProperty(w.navigator, 'geolocation', {value: undefined}) }});
  await settle();
  assert(p.d.querySelector('[data-pm-locate]').hidden);

  // The Ohio finder: bingo and senior centers pinned at their street addresses (Census geocoder), never at ZIP-code centers.
  p = run('bingo.html', 'https://example.org/bingo.html?zip=43334&radius=25');
  await settle();
  const geo = JSON.parse(read('data/public/ohio-bingo-geocodes.json')).points;
  cards = [...p.d.querySelectorAll('#listings article[data-pm-lat]')];
  assert(cards.length, 'Ohio cards near 43334 are pinned');
  assert(!p.d.querySelector('#listings article[data-pm-zip]'), 'no Ohio card is pinned at a ZIP-code center');
  const atStreet = new Set(Object.values(geo).map(g => g.lat + ',' + g.lon));
  for (const a of cards) assert(atStreet.has(a.dataset.pmLat + ',' + a.dataset.pmLon), a.id + ' pinned at a geocoded street address');
  assert.deepEqual(p.log.clusters[0].items.map(m => m.at.join(',')), cards.map(a => a.dataset.pmLat + ',' + a.dataset.pmLon));
  assert.equal(p.log.clusters[0].opts.iconCreateFunction, undefined, 'group dots on the Ohio finder show how many places they hold');
  assert(cards.every(a => ['game', 'center', 'nodays'].includes(a.dataset.pmKind)));
  // The Ohio finder on findbingo.org: map files from findbingo.org/assets/map/, Find Bingo's privacy page, numbered group dots.
  const ohio = new JSDOM(read('bingo-site/findbingo/ohio/index.html')).window.document.getElementById('map-box');
  assert.equal(ohio.dataset.pmBase, '../assets/map/');
  assert.equal(ohio.dataset.pmNumbers, undefined);
  assert(ohio.querySelector('a[href="../privacy/"]'));
  // "Search this area" (December 19, 2026): a button once the visitor moves the map, never after the page's own moves.
  p = run('findbingo-site/michigan/index.html', 'https://www.findbingo.org/michigan/');
  await settle();
  let amap = p.log.maps[0], row = p.d.querySelector('.pm-area-row');
  assert(row && row.hidden, 'no button until the map is moved');
  amap.fire('moveend');
  assert(row.hidden, 'a move the page made (fitting the pins) shows no button');
  amap.el.dispatchEvent(new p.w.Event('pointerdown'));
  amap.fire('moveend');
  assert(!row.hidden && /List only the places in this map area/.test(row.textContent), 'state pages list the places in view');
  const mi = [...p.d.querySelectorAll('#listings article[data-pm-lat]')], keep = mi[0];
  const [la, lo] = [Number(keep.dataset.pmLat), Number(keep.dataset.pmLon)];
  amap.view.box = [la - 0.01, lo - 0.01, la + 0.01, lo + 0.01];
  row.querySelector('button').click();
  assert(!keep.classList.contains('pm-off') && mi.some(a => a.classList.contains('pm-off')), 'cards outside the view step aside');
  assert(!keep.closest('section').classList.contains('pm-off') && [...p.d.querySelectorAll('#listings > section')].some(x => x.classList.contains('pm-off')), 'empty counties step aside too');
  assert.equal(p.log.clusters[0].items.length, mi.length, 'every pin stays on the map');
  row.querySelector('button').click();
  assert(!p.d.querySelector('.pm-off') && row.hidden, 'the whole list comes back');
  // The Ohio finder: "Search this area" searches the ZIP code nearest the middle of the map.
  p = run('bingo.html', 'https://example.org/bingo.html');
  await settle();
  amap = p.log.maps[0]; row = p.d.querySelector('.pm-area-row');
  amap.view.center = {lat: 39.9612, lng: -82.9988};
  amap.el.dispatchEvent(new p.w.Event('wheel'));
  amap.fire('moveend');
  assert(!row.hidden && /Search this area/.test(row.textContent));
  row.querySelector('button').click();
  await settle();
  const near = p.w.PlaceMap.nearestZip(p.w.eval('ZIP_CENTROIDS'), [39.9612, -82.9988]).zip;
  assert.equal(p.d.getElementById('bingo-zip').value, near);
  assert.equal(new URL(p.w.location.href).searchParams.get('zip'), near, 'the finder searched that ZIP code');
  // Close every page this test opened: a page that keeps a clock (Find Bingo's next-game line) would keep Node running.
  for (const dom of opened) dom.window.close();
  console.log('PASS place map: pins only at known points (Ohio bingo at street addresses), numbered group dots on Find Bingo, pin boxes with call, directions and the listing, list buttons, keyboard names, remembered hiding, the map following the list, and Use my location.');
})().catch(e => { console.error(e); process.exit(1); });
