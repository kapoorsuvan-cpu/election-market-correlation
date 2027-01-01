"""Rebuild diagnostics from the two frozen report inputs and cached daily candles."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from models import factor
from panel import quotes

def med(d,n=3):
    v=d.corr(min_periods=n).values
    return float(np.nanmedian(v[np.triu_indices(len(v),1)]))
def common(p,ctrl):
    d=p.dropna(axis=1).diff().iloc[1:]
    z=(d-d.mean())/d.std()
    u,b,v=np.linalg.svd(z,full_matrices=False)
    r=np.corrcoef(u[:,0],ctrl.diff().iloc[1:])[0,1]
    result=dict(keys=list(d.columns),share=b[0]**2/(b**2).sum(),align=abs(r),positive=int((v[0]*np.sign(r)>0).sum()))
    rng=np.random.default_rng(44)
    null=[]
    for _ in range(1000):
        perm=np.stack([np.roll(a,rng.integers(len(a))) for a in z.values.T])
        null.append(np.linalg.eigvalsh(np.corrcoef(perm))[-1]/len(perm))
    result['reference']=np.percentile(null,95)
    for n in (14,21,28):
        result[str(n)]=[med(d.iloc[i-n:i]) for i in range(n,len(d)+1)]
    return result,d

def events(d,change):
    # Contrast the five previous dates with the release day and four subsequent days.
    windows={t:(med(d.iloc[i-5:i]),med(d.iloc[i:i+5])) for i,t in enumerate(d.index) if 5<=i<=len(d)-5}
    dates=['10-07','10-13','10-15','10-24','10-28']
    result=[]
    for date in dates:
        t=pd.Timestamp('2026-'+date)
        before,after=windows[t]
        ref=[abs(a-b) for day,(a,b) in windows.items() if day!=t]
        result.append([before,after,after-before,np.mean(np.array(ref)>=abs(after-before)),change.loc[t]])
    return result

def venues(v):
    a,b=[pd.DataFrame(v[k]).drop(columns='S') for k in ('kalshi','prices')]
    a,b=a.where(b.notna()),b.where(a.notna())
    x,y=a.diff().values[1:],b.diff().values[1:]
    def boot(arr,idx):
        u=arr[idx]
        out=[]
        for i,j in zip(*np.triu_indices(6,1)):
            m=u[:,:,i];n=u[:,:,j];ok=np.isfinite(m+n)
            c=ok.sum(1)
            l=np.where(ok,m,0);r=np.where(ok,n,0)
            l=l-l.sum(1)[:,None]/c[:,None]*ok
            r=r-r.sum(1)[:,None]/c[:,None]*ok
            den=np.sqrt((l*l).sum(1)*(r*r).sum(1))
            out.append(np.divide((l*r).sum(1),den,out=np.full(len(u),np.nan),where=den>1e-10))
        return np.nanmedian(out,axis=0)
    rng=np.random.default_rng(2026)
    output={}
    for length in [2,4,7]:
        idx=(rng.integers(0,len(x),(5000,32//length+1,1))+np.arange(length))%len(x)
        idx=idx.reshape(5000,-1)[:,:32]
        output[str(length)]=np.percentile(boot(x,idx)-boot(y,idx),[2.5,97.5]).tolist()
    keep=np.isfinite(x+y).all(1)
    output['complete']=[int(keep.sum()),med(pd.DataFrame(x[keep])),med(pd.DataFrame(y[keep]))]
    output['drop']=[med(a.drop(columns=k).diff())-med(b.drop(columns=k).diff()) for k in a]
    return output

def intervals(grid,mask):
    ids=np.where(mask)[0]
    return [[float(grid[g[0]]),float(grid[g[-1]])] for g in np.split(ids,np.where(np.diff(ids)>1)[0]+1) if len(g)]

def seats(p,data):
    grid=np.arange(91)/100
    out={}
    for date,f in data['fit'].items():
        t=pd.to_datetime('2026 '+date,format='%Y %b %d')
        prices=p.loc[t,data['s']].values/100
        fit=factor(prices,grid)*100
        m=np.array(f['market']);lo,hi=np.array(f['bounds'])
        assert np.allclose(fit[round(100*f['rho'])],f['model'])
        inside=(fit>=lo)&(fit<=hi)
        sets=[intervals(grid,v) for v in inside.T]
        variants=[fit,fit,fit,factor(prices,grid,35)*100]
        signs=[];rhos=[]
        for i,dist in enumerate(variants):
            target=m*100/m.sum() if i==1 else m
            residual=(dist-target)**2
            if i==2: residual=np.delete(residual,[7,8],axis=1)
            best=residual.mean(1).argmin()
            signs.append(bool(dist[best,7]>hi[7] and dist[best,8]<lo[8]))
            rhos.append(grid[best])
        # Fit every bucket in turn using the other nine only.
        err=(fit-m)**2
        picked=(err.sum(1)[:,None]-err).argmin(0)
        held=np.sqrt(err[picked,np.arange(10)].mean())
        out[date]=dict(sets=sets,signs=signs,rhos=rhos,held=held,gain=100*(1-f['err']/f['base']),bestCount=int(inside.sum(1).max()))
    return out

def main():
    data=json.load(open('outputs/analysis.json'))
    p=pd.DataFrame(data['p'],index=pd.date_range('2026-08-01','2026-11-02'))
    results={}
    for c,k in [('S','s'),('H','h')]:
        x=p[data[k]]
        results[c],d=common(x,p[c])
        if c=='S':
            results['events']=events(d,p.S.diff())
            q=x.diff()
            panel,_=quotes(cache='cache' if Path('cache').exists() else '../cache')
            tight=(panel.ask-panel.bid<=2.000001)&(panel.volume>0)
            liquid=x.where(tight).diff()
            filters=[q,q.mask(q.eq(0)&q.shift().eq(0)),q.mask(q.eq(0)),d,liquid]
            results['filters']=[[med(z,20),int(np.isfinite(z.corr(min_periods=20).values[np.triu_indices(z.shape[1],1)]).sum())] for z in filters]
            buckets=['seat'+str(i) for i in [51,52]]
            fit_dates=pd.to_datetime(['2026 '+t for t in data['fit']],format='%Y %b %d')
            results['active']=[int(tight.loc[fit_dates,buckets].all(axis=1).sum())]
            results['controls']=[d.ME.corr(p.S.diff()),q.ME.mask(q.ME.eq(0)).corr(p.S.diff().replace(0,np.nan))]
    results['venues']=venues(json.load(open('outputs/venues.json')))
    results['seats']=seats(p,data)
    Path('outputs/extensions.json').write_text(json.dumps(results,allow_nan=False,separators=(',',':')))
if __name__=='__main__':main()
