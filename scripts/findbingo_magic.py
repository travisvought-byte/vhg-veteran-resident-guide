"""findbingo.org/magic/: a free, unofficial Magic: The Gathering store finder, store price index and beginner's guide.

Owner direction, December 3, 2026: a map of the stores, WPN and not, plus "an index of pricing at shops where their
online store is public locally. So people can not only find like the best store locally, but at the best prices, or
ones that ship farther distances", as "the perfect guide that somebody would want if they wanted to start playing
Magic the Gathering and didn't want to deal with the corporate bullshit". Ohio first, inside findbingo.org.

Self-contained, so it can move to its own site later: findbingo_site.make_findbingo calls make_pages() and serves the
pages at findbingo.org/magic/; nothing here imports findbingo_site. The data is data/magic/<st>-stores.json and
<st>-prices.json, written monthly by scripts/magic/mine.py (.github/workflows/magic-index.yml).

Rules for the pages:
- A store is listed when Wizards lists it in the Wizards Play Network, or when its own website mentions Magic.
  No store pays to be listed or placed, and the order is by town (or by distance after a ZIP search), never by money.
- Prices are what each store's public online shop showed on the day it was read, beside TCGplayer's market price
  for the same sealed product. Only listings that match exactly one TCGplayer product are compared.
- No counts of stores in page text (findbingo.org rule, November 16, 2026). No card pictures (Wizards' art).
- Every page carries Wizards' Fan Content Policy notice.
"""
import json
import math
import re
import statistics
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import quote

import place_map

SITE = 'https://www.findbingo.org'
EMAIL = 'travis@vethomeguard.org'
DATA = 'data/magic'
# (code, name, folder) for each state with a store list, in the order they went live.
LIVE = (('OH', 'Ohio', 'ohio'),)
# Rough boxes around each state, so a store placed in the wrong state by a source is caught at build time.
BOUNDS = {'OH': (38.3, 42.4, -85.0, -80.4)}
WPN_LOCATOR = 'https://locator.wizards.com/'
FAN_NOTICE = ('This guide is unofficial Fan Content permitted under the Fan Content Policy. Not approved/endorsed by Wizards. '
              'Portions of the materials used are property of Wizards of the Coast. ©Wizards of the Coast LLC.')
KIND_ORDER = ('beginner box', 'starter kit', 'starter collection', 'commander deck', 'commander deck collector', 'play booster pack',
              'play booster box', 'bundle', 'prerelease pack', 'gift bundle', 'collector booster pack', 'collector booster box',
              'jumpstart booster pack', 'jumpstart booster box', 'set booster box', 'draft booster box')
KIND_HEADS = {
    'beginner box': 'Beginner boxes', 'starter kit': 'Starter kits', 'starter collection': 'Starter collections',
    'commander deck': 'Commander decks (ready to play)', 'commander deck collector': "Commander decks, collector's editions",
    'play booster pack': 'Play booster packs', 'play booster box': 'Play booster boxes', 'bundle': 'Bundles',
    'prerelease pack': 'Prerelease packs', 'gift bundle': 'Gift bundles', 'collector booster pack': 'Collector booster packs',
    'collector booster box': 'Collector booster boxes', 'jumpstart booster pack': 'Jumpstart packs', 'jumpstart booster box': 'Jumpstart boxes',
    'set booster box': 'Set booster boxes', 'draft booster box': 'Draft booster boxes'}
PLATFORMS = {'binderpos': 'BinderPOS (Shopify)', 'shopify': 'Shopify', 'crystal-commerce': 'Crystal Commerce', 'tcgplayer-pro': 'TCGplayer Pro',
             'square': 'Square', 'wix': 'Wix', 'woocommerce': 'WooCommerce', 'bigcommerce': 'BigCommerce', 'squarespace': 'Squarespace',
             'ecwid': 'Ecwid', 'godaddy': 'GoDaddy'}
SHOP_PLATFORMS = set(PLATFORMS)
STORE_KEYS = {'id', 'name', 'address', 'city', 'zip', 'lat', 'lon', 'pin', 'website', 'phone', 'wpn', 'wpn_premium', 'platform', 'ships',
              'magic_on_site', 'site_status', 'site_read_on', 'offers_read_on', 'source', 'source_url', 'osm'}
PHONE = re.compile(r'^\d{3}-\d{3}-\d{4}$')
COUNT_WORDS = re.compile(r'\b\d[\d,]* (game )?(stores?|shops?|locations?|places?|counties|listings?)\b', re.I)


def date_label(iso):
    d = date.fromisoformat(iso)
    return d.strftime('%B ') + str(d.day) + d.strftime(', %Y')


def money(x):
    return f'${x:,.2f}'


def maps(q):
    return 'https://www.google.com/maps/search/?api=1&query=' + quote(q, safe='')


# ---- Data --------------------------------------------------------------------------------------------------

def load(root):
    """[{code, name, folder, stores, prices}] for each live state whose store list exists."""
    out = []
    for code, name, folder in LIVE:
        sp, pp = root / DATA / f'{code.lower()}-stores.json', root / DATA / f'{code.lower()}-prices.json'
        if not sp.exists():
            continue
        stores = json.loads(sp.read_text())
        prices = json.loads(pp.read_text()) if pp.exists() else {'checked_on': stores['checked_on'], 'items': [], 'offers': []}
        validate(code, stores, prices)
        out.append({'code': code, 'name': name, 'folder': folder, 'stores': stores, 'prices': prices})
    return out


def validate(code, stores, prices):
    assert stores['state'] == code and date.fromisoformat(stores['checked_on']), code
    lat0, lat1, lon0, lon1 = BOUNDS[code]
    ids = set()
    for s in stores['stores']:
        assert set(s) <= STORE_KEYS, (s['name'], set(s) - STORE_KEYS)
        assert re.fullmatch(r'[a-z]{2}-[a-z0-9-]+', s['id']) and s['id'] not in ids, s['id']
        ids.add(s['id'])
        assert isinstance(s['name'], str) and s['name'].strip(), s
        assert s.get('wpn') or s.get('magic_on_site'), ('listed without a reason', s['name'])
        if s.get('lat') is not None:
            assert lat0 <= s['lat'] <= lat1 and lon0 <= s['lon'] <= lon1, ('outside the state', s['name'])
            assert s.get('pin') in ('openstreetmap', 'census', 'zip'), ('where the pin came from', s['name'])
        for k in ('website', 'source_url', 'osm'):
            assert not s.get(k) or s[k].startswith(('https://', 'http://')), (k, s['name'])
        assert not s.get('phone') or PHONE.match(s['phone']), ('phone', s['name'], s.get('phone'))
        assert not any('@' in str(v) for v in s.values()), ('no email addresses', s['name'])
        for k in ('site_read_on', 'offers_read_on'):
            assert not s.get(k) or date.fromisoformat(s[k]) <= date.fromisoformat(stores['checked_on']), (k, s['name'])
    items = {i['id'] for i in prices['items']}
    assert all(i['market'] > 0 and i['url'].startswith('https://') for i in prices['items'])
    for o in prices['offers']:
        assert o['store'] in ids, ('offer from an unlisted store', o['store'])
        assert not o.get('item') or o['item'] in items, o
        assert o['price'] > 0 and o['url'].startswith('https://'), o


