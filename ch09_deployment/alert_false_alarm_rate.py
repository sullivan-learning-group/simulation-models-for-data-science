"""Measure false-alarm rates for repeated interval checks (Chapter 9, Figure 9-8).

    python alert_false_alarm_rate.py
"""

import numpy as np, main
from math import sqrt
T=main.DEFAULT_TASKS
def draw(r,n,build=40.): return sum(r.lognormal(np.log(build if t['name']=='build' else t['median_days']),t['log_sigma'],n) for t in T)
B=np.quantile(draw(np.random.default_rng(9),8_000_000),.9)
R=4000;N=50000
sets={'every 500':np.arange(500,N+1,500),'5 planned (10k..50k)':np.arange(10000,N+1,10000),'4 planned (5k,10k,25k,50k)':np.array([5000,10000,25000,50000]),'one final':np.array([N])}
hit={(k,c):0 for k in sets for c in (1.96,2.576)}
ss=np.random.SeedSequence(2026).spawn(R)
for s in ss:
    c=np.cumsum(draw(np.random.default_rng(s),N)<=B)
    for k,n in sets.items():
        z=(c[n-1]/n-.9)/np.sqrt(.09/n)
        for q in (1.96,2.576): hit[k,q]+=(z<-q).any()
for k,v in hit.items(): p=v/R; print(k,f'{p:.2%} +/- {1.96*sqrt(p*(1-p)/R):.2%}')
for b in (45,46,47,48,50): print('build',b,'P90',np.quantile(draw(np.random.default_rng(9),2_000_000,b),.9))
