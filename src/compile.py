from pathlib import Path
root=Path('src')
out=(root/'report.html').read_text()
for tag,path in [('CSS','src/style.css'),('JS','src/figures.js'),('DATA','analysis.json'),('VENUES','venues.json')]:
    out=out.replace('/*'+tag+'*/',Path(path).read_text())
Path('index.html').write_text(out)
