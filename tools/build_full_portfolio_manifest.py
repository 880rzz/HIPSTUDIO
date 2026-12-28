#!/usr/bin/env python3
"""Deterministic migration of all exact-owner-approved Wix photographic originals.
Keep stable curated asset IDs when an original occurs in multiple old galleries.
The new customer-facing edition does not turn a generic portfolio into a named project.
"""
from pathlib import Path
from collections import defaultdict, Counter
from PIL import Image
import hashlib, json
R=Path(__file__).resolve().parents[1]
source=json.loads((R/'content/images.json').read_text())
curated=json.loads((R/'content/focus-portfolio.json').read_text())
by_id={x['id']:x for x in source}; known={x['id']:x for x in curated['images']}
assert len(source)==194 and len({x['sha256'] for x in source})==177
assert all(x['publicationRights']=='user_confirmed_2026-09-07' or (x['id']=='commercial-30' and x['publicationRights']=='withheld_child_no_publication' and 'original' not in x) for x in source)
# Visual review: separate discreet personal/artistic work; commercial work
# selected by the actual scene, not by guessing a client, event or commission.
private_extra={'commercial-18','commercial-27','commercial-34','portfolio-03','portfolio-09','portfolio-26'}
commercial_brand={'commercial-04','commercial-05','commercial-07','commercial-08','commercial-12','commercial-14','commercial-15','commercial-16','commercial-17','commercial-20','commercial-21','commercial-22','commercial-29','commercial-31','commercial-33','commercial-42','commercial-44','commercial-45','commercial-47','commercial-50'}
commercial_portrait={'commercial-13','commercial-23','commercial-30','commercial-43'}
commercial_event={'commercial-03','commercial-40'}
def service(x):
 i=x['id']; cat=x['category']
 if i in known:return known[i]['service']
 if cat=='art' or i in private_extra:return 'private'
 if cat=='portrait' or i in commercial_portrait:return 'portrait'
 if cat=='portfolio' or i in commercial_brand:return 'brand'
 if i in commercial_event:return 'event'
 return 'production'
by_sha=defaultdict(list)
for x in source:by_sha[x['sha256']].append(x)
# Keep old curated choice/order and author evidence, assign rest to canonical original once.
sequence=list(known)+[x['id'] for x in source if x['id'] not in known]
seen=set(); records=[]; withheld=[]
for i in sequence:
 x=by_id[i]; sha=x['sha256']; aliases=by_sha[sha]
 if sha in seen:continue
 seen.add(sha); assert sum(a['id'] in known for a in aliases)<=1
 if i=='commercial-30':
  withheld.append({'id':i,'originalSha256':sha,'sourceAliases':[{'id':k['id'],'category':k['category']} for k in aliases],'reason':'Child-image exclusion; repository media variants, raw source URL and subject description removed. No re-download or new publication without specific clearance.'});continue
 if any(a['id'] in known for a in aliases):assert i in known
 variants=[]
 for w,v in sorted(x['variants'].items(),key=lambda z:int(z[0])):
  path=R/'assets/photos'/f'{i}-{w}.webp'; b=path.read_bytes()
  with Image.open(path) as im:assert im.size==(v['width'],v['height'])
  variants.append({'file':path.name,'sourcePath':'assets/photos/'+path.name,'width':v['width'],'height':v['height'],'sha256':hashlib.sha256(b).hexdigest()})
 if i in known:
  a=known[i].copy(); assert a['variants']==variants and a['originalSha256']==sha
 else:
  a={'id':i,'service':service(x),'sourceCategory':x['category'],'sourcePage':x['sourcePage'],'originalUrl':x['original'],'originalSha256':sha,'originalSize':x['originalSize'],'sourceAlt':x['sourceAlt'],'sourceVerifiedMethod':'Exact owner-approved HIPStudio Wix inventory and local WebP dimensions/hashes; source category aliases preserved','creatorName':None,'creatorMetadataExact':None,'creatorEvidence':None,'rightsStatus':x['publicationRights'],'rightsScope':'Owner-confirmed HIPStudio website migration; no claim of an individual author, commissioning party, or public reuse licence','alt':x['alt'],'variants':variants}
 if i=='commercial-09':
  a['creatorName']='Bánhalmi Norbert';a['creatorEvidence']='Exact same photograph as the signed BANHALMI 2015 New York owner-edition, verified in reference-entry-50a52f2c176270bbe6f4; the HIPStudio original is the same photographic frame.';a['creatorMetadataExact']=None
 a['sourceAliases']=[{'id':k['id'],'category':k['category'],'sourcePage':k['sourcePage'],'originalUrl':k['original']} for k in aliases]
 a['creditText']=a['creatorName']+' / HIPStudio' if a['creatorName'] else 'HIPStudio'
 a['creditDisplay']='metadata-only'; a['assetRole']='standalone-portfolio-example'; records.append(a)
assert len(records)==176 and len(withheld)==1 and sum(len(r['sourceAliases']) for r in records+withheld)==194
out={'source':'content/images.json','sourceRecords':194,'uniqueOriginals':177,'publishedOriginals':176,'withheld':withheld,'categories':{k:[x['id'] for x in records if x['service']==k] for k in ('portrait','brand','event','production','private')},'images':records}
(R/'content/focus-full-portfolio.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('full portfolio',len(records),Counter(x['service'] for x in records),'verified named',sum(bool(x['creatorName']) for x in records))
