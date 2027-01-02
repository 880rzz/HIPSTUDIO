# coding: utf-8
from pathlib import Path
from html import unescape as html_unescape
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit
import json,re
from wix_local_sources import wix_url,canonical as source_target,map_source,DOCS,SOURCES,LEGACY
R=Path(__file__).resolve().parents[1];D=R/'dist-platform'
M=json.loads((D/'platform-build.json').read_text());F=M['photographyFocus'];C=json.loads((R/'content/photography-focus.json').read_text()); HOME=json.loads((R/'content/focus-home-journey.json').read_text())
assert M['mode']==F['mode']=='review';assert F['publicationApproved'] is False
assert F['contactEndpointConfigured'] is False and F['analyticsConfigured'] is False
assert F['verifiedMeasurementId']=='G-S8Y4R4RXVM'
assert F['services']==[s['key'] for s in C['services']]
assert F['serviceGroups']==C['serviceGroups']==['portrait','brand','event','production','podcast','stream']
assert F['services']==F['serviceGroups'] and len(F['services'])==6
PORT=json.loads((R/'content/focus-full-portfolio.json').read_text()); legacy=json.loads((R/'content/focus-portfolio.json').read_text())
pics=PORT['images'];by_id={i['id']:i for i in pics}; legacy_by_id={i['id']:i for i in legacy['images']}
assert F['photoOnlyEditorial'] is False and F['photoOnlyServiceEditorial'] is False and F['serviceHeroPhotosRemainOriginal'] is True and F['referenceGraphicsNeverEvidence'] is True and F['legacyRoutesOfferNoRetiredServices'] is True
ART=json.loads((R/'content/focus-art-handoff.json').read_text()); held=set(ART['withheldPortfolioIds']); active=[i for i in pics if i['id'] not in held]
assert held=={f'art-{i:02d}' for i in range(1,17)}|{'commercial-18'} and len(active)==159
assert F['curatedPortfolioIds']==[i['id'] for i in active] and set(F['artHandoffWithheldIds'])==held and F['artHandoffTargets']==ART['targets']
assert {k:len(v) for k,v in PORT['categories'].items()}=={'portrait':32,'brand':57,'event':4,'production':61,'private':22}
assert len(pics)==len(by_id)==len({i['originalSha256'] for i in pics})==176
assert PORT['sourceRecords']==194 and PORT['uniqueOriginals']==177 and len(legacy_by_id)==34
assert all(PORT['categories'][k][:len(v)]==v for k,v in legacy['categories'].items())
assert len([i for i in pics if i['creatorName']=='Speier Vikó'])==28 and len([i for i in pics if i['creatorName']=='Bánhalmi Norbert'])==1
assert set(PORT['categories']).isdisjoint({'podcast','stream'})
from hashlib import sha256
inventory={i['id']:i for i in json.loads((R/'content/images.json').read_text())}
assert len(inventory)==194 and len({i['sha256'] for i in inventory.values()})==177
assert sorted(a['id'] for i in pics+PORT['withheld'] for a in i['sourceAliases'])==sorted(inventory) and [x['id'] for x in PORT['withheld']]==['commercial-30']
rights=json.loads((D/'image-rights.json').read_text());assert rights['sourceRecords']==194 and rights['uniqueOriginals']==177 and rights['publishedOriginals']==159 and rights['withheldCount']==18 and len(rights['images'])==159 and set(rights['artHandoffWithheldIds'])==held
assert M['base']+'/image-rights.json' in (D/'llms.txt').read_text()
PARTNER_PORT=json.loads((R/'content/focus-partner-portfolio.json').read_text())
partner_by_id={i['id']:i for i in PARTNER_PORT['images']}
assert len(partner_by_id)==PARTNER_PORT['sourceCount']==94 and set(partner_by_id).isdisjoint(by_id)
assert {k:sum(r['service']==k for r in partner_by_id.values()) for k in ('event','portrait','brand','production')}=={'event':24,'portrait':39,'brand':29,'production':2}
assert rights['supplementalCount']==94 and len(rights['supplementalImages'])==94
assert all(x['creator']['name'] in ('Bánhalmi Norbert','Deák András','Speier Vikó') and x['creditText']==x['creator']['name']+' / HIPStudio' and 'licence' in x['rightsScope'] and 'license' not in x for x in rights['supplementalImages'])
assert F['supplementalPortfolioCount']==94
gallery_ids=F['serviceGalleryIds']
reference_gallery_ids=F['referenceGalleryIds']
assert list(reference_gallery_ids)==['portrait','brand','event'] and [len(v) for v in reference_gallery_ids.values()]==[36,80,28]
assert reference_gallery_ids=={k:gallery_ids[k] for k in ('portrait','brand','event')} and 'commercial-11' in reference_gallery_ids['event']
reference_ids=[id for ids in reference_gallery_ids.values() for id in ids];assert len(reference_ids)==len(set(reference_ids))==144
for k,ids in gallery_ids.items():
    expected_extra={r['id'] for r in partner_by_id.values() if r['service']==k}
    hero=C['serviceHeroMedia'].get(k,{}).get('id')
    if k=='portrait':
        assert ids==PARTNER_PORT['portraitGallerySelection']['selectedIds'] and len(ids)==len(set(ids))==36 and hero not in ids
        assert ids[:12]==PARTNER_PORT['portraitGallerySelection']['closePortraitIds']
        assert {(by_id|partner_by_id)[x]['creatorName'] for x in ids}=={'Speier Vikó','Bánhalmi Norbert'}
        assert all((by_id|partner_by_id)[x]['rightsStatus'] in ('user_confirmed_2026-09-07','owner-confirmed-service-portfolio-use-2026-12-27','owner-confirmed-service-portfolio-use-2026-12-28') for x in ids)
        continue
    if k=='production':
        assert ids==[] and set(F['productionPortfolioNotRenderedIds'])==set(PORT['categories'][k])|expected_extra and set(rights['productionPortfolioNotRenderedIds'])==set(F['productionPortfolioNotRenderedIds'])
        continue
    excluded=set(PARTNER_PORT['brandGallerySelection']['excludedProductIds']) if k=='brand' else set()
    assert len(ids)==len(set(ids)) and set(ids)==(set(PORT['categories'][k])|expected_extra)-{hero}-held-excluded
    assert [i for i in ids if i in by_id]==[i for i in PORT['categories'][k] if i!=hero and i not in held and i not in excluded]
    if expected_extra:assert ids[0] in by_id and ids[1] in partner_by_id and any(i in partner_by_id for i in ids[:15]) and any(i in by_id for i in ids[:15])
partner_paths={}
for i in partner_by_id.values():
    assert i['rightsStatus'] in ('owner-confirmed-service-portfolio-use-2026-12-27','owner-confirmed-service-portfolio-use-2026-12-28') and i['sourcePage'].startswith(('https://www.banhalmiphotography.com/','https://www.flickr.com/photos/deakandras/','https://www.vikospeier.com/portrait-photography'))
    assert i['creditDisplay']=='metadata-only' and i['sourceRightsEvidence']
    for v in i['variants']:
        src='/assets/focus-partner-portfolio/'+v['file']
        partner_paths[src]=(i,v)
        assert sha256((D/src.lstrip('/')).read_bytes()).hexdigest()==v['sha256']
assert {p.name for p in (D/'assets/focus-partner-portfolio').iterdir()}=={v['file'] for i in partner_by_id.values() for v in i['variants']}

allowed_portfolio={}
for i,r in zip(active,rights['images']):
    old=inventory[i['id']]
    assert i['rightsStatus']==old['publicationRights']=='user_confirmed_2026-09-07'
    assert i['sourcePage']==old['sourcePage'] and i['originalUrl']==old['original'] and i['originalSha256']==old['sha256']
    assert all(inventory[a['id']]['sha256']==i['originalSha256'] and inventory[a['id']]['original']==a['originalUrl'] and inventory[a['id']]['sourcePage']==a['sourcePage'] for a in i['sourceAliases'])
    if i['id'] in legacy_by_id:assert all(i[k]==v for k,v in legacy_by_id[i['id']].items())
    if i['creatorName']=='Speier Vikó':
        assert i['id'] in legacy_by_id and i['creatorMetadataExact']=='Viktoria Speier' and i['creatorEvidence']=='EXIF Artist and IPTC By-line both match'
        assert i['creditText']=='Speier Vikó / HIPStudio' and r['creator']['name']=='Speier Vikó'
    elif i['creatorName']=='Bánhalmi Norbert':
        assert i['id']=='commercial-09' and 'signed BANHALMI 2015' in i['creatorEvidence'] and i['creditText']=='Bánhalmi Norbert / HIPStudio' and r['creator']['name']=='Bánhalmi Norbert'
    else:
        assert i['creatorName'] is None and i['creatorMetadataExact'] is None and i['creditText']=='HIPStudio' and 'creator' not in r
    assert i['creditDisplay']=='metadata-only' and r['creditText']==i['creditText'] and 'license' not in r and 'copyrightHolder' not in r
    assert r['sourceAliases']==i['sourceAliases'] and r['originalSha256']==i['originalSha256']
    assert i['alt']==old['alt'] and i['sourcePage'].startswith('https://www.hipstudio.hu/')
    assert 'public reuse licence' in i['rightsScope'] and i['service'] in PORT['categories']
    assert all(a['category']!='art' or i['service']=='private' for a in i['sourceAliases'])
    for v in i['variants']:
        src=R/v['sourcePath'];dst=D/'assets/focus-portfolio'/v['file']
        assert src.parent==R/'assets/photos' and src.name==v['file']
        assert sha256(src.read_bytes()).hexdigest()==sha256(dst.read_bytes()).hexdigest()==v['sha256']
        allowed_portfolio['/assets/focus-portfolio/'+v['file']]=(i,v)
assert len(allowed_portfolio)==477 and {p.name for p in (D/'assets/focus-portfolio').iterdir()}=={v['file'] for i in active for v in i['variants']}
STREAM_PHOTOS=json.loads((R/'content/focus-streaming-partner.json').read_text())['records']
assert [r['id'] for r in STREAM_PHOTOS]==['broadcast-control','broadcast-event']
partner_photo_by_path={}
for record in STREAM_PHOTOS:
    assert record['metadataRemoved'] is True and record['credit']=='Deák András'
    assert record['originalSize']==[5712,4284] and len(record['originalSha256'])==64
    assert 'dropbox.com' not in json.dumps(record).lower()
    for v in record['variants']:
        src=R/'assets/focus-streaming-partner'/v['file'];dest=D/'assets/focus-streaming-partner'/v['file'];b=src.read_bytes()
        assert sha256(b).hexdigest()==sha256(dest.read_bytes()).hexdigest()==v['sha256']
        # RIFF chunks: strip EXIF/XMP metadata rather than publishing original capture metadata.
        pos=12
        while pos+8<=len(b):
            tag=b[pos:pos+4];size=int.from_bytes(b[pos+4:pos+8],'little');assert tag not in (b'EXIF',b'XMP ')
            pos+=8+size+(size&1)
        partner_photo_by_path['/assets/focus-streaming-partner/'+v['file']]=(record,v)
assert {p.name for p in (D/'assets/focus-streaming-partner').iterdir()}=={v['file'] for r in STREAM_PHOTOS for v in r['variants']}


# Only requested decorative pop-art illustrations; all service hero photos and reference evidence remain reviewed originals.
assert not (D/'assets/focus-graphics').exists()
assert {p.name for p in (D/'assets/focus-home-illustrations').iterdir()}=={'hero.svg','social.jpg','production.svg','production-social.jpg',*(f'social-20261230-{l}.jpg' for l in ('hu','en','de'))}
from xml.etree import ElementTree as _ET
for filename,max_stroke in [('hero.svg',1.7),('production.svg',2.6)]:
    vector=_ET.parse(D/'assets/focus-home-illustrations'/filename).getroot()
    assert vector.get('viewBox') in ('0 0 640 420','0 0 640 640')
    assert max(float(n.get('stroke-width')) for n in vector.iter() if n.get('stroke-width'))<=max_stroke
    assert not any(n.tag.endswith('rect') or n.tag.endswith('image') for n in vector.iter())
assert F['homeVisualStyle']=='original-pop-art-illustration' and F['homeDecisionStages']==HOME['steps']==['attention','understanding','trust','retention','action']
assert F['photoOnlyEditorial'] is False and F['photoOnlyServiceEditorial'] is False and F['serviceHeroPhotosRemainOriginal'] is True and F['referenceGraphicsNeverEvidence'] is True and F['editorialPhotos']==C['editorialPhotos']
assert 'focus-graphics/' not in (D/'assets/photography-focus.css').read_text()
assert len(F['primaryRoutes'])==(len(C['services'])+9)*3==45
assert C['serviceChildren']=={'portrait':['private']}
assert F['clientNeeds']==[{'id':n['id'],'services':n['services']} for n in C['homeNeeds']]
assert len(C['homeNeeds'])==3 and sorted(k for n in C['homeNeeds'] for k in n['services'])==sorted(F['services'])
assert F['homeServiceMedia']==C['homeServiceMedia'] and F['serviceHeroMedia']==C['serviceHeroMedia']
# Art direction contract: exact visually reviewed source selections, each service has a dedicated image.
assert C['homeServiceMedia']=={k:{'kind':'pop-art-illustration','id':k} for k in F['serviceGroups']}
assert C['serviceHeroMedia']=={'portrait':{'kind':'portfolio-partner-photo','id':'bn-banhalmi-executive-portrait-07-vertical-balanced'},'brand':{'kind':'photo','id':'portfolio-41'},'event':{'kind':'verified-video','id':'gnuMDSWR_tg'},'production':{'kind':'original-illustration','id':'production'},'podcast':{'kind':'podcast-still','id':'bge-business-episode6'},'stream':{'kind':'partner-photo','id':'broadcast-event'}}
for key,v in C['serviceHeroMedia'].items():
    if v['kind'] in ('photo','portfolio-partner-photo'):assert (by_id|partner_by_id)[v['id']]['service']==key
