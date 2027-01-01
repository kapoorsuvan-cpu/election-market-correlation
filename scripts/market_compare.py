"""Run from the repository root after embed_compare.py and market_features.py."""
import json
import numpy as np, pandas as pd
from pathlib import Path
from sklearn.preprocessing import StandardScaler
from sklearn.neural_network import MLPRegressor
from sklearn.decomposition import PCA
from threadpoolctl import threadpool_limits
threadpool_limits(limits=1)
root=Path('cache/embeddings')
a=json.load(open('outputs/analysis.json'))
p=pd.DataFrame(a['p'],index=pd.date_range('2026-08-01','2026-11-02'))
d=p.diff()
market=pd.DataFrame({'change':d.S,'other':d.H,'week':d.S.rolling(7).mean(),'level':p.S})
sent=pd.read_csv(root/'original.csv',index_col=0,parse_dates=True).reindex(p.index)
X=market.join(sent.fillna(0).shift()).dropna().iloc[:-1]
y=d.S.shift(-1).loc[X.index].values
dates=X.index+pd.Timedelta(days=1)
train=dates<'2026-10-01'
np.testing.assert_allclose(y[~train],a['nn']['obs'],atol=1e-7)
base=list(market.columns);video=base+['mean_video','size_video'];full=list(X)
raw=pd.DataFrame([r[:3] for r in json.load(open(root/'texts.json'))],columns=['src','day','id'])
raw.day=pd.to_datetime(raw.day)
vec=pd.DataFrame(np.load(root/'vectors.npy'))
assert len(raw)==len(vec)
features={}
for src,sub in raw.groupby('src'):
 daily=vec.loc[sub.index].groupby([sub.day,sub.id]).mean().groupby(level=0).mean()
 features[src]=daily.reindex(p.index).shift().loc[X.index].values
print('train/test',train.sum(),sum(~train),list(X),flush=True)
from functools import lru_cache
root=Path('cache/market')
f=pd.read_csv(root/'market.csv',index_col=0,parse_dates=True).loc[X.index]
assert f.rho.notna().all()
s,h=a['s'],a['h']
def race(g):
 return np.column_stack([p[g].ffill(limit=3).loc[X.index].values,d[g].loc[X.index].values])
corr=[]
for dt in X.index:
 w=d.loc[:dt,s].tail(14).corr(min_periods=5).values
 corr.append(w[np.triu_indices(len(s),1)])
blocks={'Senate races':race(s),'House races':race(h),'Matrix':np.array(corr)}
for key,prefix in [('Volume','volume'),('Spreads','spread'),('Rolling','pair|control'),('Breadth','swing|dispersion|coverage')]:
 blocks[key]=f.filter(regex='^('+prefix+')').values
blocks['Implied']=f[['rho','age']].values
blocks['Recent implied']=np.c_[f.rho.where(f.age<=3),f.age<=3]
for src in features:blocks[src]=features[src]
text=('youtube','news','bluesky')
variants={'Prices':(base,(),0),'Embeddings':(base,text,1),'Tone and embeddings':(full,text,4)}
all_keys=('Senate races','House races','Matrix','Rolling','Volume','Spreads','Breadth','Implied')
sets={'Current':(), 'All':all_keys,'No implied':all_keys[:-1],'Recent implied':all_keys[:-1]+('Recent implied',),
      'Individual prices':all_keys[:2]+('Breadth',),'Correlations':('Matrix','Rolling'), 'Implied only':('Implied',),'Volume only':('Volume',),'Spreads only':('Spreads',),'Trading activity':('Spreads','Volume')}