def pages_for(root):
    """The section's addresses for the sitemap."""
    states = load(root)
    if not states:
        return []
    out = ['magic/', 'magic/start/']
    for s in states:
        out += [f"magic/{s['folder']}/"] + ([f"magic/{s['folder']}/prices/"] if compared(s) else [])
    return out


def dates_for(root):
    """{sitemap address: the date its store list or price check was read} for the sitemap's lastmod. The start guide
    has no list behind it, so it gets none."""
    states = load(root)
    out = {f"magic/{s['folder']}/": s['stores']['checked_on'] for s in states}
    out.update({f"magic/{s['folder']}/prices/": s['prices']['checked_on'] for s in states if compared(s)})
    if states:
        out['magic/'] = max(s['stores']['checked_on'] for s in states)
    return out


def compared(s):
    return [o for o in s['prices']['offers'] if o.get('item')]


# ---- Page shell -------------------------------------------------------------------------------------------

# Three plain cards, fanned: decoration beside the heading (no Wizards art), hidden from screen readers.
FAN_ART = ('<svg class="mfan" viewBox="0 0 92 70" width="92" height="70" aria-hidden="true" focusable="false">'
           '<g stroke="#fff" stroke-width="2.5"><rect x="10" y="12" width="34" height="48" rx="4" fill="#2f6fb5" transform="rotate(-14 27 36)"/>'
           '<rect x="29" y="8" width="34" height="48" rx="4" fill="#2f8a4d"/>'
           '<rect x="48" y="12" width="34" height="48" rx="4" fill="#c8382c" transform="rotate(14 65 36)"/></g>'
           '<g fill="none" stroke="#fff" stroke-width="2"><rect x="34" y="13" width="24" height="17" rx="2"/><path d="M34 36h24M34 41h18M34 46h21"/></g></svg>')


def _json_ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace('</', '<\\/') + '</script>'


def crumbs(*pairs):
    items = [('Find Bingo', SITE + '/'), ('Magic: The Gathering', SITE + '/magic/')] + [(n, f'{SITE}/{p}') for n, p in pairs]
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList',
            'itemListElement': [{'@type': 'ListItem', 'position': i, 'name': n, 'item': u} for i, (n, u) in enumerate(items, 1)]}


def questions(faq):
    html = ('<section class="faq" aria-labelledby="faq-title"><h2 id="faq-title">Common questions</h2>'
            + ''.join(f'<h3>{escape(q)}</h3><p>{escape(a)}</p>' for q, a in faq) + '</section>')
    ld = {'@context': 'https://schema.org', '@type': 'FAQPage',
          'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}
    return html, ld


def section_nav(root_up, states, current):
    links = [('Magic home', 'magic/'), ('Start here', 'magic/start/')]
    for s in states:
        links.append((f"{s['name']} stores", f"magic/{s['folder']}/"))
        if compared(s):
            links.append((f"{s['name']} prices", f"magic/{s['folder']}/prices/"))
    return ('<nav class="mnav" aria-label="Magic: The Gathering guide"><ul>'
            + ''.join(f'<li><a href="{root_up}{p}"' + (' aria-current="page"' if p == current else '') + f'>{escape(label)}</a></li>'
                      for label, p in links) + '</ul></nav>')


def footer(root_up, checked_on):
    return ('<footer><p>This Magic: The Gathering guide is a free part of FindBingo.org from '
            '<a href="https://www.vethomeguard.org/">Veteran Home Guardians</a>. No store pays to be listed or placed higher, '
            'and nothing in the lists is an ad.</p>'
            f'<p>{escape(FAN_NOTICE)}</p>'
            '<p>Market prices are TCGplayer’s, from tcgcsv.com’s daily copy. FindBingo.org is not part of TCGplayer or Wizards of the Coast.</p>'
            f'<p class="noprint">Questions, corrections or a store we missed: <a href="mailto:{EMAIL}?subject=Magic%20store%20guide">{EMAIL}</a> · '
            'Made by <a href="https://travisvought.com/">Travis Vought</a></p>'
            f'<p class="noprint">More free guides: <a href="{root_up}">Find Bingo</a> (bingo games near you) · '
            '<a href="https://mobilitytalk.org/states/">Mobility Talk</a> (getting there with a disability) · '
            '<a href="https://guide.vethomeguard.org/">Veteran Resource Guide</a></p>'
            f'<p class="noprint"><a href="{root_up}about/">About and contact</a> · <a href="{root_up}privacy/">Privacy</a> · '
            f'<a href="{root_up}terms/">Terms of use</a> · <a href="{root_up}advertise/">Advertise on Find Bingo</a></p>'
            f'<p class="noprint">Stores and prices checked {date_label(checked_on)}.</p></footer>')


def page(path, title, description, heading, lead, body, ctx, ld=(), scripts=''):
    """A page at findbingo.org/<path> (path ends in a slash). ctx: style, analytics, logo, states, checked_on."""
    root_up = '../' * path.count('/')
    url = f'{SITE}/{path}'
    assert not COUNT_WORDS.search(re.sub(r'<[^>]+>', ' ', heading + ' ' + lead + ' ' + body)), ('no store counts in page text', path)
    head = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
            f'<title>{escape(title)}</title>\n<meta name="description" content="{escape(description)}">\n<link rel="canonical" href="{url}">\n'
            f'<meta property="og:type" content="website"><meta property="og:site_name" content="Find Bingo"><meta property="og:title" content="{escape(heading)}">'
            f'<meta property="og:description" content="{escape(description)}"><meta property="og:url" content="{url}">'
            f'<meta property="og:image" content="{SITE}/ohio/assets/vhg-logo.png">\n'
            + ctx['style'] + ''.join('\n' + _json_ld(x) for x in ld) + '\n</head>')
    brand = (f'<a href="{root_up}">FindBingo.org</a> · ' + (f'<a href="{root_up}magic/">Magic: The Gathering</a> · ' if path != 'magic/' else '')
             + 'free and unofficial, from Veteran Home Guardians')
    return (head + '<body id="top"><a class="skip" href="#main">Skip to the page</a>'
            f'<header><div class="htop">{ctx["logo"]}{FAN_ART}</div><p class="brand">{brand}</p><h1>{escape(heading)}</h1>'
            f'<p class="lead">{escape(lead)}</p></header>'
            f'<main id="main">{section_nav(root_up, ctx["states"], path)}{body}</main>'
            f'{footer(root_up, ctx["checked_on"])}{scripts}<script>{ctx["analytics"]}</script></body></html>\n')


