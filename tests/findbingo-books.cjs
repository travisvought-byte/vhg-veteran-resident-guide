// FindBingo.org hall books for Ohio paper bingo (findbingo.org/halls/books/, owner direction December 3, 2026): the math
// and the rules without a browser, then the page itself in a window with its own storage.
const assert = require('assert'), fs = require('fs'), path = require('path'), vm = require('vm');
const {JSDOM} = require('jsdom');
const root = path.resolve(__dirname, '..');
const B = vm.runInNewContext(fs.readFileSync(path.join(root, 'templates/findbingo/books-core.js'), 'utf8') + '\n;BOOKS');
const plain = x => JSON.parse(JSON.stringify(x));

/* ---------- Money and dates ---------- */
assert.equal(B.cents('1,234.5'), 123450);
assert.equal(B.cents('$1234.50'), 123450);
assert.equal(B.cents('.5'), 50);
assert.equal(B.cents(''), 0);
assert.equal(B.cents('-12'), -1200);
assert(isNaN(B.cents('12.345')) && isNaN(B.cents('abc')) && isNaN(B.cents('1.2.3')), 'not money');
assert.equal(B.money(123456), '$1,234.56');
assert.equal(B.money(-5), '-$0.05');
assert.equal(B.plain(123450), '1234.50');
assert.equal(B.plain(0), '');
assert.equal(B.fiscalYear('2026-11-01'), 2026);
assert.equal(B.fiscalYear('2027-10-31'), 2026);
assert.equal(B.fiscalYear('2026-10-31'), 2025);
assert.equal(B.fiscalLabel(2026), 'November 1, 2026 to October 31, 2027');
assert.equal(B.weekOf('2026-12-06'), '2026-11-30', 'weeks start on Monday');
assert.equal(B.dateLabel('2026-12-03'), 'December 3, 2026');

/* ---------- The Instant Ticket Tracker: the Attorney General's own sample totals ---------- */
// The form's example: I $15,000, J $10,900, K $1,150, L $2,950, M $4,103, N $3, O $305 with distributor fees, and
// P $21.75, which is $290 of tickets at 7.5%.
const book = B.empty();
book.org = Object.assign(book.org, {name: 'Test Post', license: '1', kind: 'veteran', landlord: 'other', tax_rate: '7.5'});
book.deals.push(
  {id: 'd1', distributor: 'Supply Co', invoice: '77', game: 'Lucky', serial: 'A1', opened: '2026-11-02', closed: '2026-11-20', ideal_gross: 1000000, ideal_prizes: 730000,
    unsold: 0, cash_prizes: 730000, noncash_prizes: 100000, cash_in_hand: 270000, cost: 19000, tax_paid: true},
  {id: 'd2', distributor: 'Supply Co', invoice: '77', game: 'Bells', serial: 'B2', opened: '2026-11-03', closed: '2026-11-25', ideal_gross: 550000, ideal_prizes: 400000,
    unsold: 50000, cash_prizes: 360000, noncash_prizes: 15000, cash_in_hand: 140300, cost: 10000, tax_paid: true},
  {id: 'd3', distributor: 'Supply Co', invoice: '78', game: 'Gold', serial: 'C3', opened: '2026-11-28', ideal_gross: 120000, ideal_prizes: 86000, cost: 11000});
