"""VIX-panic leg spell statistics and session caps (owner questions 2026-11-27). Research only.
Spells: VIX close >= 30 switches on, a close < 25 switches off (the live latch). Return = QQQ close on the
on-day to QQQ close on the off-day (or on-day + cap sessions). Run from the repo root:
    python3 paper-track/research_notes/take_profit_2026_11/vix_panic_spells.py"""
import csv, math, statistics as S
vix = {}
for r in csv.reader(open('data/vixcls_full.csv')):
    try: vix[r[0]] = float(r[1])
    except (ValueError, IndexError): pass
q = {r['d']: float(r['c']) for r in csv.DictReader(open('data/qqq_long_history.csv'))}
ds = [d for d in sorted(q) if d in vix]
on = False; sp = []
for i, d in enumerate(ds):
    if not on and vix[d] >= 30: on, s = True, i
    elif on and vix[d] < 25: on = False; sp.append((s, i))
if on: sp.append((s, len(ds) - 1))
R = []
for s, e in sp:
    r = q[ds[e]] / q[ds[s]] - 1; R.append(r)
    print(ds[s], ds[e], e - s, f'{r:+.1%}')
print(f'spells {len(R)}  median {S.median(R):+.1%}  mean {S.mean(R):+.1%}  wins {sum(r > 0 for r in R)}  '
      f'median sessions {S.median([e - s for s, e in sp])}')
def run(cap, since='1999'):
    t = n = w = 0
    for s, e in sp:
        if ds[s] < since: continue
        e2 = min(e, s + cap) if cap else e
        x = math.log(q[ds[e2]] / q[ds[s]]); t += x; n += 1; w += x > 0
    return math.exp(t) - 1, w, n
for since in ('1999', '2015-11'):
    print('since', since)
    for cap in (None, 5, 10, 15, 20, 30, 40, 60, 90, 120):
        tot, w, n = run(cap, since)
        print(f'  cap {cap or "none":>4}: compounded spell returns {tot:+.1%}  wins {w}/{n}')
