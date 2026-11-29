// FindBingo.org solitaire and daily word search (November 29, 2026): the rules, played without a browser.
// The pages themselves (markup, scripts on the page, links and privacy) are checked in tests/findbingo.cjs.
const assert = require('assert'), fs = require('fs'), path = require('path'), vm = require('vm');
const root = path.resolve(__dirname, '..');
const load = (f, name) => vm.runInNewContext(fs.readFileSync(path.join(root, 'templates/findbingo', f), 'utf8') + '\n;' + name);
const S = load('solitaire-core.js', 'SOL'), W = load('wordsearch-core.js', 'WS');
const plain = x => JSON.parse(JSON.stringify(x));

/* ---------- Solitaire ---------- */
{
  // A deal: seven piles of 1 to 7 cards with the top one face up, 24 in the stock, every card once, the same for the same number.
  const g = S.deal(12345, 1);
  assert.deepEqual(plain(g.tab.map(p => p.length)), [1, 2, 3, 4, 5, 6, 7]);
  assert.deepEqual(plain(g.down), [0, 1, 2, 3, 4, 5, 6]);
  assert.equal(g.stock.length, 24);
  assert.equal(new Set([...g.stock, ...g.tab.flat()]).size, 52);
  assert.deepEqual(plain(S.deal(12345, 1)), plain(g), 'the same shuffle number deals the same cards');
  assert.notDeepEqual(plain(S.deal(12346, 1).tab), plain(g.tab), 'another number deals other cards');
  assert(S.valid(g) && S.deal(1, 3).draw === 3 && S.deal(1, 7).draw === 1);
  // The deal of the day: the same for everyone on a date, a new one the next day, worked out from the local date.
  const day = S.dayNumber(new Date(2026, 10, 29, 23, 59));
  assert.equal(day, S.dayNumber(new Date(2026, 10, 29, 0, 1)));
  assert.equal(day + 1, S.dayNumber(new Date(2026, 10, 30, 0, 1)));
  assert.notEqual(S.dailySeed(day), S.dailySeed(day + 1));
  assert.equal(S.name(0), 'ace of spades');
  assert.equal(S.name(51), 'king of clubs');
  assert(S.red(13) && S.red(38) && !S.red(0) && !S.red(39));

  // Hand-made tables to check each rule.
  const table = over => Object.assign({seed: 1, draw: 1, stock: [], waste: [], found: [[], [], [], []], tab: [[], [], [], [], [], [], []], down: [0, 0, 0, 0, 0, 0, 0], moves: 0, passes: 0}, over);
  const c = (r, s) => s * 13 + r - 1;  // rank 1-13, suit 0 spades, 1 hearts, 2 diamonds, 3 clubs
  // Red 6 on black 7, not on red 7 or black 8. An ace goes up first, then its 2.
  let t = table({tab: [[c(7, 0)], [c(6, 1)], [c(7, 2)], [c(1, 3)], [c(2, 3)], [], []], stock: allBut([c(7, 0), c(6, 1), c(7, 2), c(1, 3), c(2, 3)])});
  assert(S.legal(t, {k: 't', i: 1, at: 0}, {k: 't', i: 0}) && !S.legal(t, {k: 't', i: 1, at: 0}, {k: 't', i: 2}));
  assert(!S.legal(t, {k: 't', i: 4, at: 0}, {k: 'f'}), 'a 2 waits for its ace');
  assert.deepEqual(plain(S.best(t, {k: 't', i: 3, at: 0})), {k: 'f', i: 3}, 'a tapped ace goes up');
  let r = S.move(t, {k: 't', i: 3, at: 0}, {k: 'f'});
  assert(r && r.game.found[3].length === 1 && S.legal(r.game, {k: 't', i: 4, at: 0}, {k: 'f'}));
  assert.deepEqual(plain(S.best(t, {k: 't', i: 1, at: 0})), {k: 't', i: 0}, 'a tapped 6 goes onto the black 7');
  assert.equal(S.best(t, {k: 't', i: 0, at: 0}), null, 'a 7 with nowhere to go stays');
  // Only a king goes in an empty pile, and a king that starts its pile is left there.
  t = table({tab: [[c(13, 1)], [c(12, 0)], [c(5, 2)], [], [], [], []], stock: allBut([c(13, 1), c(12, 0), c(5, 2)])});
  assert(!S.legal(t, {k: 't', i: 2, at: 0}, {k: 't', i: 3}) && S.legal(t, {k: 't', i: 1, at: 0}, {k: 't', i: 0}));
  assert.equal(S.best(t, {k: 't', i: 0, at: 0}), null, 'no point moving a king from one empty spot to another');
  // A run moves together, and the card under it turns over.
  t = table({tab: [[c(3, 0), c(9, 0), c(8, 1)], [c(10, 2)], [], [], [], [], []], down: [1, 0, 0, 0, 0, 0, 0], stock: allBut([c(3, 0), c(9, 0), c(8, 1), c(10, 2)])});
  assert(S.valid(t));
  r = S.move(t, {k: 't', i: 0, at: 1}, {k: 't', i: 1});
  assert.deepEqual(plain(r.game.tab[1]), [c(10, 2), c(9, 0), c(8, 1)]);
  assert.equal(r.flipped, c(3, 0), 'the face-down 3 turns over');
  assert.equal(r.game.down[0], 0);
  assert(!S.move(t, {k: 't', i: 0, at: 0}, {k: 't', i: 1}), 'face-down cards cannot be moved');
  assert.deepEqual(plain(S.hint(t)), {from: {k: 't', i: 0, at: 1}, to: {k: 't', i: 1}}, 'the hint frees a face-down card');
  // The stock: one card at a time, or three; when it runs out, the turned cards go back in the same order.
  t = S.deal(99, 3);
  const firstThree = t.stock.slice(-3).reverse();
  let n = S.turn(t);
  assert.deepEqual(plain(n.waste), firstThree);
  while (n.stock.length) n = S.turn(n);
  assert.equal(n.waste.length, 24);
  n = S.turn(n);
  assert(n.stock.length === 24 && !n.waste.length && n.passes === 1);
  assert.deepEqual(plain(S.turn(n).waste), firstThree, 'the second time through matches the first');
  // A damaged save is refused.
  const bad = plain(S.deal(5, 1)); bad.stock.pop();
  assert(!S.valid(bad) && !S.valid(null) && !S.valid({}));
  const bad2 = plain(S.deal(5, 1)); bad2.down[3] = 9;
  assert(!S.valid(bad2));

  // Whole games, following the hints: every position stays valid, finishing puts every card up, and some deals are won.
  let wins = 0;
  for (let seed = 1; seed <= 200; seed++) {
    let g2 = S.deal(seed, seed % 2 ? 1 : 3);
    for (let k = 0; k < 3000 && !S.won(g2); k++) {
      if (S.canFinish(g2)) { while (!S.won(g2)) { const f = S.finishStep(g2); assert(f, 'finishing never stalls'); g2 = f.game; } break; }
      const h = S.hint(g2);
      if (!h || (h.turn && S.stuck(g2))) break;
      g2 = h.turn ? S.turn(g2) : S.move(g2, h.from, h.to).game;
      assert(S.valid(g2), 'a valid table after every move (deal ' + seed + ')');
    }
    if (S.won(g2)) { wins++; assert(g2.found.every((f, s) => f.length === 13 && f.every((card, i) => card === s * 13 + i))); }
  }
  assert(wins >= 5, 'following the hints wins some deals: ' + wins);
}

