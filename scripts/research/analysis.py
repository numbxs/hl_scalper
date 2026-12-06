import pandas as pd, numpy as np
df=pd.read_pickle('src/btc1m.pkl') if False else pd.read_pickle('btc1m.pkl')
px=df.c.iloc[-1]
print("N candles",len(df),"from",pd.to_datetime(df.t.iloc[0],unit='ms'),"to",pd.to_datetime(df.t.iloc[-1],unit='ms'),"last close",px)
rng=(df.h-df.l)/df.c*100
print("1m range pct: median {:.3f} mean {:.3f} p25 {:.3f} p75 {:.3f} p90 {:.3f}".format(rng.median(),rng.mean(),rng.quantile(.25),rng.quantile(.75),rng.quantile(.9)))
r5=df.set_index(pd.to_datetime(df.t,unit='ms')).resample('5min').agg({'h':'max','l':'min','c':'last','o':'first'})
rg5=(r5.h-r5.l)/r5.c*100
print("5m range pct: median {:.3f} mean {:.3f} p25 {:.3f} p75 {:.3f} p90 {:.3f}".format(rg5.median(),rg5.mean(),rg5.quantile(.25),rg5.quantile(.75),rg5.quantile(.9)))
# simulate zero-edge random entries: enter at close of each candle (every 30th for independence), long & short, SL=d, TP=3d, resolve using highs/lows of next candles, SL first on ties; timeout 60 min -> close at market
h=df.h.values;l=df.l.values;c=df.c.values
def sim(d,tp_mult=3,maxbars=60,step=7):
    res=[]
    for i in range(0,len(c)-maxbars-1,step):
        e=c[i]
        for side in(1,-1):
            sl=e*(1-side*d/100); tp=e*(1+side*tp_mult*d/100); out=None
            for j in range(i+1,i+1+maxbars):
                hit_sl=(l[j]<=sl) if side==1 else (h[j]>=sl)
                hit_tp=(h[j]>=tp) if side==1 else (l[j]<=tp)
                if hit_sl: out=-d;break
                if hit_tp: out=tp_mult*d;break
            if out is None: out=side*(c[i+maxbars]-e)/e*100
            res.append(out)
    return np.array(res)
print("\nRandom-entry (no-edge) baseline, TP=3*SL, 60-min timeout, gross (before fees):")
print("SL%  n  TPhit%  SLhit%  timeout%  avgGross%/trade  (avg gross in R)")
for d in [0.10,0.15,0.20,0.30,0.50,0.75,1.0]:
    o=sim(d); tp=(np.isclose(o,3*d)).mean()*100; sl=(np.isclose(o,-d)).mean()*100
    print(f"{d:.2f} {len(o)} {tp:5.1f} {sl:5.1f} {100-tp-sl:5.1f}  {o.mean():+.4f}  {o.mean()/d:+.3f}R")
