# Built the three SPX/SPXW csv files from Yahoo chart JSON and saved Webull minute bars (scratch loaders not kept). For reference only.
import csv,sys; from o import *
N=sys.argv[1]; C=daily('GSPC'); V1=hourly('VIX1D'); V9=hourly('VIX9D')
days=sorted(C); w=csv.writer(open(N+'/spx_1530.csv','w')); w.writerow('date,prev_close,s1000,s1430,s1530,close,vix1d_1530,vix9d_1530'.split(','))
for i,d in enumerate(days):
    if d in H and '15:30' in H[d] and '14:30' in H[d] and i:
        g=lambda V:(V.get(d,{}).get('15:30') or ('',))[0]
        r=lambda x: round(x,2) if x!='' else ''
        w.writerow([d,r(C[days[i-1]]),r(H[d].get('09:30',('',)*4)[3]),r(H[d]['14:30'][0]),r(H[d]['15:30'][0]),r(C[d]),r(g(V1)),r(g(V9))])
M5=load('5m'); w=csv.writer(open(N+'/spx_5m_last30.csv','w')); T=['15:30','15:40','15:50','15:55']; w.writerow(['date','prev_close']+T+['close'])
for i,d in enumerate(days):
    if d in M5 and all(t in M5[d] for t in T): w.writerow([d,round(C[days[i-1]],2)]+[round(M5[d][t][0],2) for t in T]+[round(C[d],2)])
M=load('1m'); w=csv.writer(open(N+'/spxw_1m_options.csv','w')); w.writerow('date,cp,strike,time,open,high,low,close,volume,spx_open'.split(','))
for d in sorted(OPT):
    for (cp,k),b in sorted(OPT[d].items()):
        e={}
        for t,x in sorted(b.items()):
            if t<'15:25':   # collapse the earlier session to one volume row
                e['v']=e.get('v',0)+x[4]
            else: w.writerow([d,cp,k,t,*x[:4],int(x[4]),round(M[d][t][0],2) if t in M[d] else ''])
        w.writerow([d,cp,k,'cum1525','','','','',int(e.get('v',0)),''])
