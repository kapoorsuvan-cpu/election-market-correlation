from pathlib import Path
import pandas as pd, numpy as np, json, re
from zoneinfo import ZoneInfo
from datetime import datetime, timedelta
zone=ZoneInfo('America/New_York')
days=pd.date_range('2026-08-01','2026-11-02')
def key(t):
    if t.startswith('KXHOUSERACE-DC'):return None
    if t.startswith('SENATE'): return 'KY' if t.startswith('SENATELA') else t[6:8]
    if t.startswith('KXSENATELA-26NOV'):return 'LA'
    if 'HOUSE' in t and t.endswith(('-26-D','-26-DEM')):
        m=re.fullmatch('(?:KX)?HOUSE(?:RACE-)?([A-Z]{2})(AL|[0-9]+)-26-D(?:EM)?',t)
        return m[1]+m[2].zfill(2)
    if t.startswith('CONTROL'):return t[7]
    if t.startswith('KXDSENATESEATS'):return 'seat'+t.split('-')[-1]
    if t.startswith('KXDHOUSESEATS'):return 'house'+t.split('-')[-1]
    if 'BALANCEPOWER' in t:return t.split('-')[-1]
    if 'COMBO' in t: return t.split('-')[0]
def quotes(period=1440,cache="cache"):
    rows=[]; tickers={}
    for f in sorted(Path(cache).glob(f'*-{period}.json')):
        t=f.name.rsplit('-',1)[0]; k=key(t)
        if not k:continue
        for c in json.loads(f.read_bytes())['candlesticks']:
            end=datetime.fromtimestamp(c['end_period_ts'],zone)
            date=(end-timedelta(seconds=1)).date() if period==1440 else end.astimezone(ZoneInfo('UTC')).replace(tzinfo=None)
            if str(date)[:10]<'2026-08-01':continue
            def close(field):
                d=c[field];return float(d.get('close') or d.get('close_dollars') or 'nan')
            b,a=close('yes_bid'),close('yes_ask')
            if not 0<b<=a<1:continue
            if k in tickers and tickers[k]!=t:raise ValueError((tickers[k],t))
            tickers[k]=t
            rows.append((date,k,b,a,(a+b)/2,float(c.get('volume') or c.get('volume_fp') or 0)/100))
    tab=pd.DataFrame(rows,columns=['date','key','bid','ask','mid','volume'])
    tab.date=pd.to_datetime(tab.date)
    idx=days if period==1440 else pd.date_range('2026-10-01 05:00','2026-11-03 05:00',freq='h')
    x=tab.pivot(index='date',columns='key').reindex(idx)*100
    return x,tickers
def races(tickers):
    return sorted(k for k,v in tickers.items() if 'SENATE' in v and len(k)==2),sorted(k for k in tickers if len(k)==4 and k[:2].isalpha() and (k[-2:].isdigit() or k.endswith('AL')))
if __name__=='__main__':
    x,t=quotes()
    s,h=races(t)
    print(s,len(s),len(h)); print(x.mid[s].dropna().index)
    print(x.mid[s].iloc[-1].sum(),x.mid[s].iloc[-1].isna().loc[lambda a:a].index)
    print(x.mid[['GA','NC','MI','ME','OH','TX','S','H']].diff().corr().round(2))
    print(x.mid[s].diff().corr().S if 'S' in s else x.mid[s].diff().corrwith(x.mid.S.diff()).sort_values().tail())
    print(x.mid.iloc[-1].filter(regex='^KX|^seat|^house'))
    print(x.mid[s].diff().count().min(),x.mid[h].diff().count().describe())
