"""2026-12-01, owner: "study each period and analyze the +/- in different groups". Every SSO holding under the live
trend rule (200-day, 2% band, vol target 30% with 0.025 buffer), Jul 2007 - 19 Nov 2026. Descriptive, no rule tested.
Per holding: length; SSO price change; 'pts' = what the SSO position added to the WHOLE strategy, in points of
strategy value (sum of daily target weight x SSO return, the weight being 50% x the vol-target step); avg size of the
SSO position as a share of the trend half; best gain reached and how much was given back by the exit; deepest fall
inside the hold; sessions the trend had been off before entry; VIX at entry; SPY 63 sessions after the exit.
Groups: win/loss, length, how the entry came about, VIX at entry. Part B repeats the groups on 1960 - Jun 2007."""
import os, sys, json, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, better as B
def episodes(start):
    on = None; st = None; lastoff = None; E = []
    vs = B._vsq(0.30)
    for i in range(B.n):
        if np.isnan(B.sma[i]): continue
        g = B.X['SPY'][i] / B.sma[i] - 1; new = (g > .02) if on is None else ((g > -.02) if on else (g > .02))
        if new != on:
            if new: st = i; offlen = (i - lastoff) if lastoff is not None else None
            else:
                lastoff = i
                if st is not None and B.dates[st] >= start: E.append((st, i, offlen, False))
            on = new
    if on and st is not None and B.dates[st] >= start: E.append((st, B.n - 1, offlen, True))
    out = []
    for st, en, offlen, open_ in E:
        p = B.X['SSO'][st:en + 1] / B.X['SSO'][st]; w = 0.5 * vs[st:en]; pts = float(np.sum(w * B.R['SSO'][st + 1:en + 1])) * 100
        after = B.X['SPY'][min(en + 63, B.n - 1)] / B.X['SPY'][en] - 1 if en + 63 < B.n else None
        out.append(dict(a=B.dates[st], b=B.dates[en] + ('*' if open_ else ''), days=(dt.date.fromisoformat(B.dates[en]) - dt.date.fromisoformat(B.dates[st])).days,
                        sso=p[-1] - 1, pts=pts, size=float(np.mean(vs[st:en])) if en > st else float(vs[st]), peak=p.max() - 1, give=p[-1] / p.max() - 1,
                        dd=float((p / np.maximum.accumulate(p) - 1).min()), off=offlen, vix=B.VIX[st] if hasattr(B, 'VIX') else None, after=after))
    return out
def groups(E, vix=True):
    def row(nm, e):
        if not e: print(f"  {nm:34s}| none"); return
        w = [x for x in e if x['pts'] > 0]
        print(f"  {nm:34s}| {len(e):3d} | wins {len(w):2d} ({len(w) / len(e):4.0%}) | median {np.median([x['days'] for x in e]):5.0f} d | pts total {sum(x['pts'] for x in e):+7.1f} | avg {np.mean([x['pts'] for x in e]):+6.1f} | worst {min(x['pts'] for x in e):+5.1f} | best {max(x['pts'] for x in e):+6.1f}")
    print("  group                             |  n  | wins      | length         | strategy points")
    row('all', E); row('winners', [x for x in E if x['pts'] > 0]); row('losers', [x for x in E if x['pts'] <= 0])
    row('under 90 days', [x for x in E if x['days'] < 90]); row('90 days to 1 year', [x for x in E if 90 <= x['days'] <= 365]); row('over 1 year', [x for x in E if x['days'] > 365])
    k = [x for x in E if x['off'] is not None]
    row('entry after trend off < 21 sessions', [x for x in k if x['off'] < 21]); row('entry after off 21-125 sessions', [x for x in k if 21 <= x['off'] <= 125]); row('entry after off > 125 sessions', [x for x in k if x['off'] > 125])
    if vix:
        row('VIX at entry under 18', [x for x in E if x['vix'] < 18]); row('VIX at entry 18-25', [x for x in E if 18 <= x['vix'] <= 25]); row('VIX at entry over 25', [x for x in E if x['vix'] > 25])
    c = [x for x in E if x['after'] is not None and not x['b'].endswith('*')]
    if c: print(f"  exits: SPY lower 63 sessions later after {sum(x['after'] < 0 for x in c)} of {len(c)}; average SPY move after the exit {np.mean([x['after'] for x in c]):+.1%}; after losing holds {np.mean([x['after'] for x in c if x['pts'] <= 0] or [0]):+.1%}, after winning holds {np.mean([x['after'] for x in c if x['pts'] > 0] or [0]):+.1%}")
vx = B._raw('^VIX'); v = 20.0; B.VIX = np.zeros(B.n)
for i, d in enumerate(B.dates): v = vx.get(d, v); B.VIX[i] = v
E = episodes('2007-07-02')
print("A. Each SSO holding, Jul 2007 - 19 Nov 2026 (* = still held on 19 Nov 2026)")
print("  entry       exit         days | SSO price | strategy pts | avg size | best gain | given back | deepest dip | off before | VIX in | SPY 63 sessions after exit")
for x in E:
    print(f"  {x['a']}  {x['b']:11s} {x['days']:5d} | {x['sso']:+8.0%}  | {x['pts']:+11.1f}  | {x['size']:7.0%}  | {x['peak']:+8.0%}  | {x['give']:+9.0%}  | {x['dd']:+10.0%}  | {('' if x['off'] is None else str(x['off'])):>9s}  | {x['vix']:5.1f}  | " + ('' if x['after'] is None else f"{x['after']:+.0%}"))
print(); groups(E)
d = json.load(open(os.path.join(B.CACHE, 'GSPC_long.json')))['chart']['result'][0]
gs = {(dt.datetime(1970, 1, 1) + dt.timedelta(seconds=t)).date().isoformat(): v for t, v in zip(d['timestamp'], d['indicators']['quote'][0]['close']) if v}
irx = B._raw('^IRX'); dates = [x for x in sorted(gs) if '1958-06-01' <= x <= '2007-06-29']; n = len(dates); y = 3.0; C = np.zeros(n)
for i, x in enumerate(dates): y = irx.get(x, y); C[i] = y / 100 / 252
p = np.array([gs[x] for x in dates]); r1 = np.r_[0, p[1:] / p[:-1] - 1] + 0.03 / 252; r2 = 2 * r1 - C - 0.009 / 252
B.dates, B.n, B.C = dates, n, C; B.X = {'SPY': np.cumprod(1 + r1), 'SSO': np.cumprod(1 + r2)}; B.R = {s: np.r_[0, v[1:] / v[:-1] - 1] for s, v in B.X.items()}
c = np.cumsum(np.insert(B.X['SPY'], 0, 0)); B.sma = np.full(n, np.nan); B.sma[199:] = (c[200:] - c[:-200]) / 200
lr = np.log(1 + B.R['SPY']); B._vol = np.full(n, np.nan)
for i in range(31, n): B._vol[i] = max(lr[i-9:i+1].std(ddof=1), lr[i-29:i+1].std(ddof=1)) * 252 ** .5
del B.VIX
print("\nB. The same groups on 1960 - Jun 2007 (built 2x S&P; points as if the trend half were 50% of a strategy)")
groups(episodes('1960-01-04'), vix=False)
