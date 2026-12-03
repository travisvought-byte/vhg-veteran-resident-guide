"""Which Claude Console key a Claude job bills to: data/mining/claude-accounts.json.

Each account is a repository secret holding one Console organization's API key, with the most the jobs may spend on
it (budget_usd, kept under its promotional credit) and stop_on, the UTC date its credit ends. Spend is counted per
key from the shared ledger, data/mining/claude-harvest-spend.json (a run that names no key was on ANTHROPIC_API_KEY,
the first account). Accounts are used in the order listed, so a credit that ends sooner is spent first.

Creating a key is a person's step in the Console; this module only reads the secrets the workflow passes in.
"""
import os

import common as c

ACCOUNTS = c.MINING / 'claude-accounts.json'
DEFAULT_KEY = 'ANTHROPIC_API_KEY'
# The secrets as the workflow passed them in, read once, before any account is switched on.
_SECRETS = {}
# The account pick() switched on.
_ON = {}


def accounts():
    return c.read(ACCOUNTS)['accounts']


def key_of(run):
    return run.get('key', DEFAULT_KEY)


def spent(ledger, secret=None):
    """Dollars in the ledger, on one key or on all of them."""
    return round(sum(r.get('cost_usd', 0) for r in ledger['runs'] if secret is None or key_of(r) == secret), 4)


def _secret(name):
    if name not in _SECRETS:
        _SECRETS[name] = os.environ.get(name, '')
    return _SECRETS[name]


def room(ledger, today, reserve, skip=()):
    """(account, why) for each account: why is '' when the account can take a job costing up to reserve."""
    out = []
    for a in accounts():
        if a['secret'] in skip:
            why = 'its credit ran out during this run'
        elif not _secret(a['secret']):
            why = f"no {a['secret']} secret"
        elif today >= a['stop_on']:
            why = f"its credit ends {a['stop_on']}"
        elif spent(ledger, a['secret']) + reserve > a['budget_usd']:
            why = f"${spent(ledger, a['secret']):.2f} of its ${a['budget_usd']:.2f} budget is spent"
        else:
            why = ''
        out.append((a, why))
    return out


def pick(ledger, today, reserve, skip=()):
    """Switch the Anthropic client to the first account with room for a job costing up to reserve, and return it.
    Returns (None, reasons) when none has room."""
    for name in (a['secret'] for a in accounts()):
        _secret(name)
    reasons = []
    for a, why in room(ledger, today, reserve, skip):
        if not why:
            os.environ['ANTHROPIC_API_KEY'] = _secret(a['secret'])
            _ON['account'] = a
            return a, []
        reasons.append(f"{a['secret']}: {why}")
    return None, reasons


def client():
    """An Anthropic client for the account pick() switched on. A key made at the organization level, not inside a
    workspace, must name a workspace on every request: the account's workspace_id goes in the anthropic-workspace-id
    header. A workspace ID is not a secret; it does nothing without the key."""
    import anthropic
    workspace = _ON.get('account', {}).get('workspace_id')
    return anthropic.Anthropic(default_headers={'anthropic-workspace-id': workspace} if workspace else None)


def out_of_credit(error):
    """The API's answer when an organization's credit is used up (a 400 that names the credit balance)."""
    return 'credit balance' in str(error).lower()


def summary(ledger):
    return '; '.join(f"{a['secret']} ${spent(ledger, a['secret']):.2f} of ${a['budget_usd']:.2f}" for a in accounts())
