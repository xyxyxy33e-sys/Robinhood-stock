import csv, math, sys
sys.path.insert(0,'paper-track')
import state as S
rows=list(csv.DictReader(open('data/qqq_ohlc.csv')))
ds=[r['d'] for r in rows]; o=[float(r['o']) for r in rows]; h=[float(r['h']) for r in rows]; c=[float(r['c']) for r in rows]
pxd=dict(zip(ds,c)); st=S.compute_states(ds,pxd); fs=S.compute_fast_states(ds,pxd)
def sma(i,n=200): return sum(c[i-n+1:i+1])/n if i>=n-1 else None
ENTRY,EXIT=-0.06,-0.04
def run(mode):
    on=False; logs=0.0; spells=[]; days=0
    for i in range(201,len(ds)):
        if on:
            # holding from close i-1
            line_prev=sma(i-1)*(1+EXIT)  # known before the open
            if mode=='tp' and (o[i]>=line_prev or h[i]>=line_prev):
                px=max(o[i],line_prev); r=math.log(px/c[i-1]); logs+=r; cur+=r; on=False
                spells.append((start,ds[i],cur)); continue
            r=math.log(c[i]/c[i-1]); logs+=r; cur+=r; days+=1
            g=c[i]/sma(i)-1
            if g>EXIT:
                on=False; spells.append((start,ds[i],cur)); continue
        else:
            s=st[i]; f=fs.get(ds[i]) if isinstance(fs,dict) else fs[i]
            e=S.effective_state(s,f)
            g=c[i]/sma(i)-1
            if e=='E' and g<=ENTRY: on=True; start=ds[i]; cur=0.0
    if on: spells.append((start,ds[-1]+'*',cur))
    return logs, spells
for m in ('close','tp'):
    L,sp=run(m); R=[math.exp(x)-1 for *_,x in sp]
    print(m, 'total', f'{math.exp(L)-1:+.1%}', 'spells', len(sp), 'wins', sum(r>0 for r in R), 'median', f'{sorted(R)[len(R)//2]:+.2%}')
    if m=='close': base=sp
    else: tp=sp
for a,b in zip(base,tp):
    print(a[0], a[1], f'{math.exp(a[2])-1:+.1%}', '|', b[1], f'{math.exp(b[2])-1:+.1%}')
