import csv
from fetch import *
def supplements():
    if not (cache/'candidates.csv').exists():
        r=requests.get('https://raw.githubusercontent.com/OliverBarbeau/midterm-messaging-2026-data/main/candidates.csv',timeout=60)
        r.raise_for_status()
        (cache/'candidates.csv').write_bytes(r.content)
    for row in csv.DictReader(open(cache/'candidates.csv')):
        if row['office']!='house' or row['party']!='D':continue
        t=row['kalshi_market']
        for pre in ['historical/','']:
            m=read(t+'-meta',pre+'markets/'+t).get('market')
            if m:
                yield t.split('-')[0],pre,m
                break
if __name__=='__main__':
    for a in load():
        if a[0]=='KXHOUSERACE':continue
        candles(*a)
        if 'DHOUSE' not in a[0]: candles(*a,period=60)
    for a in supplements():
        candles(*a)