book.expenses.push({id: 'e0', date: '2026-11-10', category: 'distributor_fee', payee: 'Supply Co', amount: 1500, method: 'check', check_no: '100', game: 'instant', receipt: true});
const t = B.tracker(book, '2026-11');
assert.deepEqual(t.rows.map(r => r.d.serial), ['A1', 'B2'], 'the deals taken out of play that month, in order');
assert.deepEqual(plain(t.total), {F: 1550000, G: 1130000, H: 50000, I: 1500000, J: 1090000, K: 115000, L: 295000, M: 410300, N: 300, O: 30500, P: 2175});
assert.deepEqual(t.open.map(d => d.serial), ['C3'], 'a deal still in play is listed apart');
assert.equal(B.deal(book.deals[1], 7.5).N, 300, 'cash over is M - L - K');
assert.equal(B.deal(Object.assign({}, book.deals[1], {tax_paid: false}), 7.5).P, 0, 'no sales tax column when none was paid');
const csv = B.trackerCSV(book, '2026-11').split('\r\n');
assert(csv[0].startsWith('Distributor Name/Invoice #,Name of Game,Game Serial Number,Date Put in Play,Date Removed from Play,Ideal Gross Receipts'));
assert.equal(csv[1], 'Supply Co / 77,Lucky,A1,2026-11-02,2026-11-20,10000.00,7300.00,0.00,10000.00,7300.00,1000.00,1700.00,2700.00,0.00,190.00,14.25');
assert(csv.includes(',,,,,,,,,,,,,,15.00,'.replace(/^/, 'Miscellaneous Distributor Fees')), 'the fee line');
assert(csv.includes('Totals,,,,,15500.00,11300.00,500.00,15000.00,10900.00,1150.00,2950.00,4103.00,3.00,305.00,21.75'));

/* ---------- A session: the Bingo Daily Session Summary ---------- */
const s1 = {id: 's1', date: '2026-11-06', income: {traditional: 250000, supplies: 4000}, instant: 41000, other_cash: 0, prizes: {traditional: 180000, door: 5000},
  cash_prizes: 185000, deposit: {cash: 103500, checks: 6500}, packages: [{name: 'Pack', qty: 100, price: 2500}]};
let c = B.session(s1);
assert.equal(c.A, 254000);
assert.equal(c.expected, 254000 + 41000 - 185000);
assert.equal(c.D, 110000);
assert(c.matches && c.short === 0);
c = B.session(Object.assign({}, s1, {deposit: {cash: 100000}}));
assert(!c.matches && c.short === -10000, 'short by $100');
assert.equal(B.session(Object.assign({}, s1, {cash_prizes: 999999})).cashPrizes, 185000, 'cash prizes can’t be more than the prizes');

/* ---------- Rent caps, the share for charity ---------- */
assert.equal(B.rentCap('other', 999999), 45000);
assert.equal(B.rentCap('charity', 1000000), 60000, 'charitable landlord: $600 when 45% is more');
assert.equal(B.rentCap('charity', 100000), 45000, 'charitable landlord: 45% when it is less');
assert.equal(B.rentCap('own', 100000), null);
let sh = B.charityShare('veteran', 1000000, 30000000);
assert.equal(sh.instant, 6250000 + 2500000, '25% of the first $250,000 and 50% of the rest');
assert.equal(sh.needed, 1000000 + 8750000, 'and all of traditional bingo’s net profit');
assert.equal(B.charityShare('charity', 1000000, 30000000).needed, 31000000, 'any other charity gives it all');
assert.equal(B.charityShare('veteran', -500000, -1).needed, 0, 'a loss means nothing to give');
assert.equal(B.stillToGive('veteran', {traditional: 1000, instant: 2000, needed: 3000}, 2500, 0), 500, 'gifts to others count for both parts');
assert.equal(B.stillToGive('veteran', {traditional: 1000, instant: 2000, needed: 3000}, 0, 3000), 2000, 'own purposes don’t count for instant bingo');
assert.equal(B.stillToGive('charity', {traditional: 1000, instant: 2000, needed: 3000}, 1000, 1500), 500);

/* ---------- Flags ---------- */
book.sessions.push(s1, {id: 's2', date: '2026-11-13', income: {traditional: 200000}, prizes: {traditional: 150000}, cash_prizes: 150000,
  deposit: {cash: 40000}, winners: [{amount: 60000, paper: false}, {amount: 250000, paper: true, w2g: false}, {amount: 59999}]});
