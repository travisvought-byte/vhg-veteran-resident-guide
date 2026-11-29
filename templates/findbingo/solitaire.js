// FindBingo.org solitaire (findbingo.org/solitaire/, owner direction November 29, 2026: "go ahead and add stuff").
// Klondike with big cards: tap a card and it goes where it fits, or turn that off to pick a card and then its place.
// Everything runs on this page; nothing is sent anywhere. Kept on this device: the game in progress, settings and win counts.
(function () {
'use strict';
const $ = id => document.getElementById(id);
const root = $('sol');
if (!root || typeof SOL === 'undefined') return;
const S = SOL;
const FACTS = JSON.parse($('sol-facts').textContent);
const store = {
  get(k, d) { try { const v = localStorage.getItem('fb-sol-' + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem('fb-sol-' + k, JSON.stringify(v)); } catch (e) { /* private mode: the game still works */ } }
};
const prefs = Object.assign({draw: 1, tap: true, four: false, big: false}, store.get('prefs', {}));
const stats = Object.assign({played: 0, won: 0, daily: []}, store.get('stats', {}));
const today = () => S.dayNumber(new Date());
const quiet = () => window.matchMedia && window.matchMedia('(prefers-reduced-motion:reduce)').matches;
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
const name = c => S.name(c);
const dateLabel = day => new Date(day * 864e5).toLocaleDateString('en-US', {weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC'});
function count(path, title) {
  try { if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({path: 'games/solitaire-' + path, title: title, event: true}); } catch (e) { /* counting is optional */ }
}

let g = null, hist = [], meta = null, sel = null, hinted = null, finishing = false;

function say(text) { $('sol-msg').textContent = text; }
function save() { store.set('game', {g, meta, hist: hist.slice(-40)}); }
function randomSeed() {
  try { return crypto.getRandomValues(new Uint32Array(1))[0]; } catch (e) { return Math.floor(Math.random() * 4294967296); }
}

function start(seed, daily) {
  g = S.deal(seed, prefs.draw); hist = []; sel = hinted = null; finishing = false;
  meta = {daily: daily, counted: false, done: false};
  $('sol-done').hidden = true;
  save(); render();
  say(daily !== null ? 'Here is the deal of the day. Everyone playing today gets these same cards.' : 'Here is a new deal. Good luck!');
}

/* ---------- drawing the table ---------- */
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  if (tag === 'button') e.type = 'button';
  return e;
}
// The suits are drawn, not typed: the ♥ character comes out bigger than the others in some phone and computer fonts.
const SUIT_SHAPES = [
  'M50 5C78 31 95 45 95 63a20 20 0 0 1-37 11l7 21H35l7-21A20 20 0 0 1 5 63C5 45 22 31 50 5z',
  'M50 92C22 69 5 53 5 33a22 22 0 0 1 45-10 22 22 0 0 1 45 10c0 20-17 36-45 59z',
  'M50 3l38 47-38 47-38-47z',
  'M50 9a19 19 0 0 1 17 28 19 19 0 1 1-12 31l8 27H37l8-27a19 19 0 1 1-12-31A19 19 0 0 1 50 9z'
];
function sym(s, cls) {
  const NS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg'), path = document.createElementNS(NS, 'path');
  svg.setAttribute('viewBox', '0 0 100 100'); svg.setAttribute('aria-hidden', 'true'); svg.setAttribute('focusable', 'false');
  svg.setAttribute('class', 'sym');
  path.setAttribute('d', SUIT_SHAPES[s]);
  svg.appendChild(path);
  const box = el(cls === 'i' ? 'i' : 'span', cls === 'i' ? '' : cls);
  box.appendChild(svg);
  return box;
}
function face(c, tag) {
  const e = el(tag || 'button', 'card s' + S.suit(c) + (S.red(c) ? ' red' : ''));
  const corner = el('span', 'cr', S.SHORT[S.rank(c)]);
  corner.appendChild(sym(S.suit(c), 'i'));
  e.append(corner, sym(S.suit(c), 'cs'));
  if (tag === 'span') e.setAttribute('aria-hidden', 'true'); else e.setAttribute('aria-label', cap(name(c)));
  return e;
}
function back(cls) { const e = el('span', 'card back' + (cls ? ' ' + cls : '')); e.setAttribute('aria-hidden', 'true'); return e; }
function same(a, b) { return a && b && a.k === b.k && a.i === b.i && (a.k !== 't' || a.at === b.at); }
function marked(e, place) {
  if (sel && sel.k === place.k && sel.i === place.i && (place.k !== 't' || place.at >= sel.at)) { e.classList.add('sel'); }
  if (hinted && hinted.from && hinted.from.k === place.k && hinted.from.i === place.i && (place.k !== 't' || place.at >= hinted.from.at)) e.classList.add('hint');
}

function render() {
  const t = $('sol-table');
  const fk = t.contains(document.activeElement) ? document.activeElement.dataset.key : '';
  t.textContent = '';
  const topRow = el('div', 'sol-top'), tabRow = el('div', 'sol-tab');

  const st = el('button', 'pile stock' + (g.stock.length ? '' : ' empty'));
  st.dataset.k = 's'; st.dataset.key = 's';
  if (g.stock.length) { st.appendChild(back()); st.appendChild(el('span', 'left', String(g.stock.length))); }
  else st.appendChild(el('span', 'redo', g.waste.length ? '↻' : ''));
  st.setAttribute('aria-label', g.stock.length ? `Stock: ${g.stock.length} cards. Turn over ${g.draw === 3 ? 'three cards' : 'a card'}.`
    : g.waste.length ? 'The stock is empty. Put the turned cards back.' : 'The stock is empty.');
  if (hinted && hinted.turn) st.classList.add('hint');
  topRow.appendChild(st);

  const w = el('div', 'pile waste');
  const shown = g.waste.slice(-(g.draw === 3 ? 3 : 1));
  if (!shown.length) w.appendChild(el('span', 'slot'));
  shown.forEach((c, k) => {
    const last = k === shown.length - 1, e = face(c, last ? 'button' : 'span');
    e.classList.add('w' + k);
    if (last) { e.dataset.k = 'w'; e.dataset.key = 'w'; e.setAttribute('aria-label', cap(name(c)) + ', turned over from the stock'); marked(e, {k: 'w'}); }
    w.appendChild(e);
  });
  topRow.appendChild(w);

  for (let s = 0; s < 4; s++) {
    const f = g.found[s], c = S.top(f);
    const e = c === undefined ? el('button', 'pile found slot') : face(c);
    if (c === undefined) { e.appendChild(sym(s, 'fs')); e.setAttribute('aria-label', cap(S.SUITS[s]) + ' foundation, empty. The ace of ' + S.SUITS[s] + ' starts it.'); }
    else { e.classList.add('pile', 'found'); e.setAttribute('aria-label', cap(name(c)) + (S.rank(c) === 13 ? ': the ' + S.SUITS[s] + ' are all up.' : ', on the ' + S.SUITS[s] + ' foundation')); }
    e.classList.add('f' + s);
    e.dataset.k = 'f'; e.dataset.i = s; e.dataset.key = 'f' + s;
    marked(e, {k: 'f', i: s});
    if (hinted && hinted.to && hinted.to.k === 'f' && hinted.to.i === s) e.classList.add('target');
    topRow.appendChild(e);
  }

  for (let i = 0; i < 7; i++) {
    const p = g.tab[i], down = g.down[i], col = el('div', 'col');
    col.setAttribute('role', 'group');
    col.setAttribute('aria-label', `Column ${i + 1}` + (down ? `, ${down} card${down > 1 ? 's' : ''} face down` : ''));
    if (!p.length) {
      const e = el('button', 'slot', 'K');
      e.dataset.k = 't'; e.dataset.i = i; e.dataset.key = 't' + i;
      e.setAttribute('aria-label', `Column ${i + 1} is empty. Only a king can go here.`);
      if (hinted && hinted.to && hinted.to.k === 't' && hinted.to.i === i) e.classList.add('target');
      col.appendChild(e);
    }
    p.forEach((c, k) => {
      const stack = k === 0 ? 'first' : k <= down ? 'on-down' : 'on-up';
      if (k < down) { col.appendChild(back(stack)); return; }
      const e = face(c), last = k === p.length - 1;
      e.classList.add(stack);
      e.dataset.k = 't'; e.dataset.i = i; e.dataset.at = k; e.dataset.key = last ? 't' + i : `t${i}-${k}`;
      e.setAttribute('aria-label', cap(name(c)) + `, column ${i + 1}` + (last ? '' : `, with ${p.length - 1 - k} more on it`));
      marked(e, {k: 't', i, at: k});
      if (last && hinted && hinted.to && hinted.to.k === 't' && hinted.to.i === i) e.classList.add('target');
      col.appendChild(e);
    });
    tabRow.appendChild(col);
  }
  t.append(topRow, tabRow);
  // Picking a card, then its place: the cards are toggle buttons, and the picked one reads as pressed.
  if (!prefs.tap) for (const e of t.querySelectorAll('button')) if (e.dataset.k !== 's') e.setAttribute('aria-pressed', e.classList.contains('sel') ? 'true' : 'false');

  if (fk) {
    const back_ = t.querySelector(`[data-key="${fk}"]`) || (/^t\d/.test(fk) && t.querySelector(`[data-key="t${fk[1]}"]`));
    if (back_) back_.focus();
  }
  const day = meta.daily;
  $('sol-title').textContent = day !== null ? 'Deal of the day: ' + dateLabel(day) : 'Your own deal';
  $('sol-undo').disabled = !hist.length || meta.done || finishing;
  $('sol-hint').disabled = meta.done || finishing;
  $('sol-daily').hidden = day === today() && !meta.done;
  $('sol-moves').textContent = g.moves ? `${g.moves} move${g.moves > 1 ? 's' : ''}` : '';
  showStats();
}

function showStats() {
  const wins = stats.daily.length;
  $('sol-stats').textContent = stats.played ? `Games won on this device: ${stats.won} of ${stats.played}.` + (wins ? ` Deals of the day won: ${wins}.` : '') : '';
}

/* ---------- playing ---------- */
function counted() {
  if (meta.counted) return;
  meta.counted = true; stats.played++; store.set('stats', stats);
  count('played', 'Played a game of solitaire');
}

function apply(from, to) {
  const under = to.k === 't' ? S.top(g.tab[to.i]) : undefined;
  const r = S.move(g, from, to);
  if (!r) return false;
  hist.push(g); if (hist.length > 300) hist.shift();
  g = r.game; sel = hinted = null; counted();
  const c = r.cards[0], more = r.cards.length - 1;
  const extra = more ? ` and the ${more === 1 ? 'card' : more + ' cards'} on it` : '';
  let text = to.k === 'f' ? `Put the ${name(c)} up on its foundation.`
    : under !== undefined ? `Moved the ${name(c)}${extra} onto the ${name(under)}.` : `Moved the ${name(c)}${extra} to empty column ${to.i + 1}.`;
  if (r.flipped >= 0) text += ` Turned up the ${name(r.flipped)}.`;
  after(text);
  return true;
}

function turnStock() {
  const n = S.turn(g);
  if (!n) { say('The stock and the turned cards are all used up.'); return; }
  hist.push(g); if (hist.length > 300) hist.shift();
  g = n; sel = hinted = null; counted();
  after(g.waste.length ? `Turned over the ${name(S.top(g.waste))}.` : 'Put the turned cards back on the stock. Tap the stock to go through them again.');
}

function after(text) {
  save(); render();
  if (S.won(g)) return win();
  if (S.canFinish(g)) return autoFinish();
  say(S.stuck(g) ? text + ' I can’t find a move that helps now. You can undo, or start a new deal.' : text);
}

function autoFinish() {
  finishing = true;
  say('Every card is face up, so I’m putting them away for you.');
  const step = () => {
    const r = S.finishStep(g);
    if (!r) { finishing = false; render(); return; }
    hist.push(g); g = r.game;
    if (S.won(g)) { finishing = false; save(); render(); win(); return; }
    if (quiet()) step(); else { render(); setTimeout(step, 140); }
  };
  step();
}

function win() {
  meta.done = true;
  stats.won++;
  const day = today();
  if (meta.daily === day && !stats.daily.includes(day)) stats.daily = stats.daily.concat(day).slice(-400);
  store.set('stats', stats); save(); render();
  const line = `You won in ${g.moves} moves!` + (meta.daily === day ? ' That’s today’s deal done.' : '');
  say(line);
  $('sol-done-line').textContent = line;
  const list = FACTS.solitaire, f = list[(stats.won - 1) % list.length];
  $('sol-fact-text').textContent = f.text + ' ';
  const src = $('sol-fact-src');
  src.hidden = !f.source_url;
  if (f.source_url) { src.href = f.source_url; src.textContent = 'Source: ' + f.source_label; }
  $('sol-done').hidden = false;
  count('won', 'Won a game of solitaire');
}

$('sol-table').addEventListener('click', e => {
  const t = e.target.closest('[data-k]');
  if (!t || finishing || meta.done) return;
  const k = t.dataset.k;
  if (k === 's') return turnStock();
  const place = k === 'w' ? {k: 'w'} : k === 'f' ? {k: 'f', i: +t.dataset.i} : {k: 't', i: +t.dataset.i, at: t.dataset.at === undefined ? -1 : +t.dataset.at};
  if (sel) {
    if (same(sel, place)) { sel = null; render(); say('Put it back. Pick any card.'); return; }
    const to = place.k === 'f' ? {k: 'f'} : place.k === 't' ? {k: 't', i: place.i} : null;
    if (to && apply(sel, to)) return;
    say(`The ${name(S.cards(g, sel)[0])} can’t go there. Pick another place, or tap it again to put it back.`);
    return;
  }
  const cs = S.cards(g, place);
  if (!cs.length) return;
  if (prefs.tap) {
    const to = S.best(g, place);
    if (!to || !apply(place, to)) say(`There’s no place for the ${name(cs[0])} right now.`);
    return;
  }
  sel = place; hinted = null; render();
  say(`Picked up the ${name(cs[0])}${cs.length > 1 ? ' and the cards on it' : ''}. Now tap where it goes.`);
});
root.addEventListener('keydown', e => {
  if (e.key === 'Escape' && sel) { sel = null; render(); say('Put it back.'); }
});

$('sol-undo').addEventListener('click', () => {
  if (!hist.length || finishing || meta.done) return;
  g = hist.pop(); sel = hinted = null; save(); render(); say('Took back the last move.');
});
$('sol-hint').addEventListener('click', () => {
  if (finishing || meta.done) return;
  sel = null;
  const h = S.hint(g);
  if (!h || (h.turn && S.stuck(g))) { hinted = null; render(); say('I can’t find a move that helps now. You can undo, or start a new deal.'); return; }
  hinted = h; render();
  if (h.turn) { say(g.stock.length ? 'Try turning over the next card from the stock.' : 'Try putting the turned cards back on the stock and going through them again.'); return; }
  const c = S.cards(g, h.from)[0], under = h.to.k === 't' ? S.top(g.tab[h.to.i]) : undefined;
  say(`Try moving the ${name(c)} ` + (h.to.k === 'f' ? 'up to its foundation.' : under !== undefined ? `onto the ${name(under)}.` : `to empty column ${h.to.i + 1}.`));
});
$('sol-new').addEventListener('click', () => start(randomSeed(), null));
$('sol-daily').addEventListener('click', () => start(S.dailySeed(today()), today()));
$('sol-restart').addEventListener('click', () => { start(g.seed, meta.daily); say('Same cards, back to the start.'); });
$('sol-next').addEventListener('click', () => start(randomSeed(), null));

/* ---------- settings ---------- */
function applyPrefs() {
  root.classList.toggle('four', prefs.four);
  root.classList.toggle('big', prefs.big);
  $('sol-draw1').checked = prefs.draw === 1; $('sol-draw3').checked = prefs.draw === 3;
  $('sol-tap').checked = prefs.tap; $('sol-four').checked = prefs.four; $('sol-big').checked = prefs.big;
}
function setPref(k, v) { prefs[k] = v; store.set('prefs', prefs); applyPrefs(); }
for (const [id, n] of [['sol-draw1', 1], ['sol-draw3', 3]]) $(id).addEventListener('change', () => {
  setPref('draw', n);
  if (!g.moves && !meta.done) { start(g.seed, meta.daily); say(`Dealt again, turning over ${n === 3 ? 'three cards' : 'one card'} at a time.`); }
  else say(`Your next deal will turn over ${n === 3 ? 'three cards' : 'one card'} at a time.`);
});
$('sol-tap').addEventListener('change', e => { setPref('tap', e.target.checked); sel = null; render(); });
$('sol-four').addEventListener('change', e => setPref('four', e.target.checked));
$('sol-big').addEventListener('change', e => setPref('big', e.target.checked));

/* ---------- start: carry on with a saved game, or deal the deal of the day ---------- */
applyPrefs();
const saved = store.get('game', null);
if (saved && saved.meta && !saved.meta.done && S.valid(saved.g)) {
  g = saved.g; meta = saved.meta; hist = Array.isArray(saved.hist) ? saved.hist.filter(S.valid) : [];
  render(); say(g.moves ? 'Welcome back. Here is the game you were playing.' : 'Here are your cards.');
} else if (!stats.daily.includes(today())) start(S.dailySeed(today()), today());
else start(randomSeed(), null);
root.classList.add('ready');
})();