assert all(C['brandVoice']['slogan'][lang] in (D/'llms.txt').read_text() and C['brandVoice']['principle'][lang] in (D/'llms.txt').read_text() for lang in ('hu','en','de'))
# Exact close-up expansion and retained original 24; no hero/brand identity.
portrait_selection=PARTNER_PORT['portraitGallerySelection']
assert portrait_selection['closePortraitIds']==['bn-banhalmi-executive-portrait-11-vertical-balanced', 'portrait-17', 'bn-banhalmi-executive-portrait-29-vertical-balanced', 'portrait-14', 'bn-banhalmi-executive-portrait-02-vertical-balanced', 'bn-banhalmi-executive-portrait-33-square-balanced', 'bn-banhalmi-executive-portrait-52-square-deep', 'portrait-10', 'bn-banhalmi-executive-portrait-35-vertical-deep', 'bn-banhalmi-executive-portrait-28-horizontal-balanced', 'portrait-18', 'portrait-01']
assert set(PARTNER_PORT['brandGallerySelection']['excludedProductIds'])=={'commercial-04','commercial-07','commercial-14','commercial-17','portfolio-35'}
assert PARTNER_PORT['brandGallerySelection']['addedDeakIds']==['deak-54688450218','deak-55549898460','deak-54415016499','deak-54402260944','deak-54407341888','deak-54390136058','deak-54396390304','deak-54396390264','deak-54274744494']
assert all(partner_by_id[x]['creatorName']=='Deák András' and partner_by_id[x]['service']=='brand' and 'all rights reserved' in partner_by_id[x]['sourceRightsEvidence'] and max(partner_by_id[x]['sourceDimensions'])<=1024 for x in PARTNER_PORT['brandGallerySelection']['addedDeakIds'])
assert len(set(PARTNER_PORT['brandGallerySelection']['addedDeakIds'])&set(gallery_ids['brand'][:15]))>=3
assert not set(PARTNER_PORT['brandGallerySelection']['excludedProductIds'])&set(gallery_ids['brand'])
new_portraits=[(by_id|partner_by_id)[x] for x in portrait_selection['selectedIds']]
assert sum(r['creatorName']=='Speier Vikó' for r in new_portraits)==19 and sum(r['creatorName']=='Bánhalmi Norbert' for r in new_portraits)==17
assert all(r['rightsStatus']=='owner-confirmed-service-portfolio-use-2026-12-28' for r in new_portraits[12:])
brand_records=[(by_id|partner_by_id)[x] for x in gallery_ids['brand']+[C['serviceHeroMedia']['brand']['id']]]
def original_hash(r):return r.get('sourceSha256') or r['originalSha256']
def original_url(r):return r.get('sourcePhotoUrl') or r['originalUrl']
assert len({original_hash(r) for r in new_portraits})==36
assert not {original_hash(r) for r in new_portraits}&{original_hash(r) for r in brand_records}
assert not {original_url(r) for r in new_portraits}&{original_url(r) for r in brand_records}
hero_record=partner_by_id[C['serviceHeroMedia']['portrait']['id']]
assert hero_record['variants'][-1]['file']=='bn-banhalmi-executive-portrait-07-vertical-balanced-939.webp'
assert hero_record['sourceDimensions']==[939,1399] and hero_record['creditText']=='Bánhalmi Norbert / HIPStudio'
VIDEOS=json.loads((R/'content/focus-service-videos.json').read_text())['records']
assert [(r['id'],r['title'],r['durationSeconds'],r['datePublished']) for r in VIDEOS]==[('gnuMDSWR_tg','HIPStudio ShowReel',88,'2019-01-20'),('RVE_xd3w85k','Dell Partner Awards',215,'2020-11-18'),('KsIfME9_Euw','BP RG EB EVENT FILM 2017',247,'2020-11-18'),('KeLVKz1jmgg','WorldSkills Kazan 2019 Összefoglaló',229,'2020-05-27'),('5dO3g7lculM','BME  Audi TT based vehicle simulator system  PROMO',131,'2020-11-18'),('5aL6x-ghEpI','FDF image Movie 2017',285,'2019-01-20'),('GooCO3eKhGY', 'KőrösPack csomagológép', 149, '2019-01-20'),('wsXrV4Qk3Gg', 'Daalarna Hallstatt Werk Video full version', 199, '2019-01-20'),('KctuwhkvE38', 'Raktár BáR | Bazilika, Hercegprímás u. 12.', 42, '2020-11-18'),('v_ZXeTURNFc', 'Apollo Tennis Team Short Film', 141, '2020-11-18'),('oIPHuW3RRTk', 'B - 3 Racing Official trailer', 130, '2020-11-18'),('JYCrX-lnQ0Y', 'HUMORTECHNIKUM PROMO  2013', 36, '2020-11-18')]
assert all(r['channelUrl']=='https://www.youtube.com/@wearehipstudio' and r['watchUrl']=='https://www.youtube.com/watch?v='+r['id'] for r in VIDEOS)
ARCHIVE=json.loads((R/'content/focus-archive-media.json').read_text())
ARCHIVE_VIDEO=ARCHIVE['videos'];ARCHIVE_AUDIO=ARCHIVE['audio']
assert [(v['service'],v['id']) for v in ARCHIVE_VIDEO]==[('portrait','nyKyRWrtn7Q'),('brand','Fv3J_l8Mp_I'),('production','nuH93Lys9vo'),('event','KeLVKz1jmgg'),('stream','KsIfME9_Euw')]
# Source and generated runtime must have the exact same explicit closed allowlist.
expected_runtime_allowlist="const approvedVideoIds=new Set(["+','.join(repr(r['id']) for r in ARCHIVE_VIDEO[:3]+VIDEOS)+"]);"
assert all(v['watchUrl']=='https://www.youtube.com/watch?v='+v['id'] for v in ARCHIVE_VIDEO)
assert len(rights['archiveMedia'])==3 and len(rights['archiveVideoRights'])==3 and all(x['creditText']=='Horváth Ádám | HIPStudio' for x in rights['archiveVideoRights'])
for asset in [ARCHIVE_AUDIO]+[v['poster'] for v in ARCHIVE_VIDEO if 'poster' in v]:
    assert len((D/'assets/focus-archive-media'/asset['file']).read_bytes())==asset['bytes']
    assert sha256((D/'assets/focus-archive-media'/asset['file']).read_bytes()).hexdigest()==asset['sha256']
for js in (R/'assets/photography-focus.js',D/'assets/photography-focus.js'):
    runtime=js.read_text();assert runtime.count(expected_runtime_allowlist)==1 and runtime.count('const approvedVideoIds=new Set(')==1
    assert 'if(!approvedVideoIds.has(id)||!open||!player||!close||!status)return;' in runtime

poster=VIDEOS[0]['poster'];assert len(rights['verifiedVideoThumbnails'])==1 and rights['verifiedVideoThumbnails'][0]['creditText']=='HIPStudio'
assert sha256((D/'assets/focus-service-videos'/poster['file']).read_bytes()).hexdigest()==poster['sha256']
for lang in ('hu','en','de'):
    for key in ('event','production'):
        route=C['routes'][key][lang];html=(D/route.strip('/')/'index.html').read_text();nodes=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',html,re.S)[1])['@graph']
        expected=[r for r in VIDEOS if r['service']==key]
        extra=[r for r in ARCHIVE_VIDEO if r['service']==key and not r.get('existing')]
        assert re.findall(r'data-hs-video="([^"]+)"',html)==[r['id'] for r in expected+extra]
        assert '<iframe' not in html and 'autoplay=1' not in html
        assert len(expected)==(4 if key=='event' else 8)
        visible_meta=re.findall(r'<span class="hs-video-meta">([^<]+)</span>',html)
        assert len(visible_meta)==len(expected+extra)
        assert all(not re.search(r'\b\d{4}-\d{2}-\d{2}\b',m) for m in visible_meta)
        assert all(record['datePublished'] not in meta for record,meta in zip(expected,visible_meta))
        assert not any(x in html for x in ('A dátum a közzététel napja','Dates are publication dates','Die Daten beziehen sich auf die Veröffentlichung'))
        assert {n['url'] for n in nodes if n.get('@type')=='VideoObject'}=={r['watchUrl'] for r in expected+extra}
        for r in expected:
            n=next(n for n in nodes if n.get('@type')=='VideoObject' and n.get('url')==r['watchUrl'])
            assert n['name']==r['title'] and n['uploadDate']==r['datePublished'] and n['duration']==r['duration'] and n['embedUrl']=='https://www.youtube-nocookie.com/embed/'+r['id']
            assert r['watchUrl'] in html and r['watchUrl'] in (D/'llms.txt').read_text()
            if r['id'] in ('KsIfME9_Euw','KeLVKz1jmgg'):
                assert n['creditText']=='Horváth Ádám | HIPStudio' and n['creator']['@id']=='https://www.hipstudio.hu/#horvath-adam'
            else:assert 'creator' not in n and 'copyrightHolder' not in n
    for r in ARCHIVE_VIDEO:
        html=(D/C['routes'][r['service']][lang].strip('/')/'index.html').read_text()
        assert html.count('data-hs-video="'+r['id']+'"')==1 and r['watchUrl'] in html and r['watchUrl'] in (D/'llms.txt').read_text()
        assert __import__('html').escape(r['description'][lang],quote=True) in html
        nodes=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',html,re.S)[1])['@graph']
        n=next(n for n in nodes if n.get('@type')=='VideoObject' and n.get('url')==r['watchUrl'])
        assert n['name']==r['title'] and n['description']==r['description'][lang] and n['embedUrl']=='https://www.youtube-nocookie.com/embed/'+r['id']
        assert n['publisher']['@id']==('https://www.banhalmiphotography.com/#organization' if r['service'] in ('portrait','brand') else 'https://www.hipstudio.hu/#organization')
        if r['service'] in ('portrait','brand'):
            assert n['contributor']['@id']=='https://www.banhalmi.art/#about' and 'creator' not in n and 'copyrightHolder' not in n
            assert n['thumbnailUrl'].endswith('/assets/focus-archive-media/'+r['poster']['file'])
        if 'creator' in r:
            assert n['creator']['@id']=='https://www.hipstudio.hu/#horvath-adam' and n['copyrightHolder']['@id']=='https://www.hipstudio.hu/#organization' and n['creditText']=='Horváth Ádám | HIPStudio'
            assert r['creditText'] in html
        if r['service'] in ('production','event','stream'):
            collection=ARCHIVE['collection'];assert collection['url'] in html
            collection_node=next(x for x in nodes if x.get('@id')==collection['url'])
            assert collection_node['publisher']['@id']=='https://www.banhalmiphotography.com/#organization' and collection_node['about']['@id']=='https://www.hipstudio.hu/#organization'
        if r['id'] not in {v['id'] for v in VIDEOS}:
            assert 'uploadDate' not in n and 'duration' not in n
        assert '<iframe' not in html and 'autoplay=1' not in html
    portrait=(D/C['routes']['portrait'][lang].strip('/')/'index.html').read_text()
    assert portrait.count('data-archive-audio')==1 and '<audio controls preload="none"' in portrait and 'src="/assets/focus-archive-media/'+ARCHIVE_AUDIO['file']+'"' in portrait
    audio_markup=re.search(r'<audio[^>]+>',portrait)[0];assert 'autoplay' not in audio_markup and ARCHIVE_AUDIO['title'][lang] in portrait
    assert portrait.index('hs-portrait-hero-media')<portrait.index('data-archive-audio')<portrait.index('id="at-a-glance"')
    for key in ('brand','event','production','podcast','stream'):
        assert 'data-archive-audio' not in (D/C['routes'][key][lang].strip('/')/'index.html').read_text()
    assert 'src="/assets/focus-partner-portfolio/'+hero_record['variants'][-1]['file']+'"' in portrait
    assert 'data-portfolio-image="'+hero_record['id']+'"' not in portrait
FULL_REFERENCE_ASSETS={r['path']:r for r in json.loads((R/'content/full-reference-assets.json').read_text())['assets']}
assert len(FULL_REFERENCE_ASSETS)==323
PUBLISHABLE={p for p,x in FULL_REFERENCE_ASSETS.items() if x['reuseDecision']['status']=='publish'}
assert len(PUBLISHABLE)==262
CAPTURES={x['path']:x for x in json.loads((R/'content/focus-reference-source-captures.json').read_text())['records']}
assert len(CAPTURES)==59 and len({x['referenceId'] for x in CAPTURES.values()})==59
FULL_DESKTOP=[x for x in CAPTURES.values() if x['captureKind'] in ('original-archive-full-desktop-screenshot','partner-public-full-desktop-screenshot')]
assert len(FULL_DESKTOP)==51 and all((x['width'],x['height'])==(1348,926) and x.get('viewport')=={'width':1348,'height':926} and len(x.get('capturedPngSha256',''))==64 and x['creditText'] and 'full desktop browser view' in x['basis'] for x in FULL_DESKTOP)
CREDITED_ORIGINALS=[x for x in CAPTURES.values() if x['captureKind']=='original-credited-publication-photo']
assert len(CREDITED_ORIGINALS)==1 and CREDITED_ORIGINALS[0]['creditText']=='Tóth László Rudolf / HIPStudio' and (CREDITED_ORIGINALS[0]['width'],CREDITED_ORIGINALS[0]['height'])==(1200,800) and len(CREDITED_ORIGINALS[0]['sourceImageSha256'])==64
OWNER_PROJECT=[x for x in CAPTURES.values() if x['captureKind']=='owner-authorized-project-photo']
assert len(OWNER_PROJECT)==1 and OWNER_PROJECT[0]['creditText']=='Bánhalmi Norbert / HIPStudio' and OWNER_PROJECT[0]['photoDate']=='2025-09-27' and OWNER_PROJECT[0]['publicationDate']=='2025-09-30' and len(OWNER_PROJECT[0]['sourceImageSha256'])==64
assert 'drive.google.com' not in json.dumps(OWNER_PROJECT) and 'mail.google.com' not in json.dumps(OWNER_PROJECT)
assert all(x['captureKind'] in ('original-archive-source-screenshot','partner-public-title-screenshot','original-archive-full-desktop-screenshot','partner-public-full-desktop-screenshot','original-credited-publication-photo','owner-authorized-project-photo') and x['sourceUrl'].startswith('https://') and x['captureDate']=='2026-12-27' and x['withheldPath'] not in PUBLISHABLE for x in CAPTURES.values())
OWNER={x['path']:x for x in json.loads((R/'content/focus-reference-owner-replacements.json').read_text())['records']}
SUPERSEDED={x['withheldPath'] for x in OWNER.values()}
assert len(OWNER)>=49 and len(SUPERSEDED)==len(OWNER)
OWNER_KINDS={'owner-authorized-exact-project-image','owner-authorized-exact-video-frame','documentary-full-source-screenshot'}
assert all(x.get('assetKind','owner-authorized-exact-project-image') in OWNER_KINDS and (x.get('originalCredit') or 'assetKind' not in x) and len(x['sourceImageSha256'])==64 for x in OWNER.values())
frames=[x for x in OWNER.values() if x.get('assetKind')=='owner-authorized-exact-video-frame']
assert len(frames)>=43 and all(x['creatorName'] is None and x['creditText']=='HIPStudio' and 'https://www.youtube.com/watch?v=' in x['sourceUrl'] and 'https://i.ytimg.com/vi/' in x['sourceImageUrl'] for x in frames)
visual_review=json.loads((R/'audit/reference-visual-review-2026-12-28.json').read_text())
assert len(visual_review['records'])==325 and sum(x['primary'] for x in visual_review['records'])==312
reviewed={x['referenceId']:x for x in visual_review['records']};assert len(reviewed)==325
supplement=json.loads((R/'audit/reference-visual-supplement-2026-12-29.json').read_text())
assert supplement['sourceRevision']=='ad848e724c62f9a347f7950e99edc854a9981525'
assert supplement['counts']=={'added-credited-publication-photo':3,'updated-source-only':1}
new_viko={x['referenceId']:x for x in supplement['records'] if x.get('status')=='added-credited-publication-photo'}
assert set(new_viko)=={'reference-entry-4eab2048814de4c0757b','reference-entry-00e97cb1ea8312999b35','reference-entry-f858aac2ecfc92645bc8'} and not set(new_viko)&set(reviewed)
leader_id='reference-entry-751e90eefc7c7f2ec58d'
leader_update=next(x for x in supplement['records'] if x['referenceId']==leader_id)
assert len(leader_update['sourceLinks'])==7 and set(reviewed[leader_id]['sourceLinks'])<set(leader_update['sourceLinks'])
reviewed[leader_id]={**reviewed[leader_id],'sourceLinks':leader_update['sourceLinks']}
reviewed.update(new_viko);assert len(reviewed)==328
photo_use=json.loads((R/'audit/reference-visual-supplement-2026-12-31.json').read_text())['records']
assert len(photo_use)==1 and photo_use[0]['referenceId']=='reference-kovacs-balazs-linkedin-20261231'
photo_use=photo_use[0];photo_id=photo_use['referenceId'];assert photo_id not in reviewed
reviewed[photo_id]=photo_use;assert len(reviewed)==329

