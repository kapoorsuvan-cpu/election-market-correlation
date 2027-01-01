"""Exact feasibility of binary race marginals and disjoint seat ranges."""
import json
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import eye, kron, vstack, hstack, diags
from panel import quotes, races

BUCKETS=['seatBELOW45']+['seat'+str(i) for i in range(45,53)]+['seatABOVE52']

def system(n,offset):
    # Variables are q[b]=P(bucket b), then x[b,i]=P(bucket b and win i).
    # Conditional inclusion probabilities form a unit cube intersected with
    # integer bounds on their sum. Every vertex is binary, so the formulation
    # is exact, including for the two tails and zero-mass buckets.
    edge=np.r_[0,np.arange(45,54)-offset,n+1]
    assert np.all(np.diff(edge)>0)
    buckets=eye(10)
    cap=hstack([-kron(buckets,np.ones((n,1))),eye(n*10)])
    totals=kron(buckets,np.ones((1,n)))
    bounds=vstack([cap,hstack([diags(edge[:-1]),-totals]),
                   hstack([-diags(edge[1:]-1),totals])])
    marginal=hstack([np.zeros((n,10)),kron(np.ones((1,10)),eye(n))])
    mass=np.r_[np.ones(10),np.zeros(n*10)]
    return vstack([bounds,marginal,-marginal],format='csr'),mass

def feasible(A,lo,hi):
    mat,mass=A
    rhs=np.r_[np.zeros(mat.shape[0]-2*(len(lo)-10)),hi[:-10],-lo[:-10]]
    box=np.array(list(zip(lo[-10:],hi[-10:]))+[(0.,1.)]*(len(mass)-10))
    sol=linprog(np.zeros_like(mass),mat,rhs,mass[None,:],[1.],bounds=box,method='highs')
    if sol.status==2:return False
    if not sol.success:raise RuntimeError(sol.message)
    x=sol.x
    assert max(abs(mass@x-1),max(mat@x-rhs),max(box[:,0]-x),max(x-box[:,1]))<1e-7
    return True

def evaluate(lo,hi,A):
    b,a=lo[-10:],hi[-10:]
    if b.sum()>1+1e-9 or a.sum()<1-1e-9:return 'bucket'
    return 'pass' if feasible(A,lo,hi) else 'joint'

def run(period,cache):
    p,t=quotes(period,cache)
    s,_=races(t)
    assert len(s)==35
    keys=s+BUCKETS
    A=system(len(s),34)
    alt=system(len(s),35)
    rows=[]
    for date,l,h in zip(p.index,p.bid[keys].values/100,p.ask[keys].values/100):
        missing=np.isnan(l)
        lo=np.where(missing,0,l)
        hi=np.where(missing,1,h)
        result=evaluate(lo,hi,A)
        r=dict(date=str(date),races=int(35-missing[:-10].sum()),buckets=int(10-missing[-10:].sum()),
               bid=round(sum(lo[-10:])*100,4),status=result)
        if not missing.any():
            assert feasible(A,lo,hi)==(result=='pass')
            # Total shortfall from bids is at least the excess over one.
            # Attain that bound by allowing only downward moves from bids,
            # protecting the two disputed quotes and fixing every race midpoint.
            r['alt']=evaluate(lo,hi,alt)
            # Keep all race midpoints and only the two disputed bucket midpoints.
            mid=(lo+hi)/2
            pairLo=mid.copy(); pairHi=mid.copy()
            pairLo[-10:]=0;pairHi[-10:]=1
            pairLo[-3:-1]=pairHi[-3:-1]=mid[-3:-1]
            r['pair']=feasible(A,pairLo,pairHi)
            L,H=lo.copy(),hi.copy()
            L[:-10]=H[:-10]=mid[:-10]
            if result=='bucket':
                assert sum(lo[-10:])>1
                L[-10:]=0
                H[-10:]=lo[-10:]
                L[-3:-1]=lo[-3:-1]
            r['minimal']=feasible(A,L,H)
            r['fixed']=feasible(A,np.r_[mid[:-10],lo[-10:]],np.r_[mid[:-10],hi[-10:]])
        rows.append(r)
    return rows

if __name__=='__main__':
    from collections import Counter
    out={}
    for period in (1440,60):
        rows=run(period,Path('cache') if Path('cache').exists() else Path('../cache'))
        print(period,Counter(r['status'] for r in rows),Counter(r['status'] for r in rows if r['buckets']==10))
        out[str(period)]=dict(complete=[r for r in rows if 'pair' in r],
            allRows=Counter(r['status'] for r in rows),
            fullBuckets=Counter(r['status'] for r in rows if r['buckets']==10))
        print(out[str(period)])
        print([r for r in rows if r['status']=='joint'][:4])
    Path('outputs/coherence.json').write_text(json.dumps(out,indent=2)+'\n')
