"""Turn the saved figures into the HTML pieces of latest.html and main_dashboard.html."""
import json
from common import (indian, western, sign_cr, lcr, chg, pct, short_month, long_month,
                    month_end_label, month_end_long, prev_month_key)

AMFI_NOTE_PAGE = 'https://www.amfiindia.com/otherdata/amfi-monthlynote'


def _m(state):
    keys = sorted(state['mf'])
    return keys[-1], keys[-2], state['mf'][keys[-1]], state['mf'][keys[-2]]


def mcr_link(state, k):
    u = state['mf'][k].get('source')
    return u or f'https://www.amfiindia.com/spages/am{short_month(k)[:3].lower()}20{k[2:4]}repo.xls'


# ------------------------------------------------------------------ latest.html
def latest_sub(state):
    k = sorted(state['mf'])[-1]
    q = state['quarters'][-1]['q']
    p = sorted(state['pms'])[-1]
    man = state.get('manual_labels', {})
    return (f'MF data to {short_month(k)} (AMFI) · Kotak AMC share to {q} · '
            f'Direct plans to {man.get("direct", "Oct-26")} · PMS industry to {short_month(p)} (APMI/SEBI) · '
            f'PMS league to {man.get("league", "Mar-26")} · Kotak PMS returns to {man.get("kotak_pms", "31-Oct-2026")}')


def latest_kpi_mf_aum(state):
    k, kp, c, p = _m(state)
    d = c['aum_cr'] - p['aum_cr']
    return (f'<div class="kpi"><div class="kl">MF industry AUM</div><div class="kv">{lcr(c["aum_cr"])}</div>'
            f'<div class="kc">{chg(lcr(d, True), d)} <span class="vs">vs {short_month(kp)} ({pct(d / p["aum_cr"] * 100)})</span></div>'
            f'<div class="ks">Month-end, {short_month(k)} · AMFI</div></div>')


def latest_kpi_mf_flow(state):
    k, kp, c, p = _m(state)
    return (f'<div class="kpi"><div class="kl">MF net flows</div><div class="kv">{sign_cr(c["nf"], plus=False)}</div>'
            f'<div class="kc"><span class="vs">{short_month(kp)}: {sign_cr(p["nf"], plus=False)}</span></div>'
            f'<div class="ks">All schemes, {short_month(k)} · AMFI</div></div>')


def latest_kpi_mf_eq(state):
    k, kp, c, p = _m(state)
    d = c['eqnf'] - p['eqnf']
    rel = f'({d / abs(p["eqnf"]) * 100:+.0f}%)' if p['eqnf'] else ''
    return (f'<div class="kpi"><div class="kl">Equity net inflow</div><div class="kv">{sign_cr(c["eqnf"], plus=False)}</div>'
            f'<div class="kc">{chg(sign_cr(d), d)} <span class="vs">{rel}</span></div>'
            f'<div class="ks">Open-ended equity, {short_month(k)}</div></div>')


def latest_kpi_sip(state):
    sip = state.get('sip', {})
    if not sip:
        return None
    k = max(sip); kp = prev_month_key(k)
    c = sip[k]['contribution_cr']
    if kp in sip:
        d = c - sip[kp]['contribution_cr']
        kc = f'{chg(sign_cr(d), d)} <span class="vs">vs {short_month(kp)}</span>'
    else:
        kc = ''
    return (f'<div class="kpi"><div class="kl">SIP contribution</div><div class="kv">{sign_cr(c, plus=False)}</div>'
            f'<div class="kc">{kc}</div><div class="ks">{short_month(k)} · AMFI Monthly Note</div></div>')


def latest_kpi_kotak(state):
    q, qp = state['quarters'][-1], state['quarters'][-2]
    d = q['share'] - qp['share']
    if q['rank'] == qp['rank']:
        rk = '<span class="chg flat">no change</span>'
    else:
        rk = chg(f'was #{qp["rank"]}', qp['rank'] - q['rank'])
    return (f'<div class="kpi"><div class="kl">Kotak AMC share</div><div class="kv">{q["share"]:.2f}% · #{q["rank"]}</div>'
            f'<div class="kc">{chg(f"{d:+.2f} pp", d)} <span class="vs">rank {rk}</span></div>'
            f'<div class="ks">QAAUM {q["q"]} · AMFI</div></div>')