assert {r['referenceId'] for r in OWNER.values() if r.get('sourceVerifiedDate')=='2026-12-28'}=={rid for rid,x in reviewed.items() if x['status']=='replaced'}
assert visual_review['counts']['replaced']==87 and visual_review['counts']['outstanding']==10
assert all(x['reason'] and x['sourcePage'].startswith('https://') and x['sourceLinks'] for x in reviewed.values())
ILLS={x['path']:x for x in json.loads((R/'content/focus-reference-illustrations.json').read_text())['records']}
ILL_RAW={x['archivePath']:x for x in ILLS.values()}
assert len(ILLS)==len(ILL_RAW)==10 and {x['referenceId'] for x in ILLS.values()}=={rid for rid,x in reviewed.items() if x['status']=='outstanding'}
assert visual_review['counts']['illustratedOutstanding']==10
import xml.etree.ElementTree as ET
for path,x in ILLS.items():
    rid=x['referenceId']; fallback=reviewed[rid]['displayFallback']
    assert fallback['path']==path and fallback['sha256']==x['sha256']
    for root0 in (R,D):
        b=(root0/path.lstrip('/')).read_bytes(); assert sha256(b).hexdigest()==x['sha256']
        svg=ET.fromstring(b)
        assert svg.attrib['viewBox']=='0 0 960 640'
        assert not any(n.tag.split('}')[-1] in ('image','script','foreignObject','a') or any('href' in k.lower() for k in n.attrib) for n in svg.iter())
assert {str(p.relative_to(D)) for p in (D/'assets/focus-reference-illustrations').iterdir()}=={p.lstrip('/') for p in ILLS}
ACTIVE_PUBLISHABLE=PUBLISHABLE-SUPERSEDED-set(ILL_RAW)
CAPTURES={p:x for p,x in CAPTURES.items() if x['withheldPath'] not in SUPERSEDED|set(ILL_RAW)}
assert {str(p.relative_to(D)) for p in (D/'assets/focus-reference-source-captures').iterdir()}=={p.lstrip('/') for p in CAPTURES}
assert {str(p.relative_to(D)) for p in (D/'assets/focus-reference-owner-photos').iterdir()}=={p.lstrip('/') for p in OWNER}
assert all(sha256((R/p.lstrip('/')).read_bytes()).hexdigest()==sha256((D/p.lstrip('/')).read_bytes()).hexdigest()==x['sha256'] for p,x in OWNER.items())
assert all(sha256((R/p.lstrip('/')).read_bytes()).hexdigest()==sha256((D/p.lstrip('/')).read_bytes()).hexdigest()==x['sha256'] for p,x in CAPTURES.items())
REPLACEMENT_PATHS={'/assets/focus-portfolio/portrait-20-960.webp','/assets/focus-portfolio/commercial-09-960.webp'}
VISUAL_PATHS=ACTIVE_PUBLISHABLE|set(CAPTURES)|REPLACEMENT_PATHS|set(OWNER)|set(ILLS)
assert {str(p.relative_to(D)) for p in (D/'assets/focus-reference-archive').iterdir()}=={p.lstrip('/') for p in ACTIVE_PUBLISHABLE}
assert all(x.get('reuseDecision',{}).get('basis') and x['reuseDecision'].get('source','').startswith('https://') for x in FULL_REFERENCE_ASSETS.values())
LOGOS=json.loads((R/'content/focus-partner-logos.json').read_text())['logos']
assert len(LOGOS)==F['historicalPartnerLogos']==84 and len({x['name'] for x in LOGOS})==len(LOGOS)
LOGO_PATHS={'/assets/focus-partner-logos/'+x['id']+'.webp':x for x in LOGOS}
for x in LOGOS:
    fn=x['id']+'.webp'
    assert sha256((R/'assets/logos'/fn).read_bytes()).hexdigest()==sha256((D/'assets/focus-partner-logos'/fn).read_bytes()).hexdigest()==x['assetSha256']
assert (D/'robots.txt').read_text()=='User-agent: *\nDisallow: /\n'
assert '<loc>' not in (D/'sitemap.xml').read_text()
assert len(C['references'])==9
STREAM=next(x for x in C['references'] if x.get('id')=='varos-hangja-miskolc-2012')
assert STREAM['year']==2012 and STREAM['service']=='stream' and len(STREAM['sources'])==6
EXP=C['streamingExperience']; CONF=EXP['conference']; PARTNER=EXP['partner']
assert CONF['source']['url'].endswith('#page=22') and len(CONF['names'])==5 and len(PARTNER['projects'])==3
assert PARTNER['profileUrl']=='https://www.flickr.com/photos/deakandras/' and PARTNER['personId']=='https://www.deakandras.com/#person' and PARTNER['portfolioUrl']=='https://www.deakandras.com/videos'
assert all(x in (D/'llms.txt').read_text() for x in STREAM['recognition'].values())
assert {x['kind'] for x in STREAM['sources']}=={'first-party','independent-editorial','contemporaneous-advertisement','first-party-video','organizer-archive'}
assert STREAM['mediaUse']=='Public document, article and outbound video links only; no copied or embedded images, video or music.'
AWARD_VIDEO='https://www.youtube.com/watch?v=fnQivsllXbA'
assert sum(source['url']==AWARD_VIDEO for source in STREAM['sources'])==1
assert all('BANHALMI X HIPStudio' in value for source in STREAM['sources'] if source['url']==AWARD_VIDEO for value in source['label'].values())
assert len([source for source in STREAM['sources'] if source['kind']=='organizer-archive'])==2
assert all('New Kids on the Block' in value and '2012' in value and ('Zsuzsa Varga' in value or 'Varga Zsuzsa' in value) for value in STREAM['recognition'].values())
WIX=json.loads((R/'content/focus-wix-references.json').read_text())['records']
assert len(WIX)==12 and len({v['id'] for v in WIX})==12
assert {v['service'] for v in WIX}=={'event','production'}
assert all(v['sourceVerifiedDate']=='2026-12-25' and v['sourcePage'].startswith('https://www.hipstudio.hu/') and v['mediaUse']=='Outbound reference only; not an embedded, downloaded or migrated film' for v in WIX)
assert all(v['year'] is None or v['sourceTitle']=='Medvesi Fotós Maraton 2020' and v['year']==2020 for v in WIX)
assert not list((D/'assets/photos').glob('commercial-30-*')), 'Child asset must be absent in focus artifact'
for file in D.rglob('*'):
    if file.is_file() and file.suffix in ('.html','.css','.js','.json','.xml','.txt'):
        assert 'commercial-30-1440.webp' not in file.read_text(encoding='utf-8'),file
class P(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.tags=[];self.h1=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);self.tags.append((tag,a))
        if tag=='h1':self.h1+=1
def target(route,value):
    u=urlsplit(urljoin('https://review.test'+route,value))
    if u.netloc!='review.test' or u.scheme not in ('http','https'):return
    p=D/u.path.lstrip('/')
    if p.is_dir():p=p/'index.html'
    assert p.exists(),(route,value)
