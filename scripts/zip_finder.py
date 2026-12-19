"""The guide's "Type your ZIP code" box (December 19, 2026).

Visit counts (November 19 to December 19, 2026) put the guide's home page first (610 visits) and the Michigan, Utah,
Kentucky and Texas pages next, with half of visitors on phones. VA's facility locator, 211, findhelp.org and the
National Resource Directory all start with a ZIP code; the guide started with a map of 50 states and a county menu.
The box takes a ZIP code and opens that county's first local contacts (its county veterans service office, aging
agency and the rest the county panel shows), on this page or on the right state's page.

The ZIP table is data/public/zip-county/z<first digit>.json (scripts/build_zip_counties.py, from the Census Bureau's
2020 ZCTA to County Relationship File). The page reads only the one small file for the ZIP's first digit, keeps the
ZIP on the device, and the visit counter hears only whether a county was found (assets/zip-finder.js).
"""

CSS = ('.zip-start{background:#fff;border:2px solid #335947;border-radius:14px;padding:14px 18px 10px;margin:12px 0 18px;max-width:760px}'
       '.zip-start h3{margin:0 0 8px;font-size:21px}.zip-row{display:flex;flex-wrap:wrap;gap:10px;align-items:flex-end}'
       '.zip-row>div{flex:1 1 180px}.zip-row label{display:block;font-weight:700;margin-bottom:4px}'
       '#zip-q{width:100%;font-size:24px;min-height:56px;letter-spacing:.06em;padding:8px 12px;border:2px solid #6f8279;border-radius:8px}'
       '#zip-q::placeholder{letter-spacing:0;font-size:19px}'
       '.zip-row button{min-height:56px;padding:0 22px;font-size:19px;font-weight:700;border:0;border-radius:10px;background:#335947;color:#fff;cursor:pointer}'
       '#zip-status{margin:8px 0 4px;font-size:16px}#zip-status.bad{color:#8f1d1d;font-weight:700}'
       '.county-send{margin:14px 0 6px}.county-send button{min-height:52px;padding:0 20px;font-size:18px;font-weight:700;border-radius:10px;border:2px solid #335947;background:#fff;color:#335947;cursor:pointer}'
       '.county-send-links{display:flex;flex-wrap:wrap;gap:10px;margin-top:10px}.county-send-links a{display:inline-flex;align-items:center;min-height:48px;padding:0 16px;border-radius:10px;background:#335947;color:#fff;font-weight:700;text-decoration:none}'
       '@media print{.zip-start,.county-send{display:none}}')

# Under the county's contacts: send them by text or email from the visitor's own phone (assets/zip-finder.js). Nothing
# is sent by the guide; the visitor's own share sheet, messages or mail app opens with the names and phone numbers.
SEND = ('<div id="county-send" class="county-send" hidden><button type="button" id="county-send-btn">'
        '<span aria-hidden="true">📤</span> Text or email these contacts</button>'
        '<p id="county-send-said" class="small" role="status" aria-live="polite"></p><div id="county-send-links" class="county-send-links"></div></div>')


def form(home):
    """The box. On the home page it opens the map section ("Where do you need help?"); on a state page it heads the
    county section, where the map is folded away."""
    title = ('<h3 id="zip-start-title"><span aria-hidden="true">📍</span> Fastest: type your ZIP code</h3>' if home else
             '<h3 id="zip-start-title"><span aria-hidden="true">📍</span> Find your county by ZIP code</h3>')
    return ('<form id="zip-start" class="zip-start" role="search" aria-labelledby="zip-start-title" novalidate>' + title +
            '<div class="zip-row"><div><label for="zip-q">ZIP code</label><input id="zip-q" name="zip" inputmode="numeric" '
            'autocomplete="postal-code" maxlength="5" pattern="[0-9]{5}" placeholder="Example: 43334" aria-describedby="zip-status"></div>'
            '<button type="submit">Find my local contacts</button></div>'
            '<p id="zip-status" class="small" role="status" aria-live="polite">Opens your county veterans service office and other '
            'free local contacts, in any state. We don&rsquo;t save your ZIP code.</p></form>')


def add(text, home):
    """Put the box into a built guide page and its style into the page's head."""
    assert text.count('</style>') >= 1 and 'id="zip-start"' not in text
    text = text.replace('</style>', CSS + '</style>', 1)
    panel = '<div id="county-panel" class="county-panel" aria-live="polite"></div>'
    assert text.count(panel) == 1, 'county panel'
    text = text.replace(panel, panel + SEND, 1)
    if home:
        anchor = 'U.S. territories are listed under the map.</p>'
        assert text.count(anchor) == 1, 'home map intro'
        return text.replace(anchor, anchor + form(True), 1)
    anchor = '<section id="county-start" aria-labelledby="county-title">'
    assert text.count(anchor) == 1, 'county section'
    return text.replace(anchor, anchor + form(False), 1)
