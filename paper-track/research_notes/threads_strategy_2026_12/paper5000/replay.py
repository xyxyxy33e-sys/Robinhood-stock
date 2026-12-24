"""Replay rules v2 on the five real sessions (1-minute SPX, real SPXW trades, next-minute open + $0.05). A plumbing check, not evidence."""
import csv, os, sys
import paper as P
B = os.path.join(P.H, '..'); O, X, SP, PC = {}, {}, {}, {}; V = {}
for r in csv.DictReader(open(f'{B}/spx_1530.csv')): V[r['date']] = float(r['vix1d_1530'] or 0); X[r['date']], PC[r['date']] = float(r['close']), float(r['prev_close'])
m = lambda t: int(t[:2]) * 60 + int(t[3:])
for r in csv.DictReader(open(f'{B}/spxw_1m_options.csv')):
    if r['time'] == 'cum1525': continue
    O.setdefault(r['date'], {}).setdefault((r['cp'], int(r['strike'])), {})[m(r['time'])] = tuple(float(r[k]) for k in ('open', 'high', 'low', 'close', 'volume'))
    if r['spx_open']: SP.setdefault(r['date'], {})[m(r['time'])] = float(r['spx_open'])
tot = 0
for d in O:
    path = []; why = ''
    for t in range(930, 950):
        path.append(SP[d][t]); cp, why = P.signal(path, PC[d])
        if cp: break
    if not cp: print(d, 'no trade |', why)
    else:
        for o in (0, 1, 2):
            k = P.strike(path[-1], cp, o); b = O[d][(cp, k)]; f = b[t + 1][0] + .05
            if f * 100 <= 250: break
        else: print(d, 'too dear'); continue
        fv = P.fair(path[-1], k, cp, V[d], 960 - t)
        if f > P.DEAR * fv: print(d, P.hm(t), f'SKIP {k}{cp}: {f:.2f} vs fair {fv:.2f}'); print('    comparisons', P.compare(O[d], SP[d], X[d], 960, PC[d])); continue
        g = P.exits(b, t + 1, f, cp, k, X[d], 960); c = f * 100 + P.FEE; tot += g[0] - c
        print(d, P.hm(t), f'SPX {path[-1]:.2f} {k}{cp} at {f:.2f} | rule ${g[0] - c:+.0f} | held ${g[1] - c:+.0f} | sold 15:57 ${g[2] - c:+.0f} |', why)
    print('    comparisons [cost, proceeds]', P.compare(O[d], SP[d], X[d], 960, PC[d]))
print('total rule', round(tot))