for route in F['primaryRoutes']:
    file=D/route.strip('/')/'index.html';html=file.read_text();p=P();p.feed(html)
    assert p.h1==1,route
    # All actual studio address links use the same verified HIPStudio place ID.
    map_url=HOME['trust']['reviewSnapshot']['sourceUrl']
    address_links=[a for tag,a in p.tags if tag=='a' and 'hs-studio-map' in a.get('class','').split()]
    expected_address_links=2 if route in set(C['routes']['contact'].values())|{'/hu/impresszum/','/en/legal-notice/','/de/impressum/'} else 1
    assert len(address_links)==expected_address_links,(route,address_links)
    assert all(a['href']==map_url and a.get('target')=='_blank' and a.get('rel')=='noopener noreferrer' and C['operator']['studio'] in a.get('aria-label','') for a in address_links),route
    assert 'noindex,nofollow' in html and 'data-hs-mode="review"' in html
    assert '<iframe' not in html
    assert '/assets/photos/' not in html,route
    # Raw provenance may appear in data attributes and metadata; actual navigation and runtime sources never point to Wix.
    assert all(not wix_url(a.get(k,'')) for _,a in p.tags for k in ('href','src','poster','action'))
    assert set(re.findall(r'[A-Za-z0-9._%+-]+@hipstudio\.hu',html)) <= {'info@hipstudio.hu'}
    head=p.tags
    canonical=[a['href'] for tag,a in head if tag=='link' and a.get('rel')=='canonical']
    assert canonical==[M['base']+route],route
    alts=[a for tag,a in head if tag=='link' and a.get('rel')=='alternate']
    assert {a['hreflang'] for a in alts}=={'hu','en','de','x-default'},route
    for tag,a in p.tags:
        if tag in ('img','audio','script','link') and ('src' in a or tag=='link' and a.get('rel')=='stylesheet'):
            value=a.get('src') or a.get('href')
            assert value and not urlsplit(value).netloc,(route,tag,value)
            target(route,value)
        if tag=='a' and 'href' in a:target(route,a['href'])
        if tag=='img':
            decorative=(a.get('src')=='/assets/focus-service-videos/hipstudio-showreel-poster.webp' or (any(route in C['routes'][r['service']].values() and a.get('src')=='/assets/focus-archive-media/'+r['poster']['file'] for r in ARCHIVE_VIDEO if 'poster' in r) and a.get('alt')=='' and a.get('aria-hidden')=='true') or (route in C['routes']['home'].values() and a.get('src')=='/assets/focus-home-illustrations/hero.svg' or route in C['routes']['production'].values() and a.get('src')=='/assets/focus-home-illustrations/production.svg') and a.get('alt')=='' and a.get('aria-hidden')=='true')
            assert (a.get('alt') or decorative) and a.get('width') and a.get('height'),route
            for src in a.get('srcset','').split(','):
                if src.strip():target(route,src.strip().split()[0])
    assert 'data-original-graphic=' not in html and '/focus-graphics/' not in html,route
    graphs=re.findall(r'<script type="application/ld\+json">(.*?)</script>',html,re.S)
    assert len(graphs)==1,route
    graph=json.loads(graphs[0])['@graph'];org=next(x for x in graph if x.get('@id')=='https://www.hipstudio.hu/#organization')
    assert org['legalName']=='Hipstudió Kft.' and org['email']=='info@hipstudio.hu'
    assert C['heritage']['publicText'][route.strip('/').split('/')[0]] in org['description']
    assert 'foundingDate' not in org
    assert 'vatID' not in org
    if route in {'/hu/impresszum/','/en/legal-notice/','/de/impressum/'}:
        assert org['taxID']==C['operator']['taxNumber']=='14513938-1-42' and '14513938-1-42' in html and C['operator']['taxVerification']['source'] in html
        legal_lang=route.strip('/').split('/')[0]
        partnership=re.search(r'<section[^>]*id="professional-partnerships"[^>]*>(.*?)</section>',html,re.S).group(1)
        assert '<a ' not in partnership and '<img' not in partnership and '<iframe' not in partnership
        names={'hu':('Tóth László Rudolf','Deák András','Speier Vikó','Bánhalmi Norbert','Szabó-Gamos Attila'),'en':('László Rudolf Tóth','András Deák','Vikó Speier','Norbert Bánhalmi','Attila Szabó-Gamos'),'de':('László Rudolf Tóth','András Deák','Vikó Speier','Norbert Bánhalmi','Attila Szabó-Gamos')}
        assert all(n in partnership for n in names[legal_lang])
        assert all(n in partnership for n in ('BANHALMI Photography','VIPACH Budapest','OM SYSTEM','Hipstudió Kft.'))
        legal_bounds={'hu':('Szakmai partnerségek','jogilag elkülönül','nem jelent közös tulajdont, munkaviszonyt vagy közös adatkezelést','ajánlatban, szerződésben és számlán'),'en':('Professional partnerships','legally separate','does not in itself imply common ownership, employment or joint controllership','proposal, contract and invoice'),'de':('Fachliche Partnerschaften','rechtlich','weder gemeinsame Eigentumsverhältnisse noch ein Arbeitsverhältnis oder eine gemeinsame datenschutzrechtliche Verantwortlichkeit','Angebot, Vertrag und auf der Rechnung')}
        assert all(x in partnership for x in legal_bounds[legal_lang])
    else:
        assert 'taxID' not in org
        assert 'id="professional-partnerships"' not in html
    lang=route.strip('/').split('/')[0]
    studio=next(x for x in graph if x.get('@id')=='https://www.hipstudio.hu/#budapest-studio')
    assert studio['description']==C['studioRelationship']['description'][lang]
    assert studio['sameAs']==C['studioRelationship']['physicalPlaceAliases']
    assert studio['additionalProperty']['value']==C['studioRelationship']['historyText'][lang]
    profiles=C['studioRelationship']['separateBusinessProfiles']
    assert len({p['googlePlaceId'] for p in profiles})==3 and len({p['entity'] for p in profiles})==3
    for profile in profiles:
        node=next(x for x in graph if x.get('@id')==profile['entity'])
        assert node['subjectOf']['url']==profile['url'] and node['subjectOf']['identifier']['value']==profile['googlePlaceId']
        if profile['entity']=='https://www.banhalmiphotography.com/#organization':
            assert node['location']==[{'@id':C['ecosystemEvidence']['banhalmiBusiness']['viennaStudio']['id']},{'@id':studio['@id']}] and node['foundingDate']=='2023'
        else:assert node['location']['@id']==studio['@id']

    assert org['description'].endswith(C['studioRelationship']['tenantDescription'][lang])
    by_node={n.get('@id'):n for n in graph};eco=C['ecosystemEvidence']
    brand=by_node[eco['hipBrand']['id']];assert brand['@type']=='Brand' and brand['sameAs']==[eco['hipBrand']['wikidata']] and org['brand']=={'@id':brand['@id']}
    assert 'foundingDate' not in org and 'founder' not in org and eco['hipBrand']['wikidata'] not in org.get('sameAs',[])
    assert by_node[eco['banhalmiBusiness']['viennaStudio']['id']]['sameAs']==['https://www.wikidata.org/wiki/Q138426506']
    assert 'https://www.wikidata.org/wiki/Q138830452' in studio['sameAs']
    vip=by_node[eco['vipach']['id']];assert vip['@id']=='https://vipach.at/#organization' and vip['sameAs']==['https://www.wikidata.org/wiki/Q138416887','https://www.vipach.at/#organization'] and vip['url']=='https://vipach.at/'
    assert by_node[eco['vikoPerson']['websiteId']]['@type']=='WebSite' and by_node[eco['vikoPerson']['websiteId']]['about']=={'@id':'https://www.vikospeier.com/#person'}
    assert not any(n.get('@id') in ('https://www.banhalmiphotography.com/speier-viko/#person','https://www.vipach.at/#organization','https://www.vikospeier.com/') for n in graph)
    assert not re.search(r'"@id"\s*:\s*"(?:https://www.banhalmiphotography.com/speier-viko/#person|https://www.vipach.at/#organization)"',json.dumps(graph))
    assert by_node[eco['art']['id']]['url']=='https://www.banhalmi.art/'
    assert by_node[PARTNER['personId']]['url']==PARTNER['profileUrl']
    if route in C['routes']['about'].values():
        from html import escape
        assert escape(eco['pathway']['body'][lang],quote=True) in html and escape(eco['ambassadors']['body'][lang],quote=True) in html
        amb=by_node[M['base']+route+'#om-system-ambassadors'];assert amb['citation']=='https://www.milcclub.com/ambassadors' and {x['@id'] for x in amb['about']}=={'https://www.banhalmi.art/#about','https://www.vikospeier.com/#person','https://gamosvideo.com/#person'}

    assert {x['name'] for x in org['areaServed']}=={'Budapest','Hungary'}
    viko=by_node['https://www.vikospeier.com/#person'];assert viko['@type']=='Person' and viko['jobTitle']==C['studioRelationship']['role'][lang]
    assert 'https://www.banhalmiphotography.com/speier-viko/#person' in viko['sameAs'] and 'https://www.vikospeier.com/#website' not in viko['sameAs'] and 'https://www.vikospeier.com/' not in viko['sameAs']
    assert viko['affiliation']=={'@id':'https://www.vikospeier.com/#business'} and viko['workLocation']=={'@id':studio['@id']}
    if route in C['routes']['about'].values():
        # The relationship remains machine-readable (asserted above); the public
        # narrative is the team history, not a corporate co-location explanation.
        main=re.search(r'<main id="main">(.*?)</main>',html,re.S)[1]
        assert C['studioRelationship']['description'][lang] not in main and C['studioRelationship']['historyText'][lang] not in main
        assert C['positioning'][lang] not in main
    assert 'data-hs-menu-open' in html and 'id="hs-menu"' in html
    assert set(re.findall(r'data-menu-destination="([^"]+)"',html))==set(F['serviceGroups'])|{'home','references','partners','about','contact','trust'},route
    menu_groups=[a for tag,a in p.tags if tag=='section' and 'data-menu-group' in a]
    assert [a['data-menu-group'] for a in menu_groups]==[n['id'] for n in C['homeNeeds']]+['other'] and all(a['aria-labelledby']=='hs-menu-group-'+a['data-menu-group'] for a in menu_groups)
    disclosures=[a for tag,a in p.tags if tag=='button' and 'data-hs-menu-disclosure' in a]
    assert [(a['data-hs-menu-disclosure'],a['aria-controls'],a['aria-expanded']) for a in disclosures]==[(g['data-menu-group'],'hs-menu-links-'+g['data-menu-group'],'true') for g in menu_groups]
    assert all(any(a.get('id')=='hs-menu-links-'+g['data-menu-group'] for tag,a in p.tags if tag=='div') for g in menu_groups)
    panes=[a for tag,a in p.tags if tag=='button' and 'data-hs-menu-pane' in a]
    assert [(a['data-hs-menu-pane'],a['aria-controls'],a['aria-pressed']) for a in panes]==[('services','hs-menu-services','true'),('other','hs-menu-other','false')]
    menu_links={a['data-menu-destination']:a['href'] for tag,a in p.tags if tag=='a' and 'data-menu-destination' in a}
    assert menu_links=={k:C['routes'][k][lang] for k in F['serviceGroups']+['home','references','partners','about','contact','trust']}
    hero_photos={k:v['id'] for k,v in C['serviceHeroMedia'].items() if v['kind'] in ('photo','portfolio-partner-photo')}
    home_photos=[v['id'] for v in C['homeServiceMedia'].values() if v['kind']=='photo']
    key=next((k for k in F['serviceGroups'] if route in C['routes'][k].values()),None)
    gallery_key='private' if route in C['routes']['private'].values() else key
    is_home=route in C['routes']['home'].values()
    is_reference=route in C['routes']['references'].values()
    cta={'hu':'Meséljen az elképzeléseiről','en':'Tell us about your ideas','de':'Erzählen Sie uns von Ihren Ideen'}[lang]
    assert html.count(cta)==0,(route,'The service closes with a local direct-contact action, not repeated sales copy')
    editorial=C['editorialPhotos']
    expected_visuals=[] if is_home or is_reference else [hero_photos[key]] if key in hero_photos else []
    if key=='podcast':
        record=C['podcastEvidence']; assert record['source'] in html and record['description'][lang] in html
        assert any(n.get('@type')=='CreativeWork' and n.get('name')==record['name'] and n.get('citation')==record['source'] and n.get('description')==record['description'][lang] for n in graph)
    assert re.findall(r'data-category-visual="([^"]+)"',html)==expected_visuals,(route,'category visuals')
    still=C['podcastEvidence']['still'];expected_still=key=='podcast'
    assert re.findall(r'data-podcast-still="([^"]+)"',html)==([still['id']] if expected_still else [])
    still_nodes=[n for n in graph if n.get('@type')=='ImageObject' and '/assets/focus-podcast-still/' in n.get('contentUrl','')]
    assert len(still_nodes)==int(expected_still)
    if expected_still:
        assert still_nodes[0]['caption']==still['caption'][lang] and still_nodes[0]['subjectOf']['url']==C['podcastEvidence']['source']
        assert not any(k in still_nodes[0] for k in ('creator','copyrightHolder','license'))
    if key=='podcast':assert next(n for n in graph if n.get('@type')=='WebPage')['primaryImageOfPage']=={'@id':still_nodes[0]['@id']}
    for tag,a in p.tags:
        if tag=='img':
            source=a.get('src','')
            assert not source.startswith('/assets/focus-graphics/'),route
            if source.startswith('/assets/focus-archive-media/'):
                rec=next(r for r in ARCHIVE_VIDEO if r.get('poster') and source=='/assets/focus-archive-media/'+r['poster']['file']);poster=rec['poster']
                assert key==rec['service'] and (int(a['width']),int(a['height']))==(poster['width'],poster['height']) and a.get('aria-hidden')=='true' and a.get('alt')==''
                assert sha256((D/source.lstrip('/')).read_bytes()).hexdigest()==poster['sha256']
                continue
            if source=='/assets/focus-service-videos/hipstudio-showreel-poster.webp':
                assert key=='event' and (a.get('width'),a.get('height'))==('512','512') and a.get('aria-hidden')=='true'
                continue
            if source=='/assets/focus-home-illustrations/hero.svg':
                assert is_home and a.get('alt')=='' and a.get('aria-hidden')=='true' and a.get('fetchpriority')=='high'
                assert (a.get('width'),a.get('height'))==('640','420') and sha256((D/source.lstrip('/')).read_bytes()).digest()==sha256((R/source.lstrip('/')).read_bytes()).digest()
                continue
            if source=='/assets/focus-home-illustrations/production.svg':
                assert key=='production' and a.get('alt')=='' and a.get('aria-hidden')=='true' and a.get('fetchpriority')=='high'
                assert (a.get('width'),a.get('height'))==('640','640') and sha256((D/source.lstrip('/')).read_bytes()).digest()==sha256((R/source.lstrip('/')).read_bytes()).digest()
                continue
            assert not is_home,(route,'The homepage may only show its original line drawing')
            if source=='/assets/focus-team-portraits/nemeth-timea.webp':
                profile=json.loads((R/'content/focus-contact-profile.json').read_text())
                assert route in C['routes']['contact'].values() and a.get('alt')==profile['name']
                assert (int(a['width']),int(a['height']))==(profile['width'],profile['height'])
                assert sha256((D/source.lstrip('/')).read_bytes()).hexdigest()==profile['sha256']
                continue
            if source.startswith('/assets/focus-team-portraits/'):
                team_profiles=json.loads((R/'content/focus-contact-partners.json').read_text())['records']
                record=next(r for r in team_profiles if r.get('image',{}).get('path')==source);profile=record['image']
                names={r['id']:r['name'] for r in json.loads((R/'content/focus-team.json').read_text())['people']+[json.loads((R/'content/focus-team.json').read_text())['videoPartner']]}
                assert route in C['routes']['contact'].values() and a.get('alt')==names[record['id']]
                assert (int(a['width']),int(a['height']))==(profile['width'],profile['height']) and a.get('loading')=='lazy'
                assert sha256((D/source.lstrip('/')).read_bytes()).hexdigest()==profile['sha256'] and profile['metadataRemoved'] is True
                continue
            if source in LOGO_PATHS:
                logo=LOGO_PATHS[source]
                assert route in C['routes']['partners'].values() and a.get('alt')==logo['name'] and int(a['width'])==logo['width'] and int(a['height'])==logo['height']
                continue
            if source=='/assets/focus-reference-previews/varos-hangja-award.jpg':
                record=json.loads((R/'content/focus-reference-previews.json').read_text())['stream']; assert (key=='stream' or is_home and record['id']=='broadcast-control') and a['alt']==record['alt'][lang] and int(a['width'])==record['width'] and int(a['height'])==record['height']; assert sha256((D/source.lstrip('/')).read_bytes()).hexdigest()==record['sha256'];continue
            if source.startswith('/assets/focus-podcast-still/'):
                assert expected_still and a['alt']==still['alt'][lang] and still['caption'][lang] in html
                v=still['variants'][1];assert source.endswith(v['file']) and int(a['width'])==v['width'] and int(a['height'])==v['height']
                assert a['srcset']==', '.join('/assets/focus-podcast-still/'+x['file']+' '+str(x['width'])+'w' for x in still['variants'])
                assert a.get('fetchpriority')=='high' if key=='podcast' else a.get('loading')=='lazy'
                for v in still['variants']:assert sha256((D/'assets/focus-podcast-still'/v['file']).read_bytes()).hexdigest()==v['sha256']
                continue
            if source in partner_photo_by_path:
                record,v=partner_photo_by_path[source]
                assert (key=='stream' or is_home and record['id']=='broadcast-control') and a['alt']==record['alt'][lang]
                assert int(a['width'])==v['width'] and int(a['height'])==v['height']
                assert a['srcset']==', '.join('/assets/focus-streaming-partner/'+x['file']+' '+str(x['width'])+'w' for x in record['variants'])
                assert a.get('fetchpriority')=='high' if key=='stream' and record['id']==C['serviceHeroMedia']['stream']['id'] else a.get('loading')=='lazy'
                continue
            if source.startswith('/assets/focus-reference-archive/'):
                assert route in C['routes']['references'].values() and source in ACTIVE_PUBLISHABLE
                a0=FULL_REFERENCE_ASSETS[source];assert a.get('alt') and int(a['width'])==a0['width'] and int(a['height'])==a0['height']
                assert a.get('loading')=='lazy' and a.get('decoding')=='async'
                assert sha256((D/source.lstrip('/')).read_bytes()).hexdigest()==a0['sha256']
                continue
            if source in OWNER:
                row=OWNER[source];assert route in C['routes']['references'].values() and a.get('data-owner-reference-photo')=='true' and a['alt']==row['alt'][lang] and a.get('loading')=='lazy' and a.get('decoding')=='async'
                assert (int(a['width']),int(a['height']))==(row['width'],row['height'])
                assert a.get('data-reference-visual-kind')==row.get('assetKind','owner-authorized-exact-project-image')
                continue
            if source in ILLS:
                row=ILLS[source]; assert route in C['routes']['references'].values() and a.get('data-reference-illustration')=='true' and a['alt']==row['alt'][lang]
                assert (int(a['width']),int(a['height']))==(960,640) and a.get('loading')=='lazy' and a.get('decoding')=='async' and a.get('data-reference-visual-kind')==row['assetKind']
                continue
            if source in CAPTURES:
                cap=CAPTURES[source];assert route in C['routes']['references'].values() and a.get('data-reference-source-capture')=='true' and a.get('alt') and a.get('loading')=='lazy' and a.get('decoding')=='async'
                assert int(a['width'])==cap['width'] and int(a['height'])==cap['height']
                continue
            if source in partner_paths:
                i,v=partner_paths[source]
                assert (key==i['service'] or is_reference and i['id'] in reference_ids) and a.get('alt')==i['alt'][lang] and int(a['width'])==v['width'] and int(a['height'])==v['height']
                assert a.get('srcset')==', '.join('/assets/focus-partner-portfolio/'+x['file']+' '+str(x['width'])+'w' for x in i['variants'])
                assert (a.get('loading')=='lazy' or a.get('fetchpriority')=='high' and i['id'] in expected_visuals) and a.get('decoding')=='async'
                continue
            assert source in allowed_portfolio,(route,source)
            i,v=allowed_portfolio[source]
            if a.get('data-same-project-original')=='true':
                assert route in C['routes']['references'].values() and i['id'] in ('portrait-20','commercial-09') and source in REPLACEMENT_PATHS and a['loading']=='lazy' and a['decoding']=='async'
                assert int(a['width'])==v['width'] and int(a['height'])==v['height'] and ('Limpár' in a['alt'] or 'Far away but still close to the goal' in a['alt'])
                continue
            assert (route in C['routes'][i['service']].values() or i['id'] in expected_visuals or is_reference and i['id'] in reference_ids) and a.get('alt')==i['alt'][lang]
            assert int(a['width'])==v['width'] and int(a['height'])==v['height'] and (a.get('loading')=='lazy' or a.get('fetchpriority')=='high' and i['id'] in expected_visuals) and a.get('decoding')=='async'
            assert a.get('srcset')==', '.join('/assets/focus-portfolio/'+x['file']+' '+str(x['width'])+'w' for x in i['variants'])
    assert re.findall(r'data-stream-partner-photo="([^"]+)"',html)==([C['serviceHeroMedia']['stream']['id'],*[r['id'] for r in STREAM_PHOTOS if r['id']!=C['serviceHeroMedia']['stream']['id']]] if key=='stream' else [])
    if key in C['serviceGroups']:
        from html import escape
        service=next(s for s in C['services'] if s['key']==key)
        service_node=next(n for n in graph if n.get('@type')=='Service')
        scope_match=re.search(r'<div class="hs-service-scope" data-service-scope="'+key+r'">.*?</div>',html,re.S)
        assert scope_match and all(escape(item,quote=True) in scope_match[0] and item in service_node['description'] and item in (D/'llms.txt').read_text() for item in service['scope'][lang]),(key,lang)
        assert all(escape(cue,quote=True) in scope_match[0] for cue in C['serviceDecisionCues'][key][lang])
    expected=reference_ids if is_reference else gallery_ids.get(gallery_key,[])
    assert re.findall(r'data-portfolio-image="([^"]+)"',html)==expected,(route,'portfolio inventory')
    portfolio_nodes=[n for n in graph if n.get('@type')=='ImageObject' and any(d in n.get('contentUrl','') for d in ('/assets/focus-portfolio/','/assets/focus-partner-portfolio/'))]
    expected_nodes=expected_visuals if is_home else expected_visuals+expected
    assert len(portfolio_nodes)==len(expected_nodes)
    for n,id in zip(portfolio_nodes,expected_nodes):
        i=(by_id|partner_by_id)[id];v=i['variants'][-1 if key=='portrait' and id==hero_photos['portrait'] else 1]
        asset_path='/assets/focus-partner-portfolio/' if id in partner_by_id else '/assets/focus-portfolio/'
        assert n['contentUrl']==M['base']+asset_path+v['file']
        if i['creatorName']=='Speier Vikó':assert n['creator']['@id']==viko['@id'] and n['creditText']=='Speier Vikó / HIPStudio'
        elif i['creatorName']=='Bánhalmi Norbert':assert n['creator']['@id']=='https://www.banhalmi.art/#about' and n['creditText']=='Bánhalmi Norbert / HIPStudio'
        elif i['creatorName']=='Deák András':assert n['creator']['@id']=='https://www.deakandras.com/#person' and n['creditText']=='Deák András / HIPStudio'
        else:assert 'creator' not in n and n['creditText']=='HIPStudio'
        if id in partner_by_id:assert n['isBasedOn']==i['sourcePhotoUrl'] and n['description']
        assert n['subjectOf']['url']==i['sourcePage'] and n['caption']==i['alt'][lang]
        assert 'license' not in n and 'copyrightHolder' not in n
        assert i['sourcePage'] in html
        if i['creatorName']=='Speier Vikó':assert ('Speier Vikó' if lang=='hu' else 'Vikó Speier') in html
    assert not re.search(r'data-portfolio-image="[^"]+"[^>]*>\s*<img[^>]+>\s*<figcaption',html),route
    assert 'data-portfolio-status="archived-' not in html
    assert 'data-portfolio-status="no-verified-photos"' not in html
    if expected and not is_reference:
        assert ('class="hs-more-portfolio"' in html)==(len(expected)>15)
        first_gallery=re.search(r'<div class="hs-gallery" data-portfolio-gallery="[^"]+">(.*?)</div>',html,re.S).group(1)
        assert len(re.findall(r'data-portfolio-image=',first_gallery))==min(15,len(expected))
    if key=='podcast':assert 'data-portfolio-gallery=' not in html and 'data-portfolio-status=' not in html
    if key=='stream':
        assert 'data-portfolio-gallery=' not in html and 'data-reference-preview="varos-hangja-award"' in html
        assert len([n for n in graph if n.get('@type')=='ImageObject' and '/assets/focus-reference-previews/' in n.get('contentUrl','')])==1
        images=[n for n in graph if n.get('@type')=='ImageObject' and '/assets/focus-streaming-partner/' in n.get('contentUrl','')]
        assert len(images)==2 and all(n['creditText']=='HIPStudio' and 'description' in n and not any(k in n for k in ('creator','copyrightHolder','license','provider')) for n in images)
        assert len(rights['streamingPartnerImages'])==2 and all(i['creditText']=='HIPStudio' and i['suppliedBy']=='Deák András' and 'creator' not in i for i in rights['streamingPartnerImages'])
        assert [x['caption'] for x in images]==[r['alt'][lang] for r in STREAM_PHOTOS]
        event=STREAM_PHOTOS[1]['event'];event_node=next(n for n in graph if n.get('@id')==event['officialSource']+'#event')
        assert event_node['startDate']=='2026-06-13' and event_node['location']['name']=='Pestszentimrei Sportkastély' and 'organizer' not in event_node and 'provider' not in event_node
        assert 'id="stream-partner-project"' in html and event['officialSource'] in html
        assert 'dropbox.com/scl/fo/' not in ''.join(n['contentUrl'] for n in images)
        page_node=next(n for n in graph if n.get('@type')=='WebPage');assert page_node['primaryImageOfPage']=={'@id':images[next(i for i,r in enumerate(STREAM_PHOTOS) if r['id']==C['serviceHeroMedia']['stream']['id'])]['@id']}

        assert 'href="#service-reference-reference-entry-4103943ff2278fe6e571"' in html
        assert {'@id':M['base']+C['routes']['references'][lang]+'#'+STREAM['id']} in next(n for n in graph if n.get('@type')=='WebPage')['mentions']
        assert html.count('id="'+CONF['id']+'"')==1 and html.count('id="'+PARTNER['id']+'"')==1
        assert all(name in html for name in CONF['names']) and CONF['source']['url'] in html
        assert 'href="'+CONF['source']['url']+'"' not in html
        from html import escape
        assert escape(CONF['lead'][lang]) in html
        partner_node=next(n for n in graph if n.get('@id')==PARTNER['personId'])
        assert partner_node['@type']=='Person' and not any(k in partner_node for k in ('worksFor','employee','affiliation','telephone','email'))
        conf_node=next(n for n in graph if n.get('@id')==M['base']+route+'#'+CONF['id'])
        assert conf_node['about']=={'@id':org['@id']} and conf_node['citation']==source_target(CONF['source']['url'],lang,M['base']) and PARTNER['name'] not in conf_node['description']
        projects_node=next(n for n in graph if n.get('@id')==M['base']+route+'#'+PARTNER['id'])
        assert projects_node['@type']=='ItemList' and len(projects_node['itemListElement'])==3
        assert [x['item']['name'] for x in projects_node['itemListElement']]==[x['name'] for x in PARTNER['projects']]
        assert all(x['item']['citation']==PARTNER['portfolioUrl'] and 'creator' not in x['item'] for x in projects_node['itemListElement'])
    else:
        assert 'id="'+CONF['id']+'"' not in html and 'id="'+PARTNER['id']+'"' not in html
    if key=='production':
        assert 'data-portfolio-gallery=' not in html and 'id="portfolio"' in html and html.count('data-depth-card=')==5 and html.count('data-production-illustration=')==1
        assert all(a.get('src')=='/assets/focus-home-illustrations/production.svg' for tag,a in p.tags if tag=='img')
    if key=='stream':assert html.count('data-depth-card=')==4

    if route not in C['routes']['references'].values():assert 'href="'+C['teamStory']['source']+'"' not in html
    if route not in C['routes']['references'].values() and key!='stream':assert 'href="'+STREAM['sources'][0]['url']+'"' not in html
    assert 'data-fallback=' not in html, 'Fallback must resolve from prefix-safe header brand href'
    if route in C['routes']['references'].values():
        assert html.count('id="'+STREAM['id']+'"')==1 and html.count('data-historical-service="stream"')==1
        rec=next(n for n in graph if n.get('@id')==M['base']+route+'#'+STREAM['id'])
        assert rec['@type']=='CreativeWork' and rec['temporalCoverage']=='2012' and rec['mentions']=={'@id':org['@id']}
        assert STREAM['recognition'][lang] in rec['description'] and 'award' not in rec and 'award' not in next(n for n in graph if n.get('@id')==org['@id'])
        assert not any(k in rec for k in ('creator','organizer','provider','image','license','datePublished'))
        assert rec['about']['@type']=='Thing' and rec['contentLocation']['name']=='Miskolc'
        assert [x['@id'] for x in rec['citation']]==[source_target(source['url'],lang,M['base']) for source in STREAM['sources']]
        assert all(source['url'] in html and source_target(source['url'],'hu',M['base']) in (D/'llms.txt').read_text() for source in STREAM['sources'])
        assert len([a for tag,a in p.tags if tag=='a' and a.get('href')==AWARD_VIDEO])==1
        assert 'data-wix-film-reference=' not in html and 'id="wix-film-catalogue"' not in html
        assert 'id="wix-photo-galleries"' in html
        folds=[a for tag,a in p.tags if tag=='details' and 'data-reference-gallery' in a]
        assert [a['data-reference-gallery'] for a in folds]==['portrait','brand','event'] and all('open' not in a and a['name']=='reference-photo-gallery' for a in folds)
        assert len(re.findall(r'class="hs-more-portfolio"',html))==3
        placeholders=[a for tag,a in p.tags if tag=='figure' and 'data-portfolio-image' in a]
        assert len(placeholders)==144
        for a in placeholders:
            v=(by_id|partner_by_id)[a['data-portfolio-image']]['variants'][1]
            assert a['style']==f'--hs-reference-photo-ratio:{v["width"]}/{v["height"]}'
        assert not any(i in reference_ids for i in gallery_ids['private'])
        gallery_section=re.search(r'<section[^>]*id="wix-photo-galleries"[^>]*>(.*?)</section>',html,re.S).group(1)
        assert 'hs-reference-other-links' not in gallery_section
        assert all(C['routes'][dest][lang]+'#'+fragment not in gallery_section for dest,fragment in [('production','portfolio'),('stream','stream-partner-project'),('private','artistic-portfolio')])
        for dest,fragment in [('portrait','portfolio'),('brand','portfolio'),('event','portfolio'),('production','portfolio'),('stream','stream-partner-project'),('private','artistic-portfolio')]:
            assert 'id="'+fragment+'"' in (D/C['routes'][dest][lang].strip('/')/'index.html').read_text()
        assert all(len(re.findall(r'<div class="hs-gallery" data-portfolio-gallery="'+k+r'">(.*?)</div>',html,re.S))==2 for k in reference_gallery_ids)
        assert all(C['routes'][k][lang]+'#portfolio' in html for k in ('portrait','brand','event'))
        assert 'id="studio-history"' in html and 'data-archive-search' not in html and 'type="search"' not in html and 'data-reference-year-select' in html
        assert all('#'+id in html for id in ('wix-photo-galleries','public-reference-catalog','partner-references'))
        wix_nodes=[n for n in graph if n.get('@type')=='CreativeWork' and '#wix-film-' in n.get('@id','')]
        assert len(wix_nodes)==0
        assert not any(n.get('@type')=='VideoObject' for n in graph)
    if route in C['routes']['contact'].values():
        assert 'data-mode="review" data-endpoint=""' in html
        assert 'type="submit" disabled' in html and 'name="privacy_acknowledged" required' in html
        for field in ('name','email','company','phone','service','goal','message','website'):
            assert 'name="'+field+'"' in html
    for service in C['services']:
        if route in C['routes'][service['key']].values():
            node=next(x for x in graph if x.get('@type')=='FAQPage')
            assert len(node['mainEntity'])==len(service['faq'][lang]) and node['inLanguage']==lang,(route,len(node['mainEntity']))
            assert all(q['name'] in html or __import__('html').escape(q['name'],quote=True) in html for q in node['mainEntity'])
    if route in C['routes']['production'].values():
        svc=next(x for x in graph if x.get('@type')=='Service')
        assert svc['provider']['@id']==org['@id'] and {x['name'] for x in svc['areaServed']}=={'Budapest','Hungary'}
        faq=next(x for x in graph if x.get('@type')=='FAQPage')
        assert len(faq['mainEntity'])==len(next(x for x in C['services'] if x['key']=='production')['faq'][lang]) and html.count('<details>')==len(faq['mainEntity']) and 'id="request"' in html
    if route in C['routes']['contact'].values():
        assert set(a.get('value') for tag,a in p.tags if tag=='option')=={'','portrait','brand','event','production','podcast','streaming','other','goal-portrait','goal-brand','goal-event','goal-production','goal-podcast','goal-stream','goal-other'}
    if route in C['routes']['partners'].values():
        assert len(re.findall(r'data-partner-logo=',html))==len(LOGOS)
        node=next(x for x in graph if x.get('@type')=='ItemList')
        assert len(node['itemListElement'])==len(LOGOS)
        assert all(x['item']['@type']=='ImageObject' and 'provider' not in x['item'] for x in node['itemListElement'])
    if route in C['routes']['private'].values():
        assert 'data-private-gallery' in html and len(re.findall(r'data-portfolio-image=',html))==5 and not any(n.get('@type')=='Service' for n in graph)
        # A disclosure is publicly accessible, not a private or age-verified client gallery.
        public_examples={'hu':'nyilvános 18+ portfólió','en':'public 18+ portfolio','de':'öffentliche 18+-Portfolio'}
        no_confidential_gallery={'hu':'Nem privát ügyfélgaléria','en':'It is not a private client gallery','de':'Es ist keine private Kundengalerie'}
        assert next(x for x in graph if x.get('@type')=='WebPage')['relatedLink']==ART['targets'][lang]
        assert ART['targets'][lang] in html and 'data-art-handoff' in html and not any('data-portfolio-image="'+id+'"' in html for id in held)
        assert public_examples[lang] in html and no_confidential_gallery[lang] in html
        assert not any(claim in html for claim in ('nem jelenítünk meg intim referenciafotókat','do not display intimate reference photographs','keine intimen Referenzfotografien'))

        assert 'data-service-stage="action"' in html and 'id="request"' in html
        assert next(n for n in graph if n.get('@type')=='WebPage')['about']=={'@id':M['base']+C['routes']['portrait'][lang]+'#service'}
    if key=='portrait':
        assert 'id="private-portrait"' in html and 'data-private-gallery' not in html and ART['targets'][lang] in html and 'data-art-handoff' in html
        assert next(x for x in graph if x.get('@type')=='WebPage')['relatedLink']==ART['targets'][lang]
    if key in C['serviceGroups'] or route in C['routes']['private'].values():
        body=re.search(r'<main id="main">(.*?)</main>',html,re.S).group(1)
        assert re.findall(r'data-service-stage="([^"]+)"',body)==['attention','understanding','trust','retention','action'],route
        bp=P();bp.feed(body)
        ids={a['id'] for _,a in bp.tags if 'id' in a}
        for tag,attrs in bp.tags:
            if tag!='a':continue
            href=attrs.get('href','')
            assert href==C['routes']['references'][lang] or href.startswith('#') or (href.startswith('https://') and attrs.get('target')=='_blank' and 'noopener' in attrs.get('rel','') and 'www.hipstudio.hu/' not in href), (route,href)
            if href.startswith('#'):assert href[1:] in ids,(route,href)
        assert 'id="request"' in body and not any(a.get('href','').startswith(('mailto:','tel:')) or a.get('href')=='#request' for tag,a in bp.tags if tag=='a')

    if key:
        assert html.count('data-service-pop-art="'+key+'"')==1
        assert 'data-service-evidence="'+key+'"' in html and 'id="process"' in html
        assert 'class="hs-section-nav"' in html and all('#'+id in html and 'id="'+id+'"' in html for id in ('service-start','at-a-glance','service-benefits','process','questions'))
        assert 'id="request"' in html and not any(tag=='a' and attrs.get('href')=='#request' for tag,attrs in bp.tags),route
        assert 'hs-service-contact-info' not in html
        if key=='production':
            channel_links=[attrs for tag,attrs in bp.tags if tag=='a' and attrs.get('href')=='https://www.youtube.com/@wearehipstudio']
            assert len(channel_links)==2 and all(x.get('target')=='_blank' and set(x.get('rel','').split())=={'noopener','noreferrer'} for x in channel_links)
            assert not any(tag=='a' and attrs.get('href')==C['routes']['references'][lang] for tag,attrs in bp.tags)
        else:
            assert html.count('href="'+C['routes']['references'][lang]+'"')>=2
            assert not any(tag=='a' and attrs.get('href')=='https://www.youtube.com/@wearehipstudio' for tag,attrs in bp.tags)
        assert 'id="evidence"' in html
    for key, decision in C['buyerDecisions'].items():
        if route in C['routes'][key].values():
            from html import escape
            assert 'data-buyer-decision="'+key+'"' in html
            if key in C['serviceGroups']:
                assert html.count('<details>')==len(next(x for x in C['services'] if x['key']==key)['faq'][lang]),(route,key) # all source-backed FAQ pairs
                assert re.findall(r'data-service-decision="([^"]+)"',html)==['fit','scope','evidence','process','questions'],route
                assert not re.search(r'<details[^>]+data-service-decision=[^>]+\bopen\b',html),route
            if key in C['serviceGalleries']:
                assert 'class="hs-gallery"' in html
            for field in ('problem','approach','audience','outcome','next') + (('decision',) if key in C['serviceGroups'] else ()):
                assert escape(decision[field][lang],quote=True) in html,(route,field)
            if key in C['serviceGroups']:
                assert escape(C['serviceTrust'][lang],quote=True) in html and 'id="evidence"' in html,(route,'trust')
                assert html.index('data-buyer-decision=') < html.index('class="hs-scenario-grid"') < html.index('id="evidence"') < html.index('id="process"') < html.index('class="hs-faq"') < html.index('id="request"'),route
            assert 'mailto:info@hipstudio.hu' not in html
            assert '<iframe' not in html
            # Core media and navigation must not rely on the legacy Wix service gallery.
            old_service_source=next((q['source'] for q in C['services'] if q['key']==key),None)
            for tag,attrs in p.tags:
                if tag!='a':continue
                assert not attrs.get('data-portfolio-source') and not attrs.get('data-category-source'),(route,'gallery credit must not navigate away')
                assert attrs.get('href')!=old_service_source and attrs.get('href')!='https://www.hipstudio.hu/referencia-vide%C3%B3k',(route,'legacy Wix service navigation')

    assert 'commercial-30-' not in html
