"""Download and read the three public sources. Every parser checks its own totals."""
import io, os, re, html as htmllib
from common import RefreshError, MONTHS, FULL_MONTHS, month_key, key_to_ym

UA = {'User-Agent': 'Mozilla/5.0 (compatible; amfidasboard-refresh; +https://github.com/hasnainebrahim-prog/amfidasboard)'}
OFFLINE = os.environ.get('REFRESH_OFFLINE')  # folder of saved copies, for testing


def _get(url, name):
    if OFFLINE:
        p = os.path.join(OFFLINE, name)
        return open(p, 'rb').read() if os.path.exists(p) else None
    import requests
    for attempt in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=90)
        except requests.RequestException as e:
            if attempt == 2:
                raise RefreshError(f'could not reach {url}: {e}')
            continue
        if r.status_code == 404:
            return None
        if r.status_code != 200:
            if attempt == 2:
                raise RefreshError(f'{url} answered {r.status_code}')
            continue
        return r.content
    return None


# ---------------------------------------------------------------- AMFI monthly report (MCR)
def mcr_urls(key):
    y, m = key_to_ym(key)
    ab = MONTHS[m - 1].lower()
    return [f'https://www.amfiindia.com/spages/am{ab}{y}repo.xls',
            f'https://www.amfiindia.com/spages/am{FULL_MONTHS[m-1].lower()}{y}repo.xls',
            f'https://www.amfiindia.com/spages/am{ab}{y}repo.xlsx']


def fetch_mcr(key):
    for u in mcr_urls(key):
        b = _get(u, f'mcr_{key}.xlsx' if OFFLINE else u.rsplit('/', 1)[1])
        if b and len(b) > 5000 and not b.lstrip().startswith(b'<'):
            return b, u
    return None, None


def _num(v):
    if v is None:
        return None
    s = str(v).strip().replace(',', '')
    s = re.sub(r'^#+\s*', '', s)
    if s in ('', 'nan', 'NaN', '-', 'None'):
        return None
    try:
        return float(s)
    except ValueError:
        return None


ROMAN = {'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X'}


def parse_mcr(raw, expect_key=None):
    import pandas as pd
    try:
        df = pd.read_excel(io.BytesIO(raw), sheet_name=0, header=None, dtype=object)
    except Exception as e:
        raise RefreshError(f'AMFI monthly report could not be opened: {e}')
    cells = [[None if (isinstance(v, float) and v != v) else v for v in row] for row in df.values.tolist()]
    title = ' '.join(str(c) for r in cells[:4] for c in r if c is not None)
    m = re.search(r'month of\s+([A-Za-z]+)\s*-?\s*(\d{4})', title)
    if not m:
        raise RefreshError('AMFI monthly report: month not found in its title')
    mon = [x.lower() for x in FULL_MONTHS].index(m.group(1).lower()) + 1
    key = month_key(int(m.group(2)), mon)
    if expect_key and key != expect_key:
        raise RefreshError(f'AMFI monthly report is for {key}, expected {expect_key}')
    # header row: the one whose text mentions "Net Inflow"
    hdr = next((i for i, r in enumerate(cells) if any('Net Inflow' in str(c) for c in r if c)), None)
    if hdr is None:
        raise RefreshError('AMFI monthly report: header row not found')
    H = [str(c or '') for c in cells[hdr]]
    def col(word):
        for i, h in enumerate(H):
            if word.lower() in h.lower():
                return i
        raise RefreshError(f'AMFI monthly report: column "{word}" not found')
    c_name, c_fol, c_net, c_aum, c_avg = col('Scheme Name'), col('No. of Folios'), col('Net Inflow'), col('Net Assets Under Management as on'), col('Average Net Assets')
    out = {'key': key, 'schemes': [], 'subtotals': {}}
    section, group = None, None
    for r in cells[hdr + 1:]:
        sr = str(r[0]).strip() if r[0] is not None else ''
        name = str(r[c_name]).strip() if r[c_name] is not None else ''
        if not name:
            continue
        if sr in ('A', 'B', 'C'):
            section = sr; group = None; continue
        if sr in ROMAN and _num(r[c_aum]) is None:
            group = sr; continue
        vals = {'folios': _num(r[c_fol]), 'net': _num(r[c_net]), 'aum': _num(r[c_aum]), 'avg': _num(r[c_avg])}
        low = name.lower()
        if low.startswith('sub total') or low.startswith('total'):
            out['subtotals'][f'{section}-{group}' if low.startswith('sub') else name] = vals
            continue
        if low.startswith('grand total'):
            out['grand'] = vals; continue
        if 'fund of funds scheme (domestic)' in low:
            out['fof_domestic'] = vals; continue
        if vals['aum'] is None:
            continue
        out['schemes'].append({'section': section, 'group': group, 'name': name, **vals})
    if 'grand' not in out:
        raise RefreshError('AMFI monthly report: Grand Total row not found')
    g = out['grand']
    # check: open-ended subtotals + closed + interval add up to the grand total
    parts = [v['aum'] for k, v in out['subtotals'].items() if k.startswith('A-')]
    for k, v in out['subtotals'].items():
        if k.startswith('Total B') or k.startswith('Total C'):
            parts.append(v['aum'])
    if not parts or abs(sum(parts) - g['aum']) > 0.005 * g['aum']:
        raise RefreshError(f'AMFI monthly report: parts ({sum(parts):,.0f}) do not add up to the Grand Total ({g["aum"]:,.0f})')
    for need in ('A-I', 'A-II', 'A-III', 'A-VI', 'A-VII'):
        if need not in out['subtotals']:
            raise RefreshError(f'AMFI monthly report: subtotal {need} missing')
    return out


