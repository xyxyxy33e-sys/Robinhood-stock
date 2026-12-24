"""Own-rule design check (modelled prices): fade the day, +5 strike, by minimum day move. Tune 2024-25, held back 2026."""
from long_model import *
mvd = np.abs(S / PC - 1) * 100; fs = np.where(SIG['fade the day'] == 0, 1, SIG['fade the day'])
for o in (0, 5):
    x, a = trade(fs, o)
    for lo, hi in ((0, 9), (.25, 9), (.5, 9), (.75, 9), (0, .25)):
        m = (mvd >= lo) & (mvd < hi); print(f'+{o} day move {lo}-{hi}%: n={m.sum():4} tune {x[m & TR].mean():.2f} held {x[m & HO].mean():.2f} all {x[m].mean():.2f} win {(x[m] > 1).mean() * 100:.0f}%')
