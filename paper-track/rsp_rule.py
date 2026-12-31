"""rsp_rule.py -- half risk in D while RSP (equal-weight S&P 500) reads a weaker six-state than SPY.

Owner 2026-12-31 "Put these two to live" (setup RD, research_notes/rsp_states_2026_12 and macro_first_2026_12): on an
effective-D day with the D gate off, the core, TQQQ, QLD and QQQ legs are halved and the rest goes to BOXX when RSP's
state (50/200 with the plain 20/100 lift, the same classifier as QQQ) ranks below SPY's (A, D, B/C, E, F). Nine cases
on 2015-26: an owner decision, not a proven gain.

History: data/spy_long_history.csv and data/rsp_long_history.csv (Yahoo closes, appended daily by refresh_data.py).
The official prior close carried by each quote fills the last session if a file lacks it; a wider hole raises, and the
trade run then stops on a guard (only on a D day, when the answer is needed).
"""
import csv
import os

import state as S

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
FILES = {'SPY': 'spy_long_history.csv', 'RSP': 'rsp_long_history.csv'}


def load(sym):
    return {r['d']: float(r['c']) for r in csv.DictReader(open(os.path.join(DATA, FILES[sym]))) if r.get('c')}


def state_of(px, as_of):
    ds = sorted(d for d in px if d <= as_of)
    if not ds or ds[-1] != as_of or len(ds) < 260:
        raise ValueError(f'no usable close for {as_of}')
    s = S.compute_states(ds, px)[-1]
    return S.effective_state(s, S.compute_fast_states(ds, px)[as_of])


def weaker(as_of, now, sessions, hist=None):
    """(RSP ranks below SPY, 'SPY x / RSP y'). now: {sym: {'last', 'close', 'close_date', 'date'}} from the run's quotes;
    sessions: recent QQQ session dates, to prove that no session is missing."""
    st = {}
    for s in FILES:
        px = dict((hist or {}).get(s) or load(s))
        q = (now or {}).get(s) or {}
        if q.get('close') and q.get('close_date') and q['close_date'] not in px:
            px[q['close_date']] = float(q['close'])
        if q.get('date') == as_of:
            if not q.get('last'):
                raise ValueError(f'no {s} price for {as_of}')
            px[as_of] = float(q['last'])
        miss = [d for d in sessions if d <= as_of and d not in px]
        if miss:
            raise ValueError(f'{s} has no close for {miss[0]}' + (f' and {len(miss) - 1} more' if len(miss) > 1 else ''))
        st[s] = state_of(px, as_of)
    return S.STATE_RANK[st['RSP']] > S.STATE_RANK[st['SPY']], f"SPY {st['SPY']} / RSP {st['RSP']}"
