"""Run from the repository root after encoding the source texts."""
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
def preds(cols,srcs,k,tr,te,seeds):
 z=X[cols].values
 for src in srcs:
  v=features[src]
  mask=np.isfinite(v).all(axis=1)
  pc=PCA(n_components=k,svd_solver='full').fit(v[tr&mask])
  z=np.column_stack((z,pc.transform(np.where(mask[:,None],v,pc.mean_))))
 z=StandardScaler().fit(z[tr]).transform(z)
 return np.array([MLPRegressor(hidden_layer_sizes=(4,),activation='tanh',solver='lbfgs',alpha=10,random_state=seed,max_iter=1200).fit(z[tr],y[tr]).predict(z[te]) for seed in seeds])
models={'Prices':(base,[]),'X + news':(full[:-2],[]),'YouTube':(video,[]),'All tone':(full,[]),
 'YouTube + transcript vectors':(video,['youtube']),
 'All tone + transcript and headline vectors':(full,['youtube','news']),
 'Prices + all vectors':(base,['youtube','news','bluesky']),
 'All tone + all vectors':(full,['youtube','news','bluesky'])}
def err(guess,obs):return np.mean(abs(guess-obs))
scores={};selection={}
for name,(cols,sources) in models.items():
 options={}
 for k in ([1,2,4] if sources else [0]):
  loss=[]
  for start,end in [('2026-09-01','2026-09-15'),('2026-09-15','2026-10-01')]:
   tr=dates<start;te=(dates>=start)&(dates<end)
   val=preds(cols,sources,k,tr,te,range(10)).mean(0)
   loss.extend(abs(val-y[te]))
  options[k]=np.mean(loss)
 k=min(options,key=options.get)
 scores[name]=options[k];selection[name]=k
 print(name,'September',options,flush=True)
winner=min(list(models)[4:],key=scores.get)
print('selected before October scoring',winner,flush=True)
test=y[~train]
est={'No change':np.zeros_like(test)}
replicas={}
for i,(name,(cols,sources)) in enumerate(models.items()):
 replicas[name]=preds(cols,sources,selection[name],train,~train,range(30)).reshape(3,10,-1).mean(1)
 est[name]=replicas[name][0]
 if i<4:np.testing.assert_allclose(est[name],a['nn']['forecasts'][i],atol=1e-5)
df=pd.DataFrame(est,index=dates[~train])
df['Actual']=test
df.to_csv('outputs/forecasts.csv',index_label='Target date')
weekly={'No change':np.zeros_like(test)}
for name,(cols,sources) in models.items():
 guesses=[]
 for i in range(int(train.sum()),len(y),7):
  tr=np.arange(len(y))<i
  te=(np.arange(len(y))>=i)&(np.arange(len(y))<i+7)
  guesses.extend(preds(cols,sources,selection[name],tr,te,range(10)).mean(0))
 weekly[name]=np.array(guesses)
wd=pd.DataFrame(weekly,index=dates[~train])
wd['Actual']=test
wd.to_csv('outputs/weekly.csv',index_label='Target date')
rows=[]
for name,pred in est.items():
 delta=abs(pred-test)-abs(est['YouTube']-test)
 rng=np.random.default_rng(24)
 idx=(rng.integers(0,len(test),(10000,9,1))+np.arange(4))%len(test)
 ci=np.percentile(delta[idx.reshape(10000,-1)[:,:len(test)]].mean(1),[2.5,97.5])
 rows.append([name,selection.get(name,0),scores.get(name,np.mean(abs(y[(dates>='2026-09-01')&train]))),err(pred,test),np.mean((pred-test)**2)**.5,err(pred[:16],test[:16]),err(pred[16:],test[16:]),*ci,*[err(x,test) for x in replicas.get(name,[pred]*3)[1:]]])
out=pd.DataFrame(rows,columns=['Model','PCs per source','September MAE','Test MAE','Test RMSE','Oct 1–16','Oct 17–Nov 2','Delta lower','Delta upper','MAE seeds 10–19','MAE seeds 20–29'])
out['Weekly MAE']=[err(weekly[name],test) for name in est]
out.to_csv('outputs/embedding_scores.csv',index=False)
print(out.round(5).to_string(index=False))
