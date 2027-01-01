"""Past and current quotes only. Carry forward for the exploratory rho proxy."""
from panel import quotes,races
from models import factor
import numpy as np,pandas as pd,json
from pathlib import Path
root=Path('cache/market')
root.mkdir(parents=True,exist_ok=True)
x,t=quotes()
s,h=races(t)
a=json.load(open('outputs/analysis.json'))
b=['seatBELOW45']+['seat'+str(i) for i in range(45,53)]+['seatABOVE52']
for group in [s,h]:
 np.testing.assert_allclose(x.mid[group].values,pd.DataFrame(a['p'])[group].values,atol=1e-7,equal_nan=True)
m=x.mid[s+b]
age=m.isna().cumsum()-m.isna().cumsum().where(m.notna()).ffill()
f=pd.DataFrame(index=m.index)
f['age']=age.max(axis=1)
for k,group in [('S',['S']),('H',['H']),('Senate',s),('House',h),('Seats',b)]:
 f['volume'+k]=np.log1p(x.volume[group].sum(axis=1,min_count=1))
 f['spread'+k]=(x.ask[group]-x.bid[group]).median(axis=1)
for k,group,ctrl in [('Senate',s,'S'),('House',h,'H')]:
 q=x.mid[group].diff()
 f['coverage'+k]=x.mid[group].notna().mean(axis=1)
 f['swing'+k]=q.mean(axis=1)
 f['dispersion'+k]=q.std(axis=1)
 for i in range(7,len(q)):
  window=q.iloc[max(1,i-13):i+1]
  corr=window.corr(min_periods=5).values
  r=corr[np.triu_indices(len(corr),1)]
  f.loc[q.index[i],'pair'+k]=np.nanmedian(r)
  f.loc[q.index[i],'control'+k]=window.corrwith(x.mid[ctrl].diff().reindex(window.index)).where(window.count()>=5).median()

grid=np.arange(91)/100
for dt,row in m.ffill().dropna().iterrows():
 y=factor(row[s].values/100,grid)*100
 error=np.sqrt(np.mean((y-row[b].values)**2,axis=1))
 rho=grid[error.argmin()]
 if dt.strftime('%b %d') in a['fit']:assert abs(a['fit'][dt.strftime('%b %d')]['rho']-rho)<1e-8
 f.loc[dt,'rho']=rho
 if dt.day%10==0:print(dt,rho,flush=True)
f.to_csv(root/'market.csv')
print('done')
