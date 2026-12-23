"""frec_offset.py -- are Frec's harvested losses keeping up with the strategy account's realized gains? (owner 2026-12-23)

Weekly report only. Reads one JSON file, prints a status line and the figures; writes nothing. The figures are private:
keep the input in the scratchpad, never under data/, and never put them on the dashboard (its link is public).

Input (USD; losses negative, as both brokers report them):
  {"date": "2027-03-05",
   "frec_value": 760000,                    account value
   "frec_ytd": -20000,                      Frec netRealizedGainLoss, 1 Jan .. date (after its wash-sale adjustment)
   "strat_ytd": 35000,                      strategy account realized P&L, all asset classes, same dates
   "carry": 78000,                          loss carried in from last year (positive); null = not known yet
   "carry_provisional": true,                optional: the carry is the two-account estimate, not the filed figure
   "since": "2027-01-01",                   start of the pace window: the latest of date - 91 days, 1 Jan and the last
                                            Frec strategy change
   "frec_window": -9000, "strat_window": 12000}   the same two figures over since .. date

  cover     = carry + Frec losses - strategy gains, this year so far
  projected = cover at 31 Dec if both keep the window's pace (needs a window of at least 28 days)
  BEHIND          cover < 0: gains already exceed the losses available
  FALLING BEHIND  cover >= 0 but projected < 0
  ON TRACK        otherwise; TOO EARLY when the window is under 28 days
Strategy gains arrive in lumps, so a pace reading is a prompt to look, not a forecast. Not tax advice.
"""
import datetime
import json
import sys

MIN_DAYS = 28


def assess(x):
    day = datetime.date.fromisoformat(x['date'])
    days = (day - datetime.date.fromisoformat(x['since'])).days + 1
    left = (datetime.date(day.year, 12, 31) - day).days
    cover = float(x.get('carry') or 0) - float(x['frec_ytd']) - float(x['strat_ytd'])
    out = dict(cover=cover, days=days, left=left, carry_known=x.get('carry') is not None, rate=None, projected=None)
    if days >= MIN_DAYS:
        f, g = -float(x['frec_window']) / days, float(x['strat_window']) / days
        out.update(rate=f * 365 / float(x['frec_value']), projected=cover + (f - g) * left, frec_week=f * 7, strat_week=g * 7)
    out['status'] = ('BEHIND' if cover < 0 else 'TOO EARLY' if out['projected'] is None
                     else 'FALLING BEHIND' if out['projected'] < 0 else 'ON TRACK')
    return out


def show(x, o):
    m = lambda v: f"{'-' if v < 0 else '+'}${abs(v):,.0f}"
    print(f"FREC OFFSET {x['date']}: {o['status']} -- cover {m(o['cover'])}")
    print(f"  Frec net realized {m(float(x['frec_ytd']))}; strategy net realized {m(float(x['strat_ytd']))}; carried in "
          + (m(float(x['carry'])) + (' (PROVISIONAL: other accounts not counted, may be too high)' if x.get('carry_provisional')
                                     else '') if o['carry_known'] else 'NOT KNOWN (counted as $0)'))
    if o['projected'] is None:
        print(f"  pace: window is {o['days']} days, needs {MIN_DAYS}")
    else:
        print(f"  pace over {o['days']} days: Frec harvests {m(o['frec_week'])}/week ({o['rate']:.1%} of its value a year), strategy "
              f"realizes {m(o['strat_week'])}/week; projected cover at 31 Dec {m(o['projected'])}")
    if 'BEHIND' in o['status']:
        print('  tell the owner: consider Frec long-short (their decision)')


def _test():
    b = dict(date='2027-03-31', since='2027-01-01', frec_value=760000, carry=50000, frec_ytd=-20000, strat_ytd=30000,
             frec_window=-20000, strat_window=30000)
    o = assess(b)
    assert o['cover'] == 40000 and o['days'] == 90 and o['left'] == 275 and o['status'] == 'ON TRACK', o
    assert abs(o['projected'] - (40000 - 10000 / 90 * 275)) < 1e-6
    assert assess(dict(b, strat_ytd=60000, strat_window=60000))['status'] == 'FALLING BEHIND'
    assert assess(dict(b, strat_ytd=90000))['status'] == 'BEHIND'
    assert assess(dict(b, since='2027-03-15'))['status'] == 'TOO EARLY'
    n = assess(dict(b, carry=None)); assert n['cover'] == -10000 and n['status'] == 'BEHIND' and not n['carry_known']
    assert assess(dict(b, carry=0, frec_ytd=5000, strat_ytd=-9000))['cover'] == 4000   # a Frec gain uses cover up
    return 'frec_offset self-test ok'


if __name__ == '__main__':
    if len(sys.argv) != 2:
        print(__doc__); sys.exit(1)
    if sys.argv[1] == '--test':
        print(_test()); sys.exit(0)
    inp = json.load(open(sys.argv[1])); show(inp, assess(inp))
