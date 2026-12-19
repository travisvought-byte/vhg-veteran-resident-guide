// "Type your ZIP code" on the guide's home and state pages (scripts/zip_finder.py, December 19, 2026).
// Reads data/public/zip-county/z<first digit>.json (Census 2020 ZCTA to county, scripts/build_zip_counties.py) and
// opens that county's first local contacts: on this page when the ZIP is in this page's state, otherwise on that
// state's page with ?county=. The ZIP is never saved or counted; the visit counter hears only the ZIP's state and
// whether a county was found (zip/county/mi, zip/state-only/ct, zip/not-found).
(function () {
  'use strict';
  var form = document.getElementById('zip-start');
  if (!form) return;
  var box = document.getElementById('zip-q'), status = document.getElementById('zip-status'), tables = {};
  function say(msg, bad) { status.textContent = msg; status.classList.toggle('bad', !!bad); }
  function count(path) { try { document.dispatchEvent(new CustomEvent('vhg:search', {detail: {path: 'guide-' + path}})); } catch (e) {} }
  function table(digit) {
    if (!tables[digit]) tables[digit] = fetch('data/public/zip-county/z' + digit + '.json').then(function (r) {
      if (!r.ok) throw new Error('lookup ' + r.status);
      return r.json();
    });
    return tables[digit];
  }
  box.addEventListener('input', function () { box.value = box.value.replace(/[^0-9]/g, '').slice(0, 5); });
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var zip = (box.value || '').trim();
    if (!/^[0-9]{5}$/.test(zip)) { say('Please type the five numbers of your ZIP code, for example 43334.', true); box.focus(); return; }
    say('Looking up ' + zip + '…');
    table(zip[0]).then(function (d) {
      var i = d.z[zip];
      if (i == null) {
        say('We could not find ZIP code ' + zip + '. Check the five numbers, or choose your state on the map.', true);
        count('zip/not-found');
        return;
      }
      var st = d.c[i][0], county = d.c[i][1], here = typeof STATE !== 'undefined' ? STATE : '';
      count((county ? 'zip/county/' : 'zip/state-only/') + st.toLowerCase());
      var select = document.getElementById('county');
      var option = county && select && st === here ? [].filter.call(select.options, function (o) { return o.value === county; })[0] : null;
      if (option) {
        select.value = county;
        select.dispatchEvent(new Event('change', {bubbles: true}));
        say('ZIP code ' + zip + ' is in ' + option.textContent + '. Its local contacts are below.');
        var start = document.getElementById('county-start');
        if (start && start.scrollIntoView) start.scrollIntoView({behavior: 'smooth', block: 'start'});
        return;
      }
      var pages = typeof STATE_PAGES !== 'undefined' ? STATE_PAGES : {};
      if (!Object.prototype.hasOwnProperty.call(pages, st)) { say('ZIP code ' + zip + ' is outside the states this guide covers. Choose a place on the map.', true); return; }
      say('Opening ' + (county || 'your state') + '…');
      location.href = (pages[st] || './') + (county ? '?county=' + encodeURIComponent(county) : '') + '#county-start';
    }).catch(function () {
      say('The ZIP lookup did not load. Check your connection, or choose your state and county below.', true);
    });
  });
  // A shared link such as ?zip=43334 fills the box and looks it up.
  var asked = new URLSearchParams(location.search).get('zip');
  if (asked && /^[0-9]{5}$/.test(asked) && !new URLSearchParams(location.search).get('county')) {
    box.value = asked;
    if (form.requestSubmit) form.requestSubmit(); else form.dispatchEvent(new Event('submit', {cancelable: true}));
  }

  // "Text or email these contacts": the county panel's names and phone numbers, sent from the visitor's own phone.
  var send = document.getElementById('county-send'), panel = document.getElementById('county-panel'), select = document.getElementById('county');
  if (!send || !panel || !select) return;
  var said = document.getElementById('county-send-said'), links = document.getElementById('county-send-links');
  function contacts() {
    var seen = {}, rows = [];
    [].forEach.call(panel.querySelectorAll('a[href^="tel:"]'), function (a) {
      var phone = a.textContent.replace(/^Call\s+/i, '').trim(), box = a.closest('article,section,div') || panel, head = null, el = a;
      // The nearest heading before the phone number, inside its card.
      while (el && el !== panel && !head) {
        var prev = el.previousElementSibling;
        while (prev && !head) { if (/^H[2-4]$/.test(prev.tagName)) head = prev; else { var inner = prev.querySelectorAll ? prev.querySelectorAll('h2,h3,h4') : []; if (inner.length) head = inner[inner.length - 1]; } prev = prev.previousElementSibling; }
        el = el.parentElement;
      }
      // An organization named in bold beside the number ("Wayne County Veterans Affairs") beats the section heading.
      var own = a.parentElement && a.parentElement.querySelector('strong'), name = own && own.compareDocumentPosition(a) & 4 ? own.textContent.trim() : head ? head.textContent.trim() : '', key = name + '|' + phone;
      if (!phone || seen[key] || /^(911|988)$/.test(phone.replace(/\D/g, ''))) return;
      seen[key] = 1;
      rows.push((name ? name + ': ' : '') + phone);
    });
    return rows;
  }
  function message() {
    var label = select.options[select.selectedIndex] ? select.options[select.selectedIndex].textContent : select.value;
    var u = new URL(location.href); u.search = ''; u.hash = 'county-start'; u.searchParams.set('county', select.value);
    return {title: 'Local contacts for ' + label, text: 'Local contacts for ' + label + ' (free; call to confirm hours):\n' + contacts().join('\n') + '\nMore help: ' + u.href};
  }
  function refresh() { send.hidden = !(select.value && panel.querySelector('a[href^="tel:"]')) || panel.hidden; links.innerHTML = ''; said.textContent = ''; }
  select.addEventListener('change', function () { setTimeout(refresh, 0); });
  if (window.MutationObserver) new MutationObserver(refresh).observe(panel, {childList: true, subtree: false});
  refresh();
  document.getElementById('county-send-btn').addEventListener('click', function () {
    var m = message();
    count('county-send/' + (navigator.share ? 'share' : 'links'));
    if (navigator.share) { navigator.share({title: m.title, text: m.text}).catch(function () {}); return; }
    var body = encodeURIComponent(m.text);
    links.innerHTML = '<a href="sms:?&amp;body=' + body + '">Text message</a><a href="mailto:?subject=' + encodeURIComponent(m.title) + '&amp;body=' + body + '">Email</a>';
    said.textContent = 'Choose how to send them. Nothing is sent until you send it.';
    links.querySelector('a').focus();
  });
}());
