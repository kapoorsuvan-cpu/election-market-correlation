"""Fit next-day state-level price changes across 35 Senate markets."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.neural_network import MLPRegressor

def panel(data):
    p=pd.DataFrame(data['p'],index=pd.date_range('2026-08-01','2026-11-02'))
    rows=[]
    for race in data['s']:
        price=p[race]
        x=pd.DataFrame(dict(level=price/100,change=price.diff(),control=p.S.diff(),house=p.H.diff(),risk=price*(100-price)/2500,target=price.diff().shift(-1)))
        x['race']=race
        x['date']=x.index
        rows.append(x)
    return pd.concat(rows).dropna().reset_index(drop=True)

def network(width,alpha,seed):
    return MLPRegressor(hidden_layer_sizes=(width,),activation='tanh',solver='adam',learning_rate_init=.003,batch_size=128,alpha=alpha,random_state=seed)

def tune(df,y,status):
    # Forecast origins precede their outcome dates by one day.
    options=[]
    for width in [4,12]:
        for alpha in [.1,1.0]:
            errors={i:[] for i in [10,30,60,100]}
            for start,end in [('2026-09-01','2026-09-15'),('2026-09-15','2026-10-01')]:
                target=df.date+pd.Timedelta(days=1)
                ix=target<start
                val=(target>=start)&(target<end)
                raw=df.drop(columns='date')
                X=StandardScaler().fit(raw[ix]).transform(raw)
                guesses={i:[] for i in errors}
                for seed in range(3):
                    net=network(width,alpha,seed)
                    for i in range(1,101):
                        net.partial_fit(X[ix],y[ix])
                        if i in guesses:guesses[i].append(net.predict(X[val]))
                    status(width,alpha,start,seed)
                for i in guesses:
                    errors[i].extend(abs(np.mean(guesses[i],axis=0)-y[val]))
            options.extend((float(np.mean(v)),width,alpha,k) for k,v in errors.items())
    return min(options)

def evaluate(data,features,progress=lambda *a:None,status=lambda *a:None):
    z=panel(data)
    base=['level','change','control','house','risk']
    train=z.date<'2026-09-30'
    y=z.target.to_numpy()
    result={'races':z.race.nunique(),'train':int(train.sum()),'test':int((~train).sum()),'days':z[~train].date.nunique(),'scores':{'No change':float(np.abs(y[~train]).mean())}}
    sets={'Market prices':base}
    if features is not None:
        z=z.merge(features,on=['date','race'],how='left',validate='one_to_one').fillna(0)
        assert np.array_equal(z.target,y)
        cols=['reddit','reddit_tone','tiktok','tiktok_tone']
        sets.update({'Prices + Reddit':base+cols[:2],'Prices + TikTok':base+cols[2:],'Prices + both':base+cols})
        result['matched']=[int(((z.reddit+z.tiktok>0)&i).sum()) for i in [train,~train]]
    result['tuning']={}
    for name,cols in sets.items():
        score,width,alpha,epochs=tune(z.loc[train,cols+['date']],y[train],lambda *a: status(name,*a))
        result['tuning'][name]=[score,width,alpha,epochs]
        X=StandardScaler().fit(z.loc[train,cols]).transform(z[cols])
        forecasts=[]
        for seed in range(10):
            model=network(width,alpha,seed)
            for epoch in range(epochs):
                model.partial_fit(X[train],y[train])
                rmse=np.sqrt(np.mean((model.predict(X[train])-y[train])**2))
                progress(name,seed,epoch,float(rmse),None,result)
            forecasts.append(model.predict(X[~train]))
        score=float(np.abs(np.mean(forecasts,axis=0)-y[~train]).mean())
        result['scores'][name]=score
        progress(name,seed,epoch,None,score,result)
    return result

if __name__=='__main__':
    data=json.loads(Path('outputs/analysis.json').read_text())
    features=pd.read_csv('outputs/social_features.csv',parse_dates=['date'])
    data['pool']=evaluate(data,features)
    Path('outputs/analysis.json').write_text(json.dumps(data,separators=(',',':'),allow_nan=False))
    print(data['pool'])