# ---- The hub: findbingo.org/magic/ ---------------------------------------------------------------------------

def hub_page(ctx):
    states = ctx['states']
    choose = []
    for s in states:
        choose.append((f"magic/{s['folder']}/", f"Find a store in {s['name']}", 'Stores that run Magic nights or sell Magic, on a map, with who ships.'))
        if compared(s):
            choose.append((f"magic/{s['folder']}/prices/", f"Compare {s['name']} store prices",
                           'What stores charge for sealed product, next to the TCGplayer market price.'))
    choose.append(('magic/start/', 'New to Magic? Start here', 'Ways to play, what to buy first, and what a store night is like.'))
    cards = ''.join(f'<li><a href="{href[len("magic/"):]}"><strong>{escape(label)}</strong><span>{escape(sub)}</span></a></li>'
                    for href, label, sub in choose)
    live = ', '.join(s['name'] for s in states)
    body = (f'<ul class="choose">{cards}</ul>'
            '<div class="info">'
            '<h2 id="where">Where this covers</h2>'
            f'<p>Stores are listed for {escape(live)} so far, and more states are coming, one at a time. '
            f'Anywhere else, Wizards’ own <a href="{WPN_LOCATOR}">Store &amp; Event Locator</a> lists the stores in its play network.</p>'
            '<h2 id="how">How the lists are made</h2>'
            '<ul><li><strong>Stores:</strong> every store Wizards lists in its play network for the state, plus game, comic and hobby shops '
            'from OpenStreetMap whose own websites say they sell or play Magic.</li>'
            '<li><strong>Online shops:</strong> we read each store’s own website to see what its online shop runs on and whether it ships.</li>'
            '<li><strong>Prices:</strong> what stores with a public online shop ask for sealed product (decks, packs, boxes and bundles), '
            'beside TCGplayer’s market price for the same thing.</li>'
            '<li><strong>Fresh each month:</strong> everything is checked again every month, and each list shows the day it was read.</li></ul>'
            '<p>No store pays to be here or to be placed higher. We never contact stores for this list, and we read only public pages. '
            f'If a store is missing or wrong, email <a href="mailto:{EMAIL}?subject=Magic%20store%20guide">{EMAIL}</a>.</p>'
            '<h2 id="why">Why this exists</h2>'
            '<p>Starting Magic is easier than it looks, and cheaper than the ads make it seem. You need one deck, a store with a friendly '
            'night, and a straight answer on prices. That’s what this guide is for.</p></div>')
    return page('magic/', 'Magic: The Gathering stores, prices and how to start',
                'Free and unofficial: game stores that run or sell Magic: The Gathering, their online prices next to TCGplayer’s, '
                'and a plain-words guide to starting out.',
                'Play Magic: The Gathering near you', 'Find a local game store, compare what stores charge, and learn how to start without '
                'overspending. Free, unofficial, and no sales pitch.', body, ctx, ld=(crumbs(),))


# ---- The beginner's guide: findbingo.org/magic/start/ ----------------------------------------------------------

FORMATS = (
    ('Commander', 'Usually four players', 'A 100-card deck with one copy of each card (except basic lands), led by a legendary creature, your '
     'commander. Everyone starts at 40 life. It is the most popular way to play at stores, and the easiest to start: buy one ready-made Commander deck.'),
    ('Draft', 'Usually eight players at a table', 'Everyone opens packs, picks one card at a time and passes the rest, then builds a 40-card deck. '
     'You pay an entry fee each time and keep your cards. Everyone starts even, which makes it friendly to new players.'),
    ('Sealed and prerelease', 'Any number', 'Each player opens six packs and builds a 40-card deck from them. Prereleases are sealed events the '
     'weekend before a new set comes out. Most stores run them, and plenty of people there are new.'),
    ('Standard', 'Two players', 'Sixty-card decks made from the last few years of sets. Older sets rotate out on a schedule, so decks change often. '
     'Competitive decks cost a lot to keep up.'),
    ('Pioneer and Modern', 'Two players', 'Sixty-card decks with older cards allowed, and sets never rotate out. Decks hold their value better, '
     'but cost more to start.'),
    ('Pauper', 'Two players', 'Only cards printed as commons are allowed. It is the cheapest way to play competitive Magic.'),
    ('Kitchen table', 'Any number', 'Whatever you and your friends agree on. No rules about which cards you can use.'),
)
WORDS = (
    ('Precon', 'A ready-made deck, sold sealed and playable straight out of the box.'),
    ('Singles', 'Cards sold one at a time. The cheapest way to get the exact cards you want.'),
    ('Sealed product', 'Unopened packs, boxes, bundles and decks.'),
    ('Play booster', 'The standard pack of random cards since 2024, used for both drafting and opening for fun.'),
    ('Bundle', 'A box with several packs, basic lands and a storage box.'),
    ('Collector booster', 'An expensive pack of special versions of cards. Made for collectors, not for building a deck.'),
    ('Foil', 'A shiny version of a card. It plays the same.'),
    ('NM, LP, MP, HP', 'Card condition: near mint, lightly played, moderately played, heavily played. Played cards cost less and work the same.'),
    ('Market price', 'What something recently sold for on TCGplayer, a large online card marketplace. A good yardstick for any price.'),
    ('Proxy', 'A printed stand-in for a card. Many casual groups allow them; official events don’t. Ask first.'),
    ('FNM', 'Friday Night Magic, the weekly event at many stores.'),
    ('WPN', 'Wizards Play Network: the stores that run official Magic events. Our map marks them.'),
    ('Pod', 'The group of players sitting down for one Commander game.'),
    ('Rule zero', 'The talk before a Commander game about how strong everyone’s decks are, so the game is fair. Wizards’ number scale for '
     'this is called brackets.'),
    ('Bulk', 'Cheap common cards, often sold by the box or given away to new players.'),
    ('Rotation', 'When older sets leave the Standard format.'),
)
START_FAQ = (
    ('Do I need to buy booster packs to play?',
     'No. A ready-made Commander deck is a whole deck. Packs are for drafting and for fun, not the cheap way to build a deck.'),
    ('How much does it cost to start?',
     'One ready-made Commander deck and a pack of sleeves is enough to play at most stores’ casual nights. Our price pages show what stores '
     'charge. Many stores lend decks to new players, which costs nothing.'),
    ('Can I just walk into a game store?',
     'Yes. Game stores are open to anyone during open hours, and you don’t have to play to look around. For events, check the start time and '
     'how to sign up first.'),
    ('Is the free Magic: The Gathering Arena app the same game?',
     'It uses the same rules and many of the same cards, so it is a good free way to learn. Cards you get in the app stay in the app.'),
    ('Is it okay to say I’m new?',
     'Yes, and you should. Most players would rather explain a card than play against someone who is lost. Stores want new players to come back.'),
)


