"""Where the 200-day-gap half of the D gate earns: per spell (days the gate is on ONLY because of the gap), live minus without it."""
from lib import *
for w in ('real 15-26', 'proxy 10-15', 'proxy 01-10'):
    t = WIN[w][0]; a = book(t); c = book(t, cur=dict(d_gate_mode='breadth')); ra, rc = run(a, w)[0], run(c, w)[0]; ds = dates(a, w); i0 = a['ds'].index(ds[0])
    on = (np.abs(a['W'] - c['W']).sum(1) > 1e-9)[i0 - 1:i0 - 1 + len(ds)]; d = np.log1p(ra) - np.log1p(rc); sp = []; i = 0
    while i < len(on):
        if on[i]:
            k = i
            while k + 1 < len(on) and on[k + 1]: k += 1
            sp.append((d[i:k + 2].sum() * 100, ds[i])); i = k + 1
        else: i += 1
    v = np.array([x for x, _ in sp]); top = sorted(sp, reverse=True)[:3]
    print(f"{w}: {len(v)} spells, {on.sum()} days, total {v.sum():+.1f} log-pp, won {np.mean(v > 0):.0%}, t {v.mean()/v.std(ddof=1)*len(v)**.5:+.2f}; top three {[(y, round(x, 1)) for x, y in top]}; without them {v.sum()-sum(x for x, _ in top):+.1f}")
