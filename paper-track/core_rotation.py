"""core_rotation.py -- SPY / VTI rotation of the core leg for wash-sale purposes (owner 2026-12-16).

The core leg (state.CORE_INSTRUMENT, SPY) is often sold at a loss and bought back within 30 days: in the
2015-2026 backtest 24 of 50 full exits were losses and 21 of those were re-bought inside 30 days, so the loss
was washed (deferred into the new lot). From state.CORE_ROTATION_FROM_SESSION the core OPENS (from zero) in
the first ticker of state.CORE_CANDIDATES (SPY, then VTI, then the ranked backups IWB SCHX VV VONE ITOT SCHB) that has had no loss sale in the last
state.WASH_WINDOW_DAYS calendar days. VTI tracks a different index (CRSP US Total Market) from SPY (S&P 500),
the safer footing on "substantially identical" than VOO/SPYM (same index). Research: core_2026_12/ (VTI as the core
50.6% / 2.078 / -16.8% vs SPY 50.6% / 2.085 / -16.7%, 2015-11..2026-12).

Rules, kept deliberately small:
  * while a candidate is held, the core stays in it (adds and trims trade the held ticker; never switch a held lot);
  * holding both candidates at once is a guard (the run never creates it);
  * if every candidate is blocked, the one whose last loss sale is oldest is used and the run says the buy washes;
  * a buy of a held ticker that itself had a loss sale inside the window is reported (it washes that loss).

Ledger data/core_rotation.json, written by the post-close record step from the record input's `realized` list
(get_pnl_trade_history span 'day': one row per core sell with its realized_gain):
  {"loss_sales": [{"date": "YYYY-MM-DD", "symbol": "SPY", "realized": -123.45}], "opens": [{"date", "symbol", "why"}]}
Robinhood's realized figures are before its own wash-sale adjustment; a loss is a loss here either way.
Not tax advice: whether SPY and VTI are "substantially identical" has never been ruled on by the IRS.

    python3 paper-track/core_rotation.py            # print the ledger and today's choice with no core held
    python3 paper-track/core_rotation.py --test     # self-test (also run by consistency_check.py)
"""
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import state as S   # noqa: E402

LEDGER = os.path.join(os.path.dirname(HERE), 'data', 'core_rotation.json')


def load(path=LEDGER):
    if os.path.exists(path):
        return json.load(open(path))
    return dict(loss_sales=[], opens=[])


def save(led, path=LEDGER):
    led['loss_sales'].sort(key=lambda x: (x['date'], x['symbol']))
    json.dump(led, open(path, 'w'), indent=1)


def _days(a, b):
    return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days


def last_loss(led, sym, before):
    """Date of the latest loss sale of sym on or before `before` (ISO), or None."""
    ds = [x['date'] for x in led.get('loss_sales', []) if x['symbol'] == sym and x['date'] <= before]
    return max(ds) if ds else None


def blocked_until(led, sym, today):
    """The last calendar day a buy of sym would wash a loss sale (sale date + window), or None if clear."""
    d = last_loss(led, sym, today)
    if d is None or _days(d, today) > S.WASH_WINDOW_DAYS:
        return None
    return (datetime.date.fromisoformat(d) + datetime.timedelta(days=S.WASH_WINDOW_DAYS)).isoformat()


def choose(positions, today, led=None):
    """The core ticker for today's run and a note ('' when there is nothing to say).
    positions: {symbol: quantity}. Raises ValueError when more than one candidate is held."""
    if today < S.CORE_ROTATION_FROM_SESSION:
        return S.CORE_INSTRUMENT, ''
    led = load() if led is None else led
    held = [s for s in S.CORE_CANDIDATES if float(positions.get(s, 0.0) or 0.0) > 0]
    if len(held) > 1:
        raise ValueError(f'core held in more than one ticker {held}: sell one by hand (the rotation never holds both)')
    if held:
        s = held[0]
        b = blocked_until(led, s, today)
        return s, (f'core held in {s}; a {s} buy today would wash the {last_loss(led, s, today)} {s} loss '
                   f'(window to {b})' if b else '')
    for s in S.CORE_CANDIDATES:
        if blocked_until(led, s, today) is None:
            skipped = [(x, last_loss(led, x, today), blocked_until(led, x, today))
                       for x in S.CORE_CANDIDATES[:S.CORE_CANDIDATES.index(s)]]
            note = '; '.join(f'{x} loss sale {d} (window to {u})' for x, d, u in skipped)
            return s, (f'core opens in {s}: {note}' if note else '')
    s = min(S.CORE_CANDIDATES, key=lambda x: last_loss(led, x, today))
    return s, (f'core opens in {s}: every candidate had a loss sale inside {S.WASH_WINDOW_DAYS} days; '
               f'{s} (oldest, {last_loss(led, s, today)}) is used and the buy washes that loss')


def quote_extras(today, led=None, positions=None):
    """Backup tickers the runs must quote today (owner 2026-12-18: "when vti is active, bring it to quote list").
    Empty while the core lives in SPY. Once the rotation is active -- SPY inside a wash window, VTI (or a backup)
    held, or the last core open was not SPY -- the held backup (if any) plus the first ranked backup that is not
    blocked are quoted, so its closes build up before it is ever needed. If every backup is blocked, the one
    choose() would use is quoted."""
    led = load() if led is None else led
    positions = positions or {}
    if today < S.CORE_ROTATION_FROM_SESSION:
        return []
    held = [s for s in S.CORE_CANDIDATES if float(positions.get(s, 0.0) or 0.0) > 0]
    opens = sorted(led.get('opens', []), key=lambda x: x['date'])
    last_open = opens[-1]['symbol'] if opens else S.CORE_INSTRUMENT
    active = (blocked_until(led, 'SPY', today) is not None or last_open != 'SPY'
              or any(s != 'SPY' for s in held))
    if not active:
        return []
    out = [s for s in held if s in S.CORE_BACKUPS]
    nxt = next((s for s in S.CORE_BACKUPS if s not in out and blocked_until(led, s, today) is None), None)
    if nxt is None:
        c = choose({}, today, led)[0]
        nxt = c if c in S.CORE_BACKUPS and c not in out else None
    return out + ([nxt] if nxt else [])


