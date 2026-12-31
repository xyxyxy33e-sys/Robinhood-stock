import contextlib, io
from concurrent.futures import ProcessPoolExecutor
with contextlib.redirect_stdout(io.StringIO()):
    import combine as C
if __name__ == '__main__':
    A = [(), tuple(C.NM), ('MD', 'RD'), ('MD', 'EW', 'RD'), ('MD', 'RD', 'QF')]
    with ProcessPoolExecutor(4) as ex:
        for c, o in ex.map(C.job, A): print(f"{'+'.join(c) or 'live':26}", ' | '.join(f'{w} {C.X.f(o[w])}' for w in ('real', '15-20', '21-26', '01-10', '10-15', 'lag')))
