// Find Bingo Live (findbingo.org/play/, owner direction November 29, 2026): one free game of bingo every 15 minutes
// that everyone on the page plays together. The bingo-hall server (ohio-cannabis-directory, tools/bingo-hall) deals the
// cards before each game, hands out the ball seed at the start and checks every bingo. This page works out the balls
// from the seed and calls one every 7 seconds on the shared clock. No accounts, no money, no prizes.
// Kept on this device: a random device id, your settings and this game's cards. Sent: the device id (the server keeps
// only a daily hash of it, for "players today"), your cards' numbers when you call bingo, and the set phrases you pick.
(function () {
'use strict';
const $ = id => document.getElementById(id);
const root = $('live');
if (!root) return;
const HALL = root.dataset.hall, WSURL = HALL.replace(/^http/, 'ws') + '/api/hall';
const FACTS = JSON.parse($('live-facts').textContent);
const NAMES = {1: "Kelly's eye", 2: 'One little duck', 3: 'Cup of tea', 4: 'Knock at the door', 5: 'Man alive', 6: 'Half a dozen', 7: 'Lucky seven', 8: 'Garden gate', 9: "Doctor's orders", 11: 'Legs eleven', 12: 'One dozen', 13: 'Unlucky for some', 14: "Valentine's Day", 15: 'Young and keen', 16: 'Sweet sixteen', 18: 'Coming of age', 19: 'Goodbye teens', 20: 'One score', 21: 'Key of the door', 22: 'Two little ducks', 24: 'Two dozen', 25: 'Duck and dive', 31: 'Get up and run', 32: 'Buckle my shoe', 33: 'All the threes', 39: 'Thirty-nine steps', 44: 'All the fours', 45: 'Halfway there', 50: 'Half a century', 52: 'Deck of cards', 55: 'Snakes alive', 60: 'Five dozen', 66: 'Clickety-click', 71: 'Bang on the drum', 72: 'Six dozen', 75: 'Last one in the cage'};
// The hello wall's set phrases, in the server's order (core.js PHRASES). No typing, so nobody can pass on contact details.
const PHRASES = ['Hello!', 'Good luck, everyone!', 'Congratulations!', 'So close!', 'Thanks for the game!', 'Good morning!', 'Good evening!', 'Eyes down!'];
const STATES = {AL: 'Alabama', AK: 'Alaska', AZ: 'Arizona', AR: 'Arkansas', CA: 'California', CO: 'Colorado', CT: 'Connecticut', DE: 'Delaware', DC: 'Washington, D.C.', FL: 'Florida', GA: 'Georgia', HI: 'Hawaii', ID: 'Idaho', IL: 'Illinois', IN: 'Indiana', IA: 'Iowa', KS: 'Kansas', KY: 'Kentucky', LA: 'Louisiana', ME: 'Maine', MD: 'Maryland', MA: 'Massachusetts', MI: 'Michigan', MN: 'Minnesota', MS: 'Mississippi', MO: 'Missouri', MT: 'Montana', NE: 'Nebraska', NV: 'Nevada', NH: 'New Hampshire', NJ: 'New Jersey', NM: 'New Mexico', NY: 'New York', NC: 'North Carolina', ND: 'North Dakota', OH: 'Ohio', OK: 'Oklahoma', OR: 'Oregon', PA: 'Pennsylvania', RI: 'Rhode Island', SC: 'South Carolina', SD: 'South Dakota', TN: 'Tennessee', TX: 'Texas', UT: 'Utah', VT: 'Vermont', VA: 'Virginia', WA: 'Washington', WV: 'West Virginia', WI: 'Wisconsin', WY: 'Wyoming', PR: 'Puerto Rico', VI: 'the U.S. Virgin Islands', GU: 'Guam', AS: 'American Samoa', MP: 'the Northern Mariana Islands'};
const WORDS = {
  line: 'A full row, column or diagonal. The free space counts.',
  stamp: 'A block of four squares in any corner.',
  corners: 'Just the four corner squares.',
  two: 'Any two full rows, columns or diagonals.'
};
const PICTURE = {line: [0, 1, 2, 3, 4], stamp: [0, 1, 5, 6], corners: [0, 4, 20, 24], two: [0, 1, 2, 3, 4, 2, 7, 12, 17, 22]};

/* ---------- small helpers ---------- */
const store = {
  get(k, d) { try { const v = localStorage.getItem('fb-live-' + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem('fb-live-' + k, JSON.stringify(v)); } catch (e) { /* private mode */ } }
};
const prefs = Object.assign({cards: 1, auto: true, forme: false, voice: false, names: true, announce: true, size: 0, contrast: false}, store.get('prefs', {}));
let dev = store.get('dev', '');
if (!/^[a-f0-9]{16}$/.test(dev)) { dev = Array.from(crypto.getRandomValues(new Uint8Array(8)), b => b.toString(16).padStart(2, '0')).join(''); store.set('dev', dev); }
const say = n => B.letter(n) + ' ' + n, label = n => B.letter(n) + '-' + n;
const clock = t => new Date(t).toLocaleTimeString([], {hour: 'numeric', minute: '2-digit'});
const mmss = ms => { const s = Math.max(0, Math.ceil(ms / 1000)); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
let regions = null;
function placeName(st) {
  if (!st) return 'somewhere';
  if (st[0] === '@') {
    try { regions = regions || new Intl.DisplayNames(['en'], {type: 'region'}); return regions.of(st.slice(1)); } catch (e) { return 'outside the U.S.'; }
  }
  return STATES[st] || st;
}
const list = a => a.length < 2 ? String(a[0] || '') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1];
function count(path, title) {
  try { if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({path: 'live/' + path, title: title, event: true}); } catch (e) { /* counting is optional */ }
}
const quiet = () => window.matchMedia && window.matchMedia('(prefers-reduced-motion:reduce)').matches;
async function sha256(s) {
  if (!window.crypto || !crypto.subtle) return '';
  const d = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s));
  return Array.from(new Uint8Array(d), b => b.toString(16).padStart(2, '0')).join('');
}

/* ---------- what we know ---------- */
let offset = 0, info = null, room = null, ws = null, wsUp = false, wsTries = 0, httpOnly = false, everConnected = false;
const seeds = {}, seals = {}, results = {}, checked = {};
let deck = store.get('deck', {});          // game number -> the cards dealt for it: [{s, sig}]
let marks = {};                            // 'game:serial' -> daubed squares, when you daub yourself
const claimed = {}, cache = {};            // 'game:serial' -> claim state; game -> {order, pattern, done}
let shown = {g: -1, k: -1}, playing = {g: -1, n: 0}, sheetKey = '', lastAsk = 0, dealing = 0, joined = false, wakeLock = null;
const now = () => Date.now() + offset;

function game(g) {
  if (!cache[g] && seeds[g]) cache[g] = {order: B.order(seeds[g]), pattern: B.patternOf(g), done: {}};
  return cache[g];
}
function doneAt(g, s) {
  const c = game(g);
  if (!c) return 99;
  if (!(s in c.done)) c.done[s] = B.completes(B.card(s), c.order, c.pattern);
  return c.done[s];
}

/* ---------- talking to the hall ---------- */
function connect() {
  if (httpOnly || !('WebSocket' in window)) { httpOnly = true; return poll(true); }
  try { ws = new WebSocket(WSURL + '?d=' + dev); } catch (e) { return fallBack(); }
  const sock = ws;
  sock.onopen = () => { wsUp = true; wsTries = 0; everConnected = true; resting(false); };
  sock.onmessage = e => { try { hear(JSON.parse(e.data)); } catch (err) { /* not for us */ } };
  sock.onclose = () => {
    if (sock !== ws) return;
    wsUp = false; ws = null; wsTries++;
    if (wsTries >= 3 && !everConnected) return fallBack();
    setTimeout(connect, Math.min(60000, 2000 * Math.pow(2, Math.min(wsTries, 5))));
  };
}
function fallBack() { httpOnly = true; poll(true); }
function send(m) { if (wsUp && ws) { ws.send(JSON.stringify(m)); return true; } return false; }
async function http(path, body) {
  const r = await fetch(HALL + path, body ? {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify(body)} : {cache: 'no-store'});
  if (!r.ok) throw new Error('hall ' + r.status);
  return r.json();
}
async function poll(first) {
  try { const t0 = Date.now(), m = await http('/api/game'); offset = m.now - (t0 + Date.now()) / 2; hear(m); resting(false); everConnected = true; }
  catch (e) { if (first || !everConnected) resting(true); }
}
// Ask for the game: over the WebSocket when it's open, or over plain web requests when it isn't.
function ask(soon) {
  const t = Date.now();
  if (t - lastAsk < (soon ? 1200 : httpOnly ? 20000 : 15000)) return;
  lastAsk = t;
  if (!send({t: 'game'}) && (httpOnly || !wsUp)) poll(false);
}
function deal(g) {
  if (deck[g] || Date.now() - dealing < 5000) return;
  dealing = Date.now();
  if (!send({t: 'deal', g, k: B.MAX_CARDS}) && httpOnly) http('/api/deal', {g, k: B.MAX_CARDS}).then(hear).catch(() => {});
}
function hear(m) {
  if (!m || typeof m !== 'object') return;
  if (m.t === 'hi' || m.t === 'game') {
    if (m.t === 'hi') offset = m.now - Date.now();
    info = m;
    seeds[m.game.n] = m.game.seed;
    seals[m.next.n] = m.next.seal;
    results[m.game.n] = {w: m.game.w, wins: m.game.wins || [], closes: m.game.closes};
    if (typeof m.online === 'number') room = m;
    seal(m.game.n);
    showWinners(m.winners || []);
    paintRoom();
  } else if (m.t === 'room') { room = m; paintRoom(); }
  else if (m.t === 'cards') {
    dealing = 0;
    if (m.ok) {
      deck[m.g] = m.cards;
      for (const k of Object.keys(deck)) if (+k < m.g - 1) delete deck[k];
      store.set('deck', deck);
      tick();
    }
  } else if (m.t === 'claim') claimHeard(m);
  else if (m.t === 'bingo') bingoHeard(m);
  else if (m.t === 'hello') helloHeard(m);
}
// The seal: before each game the hall shows a fingerprint (SHA-256) of its seed; at the start we check the seed matches it.
async function seal(g) {
  if (checked[g] || !seeds[g] || !seals[g]) return;
  checked[g] = 'checking';
  const ok = (await sha256(seeds[g])) === seals[g];
  checked[g] = ok ? 'ok' : 'bad';
  $('live-seal').textContent = ok
    ? 'The ' + clock(B.startOf(g)) + ' game’s balls matched the seal shown before it started. ✓'
    : 'The ' + clock(B.startOf(g)) + ' game’s balls did not match their seal. Please tell us.';
}

/* ---------- the room ---------- */
function paintRoom() {
  if (!room) return;
  let line;
  if (room.online >= 3) line = room.online + ' playing now';
  else if (room.today > 1) line = room.today + ' players today' + (room.states.length > 1 ? ' from ' + room.states.length + ' places' : '');
  else line = 'You’re one of the first players today. Say hello: the next player will see it.';
  $('live-room').textContent = line;
  const names = (room.states || []).map(placeName);
  $('live-where').textContent = names.length ? 'Playing today from ' + (names.length > 8 ? names.slice(0, 8).join(', ') + ' and ' + (names.length - 8) + ' more' : list(names)) + '.' : '';
}
function showWinners(rows) {
  const ul = $('live-winners');
  ul.textContent = '';
  if (!rows.length) { const li = document.createElement('li'); li.textContent = 'No winners yet today. It could be you.'; ul.appendChild(li); return; }
  for (const r of rows.slice(0, 8)) {
    const li = document.createElement('li');
    li.textContent = 'The ' + clock(B.startOf(r.g)) + ' game: a player in ' + placeName(r.st) + ', card ' + r.s + ', on ball ' + r.c + '.';
    ul.appendChild(li);
  }
}
function helloHeard(m) {
  const ul = $('live-wall'), li = document.createElement('li');
  li.innerHTML = '<strong></strong> <span></span>';
  li.firstChild.textContent = PHRASES[m.p] || '';
  li.lastChild.textContent = 'from ' + placeName(m.st);
  ul.insertBefore(li, ul.firstChild);
  while (ul.children.length > 6) ul.removeChild(ul.lastChild);
  const empty = $('live-wall-empty');
  if (empty) empty.remove();
}
let helloAt = 0;
function hello(p) {
  if (Date.now() - helloAt < 8000) { $('live-hello-note').textContent = 'One hello every few seconds, so the wall stays readable.'; return; }
  if (!send({t: 'hello', p})) { $('live-hello-note').textContent = 'Hellos need the live connection, which isn’t open right now.'; return; }
  helloAt = Date.now();
  $('live-hello-note').textContent = 'Sent: ' + PHRASES[p];
}

/* ---------- the clock: everything below follows from it ---------- */
function tick() {
  const t = now(), g = B.gameAt(t);
  if (!info) return paintWait(t, g);
  if (info.game.n < g) ask(true); else ask(false);
  deal(g + 1);
  const r = results[g] || {w: null, wins: [], closes: B.closesAt(g, null)};
  const closes = B.closesAt(g, r.w);
  if (t < closes && seeds[g]) live(t, g, r, closes);
  else if (t < closes) paintStarting(t, g);
  else between(t, g, r);
}
function paintWait(t, g) {
  $('live-when').textContent = 'Next game at ' + clock(B.startOf(g + 1)) + ', in ' + mmss(B.startOf(g + 1) - t) + '.';
}
function paintStarting(t, g) {
  $('live-when').textContent = 'Eyes down: the ' + clock(B.startOf(g)) + ' game is starting.';
}
function pattern(g, kicker) {
  const p = B.patternOf(g);
  $('live-kicker').textContent = kicker;
  $('live-pattern').textContent = B.PATTERNS[p].name;
  $('live-words').textContent = WORDS[p];
  const pic = PICTURE[p];
  let svg = '<g class="pt-grid">';
  for (let r = 0; r < 5; r++) for (let c = 0; c < 5; c++) svg += '<rect x="' + (5 + 20 * c) + '" y="' + (5 + 20 * r) + '" width="20" height="20"/>';
  svg += '</g><g class="pt-daub">' + [...new Set(pic)].map(i => '<circle cx="' + (15 + 20 * (i % 5)) + '" cy="' + (15 + 20 * Math.floor(i / 5)) + '" r="7"/>').join('') + '</g>';
  if ($('live-pic').dataset.p !== p) { $('live-pic').innerHTML = svg; $('live-pic').dataset.p = p; }
  root.classList.toggle('featured', p !== 'line');
}

// A game under way (or the 5 seconds of "eyes down" before its first ball).
function live(t, g, r, closes) {
  const k = B.called(g, t), c = game(g);
  if (playing.g !== g) {
    // Your cards for this game are the ones dealt before it started; the number you play is set at the start.
    playing = {g, n: deck[g] ? Math.min(prefs.cards, deck[g].length) : 0};
    marks = {};
    if (playing.n && !joined) { joined = true; count('joined', 'Joined a live game'); }
    if (playing.n) keepAwake(true);
  }
  root.classList.remove('between');
  root.classList.add('playing');
  $('live-result').hidden = true;
  pattern(g, (B.patternOf(g) !== 'line' ? 'Featured game. ' : '') + 'This game’s pattern');
  const yours = cardsFor(g, playing.n);
  $('live-when').textContent = k === 0
    ? 'Eyes down! The first ball is coming.'
    : (r.w ? 'Bingo called on ball ' + r.w + '. Checking for others on the same ball…' : 'Game on: ball ' + k + ' of 75.');
  $('cards-title').textContent = yours.length ? (yours.length > 1 ? 'Your cards' : 'Your card') + ' for this game' : 'You’re watching this game';
  $('cards-note').textContent = yours.length ? '' : 'Cards are dealt before each game starts, like buying cards at a hall. Your card for the ' + clock(B.startOf(g + 1)) + ' game is below.';
  if (k !== shown.k || g !== shown.g) {
    const fresh = g === shown.g && k === shown.k + 1;
    shown = {g, k};
    called(g, k, fresh);
  }
  const showCards = yours.length ? yours : cardsFor(g + 1, prefs.cards);
  paintSheet(yours.length ? g : g + 1, showCards, yours.length ? k : 0, !yours.length);
  bingoButton(g, yours, k);
}
function called(g, k, fresh) {
  const c = game(g), out = c.order.slice(0, k), n = out[k - 1];
  const ball = $('live-ball');
  ball.className = 'ball' + (n ? ' b-' + B.letter(n) : ' idle');
  ball.firstChild.textContent = n ? B.letter(n) : '?';
  ball.lastChild.textContent = n || '';
  if (n && fresh && !quiet()) { ball.classList.remove('pop'); void ball.offsetWidth; ball.classList.add('pop'); }
  const nick = prefs.names && NAMES[n] ? ', ' + NAMES[n].toLowerCase() : '';
  $('live-line').textContent = n ? say(n) + nick : 'Eyes down';
  $('live-count').textContent = n ? 'Ball ' + k + ' of 75 · next in ' + Math.round(B.EVERY / 1000) + ' seconds' : 'First ball in a few seconds';
  const f = n && FACTS.numbers[String(n)];
  $('live-fact').hidden = !f;
  if (f) { $('live-fact-n').textContent = label(n) + ':'; $('live-fact-text').textContent = ' ' + f; }
  const lit = new Set(out);
  $('live-board').querySelectorAll('span').forEach(s => s.classList.toggle('lit', lit.has(+s.dataset.n)));
  $('live-called').textContent = out.length ? 'Called: ' + out.map(label).join(', ') : 'No balls called yet.';
  if (n && fresh) {
    if (prefs.announce) $('live-call').textContent = say(n) + (prefs.names && NAMES[n] ? '. ' + NAMES[n] : '');
    if (prefs.voice) speak(say(n) + (prefs.names && NAMES[n] ? '. ' + NAMES[n] : ''), 'n' + n + (prefs.names && NAMES[n] ? '-name' : ''));
  }
}

/* ---------- cards ---------- */
function cardsFor(g, n) { return (deck[g] || []).slice(0, n); }
function daubed(g, s, k) {
  const c = game(g), nums = B.card(s);
  if (!c || !k) return new Set([12]);
  if (prefs.auto) { const out = new Set(c.order.slice(0, k)); return new Set(nums.map((v, i) => (!v || out.has(v)) ? i : -1).filter(i => i >= 0)); }
  const m = marks[g + ':' + s] || (marks[g + ':' + s] = new Set([12]));
  return m;
}
function paintSheet(g, cards, k, later) {
  const key = g + '|' + cards.map(c => c.s).join(',') + '|' + later;
  const sheet = $('live-sheet');
  if (key !== sheetKey) {
    sheetKey = key;
    sheet.textContent = '';
    sheet.classList.toggle('later', later);
    cards.forEach((cd, j) => {
      const nums = B.card(cd.s), box = document.createElement('div'), tbl = document.createElement('table');
      box.className = 'face'; box.dataset.s = cd.s;
      tbl.innerHTML = '<caption>Card ' + cd.s + ' <span class="face-need"></span></caption><thead><tr>' + [...'BINGO'].map(l => '<th scope="col">' + l + '</th>').join('') + '</tr></thead>';
      const body = document.createElement('tbody');
      for (let r = 0; r < 5; r++) {
        const tr = document.createElement('tr');
        for (let c = 0; c < 5; c++) {
          const i = r * 5 + c, n = nums[i], td = document.createElement('td'), b = document.createElement('button');
          b.type = 'button'; b.dataset.i = i; b.tabIndex = i === 0 ? 0 : -1;
          if (!n) { b.className = 'free'; b.textContent = 'FREE'; b.setAttribute('aria-disabled', 'true'); } else b.textContent = n;
          td.appendChild(b); tr.appendChild(td);
        }
        body.appendChild(tr);
      }
      tbl.appendChild(body); box.appendChild(tbl); sheet.appendChild(box);
      box.setAttribute('aria-label', 'Card ' + cd.s + (later ? ', for the ' + clock(B.startOf(g)) + ' game' : ''));
      void j;
    });
    if (!cards.length) { const p = document.createElement('p'); p.className = 'empty-sheet'; p.textContent = info ? 'Dealing your card…' : 'Your card will appear here when the hall connects.'; sheet.appendChild(p); }
  }
  const c = game(g), out = new Set(c && k ? c.order.slice(0, k) : []);
  sheet.querySelectorAll('.face').forEach(box => {
    const s = +box.dataset.s, nums = B.card(s), set = later ? new Set([12]) : daubed(g, s, k);
    const win = !later && c ? B.winning(nums, c.order, c.pattern, k) : null;
    const yourWin = win && win.every(i => set.has(i));
    box.classList.toggle('won', !!yourWin);
    const need = box.querySelector('.face-need'), state = claimed[g + ':' + s];
    const left = later || yourWin || state || !c ? 99 : toGo(nums, set, c.pattern);
    box.classList.toggle('close', left === 1);
    need.textContent = later ? '(next game)' : state === 'won' ? 'BINGO!' : state === 'lost' ? '' : yourWin ? 'Bingo! Press BINGO'
      : left === 1 ? '· 1 away' : left <= 3 ? '· needs ' + left : '';
    box.querySelectorAll('button').forEach(b => {
      const i = +b.dataset.i, n = nums[i], on = set.has(i), waiting = n && !on && out.has(n);
      b.setAttribute('aria-pressed', on && n ? 'true' : 'false');
      b.classList.toggle('cl', !!waiting);
      b.classList.toggle('win-sq', !!(yourWin && win.includes(i)));
      b.setAttribute('aria-label', (n ? say(n) + (on ? ', daubed' : waiting ? ', called' : '') : 'Free space') + ', card ' + s);
    });
  });
}
// Squares still needed on a card for this game's pattern, from the squares daubed so far: the "1 away" (one to go) that online bingo
// halls show (December 19, 2026). Two lines counts the best pair, sharing any square they cross on.
function toGo(nums, set, pattern) {
  const p = B.PATTERNS[pattern];
  if (!p) return 99;
  const miss = m => m.filter(i => nums[i] && !set.has(i));
  if (p.need === 1) return Math.min(...p.masks.map(m => miss(m).length));
  let best = 99;
  for (let a = 0; a < p.masks.length; a++) for (let b = a + 1; b < p.masks.length; b++) best = Math.min(best, new Set([...miss(p.masks[a]), ...miss(p.masks[b])]).size);
  return best;
}
// Daub a square yourself (when "Daub for me" is off), and move around a card with the arrow keys.
$('live-sheet').addEventListener('click', e => {
  const b = e.target.closest('button');
  if (!b || b.classList.contains('free') || prefs.auto) return;
  const box = b.closest('.face'), g = playing.g, s = +box.dataset.s;
  if ($('live-sheet').classList.contains('later') || !deck[g] || !deck[g].some(c => c.s === s)) return;
  const m = marks[g + ':' + s] || (marks[g + ':' + s] = new Set([12])), i = +b.dataset.i;
  if (m.has(i)) m.delete(i); else m.add(i);
  tick();
});
$('live-sheet').addEventListener('keydown', e => {
  const b = e.target.closest('button');
  if (!b) return;
  const move = {ArrowLeft: -1, ArrowRight: 1, ArrowUp: -5, ArrowDown: 5}[e.key];
  if (move === undefined) return;
  const i = +b.dataset.i, j = i + move;
  if (j < 0 || j > 24 || (Math.abs(move) === 1 && Math.floor(j / 5) !== Math.floor(i / 5))) return;
  e.preventDefault();
  const all = b.closest('.face').querySelectorAll('button');
  all.forEach(x => { x.tabIndex = -1; });
  all[j].tabIndex = 0; all[j].focus();
});

/* ---------- calling bingo ---------- */
function claimable(g, yours, k) {
  return yours.filter(cd => {
    const d = doneAt(g, cd.s), key = g + ':' + cd.s;
    if (claimed[key] || d > k || k - d > B.GRACE) return false;
    if (prefs.auto || prefs.forme) return true;
    const win = B.winning(B.card(cd.s), game(g).order, game(g).pattern, k);
    return win && win.every(i => daubed(g, cd.s, k).has(i));
  });
}
let readyBefore = 0;
function bingoButton(g, yours, k) {
  const ready = claimable(g, yours, k), btn = $('live-bingo');
  btn.disabled = !ready.length;
  btn.classList.toggle('ready', !!ready.length);
  if (ready.length && prefs.forme) callBingo();
  else if (ready.length > readyBefore) {
    // Say it in words too, for anyone who can't see the button light up.
    note((ready.length > 1 ? 'Bingo on ' + ready.length + ' cards' : 'Bingo on card ' + ready[0].s) + '! Press BINGO now.');
    if (prefs.voice) speak('You have bingo!', 'you-have-bingo');
  }
  readyBefore = ready.length;
  // A bingo nobody called in time: say so once.
  for (const cd of yours) {
    const key = g + ':' + cd.s, d = doneAt(g, cd.s);
    if (!claimed[key] && k - d > B.GRACE && k >= d) { claimed[key] = 'slept'; note('Card ' + cd.s + ' had bingo on ball ' + d + ', but it wasn’t called within two balls. Turn on “Call bingo for me” in Settings so that never happens.'); }
  }
}
function callBingo() {
  const g = playing.g, k = B.called(g, now()), ready = claimable(g, cardsFor(g, playing.n), k);
  for (const cd of ready) {
    claimed[g + ':' + cd.s] = 'sent';
    const m = {t: 'claim', g, s: cd.s, sig: cd.sig};
    if (!send(m)) http('/api/claim', {g, s: cd.s, sig: cd.sig}).then(hear).catch(() => { claimed[g + ':' + cd.s] = ''; note('Your bingo didn’t reach the hall. Press BINGO again.'); });
  }
  if (ready.length) { note('BINGO called! Checking your card…'); if (prefs.voice) speak('Bingo!', 'bingo'); }
}
$('live-bingo').addEventListener('click', callBingo);
function claimHeard(m) {
  const key = m.g + ':' + m.s;
  if (m.ok) {
    claimed[key] = 'won';
    results[m.g] = {w: m.w, wins: m.wins, closes: m.closes};
    note('BINGO! Card ' + m.s + ' won on ball ' + m.c + '. Others who finished on the same ball share the win.');
    count('bingo', 'Called a winning bingo');
  } else {
    claimed[key] = 'lost';
    const why = {early: 'That card doesn’t have the pattern yet.', late: 'That bingo came more than two balls ago, so it can’t be called now.',
      beaten: 'Someone finished on an earlier ball, so this one doesn’t win.', over: 'This game is already over.', card: 'The hall didn’t recognize that card.'}[m.why] || 'The hall couldn’t check that card.';
    note(why);
  }
  tick();
}
function bingoHeard(m) {
  results[m.g] = {w: m.w, wins: m.wins, closes: m.closes};
  const mine = (deck[m.g] || []).map(c => c.s), others = m.wins.filter(w => !mine.includes(w.s));
  if (others.length) note('BINGO! ' + list(others.map(w => 'A player in ' + placeName(w.st))) + ' called it on ball ' + m.w + '.');
  tick();
}
function note(text) { $('live-msg').textContent = text; }

/* ---------- between games ---------- */
let factAt = 0, factI = Math.floor(Math.random() * 1000), closedAsk = -1;
function between(t, g, r) {
  const next = g + 1, start = B.startOf(next);
  // Once a game closes, ask the hall again: its list of today's winners takes in a game only after it closes.
  if (closedAsk !== g && t >= B.closesAt(g, r.w) + 1500) { closedAsk = g; lastAsk = 0; ask(true); }
  root.classList.remove('playing');
  root.classList.add('between');
  keepAwake(false);
  pattern(next, (B.patternOf(next) !== 'line' ? 'Featured game. ' : '') + 'Next game’s pattern');
  $('live-when').textContent = 'Next game at ' + clock(start) + ', in ' + mmss(start - t) + '.';
  const ball = $('live-ball');
  ball.className = 'ball idle'; ball.firstChild.textContent = '?'; ball.lastChild.textContent = '';
  $('live-line').textContent = 'Next game in ' + mmss(start - t);
  $('live-count').textContent = 'Your card is ready below.';
  $('live-bingo').disabled = true; $('live-bingo').classList.remove('ready');
  // How the last game went.
  const res = $('live-result');
  if (seeds[g] && shown.g === g) {
    res.hidden = false;
    const mine = r.wins.filter(w => (deck[g] || []).some(c => c.s === w.s));
    $('live-result-line').textContent = !r.w ? 'Nobody called bingo that game. All 75 balls are out.'
      : mine.length ? 'You won the ' + clock(B.startOf(g)) + ' game on ball ' + r.w + '! Well played.'
      : 'The ' + clock(B.startOf(g)) + ' game went to ' + list(r.wins.map(w => 'a player in ' + placeName(w.st))) + ' on ball ' + r.w + '.';
  } else res.hidden = true;
  // A fact to read while you wait, a new one every 25 seconds.
  if (Date.now() - factAt > 25000) {
    factAt = Date.now();
    const f = FACTS.history[factI++ % FACTS.history.length];
    $('live-fact').hidden = false;
    $('live-fact-n').textContent = 'Did you know?';
    $('live-fact-text').textContent = ' ' + f.text;
    const src = $('live-fact-src');
    src.hidden = !f.source_url;
    if (f.source_url) { src.href = f.source_url; src.textContent = 'Source: ' + f.source_label; }
  }
  paintSheet(next, cardsFor(next, prefs.cards), 0, true);
  if (shown.g !== -1 && shown.g !== g) shown = {g: -1, k: -1};
}

/* ---------- voice and staying awake ---------- */
// The caller's lines are recorded with a natural ElevenLabs voice (scripts/voices/make.py), served from the guide.
// A line plays its recording when manifest.json lists it; anything else, or a recording that won't play, uses the
// browser's own voice.
const VOICE_BASE = 'https://guide.vethomeguard.org/assets/voice/bingo/';
let voiceClips = null, voiceAudio = null, voiceLoading = null;
function loadVoice() {
  if (voiceLoading) return voiceLoading;
  if (!window.fetch || typeof Audio !== 'function') { voiceClips = {}; return (voiceLoading = Promise.resolve()); }
  return (voiceLoading = fetch(VOICE_BASE + 'manifest.json').then(r => r.ok ? r.json() : {})
    .then(m => { voiceClips = (m && m.clips) || {}; }).catch(() => { voiceClips = {}; }));
}
function browserSpeak(text) {
  if (!('speechSynthesis' in window)) return;
  try { speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(text); u.rate = 0.9; speechSynthesis.speak(u); } catch (e) { /* no voice */ }
}
function speak(text, clip) {
  const c = clip && voiceClips && voiceClips[clip];
  if (!c) { browserSpeak(text); return; }
  try { if ('speechSynthesis' in window) speechSynthesis.cancel(); } catch (e) { /* nothing to stop */ }
  if (voiceAudio) voiceAudio.pause();
  const a = new Audio(VOICE_BASE + clip + '.mp3?v=' + c.hash);
  voiceAudio = a;
  let fell = false;
  const fallback = () => { if (!fell && voiceAudio === a) { fell = true; browserSpeak(text); } };
  a.addEventListener('error', fallback);
  try { const p = a.play(); if (p && p.catch) p.catch(fallback); } catch (e) { fallback(); }
}
async function keepAwake(on) {
  try {
    if (on && !wakeLock && navigator.wakeLock && document.visibilityState === 'visible') { wakeLock = await navigator.wakeLock.request('screen'); wakeLock.addEventListener('release', () => { wakeLock = null; }); }
    if (!on && wakeLock) { await wakeLock.release(); wakeLock = null; }
  } catch (e) { wakeLock = null; }
}
function resting(on) {
  $('live-resting').hidden = !on;
  if (on) $('live-when').textContent = 'The live hall isn’t answering right now. We’ll keep trying.';
}

/* ---------- settings ---------- */
function applyPrefs() {
  root.classList.toggle('sz1', prefs.size === 1);
  root.classList.toggle('sz2', prefs.size === 2);
  root.classList.toggle('hc', !!prefs.contrast);
  $('set-cards').value = String(prefs.cards);
  for (const [id, k] of [['set-auto', 'auto'], ['set-forme', 'forme'], ['set-voice', 'voice'], ['set-names', 'names'], ['set-announce', 'announce'], ['set-contrast', 'contrast']]) $(id).checked = !!prefs[k];
  document.querySelectorAll('#set-size button').forEach(b => b.setAttribute('aria-pressed', String(+b.dataset.size === prefs.size)));
  store.set('prefs', prefs);
}
$('set-cards').addEventListener('change', e => {
  prefs.cards = Math.max(1, Math.min(4, +e.target.value || 1));
  if (root.classList.contains('playing') && playing.n) note('You’ll have ' + prefs.cards + (prefs.cards > 1 ? ' cards' : ' card') + ' from the next game on.');
  applyPrefs(); sheetKey = ''; tick();
});
for (const [id, k] of [['set-auto', 'auto'], ['set-forme', 'forme'], ['set-voice', 'voice'], ['set-names', 'names'], ['set-announce', 'announce'], ['set-contrast', 'contrast']]) {
  $(id).addEventListener('change', e => {
    prefs[k] = e.target.checked; applyPrefs(); sheetKey = '';
    if (k === 'voice' && prefs.voice) loadVoice().then(() => speak('The caller’s voice is on.', 'voice-on'));
    tick();
  });
}
$('set-size').addEventListener('click', e => { const b = e.target.closest('button'); if (b) { prefs.size = +b.dataset.size; applyPrefs(); } });
$('live-hellos').addEventListener('click', e => { const b = e.target.closest('button'); if (b) hello(+b.dataset.p); });
$('live-find').addEventListener('submit', () => count('find-game', 'Find a real game after live bingo'));

/* ---------- the board, today's featured games, and away we go ---------- */
(function board() {
  let html = '';
  for (let r = 0; r < 5; r++) {
    html += '<div class="brow"><b>' + 'BINGO'[r] + '</b>';
    for (let n = r * 15 + 1; n <= r * 15 + 15; n++) html += '<span data-n="' + n + '">' + n + '</span>';
    html += '</div>';
  }
  $('live-board').innerHTML = html;
})();
(function featured() {
  // Today's featured games in your own time: 11 AM, 3 PM and 7 PM Eastern.
  const t = Date.now(), base = B.gameAt(t), out = [];
  for (let g = base; g < base + 96 && out.length < 3; g++) if (B.patternOf(g) !== 'line') out.push(clock(B.startOf(g)) + ' (' + B.PATTERNS[B.patternOf(g)].name.toLowerCase() + ')');
  $('live-featured').textContent = 'Coming up: ' + list(out) + ', in your time.';
})();
applyPrefs();
if (prefs.voice) loadVoice();
connect();
setInterval(tick, 250);
// In a background tab (solitaire or the word search open beside it), the tab's title follows the game: the next game's
// countdown, the ball just called, or BINGO when a card has it. Back on the page, the usual title returns.
const TITLE = document.title;
setInterval(() => {
  const t = document.visibilityState === 'hidden'
    ? ($('live-bingo').classList.contains('ready') ? 'BINGO! Press the button' : $('live-line').textContent) + ' · Find Bingo Live' : TITLE;
  if (document.title !== t) document.title = t;
}, 1000);
setTimeout(() => { if (!everConnected) resting(true); }, 9000);
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') { lastAsk = 0; ask(true); if (root.classList.contains('playing') && playing.n) keepAwake(true); } });
tick();
})();
