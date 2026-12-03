// FindBingo.org hall books, Ohio paper bingo (findbingo.org/halls/books/, owner direction December 3, 2026). The page asks
// "What do you want to do?": a search box takes you to the answer or the task, and the usual tasks are one tap away.
// Everything runs on this page and stays in this browser on this device; nothing is sent anywhere. books-core.js holds
// the math and the rules; this file draws the screens.
(function () {
'use strict';
const $ = id => document.getElementById(id);
const root = $('bk');
if (!root || typeof BOOKS === 'undefined') return;
const B = BOOKS, view = $('bk-view'), msg = $('bk-msg');
const KEY = 'fb-books', META = 'fb-books-meta';
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'})[c]);
const today = () => B.iso(new Date());
let saveOK = true;
function readStore(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } }
let book = B.load(readStore(KEY, null)) || B.empty();
let meta = Object.assign({backup: '', sample: false}, readStore(META, {}));
function save() {
  try { localStorage.setItem(KEY, JSON.stringify(book)); localStorage.setItem(META, JSON.stringify(meta)); saveOK = true; }
  catch (e) { saveOK = false; }
}
let flash = '';
function say(text) { msg.textContent = text; }
const has = () => B.sum(['sessions', 'deals', 'expenses', 'deposits', 'gifts', 'inventory'], k => book[k].length) > 0;
const find = (list, id) => book[list].find(r => r.id === id);

/* ---------- Form pieces ---------- */
function box(id, label, value, o = {}) {
  return `<div class="bk-f${o.cls ? ' ' + o.cls : ''}"><label for="${id}">${esc(label)}</label>${o.hint ? `<p class="bk-hint" id="${id}-h">${esc(o.hint)}</p>` : ''}`
    + `<input id="${id}" name="${id}" type="${o.type || 'text'}" value="${esc(value)}"${o.hint ? ` aria-describedby="${id}-h"` : ''}`
    + `${o.mode ? ` inputmode="${o.mode}"` : ''}${o.auto ? ` autocomplete="${o.auto}"` : ' autocomplete="off"'}${o.req ? ' required' : ''}${o.place ? ` placeholder="${esc(o.place)}"` : ''}></div>`;
}
const cash = (id, label, c, o = {}) => `<div class="bk-f bk-money${o.cls ? ' ' + o.cls : ''}"><label for="${id}">${esc(label)}</label>`
  + `${o.hint ? `<p class="bk-hint" id="${id}-h">${esc(o.hint)}</p>` : ''}<span class="bk-in"><span class="bk-dollar" aria-hidden="true">$</span>`
  + `<input id="${id}" name="${id}" type="text" inputmode="decimal" autocomplete="off" value="${esc(B.plain(c))}"${o.hint ? ` aria-describedby="${id}-h"` : ''}></span></div>`;
const day = (id, label, v) => box(id, label, v, {type: 'date', req: true});
function pick(id, label, opts, v, o = {}) {
  return `<div class="bk-f"><label for="${id}">${esc(label)}</label><select id="${id}" name="${id}">`
    + Object.entries(opts).map(([k, t]) => `<option value="${esc(k)}"${k === v ? ' selected' : ''}>${esc(t)}</option>`).join('') + '</select></div>';
}
const tick = (id, label, on) => `<label class="play-check bk-check"><input type="checkbox" id="${id}"${on ? ' checked' : ''}> ${esc(label)}</label>`;
const btn = (go, label, o = {}) => `<button type="button" class="bk-btn${o.main ? ' main' : ''}" data-go="${esc(go)}"${o.id ? ` data-id="${esc(o.id)}"` : ''}>${esc(label)}</button>`;
const val = id => { const e = $(id); return e ? e.value.trim() : ''; };
const on = id => { const e = $(id); return !!(e && e.checked); };
// Reads money boxes; a box that isn't money is listed, so the form can say which.
function reader() {
  const bad = [];
  return {bad, m(id, label) { const c = B.cents(val(id)); if (isNaN(c)) { bad.push([id, `${label}: type an amount like 125.50.`]); return 0; } return c; },
    need(id, label, ok) { if (!ok) bad.push([id, label]); }};
}
function showErrors(bad) {
  const e = $('bk-errors');
  document.querySelectorAll('[aria-invalid]').forEach(x => x.removeAttribute('aria-invalid'));
  if (!bad.length) { e.hidden = true; return false; }
  e.innerHTML = '<h3>Please fix this first</h3><ul>' + bad.map(([id, t]) => `<li><a href="#${id}" data-focus="${id}">${esc(t)}</a></li>`).join('') + '</ul>';
  for (const [id] of bad) if ($(id)) $(id).setAttribute('aria-invalid', 'true');
  e.hidden = false; e.focus();
  return true;
}
const errBox = '<div id="bk-errors" class="bk-errors" tabindex="-1" role="alert" hidden></div>';
const sumRow = (label, c, o = {}) => `<tr${o.cls ? ` class="${o.cls}"` : ''}><th scope="row">${esc(label)}</th><td>${typeof c === 'number' ? B.money(c) : esc(c)}</td></tr>`;
function screen(title, body, o = {}) {
  return `<div class="bk-bar bk-noprint">${btn('start', '← Back to the start')}</div><section class="bk-panel"><h2 id="bk-h" tabindex="-1">${esc(title)}</h2>${o.lead ? `<p class="bk-lead">${esc(o.lead)}</p>` : ''}${body}</section>`;
}

/* ---------- The start: what do you want to do? ---------- */
function home() {
  const f = B.flags(book, today()), rules = f.filter(x => x.level === 'rule').length;
  const attention = !has() ? '' : f.length
    ? `<p class="bk-attn">${btn('flags', (rules ? 'Against the rules: ' + rules + '. ' : '') + 'See what needs attention (' + f.length + ')', {main: !!rules})}</p>`
    : '<p class="bk-attn bk-ok">Nothing needs attention right now.</p>';
  const backup = has() && !meta.sample && (!meta.backup || meta.backup < B.addDays(today(), -7))
    ? `<p class="bk-remind">Last backup: ${meta.backup ? esc(B.dateLabel(meta.backup)) : 'never'}. ${btn('backup', 'Back up your books')}</p>` : '';
  const sample = meta.sample ? `<p class="bk-remind"><strong>You’re looking at sample numbers.</strong> ${btn('clear-sample', 'Clear them and start your own')}</p>`
    : !has() ? `<p class="bk-remind">New here? Look around with a made-up hall’s numbers first. ${btn('sample', 'Show sample numbers')}</p>` : '';
  const name = book.org.name ? `<p class="bk-org">${esc(book.org.name)}${book.org.license ? ' · License ' + esc(book.org.license) : ''}</p>` : '';
  return `<section class="bk-panel bk-home">${name}<h2 id="bk-h" tabindex="-1">What do you want to do?</h2>
<form id="bk-search" class="bk-search" role="search"><label for="bk-q">Type a task or a question</label>
<div class="bk-row"><input id="bk-q" type="search" autocomplete="off" placeholder="For example: rent, big winner, close a deal" aria-describedby="bk-q-h">
<button type="submit" class="bk-btn main">Search</button></div><p class="bk-hint" id="bk-q-h">You can also search for a serial number, a payee or a date.</p></form>
<div id="bk-results" class="bk-results" aria-live="polite"></div>${sample}${attention}${backup}
<h3>Common tasks</h3><ul class="bk-tasks">${B.TASKS.map(t => `<li>${btn(t.id, t.title)}</li>`).join('')}</ul></section>`;
}
function results(q) {
  const out = $('bk-results');
  if (!out) return;
  if (!q.trim()) { out.innerHTML = ''; return; }
  const r = B.search(book, q);
  out.innerHTML = r.length ? '<h3>Here’s what matches</h3><ul class="bk-found">' + r.map(x => x.kind === 'answer'
    ? `<li class="bk-answer"><p class="bk-q">${esc(x.title)}</p><p>${esc(x.text)}</p>${x.go ? btn(x.go, 'Go to: ' + B.TASKS.find(t => t.id === x.go).title) : ''}</li>`
    : `<li>${btn(x.go, x.kind === 'record' ? 'Open: ' + x.title + (x.text ? ' (' + x.text + ')' : '') : x.title, {id: x.id})}</li>`).join('') + '</ul>'
    : `<p>Nothing matches “${esc(q)}”. Try one word, like deposit, rent or winner, or pick a task below.</p>`;
}

/* ---------- Your hall ---------- */
function setup() {
  const o = book.org;
  return screen('Set up your hall', errBox + `<form id="bk-form" novalidate>
<div class="bk-grid">${box('o-name', 'Organization’s name', o.name, {auto: 'organization'})}${box('o-license', 'Bingo license number', o.license)}
${box('o-ein', 'EIN (federal employer number)', o.ein, {hint: 'It goes at the top of the ticket tracker.'})}
${pick('o-kind', 'What kind of organization runs the bingo?', B.KINDS, o.kind)}
${pick('o-landlord', 'Who owns the hall?', B.LANDLORDS, o.landlord)}
${box('o-tax', 'County sales tax rate, in percent', o.tax_rate, {mode: 'decimal', hint: 'For example 7.25. The ticket tracker uses it for sales tax on deals.'})}
${box('o-preparer', 'Who fills out the reports', o.preparer, {hint: 'The name the tracker asks for.'})}${box('o-role', 'Their role in the organization', o.role)}
${cash('o-open', 'Bingo bank account balance to start from', o.opening_balance)}${day('o-open-date', 'As of this date', o.opening_date || today())}</div>
<button type="submit" class="bk-btn main">Save</button></form>`, {lead: 'This goes at the top of your reports. You can change it any time.'});
}
function saveSetup() {
  const r = reader(), tax = val('o-tax');
  const open = r.m('o-open', 'Starting balance');
  r.need('o-tax', 'Sales tax rate: type a percent like 7.25, or leave it blank.', !tax || /^\d{1,2}(\.\d{1,3})?$/.test(tax));
  if (showErrors(r.bad)) return;
  Object.assign(book.org, {name: val('o-name'), license: val('o-license'), ein: val('o-ein'), kind: val('o-kind'), landlord: val('o-landlord'),
    tax_rate: tax, preparer: val('o-preparer'), role: val('o-role'), opening_balance: open, opening_date: val('o-open-date')});
  done('Saved your hall’s settings.');
}

/* ---------- A session ---------- */
function winnerRow(w = {}) {
  const n = newKey();
  return `<li class="bk-winner"><div class="bk-grid">${cash('w-amt-' + n, 'Prize', w.amount || 0)}</div>`
    + tick('w-paper-' + n, 'Name, address and Social Security number are on our paper record', w.paper)
    + tick('w-w2g-' + n, 'IRS Form W-2G done (needed for $2,000 or more)', w.w2g) + '</li>';
}
function packageRow(p = {}) {
  const n = newKey();
  return `<li class="bk-pack"><div class="bk-grid3">${box('p-name-' + n, 'Package', p.name || '', {place: 'Early bird'})}`
    + box('p-qty-' + n, 'How many sold', p.qty || '', {mode: 'numeric'}) + cash('p-price-' + n, 'Price each', p.price || 0) + '</div></li>';
}
let keyCount = 0;
const newKey = () => (keyCount++).toString(36);
function sessionForm(id) {
  if (id && !find('sessions', id)) id = '';
  const s = (id && find('sessions', id)) || {date: today(), type1: true, type2: false, income: {}, prizes: {}, deposit: {}, concession: {}, winners: [], packages: []};
  const inc = s.income || {}, pr = s.prizes || {}, dep = s.deposit || {}, con = s.concession || {};
  return screen(id ? 'Fix a session' : 'Log a bingo session', errBox + `<form id="bk-form" data-id="${esc(id || '')}" novalidate>
<div class="bk-grid">${day('s-date', 'Date', s.date)}${box('s-time', 'Time', s.time || '', {place: '7 p.m.'})}${box('s-att', 'Attendance', s.attendance || '', {mode: 'numeric'})}</div>
<fieldset><legend>Kinds of bingo played</legend>${tick('s-t1', 'Traditional bingo (Type I)', s.type1)}${tick('s-t2', 'Instant bingo (Type II)', s.type2)}</fieldset>
<fieldset><legend>Money in (A)</legend><div class="bk-grid">${B.INCOME.map(([k, t]) => cash('s-in-' + k, t, inc[k])).join('')}
${box('s-in-desc', 'What the other income was', s.other_desc || '')}</div></fieldset>
<fieldset><legend>Instant bingo and other money</legend><div class="bk-grid">
${cash('s-inst', 'Gross profit from instant bingo (B)', s.instant, {hint: 'Ticket sales less prizes paid, from tonight’s deals.'})}
${cash('s-oth', 'Other money (C)', s.other_cash)}${box('s-oth-desc', 'What it was', s.other_cash_desc || '')}</div></fieldset>
<fieldset><legend>Prizes paid</legend><div class="bk-grid">${B.PRIZES.map(([k, t]) => cash('s-pr-' + k, t, pr[k])).join('')}
${cash('s-cashpr', 'How much of the prizes was paid in cash from tonight’s money', s.cash_prizes, {hint: 'Leave it blank if every prize was paid by check.'})}</div></fieldset>
<fieldset><legend>Prizes of $600 or more</legend><p class="bk-hint">Ohio needs the winner’s name, address and Social Security number on your records. Keep them on paper, not here.</p>
<ul class="bk-rows" id="s-winners">${(s.winners || []).map(winnerRow).join('')}</ul><button type="button" class="bk-btn" id="s-add-winner">Add a big prize</button></fieldset>
<fieldset><legend>Packages sold</legend><ul class="bk-rows" id="s-packs">${(s.packages && s.packages.length ? s.packages : [{}]).map(packageRow).join('')}</ul>
<button type="button" class="bk-btn" id="s-add-pack">Add a package</button></fieldset>
<fieldset><legend>Bank deposit (D)</legend><div class="bk-grid">${cash('s-dep-cash', 'Cash', dep.cash)}${cash('s-dep-checks', 'Checks', dep.checks)}${cash('s-dep-cards', 'Credit cards', dep.cards)}</div></fieldset>
<div class="bk-sum" id="s-sum" aria-live="polite"></div>
<fieldset><legend>Food and drinks</legend><div class="bk-grid">${cash('s-con-rev', 'Sales', con.rev)}${cash('s-con-exp', 'Costs', con.exp)}</div></fieldset>
${box('s-notes', 'Notes', s.notes || '')}
<button type="submit" class="bk-btn main">Save the session</button></form>`, {lead: 'The same lines as the Attorney General’s Bingo Daily Session Summary.'});
}
function readSession(r) {
  const s = {date: val('s-date'), time: val('s-time'), attendance: parseInt(val('s-att'), 10) || 0, type1: on('s-t1'), type2: on('s-t2'),
    income: {}, prizes: {}, other_desc: val('s-in-desc'), instant: r.m('s-inst', 'Instant bingo'), other_cash: r.m('s-oth', 'Other money'),
    other_cash_desc: val('s-oth-desc'), cash_prizes: r.m('s-cashpr', 'Prizes paid in cash'), notes: val('s-notes'),
    deposit: {cash: r.m('s-dep-cash', 'Cash deposit'), checks: r.m('s-dep-checks', 'Checks deposit'), cards: r.m('s-dep-cards', 'Credit card deposit')},
    concession: {rev: r.m('s-con-rev', 'Food and drink sales'), exp: r.m('s-con-exp', 'Food and drink costs')}, winners: [], packages: []};
  for (const [k, t] of B.INCOME) { const c = r.m('s-in-' + k, t); if (c) s.income[k] = c; }
  for (const [k, t] of B.PRIZES) { const c = r.m('s-pr-' + k, t); if (c) s.prizes[k] = c; }
  for (const li of document.querySelectorAll('.bk-winner')) {
    const [amt, paper, w2g] = li.querySelectorAll('input'), c = r.m(amt.id, 'Big prize');
    if (c) s.winners.push({amount: c, paper: paper.checked, w2g: w2g.checked});
  }
  for (const li of document.querySelectorAll('.bk-pack')) {
    const [name, qty, price] = li.querySelectorAll('input'), q = parseInt(qty.value, 10) || 0, p = r.m(price.id, 'Package price');
    if (name.value.trim() || q || p) s.packages.push({name: name.value.trim(), qty: q, price: p});
  }
  r.need('s-date', 'Date: pick the session’s date.', B.validDate(s.date));
  return s;
}
function sessionSum() {
  const c = B.session(readSession(reader()));
  $('s-sum').innerHTML = `<h3>Check before you save</h3><table class="bk-table bk-mini"><tbody>${sumRow('Money in (A)', c.A)}${sumRow('Instant bingo gross profit (B)', c.B)}`
    + `${sumRow('Other money (C)', c.C)}${sumRow('Less prizes paid in cash', -c.cashPrizes)}${sumRow('Should go to the bank', c.expected, {cls: 'bk-total'})}`
    + `${sumRow('Deposit (D)', c.D, {cls: 'bk-total'})}</tbody></table><p class="bk-verdict">${c.matches ? '✓ The deposit matches.'
      : `✗ The deposit is ${c.short < 0 ? 'short' : 'over'} by ${B.money(Math.abs(c.short))}.`}</p>`;
}
function saveSession(id) {
  const r = reader(), s = readSession(r);
  if (showErrors(r.bad)) return;
  put('sessions', id, s, 's');
  const c = B.session(s);
  done(`Saved the ${B.dateLabel(s.date)} session.` + (c.matches ? '' : ` The deposit is ${c.short < 0 ? 'short' : 'over'} by ${B.money(Math.abs(c.short))}.`));
}

/* ---------- A deal of instant tickets ---------- */
function dealForm(id, closing) {
  if (id && !find('deals', id)) id = '';
  const d = (id && find('deals', id)) || {opened: today()};
  const closeIt = closing || !!d.closed;
  const closeFields = `<fieldset><legend>Out of play</legend><div class="bk-grid">${day('d-closed', 'Date removed from play (E)', d.closed || today())}
${cash('d-unsold', 'Value of unsold tickets (H)', d.unsold)}${cash('d-cashpr', 'Cash prizes paid (J)', d.cash_prizes)}
${cash('d-noncash', 'Cost of non-cash prizes paid (K)', d.noncash_prizes, {hint: 'What you paid for them, at retail.'})}
${cash('d-hand', 'Cash in hand (M)', d.cash_in_hand, {hint: 'The cash counted from this deal.'})}</div></fieldset><div class="bk-sum" id="d-sum" aria-live="polite"></div>`;
  return screen(closeIt ? (d.closed ? 'Fix a closed deal' : 'Close out a deal') : id ? 'Fix a deal' : 'Put a deal in play', errBox + `<form id="bk-form" data-id="${esc(id || '')}" data-close="${closeIt ? 1 : ''}" novalidate>
<fieldset><legend>The deal</legend><div class="bk-grid">${box('d-dist', 'Distributor', d.distributor || '')}${box('d-inv', 'Invoice number', d.invoice || '')}
${box('d-game', 'Name of game', d.game || '')}${box('d-serial', 'Game serial number', d.serial || '')}${day('d-opened', 'Date put in play (D)', d.opened)}
${cash('d-ideal', 'Ideal gross receipts (F)', d.ideal_gross, {hint: 'From the flare: what the whole deal takes in if every ticket sells.'})}
${cash('d-idealpr', 'Ideal cash prizes (G)', d.ideal_prizes)}${cash('d-cost', 'What the deal cost you (O)', d.cost)}</div>
${tick('d-tax', 'We paid sales tax on it', d.tax_paid)}</fieldset>${closeIt ? closeFields : ''}
<button type="submit" class="bk-btn main">${closeIt && !d.closed ? 'Close out the deal' : 'Save the deal'}</button></form>`,
  {lead: 'The columns of the Attorney General’s Instant Ticket Tracker. The letters match the form.'});
}
function readDeal(r, closing) {
  const d = {distributor: val('d-dist'), invoice: val('d-inv'), game: val('d-game'), serial: val('d-serial'), opened: val('d-opened'),
    ideal_gross: r.m('d-ideal', 'Ideal gross receipts'), ideal_prizes: r.m('d-idealpr', 'Ideal cash prizes'), cost: r.m('d-cost', 'Cost'), tax_paid: on('d-tax')};
  if (closing) Object.assign(d, {closed: val('d-closed'), unsold: r.m('d-unsold', 'Unsold tickets'), cash_prizes: r.m('d-cashpr', 'Cash prizes'),
    noncash_prizes: r.m('d-noncash', 'Non-cash prizes'), cash_in_hand: r.m('d-hand', 'Cash in hand')});
  r.need('d-serial', 'Game serial number: it’s on the deal’s box or flare.', !!d.serial);
  r.need('d-opened', 'Date put in play: pick a date.', B.validDate(d.opened));
  if (closing) r.need('d-closed', 'Date removed from play: pick a date.', B.validDate(d.closed));
  return d;
}
function dealSum() {
  const c = B.deal(readDeal(reader(), true), B.taxPct(book.org));
  $('d-sum').innerHTML = `<h3>The tracker’s math</h3><table class="bk-table bk-mini"><tbody>${sumRow('Modified gross receipts (I = F − H)', c.I)}`
    + `${sumRow('Gross profit (L = I − J − K)', c.L, {cls: 'bk-total'})}${sumRow('Cash over or short (N = M − L − K)', c.N, {cls: 'bk-total'})}`
    + `${sumRow('Sales tax paid (P)', c.P)}</tbody></table><p class="bk-verdict">${c.N === 0 ? '✓ The cash comes out even.' : `✗ The cash is ${c.N > 0 ? 'over' : 'short'} by ${B.money(Math.abs(c.N))}.`}</p>`;
}
function saveDeal(id, closing) {
  const r = reader(), d = readDeal(r, closing);
  const twin = book.deals.find(x => x.serial === d.serial && x.id !== id);
  r.need('d-serial', `Serial number ${d.serial} is already entered. Open that deal instead.`, !twin || !d.serial);
  if (showErrors(r.bad)) return;
  put('deals', id, d, 'd');
  if (!closing) return done(`Deal ${d.serial} is in play.`);
  const c = B.deal(d, B.taxPct(book.org));
  done(`Closed out deal ${d.serial}: gross profit ${B.money(c.L)}${c.N ? `, cash ${c.N > 0 ? 'over' : 'short'} by ${B.money(Math.abs(c.N))}` : ''}.`);
}
function closeList() {
  const open = book.deals.filter(d => !d.closed).sort((a, b) => a.opened.localeCompare(b.opened));
  return screen('Close out a deal', open.length ? '<p>Which deal is coming out of play?</p><ul class="bk-tasks">'
    + open.map(d => `<li>${btn('close', `${d.serial}${d.game ? ', ' + d.game : ''} (in play since ${B.dateLabel(d.opened)})`, {id: d.id})}</li>`).join('') + '</ul>'
    : `<p>No deals are in play right now.</p>${btn('deal', 'Put a deal in play', {main: true})}`);
}

/* ---------- A bill ---------- */
function expenseForm(id) {
  if (id && !find('expenses', id)) id = '';
  const e = (id && find('expenses', id)) || {date: today(), category: 'supplies', game: 'both', method: 'check', sessions: 1};
  return screen(id ? 'Fix a bill' : 'Pay a bill', errBox + `<form id="bk-form" data-id="${esc(id || '')}" novalidate><div class="bk-grid">
${day('e-date', 'Date paid', e.date)}${pick('e-cat', 'What it was for', Object.fromEntries(B.EXPENSES), e.category)}
${box('e-payee', 'Paid to', e.payee || '')}${cash('e-amt', 'Amount', e.amount)}
${pick('e-method', 'How it was paid', B.METHODS, e.method)}${box('e-check', 'Check number', e.check_no || '', {mode: 'numeric'})}
${pick('e-game', 'Which bingo it was for', B.GAMES, e.game)}
<div id="e-rent"${e.category === 'rent' ? '' : ' hidden'}>${box('e-sessions', 'How many sessions this rent covers', e.sessions || 1, {mode: 'numeric'})}</div></div>
${tick('e-receipt', 'We have the receipt or invoice', e.receipt)}${box('e-note', 'Note', e.note || '')}
<p class="bk-hint">Ohio wants bingo bills paid by check or electronic transfer from the bingo account. Pay for workers and consulting fees aren’t allowed.</p>
<button type="submit" class="bk-btn main">Save the bill</button></form>`);
}
function saveExpense(id) {
  const r = reader(), e = {date: val('e-date'), category: val('e-cat'), payee: val('e-payee'), amount: r.m('e-amt', 'Amount'), method: val('e-method'),
    check_no: val('e-check'), game: val('e-game'), sessions: Math.max(1, parseInt(val('e-sessions'), 10) || 1), receipt: on('e-receipt'), note: val('e-note')};
  r.need('e-date', 'Date paid: pick a date.', B.validDate(e.date));
  r.need('e-amt', 'Amount: type what was paid.', e.amount > 0 || r.bad.some(b => b[0] === 'e-amt'));
  if (showErrors(r.bad)) return;
  put('expenses', id, e, 'e');
  const warn = B.flags(book, today()).find(f => f.id === e.id && f.level === 'rule');
  done(`Saved ${B.money(e.amount)} to ${e.payee || B.EXPENSE_NAMES[e.category].toLowerCase()}.` + (warn ? ' ' + warn.text : ''));
}

/* ---------- A bank deposit ---------- */
function depositForm(id) {
  if (id && !find('deposits', id)) id = '';
  const d = (id && find('deposits', id)) || {date: today(), sessions: []};
  const mine = new Set(d.sessions || []);
  const list = book.sessions.filter(s => mine.has(s.id)).concat(B.undeposited(book)).sort((a, b) => a.date.localeCompare(b.date));
  const rows = list.map(s => `<label class="play-check bk-check"><input type="checkbox" class="dep-s" value="${esc(s.id)}" data-d="${B.session(s).D}"${mine.has(s.id) || !id ? ' checked' : ''}> ${esc(B.dateLabel(s.date))} session, deposit sheet ${esc(B.money(B.session(s).D))}</label>`).join('');
  const total = B.sum(list.filter(s => mine.has(s.id) || !id), s => B.session(s).D);
  return screen(id ? 'Fix a deposit' : 'Record a bank deposit', errBox + `<form id="bk-form" data-id="${esc(id || '')}" novalidate>
<fieldset><legend>Which sessions’ money is in it?</legend>${rows || '<p>Every logged session is already in a deposit.</p>'}</fieldset>
<div class="bk-grid">${day('b-date', 'Date deposited', d.date)}${cash('b-amt', 'Amount deposited', id ? d.amount : total, {hint: 'From the bank’s deposit slip.'})}${box('b-slip', 'Deposit slip number', d.slip || '')}</div>
${box('b-note', 'Note', d.note || '')}<button type="submit" class="bk-btn main">Save the deposit</button></form>`);
}
function saveDeposit(id) {
  const r = reader(), d = {date: val('b-date'), amount: r.m('b-amt', 'Amount deposited'), slip: val('b-slip'), note: val('b-note'),
    sessions: [...document.querySelectorAll('.dep-s:checked')].map(x => x.value)};
  r.need('b-date', 'Date deposited: pick a date.', B.validDate(d.date));
  r.need('b-amt', 'Amount deposited: type the amount on the slip.', d.amount > 0 || r.bad.some(b => b[0] === 'b-amt'));
  if (showErrors(r.bad)) return;
  put('deposits', id, d, 'b');
  const want = B.sum(book.sessions.filter(s => d.sessions.includes(s.id)), s => B.session(s).D);
  done(`Saved the ${B.money(d.amount)} deposit.` + (d.sessions.length && want !== d.amount ? ` Its sessions’ sheets show ${B.money(want)}.` : ''));
}

/* ---------- Giving the proceeds ---------- */
function progress() {
  const t = B.yearTotals(book, B.fiscalYear(today()));
  return `<div class="bk-sum"><h3>This bingo year so far</h3><table class="bk-table bk-mini"><tbody>${sumRow('Net profit', t.net)}`
    + `${sumRow('At least this much for charitable purposes', t.split.needed, {cls: 'bk-total'})}${sumRow('Given so far', t.given)}${sumRow('Still to give', t.toGive, {cls: 'bk-total'})}</tbody></table>`
    + `<p class="bk-hint">${B.VFS(book.org.kind) ? 'All of traditional bingo’s net profit, and from instant bingo at least 25% of the first $250,000 and 50% of the rest, given to other charitable organizations.' : 'All of the net profit, for charitable purposes.'} Change the kind of organization in ${btn('setup', 'your hall’s settings')}.</p></div>`;
}
function giftForm(id) {
  if (id && !find('gifts', id)) id = '';
  const g = (id && find('gifts', id)) || {date: today(), kind: 'charity', method: 'check'};
  return screen(id ? 'Fix a gift' : 'Give proceeds to a charity', progress() + errBox + `<form id="bk-form" data-id="${esc(id || '')}" novalidate><div class="bk-grid">
${day('g-date', 'Date', g.date)}${box('g-to', 'Given to', g.to || '', {hint: 'The organization’s name.'})}
${pick('g-kind', 'Who it went to', {charity: 'Another charitable organization', own: 'Our own charitable purposes'}, g.kind)}
${box('g-purpose', 'What it’s for', g.purpose || '')}${cash('g-amt', 'Amount', g.amount)}${pick('g-method', 'How it was paid', B.METHODS, g.method)}
${box('g-check', 'Check number', g.check_no || '', {mode: 'numeric'})}</div><button type="submit" class="bk-btn main">Save the gift</button></form>`);
}
function saveGift(id) {
  const r = reader(), g = {date: val('g-date'), to: val('g-to'), kind: val('g-kind'), purpose: val('g-purpose'), amount: r.m('g-amt', 'Amount'),
    method: val('g-method'), check_no: val('g-check')};
  r.need('g-date', 'Date: pick a date.', B.validDate(g.date));
  r.need('g-to', 'Given to: type the organization’s name.', !!g.to);
  r.need('g-amt', 'Amount: type what was given.', g.amount > 0 || r.bad.some(b => b[0] === 'g-amt'));
  if (showErrors(r.bad)) return;
  put('gifts', id, g, 'g');
  done(`Saved ${B.money(g.amount)} given to ${g.to}.`);
}

/* ---------- What needs attention ---------- */
const LEVELS = [['rule', 'Against Ohio’s rules'], ['due', 'Coming due'], ['check', 'Worth a look']];
function flagsView() {
  const f = B.flags(book, today());
  const body = f.length ? LEVELS.map(([lv, title]) => {
    const items = f.filter(x => x.level === lv);
    return items.length ? `<h3>${title}</h3><ul class="bk-flags">` + items.map(x => `<li class="bk-flag bk-lv-${lv}"><span class="bk-tag">${title}:</span> ${esc(x.text)} `
      + btn(x.go, 'Fix it', {id: x.id}) + '</li>').join('') + '</ul>' : '';
  }).join('') : '<p class="bk-ok">Nothing needs attention right now.</p>';
  return screen('What needs attention', body + '<p class="bk-hint">These checks follow Ohio law and the Attorney General’s forms as read December 3, 2026. They help you keep good records; the law and the Attorney General’s rules decide.</p>');
}

/* ---------- Reports ---------- */
function letterhead(what) {
  const o = book.org;
  return `<dl class="bk-head"><div><dt>Organization</dt><dd>${esc(o.name || '(add it in your settings)')}</dd></div><div><dt>License</dt><dd>${esc(o.license)}</dd></div>`
    + `<div><dt>EIN</dt><dd>${esc(o.ein)}</dd></div><div><dt>Preparer</dt><dd>${esc(o.preparer)}${o.role ? ', ' + esc(o.role) : ''}</dd></div><div><dt>${esc(what[0])}</dt><dd>${esc(what[1])}</dd></div></dl>`;
}
const wide = (label, table) => `<div class="bk-wide" role="region" aria-label="${esc(label)}" tabindex="0">${table}</div>`;
function trackerView(month) {
  month = /^\d{4}-\d{2}$/.test(month || '') ? month : today().slice(0, 7);
  const t = B.tracker(book, month), m = c => B.money(c);
  const head = ['Distributor / invoice (A)', 'Name of game (B)', 'Serial number (C)', 'Put in play (D)', 'Removed (E)', 'Ideal gross receipts (F)', 'Ideal cash prizes (G)',
    'Unsold tickets (H)', 'Modified gross receipts (I)', 'Cash prizes paid (J)', 'Non-cash prizes (K)', 'Gross profit (L)', 'Cash in hand (M)', 'Over or short (N)', 'Cost of deal (O)', 'Sales tax paid (P)'];
  const rows = t.rows.map(({d, c}) => `<tr><td class="t">${esc([d.distributor, d.invoice].filter(Boolean).join(' / '))}</td><td class="t">${esc(d.game)}</td><td class="t">${esc(d.serial)}</td>`
    + `<td class="t">${esc(d.opened)}</td><td class="t">${esc(d.closed)}</td>` + B.TRACK_COLS.map(k => `<td>${m(c[k])}</td>`).join('') + '</tr>').join('');
  const fees = t.fees ? `<tr><th scope="row" class="t" colspan="5">Miscellaneous distributor fees</th>${'<td></td>'.repeat(9)}<td>${m(t.fees)}</td><td></td></tr>` : '';
  const total = `<tr class="bk-total"><th scope="row" class="t" colspan="5">Totals</th>${B.TRACK_COLS.map(k => `<td>${m(t.total[k])}</td>`).join('')}</tr>`;
  const table = `<table class="bk-table"><caption>Deals taken out of play in ${esc(B.monthLabel(month))}</caption><thead><tr>${head.map(h => `<th scope="col">${esc(h)}</th>`).join('')}</tr></thead>`
    + `<tbody>${rows || '<tr><td class="t" colspan="16">No deals came out of play this month.</td></tr>'}${fees}</tbody><tfoot>${total}</tfoot></table>`;
  const open = t.open.length ? `<h3>Still in play</h3><ul>${t.open.map(d => `<li>${esc(d.serial)}${d.game ? ', ' + esc(d.game) : ''}, since ${esc(B.dateLabel(d.opened))}</li>`).join('')}</ul>` : '';
  return screen('Instant ticket tracker', `<form id="bk-month" class="bk-row bk-noprint"><div class="bk-f"><label for="t-month">Month</label><input id="t-month" type="month" value="${month}"></div>
<button type="submit" class="bk-btn">Show this month</button></form>${letterhead(['Month', B.monthLabel(month)])}${wide('The ticket tracker table', table)}${open}
<div class="bk-row bk-noprint"><button type="button" class="bk-btn main" data-act="print">Print</button><button type="button" class="bk-btn" data-act="csv" data-month="${month}">Download it as a spreadsheet</button></div>`,
  {lead: 'Laid out like the Attorney General’s Instant Ticket Tracker, which veteran, fraternal and sporting organizations fill out. Deals are listed in the month they came out of play.'});
}
function yearView(y) {
  const now = B.fiscalYear(today());
  y = parseInt(y, 10) || now;
  const t = B.yearTotals(book, y), years = new Set([now]);
  for (const k of ['sessions', 'expenses', 'gifts']) for (const r of book[k]) if (B.validDate(r.date)) years.add(B.fiscalYear(r.date));
  for (const d of book.deals) if (d.closed) years.add(B.fiscalYear(d.closed));
  const pickY = `<form id="bk-year" class="bk-row bk-noprint"><div class="bk-f"><label for="y-pick">Bingo year</label><select id="y-pick">${[...years].sort().reverse().map(v => `<option value="${v}"${v === y ? ' selected' : ''}>${esc(B.fiscalLabel(v))}</option>`).join('')}</select></div><button type="submit" class="bk-btn">Show this year</button></form>`;
  const cats = B.EXPENSES.filter(([k]) => t.byCategory[k]).map(([k, n]) => sumRow(n, t.byCategory[k])).join('');
  const money = `<table class="bk-table bk-mini"><caption>Money for the year</caption><tbody>${sumRow('Sessions', String(t.sessions.length))}${sumRow('Attendance', String(t.attendance))}
${sumRow('Traditional bingo and other session income', t.tradGross)}${sumRow('Prizes paid at sessions', -t.tradPrizes)}${sumRow('Gross profit, traditional bingo', t.tradProfit, {cls: 'bk-total'})}
${sumRow('Gross profit, instant bingo (deals closed this year)', t.instProfit, {cls: 'bk-total'})}${cats}${sumRow('Total expenses', -t.expenseTotal, {cls: 'bk-total'})}
${sumRow('Net profit, traditional bingo', t.netT)}${sumRow('Net profit, instant bingo', t.netI)}${sumRow('Net profit', t.net, {cls: 'bk-total'})}
${sumRow('At least this much for charitable purposes', t.split.needed)}${sumRow('Given', t.given)}${sumRow('Still to give', t.toGive, {cls: 'bk-total'})}</tbody></table>`;
  const gifts = t.gifts.length ? `<h3>Who received net profit</h3><ul>${t.gifts.map(g => `<li>${esc(B.dateLabel(g.date))}: ${esc(g.to)}, ${esc(B.money(g.amount))}${g.purpose ? ', for ' + esc(g.purpose) : ''}</li>`).join('')}</ul>` : '';
  const nov = `${y}-11-01`, inv = book.inventory.filter(i => i.date === nov);
  const invList = `<h3>November 1 inventory</h3><p>Bingo supplies on hand as of ${esc(B.dateLabel(nov))}, the start of this bingo year.</p>${inv.length
    ? `<ul class="bk-inv">${inv.map(i => `<li>${esc(i.item)}: ${esc(i.count)}${i.note ? ' (' + esc(i.note) + ')' : ''} <button type="button" class="bk-link bk-noprint" data-act="del-inv" data-id="${esc(i.id)}">Remove</button></li>`).join('')}</ul>` : '<p>Nothing counted yet.</p>'}
<form id="bk-inv" class="bk-noprint">${errBox}<div class="bk-grid3">${box('i-item', 'Item', '', {place: 'Paper, 6-on packs'})}${box('i-count', 'How many', '', {mode: 'numeric'})}${box('i-note', 'Serial numbers or note', '')}</div>
<button type="submit" class="bk-btn">Add to the inventory</button></form>`;
  return screen('Year end', pickY + letterhead(['Bingo year', B.fiscalLabel(y)]) + money + gifts + invList
    + '<div class="bk-row bk-noprint"><button type="button" class="bk-btn main" data-act="print">Print</button></div>',
  {lead: 'The year’s totals for your annual report, which goes in with your license renewal, and the November 1 inventory Ohio asks for.'});
}
function bankView() {
  const l = B.ledger(book), m = c => B.money(c);
  const rows = l.rows.map(r => `<tr><td class="t">${esc(r.date)}</td><td class="t">${esc(r.what)}</td><td class="t">${esc(r.check || '')}</td><td>${m(r.amount)}</td><td>${r.balance == null ? '' : m(r.balance)}</td></tr>`).join('');
  const table = `<table class="bk-table"><caption>The bingo checking account</caption><thead><tr><th scope="col">Date</th><th scope="col">What</th><th scope="col">Check</th><th scope="col">Amount</th><th scope="col">Balance</th></tr></thead>`
    + `<tbody><tr><td class="t">${esc(book.org.opening_date || '')}</td><td class="t">Starting balance</td><td></td><td></td><td>${m(book.org.opening_balance || 0)}</td></tr>${rows}</tbody></table>`;
  return screen('The bank account', `<p class="bk-big">Balance by these books: <strong>${m(l.balance)}</strong></p>${wide('The bank account table', table)}
<div class="bk-row bk-noprint">${btn('deposit', 'Record a bank deposit')}${btn('expense', 'Pay a bill')}<button type="button" class="bk-btn" data-act="print">Print</button></div>`,
  {lead: 'Deposits, and the bills and gifts paid by check or transfer. Check it against the bank statement each month.'});
}

/* ---------- Find or fix an entry ---------- */
const SECTIONS = [
  ['sessions', 'Sessions', 'session', s => `${B.dateLabel(s.date)}: ${B.money(B.session(s).A)} in, deposit ${B.money(B.session(s).D)}`],
  ['deals', 'Deals', 'deal', d => `${d.serial}${d.game ? ', ' + d.game : ''}: ${d.closed ? 'closed ' + B.dateLabel(d.closed) + ', gross profit ' + B.money(B.deal(d, B.taxPct(book.org)).L) : 'in play since ' + B.dateLabel(d.opened)}`],
  ['expenses', 'Bills paid', 'expense', e => `${B.dateLabel(e.date)}: ${B.EXPENSE_NAMES[e.category] || 'Expense'}${e.payee ? ', ' + e.payee : ''}, ${B.money(e.amount)}`],
  ['deposits', 'Bank deposits', 'deposit', d => `${B.dateLabel(d.date)}: ${B.money(d.amount)}`],
  ['gifts', 'Gifts of net profit', 'gift', g => `${B.dateLabel(g.date)}: ${g.to}, ${B.money(g.amount)}`]];
function recordsView() {
  const body = SECTIONS.map(([k, title, go, line]) => {
    const list = book[k].slice().sort((a, b) => String(b.date || b.closed || b.opened).localeCompare(String(a.date || a.closed || a.opened)));
    return `<h3>${title}</h3>` + (list.length ? '<ul class="bk-recs">' + list.map(r => `<li><span>${esc(line(r))}</span> <span class="bk-acts">${btn(go, 'Open', {id: r.id})}`
      + `<button type="button" class="bk-btn bk-del" data-act="del" data-list="${k}" data-id="${esc(r.id)}">Delete</button></span></li>`).join('') + '</ul>' : '<p>None yet.</p>');
  }).join('');
  return screen('Find or fix an entry', body, {lead: 'Open an entry to change it. Deleting takes two taps, so nothing goes by mistake.'});
}

/* ---------- Back up, move or start over ---------- */
function backupView() {
  return screen('Back up or move your books', `<p>Your books are kept only in this browser on this device. Nothing is sent to Find Bingo or anyone else. A backup file keeps a copy, and opens your books on another phone or computer.</p>
<div class="bk-row">${btn('download', 'Download a backup file', {main: true})}</div>
<h3>Open a backup</h3><div class="bk-f"><label for="bk-file">Pick a backup file</label><input id="bk-file" type="file" accept=".json,application/json"></div><div id="bk-restore" aria-live="polite"></div>
<h3>Start over</h3><p>This erases the books in this browser. Download a backup first if you might want them.</p>
<button type="button" class="bk-btn bk-del" data-act="erase">Erase these books</button>`);
}
function download(name, text, type) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([text], {type}));
  a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
