/* FindBingo.org daily word search (findbingo.org/word-search/, November 29, 2026): the puzzle maker as plain functions with
   no page code, so tests/findbingo-games.cjs can check a year of puzzles. wordsearch.js draws the grid and handles taps.
   One puzzle a day for everyone, made from the date: a theme, and words that read forward only (across, down and, in
   the regular size, on the two downhill and uphill diagonals). Nothing is spelled backward, and every word is in the
   grid exactly once. Two sizes: regular (10 by 10, eight words) and big letters (8 by 8, six words, across and down). */
const WS=(function(){
const SIZES = {
  regular: {size: 10, words: 8, dirs: [[0, 1], [1, 0], [1, 1], [-1, 1]]},
  big: {size: 8, words: 6, dirs: [[0, 1], [1, 0]]}
};
// Themes, one a day in turn. Words are 3 to 10 letters, A to Z only.
const THEMES = [
  ['At the bingo hall', 'BINGO DAUBER CALLER JACKPOT COVERALL PATTERN CARDS BALLS LUCKY WINNER PAPER CORNERS BLACKOUT SESSION FLASHBOARD SPECIALS'],
  ['In the garden', 'TOMATO BASIL CARROT PEPPER ONION SQUASH TULIP DAISY RAKE HOSE SEEDS BEANS LETTUCE GARLIC ZINNIA TROWEL'],
  ['In the kitchen', 'SKILLET KETTLE LADLE WHISK SPATULA OVEN TOASTER APRON MIXER COLANDER PITCHER TEAPOT PLATTER SPOON GRATER ROLLINGPIN'],
  ['Backyard birds', 'ROBIN CARDINAL BLUEJAY SPARROW WREN FINCH CHICKADEE NUTHATCH JUNCO ORIOLE BLUEBIRD STARLING DOVE GOLDFINCH WARBLER TITMOUSE'],
  ['Weather', 'SUNNY CLOUDY RAIN SNOW SLEET THUNDER BREEZE FOG FROST HAIL RAINBOW DRIZZLE STORM WINDY HUMID BLIZZARD'],
  ['Card games', 'SOLITAIRE EUCHRE RUMMY POKER BRIDGE HEARTS SPADES CRIBBAGE CANASTA PINOCHLE BLACKJACK SLAPJACK OLDMAID GOFISH SPOONS WAR'],
  ['The band', 'TRUMPET DRUMS FLUTE TUBA CLARINET PIANO GUITAR VIOLIN BANJO HARP CELLO BUGLE OBOE TROMBONE FIDDLE ORGAN'],
  ['Road trip', 'ROADMAP MOTEL DINER HIGHWAY EXIT BRIDGE TUNNEL GASOLINE PICNIC SNACKS POSTCARD SUITCASE CAMERA SCENIC ROUTE DETOUR'],
  ['Gone fishing', 'BOBBER WORMS BAIT REEL HOOK LURE TACKLE BASS TROUT WALLEYE PERCH CATFISH BLUEGILL CANOE DOCK NETS'],
  ['The sewing room', 'NEEDLE THREAD BUTTON THIMBLE BOBBIN QUILT FABRIC ZIPPER HEMLINE SEAM YARN SCISSORS PINCUSHION LACE SPOOL TAPE'],
  ['The Great Lakes', 'ERIE HURON ONTARIO MICHIGAN SUPERIOR LIGHTHOUSE FREIGHTER SHORE PIER DUNES ISLAND HARBOR BEACH FERRY GULLS WAVES'],
  ['Honoring veterans', 'FLAG SALUTE HONOR SERVICE ARMY NAVY MARINES AIRFORCE COASTGUARD MEDAL PARADE LEGION VETERAN UNIFORM BUGLER TAPS'],
  ['Breakfast', 'PANCAKES WAFFLES BACON EGGS TOAST OATMEAL COFFEE JUICE SAUSAGE GRITS MUFFIN BAGEL SYRUP BUTTER CEREAL OMELET'],
  ['A cozy winter', 'MITTENS SCARF SLED SNOWMAN COCOA FIREPLACE BLANKET ICICLE SKATES CANDLE COOKIES WREATH SNOWFLAKE CHIMNEY SLIPPERS SOUP'],
  ['At the ballpark', 'PITCHER CATCHER BATTER UMPIRE INNING HOMERUN BULLPEN DUGOUT PEANUTS BASES GLOVE STRIKE BUNT OUTFIELD SCOREBOARD FANS'],
  ['On the farm', 'TRACTOR BARN SILO HAYLOFT ROOSTER CHICKENS COWS PIGLET PASTURE ORCHARD FENCE CORNFIELD PUMPKIN WAGON GOATS SHEEP']
].map(([name, words]) => ({name, words: words.split(' ')}));

function mulberry32(a) {
  return function () {
    a |= 0; a = a + 0x6D2B79F5 | 0;
    let t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
// The local calendar day as a number (days since January 1, 1970): a new puzzle at the player's own midnight.
function dayNumber(d) { return Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5); }
function themeOf(day) { return THEMES[((day % THEMES.length) + THEMES.length) % THEMES.length]; }
function shuffle(a, rnd) { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); const t = a[i]; a[i] = a[j]; a[j] = t; } return a; }

// How many times a word reads in the grid, in any of the eight directions, forward or backward.
function occurrences(grid, size, w) {
  let n = 0;
  for (let r = 0; r < size; r++) for (let c = 0; c < size; c++) for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
    if (!dr && !dc) continue;
    let k = 0;
    while (k < w.length) {
      const rr = r + dr * k, cc = c + dc * k;
      if (rr < 0 || cc < 0 || rr >= size || cc >= size || grid[rr * size + cc] !== w[k]) break;
      k++;
    }
    if (k === w.length) n++;
  }
  return w.length > 1 && w === w.split('').reverse().join('') ? n / 2 : n;
}

