"""Baselines: published harness vs the live book, one correction at a time; stale-input and window facts."""
from lib import *
import json
print('data cut', D1, '| SQQQ sessions with no close in the repo:', SQGAP[0], '..', SQGAP[-1], len(SQGAP))
yahoo = '/tmp/claude-0/s/076869904063/scratchpad/core/dl/SPY.json'
A = {'published method: QQQ proxy core, VIXY from 2015-09': dict(core={'real': CORE_FIX['real'], 'proxy': CORE_PUB['proxy']}, vixy=False),
     '+ VIXY from 2011 on the proxy': dict(core={'real': CORE_FIX['real'], 'proxy': CORE_PUB['proxy']}),
     '+ SPY core on the proxy = CORRECTED BASELINE': {},
     'corrected, VIXY entry 18': dict(st={'VIXM_ENTRY_VIX': 17.999999}),
     'dashboard version: SPMO core, no SQQQ': dict(core=CORE_PUB, vixy=False, sq=0.0)}
for n, kw in A.items():
    b = {t: book(t, **kw) for t in ('real', 'proxy')}; print(f'{n:54}', ' | '.join(f(run(b[WIN[w][0]], w)[0]) for w in WIN), '| tr/yr', *(f"{run(b[WIN[w][0]], w)[1]:.0f}" for w in W3))
b = {t: book(t) for t in ('real', 'proxy')}
for n, k in (('lag 1', dict(lag=1)), ('10bp', dict(cost=.001)), ('20bp', dict(cost=.002)), ('lag 1 + 10bp', dict(lag=1, cost=.001))):
    print(f'{n:54}', ' | '.join(f(run(b[WIN[w][0]], w, **k)[0]) for w in WIN))
print('ex-cash Sharpe', [round(st(run(b[WIN[w][0]], w)[0], HL.cash_for(dates(b[WIN[w][0]], w), WIN[w][0] == 'real'))['ex'], 3) for w in WIN])
# exposure to SQQQ before/after QQEW exists (2006-05): survivor-basket breadth before
bp = b['proxy']; ds = np.array(bp['ds']); t = bp['sq']
print('SQQQ days on the proxy 2001-10:', int(t[(ds >= '2001-01-02') & (ds <= '2010-02-11')].sum()), 'of which on the survivor-only basket (before 2006-05-02 + 312 sessions warm-up):', int(t[(ds >= '2001-01-02') & (ds < '2007-08-01')].sum()))
r1 = run(bp, 'proxy 01-10')[0]; r0 = run(book('proxy', sq=0.0), 'proxy 01-10')[0]; dd = np.array(dates(bp, 'proxy 01-10')); m = dd < '2007-08-01'
print('  SQQQ contribution sum pp: before 2007-08', round((r1 - r0)[m].sum() * 100, 2), ' after', round((r1 - r0)[~m].sum() * 100, 2))
