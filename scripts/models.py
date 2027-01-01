"""Descriptive and predictive estimates. Prices in percentage points."""
import numpy as np, pandas as pd
from scipy.special import ndtr, ndtri, roots_hermitenorm
from statsmodels.tsa.stattools import adfuller
from statsmodels.stats.multitest import multipletests
from statsmodels.api import OLS, add_constant
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

def adf(x):
    # Select the longest unbroken run to avoid concatenating gaps.
    a=max((g.dropna() for _,g in x.groupby(x.isna().cumsum())),key=len)
    if len(a)<30 or a.nunique()<4:return [len(a),None]
    return [len(a),adfuller(a,regression='c',maxlag=1,autolag=None,result_object=False)[1]]

def lag(y,x):
    # Restricted model only includes the lagged target and intercept.
    z=pd.concat([y,y.shift(),x.shift()],axis=1).dropna()
    if len(z)<30 or z.nunique().min()<3:return None
    model=OLS(z.iloc[:,0].values,add_constant(z.iloc[:,1:].values)).fit(cov_type='HAC',cov_kwds={'maxlags':3},use_t=True)
    return [len(z),model.params[2],model.pvalues[2]]
def tests(p,races,ctrl):
    result={}
    d=p.diff()
    for k in races+[ctrl]:
        result[k]=[d[k].count(),d[k].std(),adf(p[k]),adf(d[k])]
        if k!=ctrl:result[k].extend([lag(d[ctrl],d[k]),lag(d[k],d[ctrl])])
    rows=[a for r in result.values() for a in r[4:] if a is not None]
    for a,q in zip(rows,multipletests([a[2] for a in rows],method='fdr_bh')[1]):a.append(q)
    return result

def factor(p,rho,offset=34):
    """Gaussian common factor, conditional Poisson binomial recursion."""
    z,w=roots_hermitenorm(768)
    w/=w.sum()
    q=ndtr((ndtri(p)[None,None,:]-np.sqrt(rho[:,None,None])*z[None,:,None])/np.sqrt(1-rho[:,None,None]))
    f=np.zeros((*q.shape[:2],len(p)+1))
    f[:,:,0]=1
    for i in range(len(p)):
        a=q[:,:,i,None]
        f[:,:,1:i+2]=f[:,:,1:i+2]*(1-a)+f[:,:,:i+1]*a
        f[:,:,0]*=1-a[:,:,0]
    dist=np.einsum('ijk,j->ik',f,w)
    assert np.allclose(dist.sum(1),1)
    left=45-offset
    return np.column_stack([dist[:,:left].sum(1),dist[:,left:left+8],dist[:,left+8:].sum(1)])
def seat_fit(panel,sen):
    seats=['seatBELOW45']+['seat'+str(i) for i in range(45,53)]+['seatABOVE52']
    grid=np.arange(0,0.901,.01)
    results={}
    for t,row in panel.mid[sen+seats].dropna().iterrows():
        p=row[sen].values/100
        b=panel.bid.loc[t,seats].values
        a=panel.ask.loc[t,seats].values
        m=row[seats].values
        fit=factor(p,grid)*100
        rmse=np.sqrt(np.mean((fit-m)**2,axis=1))
        i=rmse.argmin()
        alt=factor(p,grid,offset=35)*100
        score=lambda x: ((x.cumsum()[:-1]/100)**2).sum() # actual outcome in highest bin
        results[t.strftime('%b %d')]=dict(ind=fit[0],model=fit[i],market=m,rho=grid[i],err=rmse[i],base=rmse[0],
            feasible=grid[((fit>=b)&(fit<=a)).all(axis=1)],sensitivity=grid[np.mean((alt-m)**2,axis=1).argmin()],
            implied=grid[np.abs(fit-m).argmin(axis=0)],bounds=[b,a],expected=p.sum()+34,score=[score(fit[0]),score(fit[i])])
    return results

def messages():
    import pathlib,requests
    for name in ['items.csv.gz','labels.csv.gz','candidates.csv']:
        f=pathlib.Path('cache')/name
        if not f.exists():
            r=requests.get('https://raw.githubusercontent.com/OliverBarbeau/midterm-messaging-2026-data/main/'+name,timeout=60)
            r.raise_for_status()
            f.write_bytes(r.content)
    it=pd.read_csv('cache/items.csv.gz',low_memory=False)
    labels=pd.read_csv('cache/labels.csv.gz',usecols=['item_id','tone'])
    posts=it[(it.office=='senate')&it.channel.isin(['x','youtube'])&it.published_at.between('2026-08-01','2026-11-02')].merge(labels,on='item_id',validate='one_to_one')
    posts['val']=posts.tone.map({'attack':-1,'contrast':0,'promote':1,'none':0})
    posts=posts.dropna(subset=['val'])
    # Average transcript chunks within uploads before averaging uploads within days.
    videos=posts[posts.channel=='youtube']
    clips=videos.groupby(['published_at','native_id']).val.mean()
    assert len(clips)==videos.native_id.nunique()
    video=clips.groupby(level=0).agg(['mean','size']).add_suffix('_video')
    coverage=dict(videos=len(clips),channels=videos.candidate_id.nunique(),videoDays=len(video))
    posts=posts[posts.channel=='x']
    day=posts.groupby('published_at').val.agg(['mean','size'])
    news=pd.read_csv('outputs/headlines.csv')
    news=news[news.date>='2026-08-01']
    frame=day.join(news.groupby('date').tone.agg(['mean','size']),how='outer',rsuffix='_news')
    frame=frame.join(video,how='outer')
    frame.index=pd.to_datetime(frame.index)
    return frame,posts.candidate_id.nunique(),len(posts),len(news),coverage
def network(p):
    features,accounts,n,news,coverage=messages()
    # Predict t+1 after close t. Delay all text feeds one calendar day.
    sent=features.reindex(p.index)
    d=p.diff()
    market=pd.DataFrame({'change':d.S,'other':d.H,'week':d.S.rolling(7).mean(),'level':p.S})
    X=market.join(sent.fillna(0).shift()).dropna().iloc[:-1]
    y=d.S.shift(-1).loc[X.index]
    train=X.index<'2026-09-30'
    yt=y[~train].to_numpy()
    preds=[np.zeros_like(yt)]
    base=list(market.columns)
    video=['mean_video','size_video']
    original=[k for k in X if k not in video]
    for sub in [base,original,base+video,list(X.columns)]:
        test=[]
        for seed in range(10):
            net=make_pipeline(StandardScaler(),MLPRegressor(hidden_layer_sizes=(4,),activation='tanh',solver='lbfgs',alpha=10,random_state=seed,max_iter=1200))
            net.fit(X.loc[train,sub],y[train])
            test.append(net.predict(X.loc[~train,sub]))
        preds.append(np.mean(test,axis=0))
    return dict(**coverage,videoTone=sent.mean_video.to_numpy(),forecasts=preds[1:],accounts=accounts,posts=n,news=news,train=train.sum(),test=len(yt),
        mae=[np.mean(abs(a-yt)) for a in preds],obs=yt,pred=preds[-1],newsdays=sent['mean_news'].count(),
        tone=sent['mean'].to_numpy(),press=sent.mean_news.to_numpy(),counts=sent['size'].to_numpy())
