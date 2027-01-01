from pathlib import Path
import pandas as pd, json, contextlib, io
from news import getnews
from models import messages
out=Path('cache/embeddings')
items=pd.read_csv('cache/items.csv.gz',low_memory=False)
items=items[(items.office=='senate')&items.published_at.between('2026-08-01','2026-11-02')]
labels=pd.read_csv('cache/labels.csv.gz',usecols=['item_id','tone'])
videos=set(labels.loc[labels.tone.isin(['attack','contrast','promote','none']),'item_id'])
rows=[]
for src in ['youtube','bluesky']:
 z=items[items.channel==src].merge(pd.read_csv(out/(src+'.csv.gz')),on='item_id',validate='one_to_one')
 if src=='youtube':z=z[z.item_id.isin(videos)]
 assert z.text.notna().all()
 print(src,len(z),z.native_id.nunique(),z.published_at.nunique())
 for r in z.itertuples():rows.append((src,r.published_at,r.native_id,r.text))
assert len(list(Path('cache').glob('g*.html')))==53
with contextlib.redirect_stdout(io.StringIO()):news=getnews()
h=pd.read_csv('outputs/headlines.csv')
for r in h[h.date>='2026-08-01'].itertuples():
 assert news[r.url][0]==r.date
 rows.append(('news',r.date,r.url,news[r.url][1]))
print('total',len(rows))
json.dump(rows,open(out/'texts.json','w'))
messages()[0].to_csv(out/'original.csv')
