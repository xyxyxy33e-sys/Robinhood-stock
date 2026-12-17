"""Public taxable strategy candidate (2026-11-19). PRE-REGISTERED:
P = 50% TREND sleeve + 50% ROTATION sleeve, no ticker shared with the Robinhood strategy (SPY TQQQ QLD QQQ VIXY BOXX XLU)
or the IRA (SPMO).
 TREND: SSO (2x S&P) while SPY adj close is above its 200-day average (BAND: 2.5% hysteresis since 2026-12-09, owner; 2% from 2026-11-20; 1% before), else IEF. Checked daily.
   FALLBACK FILTER (owner 2026-11-19): IEF only if its 6-month return at the last month-end beats T-bills, else cash.
   Set FB_FILTER = False for the original always-IEF rule.
   VIX-PANIC LEG (owner 2026-11-20): while the trend is off and the VIX latch is on (close >= 30 on, < 25 off),
   PANIC_SHARE (50% since 2026-11-24, 25% before) of the trend half is 1x S&P, held as SSO at half weight; the fallback keeps the rest.
   Set PANIC_SHARE = 0 to switch it off.
   SSO VOLATILITY TARGET (owner 2026-11-20): while the trend is on, the SSO weight is scaled by
   min(1, 30% / (2 x S&P vol)), rounded to the nearest quarter, never below a quarter; S&P vol is the larger of the
   10- and 30-session annualized volatility. The rest of the trend half is cash. A change of step trades.
   Step buffer 0.025 (owner 2026-11-20): a step holds until the reading is that far past its boundary.
 ROTATION: top 2 of DVY EFA EEM TLT GLD DBC (VNQ dropped 2026-12-08; DVY in VTI's place 2026-12-17, owner) by 6-month total return, 25% each, each must beat T-bills else that
   slot in T-bills. Last session of each month.
 Sleeves are reset to 50/50 only when a signal trades (no calendar rebalance). 5bp/side.
After-tax: average-cost lots per ticker; a sale realizes gain pro rata; short-term (38.8%) unless the position was
opened more than 365 days earlier (18.8%); T-bill interest ordinary; tax paid at each year end; losses carried."""
import sys, os, json, time, urllib.request, datetime as dt, warnings; warnings.filterwarnings('ignore')
import numpy as np
# Self-contained since 2026-11-20: prices from Yahoo (adjusted closes), cached for a day in PUB_CACHE; cash is the
# 13-week T-bill yield (^IRX) / 252. The earlier version read a private price harness that no longer exists; on
# this data every return figure is about 0.2-0.3 points a year lower than the earlier runs (SPY 10.3% against 10.5%).
CACHE = os.environ.get('PUB_CACHE', os.path.join(os.path.expanduser('~'), '.cache', 'public_strategy'))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36"}
def _dl(s):
    os.makedirs(CACHE, exist_ok=True); f = os.path.join(CACHE, s.replace('^', '_') + '.json')
    if not os.path.exists(f) or time.time() - os.path.getmtime(f) > 86400:
        u = f"https://query2.finance.yahoo.com/v8/finance/chart/{s.replace('^', '%5E')}?period1=0&period2={int(time.time())}&interval=1d&events=div"
        open(f, 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read())
    return json.load(open(f))['chart']['result'][0]
def yh(s):
    d = _dl(s)
    return {dt.datetime.utcfromtimestamp(t).date().isoformat(): v for t, v in zip(d['timestamp'], d['indicators']['adjclose'][0]['adjclose']) if v}
def _raw(s):
    d = _dl(s)
    return {dt.datetime.utcfromtimestamp(t).date().isoformat(): v for t, v in zip(d['timestamp'], d['indicators']['quote'][0]['close']) if v}
END = os.environ.get('PUB_END', '9999')
ROT = ['DVY', 'EFA', 'EEM', 'TLT', 'GLD', 'DBC']; SY = ROT + ['SPY', 'SSO', 'IEF', 'VNQ', 'VTI']  # VNQ left the rotation 2026-12-08, VTI 2026-12-17 (owner, DVY in its place); their prices stay loaded for the research scripts
px = {s: yh(s) for s in SY}; _irx = _raw('^IRX')
dates = [d for d in sorted(px['SPY']) if '2006-06-22' <= d <= END and all(d in px[s] for s in SY)]; n = len(dates)
_y = 0.0; cashd = {}
for _d0 in sorted(set(dates) | set(_irx)):
    _y = _irx.get(_d0, _y); cashd[_d0] = _y / 100 / 252
X = {s: np.array([px[s][d] for d in dates]) for s in SY}; R = {s: np.r_[0, X[s][1:] / X[s][:-1] - 1] for s in SY}
C = np.array([cashd[d] for d in dates]); me = [i for i in range(n - 1) if dates[i][:7] != dates[i + 1][:7]]; mes = set(me)
c = np.cumsum(np.insert(X['SPY'], 0, 0)); sma = np.full(n, np.nan); sma[199:] = (c[200:] - c[:-200]) / 200
FB_FILTER = True; PANIC_SHARE = 0.50
BAND = 0.025
VT_BUFFER = 0.025  # owner 2026-11-20: a step of the vol target holds until the reading is this far past its boundary
VOL_TARGET = 0.30   # owner 2026-11-20; None switches the SSO volatility target off
import csv as _csv
_vx = {}
for _r in list(_csv.reader(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'vixcls_full.csv'))))[1:]:
    try: _vx[_r[0]] = float(_r[1])
    except ValueError: pass
