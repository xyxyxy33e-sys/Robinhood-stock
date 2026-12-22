"""Shared engine for this review. Overrides are in memory only; nothing here writes to data/ or edits live code.

Two baselines:
  pub  = the published harness as is (combined.py): QQQ as the proxy core, no VIXY before 2015-09 on the proxy
         (vixy_source='old'), SPY TR on real from the scratch Yahoo file.
  fix  = the live book: SPY total-return core on BOTH panels, VIXY spliced (Yahoo 2011-> + vixy_daily + live_closes),
         SQQQ spliced (Yahoo adjclose + live_closes). Raises if any of those stops before the panel end.
Every number is cut at D1 so the daily data refresh does not move it."""
import contextlib, csv, io, os, sys, warnings
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); RN = os.path.dirname(HERE); PT = os.path.dirname(RN)
DATA = os.path.join(os.path.dirname(PT), 'data'); sys.path.insert(0, PT)
warnings.simplefilter('ignore')
with contextlib.redirect_stdout(io.StringIO()):
    import dashboard_years  # noqa: F401  (its VIX/VIX3M fill for sessions FRED has not posted)
import harness_live as HL
H, MC, S = HL.H, HL.MC, HL.S
D1 = '2026-12-18'
WIN = {'real 15-26': ('real', '2015-11-02', D1), 'proxy 10-26': ('proxy', '2010-02-16', D1), 'proxy 01-10': ('proxy', '2001-01-02', '2010-02-11'),
       'proxy 10-15': ('proxy', '2010-02-16', '2015-10-30')}
W3 = ['real 15-26', 'proxy 10-26', 'proxy 01-10']

def rd(path, k='d', v='c'):
    return {r[k]: float(r[v]) for r in csv.DictReader(open(path)) if r.get(v) not in (None, '', '.')}
LC = {s: {r['date']: float(r[s]) for r in H.LC if r.get(s)} for s in ('VIXY', 'SQQQ', 'SPY')}
def chain(first, *rest):
    """Daily returns by date; each later source is used only after the earlier one ends (linked on a shared date)."""
    px = dict(first)
    for nx in rest:
        last = max(px); base = nx.get(last)
        for d in sorted(nx):
            if d > last:
                if base is None: raise ValueError(f'no overlap at {last}')
                px[d] = px[last] * nx[d] / base
    return px
def rets(px, ds):
    if max(px) < min(D1, ds[-1]): raise ValueError(f'series ends {max(px)}')
    out = np.zeros(len(ds)); last = None
    for i, d in enumerate(ds):
        v = px.get(d)
        if v is not None:
            if last is not None: out[i] = v / last - 1
            last = v
    return out
# VIXY: 'full' to its end, then live_closes
VIXY = chain(rd(HL.VIXY_FULL, v='close_split_adj'), LC['VIXY'])
SPYTR = chain(rd(os.path.join(DATA, 'spy_yahoo_tr.csv'), v='adj'), MC._load('spy_long_history.csv'))
_sq = rd(os.path.join(RN, 'sqqq_vix_2026_11', 'sqqq_yahoo_full.csv'), v='adjclose')
SQGAP = [d for d in H.RD if max(_sq) < d < min(LC['SQQQ'])]           # no SQQQ close anywhere in the repo on these dates
SQF = dict(_sq)
_q = {d: x for d, x in zip(H.RD, H.pr['qqq'])}
for d in H.RD:                                                       # missing sessions: -3 x QQQ (never held there)
    if d > max(_sq):
        pd_ = max(x for x in SQF if x < d)
        SQF[d] = SQF[pd_] * (LC['SQQQ'][d] / LC['SQQQ'][pd_] if d in LC['SQQQ'] and pd_ in LC['SQQQ'] else 1 - 3 * _q[d])
VFIRST = min(VIXY)
def _vix_fix(ds, source): return rets(VIXY, ds), VFIRST
_vix_pub = HL._vixy_rets
CORE_PUB = {'real': H.pr['core'].copy(), 'proxy': H.p['core'].copy()}
def spy_core(track):
    ds = (H.pr if track == 'real' else H.p)['dates']; x = rets(SPYTR, ds)
    s = (H.pr if track == 'real' else H.p)['spy']; first = min(SPYTR)
    return np.where(np.array([d <= first for d in ds]), s, x)
CORE_FIX = {t: spy_core(t) for t in ('real', 'proxy')}
def sq_leg(track):
    pn = H.pr if track == 'real' else H.p; ds = pn['dates']; x = rets(SQF, ds)
    syn = -3 * pn['qqq_tr'] + 4 * pn['cash'] - 0.0095 / 252
    return np.where(np.array([d < '2010-02-12' for d in ds]), syn, x)
SQL = {t: sq_leg(t) for t in ('real', 'proxy')}
CUR0 = dict(H.CUR)

