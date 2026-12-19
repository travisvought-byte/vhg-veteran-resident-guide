#!/usr/bin/env python3
""""Start here" at the top of every state guide page (December 19, 2026).

About half the guide's visitors are on phones, and a state page opened from search used to show the "I'm here as…"
list, the other guides and the state picker before the ZIP code box. Help finders such as findhelp.org, 211 and VA's
own pages open with the few needs most people come for and an "On this page" list. This block does the same, between
the heading and "I'm here as…":

- the three most common needs: claims and benefits help (the local veterans office, found by ZIP code), VA health
  care (the state's VA locations page, nearest first) and housing (the guide's housing list);
- jump links to the parts of the page people look for: the county office, help by topic, who to call first and the
  handoff for staff and families.

Every link points to a page or section the build already makes; nothing new is claimed. It is navigation, not a
crisis or help banner (owner direction, November 28, 2026).
"""
from html import escape

MARKER = '<section id="who-start"'
# Sections the jump links point to, each checked on the finished page by tests/state_start.py.
JUMPS = [('county-start', 'Your local veterans office'), ('directory', 'Help by topic'),
         ('call-cap', 'Who to call first'), ('staff-guide', 'Handoff for staff and families')]


def block(state, home=False):
    """The "Start here" block for one state's page; home is the Ohio front page, which also serves every state."""
    code, name = state['code'].lower(), escape(state['name'], quote=False)
    if home:
        office = 'Your local veterans office helps for free. Type your ZIP code to find it, in any state.'
        health, health_text = 'va-locations/', 'VA medical centers and clinics in every state, nearest first.'
    else:
        office = 'Your local veterans office helps for free. Find it by ZIP code or county.'
        health, health_text = f'va-locations/{code}/', f'VA medical centers and clinics in {name}, nearest first.'
    needs = [
        ('#county-start', 'Help with a VA claim or benefits', office,
         ('va-claims-appeals.html', 'How claims and appeals work')),
        (health, 'VA health care', health_text, ('va-health-care.html', 'How to sign up')),
        ('?view=housing#directory', 'Housing help', 'VA home loans, rent help and programs for veterans at risk of losing a home.', None),
    ]
    # The VA link is marked so switching state in place (assets/guide-runtime.js) points it at that state.
    items = ''.join(
        f'<li><a class="start-main" href="{href}"{" data-start-va" if href.startswith("va-locations/") else ""}><strong>{title}</strong><span>{text}</span></a>'
        + (f'<a class="start-sub" href="{sub[0]}">{sub[1]}</a>' if sub else '') + '</li>'
        for href, title, text, sub in needs)
    jumps = ''.join(f'<li><a href="#{target}">{label}</a></li>' for target, label in JUMPS)
    return ('<nav id="start-here" class="start-here" aria-labelledby="start-here-title">'
            '<h2 id="start-here-title">Start here</h2>'
            '<p class="start-intro">Most people come here for one of these.</p>'
            f'<ul class="start-needs">{items}</ul>'
            '<h3 id="on-page-title" class="start-on-page">On this page</h3>'
            f'<ul class="on-page" aria-labelledby="on-page-title">{jumps}</ul></nav>')


def add(result, states):
    """Put the block on every state's page, the Ohio front page included."""
    out = {}
    for i, state in enumerate(states):
        page = state['page']
        text = result[page]
        assert text.count(MARKER) == 1, page
        assert 'id="start-here"' not in text, page
        out[page] = text.replace(MARKER, block(state, home=(i == 0)) + MARKER, 1)
    return out