def _pms(state):
    keys = sorted(state['pms'])
    return keys[-1], keys[-2], state['pms'][keys[-1]], state['pms'][keys[-2]]


def latest_kpi_pms(state):
    k, kp, c, p = _pms(state)
    d = c['grand_cr'] - p['grand_cr']
    ep = c['epfo_cr'] / c['grand_cr'] * 100 if c.get('epfo_cr') else None
    tail = f' · {ep:.0f}% EPFO/PF' if ep else ''
    return (f'<div class="kpi"><div class="kl">PMS industry AUM</div><div class="kv">{lcr(c["grand_cr"])}</div>'
            f'<div class="kc">{chg(lcr(d, True), d)} <span class="vs">vs {short_month(kp)} ({pct(d / p["grand_cr"] * 100)})</span></div>'
            f'<div class="ks">{short_month(k)} · APMI/SEBI{tail}</div></div>')


def latest_h2_mf(state):
    k, kp, _, _ = _m(state)
    return f'Mutual funds – {short_month(k)} vs {short_month(kp)} <a href="main_dashboard.html">Open main MF dashboard &rsaquo;</a>'


def _row(label, a, b, d, dtext, note=''):
    return (f'<tr><td>{label}</td><td class="n">{a}</td><td class="n b">{b}</td>'
            f'<td class="n">{chg(dtext, d)}</td><td class="nt">{note}</td></tr>')


def latest_mf_head(state):
    k, kp, c, p = _m(state)
    S, P = short_month(k), short_month(kp)
    rows = []
    d = c['aum_cr'] - p['aum_cr']; rows.append(_row('Industry AUM (month-end)', lcr(p['aum_cr']), lcr(c['aum_cr']), d, lcr(d, True)))
    if p.get('avg_aum_cr') and c.get('avg_aum_cr'):
        d = c['avg_aum_cr'] - p['avg_aum_cr']; rows.append(_row('Average AUM', lcr(p['avg_aum_cr']), lcr(c['avg_aum_cr']), d, lcr(d, True)))
    for label, f in [('Net flows – all schemes', 'nf'), ('Equity (open-ended)', 'eqnf'), ('Debt', 'debtnf'),
                     ('Hybrid', 'hynf'), ('Passive (index funds + ETFs)', 'pasnf')]:
        d = c[f] - p[f]
        note = ''
        if f == 'debtnf':
            note = '; '.join(f'{n} {sign_cr(c["cats"][n])}' for n in ('Overnight', 'Liquid', 'Money Market'))
            note = note.replace('Money Market', 'Money market')
        rows.append(_row(label, sign_cr(p[f]), sign_cr(c[f]), d, sign_cr(d), note))
    sip = state.get('sip', {})
    if k in sip and kp in sip:
        d = sip[k]['contribution_cr'] - sip[kp]['contribution_cr']
        rows.append(_row('SIP contribution', sign_cr(sip[kp]['contribution_cr'], plus=False), sign_cr(sip[k]['contribution_cr'], plus=False), d, sign_cr(d), 'AMFI Monthly Note'))
    else:
        last = max(sip) if sip else None
        rows.append(f'<tr><td>SIP contribution</td><td class="n">—</td><td class="n b">—</td><td class="n">—</td>'
                    f'<td class="nt">AMFI\'s {S} SIP figure is added by hand once its Monthly Note is out'
                    + (f' (latest added: {short_month(last)}, {sign_cr(sip[last]["contribution_cr"], plus=False)})' if last else '') + '</td></tr>')
    d = c['folios'] - p['folios']
    rows.append(f'<tr><td>Total folios</td><td class="n">{p["folios"] / 1e7:.2f} cr</td><td class="n b">{c["folios"] / 1e7:.2f} cr</td>'
                f'<td class="n">{chg(f"{d / 1e5:+.1f} lakh", d)}</td><td class="nt"></td></tr>')
    return (f'<h3>Industry headline numbers ({P} → {S})</h3><table><tr><th>Metric</th><th class="n">{P}</th><th class="n">{S}</th>'
            f'<th class="n">Change</th><th>Note</th></tr>' + ''.join(rows) + '</table>'
            f'<div class=src>Source: <a href="{mcr_link(state, k)}">AMFI monthly report {S}</a> and {P}; as of {S} month-end. '
            f'SIP: <a href="{AMFI_NOTE_PAGE}" target="_blank" rel="noopener">AMFI Monthly Notes</a>.</div>')


