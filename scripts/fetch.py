"""Pull 2026 Kalshi market metadata and candles. Run from the project root."""
import json,time,datetime as dt,re,requests, pathlib
BASE='https://external-api.kalshi.com/trade-api/v2/'
cache=pathlib.Path('cache')
cache.mkdir(exist_ok=True)
s=requests.Session()
def read(name,url,**params):
    path=cache/(name+'.json')
    if path.exists():return json.loads(path.read_bytes())
    for i in range(6):
        time.sleep(.46)
        try:
            r=s.get(BASE+url,params=params,timeout=40)
            if r.status_code==404: return {}
            r.raise_for_status()
            data=r.json()
            assert not data.get('cursor'), 'Unexpected second page'
            path.write_bytes(r.content)
            return data
        except requests.RequestException as e:
            print(name,e,flush=True)
            time.sleep(2**i)
    raise RuntimeError(name)
states='AK AL AR CO DE FLS GA IA ID IL KS KY LA MA MD ME MI MN MS MT NC NE NH NJ NM OK OR OHS RI SC SD TN TX VA WV WY'.split()
def load():
    families=['CONTROLS','CONTROLH','KXDSENATESEATS','KXDHOUSESEATS','KXBALANCEPOWERCOMBO','KXBLUEWAVECOMBO','KXHOUSERACE']+['SENATE'+k for k in states]+['KXSENATE'+k for k in ('OK','LA','ID','AR','CO')]
    for family in families:
        for kind,pre in [('old','historical/'),('new','')]:
            for m in read(family+'-'+kind,pre+'markets',series_ticker=family,limit=1000).get('markets',[]):
                t=m['ticker']
                if family.startswith('KXSENATE') and t != 'KXSENATELA-26NOV-D': continue
                if re.search(r'(-26NOV-D$|-26-D$|-27-|27FEB|^CONTROL[SH]-2026-D$)',t):
                    yield family,pre,m
def candles(family,pre,m,period=1440):
    t=m['ticker']
    url=(pre or f'series/{family}/')+f'markets/{t}/candlesticks'
    def unix(day):
        return int(dt.datetime.fromisoformat(day+'T00:00:00+00:00').timestamp())
    data=read(f'{t}-{period}',url,period_interval=period,start_ts=unix('2026-01-01' if period==1440 else '2026-10-01'),end_ts=unix('2026-11-03')+5*3600)
    c=data.get('candlesticks',[])
    print(t,period,len(c),flush=True)
    return c
if __name__=='__main__':
    markets=list(load())
    for a in sorted(markets,key=lambda a:(a[0]=='KXHOUSERACE',-float(a[2]['volume_fp']))):
        candles(*a)
