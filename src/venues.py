"""Small matched comparison, independent of the Kalshi seat-count fit."""
import csv,requests,json,time,re
from pathlib import Path
import pandas as pd,numpy as np
from panel import days,zone,quotes
cache=Path('cache')
http=requests.Session()
def get(path,url,**params):
    file=cache/path
    if not file.exists():
        time.sleep(.25)
        response=http.get(url,params=params,timeout=35)
        response.raise_for_status()
        file.write_bytes(response.content)
    return file
def series(k,slug):
    data=json.loads(get(slug+'.json','https://gamma-api.polymarket.com/events/slug/'+slug).read_bytes())
    market=next(m for m in data['markets'] if 'democrat' in m['question'].lower() and '2026' in m['question'])
    print(k,market['question'],flush=True)
    token=json.loads(market['clobTokenIds'])[json.loads(market['outcomes']).index('Yes')]
    prices={}
    # Last hourly observation stamped strictly before midnight Eastern.
    hours=(days+pd.Timedelta(days=1)).tz_localize(zone)-pd.Timedelta(hours=1)
    start=int(hours[0].timestamp())-3600
    stop=int(hours[-1].timestamp())+3600
    while start<stop:
        end=min(start+14*86400,stop)
        d=json.loads(get(f'poly-{k}-{start}.json','https://data-api.polymarket.com/v2/prices-history',tokenId=token,bucketSeconds=3600,start=start,end=end,limit=1000).read_bytes())
        assert not d['pagination']['has_more']
        for a in d['data']:
            if a['resolution_seconds']==3600:prices[a['timestamp']]=a['price']*100
        start=end
    return [prices.get(int(h.timestamp())) for h in hours]
def run():
    f=get('novig.csv','https://data.novig.com/reporting/trade-data/2026-11-02/markets.csv')
    rows=0
    with open(f) as stream:
        for m in csv.DictReader(stream):
            assert not re.search('senate|congress|election|midterm',m['reportTicker'],re.I)
            rows+=1
    print('Novig',rows)
    slugs={'S':'which-party-will-win-the-senate-in-2026',**{k:v+'-senate-election-winner' for k,v in zip(['ME','TX','GA','NC','MI','OH'],['maine','texas','georgia','north-carolina','michigan','ohio'])}}
    data={}
    for k,slug in slugs.items():
        try:data[k]=series(k,slug)
        except (requests.HTTPError,StopIteration) as e:print(k,e)
    p=pd.DataFrame(data,dtype=float)
    hours=((days+pd.Timedelta(days=1)).tz_localize(zone)-pd.Timedelta(hours=1)).tz_convert('UTC').tz_localize(None)
    kal=quotes(60)[0].mid.reindex(hours)[p.columns].reset_index(drop=True)
    print('counts',p.count().to_dict(),p.tail(1))
    common=p.notna()&kal.notna()
    p=p.where(common);kal=kal.where(common)
    out={}
    for k in p:
        z=pd.concat([kal[k],p[k],kal.S,p.S],axis=1).diff().dropna()
        out[k]=[int(common[k].sum()),len(z),z.iloc[:,0].corr(z.iloc[:,1]),(kal[k]-p[k]).abs().mean(),z.iloc[:,0].corr(z.iloc[:,2]),z.iloc[:,1].corr(z.iloc[:,3])]
        print(k,np.round(out[k],3))
    medians=[]
    for df in [kal,p]:
        r=df.drop(columns='S').diff().corr()
        medians.append(np.median(r.values[np.triu_indices(len(r),1)]))
    print('medians',medians)
    Path('venues.json').write_text(json.dumps({'stats':out,'slugs':slugs,'prices':{k:v[-33:] for k,v in data.items()},'kalshi':{k:[None if pd.isna(v) else v for v in kal[k].tail(33)] for k in kal},'medians':medians},allow_nan=False))
if __name__=='__main__':run()
