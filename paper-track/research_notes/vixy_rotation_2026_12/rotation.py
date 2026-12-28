import contextlib, csv, datetime as dt, io, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'vixy_exit_2026_12'))
with contextlib.redirect_stdout(io.StringIO()):
    import run as U
X, P = U.X, U.PX; U.S.vixm_series = U.ORIG; sh = lambda r: X.st(r)['sh']
M = {r['d']: float(r['close']) for r in csv.DictReader(open(os.path.join(HERE, 'vixm_yahoo_full.csv')))}
B = {t: X.book(t) for t in ('real', 'proxy')}; D = lambda s: dt.date.fromisoformat(s)
def spells(w, ds):
    o, i = [], 0
    while i < len(ds):
        if w[i] > 1e-9:
            j = i
            while j + 1 < len(ds) and w[j + 1] > 1e-9: j += 1
            o.append((i, j, min(j + 1, len(ds) - 1))); i = j
        i += 1
    return o
def rot(share, always=False):
    out, log = {}, {}
    for t, b in B.items():
        ds = [str(d) for d in b['ds']]; W = b['W'].copy(); vi, ci = b['names'].index('vixy'), b['names'].index('cash'); m = np.zeros(len(ds)); loss = {'VIXY': None, 'VIXM': None}; lg = []
        r = np.array([0.] + [M[z] / M[a] - 1 if a in M and z in M else 0. for a, z in zip(ds, ds[1:])])
        for i, j, e in spells(b['W'][:, vi], ds):
            blk = {k: v and (D(ds[i]) - D(v)).days <= 30 for k, v in loss.items()}
            tk = 'VIXM' if always or (blk['VIXY'] and not blk['VIXM']) or (blk['VIXY'] and blk['VIXM'] and loss['VIXM'] < loss['VIXY']) else 'VIXY'
            px = M if tk == 'VIXM' else P; g = px[ds[e]] / px[ds[i]] - 1 if e > j else None
            if tk == 'VIXM':
                q = slice(i, j + 1); tot = W[q, vi] + W[q, ci]; m[q] = np.minimum(W[q, vi] / .35 * share, tot); W[q, ci] = tot - m[q]; W[q, vi] = 0
            lg.append((ds[i], ds[e], tk, g, bool(blk['VIXY']), P[ds[e]] / P[ds[i]] - 1, b['W'][i, vi]))
            if g is not None and g < 0: loss[tk] = ds[e]
        out[t] = dict(b, W=np.concatenate([W, m[:, None]], 1), L=np.concatenate([b['L'], r[:, None]], 1), names=b['names'] + ['vixm'], key=b['key'] + (m > 0).astype(np.int64) * 7 * 10 ** 11); log[t] = lg
    return out, log
if __name__ == '__main__':
    L = {w: X.run(B[X.WIN[w][0]], w)[0] for w in X.WIN}; lag = X.run(B['real'], 'real', lag=1)[0]; print('live', X.f(L['real']))
    for s, a in ((.75, False), (.60, False), (.50, False), (.75, True)):
        b, log = rot(s, a); r = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}
        print(f"{'VIXM always' if a else 'rotate to VIXM'} at {s:.0%}: {X.f(r['real'])} | " + ' '.join(f"{w} {sh(r[w]) - sh(L[w]):+.3f}" for w in ('15-20', '21-26', '11-15')) + f" | lag1 {sh(X.run(b['real'], 'real', lag=1)[0]) - sh(lag):+.3f}")
        if s == .75 and not a: G = log['real']
    print('spells opened in VIXM (75%):'); [print(f"  {a} {z} VIXM {g*100 if g is not None else 0:+.1f}% x 0.75  vs VIXY {v*100:+.1f}% x 0.35") for a, z, tk, g, _, v, _ in G if tk == 'VIXM']
    # washes under live: a VIXY loss sale followed by a VIXY re-buy inside 30 days
    ds = [str(d) for d in B['real']['ds']]; w = B['real']['W'][:, B['real']['names'].index('vixy')]; sp = [s for s in spells(w, ds) if ds[s[0]] >= '2015-11-02']; n = c = 0; tot = []
    for a, b2 in zip(sp, sp[1:] + [None]):
        g = P[ds[a[2]]] / P[ds[a[0]]] - 1
        if g < 0 and a[2] > a[1]:
            n += 1
            if b2 and (D(ds[b2[0]]) - D(ds[a[2]])).days <= 30:
                x = -g * np.mean(w[a[0]:a[1] + 1]) * 100; tot.append(x); yr = ds[a[2]][:4] != ds[b2[2]][:4]; c += yr
                print(f'  washed: sold {ds[a[2]]} {g*100:+.1f}% (about {x:.2f}% of the account), re-bought {ds[b2[0]]}, released {ds[b2[2]]}' + ('  CROSSES YEAR END' if yr else ''))
    print(f'live VIXY loss sales {n}, washed {len(tot)}, crossing a year end {c}, average size {np.mean(tot):.2f}% of the account')
