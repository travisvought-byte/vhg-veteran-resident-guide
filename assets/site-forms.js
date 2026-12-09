/* Shared form intake for Travis Vought's sites.
 * Sends a form to the "Website submissions (all sites)" Wix form on vethomeguard.org,
 * so entries land in the Wix Forms dashboard and the owner gets Wix's email alert,
 * instead of opening the visitor's email app. Master copy: ops/forms/site-forms.js
 * in the project folder; each site keeps an identical copy.
 *
 * SiteForms.send({type, fields, name, email, phone, organization, place, website, details})
 *   type:   which form, e.g. "Afromaps: add a listing"
 *   fields: every field as [label, value] pairs, in order (all of them are kept)
 * Returns a Promise that resolves on success and rejects on any failure, so the page
 * can fall back to email. The client ID is a public identifier (anonymous visitor only).
 */
(function () {
  'use strict';
  var API = 'https://www.wixapis.com';
  var CLIENT = '1f352b34-22e5-4b00-81b1-662f43a98478';
  var FORM = '57b300cd-2173-441f-8598-021da58b4f87';
  var MAX = { form_type: 200, source_site: 200, page_url: 500, name: 300, organization: 300, email: 300,
    phone: 100, place: 300, website: 1000, details: 5000, all_fields: 10000 };
  var KEY = 'siteforms-token';

  function post(path, body, token) {
    var h = { 'Content-Type': 'application/json' };
    if (token) h.Authorization = token;
    return fetch(API + path, { method: 'POST', headers: h, body: JSON.stringify(body), credentials: 'omit' })
      .then(function (r) {
        if (!r.ok) throw new Error('Form service answered ' + r.status);
        return r.json();
      });
  }

  function token() {
    try {
      var t = JSON.parse(sessionStorage.getItem(KEY) || 'null');
      if (t && t.until > Date.now()) return Promise.resolve(t.value);
    } catch (e) { /* storage off: mint a fresh one */ }
    return post('/oauth2/token', { clientId: CLIENT, grantType: 'anonymous' }).then(function (j) {
      if (!j.access_token) throw new Error('No visitor token');
      try {
        sessionStorage.setItem(KEY, JSON.stringify({ value: j.access_token,
          until: Date.now() + Math.max(60, (j.expires_in || 3600) - 300) * 1000 }));
      } catch (e) { /* fine */ }
      return j.access_token;
    });
  }

  function clip(k, v) {
    v = String(v == null ? '' : v).trim();
    return v.length > MAX[k] ? v.slice(0, MAX[k] - 1) + '…' : v;
  }

  function send(o) {
    var fields = (o.fields || []).filter(function (p) { return p && String(p[1] || '').trim(); });
    var all = fields.map(function (p) { return p[0] + ': ' + String(p[1]).trim(); }).join('\n');
    var s = { form_type: o.type, source_site: location.hostname || 'unknown',
      page_url: location.href.split('#')[0].split('?')[0], all_fields: all };
    ['name', 'email', 'phone', 'organization', 'place', 'website', 'details'].forEach(function (k) {
      if (o[k] && String(o[k]).trim()) s[k] = o[k];
    });
    Object.keys(s).forEach(function (k) { s[k] = clip(k, s[k]); if (!s[k]) delete s[k]; });
    if (!s.form_type) return Promise.reject(new Error('Missing form type'));
    if (!window.fetch) return Promise.reject(new Error('Old browser'));
    return token().then(function (t) {
      return post('/form-submission-service/v4/submissions', { submission: { formId: FORM, submissions: s } }, t)
        .catch(function () {
          try { sessionStorage.removeItem(KEY); } catch (e) { /* fine */ }
          return token().then(function (t2) {
            return post('/form-submission-service/v4/submissions', { submission: { formId: FORM, submissions: s } }, t2);
          });
        });
    }).then(function (j) {
      if (!j || !j.submission || !j.submission.id) throw new Error('Not saved');
      return j.submission.id;
    });
  }

  /* Puts a polite status line under a form and returns a setter. */
  function status(form) {
    var el = form.querySelector('[data-form-status]');
    if (!el) {
      el = document.createElement('p');
      el.setAttribute('data-form-status', '');
      el.setAttribute('role', 'status');
      el.setAttribute('aria-live', 'polite');
      el.className = 'form-status';
      form.appendChild(el);
    }
    return function (text) { el.textContent = text; };
  }

  /* Auto-wiring: <form data-siteform="High Ground: RSVP">
   * sends every filled control (label: value) with no page code. Controls map to the
   * intake's columns by data-field, name or autocomplete (name, email, phone,
   * organization, place, website, details). If saving fails, the visitor's email app opens,
   * addressed to data-mailto or else to the page's first mailto link.
   * A select with data-hash-select picks the option whose data-hash matches the
   * address's #hash, and an option's data-hint becomes the placeholder of the form's
   * [data-hint-target] box. data-thanks sets the thank-you line. */
  var MAP = { name: 'name', 'full-name': 'name', email: 'email', tel: 'phone', phone: 'phone',
    organization: 'organization', org: 'organization', 'address-level2': 'place', city: 'place',
    place: 'place', url: 'website', website: 'website', details: 'details', message: 'details' };

  function labelOf(el) {
    if (el.getAttribute('data-label')) return el.getAttribute('data-label');
    var l = (el.labels && el.labels[0]) ? el.labels[0].textContent : (el.getAttribute('aria-label') || el.name || '');
    return l.replace(/\((required|optional)\)/ig, '').replace(/\s+/g, ' ').trim();
  }

  function collect(form) {
    var out = [], map = {}, groups = {};
    Array.prototype.forEach.call(form.elements, function (el) {
      if (!el.name && !el.id) return;
      var t = (el.type || '').toLowerCase();
      if (/^(submit|button|reset|hidden|file|image)$/.test(t) || el.tagName === 'BUTTON' || el.tagName === 'FIELDSET') return;
      if (t === 'checkbox' || t === 'radio') {
        var fs = el.closest ? el.closest('fieldset') : null;
        var leg = fs && fs.querySelector('legend');
        if (leg) {
          var key = leg.textContent.replace(/\s+/g, ' ').trim();
          if (!groups[key]) { groups[key] = []; out.push([key, groups[key]]); }
          if (el.checked) groups[key].push(el.value && el.value !== 'on' ? el.value : labelOf(el));
          return;
        }
        if (t === 'radio') { if (el.checked) out.push([el.name, el.value]); return; }
        out.push([labelOf(el), el.checked ? 'Yes' : 'No']);
        return;
      }
      var v = el.tagName === 'SELECT' && el.selectedIndex >= 0 && el.value
        ? el.options[el.selectedIndex].text : el.value;
      v = String(v || '').trim();
      if (!v) return;
      out.push([labelOf(el), v]);
      var f = el.getAttribute('data-field') || MAP[(el.getAttribute('autocomplete') || '').toLowerCase()] || MAP[(el.name || '').toLowerCase()];
      if (f && !map[f]) map[f] = v;
    });
    out = out.map(function (p) { return [p[0], Array.isArray(p[1]) ? (p[1].join(', ') || 'None ticked') : p[1]]; });
    try {
      var ref = document.referrer && document.referrer.split('#')[0];
      if (ref && ref !== location.href.split('#')[0]) out.push(['Came from', ref]);
    } catch (e) { /* no referrer */ }
    if (!map.details) {
      var longest = '';
      Array.prototype.forEach.call(form.querySelectorAll('textarea'), function (x) { if (x.value.trim().length > longest.length) longest = x.value.trim(); });
      if (longest) map.details = longest;
    }
    return { fields: out, map: map };
  }

  function wire(form) {
    var type = form.getAttribute('data-siteform');
    /* Fields with data-from-query="key" start with ?key=... from the link that opened the page. */
    try {
      var qs = new URLSearchParams(location.search);
      Array.prototype.forEach.call(form.querySelectorAll('[data-from-query]'), function (el) {
        var v = qs.get(el.getAttribute('data-from-query'));
        if (v && !el.value) el.value = v.slice(0, 300);
      });
    } catch (e) { /* old browser: fields start empty */ }
    var sel = form.querySelector('select[data-hash-select]');
    var target = form.querySelector('[data-hint-target]');
    var hint = function () {
      if (!sel || !target) return;
      var o = sel.options[sel.selectedIndex];
      var h = o && o.getAttribute('data-hint');
      var txt = form.querySelector('[data-hint-text]');
      if (txt) txt.textContent = h || txt.getAttribute('data-hint-text') || '';
      else target.placeholder = h || target.getAttribute('data-default-hint') || '';
    };
    var pick = function (focus) {
      if (!sel) return;
      var h = location.hash.replace(/^#/, '');
      Array.prototype.forEach.call(sel.options, function (o, i) {
        if (h && o.getAttribute('data-hash') === h) {
          sel.selectedIndex = i;
          if (focus) { form.scrollIntoView(); sel.focus(); }
        }
      });
      hint();
    };
    if (sel) {
      if (target && !target.hasAttribute('data-default-hint')) target.setAttribute('data-default-hint', target.placeholder || '');
      sel.addEventListener('change', hint);
      window.addEventListener('hashchange', function () { pick(true); });
      pick(false);
    }
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (form.reportValidity && !form.reportValidity()) return;
      var c = collect(form), say = status(form), btn = form.querySelector('[type=submit]');
      var kind = sel && sel.value ? ': ' + sel.options[sel.selectedIndex].text : '';
      var byEmail = function () {
        var to = form.getAttribute('data-mailto');
        if (!to) {
          /* No address on the form: reuse the page's own contact link. */
          var a = document.querySelector('a[href^="mailto:"]');
          to = a ? a.getAttribute('href').slice(7).split('?')[0] : '';
        }
        if (!to) return false;
        var who = c.map.name || c.map.organization || '';
        location.href = 'mailto:' + to + '?subject=' + encodeURIComponent(type + kind + (who ? ': ' + who : '')) +
          '&body=' + encodeURIComponent(c.fields.map(function (p) { return p[0] + ': ' + p[1]; }).join('\n'));
        return true;
      };
      if (btn) btn.disabled = true;
      say('Sending...');
      var o = { type: type + kind, fields: c.fields };
      Object.keys(c.map).forEach(function (k) { o[k] = c.map[k]; });
      send(o).then(function () {
        form.reset();
        pick(false);
        say(form.getAttribute('data-thanks') || 'Thank you. We got it and will be in touch.');
      }, function () {
        say(byEmail() ? 'That did not go through, so your email app is opening with your answers filled in. Press send there.'
          : 'That did not go through. Please try again in a minute.');
      }).then(function () { if (btn) btn.disabled = false; });
    });
  }


  /* Mail links: <a href="mailto:...?subject=...&body=..." data-siteform-link="Guide: correction">
   * opens a small window with the email's text ready to edit, and Send saves it to the intake.
   * "Use email instead" (and any browser without <dialog>) keeps the plain email link.
   * data-siteform-note replaces the line that says where the note goes. */
  var dlg, opener;
  function mailParts(href) {
    var q = new URLSearchParams(href.split('?')[1] || '');
    return { to: href.slice(7).split('?')[0], subject: q.get('subject') || '', body: q.get('body') || '' };
  }
  function mailHref(to, subject, body) {
    return 'mailto:' + to + '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);
  }
  function dialog() {
    if (dlg) return dlg;
    var css = document.createElement('style');
    css.textContent = '.sf-dialog{max-width:36rem;width:calc(100% - 2rem);border:1px solid #555;border-radius:8px;padding:1.25rem;background:#fff;color:#1a1a1a;font:inherit}' +
      '.sf-dialog::backdrop{background:rgba(0,0,0,.55)}.sf-dialog h2{margin:0 0 .5rem;font-size:1.25rem}' +
      '.sf-dialog label{display:block;margin:.75rem 0 .25rem;font-weight:600}.sf-dialog textarea,.sf-dialog input{width:100%;box-sizing:border-box;font:inherit;padding:.5rem;border:1px solid #555;border-radius:4px;background:#fff;color:#1a1a1a}' +
      '.sf-dialog .sf-about{margin:0;color:#333}.sf-dialog .sf-small{font-size:.9rem;color:#333}.sf-dialog .sf-actions{display:flex;flex-wrap:wrap;gap:.75rem;align-items:center}' +
      '.sf-dialog button{font:inherit;padding:.55rem 1rem;min-height:44px;border-radius:4px;border:1px solid #1a1a1a;background:#fff;color:#1a1a1a;cursor:pointer}' +
      '.sf-dialog .sf-send{background:#1a1a1a;color:#fff}.sf-dialog a{color:#0b4f8a}.sf-dialog :focus-visible{outline:3px solid #0b4f8a;outline-offset:2px}';
    document.head.appendChild(css);
    dlg = document.createElement('dialog');
    dlg.className = 'sf-dialog';
    dlg.setAttribute('aria-labelledby', 'sf-title');
    dlg.innerHTML = '<form class="sf-form" novalidate><h2 id="sf-title">Send us a note</h2><p class="sf-about"></p>' +
      '<label for="sf-msg">Your note</label><textarea id="sf-msg" rows="9" required></textarea>' +
      '<label for="sf-name">Your name (optional)</label><input id="sf-name" autocomplete="name">' +
      '<label for="sf-email">Your email, if you would like a reply (optional)</label><input id="sf-email" type="email" autocomplete="email">' +
      '<p class="sf-small"></p><p class="sf-actions"><button type="submit" class="sf-send">Send</button>' +
      '<button type="button" class="sf-close">Cancel</button><a class="sf-mail" href="">Use email instead</a></p>' +
      '<p class="sf-status" role="status" aria-live="polite"></p></form>';
    document.body.appendChild(dlg);
    dlg.querySelector('.sf-close').addEventListener('click', function () { dlg.close(); });
    dlg.addEventListener('close', function () { if (opener && opener.focus) opener.focus(); });
    dlg.querySelector('form').addEventListener('submit', function (e) {
      e.preventDefault();
      var f = e.target, msg = f.querySelector('#sf-msg'), say = f.querySelector('.sf-status'), btn = f.querySelector('.sf-send');
      if (!msg.value.trim()) { say.textContent = 'Please write your note first.'; msg.focus(); return; }
      var m = dlg._mail, name = f.querySelector('#sf-name').value.trim(), email = f.querySelector('#sf-email').value.trim();
      btn.disabled = true;
      say.textContent = 'Sending...';
      send({ type: dlg._type, fields: [['About', m.subject], ['Note', msg.value], ['Name', name], ['Email', email], ['Link opened from', location.href.split('#')[0]]],
        name: name, email: email, details: msg.value }).then(function () {
        say.textContent = 'Thank you. We got your note.';
        btn.hidden = true;
        f.querySelector('.sf-close').textContent = 'Close';
        f.querySelector('.sf-close').focus();
      }, function () {
        btn.disabled = false;
        say.textContent = 'That did not go through, so your email app is opening with your note filled in. Press send there.';
        location.href = mailHref(m.to, m.subject, msg.value + (name ? '\n\n' + name : ''));
      });
    });
    return dlg;
  }
  function openNote(a) {
    var d = dialog(), m = mailParts(a.getAttribute('href')), f = d.querySelector('form');
    d._mail = m;
    d._type = a.getAttribute('data-siteform-link');
    f.reset();
    f.querySelector('.sf-about').textContent = m.subject;
    f.querySelector('#sf-msg').value = m.body;
    f.querySelector('.sf-small').textContent = a.getAttribute('data-siteform-note') ||
      'This saves your note to a private form that only the people who run this site can read.';
    f.querySelector('.sf-mail').setAttribute('href', a.getAttribute('href'));
    f.querySelector('.sf-status').textContent = '';
    var btn = f.querySelector('.sf-send');
    btn.hidden = false; btn.disabled = false;
    f.querySelector('.sf-close').textContent = 'Cancel';
    opener = a;
    d.showModal();
    var msg = f.querySelector('#sf-msg');
    msg.focus();
    try { msg.setSelectionRange(msg.value.length, msg.value.length); } catch (e) { /* fine */ }
  }
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[data-siteform-link]') : null;
    if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    if (!/^mailto:/i.test(a.getAttribute('href') || '') || !window.fetch) return;
    if (typeof HTMLDialogElement !== 'function' || !HTMLDialogElement.prototype.showModal) return;
    e.preventDefault();
    openNote(a);
  });

  function init() {
    Array.prototype.forEach.call(document.querySelectorAll('form[data-siteform]'), wire);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();

  window.SiteForms = { send: send, status: status, collect: collect, openNote: openNote };
})();
