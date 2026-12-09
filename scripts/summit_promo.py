"""High Ground summit card: now removed from this repository's pages.

Owner direction (December 9, 2026): the Ohio Cannabis Summit is promoted only on the cannabis sites
(ohioweed.org and the-reefer.com), not on the veteran guide or Find Bingo. This step strips any card left
between the <!--summit--> markers from an earlier build, so a rebuild leaves no trace of it.
"""
import re

_OLD = re.compile(re.escape('<!--summit-->') + '.*?' + re.escape('<!--/summit-->'), re.S)


def add(name, html):
    """Kept under its old name so callers need no change: returns the page with any old summit card removed."""
    if not isinstance(html, str):
        return html
    return _OLD.sub('', html)
