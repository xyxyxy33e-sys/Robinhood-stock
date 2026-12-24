"""Part A: every SPXW same-day option trade still obtainable (Webull 1-minute bars, 5 sessions, 17-23 Dec 2026).
Checks the post's own cards, then a stand-in for its flow score. Prices in index points; 1 pt = $100 a contract.
Assumptions: buy at the open of the minute after the signal + $0.05 (half the $0.10 bid/ask on the cards); $1.00 fees a contract;
hold to cash settlement at the official SPX close."""
import csv, os, itertools, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__)); FEE = .01; HALF = .05
close = {r['date']: float(r['close']) for r in csv.DictReader(open(f'{HERE}/spx_1530.csv'))}
O, V0, SPX = {}, {}, {}
for r in csv.DictReader(open(f'{HERE}/spxw_1m_options.csv')):
    k = (r['cp'], int(r['strike'])); d = r['date']
    if r['time'] == 'cum1525': V0.setdefault(d, {})[k] = int(r['volume']); continue
    O.setdefault(d, {}).setdefault(k, {})[r['time']] = (float(r['open']), float(r['high']), float(r['low']), float(r['close']), int(r['volume']))
    if r['spx_open']: SPX.setdefault(d, {})[r['time']] = float(r['spx_open'])
pay = lambda d, cp, k: max((close[d] - k) * (1 if cp == 'C' else -1), 0)
nxt = lambda t, n=1: f'15:{int(t[3:]) + n:02d}'
if __name__ == '__main__':
    print('== the four bot cards visible in the posts, bought at the displayed ask and held to settlement')
    for d, cp, k, ask, t in (('2026-12-15', 'P', 6925, 2.35, '15:43'), ('2026-12-21', 'C', 7350, 2.45, '15:57'), ('2026-12-22', 'C', 7315, 2.80, '15:53'), ('2026-12-23', 'C', 7370, 1.35, '15:40')):
        p = pay(d, cp, k); print(f'{d} {t} {k}{cp} ask {ask:.2f} -> settles {p:5.2f}  {((p - FEE) / (ask) - 1) * 100:+7.0f}%')
    b = O['2026-12-22'][('C', 7315)]; print('22 Dec 7315C: lowest trade 15:30 or later', min(v[2] for t, v in b.items() if t >= '15:30'), '| author cost 0.65')
    b = O['2026-12-23'][('C', 7370)]; print('23 Dec 7370C: 15:45 bar', b['15:45'], '15:47 bar', b['15:47'], '| settled', round(pay('2026-12-23', 'C', 7370), 2))
    print('\n== ATM straddle vs realised move to settlement (points)')
    for t in ('15:30', '15:40', '15:50', '15:55'):
        x = []
        for d in O:
            s = SPX[d][t]; k = round(s / 5) * 5; x.append((O[d][('C', k)][t][0] + O[d][('P', k)][t][0], abs(close[d] - k)))
        print(t, 'straddle', [round(a, 1) for a, _ in x], 'paid', [round(b, 1) for _, b in x], 'sum', round(sum(a for a, _ in x), 1), 'vs', round(sum(b for _, b in x), 1))
    print('\n== blind buying: every listed contract within 25 pts, each entry minute 15:30-15:57, settle at close')
    for lo, hi, nm in ((-3, 3, 'ATM'), (3, 8, '~5 OTM'), (8, 13, '~10 OTM'), (13, 25, '15+ OTM')):
        c = p = 0; w = n = 0
        for d in O:
            for (cp, k), b in O[d].items():
                for t, v in b.items():
                    if not '15:30' <= t <= '15:57' or t not in SPX[d]: continue
                    o = (k - SPX[d][t]) * (1 if cp == 'C' else -1)
                    if lo <= o < hi: a = v[0] + HALF + FEE; q = pay(d, cp, k); c += a; p += q; n += 1; w += q > a
        print(f'{nm:8} n={n:5} money back per $1 paid {p / c:.2f}  profitable {w / n * 100:.0f}%')
    print('\n== stand-in for the score: call vs put contracts traded (side with more volume wins), 36 variants, 5 days each')
    R = []
    for t, look, otm in itertools.product(('15:30', '15:35', '15:40', '15:45', '15:50', '15:55'), ('day', '15min' ), (0, 5, 10)):
        res = []
        for d in O:
            s = SPX[d][t]; v = {'C': 0, 'P': 0}
            for (cp, k), b in O[d].items():
                v[cp] += sum(x[4] for u, x in b.items() if (u < t and (look == 'day' or u >= nxt(t, -15) if t >= '15:40' else u < t))) + (V0[d][(cp, k)] if look == 'day' else 0)
            cp = 'C' if v['C'] > v['P'] else 'P'; sg = 1 if cp == 'C' else -1; k = round((s + sg * otm) / 5) * 5; e = nxt(t)
            if (cp, k) not in O[d]: k = min((q for c, q in O[d] if c == cp), key=lambda q: abs(q - k))
            b = O[d][(cp, k)]; e = min(u for u in b if u >= e); a = b[e][0] + HALF + FEE; res.append((d[-2:], cp, k, round(a, 2), round(pay(d, cp, k), 2)))
        m = sum(x[4] for x in res) / sum(x[3] for x in res); R.append(m)
        if look == 'day': print(t, look, f'OTM{otm:<2}', f'money back per $1 {m:5.2f}', ' '.join(f'{x[0]}{x[1]}{x[2]}:{x[3]}->{x[4]}' for x in res))
    print(f'all {len(R)}: median {st.median(R):.2f}, share above 1: {sum(x > 1 for x in R) / len(R) * 100:.0f}%, range {min(R):.2f}..{max(R):.2f}')