@lru_cache(None)
def transform(key,n,k):
 v=blocks[key];tr=v[:n]
 mask=np.isfinite(tr)
 mu=np.nansum(tr,axis=0)/np.maximum(1,mask.sum(0))
 z=np.where(np.isfinite(v),v,mu)
 if key in text:
  pc=PCA(n_components=k,svd_solver='full').fit(tr[mask.all(1)])
  return pc.transform(z)
 if key in ['Senate races','House races','Matrix']:
  z=StandardScaler().fit(z[:n]).transform(z)
  return PCA(n_components=2,svd_solver='full').fit(z[:n]).transform(z)
 return z
def predict(name,keys,n,end,seeds=10):
 cols,sources,k=variants[name]
 z=np.column_stack([X[cols].values]+[transform(src,n,k) for src in sources+keys])
 z=StandardScaler().fit(z[:n]).transform(z)
 return np.array([MLPRegressor(hidden_layer_sizes=(4,),activation='tanh',solver='lbfgs',alpha=10,random_state=seed,max_iter=1200).fit(z[:n],y[:n]).predict(z[n:end]) for seed in range(seeds)]).reshape(-1,10,end-n).mean(axis=1)
blocks['Coverage']=f.filter(regex='^coverage').values
blocks['Moves']=f.filter(regex='^swing|^dispersion').values
# Follow-up checks on the race-price block after inspecting initial results.
sets.update({'Prices without coverage':('Senate races','House races','Moves'),'Coverage only':('Coverage',),'Senate alone':('Senate races',),'House alone':('House races',),'Moves only':('Moves',),'Prices without summaries':('Senate races','House races')})
val={}
for name in variants:
 for key,keys in sets.items():
  v=np.concatenate([predict(name,keys,n,e)[0] for n,e in [(23,37),(37,53)]])
  val[name,key]=abs(v-y[23:53]).mean()
print('September ranking',sorted(val,key=val.get)[:5],flush=True)
obs=y[53:];actual=pd.DataFrame({'Actual':obs},index=dates[53:])
pub=['Prices','Prices + all vectors','All tone + all vectors']
rows=[]
for ix,name in enumerate(variants):
 for key,keys in sets.items():
  fixed=predict(name,keys,53,len(y),30)
  weekly=np.concatenate([predict(name,keys,i,min(i+7,len(y)))[0] for i in range(53,len(y),7)])
  if key=='Current':
   for path,pred in [('outputs/forecasts.csv',fixed[0]),('outputs/weekly.csv',weekly)]:
    ref=pd.read_csv(path)
    np.testing.assert_allclose(ref[pub[ix]],pred,atol=1e-5)
   base_f,base_w=fixed[0],weekly
  labs=[name,key,val[name,key]]
  for label,pred,comp in [('Fixed',fixed[0],base_f),('Weekly',weekly,base_w)]:
   actual[' / '.join([name,key,label])]=pred
   diff=abs(pred-obs)-abs(comp-obs)
   idx=(np.random.default_rng(24).integers(0,33,(10000,9,1))+np.arange(4))%33
   ci=np.percentile(diff[idx.reshape(10000,-1)[:,:33]].mean(1),[2.5,97.5])
   labs.extend([abs(pred-obs).mean(),np.mean((pred-obs)**2)**.5,diff.mean(),*ci])
  rows.append(labs+list(np.abs(fixed[1:]-obs).mean(1)))
 print('completed',name,flush=True)
tab=pd.DataFrame(rows,columns=['Baseline','Added features','September MAE']+[label+' '+field for label in ['Fixed','Weekly'] for field in ['MAE','RMSE','delta','lower','upper']]+['Fixed MAE seeds 10-19','Fixed MAE seeds 20-29'])
tab.to_csv('outputs/market_scores.csv',index=False)
actual.to_csv(root/'predictions_full.csv',index_label='Target date')
display=['Embeddings / '+key+' / '+mode for key in ['Individual prices','All'] for mode in ['Fixed','Weekly']]
actual[['Actual']+display].to_csv('outputs/market_forecasts.csv',index_label='Target date')
print(tab.iloc[:,[0,1,2,3,8]].round(4).to_string(index=False))
