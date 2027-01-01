import csv
import json
from datetime import date
from pathlib import Path
root=Path('site')
out=(root/'report.html').read_text()
for tag,path in [('CSS','site/style.css'),('JS','site/figures.js'),('DATA','outputs/analysis.json'),('VENUES','outputs/venues.json')]:
    content=Path(path).read_text()
    if tag=='DATA':
        data=json.loads(content)
        data.pop('pool',None)
        with open('outputs/embedding_scores.csv') as f:
            scores=list(csv.DictReader(f))
        assert len(scores)==9
        nn=data['nn']
        for field,path,metric in [('fixed','outputs/forecasts.csv','Test MAE'),('weekly','outputs/weekly.csv','Weekly MAE')]:
            with open(path) as f:
                daily=list(csv.DictReader(f))
            assert len(daily)==nn['test']
            assert [date.fromisoformat(r['Target date']).strftime('%b %-d') for r in daily]==data['dates'][-nn['test']:]
            assert all(abs(float(r['Actual'])-v)<1e-7 for r,v in zip(daily,nn['obs']))
            nn[field]=[]
            for i,row in enumerate(scores):
                preds=[float(r[row['Model']]) for r in daily]
                mae=sum(abs(a-b) for a,b in zip(preds,nn['obs']))/len(preds)
                assert abs(mae-float(row[metric]))<1e-7
                if field=='fixed' and 1<=i<=4:
                    assert max(abs(a-b) for a,b in zip(preds,nn['forecasts'][i-1]))<1e-5
                nn[field].append(dict(pred=preds,mae=mae))
        with open('outputs/market_scores.csv') as f:
            checks={r['Added features']:r for r in csv.DictReader(f) if r['Baseline']=='Embeddings'}
        with open('outputs/market_forecasts.csv') as f:
            runs=list(csv.DictReader(f))
        assert [r['Target date'] for r in runs]==[r['Target date'] for r in daily]
        for key in ['Individual prices','All']:
            for mode in ['Fixed','Weekly']:
                preds=[float(r['Embeddings / '+key+' / '+mode]) for r in runs]
                mae=sum(abs(a-b) for a,b in zip(preds,nn['obs']))/len(preds)
                assert abs(mae-float(checks[key][mode+' MAE']))<1e-7
                nn[mode.lower()].append(dict(pred=preds,mae=mae))
        rows=json.loads(Path('outputs/coherence.json').read_text())['1440']['complete']
        assert len(rows)==len(data['fit'])
        for row in rows:
            day=date.fromisoformat(row['date'][:10]).strftime('%b %d')
            fit=data['fit'][day]
            assert abs(sum(fit['bounds'][0])-row['bid'])<1e-7
            assert row['minimal'] and row['pair']
            fit['close']=row['date'][:10]
            fit['consistent']=row['status']=='pass'
        data['extra']=json.loads(Path('outputs/extensions.json').read_text())
        content=json.dumps(data,separators=(',',':'),allow_nan=False)
    out=out.replace('/*'+tag+'*/',content)
Path('index.html').write_text(out)
