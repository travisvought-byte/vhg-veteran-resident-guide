/* FindBingo.org hall books, Ohio paper bingo (findbingo.org/halls/books/, owner direction December 3, 2026: "Build it",
   "what do you want to do, or search and take you to the proper answer, or the workflow"). The math and the Ohio rules
   as plain functions with no page code, so tests/findbingo-books.cjs can check them; books.js draws the page.
   Paper bingo only: traditional bingo and paper instant tickets. Electronic instant bingo is a licensed, lab-tested
   system in Ohio and is left out on purpose.
   Sources, as read December 3, 2026: Ohio Revised Code 2915.01, 2915.09, 2915.10 and 2915.101; Ohio Administrative Code
   109:1-4; the Attorney General's Instant Ticket Tracker (Rev. 7/26) and Bingo Daily Session Summary.
   Money is kept in whole cents. Dates are 'YYYY-MM-DD' strings. A book is plain data, saved on the hall's own device:
     org: the hall's settings. sessions, deals, expenses, deposits, gifts, inventory: lists of records, each with an id. */
const BOOKS=(function(){
'use strict';
const VERSION = 1;

/* ---------- Money and dates ---------- */
// Typed money to cents: '1,234.5' or '$1234.50' is 123450, blank is 0, anything else is NaN.
function cents(v) {
  const s = String(v == null ? '' : v).replace(/[$,\s]/g, '');
  if (s === '') return 0;
  if (!/^-?(\d+(\.\d{0,2})?|\.\d{1,2})$/.test(s)) return NaN;
  const neg = s[0] === '-', [w, f = ''] = s.replace('-', '').split('.');
  const c = Number(w || 0) * 100 + Number((f + '00').slice(0, 2));
  return neg ? -c : c;
}
function money(c) {
  const n = Math.abs(Math.round(c || 0)), d = String(Math.floor(n / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  return (c < 0 ? '-' : '') + '$' + d + '.' + String(n % 100).padStart(2, '0');
}
// Cents back to what goes in a box: 123450 is '1234.50', 0 is ''.
function plain(c) { return c ? (c < 0 ? '-' : '') + Math.floor(Math.abs(c) / 100) + '.' + String(Math.abs(c) % 100).padStart(2, '0') : ''; }
const sum = (list, f) => list.reduce((t, x) => t + ((f ? f(x) : x) || 0), 0);
const iso = d => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
const validDate = s => /^\d{4}-\d{2}-\d{2}$/.test(s || '') && !isNaN(Date.parse(s + 'T12:00:00Z'));
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
function dateLabel(s) { return validDate(s) ? `${MONTHS[+s.slice(5, 7) - 1]} ${+s.slice(8, 10)}, ${s.slice(0, 4)}` : ''; }
function monthLabel(m) { return `${MONTHS[+m.slice(5, 7) - 1]} ${m.slice(0, 4)}`; }
function addDays(s, n) { const d = new Date(s + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); }
// Ohio's bingo year runs November 1 to October 31. A year is named by the year it starts in.
function fiscalYear(s) { const y = +s.slice(0, 4); return +s.slice(5, 7) >= 11 ? y : y - 1; }
function fiscalRange(y) { return [`${y}-11-01`, `${y + 1}-10-31`]; }
function fiscalLabel(y) { return `November 1, ${y} to October 31, ${y + 1}`; }
const inRange = (d, [a, b]) => d >= a && d <= b;
// Monday of the week a date falls in, for counting sessions per week.
function weekOf(s) { const d = new Date(s + 'T12:00:00Z'); return addDays(s, -((d.getUTCDay() + 6) % 7)); }
let idCount = 0;
function newId(prefix) { return prefix + Date.now().toString(36) + (idCount++).toString(36) + Math.floor(Math.random() * 1296).toString(36); }

/* ---------- The book ---------- */
const KINDS = {
  veteran: 'Veteran organization', fraternal: 'Fraternal organization', sporting: 'Sporting organization',
  charity: 'Other charitable organization (church, school, nonprofit)'};
const LANDLORDS = {own: 'We own the hall or use it free', charity: 'Another charitable organization rents it to us', other: 'Someone else rents it to us'};
function empty() {
  return {v: VERSION, org: {name: '', license: '', ein: '', kind: 'veteran', landlord: 'own', tax_rate: '', preparer: '', role: '',
    opening_balance: 0, opening_date: ''}, sessions: [], deals: [], expenses: [], deposits: [], gifts: [], inventory: []};
}
const LISTS = ['sessions', 'deals', 'expenses', 'deposits', 'gifts', 'inventory'];
// A saved or imported book, checked and filled out, or null when it is not a book.
function load(data) {
  if (!data || typeof data !== 'object' || Array.isArray(data) || (data.v != null && data.v > VERSION)) return null;
  const b = empty();
  if (data.org && typeof data.org === 'object') for (const k of Object.keys(b.org)) if (data.org[k] != null) b.org[k] = data.org[k];
  for (const k of LISTS) {
    if (data[k] == null) continue;
    if (!Array.isArray(data[k]) || data[k].some(r => !r || typeof r !== 'object' || typeof r.id !== 'string')) return null;
    b[k] = data[k];
  }
  return b;
}
function taxPct(org) { const n = parseFloat(org.tax_rate); return isFinite(n) && n >= 0 && n < 20 ? n : 0; }
const VFS = k => k === 'veteran' || k === 'fraternal' || k === 'sporting';

/* ---------- One session: the Attorney General's Bingo Daily Session Summary ---------- */
const INCOME = [['traditional', 'Traditional bingo (Type I)'], ['raffles', 'Raffles'], ['supplies', 'Supplies sold (daubers and the like)'],
  ['aid_rental', 'Electronic bingo aid rental'], ['gift_cards', 'Gift cards and promotions'], ['cookie_jar', 'Cookie jar'],
  ['startup', 'Start-up cash back'], ['other', 'Other income']];
const PRIZES = [['traditional', 'Traditional bingo prizes'], ['raffle', 'Raffle prizes'], ['door', 'Door prizes'],
  ['cookie_jar', 'Cookie jar prizes'], ['other', 'Other prizes']];
function session(s) {
  const inc = s.income || {}, pr = s.prizes || {}, dep = s.deposit || {};
  const A = sum(INCOME, ([k]) => inc[k] || 0), B = s.instant || 0, C = s.other_cash || 0;
  const prizes = sum(PRIZES, ([k]) => pr[k] || 0), cashPrizes = Math.min(prizes, s.cash_prizes || 0);
  const D = (dep.cash || 0) + (dep.checks || 0) + (dep.cards || 0);
  const expected = A + B + C - cashPrizes;
  const packages = sum(s.packages || [], p => (p.qty || 0) * (p.price || 0));
  const con = s.concession || {};
  return {A, B, C, D, prizes, cashPrizes, expected, short: D - expected, matches: D === expected, packages,
    concession: (con.rev || 0) - (con.exp || 0), grossProfit: A - prizes};
}

/* ---------- One deal: the Attorney General's Instant Ticket Tracker, columns A to P ---------- */
// F ideal gross receipts, G ideal cash prizes, H value of unsold tickets, J cash prizes paid, K cost of non-cash prizes,
// M cash in hand, O cost of the tickets. I = F - H, L = I - J - K, N = M - L - K, P = O times the county rate when tax was paid.
function deal(d, pct) {
  const F = d.ideal_gross || 0, G = d.ideal_prizes || 0, H = d.unsold || 0, J = d.cash_prizes || 0, K = d.noncash_prizes || 0;
  const M = d.cash_in_hand || 0, O = d.cost || 0;
  const I = F - H, L = I - J - K, N = M - L - K, P = d.tax_paid ? Math.round(O * (pct || 0) / 100) : 0;
  return {F, G, H, I, J, K, L, M, N, O, P, open: !d.closed};
}
// The tracker for a month ('YYYY-MM'): the deals taken out of play that month, with the totals the form asks for.
// Distributor fees paid that month go on their own line at the foot of column O, untaxed, as the form shows.
const TRACK_COLS = ['F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P'];
function tracker(book, month) {
  const pct = taxPct(book.org);
  const rows = book.deals.filter(d => d.closed && d.closed.slice(0, 7) === month)
    .sort((a, b) => a.closed.localeCompare(b.closed) || (a.serial || '').localeCompare(b.serial || '')).map(d => ({d, c: deal(d, pct)}));
  const fees = sum(book.expenses.filter(e => e.category === 'distributor_fee' && (e.date || '').slice(0, 7) === month), e => e.amount);
  const total = {};
  for (const k of TRACK_COLS) total[k] = sum(rows, r => r.c[k]);
  total.O += fees;
  const open = book.deals.filter(d => !d.closed && d.opened && d.opened.slice(0, 7) <= month);
  return {month, rows, fees, total, open};
}
const csvCell = v => /[",\n]/.test(String(v)) ? '"' + String(v).replace(/"/g, '""') + '"' : String(v);
function trackerCSV(book, month) {
  const t = tracker(book, month), m = c => plain(c) || '0.00';
  const lines = [['Distributor Name/Invoice #', 'Name of Game', 'Game Serial Number', 'Date Put in Play', 'Date Removed from Play',
    'Ideal Gross Receipts', 'Ideal Cash Prizes', 'Total Value Unsold Tickets', 'Modified Gross Receipts', 'Total Cash Prizes Paid',
    'Total Cost of Non-Cash Prizes Paid', 'Gross Profit', 'Cash in Hand', 'Cash Over or Short', 'Cost of Tickets Per Deal', 'Sales Tax Paid']];
  for (const {d, c} of t.rows) lines.push([[d.distributor, d.invoice].filter(Boolean).join(' / '), d.game, d.serial, d.opened, d.closed, ...TRACK_COLS.map(k => m(c[k]))]);
  if (t.fees) lines.push(['Miscellaneous Distributor Fees', '', '', '', '', '', '', '', '', '', '', '', '', '', m(t.fees), '']);
  lines.push(['Totals', '', '', '', '', ...TRACK_COLS.map(k => m(t.total[k]))]);
  return lines.map(l => l.map(csvCell).join(',')).join('\r\n') + '\r\n';
}

/* ---------- Expenses: Ohio Revised Code 2915.01(GG), paid by check or electronic transfer (2915.10) ---------- */
const EXPENSES = [
  ['supplies', 'Bingo supplies (paper, instant tickets, daubers)'], ['distributor_fee', 'Instant ticket distributor fees'],
  ['software', 'Program to track instant tickets'], ['license', 'License fee'], ['rent', 'Rent for the hall'],
  ['bank', 'Bank fees on the bingo account'], ['accounting', 'Audit and accounting'], ['security', 'Security'],
  ['advertising', 'Advertising the bingo'], ['equipment', 'Tables, chairs, safes or cash registers'], ['aids', 'Electronic bingo aids'],
  ['upkeep', 'Upkeep of the hall (cleaning, utilities, repairs)'], ['taxes', 'Property taxes on the hall'], ['other', 'Something else']];
const EXPENSE_NAMES = Object.fromEntries(EXPENSES);
const METHODS = {check: 'Check from the bingo account', eft: 'Electronic transfer or debit from the bingo account', cash: 'Cash', other: 'Another account or card'};
const GAMES = {both: 'Both kinds of bingo', traditional: 'Traditional bingo', instant: 'Instant bingo'};
// Rent caps per session (2915.09): a charitable landlord gets the lesser of $600 or 45% of the session's gross receipts;
// any other landlord gets $450.
function rentCap(landlord, gross) {
  if (landlord === 'charity') return Math.min(60000, Math.floor(gross * 0.45));
  if (landlord === 'other') return 45000;
  return null;
}

/* ---------- The year's money and the share for charity ---------- */
function yearTotals(book, y) {
  const r = fiscalRange(y), pct = taxPct(book.org);
  const sessions = book.sessions.filter(s => inRange(s.date, r)).map(s => ({s, c: session(s)}));
  const deals = book.deals.filter(d => d.closed && inRange(d.closed, r)).map(d => ({d, c: deal(d, pct)}));
  const expenses = book.expenses.filter(e => inRange(e.date, r)), gifts = book.gifts.filter(g => inRange(g.date, r));
  const tradGross = sum(sessions, x => x.c.A), tradPrizes = sum(sessions, x => x.c.prizes);
  const tradProfit = tradGross - tradPrizes, instProfit = sum(deals, x => x.c.L);
  // Expenses for both kinds of bingo are shared out by each kind's gross profit (half each when there is none yet).
  const shareT = tradProfit + instProfit > 0 ? Math.max(0, tradProfit) / (Math.max(0, tradProfit) + Math.max(0, instProfit)) : 0.5;
  let expT = 0, expI = 0;
  for (const e of expenses) {
    if (e.game === 'traditional') expT += e.amount; else if (e.game === 'instant') expI += e.amount;
    else { const t = Math.round(e.amount * shareT); expT += t; expI += e.amount - t; }
  }
  const byCategory = {};
  for (const e of expenses) byCategory[e.category] = (byCategory[e.category] || 0) + e.amount;
  const netT = tradProfit - expT, netI = instProfit - expI;
  const split = charityShare(book.org.kind, netT, netI);
  const given = sum(gifts, g => g.amount), givenOwn = sum(gifts.filter(g => g.kind === 'own'), g => g.amount);
  return {y, range: r, sessions, deals, expenses, gifts, attendance: sum(sessions, x => x.s.attendance || 0), tradGross, tradPrizes,
    tradProfit, instProfit, expT, expI, expenseTotal: expT + expI, byCategory, netT, netI, net: netT + netI, split, given, givenOwn,
    toGive: stillToGive(book.org.kind, split, given - givenOwn, givenOwn)};
}
// What is left to give. For a veteran, fraternal or sporting organization, only gifts to other charitable organizations
// count toward the instant bingo share; its own charitable purposes count toward the traditional bingo part.
function stillToGive(kind, split, toOthers, own) {
  if (!VFS(kind)) return Math.max(0, split.needed - toOthers - own);
  const instLeft = Math.max(0, split.instant - toOthers), spare = Math.max(0, toOthers - split.instant);
  return instLeft + Math.max(0, split.traditional - own - spare);
}
// The least that must go to charitable purposes from a year's net profit so far. All net profit from traditional bingo
// goes to charitable purposes. Instant bingo: a veteran, fraternal or sporting organization gives at least 25% of the
// first $250,000 a year and at least 50% of the rest to charitable organizations (2915.101); any other charity gives it all.
function charityShare(kind, netT, netI) {
  const t = Math.max(0, netT), i = Math.max(0, netI);
  if (!VFS(kind)) return {traditional: t, instant: i, needed: t + i};
  const inst = Math.ceil(Math.min(i, 25000000) * 0.25) + Math.ceil(Math.max(0, i - 25000000) * 0.5);
  return {traditional: t, instant: inst, needed: t + inst};
}

/* ---------- The bank account ---------- */
function ledger(book) {
  const rows = [];
  for (const d of book.deposits) rows.push({date: d.date, kind: 'deposit', what: 'Deposit' + (d.slip ? ' (slip ' + d.slip + ')' : ''), amount: d.amount, id: d.id});
  for (const e of book.expenses) if (e.method === 'check' || e.method === 'eft')
    rows.push({date: e.date, kind: 'expense', what: (EXPENSE_NAMES[e.category] || 'Expense') + (e.payee ? ': ' + e.payee : ''), check: e.method === 'check' ? e.check_no || '' : 'Transfer', amount: -e.amount, id: e.id});
  for (const g of book.gifts) if (g.method === 'check' || g.method === 'eft')
    rows.push({date: g.date, kind: 'gift', what: 'Given to ' + (g.to || 'a charity'), check: g.method === 'check' ? g.check_no || '' : 'Transfer', amount: -g.amount, id: g.id});
  rows.sort((a, b) => a.date.localeCompare(b.date) || b.amount - a.amount);
  let bal = book.org.opening_balance || 0;
  for (const r of rows) if (!book.org.opening_date || r.date >= book.org.opening_date) { bal += r.amount; r.balance = bal; }
  return {rows, balance: bal};
}
// Sessions whose money is not yet in a recorded deposit.
function undeposited(book) {
  const done = new Set(book.deposits.flatMap(d => d.sessions || []));
  return book.sessions.filter(s => !done.has(s.id)).sort((a, b) => a.date.localeCompare(b.date));
}

/* ---------- What needs attention ---------- */
// Each flag: {level: 'rule' (against Ohio's rules), 'check' (worth a look) or 'due' (a date coming up), text, go: the
// screen that fixes it, id: the record}. Plain words, so the page never relies on color.
const SESSION_WEEK_MAX = 9;
function flags(book, today) {
  const out = [], add = (level, text, go, id) => out.push({level, text, go, id});
  const org = book.org, pct = taxPct(org);
  if (!org.name || !org.license) add('check', 'Add your organization’s name and bingo license number, so reports carry them.', 'setup');
  // Sessions
  for (const s of book.sessions) {
    const c = session(s), when = dateLabel(s.date);
    if (!c.matches) add('check', `${when} session: the deposit (${money(c.D)}) ${c.D < c.expected ? 'is short of' : 'is more than'} what came in, less cash prizes (${money(c.expected)}), by ${money(Math.abs(c.short))}.`, 'session', s.id);
    if (c.packages && c.packages !== ((s.income || {}).traditional || 0)) add('check', `${when} session: packages sold add up to ${money(c.packages)}, but traditional bingo income is ${money((s.income || {}).traditional || 0)}.`, 'session', s.id);
    for (const w of s.winners || []) {
      if (w.amount >= 60000 && !w.paper) add('rule', `${when} session: a ${money(w.amount)} prize needs the winner’s name, address and Social Security number on your paper record (2915.10). Keep them on paper, not here.`, 'session', s.id);
      if (w.amount >= 200000 && !w.w2g) add('rule', `${when} session: a ${money(w.amount)} prize needs an IRS Form W-2G for the winner.`, 'session', s.id);
    }
  }
  const perWeek = {};
  for (const s of book.sessions) perWeek[weekOf(s.date)] = (perWeek[weekOf(s.date)] || 0) + 1;
  for (const [w, n] of Object.entries(perWeek)) if (n > SESSION_WEEK_MAX) add('rule', `The week of ${dateLabel(w)} has more than ${SESSION_WEEK_MAX} sessions. Ohio allows at most ${SESSION_WEEK_MAX} a week on one premises.`, 'records');
  for (const s of undeposited(book)) if (s.date <= addDays(today, -7)) add('check', `${dateLabel(s.date)} session: its money isn’t in a recorded bank deposit yet.`, 'deposit');
  for (const d of book.deposits) {
    const linked = book.sessions.filter(s => (d.sessions || []).includes(s.id));
    const want = sum(linked, s => session(s).D);
    if (linked.length && want !== d.amount) add('check', `${dateLabel(d.date)} deposit: ${money(d.amount)} went to the bank, but its sessions’ sheets show ${money(want)}.`, 'deposit', d.id);
  }
  // Deals
  for (const d of book.deals) {
    const name = `Deal ${d.serial || 'with no serial number'}${d.game ? ' (' + d.game + ')' : ''}`;
    if (!d.serial || !d.invoice) add('check', `${name}: add the ${!d.serial ? 'game serial number' : 'distributor invoice number'}.`, 'deal', d.id);
    if (d.closed) {
      const c = deal(d, pct);
      if (c.N) add('check', `${name}: cash is ${c.N > 0 ? 'over' : 'short'} by ${money(Math.abs(c.N))}.`, 'deal', d.id);
      if (d.closed < d.opened) add('check', `${name}: it came out of play before it went in.`, 'deal', d.id);
    }
  }
  const serials = {};
  for (const d of book.deals) if (d.serial) serials[d.serial] = (serials[d.serial] || 0) + 1;
  for (const [sn, n] of Object.entries(serials)) if (n > 1) add('check', `Serial number ${sn} is entered ${n} times.`, 'records');
  // Expenses
  for (const e of book.expenses) {
    const what = `${dateLabel(e.date)} ${EXPENSE_NAMES[e.category] ? EXPENSE_NAMES[e.category].toLowerCase() : 'expense'}${e.payee ? ' to ' + e.payee : ''} (${money(e.amount)})`;
    if (e.method === 'cash' || e.method === 'other') add('rule', `${cap(what)}: bingo expenses are paid by check or electronic transfer from the bingo account (2915.10).`, 'expense', e.id);
    if (e.category === 'other') add('check', `${cap(what)}: make sure it is on Ohio’s list of allowed bingo expenses (2915.01). Pay for workers and consulting fees are not allowed.`, 'expense', e.id);
    if (!e.receipt) add('check', `${cap(what)}: keep the receipt or invoice with your records.`, 'expense', e.id);
    if (e.category === 'rent') {
      const n = Math.max(1, e.sessions || 1), each = Math.round(e.amount / n);
      const month = book.sessions.filter(s => (s.date || '').slice(0, 7) === (e.date || '').slice(0, 7));
      const gross = month.length ? Math.round(sum(month, s => session(s).A + (s.instant || 0)) / month.length) : 0;
      const capC = rentCap(org.landlord, gross);
      if (org.landlord === 'own') add('check', `${cap(what)}: your settings say you own the hall or use it free. Check who the rent went to.`, 'setup');
      else if (org.landlord === 'other' && each > capC) add('rule', `${cap(what)}: that is ${money(each)} a session, over Ohio’s cap of ${money(capC)} a session from a landlord that isn’t a charity.`, 'expense', e.id);
      else if (org.landlord === 'charity' && month.length && each > capC) add('check', `${cap(what)}: that is ${money(each)} a session. From a charitable landlord the cap is the lesser of $600 or 45% of a session’s gross receipts, about ${money(capC)} for this month’s sessions.`, 'expense', e.id);
    }
  }
  const checks = {};
  for (const r of ledger(book).rows) if (r.check && r.check !== 'Transfer') (checks[r.check] = checks[r.check] || []).push(r);
  for (const [no, rs] of Object.entries(checks)) if (rs.length > 1) add('check', `Check number ${no} is used ${rs.length} times.`, 'bank');
  // Gifts and the year
  for (const g of book.gifts) if (g.method === 'cash' || g.method === 'other') add('rule', `${dateLabel(g.date)} gift to ${g.to || 'a charity'}: net profit is paid by check or electronic transfer from the bingo account (2915.10).`, 'gift', g.id);
  const y = fiscalYear(today), t = yearTotals(book, y);
  if (t.toGive > 0) add('check', `This bingo year’s net profit so far (${money(t.net)}) means at least ${money(t.split.needed)} for charitable purposes. Recorded so far: ${money(t.given)}. Still to give: ${money(t.toGive)}.`, 'gift');
  const md = today.slice(5);
  if (md >= '10-15' && md <= '11-10') {
    const nov = `${today.slice(0, 4)}-11-01`;
    if (!book.inventory.some(i => i.date === nov)) add('due', `Take the November 1 inventory of bingo supplies on hand (${dateLabel(nov)}), as Ohio requires (2915.10).`, 'year');
  }
  const order = {rule: 0, due: 1, check: 2};
  return out.sort((a, b) => order[a.level] - order[b.level]);
}
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);

/* ---------- Search: the answer or the task for what someone types ---------- */
const TASKS = [
  {id: 'session', title: 'Log a bingo session', words: 'session night tonight daily sheet attendance packages income prizes winners concession start'},
  {id: 'deal', title: 'Put a deal in play', words: 'deal instant tickets pull tabs open new serial invoice game put play start box'},
  {id: 'close', title: 'Close out a deal', words: 'deal close closeout finish done unsold tickets cash hand over short removed instant pull tabs'},
  {id: 'expense', title: 'Pay a bill', words: 'bill expense pay paid check rent supplies invoice receipt cost vendor fee'},
  {id: 'deposit', title: 'Record a bank deposit', words: 'bank deposit slip cash checks money'},
  {id: 'gift', title: 'Give proceeds to a charity', words: 'give donate donation charity proceeds net profit distribution split percent'},
  {id: 'flags', title: 'What needs attention', words: 'problems warnings flags check attention wrong errors fix'},
  {id: 'tracker', title: 'Print the monthly ticket tracker', words: 'tracker monthly instant ticket report form attorney general print month'},
  {id: 'year', title: 'Year end and November 1 inventory', words: 'year end annual report inventory november renewal totals fiscal'},
  {id: 'bank', title: 'See the bank account', words: 'bank balance ledger checkbook register account checks written'},
  {id: 'records', title: 'Find or fix an entry', words: 'find fix edit change delete entry record mistake list everything'},
  {id: 'setup', title: 'Set up your hall', words: 'setup settings organization license ein tax rate landlord preparer name'},
  {id: 'backup', title: 'Back up or move your books', words: 'backup back up save export import move computer phone file restore'}];
const TOPICS = [
  {words: 'rent landlord cap 600 450 45 percent lease hall', task: 'expense', q: 'How much rent can we pay?',
    a: 'If the landlord is a charitable organization, rent is capped at the lesser of $600 or 45% of a session’s gross receipts. Any other landlord can be paid at most $450 a session (Ohio Revised Code 2915.09).'},
  {words: 'winner 600 ssn social security address name w-2g w2g 2000 irs tax form big prize', task: 'session', q: 'What do we record for a big winner?',
    a: 'For a prize of $600 or more, Ohio requires the winner’s name, address and Social Security number on your records (2915.10). Keep them on paper, in your locked records, not in this page. For $2,000 or more in 2026, the IRS also needs Form W-2G.'},
  {words: 'pay workers wages salary volunteer caller consultant consulting fee staff', task: 'expense', q: 'Can we pay the workers?',
    a: 'No. Ohio doesn’t allow paying anyone to run or work a bingo session, and doesn’t allow consulting fees for it (2915.09). Workers are volunteers.'},
  {words: 'cash pay bills expense check electronic transfer account bingo account debit', task: 'expense', q: 'Can we pay bills in cash?',
    a: 'No. Bingo expenses and net profit payments go out by check or electronic transfer from the bingo-only checking account (2915.10).'},
  {words: 'split percent 25 50 250000 veteran fraternal sporting charity share give keep net profit instant', task: 'gift', q: 'How much do we have to give away?',
    a: 'All net profit from traditional bingo goes to charitable purposes. From instant bingo, a veteran, fraternal or sporting organization gives at least 25% of the first $250,000 of net profit a year, and at least 50% of the rest, to charitable organizations (2915.101). Any other charity gives it all. The page works out your number from what you record.'},
  {words: 'records keep how long years three retention', task: 'records', q: 'How long do we keep records?',
    a: 'Three years (2915.10). Back up your books from this page too, so a lost phone or computer doesn’t lose them.'},
  {words: 'inventory november 1 supplies count on hand', task: 'year', q: 'What is the November 1 inventory?',
    a: 'Each year, count the bingo supplies you have on hand as of November 1 and keep the count with your records (2915.10). The year-end screen keeps the list.'},
  {words: 'fiscal year end annual report renewal october november', task: 'year', q: 'When does our bingo year end?',
    a: 'Ohio’s bingo year runs November 1 to October 31. The annual report goes in with your license renewal. The year-end screen adds up the year for it.'},
  {words: 'sessions week how many nine 9 premises', task: 'session', q: 'How many sessions can we hold?',
    a: 'At most 9 bingo sessions a week on one premises (2915.09).'},
  {words: 'expenses allowed list what can we spend on', task: 'expense', q: 'What can bingo money pay for?',
    a: 'Ohio’s list (2915.01): bingo supplies, license fees, bank fees, audits and accounting, safes and cash registers, security, advertising the bingo, rent, tables and chairs, upkeep and property taxes on the hall, and electronic bingo aids. The cost of a program to track instant tickets counts as an instant bingo supply expense (Ohio Administrative Code 109:1-4-15).'},
  {words: 'sales tax county rate tickets', task: 'setup', q: 'Where does the sales tax column come from?',
    a: 'The Attorney General’s tracker figures sales tax on what you paid for each deal, at your county’s rate, only when you paid it. Set your county’s rate in your hall’s settings.'},
  {words: 'electronic instant bingo e-instant machine', task: null, q: 'Does this cover electronic instant bingo?',
    a: 'No. In Ohio, electronic instant bingo runs on a licensed system that a certified lab tests and the Attorney General approves. These books cover paper bingo: traditional games and paper instant tickets.'},
  {words: 'private privacy data where stored sent cloud who sees', task: 'backup', q: 'Where are our books kept?',
    a: 'Only on this device, in this browser. Nothing you type here is sent to Find Bingo or anyone else. Back up to a file to keep a copy or move to another device.'}];
const words = s => String(s || '').toLowerCase().replace(/[’']/g, '').match(/[a-z0-9-]+/g) || [];
const STOP = new Set(['a', 'an', 'the', 'do', 'we', 'i', 'to', 'of', 'for', 'how', 'what', 'can', 'is', 'our', 'my', 'in', 'on', 'and', 'it', 'much', 'need']);
function search(book, q) {
  const qs = words(q).filter(w => !STOP.has(w));
  if (!qs.length) return [];
  const score = text => { const ws = words(text); return qs.reduce((t, w) => t + (ws.includes(w) ? 2 : ws.some(x => x.length > 3 && w.length > 3 && (x.startsWith(w) || w.startsWith(x))) ? 1 : 0), 0); };
  const out = [];
  for (const t of TOPICS) { const s = score(t.words + ' ' + t.q); if (s) out.push({kind: 'answer', score: s + 1, title: t.q, text: t.a, go: t.task}); }
  for (const t of TASKS) { const s = score(t.words + ' ' + t.title); if (s) out.push({kind: 'task', score: s, title: t.title, go: t.id}); }
  // Records: serial and invoice numbers, payees, charities, game names and dates.
  const raw = String(q).toLowerCase().trim();
  const hit = (...v) => raw.length > 1 && v.some(x => x && String(x).toLowerCase().includes(raw));
  for (const d of book.deals) if (hit(d.serial, d.invoice, d.game, d.distributor)) out.push({kind: 'record', score: 3, title: `Deal ${d.serial || ''} ${d.game || ''}`.trim(), text: d.closed ? 'Closed ' + dateLabel(d.closed) : 'In play since ' + dateLabel(d.opened), go: 'deal', id: d.id});
  for (const e of book.expenses) if (hit(e.payee, e.check_no, e.note, e.date, EXPENSE_NAMES[e.category])) out.push({kind: 'record', score: 3, title: `${EXPENSE_NAMES[e.category] || 'Expense'}${e.payee ? ', ' + e.payee : ''}`, text: dateLabel(e.date) + ', ' + money(e.amount), go: 'expense', id: e.id});
  for (const g of book.gifts) if (hit(g.to, g.check_no, g.date)) out.push({kind: 'record', score: 3, title: 'Gift to ' + (g.to || 'a charity'), text: dateLabel(g.date) + ', ' + money(g.amount), go: 'gift', id: g.id});
  for (const s of book.sessions) if (hit(s.date, dateLabel(s.date), s.notes)) out.push({kind: 'record', score: 3, title: 'Session, ' + dateLabel(s.date), text: money(session(s).A) + ' taken in', go: 'session', id: s.id});
  return out.sort((a, b) => b.score - a.score).slice(0, 8);
}

return {VERSION, cents, money, plain, sum, iso, validDate, dateLabel, monthLabel, addDays, fiscalYear, fiscalRange, fiscalLabel, weekOf, newId,
  KINDS, LANDLORDS, empty, load, taxPct, VFS, INCOME, PRIZES, session, deal, TRACK_COLS, tracker, trackerCSV, EXPENSES, EXPENSE_NAMES,
  METHODS, GAMES, rentCap, yearTotals, charityShare, stillToGive, ledger, undeposited, flags, TASKS, TOPICS, search};
})();
if (typeof module !== 'undefined') module.exports = BOOKS;