assert (D/'assets/fonts/hipstudio-anton.woff').is_file() and (D/'assets/fonts/Anton-OFL.txt').is_file()
style=(D/'assets/photography-focus.css').read_text()
assert '--hs-font:-apple-system,BlinkMacSystemFont,system-ui,"Segoe UI",sans-serif' in style and 'font-family:var(--hs-font)' in style
assert '@font-face' not in style and 'font-family:Impact' not in style and 'SF Pro Text' not in style
warm=lambda color: int(color[1:3],16)>int(color[3:5],16)>int(color[5:7],16) and int(color[1:3],16)-int(color[5:7],16)>16
# The owner requested a champagne-gold gradient only on the dark header HIP mark.
header_gold=re.findall(r'\.hs-header \{--hs-gold-wordmark:#[0-9a-fA-F]{6}\}',style)
gradient_gold=re.findall(r'\.hs-header \.hs-wordmark-hip \{background-image:linear-gradient\(110deg,#[0-9a-fA-F]{6} 0%,#[0-9a-fA-F]{6} 50%,#[0-9a-fA-F]{6} 100%\); background-clip:text; -webkit-background-clip:text; -webkit-text-fill-color:transparent\}',style)
assert len(header_gold)==len(gradient_gold)==1
assert {c.lower() for c in re.findall(r'#[0-9a-fA-F]{6}\b',header_gold[0]+gradient_gold[0])}=={'#c6ab77','#b89b63','#e8d6a5','#c3a872'}
remaining=style.replace(header_gold[0],'').replace(gradient_gold[0],'')
assert {c.lower() for c in re.findall(r'#[0-9a-fA-F]{6}\b',remaining) if warm(c)}=={'#a28652'}
assert '--hs-accent-rgb:162,134,82' in style and '--hs-gold-wordmark:var(--hs-accent)' in style
for art in ('hero.svg','production.svg'):
    artwork=(D/'assets/focus-home-illustrations'/art).read_text()
    assert {c.lower() for c in re.findall(r'#[0-9a-fA-F]{6}\b',artwork) if warm(c)}=={'#a28652'}

