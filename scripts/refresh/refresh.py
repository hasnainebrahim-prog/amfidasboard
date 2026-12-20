"""Check AMFI and SEBI for new figures and rewrite the automatic parts of latest.html and main_dashboard.html.

Each source is handled on its own. If a source can't be read, or one of its numbers fails a check, its part of the
pages is left exactly as it was and the run ends as failed (GitHub then emails the repository owner). Pages are only
written after every page has been rebuilt and checked, so a half-written page can't be published.

Options:  --dry-run   read the sources and rebuild in memory, but write nothing
          --sip MONTH CONTRIBUTION_CR [SIP_AUM_LAKH_CR] [ACCOUNTS_CRORE]   add one month's SIP figures by hand
"""
import argparse, copy, json, os, re, sys, tempfile, traceback
sys.path.insert(0, os.path.dirname(__file__))
from common import (ROOT, STATE_PATH, RefreshError, load_state, save_state, regions, replace_region, prev_month_key,
                    month_key, key_to_ym, short_month, today_ist)
import sources, render

VERIFY = False
PAGES = {'latest.html': render.LATEST, 'main_dashboard.html': render.MAIN}
# which page parts depend on which source
NEEDS = {
    'mf': {'sub', 'kpi-mf-aum', 'kpi-mf-flow', 'kpi-mf-eq', 'h2-mf', 'mf-head', 'h2-movers', 'cat-detail', 'latest-data', 'stamp',
           'title', 'kpi-aum', 'kpi-eq', 'kpi-nf', 'kpi-folio', 'note-src', 'cat-table', 'D'},
    'q': {'sub', 'kpi-kotak', 'kotak-q', 'top10', 'latest-data', 'stamp', 'kpi-kotak', 'h2-amc', 'q-table', 'amc-table', 'D'},
    'pms': {'sub', 'kpi-pms', 'h2-pms', 'pms-seg', 'latest-data', 'stamp'},
    'sip': {'kpi-sip', 'mf-head', 'latest-data', 'D'},
}


def next_month_key(k):
    y, m = key_to_ym(k)
    return month_key(y + 1, 1) if m == 12 else month_key(y, m + 1)


QORDER = ['Jan-Mar', 'Apr-Jun', 'Jul-Sep', 'Oct-Dec']


def q_index(label):
    a, y = label.rsplit(' ', 1)
    return int(y) * 4 + QORDER.index(a)


def within(new, old, limit, what):
    if old and abs(new / old - 1) > limit:
        raise RefreshError(f'{what} moved {(new / old - 1) * 100:+.1f}% in one step, more than the {limit * 100:.0f}% allowed; '
                           'left unchanged so someone can check it')


# ------------------------------------------------------------------ one function per source
def update_mf(state, log):
    last = max(state['mf'])
    nxt = next_month_key(last)
    raw, url = sources.fetch_mcr(nxt)
    if not raw:
        log.append(f'AMFI monthly report for {short_month(nxt)}: not published yet')
        if VERIFY:
            # dry runs also read the latest month again, to prove the reader still understands AMFI's file
            praw, _ = sources.fetch_mcr(last)
            if not praw:
                raise RefreshError(f'AMFI monthly report for {short_month(last)} could not be read again')
            prec = sources.monthly_record(sources.parse_mcr(praw, last))
            within(prec['aum_cr'], state['mf'][last]['aum_cr'], 0.005, f'{short_month(last)} AUM read again')
            for c, v in prec['cats'].items():
                if abs(v - state['mf'][last]['cats'][c]) > 1:
                    raise RefreshError(f'{short_month(last)} {c} reads {v:,.2f}, page has {state["mf"][last]["cats"][c]:,.2f}')
            log.append(f'AMFI monthly report for {short_month(last)}: read again and matches the page')
        return False
    rec = sources.monthly_record(sources.parse_mcr(raw, nxt))
    rec['source'] = url
    # the month before is read again in full, for the category swings and exact comparisons
    praw, purl = sources.fetch_mcr(last)
    if not praw:
        raise RefreshError(f'AMFI monthly report for {short_month(last)} could not be read again')
    prec = sources.monthly_record(sources.parse_mcr(praw, last))
    prec['source'] = purl
    old = state['mf'][last]
    within(prec['aum_cr'], old['aum_cr'], 0.01, f'{short_month(last)} AUM read again')
    within(rec['aum_cr'], prec['aum_cr'], 0.25, 'Industry AUM')
    within(rec['folios'], prec['folios'], 0.10, 'Total folios')
    within(rec['eq_aum_cr'], prec['eq_aum_cr'], 0.25, 'Equity AUM')
    state['mf'][last] = prec
    state['mf'][nxt] = rec
    for k in sorted(state['mf'])[:-2]:
        state['mf'][k].pop('schemes', None)
    for k in sorted(state['mf'])[:-24]:
        del state['mf'][k]
    log.append(f'AMFI monthly report for {short_month(nxt)}: added (AUM {rec["aum_cr"] / 1e5:.2f} lakh crore, net flow {rec["nf"]:,.0f} crore)')
    return True


def update_quarter(state, log):
    q, amcs = sources.parse_fwise(sources.fetch_fwise())
    last = state['quarters'][-1]['q']
    if q_index(q) <= q_index(last):
        log.append(f'AMFI fund-wise average AUM: still {q}, nothing new')
        return False
    if q_index(q) != q_index(last) + 1:
        raise RefreshError(f'AMFI feed jumped from {last} to {q}; a quarter seems to be missing')
    summ = sources.quarter_summary(q, amcs)
    within(summ['industry_cr'], state['quarters'][-1]['industry_cr'], 0.20, 'Industry quarterly average AUM')
    within(summ['kotak_cr'], state['quarters'][-1]['kotak_cr'], 0.25, 'Kotak quarterly average AUM')
    state['quarters'].append(summ)
    state['quarters'] = state['quarters'][-8:]
    state['amcs'][q] = amcs
    for k in [k for k in state['amcs'] if k not in (last, q)]:
        del state['amcs'][k]
    log.append(f'AMFI fund-wise average AUM: added {q} (Kotak {summ["share"]:.2f}%, rank {summ["rank"]})')
    return True