def _cat_label(s):
    n = s['name'].replace(' Fund', '').replace(' Schemes', '').strip()
    return ('ETF: ' + n) if s['group'] == 'VII' else n


GROUPS = {'I': 'Debt', 'II': 'Equity', 'III': 'Hybrid', 'IV': 'Life Cycle', 'V': 'Solution Oriented',
          'VI': 'Index Funds', 'VII': 'Exchange Traded Funds (ETFs)', 'VIII': 'Overseas FoF'}


def movers(state):
    k, kp, c, p = _m(state)
    prev = {(s['group'], s['name']): s['net'] for s in p.get('schemes', [])}
    rows = []
    for s in c.get('schemes', []):
        if (s['group'], s['name']) in prev and s['net'] is not None and prev[(s['group'], s['name'])] is not None:
            rows.append({'label': _cat_label(s), 'group': GROUPS.get(s['group'], s['group']),
                         'prev': prev[(s['group'], s['name'])], 'cur': s['net'],
                         'swing': s['net'] - prev[(s['group'], s['name'])]})
    # a name used in two groups (AMFI has a "Sectoral Fund" under both debt and equity) gets its group in front
    seen = {}
    for r in rows:
        seen.setdefault(r['label'], set()).add(r['group'])
    for r in rows:
        if len(seen[r['label']]) > 1:
            r['label'] = f"{r['group']}: {r['label']}"
    rows.sort(key=lambda r: -abs(r['swing']))
    top = rows[:10]
    return sorted([r for r in top if r['swing'] >= 0], key=lambda r: -r['swing']) + \
        sorted([r for r in top if r['swing'] < 0], key=lambda r: r['swing'])


def latest_h2_movers(state):
    k, kp, _, _ = _m(state)
    return f'Top category movers ({short_month(kp)} → {short_month(k)}, change in net flow)'


def latest_cat_detail(state):
    k, kp, _, _ = _m(state)
    rs = movers(state)
    if not rs:
        return None
    body = ''.join(f'<tr><td>{r["label"]}</td><td class="nt">{r["group"]}</td><td class="n">{sign_cr(r["prev"])}</td>'
                   f'<td class="n b">{sign_cr(r["cur"])}</td><td class="n">{chg(sign_cr(r["swing"]), r["swing"])}</td></tr>' for r in rs)
    return (f'<table><tr><th>Category</th><th>Group</th><th class="n">{short_month(kp)}</th><th class="n">{short_month(k)}</th>'
            f'<th class="n">Swing</th></tr>{body}</table><div class=src>Source: <a href="{mcr_link(state, k)}">AMFI monthly report {short_month(k)}</a> '
            f'and {short_month(kp)}; as of {short_month(k)} month-end. Open-ended categories under the revised SEBI category list (both months).</div>')


def latest_kotak_q(state):
    qs = state['quarters'][-5:]
    body = ''.join(f'<tr{" class=kotak" if i == len(qs) - 1 else ""}><td>{q["q"]}</td><td class="n">{lcr(q["kotak_cr"])}</td>'
                   f'<td class="n">{q["share"]:.2f}%</td><td class="n">#{q["rank"]} of {q["n"]}</td></tr>' for i, q in enumerate(qs))
    return ('<table style="margin-top:8px"><tr><th>Quarter</th><th class="n">Kotak QAAUM</th><th class="n">Share</th><th class="n">Rank</th></tr>'
            + body + '</table><div class=src>Source: AMFI Average AUM – fund-wise disclosure (excl. domestic FoF). '
            'The next quarter is added on its own once AMFI publishes it.</div>')


def ranked(amcs):
    v = sorted([a for a in amcs if a.get('excl_cr')], key=lambda a: -a['excl_cr'])
    tot = sum(a['excl_cr'] for a in v)
    return v, tot


def prev_lookup(amcs):
    """Rank and value of each AMC in the previous quarter. A stored rank wins (the seed keeps only a top 15)."""
    v, _ = ranked(amcs)
    rank = {a['amc']: a.get('rank') or i + 1 for i, a in enumerate(v)}
    return rank, {a['amc']: a['excl_cr'] for a in v}