book.expenses.push(
  {id: 'e1', date: '2026-11-07', category: 'rent', payee: 'Hall LLC', amount: 100000, method: 'check', check_no: '101', game: 'both', sessions: 2, receipt: true},
  {id: 'e2', date: '2026-11-08', category: 'advertising', payee: 'Paper', amount: 5000, method: 'cash', game: 'both', receipt: true},
  {id: 'e3', date: '2026-11-09', category: 'other', payee: 'Mystery', amount: 2000, method: 'check', check_no: '101', game: 'both', receipt: false});
book.deposits.push({id: 'b1', date: '2026-11-07', amount: 100000, sessions: ['s1']});
let f = B.flags(book, '2026-11-30');
const text = f.map(x => x.level + ': ' + x.text);
const has = (level, re) => assert(text.some(x => x.startsWith(level + ':') && re.test(x)), level + ' ' + re + '\n' + text.join('\n'));
has('rule', /rent.*\$500\.00 a session, over Ohio’s cap of \$450\.00/i);
has('rule', /advertising.*by check or electronic transfer/i);
has('rule', /\$600\.00 prize needs the winner’s name, address and Social Security number/);
has('rule', /\$2,500\.00 prize needs an IRS Form W-2G/);
assert(!text.some(x => /\$599\.99/.test(x)), 'nothing for a prize under $600');
has('check', /Mystery.*allowed bingo expenses/);
has('check', /Mystery.*keep the receipt/);
has('check', /Check number 101 is used 2 times/);
has('check', /December|November 13, 2026 session: its money isn’t in a recorded bank deposit/);
has('check', /November 7, 2026 deposit: \$1,000\.00 went to the bank, but its sessions’ sheets show \$1,100\.00/);
has('check', /Deal B2 \(Bells\): cash is over by \$3\.00/);
has('check', /still to give/i);
assert.equal(f[0].level, 'rule', 'rules first');
assert(f.every(x => x.go), 'every flag says where to fix it');
// Sessions a week, the November 1 inventory.
const busy = B.empty();
for (let i = 0; i < 10; i++) busy.sessions.push({id: 'w' + i, date: '2026-12-0' + (1 + (i % 6)), income: {}, prizes: {}, deposit: {}});
assert(B.flags(busy, '2026-12-03').some(x => x.level === 'rule' && /more than 9 sessions/.test(x.text)));
assert(B.flags(busy, '2026-10-20').some(x => x.level === 'due' && /November 1, 2026/.test(x.text)), 'the inventory is coming due');
busy.inventory.push({id: 'i1', date: '2026-11-01', item: 'Paper', count: '40'});
assert(!B.flags(busy, '2026-11-05').some(x => x.level === 'due'), 'counted');
assert(!B.flags(B.empty(), '2026-06-01').some(x => x.level === 'due'), 'no inventory reminder in June');

/* ---------- The year and the bank ---------- */
const y = B.yearTotals(book, 2026);
assert.equal(y.sessions.length, 2);
assert.equal(y.instProfit, 295000, 'instant bingo gross profit comes from the deals closed this year');
assert.equal(y.tradProfit, 254000 + 200000 - 185000 - 150000);
assert.equal(y.expenseTotal, 1500 + 100000 + 5000 + 2000);
assert.equal(y.net, y.tradProfit + y.instProfit - y.expenseTotal);
assert.equal(y.netT + y.netI, y.net, 'shared expenses are split, not lost or counted twice');
const l = B.ledger(Object.assign({}, book, {org: Object.assign({}, book.org, {opening_balance: 500000, opening_date: '2026-11-01'})}));
assert.equal(l.balance, 500000 + 100000 - 1500 - 100000 - 2000, 'cash payments are not in the bank account');
assert.deepEqual(plain(B.undeposited(book).map(s => s.id)), ['s2']);

