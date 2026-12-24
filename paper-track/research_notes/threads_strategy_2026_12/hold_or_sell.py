"""Real SPXW trades, 5 sessions: buy ~5 pts OTM (both sides separately) at several times; sell at the 15:58 open less $0.05, or hold to settlement."""
from real_options import *
import collections
R = collections.defaultdict(list)
for t in ('15:31', '15:36', '15:41', '15:46', '15:51'):
    for d in O:
        s = SPX[d][t]
        for cp, sg in (('C', 1), ('P', -1)):
            k = round((s + sg * 5) / 5) * 5; b = O[d].get((cp, k))
            if not b or t not in b: continue
            a = b[t][0] + HALF + FEE; x = b.get('15:58') or b[max(b)]; R['buy'].append(a); R['hold'].append(pay(d, cp, k)); R['sell 15:58'].append(max(x[0] - HALF - FEE, 0))
            for m in (2, 3): # take profit: first later minute whose HIGH reaches m x cost, filled at that price, else hold
                hit = next((1 for u in sorted(b) if u > t and b[u][1] >= m * a + HALF), 0); R[f'sell at {m}x else hold'].append(m * a - FEE if hit else pay(d, cp, k))
print('n', len(R['buy'])); [print(f'{k:22} back per $1 {sum(v) / sum(R["buy"]):.2f}') for k, v in R.items() if k != 'buy']