def record_sales(led, date, realized):
    """realized: [{"symbol", "realized_gain"}] for today's sells (get_pnl_trade_history span 'day').
    Adds one loss row per core candidate with a net loss today. Idempotent per (date, symbol)."""
    led = dict(led, loss_sales=list(led.get('loss_sales', [])))
    net = {}
    for x in realized or []:
        s = x['symbol']
        if s in S.CORE_CANDIDATES:
            net[s] = net.get(s, 0.0) + float(x['realized_gain'])
    led['loss_sales'] = [x for x in led.get('loss_sales', []) if not (x['date'] == date and x['symbol'] in net)]
    for s, g in net.items():
        if g < 0:
            led['loss_sales'].append(dict(date=date, symbol=s, realized=round(g, 2)))
    return led


def note_open(led, date, sym, why):
    led.setdefault('opens', [])
    led['opens'] = [x for x in led['opens'] if x['date'] != date] + [dict(date=date, symbol=sym, why=why)]
    return led


def _test():
    t = '2027-01-15'
    e = dict(loss_sales=[], opens=[])
    assert choose({}, t, e) == ('SPY', '')
    assert choose({'VTI': 3}, t, e)[0] == 'VTI'
    l1 = record_sales(dict(loss_sales=[], opens=[]), '2027-01-05', [dict(symbol='SPY', realized_gain=-50),
                                                                     dict(symbol='SPY', realized_gain=10),
                                                                     dict(symbol='QQQ', realized_gain=-9)])
    assert l1['loss_sales'] == [dict(date='2027-01-05', symbol='SPY', realized=-40.0)]
    s, n = choose({}, t, l1)
    assert s == 'VTI' and 'SPY loss sale 2027-01-05' in n, (s, n)
    assert choose({}, '2027-02-04', l1)[0] == 'VTI'          # day 30: still inside
    assert choose({}, '2027-02-05', l1)[0] == 'SPY'          # day 31: clear
    assert choose({'SPY': 1}, t, l1)[0] == 'SPY' and 'wash' in choose({'SPY': 1}, t, l1)[1]
    l2 = record_sales(l1, '2027-01-10', [dict(symbol='VTI', realized_gain=-5)])
    s, n = choose({}, t, l2)
    assert s == 'IWB' and 'VTI loss sale' in n, (s, n)       # SPY and VTI blocked: the first ranked backup
    la = record_sales(l2, '2027-01-11', [dict(symbol=x, realized_gain=-1) for x in S.CORE_BACKUPS])
    s, n = choose({}, t, la)
    assert s == 'SPY' and 'washes' in n, (s, n)              # all blocked: the oldest loss (SPY) is used
    g = record_sales(dict(loss_sales=[], opens=[]), '2027-01-05', [dict(symbol='SPY', realized_gain=7)])
    assert g['loss_sales'] == [] and choose({}, t, g)[0] == 'SPY'
    again = record_sales(l1, '2027-01-05', [dict(symbol='SPY', realized_gain=-40)])
    assert len(again['loss_sales']) == 1
    try:
        choose({'SPY': 1, 'VTI': 1}, t, e)
        raise AssertionError('both held must raise')
    except ValueError:
        pass
    assert choose({}, '2026-12-01', l2) == (S.CORE_INSTRUMENT, '')   # before the rotation goes live
    # ranked backups: SPY and VTI both blocked -> IWB opens; IWB blocked too -> SCHX
    l3 = record_sales(l1, '2027-01-12', [dict(symbol='VTI', realized_gain=-5)])
    assert choose({}, t, l3)[0] == 'IWB'
    l4 = record_sales(l3, '2027-01-13', [dict(symbol='IWB', realized_gain=-5)])
    assert choose({}, t, l4)[0] == 'SCHX'
    assert choose({'IWB': 2}, t, l4)[0] == 'IWB'
    # quote extras: none while the core lives in SPY; the next backup once VTI is in use
    assert quote_extras(t, e, {}) == [] and quote_extras(t, e, {'SPY': 1}) == []
    assert quote_extras(t, e, {'VTI': 1}) == ['IWB']
    assert quote_extras(t, l1, {}) == ['IWB']                          # SPY inside a wash window
    assert quote_extras(t, dict(loss_sales=[], opens=[dict(date='2027-01-02', symbol='VTI', why='')]), {}) == ['IWB']
    assert quote_extras(t, l4, {'IWB': 2}) == ['IWB', 'SCHX']
    assert quote_extras(t, l4, {}) == ['SCHX']
    assert quote_extras('2026-12-01', l4, {'VTI': 1}) == []
    return 'core_rotation self-test ok'


if __name__ == '__main__':
    if '--test' in sys.argv:
        print(_test())
    else:
        led = load()
        today = datetime.date.today().isoformat()
        print(json.dumps(led, indent=1))
        print('with no core held today:', choose({}, today, led))
