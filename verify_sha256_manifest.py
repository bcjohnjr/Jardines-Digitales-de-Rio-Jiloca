#!/usr/bin/env python3
"""Verify shipped flat archive bytes against the SHA256 manifest. Reruns/editing change hashes."""
from pathlib import Path
import hashlib,csv,sys
r=Path(__file__).resolve().parent
rows=list(csv.DictReader((r/'SHA256_MANIFEST.csv').open(encoding='utf-8',newline='')))
errors=[]
for x in rows:
    p=r/x['filename']
    if not p.is_file():errors.append('missing '+x['filename']);continue
    h=hashlib.sha256(p.read_bytes()).hexdigest()
    if h!=x['sha256']:errors.append('hash changed '+x['filename'])
if errors:
    print('[FAIL]',len(errors),'integrity issues')
    print('\n'.join(errors[:30]))
    print('If you deliberately regenerated outputs or changed assumptions, rebuild the manifest from your trusted local files.')
    sys.exit(1)
print('[PASS]',len(rows),'files match shipped SHA256 manifest. This does not certify external dataset quality.')