const slug = () => (book.org.name || 'bingo').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'bingo';

/* ---------- Sample numbers, to look around ---------- */
function sample() {
  const t = today(), d = n => B.addDays(t, -n), id = p => B.newId(p);
  const sessions = [3, 10, 17].map(n => ({id: id('s'), date: d(n), time: '7 p.m.', attendance: 84 + n, type1: true, type2: true,
    income: {traditional: 250000, supplies: 4000, cookie_jar: 2500}, prizes: {traditional: 180000, door: 5000}, cash_prizes: 185000,
    instant: 41000, deposit: {cash: 106000, checks: 6500, cards: 0}, packages: [{name: 'Regular pack', qty: 100, price: 2000}, {name: 'Early bird', qty: 100, price: 500}],
    winners: n === 10 ? [{amount: 75000, paper: false, w2g: false}] : [], concession: {rev: 38000, exp: 21000}}));
  return Object.assign(B.empty(), {
    org: {name: 'Sample Post 1234', license: '0000-00', ein: '00-0000000', kind: 'veteran', landlord: 'other', tax_rate: '7.25',
      preparer: 'Sample preparer', role: 'Bingo chair', opening_balance: 1250000, opening_date: d(40)},
    sessions,
    deals: [
      {id: id('d'), distributor: 'Sample Supply', invoice: '4410', game: 'Lucky Sevens', serial: 'LS-100231', opened: d(20), closed: d(6), ideal_gross: 100000, ideal_prizes: 72000, cost: 9500, tax_paid: true, unsold: 6000, cash_prizes: 65000, noncash_prizes: 2500, cash_in_hand: 26500},
      {id: id('d'), distributor: 'Sample Supply', invoice: '4410', game: 'Cherry Bells', serial: 'CB-55821', opened: d(18), closed: d(4), ideal_gross: 50000, ideal_prizes: 36000, cost: 5200, tax_paid: true, unsold: 0, cash_prizes: 36000, noncash_prizes: 0, cash_in_hand: 13800},
      {id: id('d'), distributor: 'Sample Supply', invoice: '4502', game: 'Gold Rush', serial: 'GR-77310', opened: d(2), ideal_gross: 120000, ideal_prizes: 86000, cost: 11000, tax_paid: false}],
    expenses: [
      {id: id('e'), date: d(25), category: 'supplies', payee: 'Sample Supply', amount: 25700, method: 'check', check_no: '1041', game: 'both', sessions: 1, receipt: true},
      {id: id('e'), date: d(15), category: 'rent', payee: 'Sample Hall LLC', amount: 150000, method: 'check', check_no: '1042', game: 'both', sessions: 3, receipt: true},
      {id: id('e'), date: d(12), category: 'advertising', payee: 'County Shopper', amount: 6000, method: 'cash', game: 'traditional', sessions: 1, receipt: false}],
    deposits: [{id: id('b'), date: d(15), amount: 112500, slip: '221', sessions: [sessions[2].id]}, {id: id('b'), date: d(8), amount: 112500, slip: '222', sessions: [sessions[1].id]}],
    gifts: [{id: id('g'), date: d(5), to: 'Sample Food Pantry', kind: 'charity', purpose: 'Holiday meals', amount: 50000, method: 'check', check_no: '1043'}]});
}