def scheme(mcr, group, startswith, section='A'):
    hits = [s for s in mcr['schemes'] if s['section'] == section and s['group'] == group and s['name'].lower().startswith(startswith.lower())]
    if len(hits) != 1:
        raise RefreshError(f'AMFI monthly report: expected one "{startswith}" row in group {group}, found {len(hits)}')
    return hits[0]


def monthly_record(mcr):
    """The month's figures in the shape the pages use."""
    st = mcr['subtotals']; g = mcr['grand']
    gold = scheme(mcr, 'VII', 'Gold ETF')
    eq = lambda n: scheme(mcr, 'II', n)['net']
    cats = {
        'Large Cap': eq('Large Cap'), 'Mid Cap': eq('Mid Cap'), 'Small Cap': eq('Small Cap'),
        'Flexi Cap': eq('Flexi Cap'), 'Multi Cap': eq('Multi Cap'), 'Large & Mid Cap': eq('Large & Mid Cap'),
        'Sectoral/Thematic': eq('Sectoral') + eq('Thematic'), 'Value/Contra': eq('Value') + eq('Contra'),
        'Focused': eq('Focused'), 'ELSS': eq('ELSS'),
        'Liquid': scheme(mcr, 'I', 'Liquid')['net'], 'Overnight': scheme(mcr, 'I', 'Overnight')['net'],
        'Money Market': scheme(mcr, 'I', 'Money Market')['net'], 'Arbitrage': scheme(mcr, 'III', 'Arbitrage')['net'],
        'Multi Asset': scheme(mcr, 'III', 'Multi Asset')['net'], 'Index Funds': st['A-VI']['net'],
        'Gold ETF': gold['net'], 'Other ETFs (excl. gold)': st['A-VII']['net'] - gold['net'],
    }
    return {
        'aum_cr': g['aum'], 'avg_aum_cr': g['avg'], 'folios': g['folios'], 'nf': g['net'],
        'eq_aum_cr': st['A-II']['aum'], 'eqnf': st['A-II']['net'], 'debtnf': st['A-I']['net'],
        'hynf': st['A-III']['net'], 'pasnf': st['A-VI']['net'] + st['A-VII']['net'],
        'cats': {k: round(v, 2) for k, v in cats.items()},
        'schemes': [{'group': s['group'], 'name': s['name'], 'net': s['net']} for s in mcr['schemes'] if s['section'] == 'A'],
    }


# ---------------------------------------------------------------- AMFI fund-wise average AUM (quarterly)
FWISE_URL = 'https://portal.amfiindia.com/rssNAV.aspx?fwise=y'


def fetch_fwise():
    b = _get(FWISE_URL, 'fwise.xml')
    if not b:
        raise RefreshError('AMFI fund-wise average AUM feed could not be read')
    return b


def _q_label(text):
    m = re.search(r'([A-Za-z]+)\s*-\s*([A-Za-z]+)\s+(\d{4})', text)
    if not m:
        raise RefreshError(f'AMFI feed: quarter "{text}" not understood')
    return f'{m.group(1)[:3].title()}-{m.group(2)[:3].title()} {m.group(3)}'