def start_page(ctx):
    states = ctx['states']
    first = states[0] if states else None
    prices = f"../{first['folder']}/prices/" if first and compared(first) else ''
    stores = f"../{first['folder']}/" if first else WPN_LOCATOR
    faq_html, faq_ld = questions(START_FAQ)
    toc = (('short', 'The short version'), ('learn', 'Learn the rules for free'), ('formats', 'Ways to play'),
           ('buy', 'What to buy first, and what to skip'), ('store', 'Finding a store and a group'), ('night', 'What a store night is like'),
           ('words', 'Words you’ll hear'), ('money', 'Not getting ripped off'))
    formats = ''.join(f'<tr><th scope="row">{escape(n)}</th><td>{escape(p)}</td><td>{escape(w)}</td></tr>' for n, p, w in FORMATS)
    words = ''.join(f'<dt>{escape(w)}</dt><dd>{escape(d)}</dd>' for w, d in WORDS)
    price_line = (f' See <a href="{prices}">what {escape(first["name"])} stores charge for Commander decks</a>.' if prices else '')
    body = (
        '<div class="info">'
        '<nav class="toc" aria-labelledby="toc-title"><h2 id="toc-title">On this page</h2><ul>'
        + ''.join(f'<li><a href="#{i}">{escape(t)}</a></li>' for i, t in toc) + '</ul></nav>'
        '<h2 id="short">The short version</h2>'
        '<ol class="steps">'
        '<li><strong>Learn the basics free.</strong> Play the tutorial in the free Arena app, or ask a store when it teaches new players.</li>'
        '<li><strong>Find a store with a casual night.</strong> Commander nights are the most common. '
        f'<a href="{stores}">Find a store near you</a>.</li>'
        '<li><strong>Borrow a deck or buy one ready-made Commander deck.</strong> That’s all you need to play.</li>'
        '<li><strong>Skip booster boxes for now.</strong> Packs are a gamble. When you want a card, buy that one card.</li>'
        '<li><strong>Say you’re new.</strong> Most players will help, and nobody expects you to know every card.</li></ol>'
        '<h2 id="learn">Learn the rules for free</h2>'
        '<p>Magic is a card game for two or more players. Each turn you play lands, which make mana, and you spend mana to cast creatures and spells. '
        'You win by bringing the other players’ life totals to zero. That’s the core; the rest you learn by playing.</p>'
        '<ul><li><strong>The Arena app</strong> is Wizards’ free digital version of Magic for computers and phones. Its tutorial teaches '
        'the turn and the basic rules, and you can keep playing without paying.</li>'
        '<li><strong>Stores teach.</strong> Many stores run learn-to-play nights or have regulars who teach. Call and ask.</li>'
        '<li><strong>Look up any card</strong> on Scryfall (scryfall.com), a free card search that shows each card’s rulings.</li></ul>'
        '<h2 id="formats">Ways to play</h2>'
        '<p>A format is a set of rules about which cards and how many you can use. You only need one to start, and for most people it is Commander.</p>'
        '<div class="twrap"><table class="mtable"><caption>Formats you’ll see at stores</caption>'
        '<thead><tr><th scope="col">Format</th><th scope="col">Players</th><th scope="col">What it is</th></tr></thead>'
        f'<tbody>{formats}</tbody></table></div>'
        '<h2 id="buy">What to buy first, and what to skip</h2>'
        '<h3>Buy</h3><ul>'
        '<li><strong>One ready-made Commander deck (a precon).</strong> Pick the one whose colors or theme you like; decks from the same release '
        f'are made to be about even with each other.{price_line}</li>'
        '<li><strong>Or, for two people learning together:</strong> a starter kit or beginner box, which holds two ready decks.</li>'
        '<li><strong>Sleeves and a deck box.</strong> Sleeves protect your cards and make shuffling easier. A pack of 100 covers one Commander deck.</li>'
        '<li><strong>Singles, later.</strong> When you want to change your deck, buy the exact cards. Most cards cost less than a dollar, '
        'and many stores have bins of cheap cards.</li></ul>'
        '<h3>Skip, at first</h3><ul>'
        '<li><strong>Booster boxes.</strong> Fun to open, but they’re a lottery. The cards you want almost always cost less bought one at a time.</li>'
        '<li><strong>Collector boosters.</strong> Special versions of cards at a high price. They’re for collectors, not for building a deck.</li>'
        '<li><strong>Sealed product as an “investment.”</strong> Prices go down as often as up. Buy what you’ll play.</li></ul>'
        '<p>Set a monthly limit before you walk in. Magic is built to make you want one more pack.</p>'
        '<h2 id="store">Finding a store and a group</h2>'
        '<p>Stores in the Wizards Play Network run official events: Friday Night Magic, Commander nights, prereleases and leagues. '
        f'<a href="{stores}">Our map</a> marks them, and also lists other stores that sell Magic.</p>'
        '<ul><li>Check the store’s website, social page or Discord for its weekly schedule, or call.</li>'
        '<li>Ask: Is there a casual Commander night? Is it friendly to new players? Do you have loaner decks?</li>'
        '<li>You can visit once just to look. Nobody has to play on their first visit.</li></ul>'
        '<h2 id="night">What a store night is like</h2>'
        '<p>For anyone who likes to know exactly what to expect, including autistic players and anyone who finds new places hard: '
        'here is how a typical night goes.</p>'
        '<ol class="night-steps">'
        '<li><strong>Before you go.</strong> Check the start time and the entry fee. Casual nights are often free; drafts and prereleases cost money. '
        'Bring your deck in sleeves, a pen, and dice or a phone app for life totals.</li>'
        '<li><strong>Signing up.</strong> Some stores sign you in with Wizards’ free Companion app, which needs a free Wizards account. '
        'Others just take your name at the counter. Ask what they use.</li>'
        '<li><strong>Noise and crowds.</strong> Event nights can be loud and full, Fridays most of all. A quiet weekday afternoon is a good first '
        'visit. Headphones and earplugs are normal, and stepping outside for a break is fine.</li>'
        '<li><strong>Finding a game.</strong> You sit at long tables, often with strangers. For Commander, groups of four form at the start, '
        'and someone usually sorts them out. “Can I join?” is all you need to say.</li>'
        '<li><strong>Before a Commander game.</strong> Players talk about how strong their decks are (rule zero), so the game is fair. If you are '
        'playing a ready-made deck, just say so.</li>'
        '<li><strong>During the game.</strong> Say what you’re doing out loud. Ask before touching someone else’s cards. Shuffle, then offer your '
        'deck to the next player to cut. Asking what a card does is normal.</li>'
        '<li><strong>Leaving.</strong> You can concede (give up) and leave at any time. “Good games” is the usual goodbye.</li>'
        '<li><strong>How long it takes.</strong> A Commander game usually takes one to two hours. A draft night runs three to four hours.</li></ol>'
        '<h2 id="words">Words you’ll hear</h2>'
        f'<dl class="mwords">{words}</dl>'
        '<h2 id="money">Not getting ripped off</h2>'
        '<ul><li><strong>Check the market price</strong> before you buy anything expensive. '
        + (f'<a href="{prices}">Our price page</a> compares stores’ sealed prices; ' if prices else '')
        + 'TCGplayer shows recent prices for any card.</li>'
        '<li><strong>Shelf prices can run above market.</strong> That pays for the tables and events you use for free, and buying from the store '
        'that hosts you keeps it open. It’s your call where the line is.</li>'
        '<li><strong>Selling or trading to a store:</strong> stores pay less than they sell for, and store credit usually gets you more than cash.</li>'
        '<li><strong>Fake cards exist.</strong> Buy expensive cards from a store or a seller with a long record of good reviews.</li></ul>'
        + faq_html + '</div>')
    return page('magic/start/', 'How to start playing Magic: The Gathering (without overspending)',
                'A plain-words beginner’s guide to Magic: The Gathering: learning free, ways to play, what to buy first and what to skip, '
                'and what a game store night is really like.',
                'How to start playing Magic', 'The straight version: how to learn, what to buy first, what to skip, and what a store night is like.',
                body, ctx, ld=(crumbs(('How to start', 'magic/start/')), faq_ld))