/* ---------- Saving and moving between screens ---------- */
function put(list, id, rec, prefix) {
  const old = id && find(list, id);
  if (old) { for (const k of Object.keys(old)) if (k !== 'id') delete old[k]; Object.assign(old, rec); rec.id = old.id; }
  else { rec.id = B.newId(prefix); book[list].push(rec); }
  save();
}
function done(text) {
  flash = text + (saveOK ? '' : ' This browser isn’t saving right now, so download a backup before you close the page.');
  go('start');
}
const ROUTES = {start: home, setup, session: id => sessionForm(id), deal: id => dealForm(id, false), close: id => id ? dealForm(id, true) : closeList(),
  expense: expenseForm, deposit: depositForm, gift: giftForm, flags: flagsView, tracker: trackerView, year: yearView, bank: bankView, records: recordsView, backup: backupView};
function route() {
  clearTimeout(view._t);
  msg.textContent = flash; flash = '';
  const [name, arg] = decodeURIComponent(location.hash.slice(1)).split('=');
  const r = ROUTES[name] || home;
  if (name === 'deal' && arg && (find('deals', arg) || {}).closed) return render(dealForm(arg, true), true);
  render(r(arg && arg !== 'undefined' ? arg : ''), !!ROUTES[name]);
}
let first = true;
function render(html, moved) {
  view.innerHTML = html;
  if ($('s-sum')) sessionSum();
  if ($('d-sum')) dealSum();
  if (!first && moved !== false) { const h = $('bk-h'); if (h) { h.focus({preventScroll: true}); if (root.scrollIntoView) root.scrollIntoView({block: 'start'}); } }
  first = false;
}
function go(name, id) {
  const h = '#' + name + (id ? '=' + encodeURIComponent(id) : '');
  if (location.hash === h || (name === 'start' && !location.hash)) route(); else location.hash = h;
}
window.addEventListener('hashchange', route);