def parse_fwise(raw):
    text = raw.decode('iso-8859-1', errors='replace')
    items = re.findall(r'<item>(.*?)</item>', text, re.S)
    if len(items) < 30:
        raise RefreshError(f'AMFI feed lists only {len(items)} fund houses')
    out, quarters = [], set()
    for it in items:
        name = htmllib.unescape(re.search(r'<title>(.*?)</title>', it, re.S).group(1)).strip()
        cells = [re.sub(r'<[^>]+>', '', c).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>', it, re.S)]
        pairs = dict(zip(cells[0::2], cells[1::2]))
        q = next((v for k, v in pairs.items() if 'quarter' in k.lower()), None)
        ex = next((v for k, v in pairs.items() if 'excluding' in k.lower()), None)
        fof = next((v for k, v in pairs.items() if 'fund of funds' in k.lower() and 'excluding' not in k.lower()), None)
        if q:
            quarters.add(_q_label(q))
        exn, fofn = _num(ex), _num(fof)
        out.append({'amc': name, 'excl_cr': None if exn is None else round(exn / 100, 2),
                    'fof_cr': None if fofn is None else round(fofn / 100, 2)})
    if len(quarters) != 1:
        raise RefreshError(f'AMFI feed mixes quarters: {sorted(quarters)}')
    if not any('kotak' in a['amc'].lower() and a['excl_cr'] for a in out):
        raise RefreshError('AMFI feed has no Kotak figure')
    return quarters.pop(), out


def quarter_summary(qlabel, amcs):
    vals = sorted([a for a in amcs if a['excl_cr']], key=lambda a: -a['excl_cr'])
    tot = sum(a['excl_cr'] for a in vals)
    k = next(i for i, a in enumerate(vals) if 'kotak' in a['amc'].lower())
    return {'q': qlabel, 'industry_cr': round(tot, 2), 'kotak_cr': vals[k]['excl_cr'],
            'share': round(vals[k]['excl_cr'] / tot * 100, 2), 'rank': k + 1, 'n': len(amcs)}


# ---------------------------------------------------------------- SEBI report of portfolio managers
SEBI_URL = 'https://www.sebi.gov.in/statistics/assets-managed.html'


def fetch_sebi():
    b = _get(SEBI_URL, 'sebi.html')
    if not b:
        raise RefreshError('SEBI PMS report could not be read')
    return b


def parse_sebi(raw):
    t = raw.decode('utf-8', errors='replace')
    m = re.search(r'As on\s+([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})', t)
    if not m:
        raise RefreshError('SEBI PMS report: "As on" date not found')
    mon = [x.lower() for x in FULL_MONTHS].index(m.group(1).lower()) + 1
    key = month_key(int(m.group(3)), mon)
    rows = []
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', t, re.S):
        cells = [htmllib.unescape(re.sub(r'<[^>]+>', '', c)).replace('\xa0', ' ').strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, re.S)]
        if cells:
            rows.append(cells)
    def row(label):
        r = [x for x in rows if x and x[0].lower().startswith(label.lower())]
        if not r:
            raise RefreshError(f'SEBI PMS report: row "{label}" not found')
        return r[0]
    cl = row('No. of Clients'); tot = row('Total*'); le = row('Listed Equity'); gt = row('Grand Total'); ep = row('EPFO/PF')
    d = {
        'key': key,
        'clients': {'disc': _num(cl[1]), 'nondisc': _num(cl[2]), 'coinv': _num(cl[3]), 'adv': _num(cl[4])},
        'aum': {'disc': _num(tot[1]), 'nondisc': _num(tot[2]), 'coinv': _num(tot[3]), 'adv': _num(le[4]) if len(le) > 4 else None},
        'grand_cr': _num(gt[1]), 'epfo_cr': _num(ep[3]) if len(ep) > 3 else None,
    }
    n = re.search(r'submissions made by\s+(\d+)', t)
    d['pms_count'] = int(n.group(1)) if n else None
    a = d['aum']
    if None in (a['disc'], a['nondisc'], a['coinv'], d['grand_cr']):
        raise RefreshError('SEBI PMS report: a total is missing')
    if a['adv'] is None:
        a['adv'] = d['grand_cr'] - a['disc'] - a['nondisc'] - a['coinv']
    if abs(a['disc'] + a['nondisc'] + a['coinv'] + a['adv'] - d['grand_cr']) > 0.01 * d['grand_cr']:
        raise RefreshError('SEBI PMS report: segments do not add up to the Grand Total')
    return d