# ---- A state's stores: findbingo.org/magic/ohio/ ------------------------------------------------------------------

def _card(s, state, priced_ids):
    sid = 'st-' + s['id']
    tags = []
    if s.get('wpn'):
        tags.append('<span class="badge mb-wpn">Runs Magic events (WPN)</span>')
        if s.get('wpn_premium'):
            tags.append('<span class="badge">WPN Premium store</span>')
    else:
        tags.append('<span class="badge muted">Sells Magic</span>')
    shop = s.get('platform') in SHOP_PLATFORMS
    if shop:
        tags.append('<span class="badge">Online shop' + (', ships in the US' if s.get('ships') else '') + '</span>')
    street = escape(s.get('address') or '')
    town = ', '.join(x for x in (s.get('city'), state['code'] + (' ' + s['zip'] if s.get('zip') else '')) if x)
    links = []
    if s.get('phone'):
        links.append(f'<a href="tel:+1{s["phone"].replace("-", "")}">Call {s["phone"]}</a>')
    if s.get('website'):
        links.append(f'<a href="{escape(s["website"])}" rel="noopener">Website ↗</a>')
    if s.get('address'):
        links.append(f'<a href="{escape(maps(s["name"] + ", " + s["address"] + ", " + town))}" rel="noopener">Directions ↗</a>')
    if s['id'] in priced_ids:
        links.append(f'<a href="prices/#{sid}">Compare its prices</a>')
    src = []
    if s.get('wpn'):
        src.append(f'Listed by Wizards in the Wizards Play Network (<a href="{escape(s.get("source_url") or WPN_LOCATOR)}">Store &amp; Event Locator</a>).')
    elif s.get('osm'):
        src.append(f'Found on <a href="{escape(s["osm"])}">OpenStreetMap</a>, and listed because its own website mentions Magic.')
    if s.get('site_read_on'):
        src.append(f'Website read {date_label(s["site_read_on"])}' + (f'; its shop runs on {PLATFORMS[s["platform"]]}' if shop else '')
                   + ('' if s.get('ships') is None else ('; it ships within the US' if s.get('ships') else '; its shop does not list shipping in the US')) + '.')
    elif s.get('site_status') in ('no-website', 'social-only'):
        src.append('No store website found' + (' beyond a social page' if s.get('site_status') == 'social-only' else '') + '.')
    elif s.get('site_status'):
        src.append('Its website could not be read this month.')
    attrs = (f' data-pm-kind="{"game" if s.get("wpn") else "center"}" data-pm-sub="{escape(s.get("city") or "")}"'
             + (f' data-pm-lat="{s["lat"]}" data-pm-lon="{s["lon"]}"' if s.get('lat') is not None else '')
             + f' data-wpn="{int(bool(s.get("wpn")))}" data-shop="{int(shop)}" data-ships="{int(bool(s.get("ships")))}"')
    return (f'<article class="mstore{" is-wpn" if s.get("wpn") else ""}" id="{sid}"{attrs}><h3>{escape(s["name"])}</h3>'
            f'<p class="mtags">{" ".join(tags)}</p>'
            + (f'<p class="address">{street}<br>{escape(town)}</p>' if street else f'<p class="address">{escape(town)}</p>')
            + '<p class="mdist" hidden></p>'
            f'<p class="small-links" data-pm-slot>{"".join(links)}</p>'
            f'<details class="sources"><summary>Where this comes from</summary><p>{" ".join(src)}</p></details></article>')