/* ---------- Search: the answer or the task ---------- */
const top = q => B.search(book, q)[0];
assert.equal(top('how much rent can we pay').kind, 'answer');
assert.match(top('rent').text, /\$450 a session/);
assert.match(top('big winner').text, /\$600 or more/);
assert.match(top('can we pay the callers').text, /doesn’t allow paying anyone/);
assert.equal(top('deposit').go, 'deposit');
assert.equal(top('close out a deal').go, 'close');
assert.deepEqual(plain(B.search(book, 'B2').filter(x => x.kind === 'record').map(x => x.id)), ['d2'], 'a serial number finds its deal');
assert(B.search(book, 'mystery').some(x => x.kind === 'record' && x.id === 'e3'), 'a payee finds the bill');
assert.deepEqual(plain(B.search(book, 'the')), [], 'little words find nothing');
for (const tp of B.TOPICS) assert(!tp.task || B.TASKS.some(k => k.id === tp.task), 'every answer leads to a real task');

/* ---------- Saved books ---------- */
assert.equal(B.load(null), null);
assert.equal(B.load([1]), null);
assert.equal(B.load({v: 99}), null, 'a newer version is not opened');
assert.equal(B.load({sessions: [{date: 'x'}]}), null, 'every record needs an id');
const back = B.load(JSON.parse(JSON.stringify(book)));
assert.deepEqual(plain(back), plain(book), 'a backup opens as it was saved');
assert.deepEqual(plain(B.load({org: {name: 'X'}})).sessions, []);

