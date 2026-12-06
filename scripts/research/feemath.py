schemes={ # round trip % of notional
 "HL direct taker/taker":0.045*2,
 "HL direct maker entry + taker exit":0.015+0.045,
 "HL direct maker/maker":0.015*2,
 "PerpX no-ref taker/taker":0.145*2,
 "PerpX no-ref maker entry+taker exit":0.115+0.145,
 "PerpX no-ref maker/maker":0.115*2,
 "PerpX ref taker/taker":0.120*2,
 "PerpX ref maker entry+taker exit":0.090+0.120,
 "PerpX ref maker/maker":0.090*2,
}
print("| Scheme | RT fee % notional | RT fee % of margin @20x full-notional | $ per round trip on $2000 notional |")
print("|---|---|---|---|")
for k,f in schemes.items(): print(f"| {k} | {f:.3f}% | {f*20:.1f}% | ${2000*f/100:.2f} |")
print()
ds=[0.15,0.20,0.30,0.50,1.00]
print("Break-even win rate at TP=3*SL: p*=(d+f)/(4d)")
print("| Scheme (RT fee) | "+" | ".join(f"SL {d}%" for d in ds)+" |"); print("|---|"+"---|"*len(ds))
for k,f in schemes.items(): print(f"| {k} ({f:.3f}%) | "+" | ".join(f"{(d+f)/(4*d)*100:.1f}%" if (d+f)/(4*d)<1 else "n/a" for d in ds)+" |")
print()
print("Min SL distance d so fee <= X of risk (d >= f/X)")
print("| Scheme | fee<=25% of R | fee<=10% of R |"); print("|---|---|---|")
for k,f in schemes.items(): print(f"| {k} | {f/0.25:.2f}% (TP {3*f/0.25:.2f}%) | {f/0.10:.2f}% (TP {3*f/0.10:.2f}%) |")
print()
liq_long=0.0375/(1-0.0125)*100; liq_short=0.0375/(1+0.0125)*100
print("liq dist 20x isolated BTC: long %.2f%% short %.2f%%"%(liq_long,liq_short))
print()
eq=100
print("Daily fee drag at 30 trades/day, equity $100, risk 1% ($1)/trade")
print("| SL % | notional/trade | daily volume | HL taker/taker | HL maker+taker | PerpX no-ref taker/taker | PerpX ref taker/taker |"); print("|---|---|---|---|---|---|---|")
for d in [0.2,0.3,0.5,1.0]:
    n=1.0/(d/100); vol=30*n
    row=[vol*schemes[k]/100 for k in ["HL direct taker/taker","HL direct maker entry + taker exit","PerpX no-ref taker/taker","PerpX ref taker/taker"]]
    print(f"| {d} | ${n:,.0f} (margin@20x ${n/20:.1f}) | ${vol:,.0f} | "+" | ".join(f"${x:.2f} ({x/eq*100:.1f}% eq)" for x in row)+" |")
print()
print("Fee in R-units (fee/d) and WR needed incl. 4pd-d-f: expectancy per trade at WR w:")
for k in ["HL direct taker/taker","PerpX no-ref taker/taker"]:
    f=schemes[k]
    for d in [0.3,0.5]:
        for w in [0.25,0.30,0.35,0.40]:
            ev=(w*(3*d-f)-(1-w)*(d+f))/d
            print(f"{k} d={d} WR={w:.2f} EV={ev:+.3f}R")