def latest_top10(state):
    q = state['quarters'][-1]
    cur, tot = ranked(state['amcs'][q['q']])
    prevq = state['quarters'][-2]['q']
    prank, pval = prev_lookup(state['amcs'].get(prevq, []))
    rows = []
    for i, a in enumerate(cur[:10]):
        qoq = f'{(a["excl_cr"] / pval[a["amc"]] - 1) * 100:+.1f}%' if a['amc'] in pval else '—'
        pr = f'#{prank[a["amc"]]}' if a['amc'] in prank else '—'
        kc = ' class=kotak' if 'kotak' in a['amc'].lower() else ''
        rows.append(f'<tr{kc}><td class="n">{i + 1}</td><td>{a["amc"]}</td><td class="n b">{lcr(a["excl_cr"])}</td>'
                    f'<td class="n">{a["excl_cr"] / tot * 100:.2f}%</td><td class="n">{qoq}</td><td class="n">{pr}</td></tr>')
    return (f'<h3>Top 10 AMCs by QAAUM – {q["q"]}</h3><table><tr><th class="n">#</th><th>AMC</th><th class="n">QAAUM</th>'
            f'<th class="n">Share</th><th class="n">QoQ</th><th class="n">Prev rank</th></tr>' + ''.join(rows) +
            f'</table><div class=src>Source: AMFI Average AUM – fund-wise. QoQ vs {prevq.replace("-", "–")}.</div>')


def latest_h2_pms(state):
    k, kp, _, _ = _pms(state)
    return f'PMS industry – {short_month(k)} vs {short_month(kp)} <a href="pms/">Open PMS hub &rsaquo;</a>'


def latest_pms_seg(state):
    k, kp, c, p = _pms(state)
    segs = [('Discretionary', 'disc'), ('Non-discretionary', 'nondisc'), ('Co-investment', 'coinv'), ('Advisory', 'adv')]
    rows = []
    for label, s in segs:
        d = c['aum'][s] - p['aum'][s]; dc = c['clients'][s] - p['clients'][s]
        rows.append(f'<tr><td>{label}</td><td class="n">{lcr(p["aum"][s])}</td><td class="n b">{lcr(c["aum"][s])}</td>'
                    f'<td class="n">{chg(lcr(d, True), d)}</td><td class="n">{western(c["clients"][s], 0)}</td>'
                    f'<td class="n">{chg(f"{dc:+,.0f}", dc)}</td></tr>')
    d = c['grand_cr'] - p['grand_cr']
    tc, tp = sum(c['clients'].values()), sum(p['clients'].values())
    rows.append(f'<tr class="tot"><td>Total</td><td class="n">{lcr(p["grand_cr"])}</td><td class="n b">{lcr(c["grand_cr"])}</td>'
                f'<td class="n">{chg(lcr(d, True), d)}</td><td class="n">{western(tc, 0)}</td><td class="n">{chg(f"{tc - tp:+,.0f}", tc - tp)}</td></tr>')
    call = ''
    if c.get('epfo_cr') and p.get('epfo_cr'):
        non = c['aum']['disc'] + c['aum']['nondisc'] - c['epfo_cr']
        yk = f'{int(k[:4]) - 1}{k[4:]}'
        yoy = f' YoY total AUM: {pct((c["grand_cr"] / state["pms"][yk]["grand_cr"] - 1) * 100)} vs {short_month(yk)}.' if yk in state['pms'] else ''
        call = (f'<div class="callout"><b>EPFO/PF money:</b> {lcr(c["epfo_cr"])} = <b>{c["epfo_cr"] / c["grand_cr"] * 100:.1f}%</b> of PMS AUM at '
                f'{month_end_long(k)} (vs {p["epfo_cr"] / p["grand_cr"] * 100:.1f}% at {month_end_long(kp)}). Non-EPFO AUM: {lcr(non)}.{yoy}</div>')
    n = f' {c["pms_count"]} PMS reported to SEBI.' if c.get('pms_count') else ''
    return ('<table><tr><th>Segment</th><th class="n">AUM ' + short_month(kp) + '</th><th class="n">AUM ' + short_month(k) +
            '</th><th class="n">Change</th><th class="n">Clients ' + short_month(k) + '</th><th class="n">Δ clients</th></tr>' +
            ''.join(rows) + '</table>' + call +
            f'<div class=src>Source: <a href="https://www.sebi.gov.in/statistics/assets-managed.html">SEBI report of portfolio managers, '
            f'{month_end_long(k)}</a>. Advisory = assets advised on (AUA), not managed.{n}</div>')


