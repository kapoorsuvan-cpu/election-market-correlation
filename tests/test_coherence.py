"""Compare compact feasibility to explicit enumeration on ten binary races."""
from itertools import product
import numpy as np
from scipy.optimize import linprog
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from coherence import feasible,system

def test_enumeration():
    wins=np.array(list(product([0,1],repeat=10)))
    bucket=np.eye(10)[np.minimum(wins.sum(axis=1),9)]
    payoffs=np.column_stack([wins,bucket]).T
    A=system(10,44)
    rng=np.random.default_rng(220)
    counts=[0,0]
    for i in range(60):
        x=payoffs@rng.dirichlet(np.full(len(wins),0.01))
        if i%3==1:x[:10]=rng.random(10)
        if i%3==2:x[-10:]=rng.dirichlet(np.ones(10))
        lo=np.maximum(0,x-0.01);hi=np.minimum(1,x+0.01)
        brute=linprog(np.zeros(len(wins)),np.vstack([payoffs,-payoffs]),np.r_[hi,-lo],
                      np.ones((1,len(wins))),[1],method='highs')
        assert brute.status in (0,2)
        assert feasible(A,lo,hi)==brute.success
        counts[int(brute.success)]+=1
    assert min(counts)>0
    print('Enumeration agreement, infeasible and feasible:',counts)

if __name__=='__main__':test_enumeration()