view.addEventListener('click', e => {
  const t = e.target.closest('button, a[data-focus]');
  if (!t) return;
  if (t.dataset.focus) { e.preventDefault(); const f = $(t.dataset.focus); if (f) f.focus(); return; }
  const act = t.dataset.act, id = t.dataset.id;
  if (t.dataset.go) {
    const g = t.dataset.go;
    if (g === 'sample') { book = sample(); meta.sample = true; save(); return done('Showing a made-up hall’s numbers. Nothing here is real.'); }
    if (g === 'clear-sample') { book = B.empty(); meta.sample = false; save(); return done('Cleared the sample. Start with your hall’s settings.'); }
    if (g === 'download') {
      download(`${slug()}-bingo-books-${today()}.json`, JSON.stringify(book, null, 1), 'application/json');
      if (!meta.sample) { meta.backup = today(); save(); }
      return say('Your backup file is downloading. Keep it somewhere safe, like a flash drive or your email.');
    }
    return go(g, id);
  }
  if (act === 'print') return window.print();
  if (act === 'csv') { download(`${slug()}-ticket-tracker-${t.dataset.month}.csv`, B.trackerCSV(book, t.dataset.month), 'text/csv'); return say('The spreadsheet is downloading.'); }
  if (act === 'del' || act === 'erase') {
    if (t.dataset.sure !== '1') { t.dataset.sure = '1'; t.textContent = act === 'erase' ? 'Yes, erase everything' : 'Yes, delete it'; t.focus(); return; }
    if (act === 'erase') { book = B.empty(); meta = {backup: '', sample: false}; save(); return done('Erased. These books are empty now.'); }
    book[t.dataset.list] = book[t.dataset.list].filter(r => r.id !== id);
    if (t.dataset.list === 'deals' || t.dataset.list === 'sessions') for (const d of book.deposits) d.sessions = (d.sessions || []).filter(x => x !== id);
    save(); render(recordsView(), false); return say('Deleted.');
  }
  if (act === 'del-inv') { book.inventory = book.inventory.filter(r => r.id !== id); save(); render(yearView($('y-pick').value), false); return say('Removed from the inventory.'); }
  if (act === 'restore') {
    book = pending; meta.sample = false; meta.backup = today(); pending = null; save();
    return done('Opened the backup. These are the books from the file now.');
  }
  if (t.id === 's-add-winner') { $('s-winners').insertAdjacentHTML('beforeend', winnerRow()); $('s-winners').lastElementChild.querySelector('input').focus(); return; }
  if (t.id === 's-add-pack') { $('s-packs').insertAdjacentHTML('beforeend', packageRow()); $('s-packs').lastElementChild.querySelector('input').focus(); }
});
let pending = null;
view.addEventListener('change', e => {
  if (e.target.id === 'e-cat') $('e-rent').hidden = e.target.value !== 'rent';
  if (e.target.classList.contains('dep-s')) $('b-amt').value = B.plain(B.sum([...document.querySelectorAll('.dep-s:checked')], x => +x.dataset.d));
  if (e.target.id === 'bk-file' && e.target.files[0]) {
    const out = $('bk-restore'), r = new FileReader();
    r.onload = () => {
      let b = null;
      try { b = B.load(JSON.parse(r.result)); } catch (x) { b = null; }
      if (!b) { out.innerHTML = '<p class="bk-bad">That file isn’t a backup of these books.</p>'; return; }
      pending = b;
      out.innerHTML = `<p>This backup is for <strong>${esc(b.org.name || 'a hall with no name yet')}</strong>, with ${b.sessions.length} sessions, ${b.deals.length} deals and ${b.expenses.length} bills. Opening it replaces the books in this browser.</p>`
        + '<button type="button" class="bk-btn main" data-act="restore">Open this backup</button>';
    };
    r.readAsText(e.target.files[0]);
  }
});
view.addEventListener('input', e => {
  if ($('s-sum') && e.target.closest('#bk-form')) sessionSum();
  if ($('d-sum') && e.target.closest('#bk-form')) dealSum();
  if (e.target.id === 'bk-q') { clearTimeout(view._t); view._t = setTimeout(() => results(e.target.value), 250); }
});
view.addEventListener('submit', e => {
  e.preventDefault();
  const f = e.target, id = f.dataset.id || '';
  if (f.id === 'bk-search') return results(val('bk-q'));
  if (f.id === 'bk-month') return go('tracker', val('t-month'));
  if (f.id === 'bk-year') return go('year', val('y-pick'));
  if (f.id === 'bk-inv') {
    const r = reader(), item = val('i-item');
    r.need('i-item', 'Item: say what was counted.', !!item);
    if (showErrors(r.bad)) return;
    book.inventory.push({id: B.newId('i'), date: `${$('y-pick').value}-11-01`, item, count: val('i-count'), note: val('i-note')});
    save(); render(yearView($('y-pick').value), false); $('i-item').focus(); return say(`Added ${item} to the inventory.`);
  }
  const name = decodeURIComponent(location.hash.slice(1)).split('=')[0];
  if (name === 'setup') return saveSetup();
  if (name === 'session') return saveSession(id);
  if (name === 'deal' || name === 'close') return saveDeal(id, !!f.dataset.close);
  if (name === 'expense') return saveExpense(id);
  if (name === 'deposit') return saveDeposit(id);
  if (name === 'gift') return saveGift(id);
});
route();
})();
