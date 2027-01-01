import json
from pathlib import Path
root=Path('src')
out=(root/'report.html').read_text()
for tag,path in [('CSS','src/style.css'),('JS','src/figures.js'),('DATA','analysis.json'),('VENUES','venues.json')]:
    content=Path(path).read_text()
    if tag=='DATA':
        data=json.loads(content)
        data.pop('pool',None)
        data['extra']=json.loads(Path('extensions.json').read_text())
        content=json.dumps(data,separators=(',',':'),allow_nan=False)
    out=out.replace('/*'+tag+'*/',content)
Path('index.html').write_text(out)