/* ---------- The page ---------- */
(async () => {
  const file = path.join(root, 'bingo-site/findbingo/halls/books/index.html');
  const html = fs.readFileSync(file, 'utf8');
  assert.equal(fs.readFileSync(path.join(root, 'findbingo-site/halls/books/index.html'), 'utf8').replace(/<script async src="https:\/\/pagead2[^]*?<\/script>/, ''), html, 'the guide copy is the same page');
  assert(html.includes('<meta name="robots" content="noindex,follow">'), 'kept out of search until the owner says');
  assert(html.includes('<link rel="canonical" href="https://www.findbingo.org/halls/books/">'));
  assert(!/adsbygoogle|googlesyndication/.test(html), 'no ads on the books');
  assert(!fs.readFileSync(path.join(root, 'bingo-site/findbingo/sitemap.xml'), 'utf8').includes('/halls/books/'), 'not in the sitemap yet');
  for (const f of ['index.html', 'halls/index.html']) assert(!fs.readFileSync(path.join(root, 'bingo-site/findbingo', f), 'utf8').includes('halls/books'), f + ' doesn’t link it yet');
  assert(!/\$\s?\d[\d,.]*\s*(a|per)\s*(month|year)|price|subscription/i.test(html.replace(/<script>[^]*<\/script>/, '')), 'no prices on the page');
  const doc0 = new JSDOM(html).window.document;
  assert.equal(doc0.querySelector('h1').textContent, 'Bingo hall books');
  assert(doc0.querySelector('footer a[href="../../privacy/"]') && doc0.querySelector('.brand a[href="../../halls/"]'), 'links climb two folders');
  assert(doc0.querySelector('noscript'));

  const FIXED = [2026, 11, 20, 10, 0];  // December 20, 2026
  const open = (saved = {}) => {
    const dom = new JSDOM(html, {url: 'https://www.findbingo.org/halls/books/', runScripts: 'dangerously', pretendToBeVisual: true, beforeParse(w) {
      const RealDate = w.Date;
      w.Date = class extends RealDate { constructor(...a) { super(...(a.length ? a : FIXED)); } static now() { return new RealDate(...FIXED).getTime(); } };
      for (const [k, v] of Object.entries(saved)) w.localStorage.setItem(k, JSON.stringify(v));
      w.print = () => { w.printed = true; };
    }});
    return dom.window;
  };
  const wait = () => new Promise(r => setTimeout(r, 20));
  let w = open(), d = w.document;
  const $ = id => d.getElementById(id);
  const click = el => { assert(el, 'button is there'); el.click(); return wait(); };
  const goBtn = (go, id) => d.querySelector(`#bk-view button[data-go="${go}"]` + (id ? `[data-id="${id}"]` : ''));
  const type = (id, v) => { const e = $(id); assert(e, id); e.value = v; e.dispatchEvent(new w.Event('input', {bubbles: true})); };
  const submit = () => { $('bk-form').dispatchEvent(new w.Event('submit', {bubbles: true, cancelable: true})); return wait(); };

  // The start: one question, a search and the usual tasks.
  assert.equal($('bk-h').textContent, 'What do you want to do?');
  assert.equal(d.querySelectorAll('.bk-tasks button[data-go]').length, B.TASKS.length);
  assert.equal(d.querySelector('label[for="bk-q"]').textContent, 'Type a task or a question');
  type('bk-q', 'rent');
  d.getElementById('bk-search').dispatchEvent(new w.Event('submit', {bubbles: true, cancelable: true}));
  await wait();
  assert.match($('bk-results').textContent, /\$450 a session/, 'a question gets its answer');
  await click(d.querySelector('#bk-results button[data-go="expense"]'));
  assert.equal($('bk-h').textContent, 'Pay a bill', 'and the answer leads to the task');
  assert.equal(d.activeElement, $('bk-h'), 'focus moves to the new screen’s heading');
  // Every box has a label.
  for (const el of d.querySelectorAll('#bk-view input, #bk-view select')) assert(el.closest('label') || d.querySelector(`label[for="${el.id}"]`), el.id + ' has a label');
  // A bill with no amount is held back and says why.
  await submit();
  assert(!$('bk-errors').hidden && /Amount: type what was paid/.test($('bk-errors').textContent));
  assert.equal($('e-amt').getAttribute('aria-invalid'), 'true');
  assert.equal(d.activeElement, $('bk-errors'));
  type('e-amt', '45.10'); type('e-payee', 'Dauber Barn'); $('e-receipt').checked = true;
  await submit();
  assert.match($('bk-msg').textContent, /Saved \$45\.10 to Dauber Barn/);
  let saved = JSON.parse(w.localStorage.getItem('fb-books'));
  assert.equal(saved.expenses.length, 1);
  assert.equal(saved.expenses[0].amount, 4510);

  // A session: the summary checks the deposit as you type.
  await click(goBtn('session'));
  assert.equal($('s-date').value, '2026-12-20');
  type('s-in-traditional', '2500'); type('s-inst', '410'); type('s-pr-traditional', '1800'); type('s-cashpr', '1800');
  type('s-dep-cash', '1000');
  assert.match($('s-sum').textContent, /Should go to the bank\$1,110\.00/);
  assert.match($('s-sum').textContent, /short by \$110\.00/);
  type('s-dep-checks', '110');
  assert.match($('s-sum').textContent, /✓ The deposit matches/);
  await click($('s-add-winner'));
  const wIn = d.querySelectorAll('.bk-winner input');
  wIn[0].value = '600';
  await submit();
  assert.match($('bk-msg').textContent, /Saved the December 20, 2026 session/);
  assert.match(d.querySelector('.bk-attn').textContent, /Against the rules: 1/, 'the start says a rule needs attention');
  await click(goBtn('flags'));
  assert.match(d.querySelector('.bk-lv-rule').textContent, /Against Ohio’s rules: December 20, 2026 session: a \$600\.00 prize needs/);
  await click(d.querySelector('.bk-lv-rule button[data-go="session"]'));
  assert.equal($('bk-h').textContent, 'Fix a session');
  assert.equal($('s-in-traditional').value, '2500.00', 'the session opens as saved');
  d.querySelectorAll('.bk-winner input')[1].checked = true;
  await submit();
  assert(!d.querySelector('.bk-attn') || !/Against the rules/.test(d.querySelector('.bk-attn').textContent), 'fixed');

  // A deal in play, then closed out.
  await click(goBtn('deal'));
  type('d-serial', 'ZZ-1'); type('d-game', 'Sevens'); type('d-inv', '9'); type('d-ideal', '1000'); type('d-idealpr', '720'); type('d-cost', '95');
  await submit();
  assert.match($('bk-msg').textContent, /Deal ZZ-1 is in play/);
  await click(goBtn('deal'));
  type('d-serial', 'ZZ-1'); type('d-opened', '2026-12-01');
  await submit();
  assert.match($('bk-errors').textContent, /already entered/, 'one serial number, one deal');
  await click(goBtn('start'));
  await click(goBtn('close'));
  const dealId = JSON.parse(w.localStorage.getItem('fb-books')).deals[0].id;
  await click(goBtn('close', dealId));
  assert.equal($('bk-h').textContent, 'Close out a deal');
  type('d-unsold', '50'); type('d-cashpr', '650'); type('d-noncash', '25'); type('d-hand', '280');
  assert.match($('d-sum').textContent, /Gross profit \(L = I − J − K\)\$275\.00/);
  assert.match($('d-sum').textContent, /The cash is short by \$20\.00/);
  type('d-hand', '300');
  assert.match($('d-sum').textContent, /✓ The cash comes out even/);
  await submit();
  assert.match($('bk-msg').textContent, /Closed out deal ZZ-1: gross profit \$275\.00\./);

  // The tracker and the year.
  await click(goBtn('tracker'));
  assert.equal(d.querySelectorAll('.bk-wide tbody tr').length, 1);
  assert.match(d.querySelector('.bk-wide tfoot').textContent, /\$275\.00/);
  assert.equal(d.querySelector('.bk-wide').getAttribute('tabindex'), '0', 'a wide table scrolls with the keyboard');
  await click(d.querySelector('button[data-act="print"]'));
  assert(w.printed);
  await click(goBtn('start'));
  await click(goBtn('year'));
  assert.match($('bk-view').textContent, /November 1, 2026 to October 31, 2027/);
  type('i-item', 'Paper, 6-on'); type('i-count', '40');
  $('bk-inv').dispatchEvent(new w.Event('submit', {bubbles: true, cancelable: true}));
  await wait();
  assert.match(d.querySelector('.bk-inv').textContent, /Paper, 6-on: 40/);

  // Find or fix: deleting takes two taps.
  await click(goBtn('start'));
  await click(goBtn('records'));
  const del = d.querySelector('button[data-act="del"][data-list="expenses"]');
  await click(del);
  assert.equal(del.textContent, 'Yes, delete it');
  assert.equal(JSON.parse(w.localStorage.getItem('fb-books')).expenses.length, 1, 'not yet');
  await click(del);
  assert.equal(JSON.parse(w.localStorage.getItem('fb-books')).expenses.length, 0, 'deleted on the second tap');

  // Sample numbers, to look around, and clearing them.
  w = open(); d = w.document;
  await click(goBtn('sample'));
  assert.match($('bk-msg').textContent, /made-up hall/);
  assert.match(d.querySelector('.bk-remind').textContent, /You’re looking at sample numbers/);
  await click(goBtn('flags'));
  assert(d.querySelectorAll('.bk-lv-rule').length >= 2, 'the sample shows rules being broken: a cash bill and a big prize');
  await click(goBtn('start'));
  await click(goBtn('bank'));
  assert.match($('bk-view').textContent, /Balance by these books/);
  await click(goBtn('start'));
  await click(goBtn('clear-sample'));
  assert.equal(JSON.parse(w.localStorage.getItem('fb-books')).sessions.length, 0);
  assert(!d.querySelector('.bk-attn'), 'empty books ask nothing');

  // A saved book opens where it was left; a deep link opens its screen.
  w = open({'fb-books': back}); d = w.document;
  assert.match(d.querySelector('.bk-org').textContent, /Test Post/);
  w.location.hash = '#tracker=2026-11';
  await wait();
  assert.equal(d.querySelectorAll('.bk-wide tbody tr').length, 3, 'two deals and the fee line');
  console.log('findbingo-books: all checks passed');
})().catch(e => { console.error(e); process.exit(1); });