for _dd, _v in _raw('^VIX').items(): _vx.setdefault(_dd, _v)
PANIC = np.zeros(n, bool); _p = False
for _i, _dd in enumerate(dates):
    _v = _vx.get(_dd)
    if _v is not None: _p = (_v >= 25.0) if _p else (_v >= 30.0)
    PANIC[_i] = _p
_lr = np.log(1 + R['SPY']); _vol = np.full(n, np.nan)
for _i in range(31, n): _vol[_i] = max(_lr[_i-9:_i+1].std(ddof=1), _lr[_i-29:_i+1].std(ddof=1)) * 252 ** .5
def _vsq(T):
    if not T: return np.ones(n)
    out = np.ones(n); cur = 1.0
    for i in range(n):
        v = _vol[i]
        if not np.isnan(v) and v > 0:
            raw = T / (2 * v); tgt = max(0.25, round(min(1.0, raw) * 4) / 4)
            if tgt < cur and raw < cur - 0.125 - VT_BUFFER: cur = tgt
            elif tgt > cur and raw > tgt - 0.125 + VT_BUFFER: cur = tgt
        out[i] = cur
    return out
VSQ = _vsq(VOL_TARGET)
def run(start, mode='P', tax=False):
    iefok = True; pan = False; vsp = 1.0
    s0 = next(i for i, d in enumerate(dates) if d >= start)
    w = {}; on = None; rot = {}; V = 1.0; out = []; basis = {}; opened = {}; gst = glt = ordi = 0.0; cf = 0.0; yr = dates[s0][:4]
    for i in range(s0, n):
        if i > s0:
            r = sum(w[s] * R[s][i] for s in w) + (1 - sum(w.values())) * C[i]
            ordi += V * (1 - sum(w.values())) * C[i]
            V0 = V; V *= 1 + r; w = {s: w[s] * (1 + R[s][i]) / (1 + r) for s in w}
            if tax and dates[i][:4] != yr:
                nst = gst + cf; t = max(nst, 0) * 0.388 + max(glt + min(nst, 0), 0) * 0.188 + max(ordi, 0) * 0.388
                cf = min(nst + glt, 0) if nst + glt < 0 else 0.0
                for s in list(basis): basis[s] *= (1 - t / V) if V > 0 else 1
                V -= t; gst = glt = ordi = 0.0; yr = dates[i][:4]
            out.append(V)
        trade = False
        if not np.isnan(sma[i]):
            g = X['SPY'][i] / sma[i] - 1; new = (g > BAND) if on is None else ((g > -BAND) if on else (g > BAND))
            if new != on: on = new; trade = True
        if i in mes and me.index(i) >= 6:
            j = me[me.index(i) - 6]; cr = np.prod(1 + C[j + 1:i + 1]) - 1; nr = {}
            for m, s in sorted(((X[s][i] / X[s][j] - 1, s) for s in ROT), reverse=True)[:2]:
                if m > cr: nr[s] = 0.5
            if nr != rot: rot = nr; trade = True
            ok = (X['IEF'][i] / X['IEF'][j] - 1 > cr) or not FB_FILTER
            if ok != iefok:
                iefok = ok
                if on is not None and not on: trade = True
        vs = VSQ[i] if on else 1.0
        if vs != vsp: vsp = vs; trade = True
        pn = bool(PANIC[i]) and on is not None and not on and PANIC_SHARE > 0
        if pn != pan: pan = pn; trade = True
        if trade or i == s0:
            t = {}
            if mode in ('P', 'T') and on is not None and (on or iefok): t['SSO' if on else 'IEF'] = 0.5 if mode == 'P' else 1.0
            if mode in ('P', 'R'):
                for s, x in rot.items(): t[s] = t.get(s, 0) + x * (0.5 if mode == 'P' else 1.0)
            if pan and mode in ('P', 'T'):
                fb = 0.5 if mode == 'P' else 1.0
                if 'IEF' in t: t['IEF'] *= 1 - PANIC_SHARE
                t['SSO'] = t.get('SSO', 0) + fb * PANIC_SHARE * 0.5
            if on and mode in ('P', 'T') and 'SSO' in t: t['SSO'] *= vsp
            for s in set(w) | set(t):
                a, b = w.get(s, 0) * V, t.get(s, 0) * V
                if b < a - 1e-12:      # sell
                    frac = (a - b) / a; gain = (a - basis.get(s, a)) * frac
                    if (np.datetime64(dates[i]) - np.datetime64(opened.get(s, dates[i]))).astype(int) > 365: glt += gain
                    else: gst += gain
                    basis[s] = basis.get(s, a) * (1 - frac)
                elif b > a + 1e-12:
                    if a <= 1e-12: opened[s] = dates[i]
                    basis[s] = basis.get(s, 0) + (b - a)
                V -= 0.0005 * abs(b - a)
            w = {s: v for s, v in t.items() if v > 0}
    if tax:
        un = sum(w[s] * V - basis.get(s, 0) for s in w); V -= max(un + min(gst + cf, 0), 0) * 0.188 + max(gst + cf, 0) * 0.388; out[-1] = V
    nav = np.array(out); r = np.r_[nav[0] - 1, nav[1:] / nav[:-1] - 1]
    return r, dates[s0 + 1:]
