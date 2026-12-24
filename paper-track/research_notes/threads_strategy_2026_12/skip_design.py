"""Which 'not confident, stay out' tests hold up? Modelled prices, fade the day, +5 strike, 90% range from resampling days."""
from long_model import *
mvd = np.abs(S / PC - 1) * 100; fs = np.where(SIG['fade the day'] == 0, 1, SIG['fade the day'])
for th in (.25, .5, .75, 1.):
    m = mvd >= th; x, _ = trade(fs, 5); y = trade(fs, 5, 1.1)[0]; z = trade(fs, 5, 1.2)[0]; lo, hi = boot(x[m])
    print(f'move >= {th}%: {m.mean() * 252:.0f} days a year | 2024-25 {x[m & TR].mean():.2f} | 2026 {x[m & HO].mean():.2f} | all {x[m].mean():.2f} (90% {lo:.2f}..{hi:.2f}) | implied vol 10% / 20% dearer {y[m].mean():.2f} / {z[m].mean():.2f}')
print('trailing C now', round(float(q_[-250:].mean()) * 1e4, 3), 'e-4')