function allBut(used) { const u = new Set(used); return Array.from({length: 52}, (_, i) => i).filter(i => !u.has(i)); }

/* ---------- Word search ---------- */
{
  const COUNTS = /\b\d[\d,]* (bingo )?(halls?|venues?|locations?|places?|counties)\b/i;
  assert(W.THEMES.length >= 12);
  for (const t of W.THEMES) {
    assert(t.name && !COUNTS.test(t.name) && t.words.length >= 12, t.name);
    assert.equal(new Set(t.words).size, t.words.length, t.name + ': no word twice');
    for (const w of t.words) assert(/^[A-Z]{3,10}$/.test(w), t.name + ': ' + w);
    assert(t.words.filter(w => w.length <= 8).length >= 8, t.name + ': enough short words for big letters');
  }
  // A year and more of puzzles in both sizes: full grids of A to Z, the right number of words, each word exactly once,
  // forward only, and tapping either end finds it.
  const DIRS = {regular: ['0,1', '1,0', '1,1', '-1,1'], big: ['0,1', '1,0']};
  const start = S.dayNumber(new Date(2026, 10, 1));
  for (let day = start; day < start + 400; day++) for (const mode of ['regular', 'big']) {
    const p = W.make(day, mode), cfg = W.SIZES[mode];
    assert(p.size === cfg.size && p.grid.length === p.size * p.size && /^[A-Z]+$/.test(p.grid), 'grid ' + day + mode);
    assert.equal(p.words.length, cfg.words);
    assert.equal(p.theme, W.themeOf(day).name);
    for (const w of p.words) {
      const cells = W.cells(p, w);
      assert.equal(cells.map(i => p.grid[i]).join(''), w.w, 'the word is where it says');
      assert(DIRS[mode].includes(w.dr + ',' + w.dc), 'reads forward: ' + w.w);
      assert.equal(W.occurrences(p.grid, p.size, w.w), 1, 'once in the grid: ' + w.w + ' on day ' + day);
      assert.equal(W.check(p, cells[0], cells[cells.length - 1]), w);
      assert.equal(W.check(p, cells[cells.length - 1], cells[0]), w, 'either end first');
    }
    assert(p.words.every((w, k) => !k || p.words[k - 1].w < w.w), 'the list is in A to Z order');
  }
  // Everyone gets the same puzzle on the same day; the next day has another; two letters with no word between them find nothing.
  const p = W.make(start, 'regular');
  assert.deepEqual(plain(W.make(start, 'regular')), plain(p));
  assert.notEqual(W.make(start + 1, 'regular').grid, p.grid);
  assert.equal(W.check(p, 0, 0), null);
  const used = new Set(p.words.flatMap(w => [W.cells(p, w)[0], W.cells(p, w).slice(-1)[0]]));
  const lone = [...Array(p.grid.length).keys()].filter(i => !used.has(i));
  assert.equal(W.check(p, lone[0], lone[1]), null);
}
console.log('findbingo-games: ok');
