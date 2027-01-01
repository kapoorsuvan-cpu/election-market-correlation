"""Verify a clean offline rebuild from only the published files."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def test_report():
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        shutil.copy(ROOT / 'index.html', work)
        shutil.copytree(ROOT / 'site', work / 'site')
        shutil.copytree(ROOT / 'outputs', work / 'outputs',
                        ignore=shutil.ignore_patterns('analysis.json', 'venues.json', 'headlines.csv'))
        for script in ('snapshot.py', 'compile.py'):
            subprocess.run([sys.executable, ROOT / 'scripts' / script], cwd=work, check=True)
        assert (work / 'index.html').read_bytes() == (ROOT / 'index.html').read_bytes()


if __name__ == '__main__':
    test_report()
    print('Offline rebuild matches the published report.')
