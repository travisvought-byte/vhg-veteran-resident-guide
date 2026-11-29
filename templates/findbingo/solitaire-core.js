/* FindBingo.org solitaire (findbingo.org/solitaire/, November 29, 2026): Klondike's rules as plain functions with no
   page code, so tests/findbingo-games.cjs can deal and play whole games. solitaire.js draws the table and handles taps.
   A game is plain data, saved on the device as it is:
     stock, waste: card lists, the top card last. found: four piles, one for each suit, in SUITS order.
     tab: seven piles, top card last; down[i]: how many of pile i's cards (from the bottom) are face down.
   A card is a number 0-51: suit = floor(card / 13), rank = card % 13 + 1 (1 ace ... 13 king).
   A place is {k: 'w'} the waste's top card, {k: 'f', i} a foundation, or {k: 't', i, at} pile i from card `at` up. */
const SOL=(function(){
const SUITS = ['spades', 'hearts', 'diamonds', 'clubs'];
const SYMBOLS = ['♠', '♥', '♦', '♣'];
const RANKS = ['', 'ace', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'jack', 'queen', 'king'];
const SHORT = ['', 'A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K'];
const suit = c => Math.floor(c / 13), rank = c => c % 13 + 1, red = c => suit(c) === 1 || suit(c) === 2;
const name = c => RANKS[rank(c)] + ' of ' + SUITS[suit(c)];
const top = a => a[a.length - 1];

function mulberry32(a) {
  return function () {
    a |= 0; a = a + 0x6D2B79F5 | 0;
    let t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}

// The local calendar day as a number (days since January 1, 1970), so the deal of the day changes at the player's midnight.
function dayNumber(d) { return Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5); }
// The deal of the day's shuffle number: the same for everyone on the same date.
function dailySeed(day) { return Math.imul(day + 7919, 2654435761) >>> 0; }

function deal(seed, draw) {
  const rnd = mulberry32(seed >>> 0), deck = Array.from({length: 52}, (_, i) => i);
  for (let i = 51; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); const t = deck[i]; deck[i] = deck[j]; deck[j] = t; }
  const tab = [], down = [];
  for (let i = 0; i < 7; i++) { tab.push(deck.splice(0, i + 1)); down.push(i); }
  return {seed: seed >>> 0, draw: draw === 3 ? 3 : 1, stock: deck, waste: [], found: [[], [], [], []], tab, down, moves: 0, passes: 0};
}

const copy = g => JSON.parse(JSON.stringify(g));

// A saved game is checked before it is used, so a damaged save starts a fresh deal instead of a broken table.
function valid(g) {
  try {
    if (!g || (g.draw !== 1 && g.draw !== 3) || !Array.isArray(g.stock) || !Array.isArray(g.waste)) return false;
    if (!Array.isArray(g.found) || g.found.length !== 4 || !Array.isArray(g.tab) || g.tab.length !== 7 || !Array.isArray(g.down) || g.down.length !== 7) return false;
    const all = [...g.stock, ...g.waste, ...g.found.flat(), ...g.tab.flat()];
    if (all.length !== 52 || new Set(all).size !== 52 || !all.every(c => Number.isInteger(c) && c >= 0 && c < 52)) return false;
    for (let s = 0; s < 4; s++) if (!g.found[s].every((c, k) => suit(c) === s && rank(c) === k + 1)) return false;
    for (let i = 0; i < 7; i++) {
      const p = g.tab[i], d = g.down[i];
      if (!Number.isInteger(d) || d < 0 || (p.length ? d >= p.length : d !== 0)) return false;
      for (let k = d + 1; k < p.length; k++) if (red(p[k]) === red(p[k - 1]) || rank(p[k]) !== rank(p[k - 1]) - 1) return false;
    }
    return Number.isInteger(g.moves) && Number.isInteger(g.passes);
  } catch (e) { return false; }
}

function fitsFound(g, c) { return g.found[suit(c)].length === rank(c) - 1; }
function fitsTab(g, c, i) {
  const p = g.tab[i];
  if (!p.length) return rank(c) === 13;
  const t = top(p);
  return red(t) !== red(c) && rank(t) === rank(c) + 1;
}

// The cards a place holds: one card from the waste or a foundation, or a face-up run from a pile.
function cards(g, from) {
  if (!from) return [];
  if (from.k === 'w') return g.waste.length ? [top(g.waste)] : [];
  if (from.k === 'f') { const f = g.found[from.i]; return f && f.length ? [top(f)] : []; }
  if (from.k === 't') {
    const p = g.tab[from.i];
    return p && from.at >= g.down[from.i] && from.at < p.length ? p.slice(from.at) : [];
  }
  return [];
}

function legal(g, from, to) {
  const cs = cards(g, from);
  if (!cs.length || !to) return false;
  if (to.k === 'f') return cs.length === 1 && from.k !== 'f' && fitsFound(g, cs[0]) && (to.i === undefined || to.i === suit(cs[0]));
  if (to.k === 't') return to.i >= 0 && to.i < 7 && !(from.k === 't' && from.i === to.i) && fitsTab(g, cs[0], to.i);
  return false;
}

// Turn over the top card of pile i when the cards on it have gone. Returns that card, or -1.
function flip(n, i) {
  const p = n.tab[i];
  if (p.length && n.down[i] >= p.length) { n.down[i] = p.length - 1; return top(p); }
  if (!p.length) n.down[i] = 0;
  return -1;
}

// Move cards; returns {game, cards, flipped} for the new game, or null when the move is not allowed.
function move(g, from, to) {
  if (!legal(g, from, to)) return null;
  const n = copy(g), cs = cards(n, from);
  if (from.k === 'w') n.waste.pop(); else if (from.k === 'f') n.found[from.i].pop(); else n.tab[from.i].splice(from.at);
  if (to.k === 'f') n.found[suit(cs[0])].push(cs[0]); else n.tab[to.i].push(...cs);
  const flipped = from.k === 't' ? flip(n, from.i) : -1;
  n.moves++;
  return {game: n, cards: cs, flipped};
}

// The stock: turn over one card (or three), or put the waste back when the stock is empty. As many times through as you like.
function turn(g) {
  if (!g.stock.length && !g.waste.length) return null;
  const n = copy(g);
  if (!n.stock.length) { n.stock = n.waste.reverse(); n.waste = []; n.passes++; }
  else for (let k = 0; k < n.draw && n.stock.length; k++) n.waste.push(n.stock.pop());
  n.moves++;
  return n;
}

// Where a tapped card goes: up to its foundation first, then onto a pile, looking rightward from its own pile.
// A pile with cards comes before an empty one, and a king that already starts its pile stays put.
function best(g, from) {
  const cs = cards(g, from);
  if (!cs.length) return null;
  if (cs.length === 1 && from.k !== 'f' && fitsFound(g, cs[0])) return {k: 'f', i: suit(cs[0])};
  let empty = null;
  for (let d = 1; d <= 7; d++) {
    const i = from.k === 't' ? (from.i + d) % 7 : d - 1;
    if (from.k === 't' && i === from.i) continue;
    if (!fitsTab(g, cs[0], i)) continue;
    if (g.tab[i].length) return {k: 't', i};
    if (empty === null) empty = i;
  }
  if (empty !== null && !(from.k === 't' && from.at === 0)) return {k: 't', i: empty};
  return null;
}

// A suggestion: a card up to its foundation, a run that frees a face-down card, a king to an empty pile,
// the waste's card onto a pile, or else turn the stock. null when there is nothing left to try.
function hint(g) {
  const tops = [{k: 'w'}];
  for (let i = 0; i < 7; i++) if (g.tab[i].length) tops.push({k: 't', i, at: g.tab[i].length - 1});
  for (const f of tops) { const cs = cards(g, f); if (cs.length && fitsFound(g, cs[0])) return {from: f, to: {k: 'f', i: suit(cs[0])}}; }
  for (let i = 0; i < 7; i++) {
    const at = g.down[i], p = g.tab[i];
    if (!p.length || at === 0) continue;
    for (let j = 0; j < 7; j++) if (j !== i && fitsTab(g, p[at], j) && (g.tab[j].length || rank(p[at]) === 13)) return {from: {k: 't', i, at}, to: {k: 't', i: j}};
  }
  if (g.waste.length) { const to = best(g, {k: 'w'}); if (to) return {from: {k: 'w'}, to}; }
  if (g.stock.length || g.waste.length) return {turn: true};
  return null;
}

// True when no card can go anywhere useful, even after going all the way through the stock.
function stuck(g) {
  const h = hint(g);
  if (!h) return true;
  if (!h.turn) return false;
  let n = g;
  const turns = Math.ceil((g.stock.length + g.waste.length) / g.draw) + 2;
  for (let k = 0; k < turns * 2; k++) {
    n = turn(n);
    if (!n) return true;
    if (n.waste.length && best(n, {k: 'w'})) return false;
  }
  return true;
}

function won(g) { return g.found.every(f => f.length === 13); }
// Every card is face up and the stock is used up, so the rest can go up by itself.
function canFinish(g) { return !won(g) && !g.stock.length && !g.waste.length && g.down.every(d => d === 0); }
// One step of finishing: the lowest card that can go up to its foundation (it is always on top of a pile).
function finishStep(g) {
  let from = null;
  for (let i = 0; i < 7; i++) {
    const p = g.tab[i];
    if (p.length && fitsFound(g, top(p)) && (!from || rank(top(p)) < rank(top(g.tab[from.i])))) from = {k: 't', i, at: p.length - 1};
  }
  return from ? move(g, from, {k: 'f'}) : null;
}

return {SUITS, SYMBOLS, RANKS, SHORT, suit, rank, red, name, top, dayNumber, dailySeed, deal, valid, cards, legal, move, turn, best, hint, stuck, won, canFinish, finishStep, fitsFound, fitsTab};
})();
if (typeof module !== 'undefined') module.exports = SOL;