STORE_SCRIPT = r"""<script>(function(){
var list=document.getElementById('stores'),form=document.getElementById('zip-form'),input=document.getElementById('zip'),
status=document.getElementById('zip-status'),checks=[].slice.call(document.querySelectorAll('#mfilters input'));
if(!list||!form)return;var cards=[].slice.call(list.children),at=null;
function miles(a,b){var r=Math.PI/180,la=(b[0]-a[0])*r,lo=(b[1]-a[1])*r,h=Math.sin(la/2)*Math.sin(la/2)+Math.cos(a[0]*r)*Math.cos(b[0]*r)*Math.sin(lo/2)*Math.sin(lo/2);
return 3958.8*2*Math.atan2(Math.sqrt(h),Math.sqrt(1-h));}
function apply(){var want={};checks.forEach(function(c){if(c.checked)want[c.value]=1;});
var shown=cards.filter(function(c){var ok=Object.keys(want).every(function(k){return c.getAttribute('data-'+k)==='1';});c.hidden=!ok;return ok;});
cards.forEach(function(c){var d=c.querySelector('.mdist'),la=c.getAttribute('data-pm-lat');
if(at&&la){c._m=miles(at,[+la,+c.getAttribute('data-pm-lon')]);d.textContent='About '+Math.max(1,Math.round(c._m))+' miles from '+input.value;d.hidden=false;}
else{c._m=Infinity;d.hidden=true;}});
var order=at?cards.slice().sort(function(a,b){return a._m-b._m;}):cards,f=document.createDocumentFragment();
order.forEach(function(c){f.appendChild(c);});list.appendChild(f);
if(!shown.length)status.textContent='No store matches those choices. Clear a box to see more.';
else if(at)status.textContent='Nearest stores to '+input.value+' first.';
else status.textContent='';}
form.addEventListener('submit',function(e){e.preventDefault();var z=(input.value||'').trim();status.className='';
if(!/^\d{5}$/.test(z)){status.className='bad';status.textContent='Please type a five-digit ZIP code.';input.focus();return;}
var p=(window.MZIPS||{})[z];if(!p){status.className='bad';status.textContent='We could not find '+z+' near the stores on this page. Try a nearby ZIP code.';return;}
at=p;try{history.replaceState(null,'','?zip='+z+location.hash);}catch(x){}apply();
var h=document.getElementById('list-title');if(h){h.focus({preventScroll:true});}});
checks.forEach(function(c){c.addEventListener('change',apply);});
var q=new URLSearchParams(location.search).get('zip');if(q&&/^\d{5}$/.test(q)){input.value=q;form.dispatchEvent(new Event('submit',{cancelable:true}));}
})();</script>"""


def zip_table(stores, all_zips, reach_km=40):
    """ZIP code centers within reach_km of a listed store, to about a kilometer, for the ZIP search and "Use my location"."""
    pts = [(s['lat'], s['lon']) for s in stores if s.get('lat') is not None]
    out = {}
    for z, c in sorted(all_zips.items()):
        for la, lo in pts:
            if abs(c[0] - la) < 0.37 and abs(c[1] - lo) < 0.5 and 111.2 * math.hypot(c[0] - la, (c[1] - lo) * math.cos(math.radians(la))) <= reach_km:
                out[z] = [round(c[0], 2), round(c[1], 2)]
                break
    return out


def store_page(state, ctx, all_zips):
    stores = state['stores']['stores']
    priced_ids = {o['store'] for o in compared(state)}
    folder = state['folder']
    cards = ''.join(_card(s, state, priced_ids) for s in stores)
    zips = zip_table(stores, all_zips)
    box = place_map.box('stores', '../../assets/map/', title='Map of the stores', label=f'Map of Magic stores in {state["name"]}',
                        legend=(('game', 'Runs Magic events (Wizards Play Network)'), ('center', 'Sells Magic'), ('you', 'Your ZIP code')),
                        privacy_href='../../privacy/', zip_table='MZIPS', numbers=False)
    box = box.replace('Pins sit in the middle of each ZIP code, not at the door, so use the address or the Directions button to get there. ',
                      'Pins mark each store’s address as OpenStreetMap or the Census Bureau’s address finder places it'
                      + ('; a few sit in the middle of their ZIP code instead' if any(s.get('pin') == 'zip' for s in stores) else '')
                      + '. Use the address or the Directions button to get there. ')
    search = (
        '<section class="zip-box" aria-labelledby="zip-title"><h2 id="zip-title" class="vh">Search by ZIP code</h2>'
        '<form id="zip-form" action="./" method="get" class="mtools"><div><label for="zip">Your ZIP code</label>'
        '<input id="zip" name="zip" inputmode="numeric" autocomplete="postal-code" pattern="[0-9]{5}" maxlength="5" placeholder="e.g. 43015"></div>'
        '<div><button class="primary" type="submit">Nearest stores first</button></div></form>'
        + place_map.locate_button('zip', 'zip-form', 'zip-status', 'MZIPS', 'Or use my location')
        + '<p id="zip-status" role="status" aria-live="polite"></p>'
        '<fieldset id="mfilters"><legend>Show only stores that</legend>'
        '<label><input type="checkbox" value="wpn"> Run Magic events (Wizards Play Network)</label>'
        '<label><input type="checkbox" value="shop"> Have an online shop</label>'
        '<label><input type="checkbox" value="ships"> Ship in the US</label></fieldset></section>')
    intro = ('<div class="info mshort"><p><strong>Runs Magic events</strong> means Wizards lists the store in its play network, so it can hold '
             'Friday Night Magic, Commander nights and prereleases. Call or check its page for this week’s schedule. '
             '<strong>Sells Magic</strong> means the store’s own website mentions Magic; ask whether it has a play space.</p>'
             + ('<p>Want the best price, or a store that ships? <a href="prices/">Compare what these stores charge online</a>.</p>' if priced_ids else '')
             + '</div>')
    missing = ('<div class="info"><h2 id="missing">Not every store is here</h2>'
               '<p>We list stores Wizards lists, and other shops whose own websites mention Magic. A shop with no website, or one that only posts '
               'on social media, may be missing even if it sells cards. '
               f'Tell us at <a href="mailto:{EMAIL}?subject=Magic%20store%20in%20{quote(state["name"])}">{EMAIL}</a> and we’ll check it. '
               f'New to Magic? <a href="../start/">Start here</a>.</p></div>')
    list_html = (f'<section aria-labelledby="list-title"><h2 id="list-title" tabindex="-1">Stores in {escape(state["name"])}, by town</h2>'
                 f'<div id="stores" class="grid">{cards}</div></section>')
    ld_list = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': f'Magic: The Gathering stores in {state["name"]}',
               'itemListElement': [{'@type': 'ListItem', 'position': i, 'item': {
                   '@type': 'Store', 'name': s['name'],
                   'address': {'@type': 'PostalAddress', 'streetAddress': s.get('address', ''), 'addressLocality': s.get('city', ''),
                               'addressRegion': state['code'], 'postalCode': s.get('zip', ''), 'addressCountry': 'US'},
                   **({'geo': {'@type': 'GeoCoordinates', 'latitude': s['lat'], 'longitude': s['lon']}} if s.get('lat') is not None else {}),
                   **({'url': s['website']} if s.get('website') else {}), **({'telephone': '+1-' + s['phone']} if s.get('phone') else {})}}
                   for i, s in enumerate(stores, 1)]}
    scripts = (f'<script>var MZIPS={json.dumps(zips, separators=(",", ":"))};</script>' + STORE_SCRIPT + place_map.script())
    body = search + intro + box + list_html + missing
    return page(f'magic/{folder}/', f'Magic: The Gathering stores in {state["name"]}: map, events and who ships',
                f'Game stores in {state["name"]} that run Magic: The Gathering events or sell Magic, on a map, with which ones have an online '
                'shop and ship. Free and unofficial.',
                f'Magic stores in {state["name"]}', 'Game stores that run Magic events or sell Magic, with which ones have an online shop and ship.',
                body, ctx, ld=(crumbs((f'{state["name"]} stores', f'magic/{folder}/')), ld_list), scripts=scripts)