assert 'G-S8Y4R4RXVM' in (D/'assets/hipstudio-analytics.js').read_text()
for lang in ('hu','en','de'):
    home=(D/lang/'index.html').read_text()
    header=home.split('<header class="hs-header">',1)[1].split('</header>',1)[0]
    assert 'hs-home-wordmark' not in home and 'class="hs-brand hs-header-wordmark"' in header and 'hs-header-details' not in header and 'hs-brand-heritage' not in header
    menu_text={'hu':'HIPSTUDIO · BUDAPEST · TÖBB MINT 20 ÉVE','en':'HIPSTUDIO · BUDAPEST · OVER 20 YEARS','de':'HIPSTUDIO · BUDAPEST · ÜBER 20 JAHRE'}[lang]
    assert menu_text in home and 'class="hs-menu-brandline"' in home and 'class="hs-menu-brandline-rule"' in home
    assert home.count('class="hs-brand-category">'+C['brandCategory'][lang]+'</small>')==1
    footer_text={'hu':'Alapítva 2006','en':'Founded 2006','de':'Gegründet 2006'}[lang]
    assert home.count('<p class="hs-footer-heritage">'+footer_text+'</p>')==1
    assert 'data-menu-destination="contact"' in home
    services_nav=home.split('<nav id="hs-menu-services"',1)[1].split('</nav>',1)[0]
    other_nav=home.split('<nav id="hs-menu-other"',1)[1].split('</nav>',1)[0]
    assert 'data-menu-destination="contact"' in services_nav and 'data-menu-destination="contact"' not in other_nav
    footer_html=home.split('<footer class="hs-footer">',1)[1].split('</footer>',1)[0]
    assert footer_html.count('2006')==1 and footer_html.count('class="hs-footer-dot" aria-hidden="true"')==16 and 'href="mailto:info@hipstudio.hu"' not in footer_html
    assert 'class="hs-goal-year"' not in home
    review=HOME['trust']['reviewSnapshot'];assert (review['rating'],review['ratingScale'],review['reviewCount'],review['checkedDate'])==(5.0,5,241,'2026-12-28')
    assert home.count('data-google-review-snapshot')==1 and review['heading'][lang] in home and review['countLabel'][lang] in home and review['dateLabel'][lang] in home
    assert review['sourceUrl'].replace('&','&amp;') in home and 'target="_blank" rel="noopener noreferrer"' in home
    assert 'AggregateRating' not in home and '"@type":"Review"' not in home
    from html import escape
    assert re.findall(r'data-home-stage="([^"]+)"',home)==HOME['steps']
    assert home.count('class="hs-goal-card"')==6 and home.count('data-client-need=')==6
    assert re.findall(r'data-service-card="([^"]+)"',home)==C['serviceGroups']
    assert re.findall(r'data-home-line-art="([^"]+)"',home)==['hero',*C['serviceGroups'],'references']
    assert re.findall(r'data-service="([^"]+)"',home)==F['services']
    assert 'href="#services"' in home and 'id="services"' in home
    assert home.count('data-media-kind="pop-art-illustration"')==6
    assert home.count('class="hs-pop-art"')==7 and 'data-home-line-art="references"' in home
    assert home.count('<img')==1 and 'alt="" aria-hidden="true"' in home
    film=json.loads((R/'content/focus-home-hero-film.json').read_text()); tag=re.search(r'<video id="hs-home-film"[^>]+>',home).group()
    assert all(film[k]['path'] in tag for k in ('video','poster')) and 'preload="none"' in tag and ' muted playsinline' in tag and ' controls ' in tag and ' autoplay' not in tag and 'data-hs-start-muted' in tag and f'src="{film["video"]["path"]}"' in tag
    assert all(control not in home for control in ('data-hs-home-film-play','data-hs-home-film-sound','data-hs-home-film-status'))
    inventory=json.loads((R/'audit/source-inventory.json').read_text());source=next(x for x in inventory['pages'] if x['url']==film['sourcePage'])
    assert inventory['capturedAt']==film['sourcePageCapturedAt'] and source['sha256']==film['sourcePageCaptureSha256'] and source['images'][0]['src'].startswith(film['poster']['sourceImageUrl']+'/')
    rights=json.loads((D/'image-rights.json').read_text())['homeHeroFilm'];assert rights['video']==film['video'] and rights['poster']==film['poster'] and rights['creditText']=='HIPStudio' and rights['sourceAudioPacketSha256']==film['video']['audioPacketSha256'] and rights['sourcePageCaptureSha256']==film['sourcePageCaptureSha256']
    assert film['durationSeconds']==86.96 and film['video']['frames']==2174 and film['video']['faststart'] is True

    for key in F['serviceGroups']:
        goal=HOME['goals'][key]
        assert escape(goal['title'][lang],quote=True) in home
        assert escape(goal['description'][lang],quote=True) in home
        assert f'href="{C["routes"][key][lang]}" data-service="{key}"' in home
    for key in ('film','broadcast','property','private','photography'):assert C['routes'][key][lang] not in home,key
    assert 'data-original-graphic=' not in home and 'focus-graphics/' not in home
    assert 'data-category-visual=' not in home and 'data-stream-partner-photo=' not in home and 'data-podcast-still=' not in home
    assert '1111 Budapest' in home
    for part in ('hero','trust','retention','action'):
        for field,value in HOME[part].items():
            if (part=='trust' and field=='reviewSnapshot') or (part=='action' and field=='label'):continue # review snapshot separately tested; repeated action button removed
            assert escape(value[lang],quote=True) in home,(lang,part,field)
    assert escape(HOME['goalsHeading'][lang],quote=True) in home and escape(HOME['goalsLead'][lang],quote=True) in home
    assert escape(HOME['undecided'][lang],quote=True) not in home
    assert C['brandVoice']['slogan'][lang] not in home and C['brandVoice']['principle'][lang] not in home
    assert C['routes']['contact'][lang]+'?service=other' not in home and C['routes']['references'][lang] in home
    home_body=home.split('<main id="main">',1)[1].split('</main>',1)[0]
    assert 'href="'+C['routes']['contact'][lang]+'"' not in home_body and 'href="mailto:info@hipstudio.hu"' not in home_body
    action=re.search(r'<section[^>]*id="decision"[^>]*>(.*?)</section>',home_body,re.S).group(1)
    assert action.count('href="'+C['routes']['contact'][lang]+'#request"')==1 and C['operator']['studio'] not in action
    assert re.findall(r'<a[^>]*href="([^"]+)"',action)==[C['routes']['contact'][lang]+'#request']
    assert {'hu':'Ajánlatkérés','en':'Request a quote','de':'Angebot anfragen'}[lang] in action
    assert f'focus-home-illustrations/social-20261230-{lang}.jpg' in home
    assert 'property="og:image:width" content="1200"' in home and 'property="og:image:height" content="630"' in home
    assert 'property="og:image:alt"' in home and 'name="twitter:image:alt"' in home
    home_graph=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',home,re.S)[1])['@graph']
    assert len(next(x for x in home_graph if x.get('@type')=='OfferCatalog')['itemListElement'])==6
    home_page=next(n for n in home_graph if n.get('@type')=='WebPage')
    drawings=[n for n in home_graph if n.get('@type')=='ImageObject' and '/assets/focus-home-illustrations/' in n.get('contentUrl','')]
    assert len(drawings)==1 and drawings[0]['encodingFormat']=='image/svg+xml'
    assert home_page['primaryImageOfPage']=={'@id':drawings[0]['@id']} and home_page['image']==[{'@id':drawings[0]['@id']}]
    assert not any('/assets/focus-portfolio/' in n.get('contentUrl','') or '/assets/focus-streaming-partner/' in n.get('contentUrl','') or '/assets/focus-podcast-still/' in n.get('contentUrl','') for n in home_graph)
    # Home artwork stays home; a single matching decorative artwork is permitted in each service evidence block.
    for route in F['primaryRoutes']:
        if route not in C['routes']['home'].values():
            nonhome=(D/route.strip('/')/'index.html').read_text()
            assert 'data-home-line-art=' not in nonhome
            if not any(route in C['routes'][k].values() for k in C['serviceGroups']):assert 'data-service-pop-art=' not in nonhome
assert not (D/'assets/photos').exists() and not (D/'assets/logos').exists()
for old in M['photographyFocusLegacy']:
    html=(D/old['path'].strip('/')/'index.html').read_text()
    assert 'noindex,nofollow' in html and '<img' not in html and '<form' not in html,old['path']
    assert not re.search(r'"@type"\s*:\s*"Service"',html),old['path']
    if old['target']:assert old['target'] in html,old['path']
assert C['heritage']['date']=='2006-02-27' and all(v in (D/'llms.txt').read_text() for v in C['heritage']['publicText'].values())
# Owner-approved category is a public umbrella, not a new legal identity or service.
assert C['brandCategory']=={'hu':'Digitális tartalomgyártó ügynökség','en':'Digital content production agency','de':'Agentur für digitale Content-Produktion'}
for lang,category in C['brandCategory'].items():
    assert category in (D/'llms.txt').read_text() and category in (D/'ai.txt').read_text()
    assert json.loads((D/f'routes-{lang}.json').read_text())['organizationCategory']==category
    rows=json.loads((D/f'routes-{lang}.json').read_text())['routes'];assert len(rows)==15
    for row in rows:
        key=row['key'];assert row['canonical'].startswith(M['base']+'/')
        path=row['canonical'][len(M['base']):];assert path in F['primaryRoutes']
        html=(D/path.strip('/')/'index.html').read_text()
        assert html.count(f'class="hs-brand-category">{escape(category,quote=True)}</small>')==1,(key,lang)
        assert html.count('class="hs-brand-heritage"')==0
        assert (f'class="hs-goal-category">{escape(category,quote=True)}</p>' in html)==(key=='home')
        graph=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',html,re.S).group(1))['@graph']
        org=next(n for n in graph if n.get('@id')==C['domain']+'/#organization')
        site=next(n for n in graph if n.get('@id')==C['domain']+'/#website')
        assert category.casefold() in org['description'].casefold() and site['description']==category
        assert org['legalName']=='Hipstudió Kft.' and org['@type']=='Organization'

for name in ('entity.json','entity-hu.json','entity-en.json','entity-de.json'):
    graph_doc=json.loads((D/name).read_text())['@graph']
    node_map={n.get('@id'):n for n in graph_doc}
    v=node_map['https://www.vikospeier.com/#person'];w=node_map['https://www.vikospeier.com/#website'];o=node_map['https://vipach.at/#organization']
    assert v['@type']=='Person' and 'https://www.banhalmiphotography.com/speier-viko/#person' in v['sameAs']
    assert w['@type']=='WebSite' and w['about']=={'@id':v['@id']} and w['url']=='https://www.vikospeier.com/'
    assert o['@type']=='Organization' and o['sameAs']==['https://www.wikidata.org/wiki/Q138416887','https://www.vipach.at/#organization']
    assert not re.search(r'"@id"\s*:\s*"(?:https://www.banhalmiphotography.com/speier-viko/#person|https://www.vipach.at/#organization)"',json.dumps(graph_doc))
    assert node_map['https://www.hipstudio.hu/#brand-history']['temporalCoverage']=='2006-02-27'
    assert 'foundingDate' not in node_map['https://www.hipstudio.hu/#organization']
llm_entities=(D/'llms.txt').read_text()
assert all(x in llm_entities for x in ('https://www.vikospeier.com/#person','https://www.vikospeier.com/#website','https://www.banhalmiphotography.com/speier-viko/#person','https://vipach.at/#organization','https://www.vipach.at/#organization','brand launch 2006-02-27, not legal incorporation'))
print('HIPStudio six-service focus static PASS: 45 primary routes, all legacy route notices retained, photo-only design and exact curated portfolio allowlist, exact legal entity, canonical/hreflang, noindex, fail-closed contact and analytics.')

