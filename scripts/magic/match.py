"""Naming rules for the Magic price index: what kind of sealed product a title is, which set it belongs to,
and which TCGplayer product a store's listing is. Pure functions, no network (tests/magic.py runs them offline).

A store listing is compared with TCGplayer only when its title names one kind of product and one set (or one
Commander deck) and exactly one TCGplayer product has that same key. Anything less certain is left out of the
comparison rather than guessed."""
import re

# Languages other than English sell at other prices; such listings are never compared.
OTHER_LANGUAGE = re.compile(r'\b(japanese|japan|jp|jpn|korean|chinese|german|french|spanish|italian|portuguese|russian|simplified|traditional)\b')
# Not the product itself: cases of boxes, accessories, opened or damaged stock, single cards, pre-built bundles of mixed things.
NOT_SEALED = re.compile(r'\b(case|cases|sleeves?|deck ?box|playmat|binder|portfolio|tokens?|spindown|life counter|art card|damaged|opened|'
                        r'empty|used|repack|mystery|grab bag|lot|proxy|proxies|single|singles|foil etched|oversized|display stand|'
                        r'(near mint|lightly played|moderately played|heavily played)|\bnm\b|\blp\b|\bmp\b|\bhp\b)\b')
# (kind, pattern), checked in this order: the first pattern that fits decides the kind.
KINDS = (
    ('collector booster box', r'\bcollector booster (box|display)\b|\bcollector (box|display)\b'),
    ('collector booster pack', r'\bcollector booster( pack)?\b'),
    ('jumpstart booster box', r'\bjumpstart\b.*\bbooster (box|display)\b'),
    ('jumpstart booster pack', r'\bjumpstart\b.*\b(booster|pack)\b'),
    ('play booster box', r'\bplay booster (box|display)\b'),
    ('set booster box', r'\bset booster (box|display)\b'),
    ('draft booster box', r'\bdraft booster (box|display)\b'),
    ('play booster pack', r'\bplay booster( pack)?\b'),
    ('gift bundle', r'\bgift bundle\b|\bgift edition bundle\b'),
    ('bundle', r'\bbundle\b|\bfat pack\b'),
    ('prerelease pack', r'\bprerelease (pack|kit)\b'),
    ('commander deck collector', r'\bcommander\b.*\bcollector.?s? edition\b|\bcollector.?s? edition\b.*\bcommander\b'),
    ('commander deck', r'\bcommander deck\b|\bcommander precon\b|\bprecon(structed)? commander\b|\bcommander\b.*\bdeck\b'),
    ('beginner box', r'\bbeginner box\b'),
    ('starter collection', r'\bstarter collection\b'),
    ('starter kit', r'\bstarter kit\b|\bstarter deck\b|\bwelcome deck\b'),
)
KIND_RES = tuple((k, re.compile(p)) for k, p in KINDS)
# What a new player buys first comes first on the page.
KIND_ORDER = ('beginner box', 'starter kit', 'starter collection', 'commander deck', 'commander deck collector', 'play booster pack',
              'play booster box', 'bundle', 'prerelease pack', 'gift bundle', 'collector booster pack', 'collector booster box',
              'jumpstart booster pack', 'jumpstart booster box', 'set booster box', 'draft booster box')
KIND_LABEL = {k: k[0].upper() + k[1:] for k in KIND_ORDER}
KIND_LABEL['commander deck collector'] = "Commander deck, collector's edition"
DECK_WORDS = {'commander', 'deck', 'decks', 'precon', 'preconstructed', 'collector', 'collectors', 'edition', 'the', 'a', 'of', 'and', 'mtg',
              'magic', 'gathering', 'sealed', 'new', 'english', 'en', 'display', 'product'}


def norm(text):
    t = (text or '').lower().replace('&', ' and ').replace('’', "'")
    t = re.sub(r'magic\s*[:\-–]?\s*the\s*gathering', ' ', t)
    t = re.sub(r"[^a-z0-9' ]+", ' ', t)
    t = t.replace("'", '')
    t = re.sub(r'\bmtg\b', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()


def kind_of(title):
    """The kind of sealed product a title names, or None (singles, accessories, other languages, cases)."""
    t = norm(title)
    if not t or OTHER_LANGUAGE.search(t) or NOT_SEALED.search(t):
        return None
    for kind, rx in KIND_RES:
        if rx.search(t):
            return kind
    return None


def set_names(groups):
    """{normalized name or alias: set name} from TCGplayer groups [{'name', 'abbreviation'}]: the full name, the name
    without "Commander:" and the part before a colon ("Duskmourn" for "Duskmourn: House of Horror")."""
    names = {}
    for g in groups:
        full = g['name']
        base = re.sub(r'^commander\s*[:\-]\s*', '', full, flags=re.I)
        for alias in {full, base, base.split(':')[0]}:
            n = norm(alias)
            if len(n) >= 4 and n not in ('commander', 'secret lair', 'promo', 'promos'):
                names.setdefault(n, base)
    return names


def set_of(title, names):
    """The longest known set name that appears in the title, as whole words; None when none does."""
    t = ' ' + norm(title) + ' '
    best = None
    for n, set_name in names.items():
        if f' {n} ' in t and (best is None or len(n) > len(best[0])):
            best = (n, set_name)
    return best[1] if best else None


def deck_words(title, set_name):
    words = set(norm(title).split()) - DECK_WORDS - set(norm(set_name or '').split())
    return frozenset(w for w in words if not w.isdigit())


def key_of(title, names):
    """(set, kind, deck words) for a title, or None when the kind or the set is unclear."""
    kind = kind_of(title)
    if not kind:
        return None
    set_name = set_of(title, names)
    if kind.startswith('commander deck'):
        deck = deck_words(title, set_name)
        return (None, kind, deck) if deck else None
    return (set_name, kind, frozenset()) if set_name else None


def index_market(products, names):
    """{key: product} for TCGplayer sealed products, keeping only keys that exactly one product has."""
    seen, dup = {}, set()
    for p in products:
        k = key_of(p['name'], names)
        if not k:
            continue
        if k in seen:
            dup.add(k)
        seen[k] = p
    return {k: p for k, p in seen.items() if k not in dup}


def match(title, names, market):
    """The TCGplayer product a store listing is, or None."""
    k = key_of(title, names)
    return market.get(k) if k else None