def latest_data(state):
    keys = sorted(state['mf'])[-13:]
    mf = state['mf']
    sip = state.get('sip', {})
    sk = sorted(sip)[-13:]
    mv = movers(state)
    qs = state['quarters'][-5:]
    pk = sorted(state['pms'])[-13:]
    data = {
        'm': [short_month(k) for k in keys], 'aum': [round(mf[k]['aum_cr'] / 1e5, 2) for k in keys],
        'nf': [round(mf[k]['nf']) for k in keys], 'eqnf': [round(mf[k]['eqnf']) for k in keys],
        'debtnf': [round(mf[k]['debtnf']) for k in keys], 'hynf': [round(mf[k]['hynf']) for k in keys],
        'pasnf': [round(mf[k]['pasnf']) for k in keys],
        'sipm': [short_month(k) for k in sk], 'sipc': [sip[k]['contribution_cr'] for k in sk],
        'mvl': [r['label'] for r in mv], 'mvs': [round(r['swing']) for r in mv],
        'kq': [q['q'] for q in qs], 'ks': [q['share'] for q in qs],
        'pm': [short_month(k) for k in pk],
        'pdisc': [round(state['pms'][k]['aum']['disc'] / 1e5, 2) for k in pk],
        'pnon': [round(state['pms'][k]['aum']['nondisc'] / 1e5, 2) for k in pk],
        'pco': [round(state['pms'][k]['aum']['coinv'] / 1e5, 2) for k in pk],
        'padv': [round(state['pms'][k]['aum']['adv'] / 1e5, 2) for k in pk],
    }
    return '<script id="latest-data" type="application/json">' + json.dumps(data, ensure_ascii=False) + '</script>'


def latest_stamp(state):
    st = state['last_checked']
    return (f'<p class="autostamp">Updated automatically from AMFI and SEBI: mutual fund figures to {short_month(sorted(state["mf"])[-1])}, '
            f'Kotak share to {state["quarters"][-1]["q"]}, PMS industry to {short_month(sorted(state["pms"])[-1])}. Last checked {st}. '
            'SIP, direct plans, the PMS league and Kotak PMS strategy figures are updated by hand.</p>')


LATEST = {
    'sub': latest_sub, 'kpi-mf-aum': latest_kpi_mf_aum, 'kpi-mf-flow': latest_kpi_mf_flow, 'kpi-mf-eq': latest_kpi_mf_eq,
    'kpi-sip': latest_kpi_sip, 'kpi-kotak': latest_kpi_kotak, 'kpi-pms': latest_kpi_pms, 'h2-mf': latest_h2_mf, 'mf-head': latest_mf_head,
    'h2-movers': latest_h2_movers, 'cat-detail': latest_cat_detail, 'kotak-q': latest_kotak_q, 'top10': latest_top10,
    'h2-pms': latest_h2_pms, 'pms-seg': latest_pms_seg, 'latest-data': latest_data, 'stamp': latest_stamp,
}


# ------------------------------------------------------------------ main_dashboard.html
def main_title(state):
    k = sorted(state['mf'])[-1]
    return (f'<h1>AMFI Mutual Fund Industry Dashboard — {long_month(k)}</h1><div style="font-size:12px">Updated {state["last_checked"]} '
            '(IST) for Hasnain | All amounts ₹ crore unless stated (L cr = lakh crore) | Real AMFI / public data only</div>')


def main_kpi_aum(state):
    k, kp, c, p = _m(state)
    avg = f'; Avg AUM {lcr(c["avg_aum_cr"])}' if c.get('avg_aum_cr') else ''
    return (f'<div class="k"><div class="t">Industry AUM, {month_end_label(k)}</div><div class="v">{lcr(c["aum_cr"])}</div>'
            f'<div class="s">{pct((c["aum_cr"] / p["aum_cr"] - 1) * 100)} MoM{avg}</div><a href="{mcr_link(state, k)}" target="_blank" rel="noopener">source</a></div>')


