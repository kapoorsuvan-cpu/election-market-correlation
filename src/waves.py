from fetch import *
def waves():
    for f in ['KXBLUETRICKLECOMBO','KXBLUETSUNAMICOMBO','KXMEGATSUNAMICOMBO','KXBLUEWAVE08COMBO']:
        for kind,p in [('old','historical/'),('new','')]:
            for m in read(f+'-'+kind,p+'markets',series_ticker=f,limit=1000)['markets']:
                if '27' in m['ticker'] or '26' in m['ticker']:
                    yield f,p,m
if __name__=='__main__':
    for a in waves():
        print(a[2]['rules_primary'])
        candles(*a)
