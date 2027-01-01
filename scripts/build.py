"""Compile the one-page report from the cached API responses."""
from panel import *
from models import *
import math
def clean(v):
    if isinstance(v,dict):return {k:clean(x) for k,x in v.items()}
    if isinstance(v,(list,np.ndarray)):return [clean(x) for x in v]
    if isinstance(v,np.integer):return int(v)
    if isinstance(v,(float,np.floating)):return round(float(v),8) if math.isfinite(v) else None
    return v

def analyze():
    x,t=quotes()
    s,h=races(t)
    assert len(s)==35 and len(h)==426
    daily=x.mid
    hr,_=quotes(60)
    t1=tests(daily,s,'S')
    t2=tests(daily,h,'H')
    spread=x.ask.SD-x.bid.SD<=2
    robust=lag(daily.S.diff(),daily.SD.diff().where(spread&spread.shift()))
    stats={**t1,**t2}
    print('lag tests by chamber',[(len(a),sum(b[3]<.05 for b in a)) for group in [t1,t2] for a in [[b for row in group.values() for b in row[4:] if b]]])
    print('narrow spread',robust)
    for j in [2,3]:
        a=[t1[k][j][1] for k in s if t1[k][j][1]!=None]
        print('ADF',len(a),sum(q<.05 for q in a))
    fits=seat_fit(x,s)
    data=dict(s=s,h=h,t=t,p=daily[s+h+['S','H']].to_dict('list'),
        hourly=hr.mid[s+['S']].to_dict('list'),stats=stats,fit=fits,nn=network(daily),
        last=daily.iloc[-1].to_dict(),dates=days.strftime('%b %-d').tolist())
    assert len(fits)==9 and max(len(v['feasible']) for v in fits.values())==0
    Path('outputs/analysis.json').write_text(json.dumps(clean(data),allow_nan=False,separators=(',',':')))
if __name__=='__main__':analyze()
