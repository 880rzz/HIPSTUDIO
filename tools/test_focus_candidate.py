# coding: utf-8
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
import json
import os
import subprocess
import hashlib
import shutil
import tempfile

R=Path(__file__).resolve().parents[1]
D=R/'dist-focus-candidate'
C=json.loads((D/'candidate-gates.json').read_text())
M=json.loads((D/'platform-build.json').read_text())
F=M['photographyFocus']
ORIGIN='https://www.hipstudio.hu'
assert C['status']=='PRIVATE_CANDIDATE_NOT_DEPLOYABLE' and C['canonicalOrigin']==M['base']==ORIGIN
assert M['mode']==F['mode']=='candidate' and F['candidateOnly'] is True
assert len(F['primaryRoutes'])==C['primaryRoutes']==45
assert C['sourceCommit']==subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert isinstance(C['sourceTreeClean'],bool)
for k in ('publicationApproved','contactEndpointConfigured','analyticsConfigured'):
    assert C[k] is F[k] is False
assert C['indexingApproved'] is C['redirectsActivated'] is False
assert len(C['remainingExternalGates'])==4
assert not (D/'CNAME').exists() and not (D/'.nojekyll').exists()
assert (D/'robots.txt').read_text()=='User-agent: *\nDisallow: /\n'
assert '<loc>' not in (D/'sitemap.xml').read_text()
assert 'status' in json.loads((D/'migration-plan.json').read_text())
assert json.loads((D/'migration-plan.json').read_text())['status']=='REVIEW_NOT_ACTIVE'
class Parser(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.tags=[]
    def handle_starttag(self,tag,attrs):self.tags.append((tag,dict(attrs)))
for route in F['primaryRoutes']:
    file=D/route.strip('/')/'index.html'; text=file.read_text(); p=Parser();p.feed(text)
    assert 'data-hs-mode="candidate"' in text
    assert '/HIPSTUDIO/' not in text and 'data-endpoint="https://' not in text
    canonical=[a['href'] for tag,a in p.tags if tag=='link' and a.get('rel')=='canonical']
    assert canonical==[ORIGIN+route]
    alts=[a['href'] for tag,a in p.tags if tag=='link' and a.get('rel')=='alternate']
    assert len(alts)==4 and all(x.startswith(ORIGIN+'/') and (D/urlsplit(x).path.strip('/')/'index.html').exists() for x in alts)
    for tag,a in p.tags:
        for attr in ('src','href','action'):
            value=a.get(attr,'')
            if value.startswith('/') and not value.startswith('//'):
                path=urlsplit(value).path
                target=D/path.strip('/')
                assert target.is_file() or (target/'index.html').is_file(),(route,value)
        if 'srcset' in a:
            for variant in a['srcset'].split(','):
                path=variant.strip().split()[0]
                assert path.startswith('/') and (D/path.strip('/')).is_file()
    if any(tag=='form' and 'data-hs-contact' in a for tag,a in p.tags):
        assert 'data-mode="candidate" data-endpoint=""' in text
        assert 'type="submit" disabled' in text
for lang in ('hu','en','de'):
    index=json.loads((D/f'routes-{lang}.json').read_text())
    assert index['status']=='candidate_only_noindex'
    assert len(index['routes'])==15 and sum(r['service'] for r in index['routes'])==6
    assert all(r['canonical'].startswith(ORIGIN+'/') for r in index['routes'])
for path in D.rglob('*.html'):
    assert 'content="noindex,nofollow"' in path.read_text(), path
photos=json.loads((R/'content/focus-full-portfolio.json').read_text())
assert len(photos['images'])==176 and photos['publishedOriginals']==176 and photos['sourceRecords']==194 and photos['uniqueOriginals']==177
art=json.loads((R/'content/focus-art-handoff.json').read_text()); held=set(art['withheldPortfolioIds']); active=[i for i in photos['images'] if i['id'] not in held]
assert len(active)==159 and set(F['artHandoffWithheldIds'])==held
assert {i['id'] for i in active}==set(F['curatedPortfolioIds'])
assert 'commercial-35' in photos['categories']['event']
for item in active:
    for variant in item['variants']:
        assert hashlib.sha256((D/'assets/focus-portfolio'/variant['file']).read_bytes()).hexdigest()==variant['sha256']
for item in photos['images']:
    if item['id'] in held:
        assert all(not (D/'assets/focus-portfolio'/v['file']).exists() for v in item['variants'])
supp=json.loads((R/'content/focus-partner-portfolio.json').read_text())
assert supp['sourceCount']==F['supplementalPortfolioCount']==61
for item in supp['images']:
    for variant in item['variants']:
        assert hashlib.sha256((D/'assets/focus-partner-portfolio'/variant['file']).read_bytes()).hexdigest()==variant['sha256']
preview=json.loads((R/'content/focus-reference-previews.json').read_text())['stream']
assert hashlib.sha256((D/'assets/focus-reference-previews'/preview['file']).read_bytes()).hexdigest()==preview['sha256']
assert not (D/'assets/focus-graphics').exists() and F['photoOnlyEditorial'] is False and F['photoOnlyServiceEditorial'] is False and F['serviceHeroPhotosRemainOriginal'] is True and F['referenceGraphicsNeverEvidence'] is True and F['homeVisualStyle']=='original-pop-art-illustration'
stream_photos=json.loads((R/'content/focus-streaming-partner.json').read_text())['records']
assert len(stream_photos)==2
for record in stream_photos:
    for variant in record['variants']:
        assert hashlib.sha256((D/'assets/focus-streaming-partner'/variant['file']).read_bytes()).hexdigest()==variant['sha256']
for variant in json.loads((R/'content/photography-focus.json').read_text())['podcastEvidence']['still']['variants']:
    assert hashlib.sha256((D/'assets/focus-podcast-still'/variant['file']).read_bytes()).hexdigest()==variant['sha256']
# Gate refuses production credentials/flags and foreign origins BEFORE any build.
for settings in ({'QUOTE_FORM_ENDPOINT':'https://example.invalid/mock'}, {'PRODUCTION_CUTOVER_APPROVED':'1'}, {'BUILD_MODE':'production'}, {'PLATFORM_URL':'https://example.invalid'}):
    env={**os.environ,'BUILD_MODE':'candidate','PLATFORM_URL':ORIGIN,**settings}
    result=subprocess.run(['python3',str(R/'tools/build_focus_candidate.py')],env=env,capture_output=True,text=True,cwd=R)
    assert result.returncode!=0 and 'Candidate' in result.stderr,settings
# Production preparer must reject these manifests without producing any deploy artifact.
with tempfile.TemporaryDirectory() as name:
    r=Path(name); (r/'tools').mkdir(); (r/'dist-platform').mkdir()
    shutil.copyfile(R/'tools/prepare_pages_production.py',r/'tools/prepare_pages_production.py')
    for mode,focus in [('candidate',F),('review',{'mode':'review'}),('production',{}),('production',{'mode':'production','publicationApproved':True,'contactEndpointConfigured':True,'indexingApproved':False})]:
        (r/'dist-platform/platform-build.json').write_text(json.dumps({'mode':mode,'photographyFocus':focus}))
        result=subprocess.run(['python3',str(r/'tools/prepare_pages_production.py')],capture_output=True,text=True,cwd=r)
        assert result.returncode!=0 and 'Production artifact blocked' in result.stderr and not (r/'dist-pages-production').exists(),mode
print('Candidate artifact PASS: 45 exact future-host paths, localized metadata/links, 102 allowed photo variants and one exact original video preview, all HTML noindex, no publication markers, no live contact/analytics/redirects, forbidden configuration rejected.')