# ---- A state's prices: findbingo.org/magic/ohio/prices/ --------------------------------------------------------------

def level_words(r):
    pct = round((r - 1) * 100)
    if abs(pct) <= 2:
        return 'About market price'
    return f'About {abs(pct)}% {"under" if pct < 0 else "over"} market'


def store_levels(state):
    """[(store, median price ÷ market, offers compared)] for stores with three or more compared listings."""
    items = {i['id']: i for i in state['prices']['items']}
    by_store = {}
    for o in compared(state):
        by_store.setdefault(o['store'], []).append(o['price'] / items[o['item']]['market'])
    stores = {s['id']: s for s in state['stores']['stores']}
    rows = [(stores[k], statistics.median(v), len(v)) for k, v in by_store.items() if len(v) >= 3]
    return sorted(rows, key=lambda r: (r[1], r[0]['name']))


def _bar(r):
    """A bar from the market line: left for under, right for over (capped at 40%). The words beside it say the same."""
    pct = max(-40, min(40, (r - 1) * 100))
    w = abs(pct) / 40 * 50
    side = f'left:{50 - w:.1f}%' if pct < 0 else 'left:50%'
    return (f'<span class="lvl" aria-hidden="true"><span class="lvl-mid"></span>'
            f'<span class="lvl-bar {"under" if pct < 0 else "over"}" style="{side};width:{max(w, 1):.1f}%"></span></span>')


def prices_page(state, ctx):
    folder, name = state['folder'], state['name']
    items = {i['id']: i for i in state['prices']['items']}
    stores = {s['id']: s for s in state['stores']['stores']}
    offers = compared(state)
    read_on = state['prices']['checked_on']
    levels = store_levels(state)
    lvl_rows = ''.join(
        f'<tr><th scope="row"><a href="#st-{s["id"]}">{escape(s["name"])}</a><span class="sub">{escape(s.get("city") or "")}</span></th>'
        f'<td>{n}</td><td>{_bar(r)}<span class="lvl-words">{level_words(r)}</span></td>'
        f'<td>{"Yes" if s.get("ships") else ("No" if s.get("ships") is False else "Not listed")}</td></tr>'
        for s, r, n in levels)
    level_table = (('<h2 id="levels">Which stores run cheaper</h2>'
                    '<p>Each store’s typical price across the sealed products we could match, compared with TCGplayer’s market price. '
                    'Stores with fewer than three matches are left out of this table, but their prices are below.</p>'
                    '<div class="twrap"><table class="mtable levels"><caption>Typical store price compared with market, cheapest first</caption>'
                    '<thead><tr><th scope="col">Store</th><th scope="col">Products compared</th><th scope="col">Typical price</th>'
                    f'<th scope="col">Ships in the US</th></tr></thead><tbody>{lvl_rows}</tbody></table></div>') if levels else '')
    by_item = {}
    for o in offers:
        by_item.setdefault(o['item'], []).append(o)
    groups = {}
    for iid, lst in by_item.items():
        groups.setdefault(items[iid].get('kind') or 'other', []).append(iid)
    sections, toc = '', []
    for kind in [k for k in KIND_ORDER if k in groups]:
        ids = sorted(groups[kind], key=lambda i: (-len(by_item[i]), items[i]['name']))
        blocks = ''
        for iid in ids:
            it = items[iid]
            rows = ''
            for o in sorted(by_item[iid], key=lambda o: (not o['in_stock'], o['price'])):
                s = stores[o['store']]
                diff = o['price'] - it['market']
                vs = ('Same as market' if abs(diff) < 0.5 else f'{money(abs(diff))} {"under" if diff < 0 else "over"}')
                rows += (f'<tr><th scope="row"><a href="{escape(o["url"])}" rel="noopener">{escape(s["name"])}</a>'
                         f'<span class="sub">{escape(s.get("city") or "")}{", ships" if s.get("ships") else ""}</span></th>'
                         f'<td>{money(o["price"])}</td><td class="{"under" if diff < -0.5 else ("over" if diff > 0.5 else "")}">{vs}</td>'
                         f'<td>{"In stock" if o["in_stock"] else "Sold out"}</td></tr>')
            blocks += (f'<section class="mitem" id="i-{iid}" aria-labelledby="h-{iid}"><h3 id="h-{iid}">{escape(it["name"])}</h3>'
                       f'<p class="mkt">TCGplayer market price: <strong>{money(it["market"])}</strong> '
                       f'(<a href="{escape(it["url"])}" rel="noopener">see it on TCGplayer</a>)</p>'
                       '<div class="twrap"><table class="mtable"><thead><tr><th scope="col">Store</th><th scope="col">Price</th>'
                       f'<th scope="col">Compared with market</th><th scope="col">Stock</th></tr></thead><tbody>{rows}</tbody></table></div></section>')
        hid = 'k-' + kind.replace(' ', '-')
        toc.append((hid, KIND_HEADS[kind]))
        sections += f'<h2 id="{hid}">{escape(KIND_HEADS[kind])}</h2>{blocks}'
    priced = sorted({o['store'] for o in offers}, key=lambda k: stores[k]['name'])
    shops = ''.join(f'<li id="st-{k}"><strong>{escape(stores[k]["name"])}</strong>, {escape(stores[k].get("city") or "")}: '
                    f'<a href="../#st-{k}">store details</a></li>' for k in priced)
    body = ('<div class="info">'
            f'<p class="mnote">Prices were read from each store’s own online shop on {date_label(read_on)}, and TCGplayer’s market prices the same day. '
            'They change often, so check the store before you drive or buy. Tax and shipping are not included.</p>'
            '<p><strong>Market price</strong> is what the same sealed product recently sold for on TCGplayer. It is a yardstick, not a promise: '
            'a store that hosts free game nights may charge more, and that can be worth it.</p>'
            '<nav class="toc" aria-labelledby="toc-title"><h2 id="toc-title">On this page</h2><ul>'
            + (('<li><a href="#levels">Which stores run cheaper</a></li>') if levels else '')
            + ''.join(f'<li><a href="#{i}">{escape(t)}</a></li>' for i, t in toc)
            + '<li><a href="#shops">Stores we read</a></li><li><a href="#singles">Single cards</a></li></ul></nav>'
            + level_table + sections
            + '<h2 id="shops">Stores we read prices from</h2>'
            '<p>Stores whose public online shop lists sealed Magic that we could match to TCGplayer. Stores that sell only in person, or whose '
            'shop doesn’t publish prices we can read, aren’t here; their shelf prices may be just as good.</p>'
            f'<ul class="mshops">{shops}</ul>'
            '<h2 id="singles">Single cards</h2>'
            '<p>Single-card prices change daily and most store sites don’t let automated tools search them, so this page covers sealed product '
            'only. For a single card, check the store’s own site or TCGplayer, and compare the market price.</p>'
            f'<p>New to Magic? <a href="../../start/">Start here</a> before you buy a box.</p></div>')
    return page(f'magic/{folder}/prices/', f'Magic: The Gathering prices at {name} game stores vs TCGplayer',
                f'What {name} game stores charge on their own online shops for Magic: The Gathering Commander decks, booster boxes, bundles and '
                'packs, next to TCGplayer’s market price. Checked monthly.',
                f'{name} store prices for sealed Magic', f'What {name} game stores ask online for decks, packs, boxes and bundles, next to '
                'TCGplayer’s market price.', body, ctx, ld=(crumbs((f'{name} stores', f'magic/{folder}/'), ('Prices', f'magic/{folder}/prices/')),))


