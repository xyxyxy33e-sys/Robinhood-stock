#!/usr/bin/env python3
"""$5,000 PAPER account, SPX same-day options, own rules v2 (RULES.md). Never places an order; quotes come in by hand from read-only tools.
  watch                         scan SPX every 20 s from 30 min to 10 min before the close; prints TRIGGER / NO TRADE / CLOSED
  open --cp C --strike K --spx S --quote robinhood=BID/ASK --quote webull=.. --quote public=..      book the paper fill
  symbols                       the 20 contracts to download after the close
  settle --bars FILE --close X  settle at the official close, score the comparison rules, archive the last 35 minutes
  report"""
import argparse, csv, datetime as dt, json, math, os, re, sys, time, urllib.request
from zoneinfo import ZoneInfo
H = os.path.dirname(os.path.abspath(__file__)); LED = f'{H}/ledger.json'; NY = ZoneInfo('America/New_York')
EARLY = {'2026-12-24', '2027-11-26'}; START, CAP, FEE, HALF = 5000., .05, 1.20, .05     # FEE: $ a contract a side, assumed
MIN_MOVE, LOOSE, TURN, OTM, TP, HALT = .0075, .0025, .0004, 5, 3., .5
DEAR, WIDE = 1.10, .15                          # skip if the ask is over 110% of fair value, or the bid/ask gap over 15% of the ask
now = lambda: dt.datetime.now(NY); hm = lambda m: f'{m // 60:02d}:{m % 60:02d}'
cm = lambda d: 780 if d in EARLY else 960
def load(): return json.load(open(LED)) if os.path.exists(LED) else {'start': START, 'cash': START, 'trades': [], 'days': {}}
def save(L): json.dump(L, open(LED, 'w'), indent=1)
def yahoo(sym='GSPC'):
    q = urllib.request.Request(f'https://query1.finance.yahoo.com/v8/finance/chart/%5E{sym}?interval=1m&range=1d', headers={'User-Agent': 'Mozilla/5.0'})
    j = json.load(urllib.request.urlopen(q, timeout=15))['chart']['result'][0]; q = j['indicators']['quote'][0]['close']; b = []
    for t, c in zip(j.get('timestamp', []), q):
        x = dt.datetime.fromtimestamp(t, NY)
        if c: b.append((x.strftime('%Y-%m-%d'), x.hour * 60 + x.minute, c))
    return b, j['meta'].get('chartPreviousClose')
def signal(path, pc, floor=None):
    """path: SPX values since the window opened, oldest first. Side is AGAINST the day's move; enter once SPX turns 0.04% from its extreme."""
    s = path[-1]; mv = s / pc - 1
    floor = floor or MIN_MOVE
    if abs(mv) < floor: return None, f'day move {mv * 100:+.2f}% is under {floor * 100:.2f}%: no edge, stay out'
    up = mv > 0; ext = max(path) if up else min(path); back = (ext - s) / ext if up else (s - ext) / ext
    if back < TURN: return None, f'day {mv * 100:+.2f}%, no turn yet ({back * 100:.3f}% off the extreme)'
    return ('P' if up else 'C'), f'day {mv * 100:+.2f}%, turned {back * 100:.3f}% from {ext:.2f}'
def fair(s, k, cp, vix1d, left):
    """Fair premium: normal value using the average last-half-hour move per point of VIX1D over the last 250 sessions on file.
    left = minutes to the close; decay between entry times is from the real straddles of 17-23 Dec (30 min 1, 20 min .91, 10 min .89)."""
    R = [x for x in csv.DictReader(open(f'{H}/../spx_1530.csv')) if x['vix1d_1530']][-250:]
    c = sum(abs(float(x['close']) - float(x['s1530'])) / (float(x['s1530']) * float(x['vix1d_1530'])) for x in R) / len(R) / (2 / math.pi) ** .5
    g = 1 - .09 * min(max(30 - left, 0), 10) / 10 - .02 * min(max(20 - left, 0), 10) / 10; sd = c * s * vix1d * g; m = (s - k) * (1 if cp == 'C' else -1); z = m / sd
    v = m * .5 * (1 + math.erf(z / 2 ** .5)) + sd * math.exp(-z * z / 2) / (2 * math.pi) ** .5; o = max(-m, 0); return v * (1.035 + .0286 * min(max(o - 5, 0), 10))