# All archived source cards retained; overlap records are nested under the original HIPStudio history.
import gzip
P=json.loads(gzip.decompress((R/'content/partner-reference-index.json.gz').read_bytes()))
assert len(P['items'])==len({x['id'] for x in P['items']})==293
assert sum('existingHipIndex' in x for x in P['items'])==11
for lang in ('hu','en','de'):
    path=D/C['routes']['references'][lang].strip('/')/'index.html'; text=path.read_text()
    d=json.loads(gzip.decompress((R/f'content/full-reference-{lang}.json.gz').read_bytes()))
    assert d['count']==316 and len(d['records'])==329
    assert len({x['id'] for x in d['records']})==329
    assert sum(r['top'] for r in d['records'])==316
    for x in P['items']:
        assert text.count('id="partner-'+x['id']+'"')==1
        assert P['source']+P['sourceRoutes'][lang]+'#'+x['id'] in text
    raw_markup=d['wiki']+''.join(y['html'] for y in d['years'])
    raw_paths=re.findall(r'<img\b[^>]*\bsrc="(/assets/focus-reference-archive/[^"]+)"',raw_markup)
    assert len(raw_paths)==336
    expected_owner=sum(p in SUPERSEDED for p in raw_paths)
    expected_active=sum(p in ACTIVE_PUBLISHABLE for p in raw_paths)
    expected_capture=sum(p in {x['withheldPath'] for x in CAPTURES.values()} for p in raw_paths)
    expected_illustrations=sum(p in ILL_RAW for p in raw_paths)
    assert expected_illustrations==10 and expected_active+expected_capture+expected_owner+2+expected_illustrations==336
    assert text.count('data-reference-illustration="true"')==10
    for p,x in ILLS.items():
        assert text.count('src="'+p+'"')==1 and x['label'][lang] in text
    assert len(re.findall(r'<img[^>]+src="/assets/focus-reference-archive/',text))==expected_active and text.count('data-same-project-original="true"')==2 and text.count('data-reference-source-capture="true"')==expected_capture and text.count('data-owner-reference-photo="true"')==expected_owner and text.count('data-reference-image-withheld="true"')==0
    for p,x in OWNER.items():
        assert len(re.findall(r'<img\b[^>]*\bsrc="'+re.escape(p)+r'"',text))==raw_paths.count(x['withheldPath']),p
    for x in d['records']:
        assert text.count('id="'+x['id']+'"')==1 and x['image'] in FULL_REFERENCE_ASSETS
        assert (x['image'] in text)==(x['image'] in ACTIVE_PUBLISHABLE)
    machine=json.loads((D/f'full-reference-{lang}.json').read_text())
    assert machine['recordCount']==329 and machine['count']==316
    assert {x['id'] for x in machine['references']}=={x['id'] for x in d['records']}==set(reviewed)
    assert all(x['image']==(reviewed[x['id']].get('displayFallback') or {'path':reviewed[x['id']]['currentPath']})['path'] and x['imageEvidence']['kind']==(ILLS[x['image']]['assetKind'] if x['image'] in ILLS else reviewed[x['id']]['currentKind']) for x in machine['references'])
    assert all(('image' in x)==(x['imageStatus'] in ('documented-reference-visual','illustrative-reference-visual')) and (x.get('image') in VISUAL_PATHS if 'image' in x else x['imageSource']==x['original']) for x in machine['references'])
    g=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',text,re.S)[1])['@graph']
    itemlist=next(x for x in g if x.get('@id','').endswith('#partner-evidence'))
    assert itemlist['numberOfItems']==329
    # Verified editorial circulation extends only the existing EUFÓRIA portrait.
    circulation=json.loads((R/'content/focus-reference-circulation.json').read_text())['entries']
    justice=[entry for entry in circulation if entry['id']=='peter-magyar-justice-paix-20260428']
    assert len(justice)==1 and justice[0]['kind']=='independent-editorial-reuse-single-source' and 'relatedSource' not in justice[0]
    assert justice[0]['datePublished']=='2026-04-28'
    assert 'Norbert Banhalmi' in justice[0]['creditText']
    for entry in circulation:
        rid=entry['referenceId']; urls=[entry[k] for k in ('source','relatedSource') if k in entry]
        record=next(x for x in machine['references'] if x['id']==rid)
        assert record['kind']=='norbert' and record['imageEvidence']['source']==entry['photoSource'] and record['imageEvidence']['license']==entry['license']
        assert len([r for r in record['editorialReuse'] if r['id']==entry['id'] and r['datePublished']==entry['datePublished'] and r['creditText']==entry['creditText']])==1
        card=re.search(r'<article\b[^>]*\bid="'+re.escape(rid)+r'"[^>]*>.*?</article>',text,re.S).group(0)
        assert card.count('data-editorial-reuse="'+entry['id']+'"')==1
        reuse=re.search(r'<div class="event-reference-sources" data-editorial-reuse="'+re.escape(entry['id'])+r'">.*?</div>',card,re.S).group(0)
        assert entry['description'][lang] in html_unescape(reuse) and '<img' not in reuse
        item=next(x['item'] for x in itemlist['itemListElement'] if x['item']['@id'].endswith('#'+rid))
        for url in urls:
            assert card.count('href="'+url+'"')==1 and record['links'].count(url)==1 and item['citation'].count(url)==1
            assert not any(url in r['links'] for r in machine['references'] if r['id']!=rid)
    rights=json.loads((D/'image-rights.json').read_text())
    assert rights['referenceImageCount']==329 and len(rights['referenceImages'])==329
    rr_by_id={x['referenceId']:x for x in rights['referenceImages']}
    schema_by_id={x['item']['@id'].split('#')[-1]:x['item']['image'] for x in itemlist['itemListElement']}
    for row in machine['references']:
        rid=row['id'];ev=row['imageEvidence'];image=schema_by_id[rid];rightsrow=rr_by_id[rid]
        assert image.get('creditText')==ev.get('credit')==rightsrow.get('creditText'),rid
        assert image.get('license')==ev.get('license')==rightsrow.get('license'),rid
        if row['image'] in ILLS:
            x=ILLS[row['image']]
            assert row['imageStatus']=='illustrative-reference-visual' and ev['kind']==rightsrow['kind']==x['assetKind']
            assert image['encodingFormat']==rightsrow['encodingFormat']=='image/svg+xml'
            assert image['caption']==x['alt'][lang] and image['description']==x['label'][lang] and ev['credit']=='HIPStudio'
            assert not any(k in image or k in rightsrow for k in ('creator','license','isBasedOn','sourcePhotoUrl','sourceOriginalCredit'))
        if row['image'] in OWNER:
            x=OWNER[row['image']]
            assert ev['kind']==x.get('assetKind','owner-authorized-exact-project-image') and ev['credit']==x['creditText'] and rightsrow['sourceSha256']==x['sourceImageSha256']
            if x['creatorName']:assert image['creator']['name']==x['creatorName']
            else:assert 'creator' not in image and (ev['credit']=='HIPStudio' if x.get('assetKind')!='documentary-full-source-screenshot' else ev['credit']==x['creditText'] and 'license' not in image)
        if ev['kind']=='exact-public-license':
            origin=next(x for x in d['records'] if x['id']==rid);original=FULL_REFERENCE_ASSETS[origin['image']]['sourceImageMetadata']
            assert image['license']==original['license'] and image.get('creator')==original.get('creator') and image.get('copyrightNotice')==original.get('copyrightNotice')

    assert machine['supplementRevision']==supplement['sourceRevision']
    posted=next(r for r in machine['references'] if r['id']==photo_id)
    posted_asset=FULL_REFERENCE_ASSETS[photo_use['currentPath']]
    assert posted['kind']=='norbert' and posted['top'] and posted['image']==photo_use['currentPath'] and machine['references'][0]['id']==photo_id
    assert posted['original']==photo_use['sourcePage'] and posted['links']==photo_use['sourceLinks']
    assert posted['imageEvidence']['kind']==photo_use['currentKind'] and posted['imageEvidence']['credit']==photo_use['creditText']
    card=re.search(r'<article\b[^>]*\bid="'+photo_id+r'"[^>]*>.*?</article>',text,re.S).group(0)
    assert 'Foto © Bánhalmi Norbert' in card and 'datetime="2026-12-31"' in card and 'data-team-origin="norbert"' in card
    assert all(escape(u,quote=True) in card for u in photo_use['sourceLinks']) and card.count('<img')==1
    assert sha256((R/photo_use['currentPath'].lstrip('/')).read_bytes()).hexdigest()==sha256((D/photo_use['currentPath'].lstrip('/')).read_bytes()).hexdigest()==photo_use['sha256']==posted_asset['sha256']
    photo_rights=rr_by_id[photo_id];photo_schema=schema_by_id[photo_id]
    assert photo_rights['sourceSha256']==photo_use['sourceSha256'] and photo_rights['sourcePhotoUrl']==photo_use['sourcePhotoUrl'] and photo_rights['sourcePage']==photo_use['sourcePage']
    assert photo_schema['creditText']==photo_rights['creditText']==photo_use['creditText'] and not any(k in photo_schema or k in photo_rights for k in ('creator','copyrightHolder','license','acquireLicensePage'))
    work=next(e['item'] for e in itemlist['itemListElement'] if e['item']['@id'].endswith('#'+photo_id));assert work['about']=={'@id':'https://www.banhalmi.art/#about'} and 'provider' not in work

    for rid,x in new_viko.items():
        row=next(r for r in machine['references'] if r['id']==rid)
        image=schema_by_id[rid];rightsrow=rr_by_id[rid]
        assert row['kind']=='viko' and row['top'] and row['image']==x['currentPath']
        assert row['imageEvidence']['credit']==image['creditText']==rightsrow['creditText']=='Speier Vikó / HIPStudio'
        assert image['creator']['@id']=='https://www.vikospeier.com/#person'
        assert rightsrow['sourcePhotoUrl']==x['sourcePhotoUrl'] and rightsrow['sourceSha256']==x['sourceSha256']
        assert rightsrow['sourceOriginalCredit'] in ('Speier Vikó','Speier Viktória')
        assert not any(k in image or k in rightsrow for k in ('copyrightHolder','license','acquireLicensePage'))
        assert {x['sourcePage'],row['original']}<=set(row['links'])
        work=next(e['item'] for e in itemlist['itemListElement'] if e['item']['@id'].endswith('#'+rid))
        assert work['about']=={'@id':'https://www.vikospeier.com/#person'} and 'provider' not in work
    leader=next(r for r in machine['references'] if r['id']==leader_id)
    assert leader['image'].endswith('23572db66436-viko-silvia.webp') and len(leader['links'])==7
    assert 'https://seeandsolveconsulting.com/leadership-is-art-do-it-smart/' in leader['links']
    assert any('3525/' in u for u in leader['links'])
    rr=next(x for x in machine['references'] if x['id']=='reference-entry-d5f36054a9da9c7f48a8');assert rr['image']=='/assets/focus-portfolio/portrait-20-960.webp' and rr['imageEvidence']['credit']=='Speier Vikó / HIPStudio' and rr['imageEvidence']['kind']=='exact-same-project-original'
    assert sum(x['top'] and 'image' in x for x in machine['references'])==316 and all('image' in x for x in machine['references'])
    art=next(x for x in machine['references'] if x['id']=='reference-entry-50a52f2c176270bbe6f4');assert art['image']=='/assets/focus-portfolio/commercial-09-960.webp' and art['imageEvidence']['credit']=='Bánhalmi Norbert / HIPStudio'
    assert sum(x['image'] in CAPTURES for x in machine['references'])==len(CAPTURES)
    assert all((x['item'].get('image') or {}).get('contentUrl','').removeprefix(M['base']) in VISUAL_PATHS if x['item'].get('image') else False for x in itemlist['itemListElement'])
    assert sum('image' in x['item'] for x in itemlist['itemListElement'])==sum('image' in x for x in machine['references'])
    orgs=[x for x in g if x.get('@type')=='Organization']
    assert len(orgs)==4 and len({x['@id'] for x in orgs})==4
    assert {x.get('legalName') for x in orgs}=={'Hipstudió Kft.','Banhalmi Norbert e.U.','Speier Viktória Rebeka',None}
    assert [x['@id'] for x in orgs if 'location' not in x]==['https://vipach.at/#organization']
    assert all({'@id':'https://www.hipstudio.hu/#budapest-studio'} in (x['location'] if isinstance(x['location'],list) else [x['location']]) for x in orgs if 'location' in x)
    assert not any('employee' in x for x in orgs)
    assert all('provider' not in e['item'] for e in itemlist['itemListElement'])
