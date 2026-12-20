"""Shared helpers for the dashboard refresh: number formats, page regions, state file."""
import json, os, re, datetime as dt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
STATE_PATH = os.path.join(ROOT, 'data', 'refresh_state.json')
MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
FULL_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
               'September', 'October', 'November', 'December']


class RefreshError(Exception):
    """Raised when a source can't be read or a number fails a check. Nothing is written."""


def month_key(y, m):
    return f'{y:04d}-{m:02d}'


def key_to_ym(k):
    y, m = k.split('-')
    return int(y), int(m)


def prev_month_key(k):
    y, m = key_to_ym(k)
    return month_key(y - 1, 12) if m == 1 else month_key(y, m - 1)


def short_month(k):
    """'2026-11' -> 'Nov-26'"""
    y, m = key_to_ym(k)
    return f'{MONTHS[m - 1]}-{y % 100:02d}'


def long_month(k):
    y, m = key_to_ym(k)
    return f'{FULL_MONTHS[m - 1]} {y}'


def month_end_label(k):
    """'2026-11' -> '30-Nov-26'"""
    import calendar
    y, m = key_to_ym(k)
    return f'{calendar.monthrange(y, m)[1]}-{MONTHS[m - 1]}-{y % 100:02d}'


def month_end_long(k):
    """'2026-10' -> '31-Oct-2026'"""
    import calendar
    y, m = key_to_ym(k)
    return f'{calendar.monthrange(y, m)[1]}-{MONTHS[m - 1]}-{y}'


def indian(n, dec=0):
    """Indian digit grouping: 173840 -> '1,73,840'."""
    neg = n < 0
    n = abs(n)
    s = f'{n:.{dec}f}'
    whole, _, frac = s.partition('.')
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        whole = ','.join(parts + [tail])
    out = whole + ('.' + frac if frac else '')
    return ('-' if neg else '') + out


def western(n, dec=2):
    return f'{n:,.{dec}f}'


def sign_cr(x, plus=True):
    """Rupee crore with a real minus sign: '+₹1,73,840 cr' / '−₹4,179 cr'."""
    r = round(x)
    if r < 0:
        return f'−₹{indian(-r)} cr'
    return (f'+₹{indian(r)} cr' if plus else f'₹{indian(r)} cr')


def lcr(x_cr, signed=False):
    v = x_cr / 1e5
    if signed:
        return ('−' if v < 0 else '+') + f'₹{abs(v):.2f} L cr'
    return f'₹{v:.2f} L cr'


def chg(text, value):
    cls = 'up' if value > 0 else ('dn' if value < 0 else 'flat')
    return f'<span class="chg {cls}">{text}</span>'


def pct(x, dec=1, plus=True):
    s = f'{x:.{dec}f}%'
    return ('+' + s) if (plus and x > 0) else s


def today_ist():
    return (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30))


def load_state():
    with open(STATE_PATH, encoding='utf-8') as f:
        return json.load(f)


def save_state(state, path=STATE_PATH):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(state, f, indent=1, ensure_ascii=False)
        f.write('\n')


MARK = re.compile(r'<!--auto:([a-z0-9-]+)-->(.*?)<!--/auto:\1-->', re.S)


def regions(html):
    return {m.group(1): m.group(2) for m in MARK.finditer(html)}


def replace_region(html, name, content):
    pat = re.compile(r'(<!--auto:' + re.escape(name) + r'-->)(.*?)(<!--/auto:' + re.escape(name) + r'-->)', re.S)
    found = pat.findall(html)
    if len(found) != 1:
        raise RefreshError(f'page region "{name}" found {len(found)} times, expected once')
    return pat.sub(lambda m: m.group(1) + content + m.group(3), html, count=1)
