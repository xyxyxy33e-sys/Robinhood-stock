"""weekly_bars.py -- the `const WEEKS = [...]` line of the weekly report page: week-ending session, strategy %, QQQ %.

    python3 paper-track/weekly_bars.py 2026-12-24      # weeks up to and including that session

Strategy = data/live_nav_index.csv (cash-flow-blind), QQQ = price from data/live_closes.csv, both chained week to week from
the 2026-08-31 close. Read-only."""
import csv, datetime as dt, os, sys
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')


def main(end):
    nav = {r['date']: float(r['index_value']) for r in csv.DictReader(open(os.path.join(D, 'live_nav_index.csv')))}
    q = {r['date']: float(r['QQQ']) for r in csv.DictReader(open(os.path.join(D, 'live_closes.csv'))) if r['QQQ']}
    nav['2026-08-31'] = 1.0
    last = {}
    for d in sorted(x for x in nav if '2026-08-31' < x <= end):
        last[dt.date.fromisoformat(d).isocalendar()[:2]] = d
    p, out = '2026-08-31', []
    for d in sorted(last.values()):
        out.append(f'["{d}",{(nav[d] / nav[p] - 1) * 100:.2f},{(q[d] / q[p] - 1) * 100:.2f}]')
        p = d
    print('const WEEKS = [' + ','.join(out) + '];')


if __name__ == '__main__':
    main(sys.argv[1])
