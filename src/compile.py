import json
from datetime import date
from pathlib import Path
root=Path('src')
out=(root/'report.html').read_text()
for tag,path in [('CSS','src/style.css'),('JS','src/figures.js'),('DATA','analysis.json'),('VENUES','venues.json')]:
    content=Path(path).read_text()
    if tag=='DATA':
        data=json.loads(content)
        data.pop('pool',None)
        rows=json.loads(Path('coherence.json').read_text())['1440']['complete']
        assert len(rows)==len(data['fit'])
        for row in rows:
            day=date.fromisoformat(row['date'][:10]).strftime('%b %d')
            fit=data['fit'][day]
            assert abs(sum(fit['bounds'][0])-row['bid'])<1e-7
            assert row['minimal'] and row['pair']
            fit['close']=row['date'][:10]
            fit['consistent']=row['status']=='pass'
        data['extra']=json.loads(Path('extensions.json').read_text())
        content=json.dumps(data,separators=(',',':'),allow_nan=False)
    out=out.replace('/*'+tag+'*/',content)
Path('index.html').write_text(out)
