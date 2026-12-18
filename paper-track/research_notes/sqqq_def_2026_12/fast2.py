"""fast.py follow-up: the one fast-read trigger that was positive everywhere (fast read just turned F, within D/E/F) combined
with the breadth gate; and the fresh-turn window 3 / 5 / 10 sessions."""
import contextlib, io, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import fast as F
D = F.D
def extra(w):
    b, T = F.BT[w]; sg = D.trig_arrays(F.WIN[w][0])[2]; fast = sg['fast'][0]; eff = b['eff']; out = {}
    for n in (3, 5, 10):
        t = np.zeros(len(fast), bool)
        for i in range(n, len(fast)): t[i] = fast[i] == 5 and (fast[i - n:i] != 5).any()
        out[f'fast turned F in last {n}d'] = np.isin(eff, (3, 4, 5)) & t
    out['breadth gate OR fast turned F (5d)'] = T['breadth gate (reference)'] | out['fast turned F in last 5d']
    return b, out
print("SQQQ 10%: dSharpe vs live [vs matched control] (max DD change pp), days on")
EX = {w: extra(w) for w in F.WIN}
for name in EX['real 2015-26'][1]:
    cells = []
    for w, (tr, d0, d1, sy) in F.WIN.items():
        b, T = EX[w]; s, on = F.go(b, T[name], 0.10, d0, d1, sy, False); c, _ = F.go(b, T[name], 0.10, d0, d1, sy, True)
        cells.append(f"{s['sh']-F.base[w]['sh']:+.3f} [{s['sh']-c['sh']:+.3f}] ({(s['m']-F.base[w]['m'])*100:+.1f}) {on*100:.1f}%")
    print(f"  {name:36} " + ' | '.join(cells))
