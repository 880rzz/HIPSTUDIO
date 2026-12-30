#!/usr/bin/env python3
"""Check exact immutable publication bytes after a successful Pages deployment."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from focus_static_verification_contract import verify_static_target_contract
from urllib.parse import quote
from urllib.request import Request,urlopen
from urllib.error import HTTPError
import hashlib,json,os,re,time
import focus_google_contact as google_contact
import focus_analytics as analytics
ORIGIN='https://www.hipstudio.hu'
expected=os.environ['EXPECTED_STATIC_MANIFEST_SHA256'];revision=os.environ['EXPECTED_STATIC_SOURCE_COMMIT']
assert re.fullmatch(r'[0-9a-f]{64}',expected) and re.fullmatch(r'[0-9a-f]{40}',revision)
def get(path):
    addr=ORIGIN+quote(path,safe='/')
    with urlopen(Request(addr,headers={'User-Agent':'HIPStudio deployment integrity check','Accept-Encoding':'identity'}),timeout=20) as r:
        assert r.status==200 and r.geturl()==addr,(addr,r.status,r.geturl())
        return r.read()
def sha(b):return hashlib.sha256(b).hexdigest()
for i in range(7):
    try:
        manifest=get('/static-publication.json')
        if sha(manifest)!=expected:raise ValueError('old or different publication manifest')
        m=json.loads(manifest)
        assert m['sourceCommit']==revision and m['canonicalOrigin']==ORIGIN
        assert m['publicationApproved'] is True and m['indexingApproved'] is True
        assert m['contactMode']==google_contact.mode(google_contact.enabled()) and m['analyticsConfigured']==analytics.enabled() and not any(m[k] for k in ('serverHttp301','contactEndpointConfigured'))
        break
    except Exception as e:
        if i==6:raise
        print('Waiting for exact new public manifest:',str(e)[:160],flush=True);time.sleep(15)
targets=m['sha256'];verify_static_target_contract(targets,Path(__file__).resolve().parents[1])
def check(pair):
    path,digest=pair
    try:
        data=get(path)
        if sha(data)!=digest:return (path,'byte mismatch')
        return (path,None)
    except Exception as e:return(path,str(e)[:240])
pending=list(targets.items())
for i in range(4):
    with ThreadPoolExecutor(max_workers=8) as pool:
        out=list(pool.map(check,pending))
    failed=[(path,err) for path,err in out if err is not None]
    if not failed:break
    print('Not yet matching:',failed[:10],flush=True)
    if i==3:raise SystemExit('Exact live publication failed: '+str(failed))
    time.sleep(20);pending=[(path,targets[path]) for path,err in failed]
# Verify a genuinely unregistered path yields a 404, never an unrelated home redirect.
try:
    with urlopen(Request(ORIGIN+'/.well-known/hipstudio-publication-check-missing-'+revision[:12],headers={'Accept-Encoding':'identity'}),timeout=20) as response:
        raise AssertionError('Unknown URL unexpectedly returned HTTP '+str(response.status))
except HTTPError as e:
    assert e.code==404,e.code
# Observe, rather than assume, the HTTP-to-HTTPS configuration. The site
# is public; no enquiry or personal data is sent.
for host in ('www.hipstudio.hu','hipstudio.hu'):
    with urlopen(Request('http://'+host+'/hu/',headers={'User-Agent':'HIPStudio deployment integrity check'}),timeout=20) as r:
        assert r.status==200 and r.geturl()==ORIGIN+'/hu/',('HTTPS redirect not enforced',host,r.geturl())
print(f'Exact-live static publication verified: {len(targets)}/{len(targets)} public files, actual HTTP 404, HTTPS canonical host, source revision {revision}.')