@contextlib.contextmanager
def patched(cur=None, st=None, core=None, vixy=True):
    """cur: H.CUR overrides; st: state.py constant overrides; core: dict track->returns."""
    old = {k: getattr(S, k) for k in (st or {})}; pub = HL._vixy_rets
    try:
        H.CUR.update(cur or {})
        for k, v in (st or {}).items(): setattr(S, k, v)
        HL._VXA.clear(); HL._vixy_rets = _vix_fix if vixy else _vix_pub
        if core is not None: H.pr['core'], H.p['core'] = core['real'], core['proxy']
        yield
    finally:
        H.CUR.clear(); H.CUR.update(CUR0)
        for k, v in old.items(): setattr(S, k, v)
        HL._VXA.clear(); HL._vixy_rets = pub
        H.pr['core'], H.p['core'] = CORE_PUB['real'], CORE_PUB['proxy']

def book(track, cur=None, st=None, sq=0.25, core=CORE_FIX, vixy=True, rows=None, sqpub=False, hook=None, **kw):
    """Full target path incl. SQQQ. rows: {letter: 5-tuple} replaces base rows. hook(b) may edit b before the SQQQ leg."""
    cur = dict(cur or {})
    if rows: cur['rows'] = dict(CUR0['rows'], **rows)
    with patched(cur, st, core, vixy):
        b = HL.build(track, vixy_source='old', **kw); sg = HL.signals(False)[1 if track == 'real' else 0]
    if hook: hook(b, sg)
    gb = sg['gate_b'][0] & (b['eff'] == 3); n = b['names']; ci = n.index('cash')
    longs = b['W'][:, [i for i, x in enumerate(n) if x in ('core', 'tqqq', 'qld', 'xlu', 'qqq')]].sum(1) > 1e-9
    t = gb & ~longs & (sq > 0); W = b['W'].copy(); x = np.where(t, np.minimum(sq, np.maximum(W[:, ci], 0)), 0.0); W[:, ci] -= x
    b['W'] = np.concatenate([W, x[:, None]], 1); b['L'] = np.concatenate([b['L'], SQL[track][:, None]], 1)
    b['key'] = b['key'] + t.astype(np.int64) * 10 ** 9; b['names'] = n + ['sqqq']; b['sq'] = t
    return b
def run(b, win, lag=0, cost=None, band=None):
    tr, d0, d1 = WIN[win]; ds = b['ds']; W, key = b['W'], b['key']
    if lag:
        W = np.concatenate([np.repeat(W[:1], lag, 0), W[:-lag]], 0); key = np.concatenate([np.repeat(key[:1], lag), key[:-lag]])
    s0 = next(i for i, d in enumerate(ds) if d >= d0); e = max(i for i, d in enumerate(ds) if d <= d1); old = MC.COST
    if cost is not None: MC.COST = cost
    try: r, tn = MC.run_strategy(W[None, :e + 1], key[None, :e + 1], b['L'][None, :e + 1], s0, band=band or S.REBALANCE_DRIFT_BAND)
    finally: MC.COST = old
    return r[0], tn[0] / ((e - s0) / 252)
def dates(b, win):
    tr, d0, d1 = WIN[win]; ds = b['ds']; s0 = next(i for i, d in enumerate(ds) if d >= d0); return ds[s0 + 1:max(i for i, d in enumerate(ds) if d <= d1) + 1]
st = HL.stats
def f(r): s = st(r); return f"{s['c']*100:5.1f}/{s['sh']:.3f}/{s['m']*100:5.1f}"
def boot(r, r0, B=2000, L=60, seed=1):
    """Stationary-block paired bootstrap: (90% CI of dSharpe, share of draws <= 0)."""
    rng = np.random.default_rng(seed); n = len(r); out = np.empty(B)
    k = int(np.ceil(n / L)); 
    for j in range(B):
        i = (rng.integers(0, n, k)[:, None] + np.arange(L)).ravel()[:n] % n
        a, c = r[i], r0[i]; out[j] = (a.mean() / a.std() - c.mean() / c.std()) * 252 ** .5
    return np.percentile(out, 5), np.percentile(out, 95), np.mean(out <= 0)

_SIG0 = HL.signals(False)
@contextlib.contextmanager
def new_signals(buf=0.01, macro=(50, 200), fast=(20, 100), edit=None):
    """Recompute every signal with another hysteresis buffer / windows (in memory)."""
    oc = MC._classify
    def c(px, a, b_, bf=0.01): return oc(px, *(macro if (a, b_) == (50, 200) else fast), buf)
    MC._classify = c
    try:
        sg = MC.signals((100 * np.cumprod(1 + H.p['qqq']))[None], (100 * np.cumprod(1 + H.p['ew']))[None])
        if edit: edit(sg)
        HL._SG[(False, True)] = (sg, H.slice_sig(sg, H.OFF)); yield
    finally: MC._classify = oc; HL._SG[(False, True)] = _SIG0
def pair(ctx=None, **kw):
    if ctx is None: return {t: book(t, **kw) for t in ('real', 'proxy')}
    with ctx: return {t: book(t, **kw) for t in ('real', 'proxy')}
def res(b, **k): return {w: run(b[WIN[w][0]], w, **k)[0] for w in WIN}
