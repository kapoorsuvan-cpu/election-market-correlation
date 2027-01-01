"""Build a link and tone index from public Guardian midterm archive pages."""
import pathlib, requests, time, re, csv
from bs4 import BeautifulSoup
from datetime import datetime
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from urllib.parse import urljoin
cache=pathlib.Path('cache')
cache.mkdir(exist_ok=True)
s=requests.Session()
def page(url,name):
    f=cache/name
    if not f.exists():
        time.sleep(.7)
        r=s.get(url,timeout=25)
        r.raise_for_status()
        f.write_bytes(r.content)
    return BeautifulSoup(f.read_bytes(),'html.parser')
def getnews():
    seen={}
    for i in range(1,54):
        u='https://www.theguardian.com/us-news/us-midterm-elections-2026?page='+str(i)
        doc=page(u,'g'+str(i)+'.html')
        for a in doc.select('a[aria-label][href]'):
            url=urljoin(u,a['href'])
            m=re.search(r'/2026/([a-z]{3})/(\d+)/',url)
            if not m or not a.find_parent('li') or not a.find_parent('li').select_one('h3'): continue
            date=datetime.strptime('2026 '+m[1]+' '+m[2],'%Y %b %d').date().isoformat()
            if date>'2026-11-02':continue
            seen[url]=(date,a['aria-label'])
        print(i,len(seen),flush=True)
    return seen
if __name__=='__main__':
    v=SentimentIntensityAnalyzer()
    news=getnews()
    with open('outputs/headlines.csv','w') as f:
        w=csv.writer(f)
        w.writerow(['date','url','tone'])
        for url,(date,title) in sorted(news.items(),key=lambda p:p[1][0]):
            w.writerow([date,url,v.polarity_scores(title)['compound']])
