"""Aggregate free state-level searches. Only derived state-day features are published."""
import re,json
from pathlib import Path
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import pandas as pd
states=dict(zip('TX ME MI OH GA NC AK IA KS MS SC FL MN NH NE NJ VA MT KY LA CO TN IL OK AL'.split(),
'Texas|Maine|Michigan|Ohio|Georgia|North Carolina|Alaska|Iowa|Kansas|Mississippi|South Carolina|Florida|Minnesota|New Hampshire|Nebraska|New Jersey|Virginia|Montana|Kentucky|Louisiana|Colorado|Tennessee|Illinois|Oklahoma|Alabama'.split('|')))
def aggregate(root):
    scorer=SentimentIntensityAnalyzer()
    frames=[];meta={}
    for site,field in [('reddit','posts'),('tiktok','videos')]:
        seen=set();texts=set();rows=[];total=0;eligible=set()
        for f in sorted(root.glob(site+'-*.json')):
            result=json.loads(f.read_text())
            name=result['query'].split(' Senate race')[0]
            race=next(k for k,v in states.items() if v==name)
            for item in result[field]:
                total+=1
                day=datetime.fromisoformat(item['postedAt']).astimezone(ZoneInfo('America/New_York')).date()
                if not '2026-08-01'<=day.isoformat()<='2026-11-02':continue
                eligible.add(item['id'])
                text=(item.get('title','')+' '+(item.get('text') or '')).strip()
                text=re.sub(r'https?://\S+','',text)
                key=re.sub('[^a-z0-9]','',text.lower())
                if item['id'] in seen or key in texts:continue
                if 'senat' not in key or name.replace(' ','').lower() not in key:continue
                seen.add(item['id']);texts.add(key)
                # Date here is the forecast origin. Use prior-day content only.
                rows.append((race,day+timedelta(days=1),scorer.polarity_scores(text)['compound']))
        x=pd.DataFrame(rows,columns=['race','date','tone'])
        agg=x.groupby(['race','date']).tone.agg(['size','mean'])
        agg.columns=[site,site+'_tone']
        frames.append(agg)
        meta[site]=dict(raw=total,inWindow=len(eligible),kept=len(rows),days=x.date.nunique(),races=x.race.nunique())
    print(meta)
    pd.concat(frames,axis=1).fillna(0).sort_index().to_csv('outputs/social_features.csv')
if __name__=='__main__':aggregate(Path('social'))