def main_kpi_eq(state):
    k, kp, c, p = _m(state)
    return (f'<div class="k"><div class="t">Equity AUM (open-ended)</div><div class="v">{lcr(c["eq_aum_cr"])}</div>'
            f'<div class="s">Net inflow {sign_cr(c["eqnf"], plus=False)}</div><a href="{mcr_link(state, k)}" target="_blank" rel="noopener">source</a></div>')


def main_kpi_nf(state):
    k, kp, c, p = _m(state)
    return (f'<div class="k"><div class="t">Overall net flow, {short_month(k)}</div><div class="v">{sign_cr(c["nf"], plus=False)}</div>'
            f'<div class="s">Equity {sign_cr(c["eqnf"], plus=False)}, Debt {sign_cr(c["debtnf"], plus=False)}, Hybrid {sign_cr(c["hynf"], plus=False)}, '
            f'Passive {sign_cr(c["pasnf"], plus=False)}</div><a href="{mcr_link(state, k)}" target="_blank" rel="noopener">source</a></div>')


def main_kpi_folio(state):
    k, kp, c, p = _m(state)
    d = c['folios'] - p['folios']
    return (f'<div class="k"><div class="t">Total folios, {month_end_label(k)}</div><div class="v">{c["folios"] / 1e7:.2f} crore</div>'
            f'<div class="s">{d / 1e5:+.2f} lakh MoM</div><a href="{mcr_link(state, k)}" target="_blank" rel="noopener">source</a></div>')


def main_kpi_kotak(state):
    q, qp = state['quarters'][-1], state['quarters'][-2]
    return (f'<div class="k"><div class="t">Kotak MF QAAUM {_qshort(q["q"])}</div><div class="v">{lcr(q["kotak_cr"])}</div>'
            f'<div class="s">Rank #{q["rank"]}, share {q["share"]:.2f}% (QoQ {pct((q["kotak_cr"] / qp["kotak_cr"] - 1) * 100)})</div>'
            '<a href="amc_league.html">details: AMC league</a></div>')


CAT_COLS = ['Large Cap', 'Mid Cap', 'Small Cap', 'Flexi Cap', 'Multi Cap', 'Large & Mid Cap', 'Sectoral/Thematic', 'Value/Contra',
            'Focused', 'ELSS', 'Liquid', 'Overnight', 'Money Market', 'Arbitrage', 'Multi Asset', 'Index Funds', 'Gold ETF',
            'Other ETFs (excl. gold)']


def main_cat_table(state):
    keys = sorted(state['mf'])[-13:]
    head = ''.join(f'<th>{c}</th>' for c in CAT_COLS + ['Equity (total)', 'Debt (total)', 'Hybrid (total)', 'Passive (Index+ETF total)'])
    rows = []
    for k in keys:
        r = state['mf'][k]
        vals = [r['cats'].get(c) for c in CAT_COLS] + [r['eqnf'], r['debtnf'], r['hynf'], r['pasnf']]
        rows.append(f'<tr><td>{short_month(k)}</td>' + ''.join(f'<td>{western(v) if v is not None else "—"}</td>' for v in vals) + '</tr>')
    return f'<table><tr><th>Month</th>{head}</tr>' + ''.join(rows) + '</table>'


def main_h2_amc(state):
    q = state['quarters'][-1]['q'].replace('-', '–')
    return f'4. AMC-wise Quarterly Average AUM ({q})'


def main_q_table(state):
    qs = state['quarters'][-5:]
    rows = ''.join(f'<tr><td>{q["q"]}</td><td>{western(q["industry_cr"])}</td><td>{western(q["kotak_cr"])}</td>'
                   f'<td>{q["share"]:.2f}</td><td>{q["rank"]}</td><td>{q["n"]}</td></tr>' for q in qs)
    return ('<table><tr><th>Quarter</th><th>Industry AAUM</th><th>Kotak AAUM</th><th>Kotak share %</th><th>Rank</th><th># AMCs</th></tr>'
            + rows + '</table>')


def _qshort(q):
    """'Jul-Sep 2026' -> 'Jul-Sep26'"""
    return q[:7] + q[-2:]


