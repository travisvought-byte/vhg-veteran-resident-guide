// FindBingo.org daily word search (findbingo.org/word-search/, owner direction November 29, 2026: "go ahead and add stuff").
// One puzzle a day, the same for everyone, made on this page from the date (wordsearch-core.js). Tap a word's first
// letter, then its last. Nothing is sent anywhere. Kept on this device: this week's progress, the size you like and
// the days you finished.
(function () {
'use strict';
const $ = id => document.getElementById(id);
const root = $('ws');
if (!root || typeof WS === 'undefined') return;
const FACTS = JSON.parse($('ws-facts').textContent);
const store = {
  get(k, d) { try { const v = localStorage.getItem('fb-ws-' + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem('fb-ws-' + k, JSON.stringify(v)); } catch (e) { /* private mode: the puzzle still works */ } }
};
const prefs = Object.assign({mode: 'regular'}, store.get('prefs', {}));
const done = store.get('done', []);   // days finished, in either size
let progress = store.get('progress', {});
const dateLabel = day => new Date(day * 864e5).toLocaleDateString('en-US', {weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC'});
function count(path, title) {
  try { if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({path: 'games/word-search-' + path, title: title, event: true}); } catch (e) { /* counting is optional */ }
}

let p = null, key = '', found = new Set(), revealed = false, start = null, hintAt = -1, focusAt = 0, revealArmed = 0;

function say(text) { $('ws-msg').textContent = text; }
function where(i) { return `row ${Math.floor(i / p.size) + 1}, column ${i % p.size + 1}`; }
function save() {
  progress[key] = {found: [...found], revealed};
  // Keep only the last week of puzzles.
  const keys = Object.keys(progress).sort((a, b) => parseInt(b, 10) - parseInt(a, 10));
  for (const k of keys.slice(14)) delete progress[k];
  store.set('progress', progress);
}

function load() {
  const day = WS.dayNumber(new Date());
  p = WS.make(day, prefs.mode);
  key = day + '-' + p.mode;
  const was = progress[key] || {};
  const words = new Set(p.words.map(w => w.w));
  found = new Set((was.found || []).filter(w => words.has(w)));
  revealed = !!was.revealed; start = null; hintAt = -1; focusAt = 0;
  $('ws-title').textContent = `${p.theme}: ${dateLabel(day)}`;
  for (const m of ['regular', 'big']) $('ws-mode-' + m).setAttribute('aria-pressed', String(m === p.mode));
  render();
  if (revealed) say('Here are all the words for today. A new puzzle comes at midnight.');
  else if (found.size === p.words.length) finish(false);
  else say(found.size ? `Welcome back. You’ve found ${found.size} of ${p.words.length} words.` : `Today’s theme: ${p.theme}. Find the ${p.words.length} words.`);
}

function render() {
  const grid = $('ws-grid'), had = grid.contains(document.activeElement);
  grid.textContent = '';
  const owner = {};
  p.words.forEach((w, k) => { if (found.has(w.w) || revealed) for (const i of WS.cells(p, w)) (owner[i] = owner[i] || []).push(k); });
  root.classList.toggle('big', p.mode === 'big');
  grid.style.setProperty('--n', p.size);
  for (let r = 0; r < p.size; r++) {
    const row = document.createElement('div');
    row.setAttribute('role', 'row');
    for (let c = 0; c < p.size; c++) {
      const i = r * p.size + c, b = document.createElement('button');
      b.type = 'button'; b.className = 'ws-cell'; b.dataset.i = i;
      b.setAttribute('role', 'gridcell');
      b.textContent = p.grid[i];
      b.tabIndex = i === focusAt ? 0 : -1;
      let label = `${p.grid[i]}, ${where(i)}`;
      if (owner[i]) { b.classList.add('got', 'g' + (owner[i][0] % 4)); label += ', in ' + owner[i].map(k => p.words[k].w).join(' and '); }
      if (i === start) { b.classList.add('start'); label += ', picked'; }
      if (i === hintAt) b.classList.add('hint');
      b.setAttribute('aria-label', label);
      row.appendChild(b);
    }
    grid.appendChild(row);
  }
  if (had) { const f = grid.querySelector(`[data-i="${focusAt}"]`); if (f) f.focus(); }
  const list = $('ws-words');
  list.textContent = '';
  for (const w of p.words) {
    const li = document.createElement('li');
    li.textContent = w.w;
    if (found.has(w.w)) { li.className = 'found'; li.appendChild(Object.assign(document.createElement('span'), {className: 'vh', textContent: ', found'})); }
    else if (revealed) li.className = 'shown';
    list.appendChild(li);
  }
  $('ws-progress').textContent = revealed ? 'All the words are showing.' : `${found.size} of ${p.words.length} found`;
  $('ws-hint').disabled = $('ws-reveal').disabled = revealed || found.size === p.words.length;
  $('ws-done').hidden = !(found.size === p.words.length && !revealed);
  const streak = streakOf(WS.dayNumber(new Date()));
  $('ws-stats').textContent = done.length ? `Puzzles finished on this device: ${done.length}.` + (streak > 1 ? ` That’s ${streak} days in a row.` : '') : '';
}

function streakOf(day) {
  const set = new Set(done);
  let d = set.has(day) ? day : day - 1, n = 0;
  while (set.has(d)) { n++; d--; }
  return n;
}

function finish(fresh) {
  const day = p.day;
  if (fresh && !done.includes(day)) { done.push(day); while (done.length > 400) done.shift(); store.set('done', done); count('finished', 'Finished the daily word search'); }
  render();
  const line = `You found all ${p.words.length} words!` + (fresh ? '' : ' Today’s puzzle is done.');
  $('ws-done-line').textContent = line + ' A new puzzle comes at midnight.';
  const list = FACTS.word_search, f = list[((day % list.length) + list.length) % list.length];
  $('ws-fact-text').textContent = f.text + ' ';
  const src = $('ws-fact-src');
  src.hidden = !f.source_url;
  if (f.source_url) { src.href = f.source_url; src.textContent = 'Source: ' + f.source_label; }
  say(line);
}

function tap(i) {
  if (revealed || found.size === p.words.length) return;
  focusAt = i; hintAt = -1;
  if (start === null) { start = i; render(); say(`Picked the ${p.grid[i]} at ${where(i)}. Now tap the last letter of the word.`); return; }
  if (start === i) { start = null; render(); say('Unpicked. Tap the first letter of a word.'); return; }
  const w = WS.check(p, start, i);
  start = null;
  if (!w) { render(); say('No word runs between those two letters. Tap a first letter to try again.'); return; }
  if (found.has(w.w)) { render(); say(`You already found ${w.w}.`); return; }
  found.add(w.w); save();
  if (found.size === p.words.length) return finish(true);
  render();
  say(`Found ${w.w}! ${found.size} of ${p.words.length}.`);
}

$('ws-grid').addEventListener('click', e => {
  const b = e.target.closest('.ws-cell');
  if (b) tap(+b.dataset.i);
});
// Arrow keys move around the grid; Enter or Space taps the letter (the cells are buttons).
$('ws-grid').addEventListener('keydown', e => {
  const b = e.target.closest('.ws-cell');
  if (!b) return;
  const i = +b.dataset.i, n = p.size, r = Math.floor(i / n), c = i % n;
  const to = {ArrowRight: c < n - 1 ? i + 1 : i, ArrowLeft: c ? i - 1 : i, ArrowDown: r < n - 1 ? i + n : i, ArrowUp: r ? i - n : i,
    Home: r * n, End: r * n + n - 1, PageUp: c, PageDown: (n - 1) * n + c}[e.key];
  if (to === undefined) { if (e.key === 'Escape' && start !== null) { start = null; render(); say('Unpicked.'); } return; }
  e.preventDefault();
  const cur = $('ws-grid').querySelector('[tabindex="0"]');
  if (cur) cur.tabIndex = -1;
  const next = $('ws-grid').querySelector(`[data-i="${to}"]`);
  next.tabIndex = 0; next.focus(); focusAt = to;
});

$('ws-hint').addEventListener('click', () => {
  const left = p.words.filter(w => !found.has(w.w));
  if (!left.length) return;
  const w = left[(found.size + p.day) % left.length];
  hintAt = WS.cells(p, w)[0]; start = null; render();
  say(`Look for ${w.w}. It starts with the ${w.w[0]} at ${where(hintAt)}.`);
});
$('ws-reveal').addEventListener('click', e => {
  const b = e.target;
  if (!revealArmed) {
    b.textContent = 'Tap again to show them';
    revealArmed = setTimeout(() => { revealArmed = 0; b.textContent = 'Show all the words'; }, 5000);
    say('Tap “Show all the words” again to see where every word is.');
    return;
  }
  clearTimeout(revealArmed); revealArmed = 0; b.textContent = 'Show all the words';
  revealed = true; start = null; hintAt = -1; save(); render();
  say('Here are all the words for today. A new puzzle comes at midnight.');
});
for (const m of ['regular', 'big']) $('ws-mode-' + m).addEventListener('click', () => {
  if (prefs.mode === m) return;
  prefs.mode = m; store.set('prefs', prefs); load();
});
// A page left open past midnight gets the new day's puzzle when it comes back into view.
document.addEventListener('visibilitychange', () => { if (!document.hidden && p && WS.dayNumber(new Date()) !== p.day) load(); });

load();
root.classList.add('ready');
})();