def update_pms(state, log):
    d = sources.parse_sebi(sources.fetch_sebi())
    last = max(state['pms'])
    if d['key'] <= last:
        log.append(f'SEBI PMS report: still {short_month(d["key"])}, nothing new')
        return False
    within(d['grand_cr'], state['pms'][last]['grand_cr'], 0.20, 'PMS industry AUM')
    k = d.pop('key')
    state['pms'][k] = d
    for x in sorted(state['pms'])[:-25]:
        del state['pms'][x]
    log.append(f'SEBI PMS report: added {short_month(k)} (AUM {d["grand_cr"] / 1e5:.2f} lakh crore)')
    return True


def add_sip(state, args, log):
    m = re.fullmatch(r'(\d{4})-(\d{2})', args.sip[0])
    if not m:
        raise RefreshError('SIP month must look like 2026-12')
    k = args.sip[0]
    vals = [float(x.replace(',', '')) if x not in ('', None) else None for x in args.sip[1:]] + [None, None]
    rec = {'contribution_cr': vals[0], 'sip_aum_lcr': vals[1], 'accounts_crore': vals[2]}
    prev = state['sip'].get(prev_month_key(k))
    if prev:
        within(rec['contribution_cr'], prev['contribution_cr'], 0.20, 'SIP contribution')
    state['sip'][k] = rec
    log.append(f'SIP for {short_month(k)} added by hand: {vals[0]:,.0f} crore')
    return True


# ------------------------------------------------------------------ rebuild pages
D_RE = re.compile(r'(const D=)(\{.*?\})(;const o=)', re.S)


def rebuild(page, html, state, changed):
    want = set().union(*(NEEDS[c] for c in changed))
    have = regions(html)
    for name, fn in PAGES[page].items():
        if name not in have:
            raise RefreshError(f'{page}: marked part "{name}" is missing')
        if name not in want:
            continue
        out = fn(state)
        if out is None:
            continue
        html = replace_region(html, name, out)
    if page == 'main_dashboard.html' and 'D' in want:
        m = D_RE.search(html)
        if not m:
            raise RefreshError('main_dashboard.html: chart data not found')
        newD = render.main_D(state, json.loads(m.group(2)))
        html = html[:m.start(2)] + json.dumps(newD, ensure_ascii=False) + html[m.end(2):]
    return html


def check_page(page, html):
    """Last checks before a page is written."""
    if page == 'latest.html':
        m = re.search(r'<script id="latest-data" type="application/json">(.*?)</script>', html, re.S)
        if not m:
            raise RefreshError('latest.html: chart figures missing')
        d = json.loads(m.group(1))
        if len(d['m']) != len(d['aum']) or not d['m']:
            raise RefreshError('latest.html: chart figures are uneven')
    else:
        json.loads(D_RE.search(html).group(2))
    for name, text in regions(html).items():
        if re.search(r'\bnan\b|\bNone\b|undefined|\binf\b', text):
            raise RefreshError(f'{page}: an empty value slipped into the "{name}" part')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--sip', nargs='+')
    ap.add_argument('--root', default=ROOT)
    args = ap.parse_args()
    global VERIFY
    VERIFY = args.dry_run
    state = load_state()
    before = copy.deepcopy(state)
    log, failed, changed = [], [], set()
    steps = [('mf', update_mf), ('q', update_quarter), ('pms', update_pms)]
    for name, fn in steps:
        snapshot = copy.deepcopy(state)
        try:
            if fn(state, log):
                changed.add(name)
        except Exception as e:  # one bad source must not stop the others
            state.clear(); state.update(snapshot)
            msg = str(e) if isinstance(e, RefreshError) else f'{type(e).__name__}: {e}'
            failed.append(f'{name}: {msg}')
            log.append(f'PROBLEM, left unchanged: {msg}')
            traceback.print_exc()
    if args.sip:
        try:
            if add_sip(state, args, log):
                changed.add('sip')
        except Exception as e:
            failed.append(f'sip: {e}')
            log.append(f'PROBLEM with SIP figures, left unchanged: {e}')

    if changed:
        state['last_checked'] = today_ist().strftime('%d-%b-%Y')
        new_pages = {}
        for page in PAGES:
            p = os.path.join(args.root, page)
            html = open(p, encoding='utf-8').read()
            out = rebuild(page, html, state, changed)
            check_page(page, out)
            new_pages[page] = out
        if not args.dry_run:
            # write everything to temporary files first, then swap them in
            tmp = {}
            for page, out in new_pages.items():
                fd, t = tempfile.mkstemp(dir=args.root, suffix='.tmp')
                with os.fdopen(fd, 'w', encoding='utf-8') as f:
                    f.write(out)
                tmp[page] = t
            fd, ts = tempfile.mkstemp(dir=os.path.dirname(STATE_PATH), suffix='.tmp'); os.close(fd)
            save_state(state, ts)
            for page, t in tmp.items():
                os.replace(t, os.path.join(args.root, page))
            os.replace(ts, STATE_PATH)
    summary = '\n'.join(['## Dashboard refresh', ''] + [f'- {x}' for x in log] +
                        ['', 'Pages rewritten: ' + (', '.join(sorted(changed)) if changed and not args.dry_run else 'none')])
    print(summary)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as f:
            f.write(summary + '\n')
    if failed:
        print('\nFAILED: ' + ' | '.join(failed), file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