strike = lambda s, cp, out=0: round((s + (1 if cp == 'C' else -1) * (OTM + 5 * out)) / 5) * 5
osi = lambda d, cp, k: f'SPXW{d[2:].replace("-", "")}{cp}{k * 1000:08d}'
def watch(a):
    L = load(); d = now().strftime('%Y-%m-%d'); e = cm(d); eq = L['cash']
    if eq < HALT * START: return print('HALT: account below half its start; no new trades')
    if any(t['date'] == d for t in L['trades']): return print('ALREADY traded today')
    n = now().hour * 60 + now().minute
    if now().weekday() > 4 or n >= e: return print('CLOSED or past the window')
    while now().hour * 60 + now().minute < e - 30: time.sleep(10)
    path, why, last, bad = [], 'no data', None, 0
    while now().hour * 60 + now().minute < e - 10:
        try:
            b, pc = yahoo(); m = now().hour * 60 + now().minute
            if not b or b[-1][0] != d:
                bad += 1
                if bad > 9: return print('CLOSED: no SPX bars today')
            elif m - b[-1][1] > 3: why = f'SPX feed stale (last {hm(b[-1][1])})'
            else:
                path = [c for _, t, c in b if e - 30 <= t < b[-1][1]] + [b[-1][2]]; last = b[-1][2]
                cp, why = signal(path, pc)
                if cp:
                    ks = [strike(last, cp, o) for o in (0, 1, 2)]
                    return print(f'TRIGGER {d} {now():%H:%M:%S} SPX {last:.2f} side {cp} | {why}\ncandidates (first with ask <= ${CAP * eq / 100:.2f}): ' + ', '.join(osi(d, cp, k) for k in ks))
        except Exception as x: why = f'feed error {type(x).__name__}'
        time.sleep(20)
    L['days'].setdefault(d, {})['no_trade'] = why; save(L); print('NO TRADE', d, '|', why, '| last SPX', last)
def skip(L, d, why): L['days'].setdefault(d, {})['no_trade'] = why; save(L); sys.exit('SKIP (final for today): ' + why)
def openp(a):
    L = load(); d = now().strftime('%Y-%m-%d'); q = {}
    for x in a.quote: n, v = x.split('='); q[n] = tuple(map(float, v.split('/')))
    if any(t['date'] == d for t in L['trades']): sys.exit('already traded today')
    if now().hour * 60 + now().minute >= cm(d) - 5: sys.exit('too late: inside 5 minutes of the close')
    ok = {n: v for n, v in q.items() if v[1] > 0 and v[1] >= v[0]}; px = max(v[1] for v in ok.values()); bid = min(v[0] for v in ok.values()); v1 = yahoo('VIX1D')[0]; mnow = now().hour * 60 + now().minute
    if not v1 or v1[-1][0] != d or mnow - v1[-1][1] > 20: skip(L, d, 'no fresh VIX1D, cannot judge the price')
    fv = fair(a.spx, a.strike, a.cp, v1[-1][2], cm(d) - mnow)
    if px - bid > max(WIDE * px, .10): skip(L, d, f'bid/ask gap {px - bid:.2f} too wide')
    if px > DEAR * fv: skip(L, d, f'ask {px:.2f} is {px / fv * 100 - 100:.0f}% above fair value {fv:.2f}')
    cost = px * 100 + FEE
    if cost > CAP * L['cash'] + FEE: sys.exit(f'ask {px} is above the cap ${CAP * L["cash"] / 100:.2f}: try the next strike out, or skip')
    L['trades'].append(dict(date=d, time=now().strftime('%H:%M:%S'), cp=a.cp, strike=a.strike, spx=a.spx, quotes=q, fair=round(fv, 2), vix1d=v1[-1][2], fill=px, cost=round(cost, 2), target=round(TP * px, 2), status='open'))
    L['cash'] = round(L['cash'] - cost, 2); save(L); print(f'PAPER BUY 1 SPXW {a.strike}{a.cp} at {px:.2f} (${cost:.2f} with fees), resting sell at {TP * px:.2f}; cash ${L["cash"]:.2f}')