def main_amc_table(state):
    q = state['quarters'][-1]['q']; pq = state['quarters'][-2]['q']
    cur, tot = ranked(state['amcs'][q])
    prank, pval = prev_lookup(state['amcs'].get(pq, []))
    rows = []
    for i, a in enumerate(cur[:15]):
        hl = ' class="hl"' if 'kotak' in a['amc'].lower() else ''
        pv = pval.get(a['amc'])
        rows.append(f'<tr{hl}><td>{i + 1}</td><td>{a["amc"]}</td><td>{western(a["excl_cr"])}</td><td>{western(a.get("fof_cr") or 0)}</td>'
                    f'<td>{a["excl_cr"] / tot * 100:.2f}</td><td>{western(pv) if pv else "—"}</td><td>{prank.get(a["amc"], "—")}</td>'
                    f'<td>{(a["excl_cr"] / pv - 1) * 100:.2f}</td></tr>' if pv else
                    f'<tr{hl}><td>{i + 1}</td><td>{a["amc"]}</td><td>{western(a["excl_cr"])}</td><td>{western(a.get("fof_cr") or 0)}</td>'
                    f'<td>{a["excl_cr"] / tot * 100:.2f}</td><td>—</td><td>—</td><td>—</td></tr>')
    return (f'<table><tr><th>Rank</th><th>AMC</th><th>QAAUM {_qshort(q)}</th><th>FoF dom.</th><th>Market share %</th>'
            f'<th>AAUM {_qshort(pq)} (₹ cr)</th><th>Rank {_qshort(pq)}</th><th>QoQ growth %</th></tr>' + ''.join(rows) + '</table>')


MANUAL_D_KEYS = ['sipc', 'sipa', 'sipacc', 'reg', 'disc']


def main_D(state, old_D):
    keys = sorted(state['mf'])[-13:]
    mf = state['mf']
    D = dict(old_D)
    oldm = old_D.get('m', [])
    labels = [short_month(k) for k in keys]
    # SIP arrays are filled by hand: carry each month's old value across, add new months from the SIP table or leave empty
    sip = state.get('sip', {})
    for key in MANUAL_D_KEYS:
        oldv = dict(zip(oldm, old_D.get(key, [])))
        f = {'sipc': 'contribution_cr', 'sipa': 'sip_aum_lcr', 'sipacc': 'accounts_crore'}.get(key)
        D[key] = [(sip.get(k, {}).get(f) if f and sip.get(k, {}).get(f) is not None else oldv.get(l))
                  for l, k in zip(labels, keys)]
    D['m'] = labels
    D['aum'] = [round(mf[k]['aum_cr'] / 1e5, 2) for k in keys]
    D['eq'] = [round(mf[k]['eq_aum_cr'] / 1e5, 2) for k in keys]
    for f in ('nf', 'eqnf', 'debtnf', 'hynf', 'pasnf'):
        D[f] = [round(mf[k][f], 2) for k in keys]
    D['folio'] = [round(mf[k]['folios'] / 1e7, 2) for k in keys]
    last = mf[keys[-1]]['cats']
    D['eqsub'] = CAT_COLS[:10]; D['eqsubv'] = [last[c] for c in CAT_COLS[:10]]
    D['oth'] = CAT_COLS[10:]; D['othv'] = [last[c] for c in CAT_COLS[10:]]
    q = state['quarters'][-1]
    cur, tot = ranked(state['amcs'][q['q']])
    D['amc'] = [a['amc'].replace(' Mutual Fund', '') for a in cur[:15]]
    D['share'] = [round(a['excl_cr'] / tot * 100, 2) for a in cur[:15]]
    qs = state['quarters'][-5:]
    D['kq'] = [x['q'] for x in qs]; D['ks'] = [x['share'] for x in qs]; D['ka'] = [round(x['kotak_cr'] / 1e5, 2) for x in qs]
    D['curml'] = f'{short_month(keys[-1])[:3]}-{keys[-1][:4]}'
    D['curq'] = q['q'].replace('-', '–')
    return D


def main_note_src(state):
    u = mcr_link(state, sorted(state['mf'])[-1])
    return f'<a href="{u}" target="_blank" rel="noopener">{u}</a>'


MAIN = {'title': main_title, 'note-src': main_note_src, 'kpi-aum': main_kpi_aum, 'kpi-eq': main_kpi_eq, 'kpi-nf': main_kpi_nf, 'kpi-folio': main_kpi_folio,
        'kpi-kotak': main_kpi_kotak, 'cat-table': main_cat_table, 'h2-amc': main_h2_amc, 'q-table': main_q_table,
        'amc-table': main_amc_table}