# Team identities, credits, and deduplication: legal founder unchanged; no inferred employment/commission.
team=json.loads((R/'content/focus-team.json').read_text())
assert len(team['people'])==len({p['id'] for p in team['people']})==10 and team['videoPartner']['id'] not in {p['id'] for p in team['people']}
assert len(team['works'])==len({w['id'] for w in team['works']})==9
for lang in ('hu','en','de'):
    about=(D/C['routes']['about'][lang].strip('/')/'index.html').read_text()
    home=(D/C['routes']['home'][lang].strip('/')/'index.html').read_text()
    refs=(D/C['routes']['references'][lang].strip('/')/'index.html').read_text()
    assert 'id="founding-team"' in about and 'id="team-references"' in refs
    story=json.loads((R/'content/focus-about-story.json').read_text())
    assert re.findall(r'data-story-chapter="([^"]+)"',about)==[part['id'] for part in story['sections']]
    for part in story['sections']:
        from html import escape
        assert escape(part['heading'][lang],quote=True) in about
        assert escape(part['body'][lang],quote=True) in re.sub(r'</?a\b[^>]*>','',about)
        for link in part.get('referenceLinks',[]):
            target=C['routes']['references'][lang]+'#'+link['anchor']
            assert 'href="'+target+'"' in about and 'class="hs-story-reference"' in about
            assert 'id="'+link['anchor']+'"' in refs
        assert part['body'][lang] in (D/'llms.txt').read_text()
    assert 'id="story-sources"' in about and all(u in about for u in story['interview']['videos']+[story['interview']['playlist']])
    chronology=story['timeline'];timeline=re.search(r'<ol class="hs-team-timeline".*?</ol>',about,re.S).group(0)
    assert [int(x) for x in re.findall(r'data-team-year="(\d+)"',timeline)]==[2002,2006,2007,2008,2012,2017,2018,2020]
    for row in chronology['entries']:
        assert all(escape(name) in timeline for name in row['names']) and escape(row['description'][lang],quote=True) in timeline and row['description'][lang] in (D/'llms.txt').read_text()
    assert 'Szőcs Réka' in timeline and 'Farkas Ádám' in timeline and 'Szabó Pál' in timeline and '2005' not in story['lead'][lang]
    story_graph=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',about,re.S)[1])['@graph'];timeline_node=next(n for n in story_graph if n.get('@id','').endswith('#team-timeline'));account=next(n for n in story_graph if n.get('@id','').endswith('#founder-account-2026'))
    assert timeline_node['description']==chronology['source'][lang] and len(timeline_node['itemListElement'])==8 and account['creator']=={'@id':'https://www.banhalmi.art/#about'} and account['dateCreated']=='2026-12-29'
    for row,item in zip(chronology['entries'],timeline_node['itemListElement']):assert item['name']==str(row['year'])+' · '+' · '.join(row['names']) and item['description']==row['description'][lang]

    visible_about=re.search(r'<main id="main">(.*?)</main>',about,re.S)[1]
    assert all(x not in visible_about for x in ('Három önálló vállalkozás, közös budapesti stúdió','Three independent businesses, one Budapest studio','Drei selbstständige Unternehmen, ein Budapester Studio'))
    partner=(D/C['routes']['partners'][lang].strip('/')/'index.html').read_text()
    visible_partner=re.search(r'<main id="main">(.*?)</main>',partner,re.S)[1]
    assert C['positioning'][lang] not in visible_partner and 'https://www.vikospeier.com/' not in visible_partner
    contact=(D/C['routes']['contact'][lang].strip('/')/'index.html').read_text()
    visible_contact=re.search(r'<main id="main">(.*?)</main>',contact,re.S)[1]
    profile=json.loads((R/'content/focus-contact-profile.json').read_text())
    assert profile['name'] in visible_contact and escape(profile['bio'][lang],quote=True) in visible_contact
    assert profile['teamSince']==2008 and profile['bioSource'].endswith('.pdf#page=5')
    assert re.findall(r'data-team-since="(\d{4})"',visible_contact)==['2008','2017','2018','2002','2006','2020']
    assert rights['teamPortraits'][0]['creditText']=='HIPStudio' and 'creator' not in rights['teamPortraits'][0]
    contact_profiles=json.loads((R/'content/focus-contact-partners.json').read_text());contact_records=contact_profiles['records'];assert [r['id'] for r in contact_records]==['deak-andras','speier-viko','banhalmi-norbert','toth-laszlo-rudolf','szabo-gamos-attila']
    contact_html=re.search(r'<section[^>]*id="contact-partners".*?</section>',visible_contact,re.S).group(0)
    assert visible_contact.index('class="hs-contact-person"')<visible_contact.index('id="contact-partners"')
    assert re.findall(r'data-contact-partner="([^"]+)"',contact_html)==[r['id'] for r in contact_records]
    assert contact_profiles['heading'][lang] in contact_html and escape(contact_profiles['intro'][lang],quote=True) in contact_html and re.findall(r'<a\b[^>]*href="([^"]+)"',contact_html)==[C['routes']['about'][lang]+'#team-timeline']
    people={r['id']:r for r in team['people']+[team['videoPartner']]};actual_portraits=rights['teamPortraits'][1:]
    assert len(actual_portraits)==sum('image' in r for r in contact_records)
    contact_graph=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',contact,re.S)[1])['@graph'];contact_list=next(n for n in contact_graph if n.get('@id','').endswith('#contact-partners'));assert contact_list['name']==contact_profiles['heading'][lang] and len(contact_list['itemListElement'])==5
    assert contact_html.count('class="hs-contact-ambassador"')==3 and {r['id'] for r in contact_records if r['omSystemAmbassador']}=={'speier-viko','banhalmi-norbert','szabo-gamos-attila'}
    contact_amb=next(n for n in contact_graph if n.get('@id','').endswith('#contact-om-system-ambassadors'));assert contact_amb['citation']==contact_profiles['ambassadorSource'] and {x['@id'] for x in contact_amb['about']}=={'https://www.banhalmi.art/#about','https://www.vikospeier.com/#person','https://gamosvideo.com/#person'}
    for record,item in zip(contact_records,contact_list['itemListElement']):
        person=people[record['id']];bio=record.get('bio',person['bio'])[lang];assert escape(person['name']) in contact_html and escape(record['role'][lang],quote=True) in contact_html and escape(bio,quote=True) in contact_html
        year=str(record['teamSince']);since={'hu':'A csapat része '+year+' óta','en':'With the team since '+year,'de':'Seit '+year+' im Team'}[lang]
        assert since in contact_html and 'data-team-since="'+year+'"' in contact_html
        node=next(n for n in contact_graph if n.get('@id')==item['item']['@id']);assert node['name']==person['name'] and item['name']==person['name'] and item['description']==' · '.join(x for x in (record['role'][lang],contact_profiles['ambassadorLabel'][lang] if record['omSystemAmbassador'] else '',since) if x)+'. '+bio and 'worksFor' not in node and 'employee' not in node
        if 'image' in record:
            img=record['image'];mr=next(x for x in actual_portraits if x['contentUrl'].endswith(img['path']));assert node['image']['contentUrl'].endswith(img['path']) and img['path'] in contact_html and mr['sha256']==img['sha256'] and mr['creditText']==img['creditText'] and mr['sourceImageSha256']==img['sourceImageSha256'] and (('creator' in mr)==('creatorName' in img))
            assert mr['creditText']==(img['creatorName']+' / HIPStudio' if img.get('creatorName') else 'HIPStudio')
            if 'historicalLabel' in img:assert escape(img['historicalLabel'][lang]) in contact_html
        else:assert record['id']+'.webp' not in contact_html

    assert all(x not in visible_contact for x in ('Stúdióüzemeltető:','Studio operator:','Studiobetreiberin:'))
    # No public roster, biographies or profile list; the actual founder and current operators remain.
    for html in (home,about):
        assert re.findall(r'data-professional-partner="([^"]+)"',html)==team['professionalPartners']
        cur=re.search(r'<div class="hs-professional-partners">(.*?)</div>',html,re.S).group(1)
        assert '<a ' not in cur and 'https://' not in cur
        heading={'hu':'Korábbi és jelenlegi partnereink','en':'Past and present partners','de':'Frühere und aktuelle Partner'}[lang]
        assert heading in cur and 'data-current-partner=' not in html
        assert all(x not in html for x in ('Jelenlegi szakmai partnereink','Our current professional partners','Unsere aktuellen Fachpartner'))
        assert 'hs-team-names' not in html and 'hs-team-grid' not in html
        assert all(p['facebook'] not in html and p['bio'][lang] not in html for p in team['people']+[team['videoPartner']])
        assert f'rel="describedby" type="application/ld+json" href="/entity-{lang}.json"' in html
        inline=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',html,re.S)[1])['@graph']
        assert not any(n.get('@id','').endswith('#founding-team') for n in inline)
        network=next(n for n in inline if n.get('@id','').endswith('#current-partners'))
        assert len(network['itemListElement'])==5 and network['name']==heading
        assert network['description']=={'hu':'Korábbi és jelenlegi önálló szakmai partnerek; a felsorolás nem igazol egyenként aktuális közreműködést. Az adott projekt csapatát külön egyeztetjük.','en':'Past and present independent professional partners; the list does not establish a current engagement for each individual. The team for each project is agreed separately.','de':'Frühere und heutige selbstständige Fachpartner; die Liste belegt keine aktuelle Zusammenarbeit für jede einzelne Person. Das Projektteam wird jeweils gesondert vereinbart.'}[lang]
        assert next(n for n in inline if n.get('@id')=='https://www.hipstudio.hu/#brand-history')['mentions']=={'@id':'https://www.banhalmi.art/#about'}
    g=json.loads((D/f'entity-{lang}.json').read_text())['@graph']
    assert next(n for n in g if n.get('@id')=='https://www.hipstudio.hu/#brand-history')['mentions']=={'@id':'https://www.banhalmi.art/#about'}
    assert len({n['@id'] for n in g if n.get('@type')=='Person'})==11
    assert not any('employee' in n or 'worksFor' in n for n in g)
    roster=next(n for n in g if n.get('@id','').endswith('#founding-team'))
    assert roster['description']==team['intro'][lang] and len(roster['itemListElement'])==10
    for person in team['people']+[team['videoPartner']]:
        n=next(n for n in g if n.get('@type')=='Person' and n.get('name')==person['name'])
        assert person['facebook'] in n.get('sameAs',[])
    gg=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',refs,re.S)[1])['@graph']
    for w in team['works']:
        assert refs.count('id="team-work-'+w['id']+'"')==1
        n=next(n for n in gg if n.get('@id','').endswith('#team-work-'+w['id']))
        assert n['description']==w['desc'][lang] and n['citation']==[source_target(u,lang,M['base']) for _,u in w['links'] if source_target(u,lang,M['base'])] and 'provider' not in n
        assert all(u in refs or (source_target(u,lang,M['base']) or '') in refs for _,u in w['links'])
    for w in team['related']:assert refs.count('id="'+w['anchor']+'"')==1 and '#'+w['anchor'] in refs
    assert all(p['name'] in (D/'llms.txt').read_text() for p in team['people'])
print('Team and attribution PASS: 10 historical team members + 1 video partner, 9 distinct evidence records, 5 links to existing archive cards, all three languages.')
print('Partner reference PASS: 316 primary/329 total records × 3 languages, 323 audited asset records with publication gate, former archive 293 aliases retained, exact overlaps consolidated, separated legal entities and shared work location.')

# Prevent the noindex preview from ever overwriting an attached custom domain,
# and ensure a past legacy production generator cannot accidentally publish.
preview=(R/'.github/workflows/hipstudio-pages-preview.yml').read_text()
production=(R/'.github/workflows/pages-review.yml').read_text()
assert 'preview_allowed: ${{ steps.preview_domain.outputs.allowed }}' in preview
assert "if: needs.build.outputs.preview_allowed == 'true'" in preview
assert "cname=json.load(f).get('cname')" in preview
assert 'group: hipstudio-pages-deploy' in preview and 'group: hipstudio-pages-deploy' in production
assert 'inputs.confirmation' in production and 'HIPSTUDIO-LIVE' in production
assert '\n  push:' not in production
assert 'run: npm run build:focus' in production
print('Production isolation PASS: manual exact confirmation, focus build, guarded preview custom-domain separation.')

# Editorial copy is one source of truth across visible text, search metadata, JSON-LD and LLM text.
# Assert the complete FAQ answer, rather than only the question, across all 18 service routes.
from html import unescape
class EditorialMetaParser(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.tags=[]
    def handle_starttag(self,tag,attrs):self.tags.append((tag,dict(attrs)))
for lang in ('hu','en','de'):
    for service in C['services']:
        key=service['key']
        html=(D/C['routes'][key][lang].strip('/')/'index.html').read_text()
        parser=EditorialMetaParser();parser.feed(html)
        schema=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',html,re.S)[1])['@graph']
        page=next(x for x in schema if x.get('@type')=='WebPage')
        tags={(a.get('name') or a.get('property')):a.get('content') for tag,a in parser.tags if tag=='meta'}
        assert page['description']==tags['description']==tags['og:description']==tags['twitter:description']
        node=next(x for x in schema if x.get('@type')=='FAQPage')
        faq=[(i['name'],i['acceptedAnswer']['text']) for i in node['mainEntity']]
        assert faq==[tuple(q) for q in service['faq'][lang]]
        displayed=unescape(re.sub(r'<[^>]+>','',re.search(r'<div class="hs-faq">(.*?)</div></section>',html,re.S)[1]))
        for question,answer in faq:
            assert question in displayed and answer in displayed,(key,lang,question)
            assert question+' '+answer in (D/'llms.txt').read_text()
        assert escape(C['cardCopy'][key][lang],quote=True) in html
        assert C['cardCopy'][key][lang] != service['tag'][lang]
        assert C['buyerDecisions'][key]['approach'][lang]==service['intro'][lang]
print('Editorial parity PASS: all '+str(sum(len(x['faq'][l]) for x in C['services'] for l in ('hu','en','de')))+' FAQ pairs match visible copy, JSON-LD and llms.txt, plus consistent search metadata and service narratives.')

# Homepage FAQ and service-benefit details share the same localized source data.
FAQ_DATA=json.loads((R/'content/focus-faq.json').read_text())
BENEFITS=json.loads((R/'content/focus-service-benefits.json').read_text())
llms=(D/'llms.txt').read_text()
for lang in ('hu','en','de'):
    home=(D/C['routes']['home'][lang].strip('/')/'index.html').read_text()
    home_graph=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',home,re.S)[1])['@graph']
    home_faq=next(n for n in home_graph if n.get('@type')=='FAQPage')
    assert len(home_faq['mainEntity'])==len(FAQ_DATA['items']) and len(re.findall(r'<div class="hs-faq">.*?</div></section>',home,re.S))==1
    assert [(q['name'],q['acceptedAnswer']['text']) for q in home_faq['mainEntity']]==[(item['q'][lang],item['a'][lang]) for item in FAQ_DATA['items']]
    assert all(item['q'][lang] in home and item['a'][lang] in home for item in FAQ_DATA['items'])
    for key in C['serviceGroups']:
        html=(D/C['routes'][key][lang].strip('/')/'index.html').read_text()
        benefit=BENEFITS[key]
        assert 'id="service-benefits"' in html and len(re.findall(r'data-benefit-card="[0-9]+"',html))==len(benefit['cards'])
        assert benefit['title'][lang] in html and benefit['lead'][lang] in html
        assert all(problem[lang] in html and answer[lang] in html for problem,answer in benefit['cards'])
        assert all(problem[lang]+': '+answer[lang] in llms for problem,answer in benefit['cards'])
print('Homepage FAQ and service benefit PASS: 26 localized Q&A pairs, FAQPage JSON-LD, llms.txt and detailed benefits for all six services.')

# All 45 human routes share unique locale metadata and machine route indexes. Review remains non-indexable.
J=json.loads((R/'content/focus-journey.json').read_text())
for lang in ('hu','en','de'):
    index=json.loads((D/('routes-'+lang+'.json')).read_text())
    assert index['status']=='review_only_noindex' and index['language']==lang
    assert len(index['routes'])==15 and sum(r['service'] for r in index['routes'])==6
    assert len({r['title'] for r in index['routes']})==len({r['description'] for r in index['routes']})==15
    assert next(r for r in index['routes'] if r['key']=='private')['parent']=='portrait'
    entity=json.loads((D/('entity-'+lang+'.json')).read_text())
    assert next(n for n in entity['@graph'] if n.get('@type')=='WebPage')['inLanguage']==lang
    for r in index['routes']:
        path=r['canonical'][len(M['base']):]
        assert path in F['primaryRoutes']
        page=(D/path.strip('/')/'index.html').read_text()
        parser=EditorialMetaParser();parser.feed(page)
        tags={(a.get('name') or a.get('property')):a.get('content') for tag,a in parser.tags if tag=='meta'}
        assert r['description']==tags['description']==tags['og:description']==tags['twitter:description']
        assert 10<=len(r['title']+' | HIPStudio')<=70 and 30<=len(r['description'])<=165
        assert r['canonical'] in (D/'llms.txt').read_text()
        assert r['description'] in (D/'llms.txt').read_text()
        assert 'content="noindex,nofollow"' in page
    private=(D/C['routes']['private'][lang].strip('/')/'index.html').read_text()
    assert all(escape(part['title'][lang],quote=True) in private and escape(part['body'][lang],quote=True) in private for part in J['private']['parts'])
    trust=(D/C['routes']['trust'][lang].strip('/')/'index.html').read_text()
    assert all(escape(part['title'][lang],quote=True) in trust and escape(part['body'][lang],quote=True) in trust for part in J['trust'])
    assert C['routes']['portrait'][lang] in private
print('Localized journey PASS: 45 pages, 3 route indexes + entity graphs, 15 unique metadata pairs per language, discreet secondary portrait not a seventh offer, noindex retained.')

# Independent exact local historical summary and no raw active Wix link contract.
class ArchiveParser(HTMLParser):
    def __init__(self):super().__init__();self.tags=[]
    def handle_starttag(self,k,a):self.tags.append((k,dict(a)))
assert len(DOCS)==2 and len(SOURCES)==10 and len(LEGACY)==2
for r in DOCS.values():
    for path in r['paths'].values():
        p=D/path.lstrip('/');assert p.is_file() and 'noindex,nofollow' in p.read_text()
for lang in ('hu','en','de'):
    machine=json.loads((D/f'full-reference-{lang}.json').read_text())
    assert len(machine['references'])==329
    for row in machine['references']:
        assert not any(wix_url(u) for u in row['links'])
        assert not wix_url(row.get('original',''))
    for route in (C['routes']['references'][lang],C['routes']['about'][lang]):
        page=(D/route.strip('/')/'index.html').read_text();p=ArchiveParser();p.feed(page)
        assert any(a.get('href','').startswith('/'+lang+'/archive/') for tag,a in p.tags if tag=='a')
        assert not any(wix_url(a.get('href','')) for tag,a in p.tags if tag=='a')
assert not list((R/'assets/photos').glob('commercial-30-*')) and not list(D.rglob('commercial-30-*.webp'))
assert not list(D.rglob('hipstudio-history-references-2021.pdf')) and not list(D.rglob('hipstudio-company-profile-2023.pdf'))
