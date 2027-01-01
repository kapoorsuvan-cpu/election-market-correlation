"""Extract the two JSON objects serialized into the original standalone page."""
from pathlib import Path
import json
page=Path('index.html').read_text()
data,venues=page.split('<script>const D=',1)[1].split(';</script>',1)[0].split(',V=',1)
for name,v in [('analysis',data),('venues',venues)]:
    json.loads(v)
    Path('outputs',name+'.json').write_text(v)