# ---- Styles --------------------------------------------------------------------------------------------------------

MAGIC_CSS = (
    '.mfan{display:block;flex:none;width:76px;height:auto}'
    '.mnav ul{list-style:none;padding:0;margin:4px 0 14px;display:flex;flex-wrap:wrap;gap:8px}'
    '.mnav a{display:inline-flex;align-items:center;min-height:48px;padding:0 16px;border:2px solid var(--accent);border-radius:24px;'
    'background:var(--card);color:var(--accent);font-weight:700;font-size:17px;text-decoration:none}'
    '.mnav a[aria-current=page]{background:var(--green);border-color:var(--green);color:#fff}'
    '.choose{list-style:none;padding:0;margin:14px 0;display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px}'
    '.choose li{margin:0}.choose a{display:flex;flex-direction:column;gap:4px;min-height:120px;padding:16px 18px;background:var(--card);'
    'border:2px solid var(--line);border-top:6px solid var(--accent);border-radius:14px;text-decoration:none;color:var(--ink)}'
    '.choose a:hover,.choose a:focus-visible{border-color:var(--accent)}.choose strong{font:700 23px/1.25 Georgia,serif;color:var(--link);text-decoration:underline}'
    '.choose span{font-size:17px}'
    '.mtools{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:14px;align-items:end}'
    '@media(max-width:620px){.mtools{grid-template-columns:1fr}}'
    '#mfilters{border:1px solid var(--line);border-radius:10px;margin:12px 0 0;padding:6px 14px 10px}'
    '#mfilters legend{font-weight:700;color:var(--head);padding:0 6px}'
    '#mfilters label{display:flex;align-items:center;gap:10px;font-size:18px;font-weight:400;min-height:44px;margin:0;color:var(--ink)}'
    '#mfilters input{width:24px;height:24px;flex:none}'
    '.mshort{max-width:none}.mstore{border-top-color:#1d5f8a}.mstore.is-wpn{border-top-color:var(--accent)}'
    '.mtags{margin:4px 0;display:flex;flex-wrap:wrap;gap:6px}.badge.mb-wpn{background:#dcefe3;color:#1d4a33}'
    '.mdist{font-weight:700;color:var(--head);margin:4px 0}'
    '.twrap{overflow-x:auto;margin:8px 0 14px}'
    '.mtable{border-collapse:collapse;width:100%;font-size:17px}.mtable caption{text-align:left;font-weight:700;color:var(--head);padding:4px 0 8px}'
    '.mtable th,.mtable td{text-align:left;vertical-align:top;padding:9px 8px;border-bottom:1px solid var(--line)}'
    '.mtable thead th{color:var(--head);font-size:16px}.mtable tbody th{font-weight:650}.mtable .sub{display:block;font-weight:400;font-size:15px}'
    '.mtable td.under{color:#1f6b3a;font-weight:650}.mtable td.over{color:#8f1d1d}'
    '.mitem{border-top:1px solid var(--line);margin-top:10px}.mitem h3{font-size:21px;margin:14px 0 2px}.mkt{margin:2px 0 4px;font-size:17px}'
    '.mnote{background:var(--today);border-radius:10px;padding:10px 14px}'
    '.lvl{position:relative;display:block;height:16px;max-width:240px;margin:4px 0;background:var(--paper);border:1px solid var(--line);border-radius:4px}'
    '.lvl-mid{position:absolute;left:50%;top:-3px;bottom:-3px;width:2px;background:var(--ink)}'
    '.lvl-bar{position:absolute;top:2px;bottom:2px;border-radius:3px}.lvl-bar.under{background:#2f8a4d}.lvl-bar.over{background:#c8382c}'
    '.lvl-words{display:block;font-size:16px}'
    '.mwords dt{font-weight:700;color:var(--head);margin-top:10px}.mwords dd{margin:2px 0 0 0}'
    '.info ol.night-steps li,.info ol.steps li{margin:10px 0}'
    '.mshops{columns:2 260px}.mshops li{break-inside:avoid}'
    '.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);clip-path:inset(50%);white-space:nowrap}'
    '@media (prefers-color-scheme:dark){.badge.mb-wpn{background:#22412f;color:#d7eee1}.mtable td.under{color:#93d6b1}.mtable td.over{color:#ffb4ab}'
    '.mstore{border-top-color:#5aa7d6}.lvl-mid{background:var(--ink)}}'
    '@media (forced-colors:active){.lvl-bar,.lvl-mid{forced-color-adjust:none;background:CanvasText}.choose a{border-color:CanvasText}}'
    '@media print{.mnav,.zip-box,.mfan,#map-box,.toc{display:none!important}}')


def make_pages(root, style, analytics, logo, all_zips):
    """{'magic/...': html} for findbingo.org, or {} until the first state's data exists."""
    states = load(root)
    if not states:
        return {}
    checked_on = max(s['stores']['checked_on'] for s in states)
    ctx = {'style': style.replace('</style>', MAGIC_CSS + '</style>'), 'analytics': analytics, 'logo': logo, 'states': states,
           'checked_on': checked_on}
    pages = {'magic/index.html': hub_page(ctx), 'magic/start/index.html': start_page(ctx)}
    for s in states:
        pages[f"magic/{s['folder']}/index.html"] = store_page(s, ctx, all_zips)
        if compared(s):
            pages[f"magic/{s['folder']}/prices/index.html"] = prices_page(s, ctx)
    return pages