def st(r, ds):
    nav = np.cumprod(1 + r); dd = (nav / np.maximum.accumulate(nav) - 1).min(); v = r.std(ddof=1) * 252 ** .5
    yr = {}
    for d, x in zip(ds, r): yr.setdefault(d[:4], []).append(x)
    ann = {y: np.prod(1 + np.array(a)) - 1 for y, a in yr.items()}
    return f"{(nav[-1] ** (252 / len(r)) - 1) * 100:5.1f}% {r.mean() * 252 / v:5.2f} {dd * 100:6.1f}% worst yr {min(ann.values()) * 100:6.1f}%", ann
s0 = next(i for i, d in enumerate(dates) if d >= '2007-07-02')
for a, b, lab in (('2007-07-02', '2100', '2007-2026'), ('2007-07-02', '2016', '2007-2015'), ('2016', '2100', '2016-2026')):
    print(f"== {lab} ==")
    for mode, nm in (('P', 'P combined 50/50'), ('T', 'trend sleeve alone'), ('R', 'rotation sleeve alone')):
        r, ds = run('2007-07-02', mode); m = [(a <= d < b) for d in ds]
        print(f"  {nm:24s} {st(r[m], [d for d, k in zip(ds, m) if k])[0]}")
    m = [(a <= d < b) for d in dates[s0 + 1:]]; print(f"  {'SPY buy & hold':24s} {st(R['SPY'][s0 + 1:][m], [d for d, k in zip(dates[s0+1:], m) if k])[0]}")
r, ds = run('2007-07-02', 'P'); rt, _ = run('2007-07-02', 'P', tax=True)
print('after federal tax, combined:', st(rt, ds)[0])
# buy & hold SPY after tax: dividends 1.9% taxed 18.8% yearly, LT at end
nav = np.cumprod(1 + R['SPY'][s0 + 1:] - 0.019 * 0.188 / 252); fin = nav[-1] - (nav[-1] - 1) * 0.188
print(f"after federal tax, SPY buy & hold: {(fin ** (252 / len(nav)) - 1) * 100:.1f}%")
ann = st(r, ds)[1]; sp = st(R['SPY'][s0 + 1:], dates[s0 + 1:])[1]
print('years: ' + '  '.join(f"{y} {ann[y]*100:+.0f}/{sp[y]*100:+.0f}" for y in sorted(ann)))

# dashboard data (month-end NAV, yearly returns, headline stats)
import os
OUT = os.environ.get('PUB_OUT')
if OUT:
    nav = np.cumprod(1 + r); sn = np.cumprod(1 + R['SPY'][s0 + 1:]); dd = lambda x: (x / np.maximum.accumulate(x) - 1).min() * 100
    with open(OUT + '/nav.csv', 'w') as f:
        f.write('date,strategy,spy\n' + f"{dates[s0]},1.0000,1.0000\n")
        for k, d in enumerate(ds):
            if k == len(ds) - 1 or d[:7] != ds[k + 1][:7]: f.write(f"{d},{nav[k]:.4f},{sn[k]:.4f}\n")
    with open(OUT + '/years.csv', 'w') as f:
        f.write('year,strategy_pct,spy_pct\n')
        for y in sorted(ann): f.write(f"{y + (' (part)' if y in (ds[0][:4], ds[-1][:4]) else '')},{ann[y]*100:.1f},{sp[y]*100:.1f}\n")
    sh = lambda x: x.mean() * 252 / (x.std(ddof=1) * 252 ** .5); cg = lambda x: (x[-1] ** (252 / len(x)) - 1) * 100
    with open(OUT + '/stats.csv', 'w') as f:
        f.write('series,cagr_pct,sharpe,max_drawdown_pct,worst_year_pct,cagr_after_tax_pct,growth_of_1\n')
        f.write(f"Public strategy,{cg(nav):.1f},{sh(r):.2f},{dd(nav):.1f},{min(ann.values())*100:.1f},{cg(np.cumprod(1+rt)):.1f},{nav[-1]:.2f}\n")
        f.write(f"SPY buy and hold,{cg(sn):.1f},{sh(R['SPY'][s0+1:]):.2f},{dd(sn):.1f},{min(sp.values())*100:.1f},{(fin ** (252 / len(sn)) - 1) * 100:.1f},{sn[-1]:.2f}\n")