def bars(f, d):
    O = {}
    for s in json.loads(open(f).read()):
        m = re.match(r'SPXW\d{6}([CP])(\d+)', s['symbol'])
        for b in s['result']:
            t = dt.datetime.strptime(b['time'][:16], '%Y-%m-%dT%H:%M').replace(tzinfo=dt.timezone.utc).astimezone(NY)
            if t.strftime('%Y-%m-%d') == d: O.setdefault((m[1], int(m[2]) // 1000), {})[t.hour * 60 + t.minute] = tuple(float(b[k]) for k in ('open', 'high', 'low', 'close', 'volume'))
    return O
pay = lambda cp, k, X: max((X - k) * (1 if cp == 'C' else -1), 0)
def exits(b, t0, fill, cp, k, X, e):
    """(take-profit-or-hold, hold, sell 3 min before the close), $ after the exit fee. TP needs a trade $0.05 through the limit, from the minute after entry."""
    hit = any(t > t0 and v[1] >= TP * fill + .05 for t, v in b.items()); h = pay(cp, k, X) * 100; z = next((b[t][0] for t in range(e - 3, e) if t in b), 0)
    return (TP * fill * 100 - FEE if hit else h), h, max((z - HALF) * 100 - FEE, 0), hit
def compare(O, spx, X, e, pc=None):
    """Same-day comparison rules on real trades: bot-style call/put tilt and fixed-minute entries. 1 contract, next-minute open + $0.05."""
    r = {}; t = e - 20; s = spx.get(t)
    if not s: return r
    v = {c: sum(x[4] * x[3] for (p, _), b in O.items() if p == c for u, x in b.items() if t - 15 <= u < t) for c in 'CP'}; tilt = v['C'] / max(sum(v.values()), 1)
    for n, cp in (('bot-style tilt', 'C' if tilt > .55 else 'P' if tilt < .45 else None), ('always call', 'C'), ('always put', 'P')):
        b = O.get((cp, strike(s, cp)), {}) if cp else {}
        if t + 1 in b: f = b[t + 1][0] + HALF; g = exits(b, t + 1, f, cp, strike(s, cp), X, e); r[n] = [round(f * 100 + FEE, 2), round(g[0], 2)]
    path = []
    for u in range(e - 30, e - 10):
        if u not in spx or not pc: continue
        path.append(spx[u]); cp, _ = signal(path, pc, LOOSE)
        if cp:
            b = next((b for o in (0, 1, 2) for b in [O.get((cp, strike(path[-1], cp, o)), {})] if u + 1 in b and b[u + 1][0] + HALF <= START * CAP / 100 and not r.update(k=strike(path[-1], cp, o))), None)
            if b: k = r.pop('k'); f = b[u + 1][0] + HALF; g = exits(b, u + 1, f, cp, k, X, e); r['without the skip tests'] = [round(f * 100 + FEE, 2), round(g[0], 2)]
            break
    r['tilt_call_share'] = round(tilt, 2); return r
def settle(a):
    L = load(); d = a.date or now().strftime('%Y-%m-%d'); e = cm(d); O = bars(a.bars, d) if a.bars else {}; D = L['days'].setdefault(d, {}); X = a.close
    if 'close' in D: sys.exit('already settled')
    if d == now().strftime('%Y-%m-%d'):
        if now().hour * 60 + now().minute < e + 10: sys.exit('market not closed yet')
        b, pc = yahoo(); spx = {t: c for x, t, c in b if x == d}
        if not spx: return print('CLOSED: nothing to settle')
    else: sys.exit('settle only runs for today')
    for t in L['trades']:
        if t['date'] == d and t['status'] == 'open':
            b = O.get((t['cp'], t['strike']))
            if b is None: sys.exit('the bars file lacks the open contract')
            m = int(t['time'][:2]) * 60 + int(t['time'][3:5]); g, h, z, hit = exits(b, m, t['fill'], t['cp'], t['strike'], X, e)
            t.update(status='closed', exit='sold at 3x' if hit else 'cash settled', proceeds=round(g, 2), pnl=round(g - t['cost'], 2), if_held=round(h - t['cost'], 2), if_sold_late=round(z - t['cost'], 2)); L['cash'] = round(L['cash'] + g, 2)
            print(f"{t['strike']}{t['cp']} {t['exit']}: P&L ${t['pnl']:+.2f} (held ${t['if_held']:+.2f}, sold 3 min before close ${t['if_sold_late']:+.2f})")
    D.update(close=X, equity=L['cash'], compare=compare(O, spx, X, e, pc)); save(L)
    if O:
        os.makedirs(f'{H}/bars', exist_ok=True); w = csv.writer(open(f'{H}/bars/{d}.csv', 'w')); w.writerow('cp,strike,time,open,high,low,close,volume,spx'.split(','))
        for (c, k), b in sorted(O.items()): [w.writerow([c, k, hm(t), *v[:4], int(v[4]), round(spx.get(t, 0), 2)]) for t, v in sorted(b.items()) if t >= e - 35]
    report(a)
def symbols(a):
    d = now().strftime('%Y-%m-%d'); b, _ = yahoo(); s = next((c for x, t, c in b if x == d and t == cm(d) - 20), None)
    if not s: return print('CLOSED')
    c = round(s / 5) * 5; ks = set(range(c - 20, c + 26, 5)); need = [t for t in load()['trades'] if t['date'] == d]
    for t in need:
        if t['strike'] not in ks: ks.remove(max(ks, key=lambda k: abs(k - t['strike']))); ks.add(t['strike'])
    print(','.join(osi(d, p, k) for k in sorted(ks) for p in 'CP'))
def report(a):
    L = load(); T = [t for t in L['trades'] if t['status'] == 'closed']; o = [t for t in L['trades'] if t['status'] == 'open']; print(f"PAPER ${L['cash']:.2f} ({(L['cash'] / START - 1) * 100:+.1f}%) | closed {len(T)}, won {sum(t['pnl'] > 0 for t in T)}, open {len(o)}, days {len(L['days'])}")
    if T: print(f"  same trades held to settlement ${sum(t['if_held'] for t in T):+.2f}, sold 3 min before close ${sum(t['if_sold_late'] for t in T):+.2f}")
    for n in ('without the skip tests', 'bot-style tilt', 'always call', 'always put'):
        c = [x['compare'][n] for x in L['days'].values() if n in x.get('compare', {})]
        if c: print(f'  {n}: {len(c)} trades, ${sum(p - q for q, p in c):+.2f}')
if __name__ == '__main__':
    P = argparse.ArgumentParser(); S = P.add_subparsers(dest='c', required=True)
    for n in ('watch', 'symbols', 'report'): S.add_parser(n)
    p = S.add_parser('open'); p.add_argument('--cp', choices='CP', required=True); p.add_argument('--strike', type=int, required=True); p.add_argument('--spx', type=float, required=True); p.add_argument('--quote', action='append', required=True)
    p = S.add_parser('settle'); p.add_argument('--bars'); p.add_argument('--close', type=float, required=True); p.add_argument('--date')
    a = P.parse_args(); {'watch': watch, 'open': openp, 'settle': settle, 'report': report, 'symbols': symbols}[a.c](a)