function make(day, mode) {
  const cfg = SIZES[mode] || SIZES.regular, size = cfg.size, theme = themeOf(day);
  const rnd = mulberry32((Math.imul(day + 101, 2654435761) ^ (mode === 'big' ? 0x5bd1e995 : 0)) >>> 0);
  for (let attempt = 0; attempt < 200; attempt++) {
    // Pick the words: none inside another, longest placed first.
    const chosen = [];
    for (const w of shuffle(theme.words, rnd)) {
      if (chosen.length === cfg.words) break;
      if (w.length > size || chosen.some(x => x.includes(w) || w.includes(x))) continue;
      chosen.push(w);
    }
    if (chosen.length < cfg.words) break;  // the theme has too few short words for this size
    chosen.sort((a, b) => b.length - a.length);
    const grid = Array(size * size).fill(''), placed = [];
    for (const w of chosen) {
      let spot = null;
      for (let tries = 0; tries < 300 && !spot; tries++) {
        const [dr, dc] = cfg.dirs[Math.floor(rnd() * cfg.dirs.length)];
        const r = Math.floor(rnd() * size), c = Math.floor(rnd() * size);
        const er = r + dr * (w.length - 1), ec = c + dc * (w.length - 1);
        if (er < 0 || er >= size || ec < 0 || ec >= size) continue;
        let ok = true;
        for (let k = 0; k < w.length && ok; k++) { const v = grid[(r + dr * k) * size + c + dc * k]; ok = !v || v === w[k]; }
        if (ok) spot = {w, r, c, dr, dc};
      }
      if (!spot) break;
      for (let k = 0; k < w.length; k++) grid[(spot.r + spot.dr * k) * size + spot.c + spot.dc * k] = w[k];
      placed.push(spot);
    }
    if (placed.length < cfg.words) continue;
    // Fill the rest with letters from the day's own words, so nothing stands out.
    const letters = chosen.join('');
    for (let i = 0; i < grid.length; i++) if (!grid[i]) grid[i] = letters[Math.floor(rnd() * letters.length)];
    if (!placed.every(p => occurrences(grid, size, p.w) === 1)) continue;
    placed.sort((a, b) => a.w < b.w ? -1 : 1);
    return {day, mode: mode === 'big' ? 'big' : 'regular', size, theme: theme.name, grid: grid.join(''), words: placed};
  }
  throw new Error('No puzzle for day ' + day + ' (' + mode + ')');
}

// The cells a word covers, as indexes into the grid.
function cells(p, w) { return Array.from({length: w.w.length}, (_, k) => (w.r + w.dr * k) * p.size + w.c + w.dc * k); }
// The word that starts at one tapped letter and ends at the other (either way round), or null.
function check(p, a, b) {
  for (const w of p.words) {
    const cs = cells(p, w), s = cs[0], e = cs[cs.length - 1];
    if ((a === s && b === e) || (a === e && b === s)) return w;
  }
  return null;
}

return {SIZES, THEMES, dayNumber, themeOf, make, cells, check, occurrences};
})();
if (typeof module !== 'undefined') module.exports = WS;
