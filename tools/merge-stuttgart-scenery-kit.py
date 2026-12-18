"""Merge exported model dictionaries into the existing Stuttgart scenery kit.

Usage: python tools/merge-stuttgart-scenery-kit.py /tmp/u12-reusable-models.json
"""
import gzip
import json
import sys
from pathlib import Path

kit = Path('public/data/scenery/stuttgart-kit.json.gz')
with gzip.open(kit, 'rt') as stream:
    data = json.load(stream)
for path in sys.argv[1:]:
    data.update(json.loads(Path(path).read_text()))
with kit.open('wb') as stream, gzip.GzipFile(fileobj=stream, mode='wb', mtime=0) as output:
    output.write(json.dumps(data, separators=(',', ':')).encode())
