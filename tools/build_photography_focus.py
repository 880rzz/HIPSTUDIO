# coding: utf-8
"""Render owner-approved photography focus into the existing review artifact only."""
from pathlib import Path
from html import escape
import hashlib, json, os, re, shutil, posixpath
from full_reference_archive import render as render_full_reference, schema_list, publish_assets as publish_reference_assets, machine_archive, reference_rights_manifest, DOCS as FULL_REFERENCE_DOCS

R=Path(__file__).resolve().parents[1]
D=R/'dist-platform'
C=json.loads((R/'content/photography-focus.json').read_text(encoding='utf-8'))
J=json.loads((R/'content/focus-journey.json').read_text(encoding='utf-8'))
HOME_JOURNEY=json.loads((R/'content/focus-home-journey.json').read_text(encoding='utf-8'))
HOME_HERO_FILM=json.loads((R/'content/focus-home-hero-film.json').read_text(encoding='utf-8'))
ARCHIVE_MEDIA=json.loads((R/'content/focus-archive-media.json').read_text(encoding='utf-8'))
ARCHIVE_AUDIO=ARCHIVE_MEDIA['audio']
ARCHIVE_VIDEOS=ARCHIVE_MEDIA['videos']
CONTACT_PROFILE=json.loads((R/'content/focus-contact-profile.json').read_text(encoding='utf-8'))
ABOUT_STORY=json.loads((R/'content/focus-about-story.json').read_text(encoding='utf-8'))
FAQ_DATA=json.loads((R/'content/focus-faq.json').read_text(encoding='utf-8'))
FAQ_ITEMS=FAQ_DATA['items']
assert HOME_JOURNEY['steps']==['attention','understanding','trust','retention','action']
M=json.loads((D/'platform-build.json').read_text(encoding='utf-8'))
if M.get('mode')!='review' or os.environ.get('BUILD_MODE','review')!='review':
    raise SystemExit('Photography focus is a review-only source until separate publication and contact/privacy approvals')
BASE=M['base'].rstrip('/')
DOMAIN=C['domain']
STUDIO=C['studioRelationship']
LANGS=('hu','en','de')
assert len(FAQ_ITEMS)>=18 and all(set(item)=={'q','a'} and set(item['q'])==set(LANGS) and set(item['a'])==set(LANGS) for item in FAQ_ITEMS)
ROUTES=C['routes']
ROUTES['legal']={'hu':'/hu/impresszum/','en':'/en/legal-notice/','de':'/de/impressum/'}
PRIVACY={'hu':'/hu/adatvedelem/','en':'/en/privacy/','de':'/de/datenschutz/'}
SERVICES={s['key']:s for s in C['services']}
DECISIONS=C['buyerDecisions']
SERVICE_DEPTH=json.loads((R/'content/focus-service-depth.json').read_text(encoding='utf-8'))
SERVICE_BENEFITS=json.loads((R/'content/focus-service-benefits.json').read_text(encoding='utf-8'))
SERVICE_PROCESS=json.loads((R/'content/focus-service-process.json').read_text(encoding='utf-8'))
assert set(SERVICE_PROCESS)==set(C['serviceGroups']) and all(len(v)==3 for v in SERVICE_PROCESS.values())
assert set(SERVICE_BENEFITS)==set(C['serviceGroups'])|{'version','sourceNote','officialSources'} and all(len(v['cards'])>=5 for k,v in SERVICE_BENEFITS.items() if k in C['serviceGroups'])
STREAM_REFERENCE=next(x for x in C['references'] if x.get('id')=='varos-hangja-miskolc-2012')
STREAM_EXPERIENCE=C['streamingExperience']
PODCAST_EVIDENCE=C['podcastEvidence']
TEAM=json.loads((R/'content/focus-team.json').read_text(encoding='utf-8'))
TEAM_PEOPLE={x['id']:x for x in TEAM['people']+[TEAM['videoPartner']]}
PROFESSIONAL_PARTNERS=TEAM['professionalPartners']
assert PROFESSIONAL_PARTNERS==['toth-laszlo-rudolf','deak-andras','speier-viko','banhalmi-norbert','szabo-gamos-attila'] and set(PROFESSIONAL_PARTNERS)<=set(TEAM_PEOPLE)
CONTACT_PARTNERS=json.loads((R/'content/focus-contact-partners.json').read_text(encoding='utf-8'))
assert [r['id'] for r in CONTACT_PARTNERS['records']]==['deak-andras','speier-viko','banhalmi-norbert','toth-laszlo-rudolf','szabo-gamos-attila']
assert set(r['id'] for r in CONTACT_PARTNERS['records'])==set(PROFESSIONAL_PARTNERS)

def contact_partner_bio(record,lang):
    return record.get('bio',TEAM_PEOPLE[record['id']]['bio'])[lang]

def contact_partner_role(record,lang):
    return record['role'][lang]

def contact_partner_ambassador(record,lang):
    return CONTACT_PARTNERS['ambassadorLabel'][lang] if record['omSystemAmbassador'] else ''

def contact_team_since(record,lang):
    year=str(record['teamSince'])
    return t(lang,'A csapat része '+year+' óta','With the team since '+year,'Seit '+year+' im Team')

def contact_partner_description(record,lang):
    return ' · '.join(x for x in (contact_partner_role(record,lang),contact_partner_ambassador(record,lang),contact_team_since(record,lang)) if x)+'. '+contact_partner_bio(record,lang)


def contact_partner_image(record):
    picture=record['image']
    node={'@type':'ImageObject','contentUrl':BASE+picture['path'],'width':picture['width'],'height':picture['height'],'creditText':picture['creditText'],'isBasedOn':picture['sourceUrl']}
    if picture.get('creatorName'):node['creator']={'@type':'Person','name':picture['creatorName'],**({'@id':'https://www.banhalmi.art/#about'} if picture['creatorName']=='Bánhalmi Norbert' else {})}
    if picture.get('sourceLicense'):node['license']=picture['sourceLicense']
    if picture.get('sourceCopyright'):node['copyrightNotice']=picture['sourceCopyright']
    return node

PODCAST_STILL=PODCAST_EVIDENCE['still']
for v in PODCAST_STILL['variants']:
    src=R/'assets/focus-podcast-still'/v['file'];dest=D/'assets/focus-podcast-still'/v['file']
    if not PODCAST_STILL['metadataRemoved'] or hashlib.sha256(src.read_bytes()).hexdigest()!=v['sha256']:raise SystemExit('Podcast still provenance mismatch')
    dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest)
PORTFOLIO=json.loads((R/'content/focus-full-portfolio.json').read_text(encoding='utf-8'))
assert PORTFOLIO['sourceRecords']==194 and PORTFOLIO['uniqueOriginals']==177 and len({i['originalSha256'] for i in PORTFOLIO['images']})==176 and PORTFOLIO['publishedOriginals']==176
assert sum(len(i['sourceAliases']) for i in PORTFOLIO['images']+PORTFOLIO['withheld'])==194
WIX_REFERENCES=json.loads((R/'content/focus-wix-references.json').read_text(encoding='utf-8'))['records']
ART_HANDOFF=json.loads((R/'content/focus-art-handoff.json').read_text())
ART_TARGETS=ART_HANDOFF['targets']; ART_HELD=set(ART_HANDOFF['withheldPortfolioIds'])
assert ART_HELD=={f'art-{i:02d}' for i in range(1,17)}|{'commercial-18'}
assert set(ART_HANDOFF['retainedPrivatePortraits'])==set(PORTFOLIO['categories']['private'])-ART_HELD
ACTIVE_PORTFOLIO=[i for i in PORTFOLIO['images'] if i['id'] not in ART_HELD]
PORTFOLIO_BY_SERVICE={k:[i for i in ACTIVE_PORTFOLIO if i['service']==k] for k in ('portrait','brand','event','production','private')}
if {i['service'] for i in PORTFOLIO['images']}!=set(PORTFOLIO_BY_SERVICE):raise SystemExit('Unapproved portfolio service category')
portfolio_dest=D/'assets/focus-portfolio'
shutil.rmtree(portfolio_dest,ignore_errors=True)
portfolio_dest.mkdir(parents=True,exist_ok=True)
for record in PORTFOLIO['images']:
    if record['rightsStatus']!='user_confirmed_2026-09-07':raise SystemExit('Unverified image rights '+record['id'])
    if record['creatorMetadataExact']!='Viktoria Speier' and not (record.get('creatorName')=='Bánhalmi Norbert' and record['id']=='commercial-09' and 'signed BANHALMI 2015' in record['creatorEvidence']) and not (record.get('creatorName') is None and record.get('creatorMetadataExact') is None and record.get('rightsStatus')=='user_confirmed_2026-09-07'):raise SystemExit('Unverified or unapproved image credit '+record['id'])
    if not record['sourcePage'].startswith('https://www.hipstudio.hu/') or not record['originalUrl'].startswith('https://static.wixstatic.com/media/'):raise SystemExit('Unapproved source '+record['id'])
    for variant in record['variants']:
        src=R/variant['sourcePath']
        if src.parent!=R/'assets/photos' or src.name!=variant['file'] or hashlib.sha256(src.read_bytes()).hexdigest()!=variant['sha256']:
            raise SystemExit('Invalid portfolio variant '+record['id'])
        if record['id'] not in ART_HELD:shutil.copyfile(src,portfolio_dest/variant['file'])

# Supplemental work by professional partners, explicitly authorised for service
# portfolio display. Keep the 194 Wix source records/176 unique publications
# intact and separately report the newly selected, independent examples.
PARTNER_PORTFOLIO=json.loads((R/'content/focus-partner-portfolio.json').read_text(encoding='utf-8'))
assert PARTNER_PORTFOLIO['sourceCount']==len(PARTNER_PORTFOLIO['images'])==len({i['id'] for i in PARTNER_PORTFOLIO['images']})
PARTNER_RECORDS={i['id']:i for i in PARTNER_PORTFOLIO['images']}
assert set(PARTNER_RECORDS).isdisjoint({i['id'] for i in PORTFOLIO['images']})
partner_dest=D/'assets/focus-partner-portfolio'
shutil.rmtree(partner_dest,ignore_errors=True);partner_dest.mkdir(parents=True,exist_ok=True)
for record in PARTNER_RECORDS.values():
    assert record['rightsStatus'] in ('owner-confirmed-service-portfolio-use-2026-12-27','owner-confirmed-service-portfolio-use-2026-12-28')
    if record['rightsStatus'].endswith('2026-12-28'):assert record['id'] in PARTNER_PORTFOLIO['portraitGallerySelection']['selectedIds'] and record['service']=='portrait'
    assert record['creatorName'] in ('Bánhalmi Norbert','Deák András','Speier Vikó') and record['creditText']==record['creatorName']+' / HIPStudio'
    assert record['service'] in ('portrait','brand','event','production') and record['sourcePage'].startswith(('https://www.banhalmiphotography.com/','https://www.flickr.com/photos/deakandras/','https://www.vikospeier.com/portrait-photography'))
    assert record.get('sourceRightsEvidence') and record['sourceSha256'] and record['creditDisplay']=='metadata-only'
    assert len(record['variants'])>=2
    for v in record['variants']:
        src=R/v['sourcePath']
        assert src.parent==R/'assets/focus-partner-portfolio' and src.name==v['file'] and hashlib.sha256(src.read_bytes()).hexdigest()==v['sha256']
        shutil.copyfile(src,partner_dest/v['file'])
# Alternate studio and individual photographic examples from the beginning,
# not a separate uncurated partner dump. Every earlier original remains.
for key,originals in PORTFOLIO_BY_SERVICE.items():
    added=[i for i in PARTNER_RECORDS.values() if i['service']==key]
    if not added:continue
    people={}
    for record in added:people.setdefault(record['creatorName'],[]).append(record)
    if key=='brand':
        recent=PARTNER_PORTFOLIO['brandGallerySelection']['addedDeakIds']
        assert len(recent)==len(set(recent))==9 and all(PARTNER_RECORDS[x]['creatorName']=='Deák András' and PARTNER_RECORDS[x]['service']=='brand' for x in recent)
        people['Deák András'].sort(key=lambda r: (r['id'] not in recent,recent.index(r['id']) if r['id'] in recent else 0))
    rotating=[]
    while any(people.values()):
        for group in people.values():
            if group:rotating.append(group.pop(0))
    mixed=[]
    for i in range(max(len(originals),len(rotating))):
        if i<len(originals):mixed.append(originals[i])
        if i<len(rotating):mixed.append(rotating[i])
    PORTFOLIO_BY_SERVICE[key]=mixed
def portfolio_path(record):
    return '/assets/focus-partner-portfolio/' if record['id'] in PARTNER_RECORDS else '/assets/focus-portfolio/'
PORTFOLIO_RECORDS={i['id']:i for i in PORTFOLIO['images']}|PARTNER_RECORDS
# Owner: production is illustrated and photo-free; assets preserved as recorded provenance.
PRODUCTION_UNPUBLISHED=[r['id'] for r in PORTFOLIO_BY_SERVICE['production']]
PORTFOLIO_BY_SERVICE['production']=[]
HERO_MEDIA=C['serviceHeroMedia']
HOME_MEDIA=C['homeServiceMedia']
HERO_PHOTOS={k:v['id'] for k,v in HERO_MEDIA.items() if v['kind'] in ('photo','portfolio-partner-photo')}
for key,hero_id in HERO_PHOTOS.items():
    PORTFOLIO_BY_SERVICE[key]=[r for r in PORTFOLIO_BY_SERVICE[key] if r['id']!=hero_id]
# Owner-curated service gallery identities; source/rights inventory stays intact.
brand_excluded=set(PARTNER_PORTFOLIO['brandGallerySelection']['excludedProductIds'])
assert brand_excluded=={'commercial-04','commercial-07','commercial-14','commercial-17','portfolio-35'}
assert brand_excluded<={r['id'] for r in PORTFOLIO_BY_SERVICE['brand']}
PORTFOLIO_BY_SERVICE['brand']=[r for r in PORTFOLIO_BY_SERVICE['brand'] if r['id'] not in brand_excluded]
portrait_selection=PARTNER_PORTFOLIO['portraitGallerySelection']['selectedIds']
close_ids=PARTNER_PORTFOLIO['portraitGallerySelection']['closePortraitIds']
assert len(portrait_selection)==len(set(portrait_selection))==36 and len(close_ids)==12 and portrait_selection[:12]==close_ids and HERO_PHOTOS['portrait'] not in portrait_selection
portrait_records=[PORTFOLIO_RECORDS[x] for x in portrait_selection]
assert all(r['service']=='portrait' and r['rightsStatus'] in ('user_confirmed_2026-09-07','owner-confirmed-service-portfolio-use-2026-12-27','owner-confirmed-service-portfolio-use-2026-12-28') for r in portrait_records)
assert {r['creatorName'] for r in portrait_records}=={'Speier Vikó','Bánhalmi Norbert'}
def original_hash(r):return r.get('sourceSha256') or r['originalSha256']
def original_url(r):return r.get('sourcePhotoUrl') or r['originalUrl']
assert len({original_hash(r) for r in portrait_records})==36
brand_records=PORTFOLIO_BY_SERVICE['brand']+[PORTFOLIO_RECORDS[HERO_PHOTOS['brand']]]
assert not {original_hash(r) for r in portrait_records}&{original_hash(r) for r in brand_records}
assert not {original_url(r) for r in portrait_records}&{original_url(r) for r in brand_records}
PORTFOLIO_BY_SERVICE['portrait']=portrait_records
# Public reference-page galleries reuse only already approved service images.
# The reference hero stays out of the in-page gallery, and 18+ remains gated.
REFERENCE_GALLERY_KEYS=('portrait','brand','event')
# The reference hero is now decorative line art; the former hero photo remains
# available with its unchanged event-portfolio evidence and attribution.
REFERENCE_GALLERIES={k:list(PORTFOLIO_BY_SERVICE[k]) for k in REFERENCE_GALLERY_KEYS}
assert [len(REFERENCE_GALLERIES[k]) for k in REFERENCE_GALLERY_KEYS]==[36,80,28]
assert len({r['id'] for k in REFERENCE_GALLERY_KEYS for r in REFERENCE_GALLERIES[k]})==144
assert any(r['id']=='commercial-11' for r in REFERENCE_GALLERIES['event'])
assert list(HOME_MEDIA)==C['serviceGroups'] and all(v=={'kind':'pop-art-illustration','id':k} for k,v in HOME_MEDIA.items())
assert list(HOME_JOURNEY['goals'])==C['serviceGroups']
# Owner-approved original SVG illustration is restricted to the homepage. No photo-source or licence claim.
illustration_dir=D/'assets/focus-home-illustrations'
illustration_dir.mkdir(parents=True,exist_ok=True)
for filename in ('hero.svg','social.jpg','production.svg','production-social.jpg',*(f'social-20261230-{l}.jpg' for l in LANGS)):
    shutil.copyfile(R/'assets/focus-home-illustrations'/filename,illustration_dir/filename)
VIDEO_DATA=json.loads((R/'content/focus-service-videos.json').read_text(encoding='utf-8'))
SERVICE_VIDEOS={r['id']:r for r in VIDEO_DATA['records']}
assert VIDEO_DATA['channelUrl']=='https://www.youtube.com/@wearehipstudio' and len(SERVICE_VIDEOS)==12
assert set(SERVICE_VIDEOS)=={'gnuMDSWR_tg','RVE_xd3w85k','KsIfME9_Euw','KeLVKz1jmgg','5dO3g7lculM','5aL6x-ghEpI','GooCO3eKhGY','wsXrV4Qk3Gg','KctuwhkvE38','v_ZXeTURNFc','oIPHuW3RRTk','JYCrX-lnQ0Y'}
for video in SERVICE_VIDEOS.values():
    assert re.fullmatch(r'[A-Za-z0-9_-]{11}',video['id']) and video['watchUrl']=='https://www.youtube.com/watch?v='+video['id']
    assert video['channelUrl']==VIDEO_DATA['channelUrl'] and video['service'] in ('event','production')
    assert re.fullmatch(r'\d{4}-\d{2}-\d{2}',video['datePublished']) and video['durationSeconds']>0
    if 'poster' in video:
        poster=video['poster'];src=R/'assets/focus-service-videos'/poster['file'];dest=D/'assets/focus-service-videos'/poster['file']
        assert video['id']=='gnuMDSWR_tg' and poster['width']==poster['height']==512 and hashlib.sha256(src.read_bytes()).hexdigest()==poster['sha256']
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest)
assert [v['id'] for v in ARCHIVE_VIDEOS]==['nyKyRWrtn7Q','Fv3J_l8Mp_I','nuH93Lys9vo','KeLVKz1jmgg','KsIfME9_Euw']
assert {v['service'] for v in ARCHIVE_VIDEOS}=={'portrait','brand','production','event','stream'}
assert all(v['watchUrl']=='https://www.youtube.com/watch?v='+v['id'] and v['channelUrl'] in ('https://www.youtube.com/@wearehipstudio','https://www.youtube.com/@norbert.banhalmi') for v in ARCHIVE_VIDEOS)
for asset in [ARCHIVE_AUDIO]+[v['poster'] for v in ARCHIVE_VIDEOS if 'poster' in v]:
    src=R/'assets/focus-archive-media'/asset['file'];dest=D/'assets/focus-archive-media'/asset['file']
    assert len(src.read_bytes())==asset['bytes'] and hashlib.sha256(src.read_bytes()).hexdigest()==asset['sha256']
    dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest)
for mapping in (HERO_MEDIA,):
    if list(mapping)!=C['serviceGroups']:raise SystemExit('Every approved service must have one dedicated visual')
    for key,media in mapping.items():
        if media['kind'] in ('photo','portfolio-partner-photo') and PORTFOLIO_RECORDS[media['id']]['service']!=key:raise SystemExit('Photograph does not belong to its own service: '+key)
        if media['kind']=='partner-photo' and (key!='stream' or media['id'] not in ('broadcast-control','broadcast-event')):raise SystemExit('Technical partner photo outside streaming')
        if media['kind']=='podcast-still' and (key!='podcast' or media['id']!=PODCAST_STILL['id']):raise SystemExit('Podcast still outside podcast')
        if media['kind']=='original-illustration' and (key!='production' or media['id']!='production'):raise SystemExit('Unexpected design illustration')
        if media['kind']=='verified-video' and (key!='event' or media['id']!='gnuMDSWR_tg'):raise SystemExit('Unapproved video hero')
        if media['kind'] not in ('photo','portfolio-partner-photo','partner-photo','podcast-still','original-illustration','verified-video'):raise SystemExit('Unapproved visual type')
REFERENCE_PREVIEWS=json.loads((R/'content/focus-reference-previews.json').read_text(encoding='utf-8'))
for record in REFERENCE_PREVIEWS.values():
    src=R/'assets/focus-reference-previews'/record['file'];dest=D/'assets/focus-reference-previews'/record['file']
    if hashlib.sha256(src.read_bytes()).hexdigest()!=record['sha256']:raise SystemExit('Reference preview hash mismatch')
    dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest)

STREAM_PARTNER_PHOTOS=json.loads((R/'content/focus-streaming-partner.json').read_text(encoding='utf-8'))['records']
for record in STREAM_PARTNER_PHOTOS:
    if record['credit']!='Deák András' or record['metadataRemoved'] is not True:raise SystemExit('Streaming source or privacy boundary mismatch')
    for variant in record['variants']:
        src=R/'assets/focus-streaming-partner'/variant['file'];dest=D/'assets/focus-streaming-partner'/variant['file']
        if hashlib.sha256(src.read_bytes()).hexdigest()!=variant['sha256']:raise SystemExit('Streaming partner photo hash mismatch')
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest)

NEEDS=C['homeNeeds']
PARTNER_LOGOS=json.loads((R/'content/focus-partner-logos.json').read_text(encoding='utf-8'))
logo_dest=D/'assets/focus-partner-logos'
shutil.rmtree(logo_dest,ignore_errors=True)
logo_dest.mkdir(parents=True,exist_ok=True)
for logo in PARTNER_LOGOS['logos']:
    logo_src=R/'assets/logos'/(logo['id']+'.webp')
    if hashlib.sha256(logo_src.read_bytes()).hexdigest()!=logo['assetSha256']:raise SystemExit('Partner logo source mismatch '+logo['id'])
    shutil.copyfile(logo_src,logo_dest/logo_src.name)
GROUPS=C['serviceGroups']
SERVICE_REFERENCES={'portrait':['reference-entry-d5f36054a9da9c7f48a8','reference-entry-12bea09569e166441bec'],'brand':['reference-entry-8b43d3efa9096a1a7fd5','team-work-toth-bmw-530d'],'event':['flickr-public-72177720337623409','flickr-public-72177720337673039'],'production':['reference-film-5dO3g7lculM','reference-film-nuH93Lys9vo'],'podcast':['team-work-gamos-milc-club'],'stream':['reference-entry-4103943ff2278fe6e571','team-work-deak-broadcast-event']}
CHILDREN=C['serviceChildren']
PUBLIC=('home',*GROUPS,'private','references','partners','about','contact','trust','legal','privacy')
ROUTES['privacy']=PRIVACY
SERVICE_PRESET={'portrait':'portrait','brand':'brand','event':'event','production':'production','podcast':'podcast','stream':'streaming'}
EDITORIAL=C['editorialPhotos']
assert all(v in PORTFOLIO_RECORDS for v in EDITORIAL.values())
shutil.rmtree(D/'assets/focus-graphics',ignore_errors=True)
# The focus output is the only preview deployment; do not republish obsolete photos.
for sub in ('photos','logos'):
    shutil.rmtree(D/'assets'/sub,ignore_errors=True)
shutil.copyfile(R/'assets/favicon.svg',D/'assets/favicon.svg')
for name in ('photography-focus.css','photography-focus.js','hipstudio-analytics.js'):
    shutil.copyfile(R/'assets'/name,D/'assets'/name)

rights_manifest={'@context':'https://schema.org','@type':'CollectionPage','name':'HIPStudio photograph provenance and credit','sourceRecords':194,'uniqueOriginals':177,'publishedOriginals':159,'withheldCount':18,'artHandoffWithheldIds':sorted(ART_HELD),'images':[{'@type':'ImageObject','contentUrl':BASE+'/assets/focus-portfolio/'+i['variants'][1]['file'],'creditText':i['creditText'],'sourceAliases':i['sourceAliases'],'rightsStatus':i['rightsStatus'],'rightsScope':i['rightsScope'],'originalSha256':i['originalSha256'],**({'creator':{'@type':'Person','name':i['creatorName']}} if i['creatorName'] else {})} for i in ACTIVE_PORTFOLIO]}
rights_manifest['supplementalImages']=[{'@type':'ImageObject','contentUrl':BASE+portfolio_path(i)+i['variants'][-1 if i['id']==HERO_PHOTOS.get('portrait') else 1]['file'],'creator':{'@type':'Person','name':i['creatorName']},'creditText':i['creditText'],'sourcePage':i['sourcePage'],'sourcePhotoUrl':i['sourcePhotoUrl'],'sourceRightsEvidence':i['sourceRightsEvidence'],'sourceOriginalCredit':i['sourceOriginalCredit'],'rightsStatus':i['rightsStatus'],'rightsScope':i['rightsScope'],'sourceSha256':i['sourceSha256'],**({'sourceCollaborators':i['sourceCollaborators']} if i.get('sourceCollaborators') else {})} for i in PARTNER_RECORDS.values()]
rights_manifest['supplementalCount']=len(PARTNER_RECORDS)
rights_manifest['verifiedVideoThumbnails']=[{'@type':'ImageObject','contentUrl':BASE+'/assets/focus-service-videos/'+r['poster']['file'],'creditText':r['poster']['creditText'],'sourcePhotoUrl':r['poster']['sourceUrl'],'sourceSha256':r['poster']['sourceSha256'],'rightsScope':r['poster']['rightsScope'],'subjectOf':{'@id':r['watchUrl']}} for r in SERVICE_VIDEOS.values() if 'poster' in r]
rights_manifest['archiveMedia']=[{'@type':'AudioObject','contentUrl':BASE+'/assets/focus-archive-media/'+ARCHIVE_AUDIO['file'],'name':ARCHIVE_AUDIO['title']['hu'],'sha256':ARCHIVE_AUDIO['sha256'],'sourceSha256':ARCHIVE_AUDIO['sourceSha256'],'rightsScope':ARCHIVE_AUDIO['source']}]+[{'@type':'ImageObject','contentUrl':BASE+'/assets/focus-archive-media/'+v['poster']['file'],'creditText':v['poster']['creditText'],'sourcePhotoUrl':v['poster']['sourceUrl'],'sourceSha256':v['poster']['sha256'],'rightsScope':v['poster']['rightsScope'],'subjectOf':{'@id':v['watchUrl']+'#video'}} for v in ARCHIVE_VIDEOS if 'poster' in v]
rights_manifest['archiveVideoRights']=[{'@type':'VideoObject','url':v['watchUrl'],'creator':{'@type':'Person','name':v['creator']},'creditText':v['creditText'],'copyrightHolder':{'@type':'Organization','name':v['copyrightHolder']},'rightsScope':v['rightsScope']} for v in ARCHIVE_VIDEOS if 'creator' in v]
rights_manifest['productionPortfolioNotRenderedIds']=PRODUCTION_UNPUBLISHED
rights_manifest['productionPortfolioPublicationNote']='Historical source inventory retained; production service displays original graphics, textual references and verified first-party film links; no production photos.'
portrait=CONTACT_PROFILE
rights_manifest['streamingPartnerImages']=[{'@type':'ImageObject','contentUrl':BASE+'/assets/focus-streaming-partner/'+r['variants'][1]['file'],'creditText':'HIPStudio','suppliedBy':'Deák András','creditRole':r['creditRole'],'rightsScope':r['publicationScope'],'sourceSha256':r['originalSha256']} for r in STREAM_PARTNER_PHOTOS]
rights_manifest['teamPortraits']=[{'@type':'ImageObject','contentUrl':BASE+portrait['path'],'width':portrait['width'],'height':portrait['height'],'creditText':portrait['creditText'],'sourcePage':portrait['sourceUrl'],'sourcePdfSha256':portrait['sourcePdfSha256'],'sourceImageSha256':portrait['sourceImageSha256'],'sha256':portrait['sha256'],'rightsScope':portrait['rightsScope']}]
profile_src=R/portrait['path'].lstrip('/')
assert hashlib.sha256(profile_src.read_bytes()).hexdigest()==portrait['sha256']
profile_dest=D/portrait['path'].lstrip('/');profile_dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(profile_src,profile_dest)
for record in CONTACT_PARTNERS['records']:
    if 'image' not in record:continue
    picture=record['image'];src=R/picture['path'].lstrip('/');dest=D/picture['path'].lstrip('/')
    assert picture['path'].startswith('/assets/focus-team-portraits/') and picture['path'].endswith('.webp')
    assert picture['metadataRemoved'] is True and hashlib.sha256(src.read_bytes()).hexdigest()==picture['sha256']
    assert picture['creditText']==(picture['creatorName']+' / HIPStudio' if picture.get('creatorName') else 'HIPStudio')
    dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest)
    rights_manifest['teamPortraits'].append({**contact_partner_image(record),'sourcePage':picture['sourceUrl'],'sourceImageSha256':picture['sourceImageSha256'],'sha256':picture['sha256'],'rightsScope':picture['rightsScope'],**{k:picture[k] for k in ('sourcePhotoUrl','sourcePdfSha256','sourceCopyright','sourceLicense','sourceCanonicalPhotoUrl','sourceCanonicalPhotoSha256') if k in picture}})

# The homepage film is the exact owner-authorized original Wix hero film,
# optimized without trimming or changing the AAC audio stream. Decorative
# playback is visitor-initiated and independent of the external film players.
for key in ('video','poster'):
    record=HOME_HERO_FILM[key];src=R/record['path'].lstrip('/');dest=D/record['path'].lstrip('/')
    assert record['path'].startswith('/assets/focus-home-hero-film/') and record['metadataRemoved'] is True and src.stat().st_size==record['bytes'] and hashlib.sha256(src.read_bytes()).hexdigest()==record['sha256']
    dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest)
assert HOME_HERO_FILM['video']['audioPacketSha256']==HOME_HERO_FILM['sourceAudioPacketSha256'] and HOME_HERO_FILM['video']['faststart'] is True
rights_manifest['homeHeroFilm']={'contentUrl':BASE+HOME_HERO_FILM['video']['path'],'thumbnailUrl':BASE+HOME_HERO_FILM['poster']['path'],'creditText':HOME_HERO_FILM['creditText'],'sourcePage':HOME_HERO_FILM['sourcePage'],'sourcePageCapturedAt':HOME_HERO_FILM['sourcePageCapturedAt'],'sourcePageCaptureSha256':HOME_HERO_FILM['sourcePageCaptureSha256'],'sourceMediaUrl':HOME_HERO_FILM['sourceMediaUrl'],'sourceFileName':HOME_HERO_FILM['sourceFileName'],'sourceSha256':HOME_HERO_FILM['sourceSha256'],'sourceAudioPacketSha256':HOME_HERO_FILM['sourceAudioPacketSha256'],'durationSeconds':HOME_HERO_FILM['durationSeconds'],'rightsScope':HOME_HERO_FILM['rightsScope'],'video':HOME_HERO_FILM['video'],'poster':HOME_HERO_FILM['poster']}
rights_manifest['referenceImages']=reference_rights_manifest(BASE)
rights_manifest['referenceImageCount']=len(rights_manifest['referenceImages'])
(D/'image-rights.json').write_text(json.dumps(rights_manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(D/'assets/fonts').mkdir(parents=True,exist_ok=True)
for fontfile in ('hipstudio-anton.woff','Anton-OFL.txt'):
    shutil.copyfile(R/'assets/fonts'/fontfile,D/'assets/fonts'/fontfile)

def e(s):return escape(str(s),quote=True)
def t(lang,hu,en,de):return {'hu':hu,'en':en,'de':de}[lang]
def h(key,lang):return ROUTES[key][lang]
def absolute(key,lang):return BASE+h(key,lang)
def ext(url,label):return f'<a href="{e(url)}" rel="noopener noreferrer">{e(label)} <span aria-hidden="true">→</span></a>'
def source_link(url,label):
    return f'<a href="{e(url)}" target="_blank" rel="noopener noreferrer" class="hs-text-link">{e(label)} <span aria-hidden="true">↗</span></a>'
def studio_map(lang):
    profile=next(x for x in STUDIO['separateBusinessProfiles'] if x['entity']==DOMAIN+'/#organization')
    review=HOME_JOURNEY['trust']['reviewSnapshot']
    assert profile['googlePlaceId']==review['googlePlaceId']=='ChIJe5JNQ63dQUcRPIyjTm4OTPs'
    url=review['sourceUrl']
    assert url.startswith('https://www.google.com/maps/search/?api=1&') and url.endswith('query_place_id='+profile['googlePlaceId'])
    address=C['operator']['studio']
    label=t(lang,'Megnyitás a Google Térképen','Open in Google Maps','In Google Maps öffnen')
    return f'<a class="hs-studio-map" href="{e(url)}" target="_blank" rel="noopener noreferrer" aria-label="{e(address+" – "+label)}">{e(address)} <span aria-hidden="true">↗</span></a>'
def a(url,label,cls=''):return f'<a{f" class={chr(34)}{e(cls)}{chr(34)}" if cls else ""} href="{e(url)}">{e(label)}</a>'
def labels(key,lang):
    if key in SERVICES:return SERVICES[key]['name'][lang]
    vals={'home':('Főoldal','Home','Start'),'private':('Privát portré, glamour és boudoir','Private portraits, glamour and boudoir','Private Porträts, Glamour und Boudoir'),'references':('Referenciák','References','Referenzen'),'partners':('Partnerek','Partners','Partner'),'about':('Rólunk','About','Über uns'),'contact':('Kapcsolat','Contact','Kontakt'),'trust':('Adatvédelem és AI Trust','Privacy and AI Trust','Datenschutz und AI Trust'),'legal':('Impresszum','Legal notice','Impressum'),'quote':('Ajánlatkérés','Request a quote','Angebot anfragen'),'privacy':('Adatkezelési tájékoztató','Privacy notice','Datenschutzhinweise')}
    return t(lang,*vals[key])
def title(key,lang):return J['metadata'][key]['title'][lang]
def desc(key,lang):return J['metadata'][key]['description'][lang]
def language_nav(key,lang,paths=None):
    if paths is None:paths=ROUTES[key]
    return '<nav class="hs-langs" aria-label="'+e(t(lang,'Nyelvválasztás','Languages','Sprachen'))+'">'+''.join(f'<a href="{e(paths[x])}" lang="{x}" hreflang="{x}"'+(' aria-current="page"' if lang==x else '')+'>'+x.upper()+'</a>' for x in LANGS)+'</nav>'
def header(key,lang,paths=None):
    L=lambda hu,en,de:t(lang,hu,en,de)
    descriptions={'home':L('A fotó, a film és a hang egy csapatban','Photography, film and sound in one team','Foto, Film und Ton in einem Team'),'references':L('Ismerje meg a munkáinkat','Explore our work','Entdecken Sie unsere Arbeiten'),'partners':L('Korábbi és jelenlegi partnerek','Past and present partners','Frühere und aktuelle Partner'),'about':L('Honnan indultunk és kikkel dolgozunk','Where we started and who we work with','Woher wir kommen und mit wem wir arbeiten'),'contact':L('Ha még nem tudja, melyik szolgáltatás illik a feladathoz, együtt tisztázzuk a célt és a következő lépést.','If you are not sure which service fits the assignment, we clarify the goal and next step together.','Wenn Sie noch nicht wissen, welche Leistung zur Aufgabe passt, klären wir gemeinsam Ziel und nächsten Schritt.'),'trust':L('Diszkréció és felelős adatkezelés','Discretion and responsible data handling','Diskretion und verantwortungsvoller Datenschutz')}
    menu_labels={'portrait':L('Portréfotó','Portraits','Porträtfoto'),'brand':L('Brandfotó','Brand photo','Brandfoto'),'event':L('Fotó és videó','Photo & video','Foto & Video'),'production':L('Produkció','Production','Produktion'),'podcast':L('Podcast','Podcast','Podcast'),'stream':L('Élő közvetítés','Live stream','Livestream')}
    def menu_item(k):
        blurb=C['cardCopy'][k][lang] if k in GROUPS else descriptions[k]
        title=menu_labels.get(k,labels(k,lang))
        return f'<div class="hs-menu-group"><a class="hs-menu-link" data-menu-destination="{k}" href="{h(k,lang)}"'+(' aria-current="page"' if k==key else ' aria-current="true"' if key=='private' and k=='portrait' else '')+f'><strong>{e(title)}</strong><span>{e(blurb)}</span></a></div>'
    other_keys=('home','references','partners','about','trust')
    services_label=L('Szolgáltatások','Services','Leistungen')
    other_label=L('További oldalak','Other pages','Weitere Seiten')
    def menu_heading(title,group):
        return f'<h2 id="hs-menu-group-{e(group)}" class="hs-menu-heading"><span class="hs-menu-desktop-title">{e(title)}</span><button class="hs-menu-disclosure" type="button" data-hs-menu-disclosure="{e(group)}" aria-controls="hs-menu-links-{e(group)}" aria-expanded="true">{e(title)}<span class="hs-menu-disclosure-indicator" aria-hidden="true"></span></button></h2>'
    nav=''.join(f'<section class="hs-need-menu hs-menu-panel" data-menu-group="{e(n["id"])}" aria-labelledby="hs-menu-group-{e(n["id"])}">'+menu_heading(n['title'][lang],n['id'])+f'<div id="hs-menu-links-{e(n["id"])}" class="hs-menu-panel-links">'+''.join(menu_item(k) for k in n['services'])+'</div></section>' for n in NEEDS)
    other=''.join(menu_item(k) for k in other_keys)
    primary_contact=menu_item('contact').replace('class="hs-menu-group"','class="hs-menu-group hs-menu-contact-group"',1)
    other_heading=menu_heading(other_label,'other')
    pane_switch=f'<div class="hs-menu-pane-switch" role="group" aria-label="{e(L("Menü nézete","Menu view","Menüansicht"))}"><button type="button" data-hs-menu-pane="services" aria-controls="hs-menu-services" aria-pressed="true">{e(services_label)}</button><button type="button" data-hs-menu-pane="other" aria-controls="hs-menu-other" aria-pressed="false">{e(other_label)}</button></div>'
    fallback=''.join(f'<div class="hs-need-menu"><p>{e(n["title"][lang])}</p>'+''.join(menu_item(k) for k in n['services'])+'</div>' for n in NEEDS)+primary_contact+other
    wordmark='<span class="hs-wordmark"><span class="hs-wordmark-hip">HIP</span><span class="hs-wordmark-studio">Studio</span></span>'
    menu_heritage=L('TÖBB MINT 20 ÉVE','OVER 20 YEARS','ÜBER 20 JAHRE')
    menu_brandline=f'<span class="hs-menu-brandline"><span class="hs-menu-brandline-rule" aria-hidden="true"></span><span>HIPSTUDIO · BUDAPEST · {e(menu_heritage)}</span></span>'
    logo=f'<a class="hs-brand hs-brand-lockup hs-menu-brand" href="{h("home",lang)}">{menu_brandline}<small class="hs-brand-category">{e(C["brandCategory"][lang])}</small></a>'
    # The civilian HIPStudio brand launched in 2006; see focus-about-story.json.
    heritage_label=L('A civil HIPStudio márka 2006-ban indult.','The civilian HIPStudio brand launched in 2006.','Die zivile Marke HIPStudio startete 2006.')
    header_logo=f'<a class="hs-brand hs-header-wordmark" href="{h("home",lang)}">{wordmark} <span class="hs-header-est" title="{e(heritage_label)}">est. 2006</span></a>'
    openlabel=L('Menü megnyitása','Open menu','Menü öffnen');closelabel=L('Menü bezárása','Close menu','Menü schließen')
    return f'<header class="hs-header"><div class="hs-wrap">{header_logo}<div class="hs-head-actions">{language_nav(key,lang,paths)}<button class="hs-menu-open" type="button" aria-label="{openlabel}" aria-controls="hs-menu" aria-expanded="false" data-hs-menu-open><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h18M3 12h18M3 17h18"/></svg><span aria-hidden="true" class="hs-menu-caption">{L("Menü","Menu","Menü")}</span></button></div></div></header><dialog class="hs-menu" id="hs-menu" aria-label="{e(L("Főmenü","Main menu","Hauptmenü"))}"><div class="hs-menu-inner"><div class="hs-menu-top">{logo}<button class="hs-menu-close" data-hs-menu-close type="button" aria-label="{closelabel}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 5 14 14m0-14L5 19"/></svg></button></div><div class="hs-menu-navigation">{pane_switch}<p class="hs-menu-heading">{e(services_label)}</p><nav id="hs-menu-services" class="hs-menu-grid" aria-label="{e(services_label)}">{nav}{primary_contact}</nav><nav id="hs-menu-other" class="hs-menu-other-nav" aria-label="{e(other_label)}"><section class="hs-menu-secondary hs-menu-panel" data-menu-group="other" aria-labelledby="hs-menu-group-other">{other_heading}<div id="hs-menu-links-other" class="hs-menu-panel-links">{other}</div></section></nav></div></div></dialog><noscript><nav aria-label="{e(L("Fő navigáció","Main navigation","Hauptnavigation"))}">{fallback}</nav></noscript>'
def analytics_panel(lang):
    heading=t(lang,'Opcionális látogatói statisztika','Optional visitor statistics','Optionale Besucherstatistik')
    copy=t(lang,'A Google Analytics oldalmegtekintéseket, forgalmi forrásokat és néhány előre megadott, személyes adatot nem tartalmazó kattintási kategóriát mérhet, kizárólag az Ön hozzájárulásával. Elutasítás esetén az oldal ugyanúgy használható. A választását bármikor módosíthatja; visszavonáskor a már aktivált oldal újratöltődik.','Google Analytics may measure page views, traffic sources and a few predefined non-personal click categories only with your consent. Rejecting does not limit the website. You can change your choice at any time; withdrawing consent reloads a page where analytics was active.','Google Analytics kann Seitenaufrufe, Zugriffsquellen und wenige vordefinierte nicht personenbezogene Klickkategorien nur mit Ihrer Einwilligung messen. Die Website bleibt bei Ablehnung uneingeschränkt nutzbar. Sie können Ihre Wahl jederzeit ändern; beim Widerruf wird eine Seite mit aktiver Analyse neu geladen.')
    return f'<div class="hs-consent" id="hs-analytics-consent" data-hs-analytics-consent hidden role="region" aria-label="{e(heading)}"><p class="hs-consent-heading">{e(heading)}</p><p>{e(copy)} {a(PRIVACY[lang],labels("privacy",lang))}</p><div class="hs-actions"><button type="button" class="hs-button" data-hs-analytics-reject>{e(t(lang,"Elutasítom","Reject","Ablehnen"))}</button><button type="button" class="hs-button" data-hs-analytics-accept>{e(t(lang,"Elfogadom","Accept","Akzeptieren"))}</button></div></div>'
def footer(lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    bullet='<span class="hs-footer-dot" aria-hidden="true">•</span>'
    def entry(markup):return f'<li>{bullet}{markup}</li>'
    def entries(items):return '<ul class="hs-footer-list" role="list">'+''.join(entry(item) for item in items)+'</ul>'
    services=entries(a(h(k,lang),labels(k,lang)) for k in GROUPS)
    studio_pages=entries(a(h(k,lang),labels(k,lang)) for k in ('references','partners','about','contact'))
    l=L('Weboldal üzemeltetője és székhelye','Website operator and registered office','Websitebetreiber und Firmensitz')
    studio=L('Budapesti stúdió','Budapest studio','Budapester Studio')
    legal=L('Jogi tájékoztatás','Legal information','Rechtliche Informationen')
    service_label=L('Szolgáltatások','Services','Leistungen')
    discover=L('A stúdió','The studio','Das Studio')
    contact=L('Közvetlen kapcsolat','Direct contact','Direkter Kontakt')
    mark=f'<a class="hs-brand" href="{h("home",lang)}"><span class="hs-wordmark"><span class="hs-wordmark-hip">HIP</span><span class="hs-wordmark-studio">Studio</span></span></a>'
    contact_entries=entries((f'<a href="tel:+36302215506">+36 30 221 5506</a>',f'<p class="hs-footer-address">{e(studio)}<br>{studio_map(lang)}</p>'))
    legal_entries=entries((a(h("legal",lang),labels("legal",lang)),a(PRIVACY[lang],L("Adatvédelem","Privacy","Datenschutz")),a(h("trust",lang),labels("trust",lang))))
    return (
        f'<footer class="hs-footer"><div class="hs-wrap hs-footer-layout">'
        f'<div class="hs-footer-main"><div class="hs-footer-identity">{mark}<p class="hs-footer-heritage">{e(L("Alapítva 2006","Founded 2006","Gegründet 2006"))}</p></div>'
        f'<nav class="hs-footer-column" aria-label="{e(service_label)}"><p class="hs-footer-heading">{e(service_label)}</p>{services}</nav>'
        f'<nav class="hs-footer-column" aria-label="{e(discover)}"><p class="hs-footer-heading">{e(discover)}</p>{studio_pages}</nav>'
        f'<div class="hs-footer-column hs-footer-contact"><p class="hs-footer-heading">{e(contact)}</p>{contact_entries}</div></div>'
        f'<div class="hs-footer-legal"><div class="hs-footer-operator"><p class="hs-footer-heading">{e(l)}</p><p class="hs-footer-operator-entry">{bullet}<span>{e(C["operator"]["name"])}<br>{e(C["operator"]["registered"])}</span></p></div>'
        f'<nav aria-label="{e(legal)}">{legal_entries}<button type="button" class="hs-analytics-open" data-hs-analytics-open hidden aria-controls="hs-analytics-consent" aria-expanded="false">{e(L("Analitika beállításai","Analytics preferences","Analyse-Einstellungen"))}</button></nav></div></div></footer>'+analytics_panel(lang)
    )
def photo_credit(record,lang):
    return record['creditText']
def category_photo(record_id,lang,hero=False):
    record=PORTFOLIO_RECORDS[record_id];v=record['variants'][-1] if hero and record_id=='bn-banhalmi-executive-portrait-07-vertical-balanced' else record['variants'][1]
    src=portfolio_path(record)+v['file']
    srcset=', '.join(portfolio_path(record)+x['file']+' '+str(x['width'])+'w' for x in record['variants'])
    loading='fetchpriority="high" decoding="async"' if hero else 'loading="lazy" decoding="async"'
    cls='hs-category-photo hs-hero-visual' if hero else 'hs-category-photo'
    orientation='portrait' if v['height']>v['width'] else 'landscape'
    context=t(lang,'Kreatív csoportkép, vizuális koncepció','Creative group portrait, visual concept','Kreatives Gruppenporträt, Bildkonzept') if record_id=='portfolio-01' else t(lang,'Rendezvényfotó-válogatás','Event photograph collage','Auswahl von Eventfotografien') if record_id=='commercial-35' else ''
    caption=f'<figcaption>{e(context)}</figcaption>' if context else ''
    return f'<figure class="{cls}" data-category-visual="{e(record_id)}" data-orientation="{orientation}"><img src="{e(src)}" srcset="{e(srcset)}" sizes="(max-width: 520px) calc(100vw - 40px), (max-width: 850px) 50vw, 540px" width="{v["width"]}" height="{v["height"]}" alt="{e(record["alt"][lang])}" {loading}>{caption}</figure>'
def reference_preview(lang):
    record=REFERENCE_PREVIEWS['stream']
    return f'<figure class="hs-reference-preview" data-reference-preview="{e(record["id"])}"><a href="{e(record["videoUrl"])}" rel="noopener noreferrer" target="_blank"><img src="/assets/focus-reference-previews/{e(record["file"])}" width="{record["width"]}" height="{record["height"]}" alt="{e(record["alt"][lang])}" loading="lazy" decoding="async"><span>{e(record["label"][lang])} →</span></a><figcaption>{e(record["credit"])}</figcaption></figure>'

def stream_partner_photo(record,lang,hero=False):
    L=lambda hu,en,de:t(lang,hu,en,de)
    v=record['variants'][1];src='/assets/focus-streaming-partner/'+v['file']
    srcset=', '.join('/assets/focus-streaming-partner/'+x['file']+' '+str(x['width'])+'w' for x in record['variants'])
    credit=L('Deák András szakmai referenciaanyaga','Reference material supplied by András Deák','Von András Deák bereitgestelltes Referenzmaterial')
    loading='fetchpriority="high" decoding="async"' if hero else 'loading="lazy" decoding="async"'
    cls='hs-category-photo hs-hero-visual' if hero else 'hs-category-photo'
    return f'<figure class="{cls}" data-stream-partner-photo="{e(record["id"])}"><img src="{e(src)}" srcset="{e(srcset)}" sizes="(max-width: 520px) calc(100vw - 40px), (max-width: 850px) 50vw, 540px" width="{v["width"]}" height="{v["height"]}" alt="{e(record["alt"][lang])}" {loading}></figure>'
def stream_partner_feature(lang):
    L=lambda hu,en,de:t(lang,hu,en,de);event=STREAM_PARTNER_PHOTOS[1];info=event['event']
    title=event['title'][lang]
    text=L('2026. június 13-án a Pestszentimrei Sportkastélyban rendezték meg a nemzetközi versenyt. A fejlécben látható, szakmai partnerünktől kapott fotó a helyszíni képi vezérlőállást és az eseményt mutatja. Az itt látható másik kép a partner közvetítési technikájába enged betekintést.','The international competition took place on 13 June 2026 at the Pestszentimre Sports Castle. Our technical partner supplied the header photograph showing the on-site control desk and the event. The separate photograph in this section offers a look at their broadcast technology.','Der internationale Wettbewerb fand am 13. Juni 2026 im Pestszentimrei Sportkastély statt. Das von unserem Fachpartner bereitgestellte Foto im Seitenkopf zeigt die Bildregie vor Ort und die Veranstaltung. Das weitere Foto in diesem Abschnitt gibt einen Einblick in seine Übertragungstechnik.')
    boundary=L('A technikai megvalósítás világába szakmai partnerünk önálló referenciáján keresztül nyerhet betekintést.','Take a closer look at live production through our technical partner’s independent reference.','Diese eigenständige Referenz unseres Fachpartners gibt Einblick in die technische Umsetzung.')
    return section(f'<div class="hs-split" data-stream-partner-project="broadcast-event"><div><p class="hs-eyebrow">{L("Szakmai partnerünk referenciája","Technical partner reference","Referenz unseres Fachpartners")}</p><h2>{e(title)}</h2><p>{e(text)}</p><p>{e(boundary)}</p><p>{source_link(info["officialSource"],L("A WRRC hivatalos eseményoldala","Official WRRC event listing","Offizieller Veranstaltungseintrag der WRRC"))}</p></div>{stream_partner_photo(STREAM_PARTNER_PHOTOS[0],lang)}</div>','soft',id='stream-partner-project')
def podcast_still(lang,hero=False):
    p=PODCAST_STILL;v=p['variants'][1];src='/assets/focus-podcast-still/'+v['file']
    srcset=', '.join('/assets/focus-podcast-still/'+x['file']+' '+str(x['width'])+'w' for x in p['variants'])
    loading='fetchpriority="high" decoding="async"' if hero else 'loading="lazy" decoding="async"'
    cls='hs-category-photo hs-hero-visual' if hero else 'hs-category-photo'
    return f'<figure class="{cls}" data-podcast-still="{e(p["id"])}"><img src="{e(src)}" srcset="{e(srcset)}" sizes="(max-width: 520px) calc(100vw - 40px), (max-width: 850px) 50vw, 540px" width="{v["width"]}" height="{v["height"]}" alt="{e(p["alt"][lang])}" {loading}></figure>'
def service_visual(media,lang,hero=False):
    if media['kind'] in ('photo','portfolio-partner-photo'):return category_photo(media['id'],lang,hero)
    if media['kind']=='partner-photo':return stream_partner_photo(next(r for r in STREAM_PARTNER_PHOTOS if r['id']==media['id']),lang,hero)
    if media['kind']=='podcast-still':return podcast_still(lang,hero)
    if media['kind']=='verified-video':return service_video(SERVICE_VIDEOS[media['id']],lang,hero)
    if media['kind']=='original-illustration':return '<figure class="hs-hero-visual hs-production-art" data-production-illustration="hero" aria-hidden="true"><img src="/assets/focus-home-illustrations/production.svg" width="640" height="640" alt="" aria-hidden="true" fetchpriority="high" decoding="async"></figure>'
    raise SystemExit('Unknown service visual type')
def video_note(lang):
    return t(lang,'A YouTube-lejátszó csak az Ön kattintása után töltődik be; a YouTube ekkor hálózati és eszközadatokat kezelhet.','The YouTube player loads only after you click; YouTube may then process network and device information.','Der YouTube-Player lädt erst nach Ihrem Klick; YouTube kann dann Netzwerk- und Geräteinformationen verarbeiten.')
def service_video(record,lang,hero=False):
    L=lambda hu,en,de:t(lang,hu,en,de);vid=record['id'];title=e(record['title'])
    load=L('Videó betöltése','Load video','Video laden');close=L('Videó bezárása','Close video','Video schließen');watch=L('Megtekintés a YouTube-on','Watch on YouTube','Auf YouTube ansehen');preview=L('Az előnézetben a videó az eredeti YouTube-oldalon nyitható meg.','In preview, open the video on its original YouTube page.','In der Vorschau öffnen Sie das Video auf der Originalseite bei YouTube.')
    seconds=record['durationSeconds'];duration=f'{seconds//60}:{seconds%60:02d}'
    poster=record.get('poster')
    photo=(f'<img src="/assets/focus-service-videos/{e(poster["file"])}" width="{poster["width"]}" height="{poster["height"]}" alt="" aria-hidden="true" fetchpriority="high" decoding="async">' if hero else '')
    attrs=f'data-hs-video="{e(vid)}" data-video-title="{title}" data-video-preview="{e(preview)}"'
    trigger=f'<button type="button" class="{"hs-video-trigger" if hero else "hs-button hs-button--solid hs-video-card-trigger"}" data-hs-video-open aria-label="{e(load+": "+record["title"])}">{photo}<span class="hs-video-play-pill"><span aria-hidden="true">▶</span> {e(load)}</span></button>'
    stage=f'<div class="hs-video-stage">{trigger}<div class="hs-video-player" data-hs-video-player hidden></div></div>'
    credit=next((v['creditText'] for v in ARCHIVE_VIDEOS if v['id']==vid and 'creditText' in v),'')
    meta=f'{title} · {duration}' if hero else duration
    if credit:meta+=' · '+e(credit)
    note=f'<span class="hs-video-meta">{meta}</span><span class="hs-video-privacy">{e(video_note(lang))}</span><a href="{e(record["watchUrl"])}" target="_blank" rel="noopener noreferrer" class="hs-video-watch">{e(watch)} ↗</a><button type="button" data-hs-video-close class="hs-video-close" hidden>{e(close)}</button><span data-hs-video-status role="status" aria-live="polite"></span>'
    if hero:return f'<figure class="hs-hero-visual hs-video-hero" {attrs}>{stage}<figcaption class="hs-video-caption">{note}</figcaption></figure>'
    return f'<article class="hs-video-card" {attrs}><h3>{title}</h3>{stage}<div class="hs-video-card-details">{note}</div></article>'
def archive_video(record,lang):
    L=lambda hu,en,de:t(lang,hu,en,de);vid=record['id'];title=e(record['title'])
    load=L('Videó betöltése','Load video','Video laden');close=L('Videó bezárása','Close video','Video schließen');watch=L('Megtekintés a YouTube-on','Watch on YouTube','Auf YouTube ansehen');preview=L('Az előnézetben a videó az eredeti YouTube-oldalon nyitható meg.','In preview, open the video on its original YouTube page.','In der Vorschau öffnen Sie das Video auf der Originalseite bei YouTube.')
    poster=record.get('poster')
    photo=(f'<img src="/assets/focus-archive-media/{e(poster["file"])}" width="{poster["width"]}" height="{poster["height"]}" alt="" aria-hidden="true" loading="lazy" decoding="async">' if poster else '')
    attrs=f'data-hs-video="{e(vid)}" data-video-title="{title}" data-video-preview="{e(preview)}" data-archive-video="true"'
    trigger=f'<button type="button" class="hs-archive-video-trigger hs-video-card-trigger" data-hs-video-open aria-label="{e(load+": "+record["title"])}">{photo}<span class="hs-video-play-pill"><span aria-hidden="true">▶</span> {e(load)}</span></button>'
    stage=f'<div class="hs-video-stage">{trigger}<div class="hs-video-player" data-hs-video-player hidden></div></div>'
    duration=SERVICE_VIDEOS.get(vid,{}).get('durationSeconds')
    meta=e(record.get('creditText',record['channelName']))+(f' · {duration//60}:{duration%60:02d}' if duration else '')
    note=f'<span class="hs-video-meta">{meta}</span><p class="hs-archive-video-context">{e(record["description"][lang])}</p><span class="hs-video-privacy">{e(video_note(lang))}</span><a href="{e(record["watchUrl"])}" target="_blank" rel="noopener noreferrer" class="hs-video-watch">{e(watch)} ↗</a><button type="button" data-hs-video-close class="hs-video-close" hidden>{e(close)}</button><span data-hs-video-status role="status" aria-live="polite"></span>'
    return f'<article class="hs-video-card hs-archive-video-card" {attrs}><h3>{title}</h3>{stage}<div class="hs-video-card-details">{note}</div></article>'
def archive_audio(lang):
    audio=ARCHIVE_AUDIO
    return f'<div class="hs-archive-audio" data-archive-audio><p class="hs-archive-audio-title">{e(audio["title"][lang])}</p><audio controls preload="none" aria-label="{e(audio["title"][lang])}" src="/assets/focus-archive-media/{e(audio["file"])}"></audio><p>{e(audio["description"][lang])}</p></div>'
def service_video_references(key,lang):
    records=[r for r in SERVICE_VIDEOS.values() if r['service']==key and r['id']!='gnuMDSWR_tg']
    archive=[v for v in ARCHIVE_VIDEOS if v['service']==key]
    if not records and not archive:return ''
    L=lambda hu,en,de:t(lang,hu,en,de)
    replacements={v['id']:v for v in archive if v.get('existing')}
    cards=''.join(archive_video(replacements[r['id']],lang) if r['id'] in replacements else service_video(r,lang) for r in records)+''.join(archive_video(v,lang) for v in archive if not v.get('existing'))
    if key in ('portrait','brand'):
        heading=L("Szakmai beszélgetés","Expert discussion","Fachgespräch")
        intro=L("Bánhalmi Norbert, a BANHALMI Photography csatornájáról.","Norbert Bánhalmi, from the BANHALMI Photography channel.","Norbert Bánhalmi vom BANHALMI Photography-Kanal.")
    else:
        heading=L("Filmreferenciák a HIPStudio csatornájáról","Film references from HIPStudio’s channel","Filmreferenzen vom HIPStudio-Kanal")
        intro=L("A HIPStudio eredeti YouTube-csatornáján közzétett filmekből válogattunk.","A selection of films published on HIPStudio’s original YouTube channel.","Eine Auswahl von Filmen, die auf dem ursprünglichen HIPStudio-YouTube-Kanal veröffentlicht wurden.")
    collection=ARCHIVE_MEDIA['collection']
    related=(f'<p class="hs-archive-video-context">{L("A HIPStudio korábbi filmjei a BANHALMI Photography nyilvános válogatásában is megtekinthetők.","Earlier HIPStudio films also appear in BANHALMI Photography’s public collection.","Frühere HIPStudio-Filme sind auch in der öffentlichen Sammlung von BANHALMI Photography zu sehen.")} {source_link(collection["url"],collection["title"])}</p>' if key in ('production','event','stream') else '')
    return section(f'<h2>{heading}</h2><p>{intro}</p><div class="hs-video-grid">{cards}</div>{related}','soft',id='film-references')
def hero_backdrop(key):
    """Original topic-specific decorative marks; no photography or evidence claims."""
    # Thin, open contours and restrained champagne washes; substantial negative
    # space protects the headline. Each theme has its own abstract gesture.
    themes={
      'portrait': '<circle cx="1092" cy="315" r="210" fill="#a28652" fill-opacity=".36" stroke="none"/><path d="M816 568C846 502 914 471 977 444C931 407 906 355 913 296C923 224 975 176 1045 176C1118 176 1158 228 1159 291L1190 330Q1199 339 1186 345L1160 354L1155 386Q1151 415 1115 409L1104 458C1165 475 1202 505 1220 557"/><path d="M978 242C1008 202 1062 201 1091 218M1110 295Q1134 283 1148 297" stroke="#a28652"/><path d="M905 161A246 246 0 0 1 1246 445"/>',
      'brand': '<path d="M570 485C779 353 848 124 1052 150S1246 323 1343 288"/><path d="M649 507C848 376 985 413 1120 252S1223 91 1324 126" stroke="#a28652"/><circle cx="1098" cy="283" r="163" fill="#a28652" fill-opacity=".27" stroke="none"/><path d="M952 184A159 159 0 0 1 1239 325M989 386A159 159 0 0 0 1170 420"/><circle cx="952" cy="184" r="9" fill="#a28652" stroke="none"/>',
      'event': '<path d="M868 102Q1000 209 1084 389M1135 76Q1050 211 1002 391M1304 110Q1168 245 1120 399" stroke="#a28652"/><path d="M862 391Q1080 431 1304 391"/><path d="M818 525Q842 467 886 467T957 525M979 540Q1003 470 1050 470T1126 540M1155 520Q1179 464 1226 464T1300 520"/><ellipse cx="1080" cy="394" rx="160" ry="70" fill="#a28652" fill-opacity=".22" stroke="none"/>',
      'production': '<path d="M797 160L1184 103M807 201L1197 143M814 223V456Q814 477 835 477H1197"/><path d="M866 166l28 28m79-45 28 28m79-44 28 28" stroke="#a28652"/><path d="M1030 282L1141 346L1030 410Z" fill="#a28652" fill-opacity=".25"/><path d="M959 241A159 159 0 0 1 1210 373M950 424A159 159 0 0 0 1181 456"/>',
      'podcast': '<path d="M694 322H752Q770 322 782 289L803 245L833 394L861 285L886 322H943" stroke="#a28652"/><path d="M1027 169Q1027 120 1077 120T1127 169V335Q1127 385 1077 385T1027 335Z" fill="#a28652" fill-opacity=".26"/><path d="M987 302V335Q987 425 1077 425T1167 335V302M1077 425V496M1026 496H1128M1049 211H1105M1049 243H1105M1049 275H1105"/><path d="M1210 211A151 151 0 0 1 1210 403" stroke="#a28652"/>',
      'stream': '<circle cx="1086" cy="311" r="13" fill="#a28652" stroke="none"/><path d="M1023 249A89 89 0 0 0 1023 373M1149 249A89 89 0 0 1 1149 373M976 202A154 154 0 0 0 976 420M1196 202A154 154 0 0 1 1196 420M929 155A221 221 0 0 0 929 467M1243 155A221 221 0 0 1 1243 467" stroke="#a28652"/><path d="M760 435L910 348M760 435L910 276M760 435V185"/><path d="M740 439Q840 505 940 439"/>',
      'private': '<circle cx="1090" cy="318" r="205" fill="#a28652" fill-opacity=".26" stroke="none"/><path d="M730 524C822 313 985 107 1135 209S1190 496 1322 385"/><path d="M800 556C882 384 921 208 1075 192S1278 228 1303 356" stroke="#a28652"/><path d="M1060 131A208 208 0 0 0 925 474"/>',
      'references': '<circle cx="1104" cy="310" r="192" fill="#a28652" fill-opacity=".22" stroke="none"/><path d="M819 468C907 435 931 291 1029 229S1230 195 1323 294"/><path d="M867 510C988 493 1018 369 1111 325S1243 349 1307 434" stroke="#a28652"/><path d="M1015 154A174 174 0 0 1 1244 306M1082 474A174 174 0 0 1 948 359"/><circle cx="1111" cy="325" r="11" fill="#a28652" stroke="none"/><circle cx="1029" cy="229" r="7"/>',
      'partners': '<path d="M809 430C885 323 987 320 1073 241S1222 130 1302 264M809 430C903 477 1001 477 1073 241M1073 241C1156 321 1225 381 1302 264"/><circle cx="809" cy="430" r="12"/><circle cx="1073" cy="241" r="48" fill="#a28652" fill-opacity=".34"/><circle cx="1302" cy="264" r="12"/><path d="M941 335A152 152 0 0 1 1198 236" stroke="#a28652"/>',
      'about': '<path d="M694 488C805 489 868 397 950 355S1089 305 1143 220S1240 142 1342 142"/><path d="M728 531C838 528 904 444 990 402S1110 354 1175 255" stroke="#a28652"/><circle cx="950" cy="355" r="22" fill="#a28652" fill-opacity=".45"/><circle cx="1143" cy="220" r="22"/><circle cx="1340" cy="142" r="9"/>',
      'contact': '<path d="M829 162H1060Q1116 162 1116 219V299Q1116 354 1060 354H941L877 404L893 354H829"/><path d="M1056 270H1213Q1275 270 1275 330V390Q1275 447 1213 447H1182L1200 498L1138 447H1087" stroke="#a28652"/><circle cx="962" cy="254" r="8" fill="#a28652" stroke="none"/><circle cx="1000" cy="254" r="8" fill="#a28652" stroke="none"/><circle cx="1038" cy="254" r="8" fill="#a28652" stroke="none"/>',
      'trust': '<path d="M1072 120Q1156 171 1238 184V318Q1238 449 1072 519Q906 449 906 318V184Q988 171 1072 120Z" fill="#a28652" fill-opacity=".22"/><path d="M963 317L1030 381L1167 251" stroke="#a28652"/><path d="M866 202A228 228 0 0 0 904 462M1278 202A228 228 0 0 1 1240 462"/>',
      'legal': '<path d="M845 162H1109Q1140 162 1140 193V429Q1140 459 1110 459H907M934 124H1203Q1234 124 1234 155V393"/><path d="M900 238H1084M900 286H1084M900 334H1034M900 382H1054" stroke="#a28652"/><circle cx="1193" cy="430" r="70" fill="#a28652" fill-opacity=".25" stroke="none"/><path d="M1167 430l18 18 37-41"/>',
      'privacy': '<circle cx="1082" cy="312" r="203" fill="#a28652" fill-opacity=".23" stroke="none"/><path d="M978 291V232Q978 129 1082 129T1186 232V291M950 291H1214V470Q1214 493 1191 493H973Q950 493 950 470Z"/><circle cx="1082" cy="371" r="19" stroke="#a28652"/><path d="M1082 390V428" stroke="#a28652"/><path d="M886 238A209 209 0 0 1 935 165"/>',
    }
    if key not in themes:raise SystemExit('Missing thematic hero background: '+key)
    return f'<svg class="hs-thematic-backdrop" data-hero-backdrop="{e(key)}" viewBox="0 0 1400 640" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg"><g fill="none" stroke="#737679" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round">{themes[key]}</g></svg>'
def hero(key,lang,eyebrow,heading,lead,image=None,service='',compact=False,problem=''):
    visual=service_visual(HERO_MEDIA[key],lang,True) if key in HERO_MEDIA else ''
    if key=='portrait':visual='<div class="hs-portrait-hero-media">'+visual+archive_audio(lang)+'</div>'
    clazz='hs-hero hs-hero--compact hs-hero--thematic' if compact else 'hs-hero hs-hero--thematic';layout='hs-hero-layout' if visual else 'hs-wrap'
    action=''
    problem_html=f'<p class="hs-hero-problem"><strong>{e(problem)}</strong></p>' if problem else ''
    links=(source_link(VIDEO_DATA['channelUrl'],t(lang,'Filmreferenciák a YouTube-on','Film references on YouTube','Filmreferenzen auf YouTube')) if key=='production' else a(h('references',lang),labels('references',lang)+' →','hs-text-link') if key in GROUPS else '')
    actions=f'<div class="hs-actions">{action}{links}</div>' if action or links else ''
    stage=' id="service-start" data-service-stage="attention"' if key in GROUPS or key=='private' else ''
    return f'<section class="{clazz}"{stage}>{hero_backdrop(key)}<div class="{layout}"><div class="hs-hero-copy"><p class="hs-eyebrow">{e(eyebrow)}</p>{problem_html}<h1>{e(heading)}</h1><p>{e(lead)}</p>{actions}</div>{visual}</div></section>'
def section(inside,kind='',id=None):
    return '<section class="hs-section'+(' hs-section--'+kind if kind else '')+'"'+(f' id="{e(id)}"' if id else '')+'><div class="hs-wrap">'+inside+'</div></section>'
def faq_section(lang,limit=None,id='faq'):
    L=lambda hu,en,de:t(lang,hu,en,de)
    items=FAQ_ITEMS if limit is None else FAQ_ITEMS[:limit]
    faqs=[]
    for item in items:
        answer=item['a'][lang];first,sep,rest=answer.partition('. ')
        content=f'<strong>{e(first+("." if sep else ""))}</strong>'+(' '+e(rest) if sep else '')
        faqs.append(f'<details><summary>{e(item["q"][lang])}</summary><div class="hs-disclosure"><p>{content}</p></div></details>')
    return section(f'<p class="hs-eyebrow">{e(L("Mielőtt dönt","Before you decide","Vor Ihrer Entscheidung"))}</p><h2>{e(L("Gyakori kérdések a közös munkáról","Frequently asked questions about working together","Häufige Fragen zur Zusammenarbeit"))}</h2><p>{e(FAQ_DATA["intro"][lang])}</p><div class="hs-faq">{"".join(faqs)}</div>','soft',id=id)
def professional_partners(lang,compact=False):
    L=lambda hu,en,de:t(lang,hu,en,de)
    names=''.join(f'<li data-professional-partner="{e(pid)}">{e(TEAM_PEOPLE[pid]["name"])}</li>' for pid in PROFESSIONAL_PARTNERS)
    heading=L('Korábbi és jelenlegi partnereink','Past and present partners','Frühere und aktuelle Partner')
    return f'<div class="hs-professional-partners"><h3>{e(heading)}</h3><ul>{names}</ul></div>'
def pop_art(key,home=True):
    """Original, restrained editorial Pop Art: graphite, snow-white and pale gold.
    Decorative only; never used as project evidence or photographic attribution."""
    themes={
      'portrait': '''<circle cx="87" cy="67" r="51" fill="#a28652"/><path d="M56 126c1-20 15-35 32-40-10-10-13-25-10-40 3-17 15-26 30-25 16 1 24 11 24 27l9 15-9 5v10c-1 8-7 12-17 11l-1 12c12 5 19 13 22 25Z" fill="#292b2d"/><path d="M91 46c5-14 18-21 34-17M116 57h8m-7 21c4 1 8 0 11-2" stroke="#fff" fill="none" stroke-width="2.5"/><path d="M22 42V23h22m92 0h22v22M22 102v19h22m92 0h22v-19" fill="none" stroke="#292b2d" stroke-width="2.4"/>''',
      'brand': '''<path d="M22 28h102v96H22Z" fill="#292b2d"/><path d="M34 16h111v104H34Z" fill="#fff" stroke="#292b2d" stroke-width="3"/><path d="M46 30h87v11H46zm0 76h73v4H46Z" fill="#292b2d"/><path d="M48 51h60v45H48Z" fill="#a28652"/><path d="M78 52l5 14 15 1-12 9 4 15-12-9-12 9 4-15-12-9 15-1Z" fill="#292b2d"/><path d="M116 54h17m-17 12h17m-17 12h17m-17 12h13" stroke="#292b2d" fill="none" stroke-width="3"/>''',
      'event': '''<path d="M16 22h148v105H16Z" fill="#292b2d"/><path d="M28 34h124v50H28Z" fill="#fff"/><path d="M35 32l54 47-22-47zm110 0L91 79l22-47Z" fill="#a28652"/><path d="M75 81h30l-7-22H82Z" fill="#292b2d"/><path d="M28 125v-11c0-15 24-15 24 0v11m7 0v-13c0-17 25-17 25 0v13m8 0v-15c0-17 26-17 26 0v15m7 0v-11c0-15 24-15 24 0v11" fill="#fff"/><circle cx="40" cy="99" r="7" fill="#a28652"/><circle cx="71" cy="97" r="7" fill="#a28652"/><circle cx="105" cy="95" r="7" fill="#a28652"/><circle cx="137" cy="99" r="7" fill="#a28652"/>''',
      'production': '''<path d="M23 51h123v75H23Z" fill="#a28652"/><path d="M30 43h121v77H30Z" fill="#fff" stroke="#292b2d" stroke-width="3"/><path d="M30 43h121v17H30ZM30 62h121v11H30Z" fill="#292b2d"/><path d="M29 43l111-25 4 17L33 60Z" fill="#292b2d"/><path d="M43 40l13-3-9 19-12 3zm31-7 13-3-9 19-12 3zm31-7 13-3-9 19-12 3z" fill="#fff"/><path d="M43 84h43v26H43Z" fill="#a28652"/><path d="M58 90l15 7-15 8Z" fill="#292b2d"/><path d="M99 83h38m-38 10h38m-38 10h24" stroke="#292b2d" fill="none" stroke-width="3"/>''',
      'podcast': '''<circle cx="90" cy="68" r="51" fill="#a28652"/><path d="M62 33c0-14 12-24 28-24s28 10 28 24v42a28 28 0 0 1-56 0Z" fill="#292b2d"/><path d="M73 33h34m-34 10h34m-34 10h34m-34 10h34" stroke="#fff" stroke-width="2.5"/><path d="M48 62v14a42 42 0 0 0 84 0V62M90 118v14m-25 0h50" fill="none" stroke="#292b2d" stroke-width="5"/><path d="M27 50l-9 17 9 17m126-34 9 17-9 17" fill="none" stroke="#292b2d" stroke-width="2.8"/>''',
      'stream': '''<circle cx="123" cy="38" r="24" fill="#a28652"/><path d="M15 43h127v72H15Z" fill="#292b2d"/><path d="M25 51h107v53H25Z" fill="#fff"/><path d="M63 65l26 13-26 14Z" fill="#292b2d"/><path d="M78 115v14m-27 0h55" stroke="#292b2d" stroke-width="4" fill="none"/><circle cx="123" cy="38" r="4" fill="#292b2d"/><path d="M113 28a14 14 0 0 0 0 20m20-20a14 14 0 0 1 0 20M105 20a25 25 0 0 0 0 36m36-36a25 25 0 0 1 0 36" stroke="#292b2d" stroke-width="2.7" fill="none"/>''',
      'references': '''<path d="M23 41l104-17 17 93-104 17Z" fill="#292b2d"/><path d="M42 20h111v93H42Z" fill="#a28652" stroke="#292b2d" stroke-width="3"/><path d="M21 33h111v90H21Z" fill="#fff" stroke="#292b2d" stroke-width="3"/><path d="M32 44h89v53H32Z" fill="#a28652"/><circle cx="99" cy="57" r="7" fill="#292b2d"/><path d="M32 97l22-28 15 15 17-25 35 38Z" fill="#292b2d"/><path d="M34 105h79m-79 7h49" stroke="#292b2d" stroke-width="3"/><path d="M137 35h8m-8 9h8m-8 9h8" stroke="#292b2d" stroke-width="2.5"/>'''
    }
    # Local, no external assets or per-card IDs. Dots provide a restrained print texture.
    dots=''.join(f'<circle cx="{x}" cy="{y}" r="1.15"/>' for x in range(8,177,6) for y in range(8,38,6) if x>126 or y<18)
    marker='data-home-line-art' if home else 'data-service-pop-art'
    return f'<svg class="hs-pop-art" {marker}="{e(key)}" aria-hidden="true" focusable="false" viewBox="0 0 180 144" xmlns="http://www.w3.org/2000/svg"><rect x="1" y="1" width="178" height="142" fill="#f3f4f4"/><g fill="#292b2d" opacity=".23">{dots}</g><g stroke-linecap="round" stroke-linejoin="round">{themes[key]}</g><path d="M7 136h166" stroke="#a28652" stroke-width="2"/></svg>'
def google_review_snapshot(lang):
    r=HOME_JOURNEY['trust']['reviewSnapshot']
    profile=next(x for x in STUDIO['separateBusinessProfiles'] if x['entity']==DOMAIN+'/#organization')
    assert r['googlePlaceId']==profile['googlePlaceId']=='ChIJe5JNQ63dQUcRPIyjTm4OTPs' and (r['rating'],r['ratingScale'],r['reviewCount'],r['checkedDate'])==(5.0,5,241,'2026-12-28')
    assert r['sourceUrl'].startswith('https://www.google.com/maps/search/?api=1&') and r['sourceUrl'].endswith('query_place_id='+profile['googlePlaceId'])
    score=t(lang,'5,0 / 5','5.0 / 5','5,0 / 5')
    return f'<aside data-google-review-snapshot class="hs-google-review" aria-labelledby="hs-google-review-heading"><div class="hs-google-review-score"><p class="hs-google-review-stars" aria-hidden="true">★★★★★</p><p class="hs-google-review-number">{e(score)}</p><p class="hs-google-review-count">{e(r["countLabel"][lang])}</p></div><div><h3 id="hs-google-review-heading">{e(r["heading"][lang])}</h3><p class="hs-google-review-date">{e(r["dateLabel"][lang])}</p><a class="hs-google-review-link" href="{e(r["sourceUrl"])}" target="_blank" rel="noopener noreferrer">{e(r["linkLabel"][lang])} <span aria-hidden="true">↗</span></a></div></aside>'
def home(lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    data=HOME_JOURNEY
    text=lambda record,field:e(record[field][lang])
    # Five visitor decision stages. A plain link to each goal means nobody must
    # complete a questionnaire or surrender personal information to proceed.
    H=data['hero']
    film=HOME_HERO_FILM;video=film['video'];poster=film['poster']
    title=e(L('HIPStudio bemutatkozó film','HIPStudio introductory film','HIPStudio Vorstellungsfilm'))
    film_layer=f'<figure class="hs-home-film-layer" data-hs-home-film><video id="hs-home-film" width="{video["width"]}" height="{video["height"]}" poster="{e(poster["path"])}" src="{e(video["path"])}" controls preload="none" muted playsinline data-hs-start-muted aria-label="{title}"></video></figure>'

    out=f'<section class="hs-hero hs-goal-hero" data-home-stage="attention"><figure class="hs-home-hero-art" data-home-line-art="hero"><img src="/assets/focus-home-illustrations/hero.svg" width="640" height="420" alt="" aria-hidden="true" fetchpriority="high" decoding="async"></figure>{film_layer}<div class="hs-wrap hs-goal-hero-grid"><div class="hs-goal-hero-copy"><p class="hs-eyebrow">{text(H,"eyebrow")}</p><p class="hs-goal-category">{e(C["brandCategory"][lang])}</p><h1>{text(H,"heading")}</h1><p class="hs-goal-lead">{text(H,"lead")}</p><div class="hs-actions">{a("#services",H["action"][lang],"hs-button hs-button--solid")}</div></div></div></section>'
    cards=[]
    for key in GROUPS:
        goal=data['goals'][key]
        n=next(n for n in NEEDS if key in n['services'])
        icon=pop_art(key)
        cards.append(f'<article class="hs-goal-card" data-client-need="{e(n["id"])}" data-service-card="{key}" data-media-kind="pop-art-illustration"><a href="{h(key,lang)}" data-service="{key}" class="hs-goal-link">{icon}<div><h3>{text(goal,"title")} <span aria-hidden="true">→</span></h3><span class="hs-goal-service">{e(labels(key,lang))}</span><p>{text(goal,"description")}</p></div></a></article>')
    out+=f'<section class="hs-section hs-goal-section" id="services" data-home-stage="understanding"><div class="hs-wrap"><h2>{e(data["goalsHeading"][lang])}</h2><p>{e(data["goalsLead"][lang])}</p><div class="hs-goal-grid">{"".join(cards)}</div></div></section>'
    T=data['trust']
    out+=f'<section class="hs-section hs-goal-trust" id="evidence" data-home-stage="trust"><div class="hs-wrap hs-goal-story"><div class="hs-goal-reference-art">{pop_art("references")}</div><div><h2>{text(T,"heading")}</h2><p>{text(T,"body")}</p>{professional_partners(lang,True)}<div class="hs-actions">{a(h("references",lang),T["proofLink"][lang]+" →","hs-text-link")}{a(h("about",lang),T["aboutLink"][lang]+" →","hs-text-link")}</div></div></div><div class="hs-wrap">{google_review_snapshot(lang)}</div></section>'
    R0=data['retention']
    out+=f'<section class="hs-section hs-goal-retention" id="production-process" data-home-stage="retention"><div class="hs-wrap hs-goal-story"><h2>{text(R0,"heading")}</h2><div><p>{text(R0,"body")}</p><p class="hs-goal-fineprint">{text(R0,"boundary")}</p></div></div></section>'
    out+=faq_section(lang)
    A=data['action']
    out+=f'<section class="hs-section hs-section--dark hs-goal-contact" id="decision" data-home-stage="action"><div class="hs-wrap hs-goal-story"><h2>{text(A,"heading")}</h2><div><p>{text(A,"body")}</p>{a(h("contact",lang)+"#request",labels("quote",lang),"hs-button hs-button--solid")}</div></div></section>'
    return out
def section_nav(lang,items,label=None):
    return '<nav class="hs-section-nav" aria-label="'+e(label or t(lang,'Gyors tájékozódás','Quick navigation','Schnellnavigation'))+'">'+''.join(source_link(target,txt) if target==VIDEO_DATA['channelUrl'] else a(target if target.startswith('/') else '#'+target,txt,'hs-text-link') for target,txt in items)+'</nav>'
def decision_section(key,lang):
    d=DECISIONS[key]
    return section(f'<div class="hs-buyer-grid" data-buyer-decision="{e(key)}"><div><h2>{t(lang,"Kinek szól?","Who needs it?","Für wen?")}</h2><p class="hs-outcome">{e(d["audience"][lang])}</p></div><div><h2>{t(lang,"Mi lesz az eredmény?","What comes out of it?","Was entsteht daraus?")}</h2><p class="hs-outcome">{e(d["outcome"][lang])}</p></div></div>','soft',id='at-a-glance')
def streaming_experience(lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    conference=STREAM_EXPERIENCE['conference'];partner=STREAM_EXPERIENCE['partner']
    names=' · '.join(e(name) for name in conference['names'])
    projects=''.join(f'<li><strong>{e(project["name"])}</strong> — {e(project["credit"][lang])}</li>' for project in partner['projects'])
    company=f'<div id="{e(conference["id"])}"><h2>{e(conference["title"][lang])}</h2><p>{e(conference["lead"][lang])}</p><p><strong>{names}</strong></p><p>{e(conference["boundary"][lang])}</p></div>'
    partner_block=f'<div id="{e(partner["id"])}"><h2>{e(partner["title"][lang])}</h2><h3>{e(partner["name"])}</h3><p>{e(partner["role"][lang])}</p><ul>{projects}</ul><p>{e(partner["boundary"][lang])}</p></div>'
    return section(f'<div class="hs-split" data-streaming-experience="historical-and-partner">{company}{partner_block}</div>','soft')
def art_handoff_link(lang):
    title=t(lang,'Művészi aktfotográfia – Ébredés','Artistic nude photography – Awakening','Künstlerische Aktfotografie – Erwachen')
    note=t(lang,'A művészi aktfotográfia Bánhalmi Norbert önálló művészeti oldalán, a BANHALMI ART Ébredés projektjében tekinthető meg.','Artistic nude photography can be explored in Norbert Bánhalmi’s independent BANHALMI ART project Awakening.','Künstlerische Aktfotografie finden Sie im eigenständigen BANHALMI ART-Projekt Erwachen von Norbert Bánhalmi.')
    return f'<div data-art-handoff><p>{e(note)}</p><a class="hs-text-link" href="{e(ART_TARGETS[lang])}" target="_blank" rel="noopener noreferrer">{e(title+' →')}</a></div>'

def portfolio_gallery(key,lang,embedded=False):
    L=lambda hu,en,de:t(lang,hu,en,de)
    records=REFERENCE_GALLERIES[key] if embedded else PORTFOLIO_BY_SERVICE.get(key,[])
    if not records:
        if key=='stream':
            note=L('2012-ben a miskolci Város Hangja énekversenyt közvetítettük. A helyszín korlátain túl is eljutott a program a közönséghez. A projekt szakmai díjátadójáról készült filmünk is megtekinthető.','In 2012 we broadcast the Város Hangja singing competition in Miskolc, bringing the programme to an audience beyond the venue. You can also see our film of the project’s awards ceremony.','2012 übertrugen wir den Gesangswettbewerb Város Hangja in Miskolc und erreichten damit auch das Publikum außerhalb des Veranstaltungsortes. Sehen Sie auch unseren Film von der Preisverleihung des Projekts.')
            link=a('#service-reference-reference-entry-4103943ff2278fe6e571',L('Város Hangja – Miskolc, 2012: részletek','Város Hangja – Miskolc, 2012: details','Város Hangja – Miskolc, 2012: Details'),'hs-text-link')
            return stream_partner_feature(lang)+section(f'<div class="hs-split"><div><h2>{L("Egy közvetítés, amelynek története van","A broadcast with a story","Eine Übertragung mit Geschichte")}</h2><p>{e(note)}</p>{link}</div>{reference_preview(lang)}</div>','compact',id='portfolio')+streaming_experience(lang)
        return ''
    figures=[]
    for record in records:
        variants=record['variants'];v=variants[1]
        media_path=portfolio_path(record)
        src=media_path+v['file']
        srcset=', '.join(media_path+x['file']+' '+str(x['width'])+'w' for x in variants)
        credit=photo_credit(record,lang)
        # Hidden lazy-loaded reference images need a reserved, verified ratio
        # before intrinsic image dimensions are decoded; no new crop or load.
        placeholder=f' style="--hs-reference-photo-ratio:{v["width"]}/{v["height"]}"' if embedded else ''
        figures.append(f'<figure data-portfolio-image="{e(record["id"])}"{placeholder}><img src="{e(src)}" srcset="{e(srcset)}" sizes="(max-width: 520px) calc(100vw - 40px), (max-width: 850px) calc((100vw - 72px) / 2), 420px" width="{v["width"]}" height="{v["height"]}" alt="{e(record["alt"][lang])}" loading="lazy" decoding="async"></figure>')
    title={'portrait':L('Válogatott portréfotók','Selected portrait photographs','Ausgewählte Porträtfotografien'),'brand':L('Válogatott vizuális portfólió','Selected visual portfolio','Ausgewähltes visuelles Portfolio'),'event':L('Rendezvényfotó-portfólió','Event photography portfolio','Eventfotografie-Portfolio'),'production':L('Vizuális koncepciók és helyszínek','Visual concepts and locations','Visuelle Konzepte und Schauplätze'),'private':L('Személyes portrék','Personal portraits','Persönliche Porträts')}[key]
    intro=L('Összegyűjtöttünk néhány képet korábbi munkáinkból. Ezeken keresztül talán könnyebb megmutatnunk, hogyan gondolkodunk a fotózásról.','We have put together a few photographs from earlier work. They may help us show how we think about photography.','Wir haben einige Bilder aus früheren Arbeiten zusammengestellt. Vielleicht lässt sich so am besten zeigen, wie wir über Fotografie denken.')
    first=''.join(figures[:15]);more=''
    if key=='production':intro=L('A képek a vizuális produkciókhoz használt eltérő helyszíneket, tárgyakat és alkotói megközelítéseket szemléltetik, nem önálló ingatlanfotós ajánlatot.','These images illustrate different locations, subjects and creative approaches to visual production, not a stand-alone property photography offer.','Die Bilder veranschaulichen unterschiedliche Orte, Motive und kreative Ansätze für visuelle Produktionen, kein eigenständiges Immobilienfotografie-Angebot.')
    if any(r['id'] in PARTNER_RECORDS for r in records):
        intro=L('A HIPStudio és önálló szakmai partnereink válogatott fotói. A képek alkotói látásmódot mutatnak be; nem mindegyik HIPStudio-megbízásból származik.','A selection of photographs by HIPStudio and our independent professional partners. These show photographic approaches; not every photograph comes from a HIPStudio commission.','Eine Auswahl von Fotos von HIPStudio und unseren selbstständigen Fachpartnern. Die Bilder zeigen fotografische Herangehensweisen; nicht jedes Foto stammt aus einem HIPStudio-Auftrag.')
    if key=='private':intro=L('A következő válogatás felnőtteknek szóló, korábban nyilvánosan megjelent személyes portréportfólió.','The following selection is a previously published personal portrait portfolio for adult viewers.','Die folgende Auswahl ist ein früher veröffentlichtes persönliches Porträtportfolio für Erwachsene.')
    if len(figures)>15:
        more=f'<details class="hs-more-portfolio"><summary>{e(L("Tovább","More images","Weitere Bilder"))} ({len(figures)-15})</summary><div class="hs-gallery" data-portfolio-gallery="{e(key)}">{"".join(figures[15:])}</div></details>'
    gallery=f'<p>{e(intro)}</p><div class="hs-gallery" data-portfolio-gallery="{e(key)}">{first}</div>{more}'
    if embedded:return gallery
    return section(f'<h2>{e(title)}</h2>'+gallery,'compact',id='portfolio')

def depth_section(key,lang):
    depth=SERVICE_DEPTH[key][lang][1]
    shapes=[
       '<path d="M7 11h18v13H13l-6 5Zm26 4h16v13H39l-6 5Z"/><path stroke="#a28652" d="M11 45h37M24 39l6 6-6 6"/>',
       '<rect x="7" y="12" width="46" height="37" rx="3"/><path d="M20 24 30 18l10 6v13l-10 6-10-6Z M20 24l10 6 10-6m-10 6v13"/><path stroke="#a28652" d="M4 8h8M48 53h8"/>',
       '<rect x="7" y="9" width="46" height="42" rx="3"/><path d="M7 23h46M23 23v28M31 32h14m-14 8h10"/><path stroke="#a28652" d="M12 16h12"/>',
       '<circle cx="30" cy="30" r="8"/><circle cx="10" cy="14" r="5"/><circle cx="50" cy="14" r="5"/><circle cx="10" cy="48" r="5"/><circle cx="50" cy="48" r="5"/><path stroke="#a28652" d="M14 18l10 7m22-7-10 7M14 44l10-8m22 8-10-8"/>',
       '<path d="M16 7h20l9 9v35H16Z M36 7v10h9M23 24h15M23 31h12"/><path stroke="#a28652" d="m25 40 5 5 10-12"/>']
    cards=[]
    for i,(problem,answer) in enumerate(depth['cards']):
        icon=f'<svg viewBox="0 0 60 60" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{shapes[i]}</svg>'
        cards.append(f'<article class="hs-depth-card" data-depth-card="{i+1}">{icon}<div><h3>{e(problem)}</h3><p>{e(answer)}</p></div></article>')
    return section(f'<h2>{e(depth["title"])}</h2><div class="hs-depth-grid">{"".join(cards)}</div>','soft',id='portfolio' if key=='production' else 'stream-situations')
def service_benefit_section(key,lang):
    benefit=SERVICE_BENEFITS[key]
    cards=[]
    for i,(problem,answer) in enumerate(benefit['cards'],1):
        cards.append(f'<article class="hs-depth-card" data-benefit-card="{i}"><p class="hs-index" aria-hidden="true">{i:02d}</p><div><h3>{e(problem[lang])}</h3><p>{e(answer[lang])}</p></div></article>')
    return section(f'<p class="hs-eyebrow">{e(t(lang,"Üzleti és gyakorlati előnyök","Business and practical value","Geschäftlicher und praktischer Nutzen"))}</p><h2>{e(benefit["title"][lang])}</h2><p>{e(benefit["lead"][lang])}</p><div class="hs-depth-grid">{"".join(cards)}</div><p class="hs-portfolio-note">{e(SERVICE_BENEFITS["sourceNote"][lang])}</p>','soft',id='service-benefits')
def depth_text(key,lang,n):
    part=SERVICE_DEPTH[key][lang][n]
    return section(f'<h2>{e(part["title"])}</h2><p>{e(part["body"])}</p>','compact')
def service_stage(stage,inside):
    return f'<div data-service-stage="{stage}">{inside}</div>'
def service_contact(lang,heading,detail,private_note=''):
    return service_stage('action',section(f'<div class="hs-split"><div><h2>{e(heading)}</h2></div><div><p>{e(detail)}</p>{private_note}</div></div>','dark',id='request'))
def service(key,lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    s=SERVICES[key];d=DECISIONS[key];preset=SERVICE_PRESET[key]
    out=hero(key,lang,L('Budapesti központ · országosan','Budapest base · throughout Hungary','Standort Budapest · ganz Ungarn'),s['name'][lang],d['approach'][lang],service=preset,compact=True,problem=d['problem'][lang])
    ref_target=(VIDEO_DATA['channelUrl'],L('Filmreferenciák a YouTube-on','Film references on YouTube','Filmreferenzen auf YouTube')) if key=='production' else (h('references',lang),L('Referenciák','References','Referenzen'))
    items=[('service-start',L('A cél','The goal','Das Ziel')),('at-a-glance',L('A megoldás','The solution','Die Lösung')),('service-benefits',L('Előnyök és részletek','Benefits and details','Vorteile und Details')),ref_target,('process',L('A folyamat','The process','Der Ablauf')),('questions',L('Gyakori kérdések','Frequently asked questions','Häufige Fragen'))]
    out+=section(section_nav(lang,items),'compact')
    # Same editorial sequence as BANHALMI Photography: concise approach, five
    # decision disclosures, real portfolio, then a direct next step.
    approach=section(f'<div class="hs-service-approach"><div><h2>{L("Ahogyan dolgozunk","How we work","Wie wir arbeiten")}</h2><p>{e(d["decision"][lang])}</p></div>{pop_art(key,False)}</div>','soft')
    fit=decision_section(key,lang)
    scope=''
    if key=='brand':
        scope+=section(f'<p class="hs-portfolio-note">{L("A márkájához illő képet, filmet és vizuális koncepciót készítünk. Ha a produkcióhoz grafikai, webes vagy más külső feladat is kapcsolódik, annak kereteit külön egyeztetjük; önálló webfejlesztés, szövegírás és hirdetéskezelés nem része az alapajánlatnak.","We create images, films and visual direction for your brand. If a production needs related graphics, web or external tasks, we agree their scope separately; stand-alone web development, copywriting and ad management are not included in the core offer.","Wir entwickeln Bilder, Filme und visuelle Konzepte für Ihre Marke. Zusätzliche Grafik-, Web- oder externe Aufgaben stimmen wir gesondert ab; eigenständige Webentwicklung, Textarbeit und Anzeigenbetreuung sind nicht Teil des Grundangebots.")}</p>','compact')
    if key=='production':
        scope+=section(f'<p class="hs-portfolio-note">{L("A jó produkcióhoz a megfelelő helyszín és szakemberek is kellenek. A külső részfeladatokat az Önnel egyeztetett produkciós keretben szervezzük; önálló ingatlanfotózást, 3D- vagy catering-szolgáltatást nem kínálunk.","A good production needs the right location and people. We coordinate external tasks within your agreed production scope; stand-alone property photography, 3D and catering are not offered.","Zu einer guten Produktion gehören der richtige Ort und die richtigen Fachleute. Externe Teilaufgaben koordinieren wir im vereinbarten Produktionsrahmen; eigenständige Immobilienfotografie, 3D und Catering bieten wir nicht an.")}</p>','compact')
    if key=='portrait':
        private_data=J['private']
        privacy_text=L("Intim vagy bizalmas ügyfélképet csak külön kifejezett megállapodással publikálunk. A válogatás, a retus, az átadás és a felhasználás feltételeit előre tisztázzuk.","We publish intimate or confidential client images only by separate explicit agreement. Selection, retouching, delivery and usage are agreed beforehand.","Intime oder vertrauliche Kundenbilder veröffentlichen wir nur nach gesonderter ausdrücklicher Vereinbarung. Auswahl, Retusche, Übergabe und Nutzung klären wir vorab.")
        scope+=section(f'<h2>{e(private_data["heading"][lang])}</h2><p>{e(private_data["lead"][lang])}</p><h3>{e(private_data["parts"][0]["title"][lang])}</h3><p>{e(private_data["parts"][0]["body"][lang])}</p><h3>{e(private_data["parts"][1]["title"][lang])}</h3><p>{e(privacy_text)}</p>{art_handoff_link(lang)}','compact',id='private-portrait')
    proof=section(f'<h2>{L("Néhány munka, amelyből megismerhet bennünket.","A few examples to help you get to know us.","Einige Arbeiten, durch die Sie uns kennenlernen können.")}</h2><p>{e(C["serviceTrust"][lang])}</p><p>{L("A példák bemutatják a HIPStudio korábbi munkáit és önálló szakmai partnereink tapasztalatát. A konkrét projekt felelőseit az ajánlatban nevezzük meg. A felhasználást és a bizalmas anyagok kezelését előre egyeztetjük.","The examples show earlier HIPStudio work and the experience of our independent professional partners. Your proposal names the people responsible for the specific project. We agree usage and handling of confidential material beforehand.","Die Beispiele zeigen frühere Arbeiten von HIPStudio und die Erfahrung selbstständiger Fachpartner. Die Verantwortlichen für Ihr Projekt stehen im Angebot. Nutzung und Umgang mit vertraulichem Material klären wir vorab.")}</p>','compact',id='evidence')
    archive={r['id']:r for r in FULL_REFERENCE_DOCS[lang]['records']}
    def evidence_example(rid):
        r=archive[rid]
        # The locally displayed role, title and date are the evidence. External
        # publisher links are optional verification only (not another service).
        # Exact project or publisher URL, not a participant biography or profile.
        src={
            'reference-entry-d5f36054a9da9c7f48a8':'https://welovebudapest.com/cikk/2020/12/14/ferjen-bele-a-normalitasba-a-veszteseg-interju-limpar-imre-pszichologussal/',
            'reference-entry-12bea09569e166441bec':'https://www.filharmonikusok.hu/wp-content/uploads/2020/03/nfz_musorfuzet_martonvasar_2020_web.pdf#page=8',
            'reference-entry-8b43d3efa9096a1a7fd5':'https://www.linkedin.com/posts/nora-laduver-0b384a252_tud%C3%A1sh%C3%ADd-p%C3%A1lyav%C3%A1laszt%C3%A1si-tudashid-activity-7420771927390269440-i3Lb',
            'team-work-toth-bmw-530d':'https://piacesprofit.hu/cikkek/tarsadalom/megy-az-uzlet.html',
            'flickr-public-72177720337623409':'https://www.flickr.com/photos/vipach/albums/72177720337623409/',
            'flickr-public-72177720337673039':'https://www.flickr.com/photos/vipach/albums/72177720337673039/',
            'reference-film-5dO3g7lculM':'https://www.youtube.com/watch?v=5dO3g7lculM',
            'reference-film-nuH93Lys9vo':'https://www.youtube.com/watch?v=nuH93Lys9vo',
            'team-work-gamos-milc-club':'https://gamosvideo.com/?mtheme_portfolio=milc-club-podcast',
            'reference-entry-4103943ff2278fe6e571':'https://www.boon.hu/helyi-kozelet/2012/05/boonhetfo-ki-lesz-a-varos-hangja',
            'team-work-deak-broadcast-event':'https://wrrc.dance/competitions/calendar/calendar-details/?id=3471',
        }[rid]
        assert src in r['links'] or src==r['original'],(rid,lang,src)
        source=source_link(src,L("Eredeti forrás","Original source","Originalquelle")) if src else ''
        return f'<li id="service-reference-{e(rid)}"><h3>{e(r["title"])}</h3><p>{e(r["year"])} · {e(r["label"])}</p>{source}</li>'
    examples=''.join(evidence_example(rid) for rid in SERVICE_REFERENCES[key])
    proof+=section(f'<h2>{L("Kapcsolódó munkáink","Related work","Passende Referenzen")}</h2><ul class="hs-service-evidence" data-service-evidence="{key}">{examples}</ul>','compact')
    media=portfolio_gallery(key,lang)+service_video_references(key,lang)
    if key=='podcast':
        p=PODCAST_EVIDENCE
        media+=section(f'<div class="hs-split" id="{e(p["id"])}"><div><p class="hs-eyebrow">2023–2024</p><h2>{e(p["name"])}</h2></div><div><p>{e(p["description"][lang])}</p>{source_link(p["source"],L("A BGE hivatalos podcastoldala","Official BGE podcast page","Offizielle BGE-Podcastseite"))}<p>{source_link(TEAM["videoPartner"]["bgeSource"],"Gamos Videography · BGE Business Podcast")}</p>{a("#service-reference-team-work-gamos-milc-club","MILC Club Podcast","hs-text-link")}</div></div>','soft')

    steps=''.join(f'<article><p class="hs-index" aria-hidden="true">0{i+1}</p><h3>{e(step["name"][lang])}</h3><p>{e(step["text"][lang])}</p></article>' for i,step in enumerate(SERVICE_PROCESS[key]))
    process=section(f'<h2>{L("Így dolgozunk együtt","How we work together","So arbeiten wir zusammen")}</h2><div class="hs-process hs-production-steps">{steps}</div>','soft',id='process')
    faqs=[]
    for i,(q,ans) in enumerate(s['faq'][lang]):
        first,sep,rest=ans.partition('. ')
        content=f'<strong>{e(first+("." if sep else ""))}</strong>'+(' '+e(rest) if sep else '')
        faqs.append(f'<details><summary>{e(q)}</summary><div class="hs-disclosure"><p>{content}</p></div></details>')
    questions=section(f'<p class="hs-eyebrow">{L("Mielőtt dönt","Before you decide","Vor Ihrer Entscheidung")}</p><h2>{L("Gyakori kérdések","Frequently asked questions","Häufige Fragen")}</h2><div class="hs-faq">{"".join(faqs)}</div>',id='questions')
    scenarios=''.join(f'<article><span aria-hidden="true">0{i+1}</span><h3>{e(x[lang])}</h3></article>' for i,x in enumerate(C['serviceScenarios'][key]))
    scope+=section(f'<h2>{L("Milyen helyzetekben?","Which situations?","In welchen Situationen?")}</h2><div class="hs-scenario-grid">{scenarios}</div>','soft',id='scope')
    scope_items=''.join(f'<li>{e(item)}</li>' for item in s['scope'][lang])
    cue_items=''.join(f'<p>{e(cue)}</p>' for cue in C['serviceDecisionCues'][key][lang])
    scope+=section(f'<div class="hs-service-scope" data-service-scope="{e(key)}"><h2>{L("Mit egyeztetünk?","What do we agree?","Was stimmen wir ab?")}</h2><ul>{scope_items}</ul>{cue_items}</div>','compact',id='scope-details')

    def fold(kind,label,body):
        return f'<details class="hs-service-decision" data-service-decision="{kind}"><summary><span>{e(label)}</span></summary><div class="hs-service-decision-body">{body}</div></details>'
    decision_titles={
        'portrait':(L('Mikor érdemes új portrét készíteni?','When is it time for a new portrait?','Wann ist ein neues Porträt sinnvoll?'),L('Egy portré vagy egy teljes sorozat?','One portrait or a full series?','Ein Porträt oder eine ganze Serie?'),L('Hogyan zajlik a fotózás?','How does a portrait session work?','Wie läuft das Porträtshooting ab?')),
        'brand':(L('Mikor van szüksége egységes képanyagra?','When do you need a consistent image library?','Wann brauchen Sie ein einheitliches Bildmaterial?'),L('Milyen képek szolgálják a márkáját?','Which images serve your brand?','Welche Bilder passen zu Ihrer Marke?'),L('Hogyan tervezzük meg a produkciót?','How do we plan the production?','Wie planen wir die Produktion?')),
        'event':(L('Mikor érdemes dokumentálni az eseményét?','When is it worth documenting your event?','Wann lohnt es sich, Ihre Veranstaltung zu dokumentieren?'),L('Milyen eseményeket és pillanatokat örökítünk meg?','What events and moments do we capture?','Welche Veranstaltungen und Momente halten wir fest?'),L('Hogyan dolgozunk a rendezvényen?','How do we work at your event?','Wie arbeiten wir bei Ihrer Veranstaltung?')),
        'production':(L('Mikor érdemes egy kézben tartani a produkciót?','When is it worth coordinating production centrally?','Wann lohnt sich die Produktion aus einer Hand?'),L('Milyen produkciókban tudunk segíteni?','Which productions can we support?','Bei welchen Produktionen können wir helfen?'),L('Hogyan lesz az ötletből kész produkció?','How does an idea become a finished production?','Wie wird aus der Idee eine fertige Produktion?')),
        'podcast':(L('Kinek szól a podcastkészítés?','Who is podcast production for?','Für wen ist Podcastproduktion sinnvoll?'),L('Milyen műsorformátumokban gondolkodhat?','What programme formats can you consider?','Welche Sendungsformate kommen infrage?'),L('Hogyan jutunk el az ötlettől a kész adásig?','How do we go from idea to finished episode?','Wie kommen wir von der Idee zur fertigen Folge?')),
        'stream':(L('Mikor érdemes élőben közvetíteni?','When is a live broadcast worthwhile?','Wann ist eine Liveübertragung sinnvoll?'),L('Rendezvényközvetítés vagy élő termékbemutató?','Event broadcast or live product presentation?','Veranstaltungsübertragung oder Live-Produktpräsentation?'),L('Hogyan készülünk fel az élő adásra?','How do we prepare for a live broadcast?','Wie bereiten wir die Livesendung vor?')),
    }[key]
    def disclosures(folds):
        return f'<section class="hs-service-decisions" aria-label="{e(L("A szolgáltatás részletei","Service details","Leistungsdetails"))}"><div class="hs-wrap">{"".join(folds)}</div></section>'
    expanded=key in SERVICE_DEPTH and key in ('production','stream')
    if expanded: approach=depth_section(key,lang)+approach
    approach+=service_benefit_section(key,lang)
    out+=service_stage('understanding',approach+disclosures([fold('fit',decision_titles[0],fit),fold('scope',decision_titles[1],scope)]))
    out+=service_stage('trust',disclosures([fold('evidence',L('Milyen tapasztalat áll a munka mögött?','What experience informs our work?','Welche Erfahrung steht hinter unserer Arbeit?'),proof)])+media)
    out+=service_stage('retention',(depth_text(key,lang,3) if expanded else '')+disclosures([fold('process',decision_titles[2],process),fold('questions',L('Átadás, felhasználás és gyakori kérdések','Delivery, usage and frequently asked questions','Übergabe, Nutzung und häufige Fragen'),questions)]))
    contact_detail=d['nextDetail'][lang]
    note=f'<p>{e(J["private"]["parts"][2]["body"][lang])}</p>' if key=='portrait' else ''
    out+=service_contact(lang,SERVICE_DEPTH[key][lang][4]['title'] if expanded else d["next"][lang],contact_detail,note)
    return out
def private(lang):
    L=lambda hu,en,de:t(lang,hu,en,de); d=J['private']
    out=hero('private',lang,L('Portréfotózás · Budapestről országosan','Portrait photography · Budapest and across Hungary','Porträtfotografie · Budapest und ganz Ungarn'),d['heading'][lang],d['lead'][lang],service='portrait',compact=True)
    def part(i):
        rec=d['parts'][i]
        return section(f'<h2>{e(rec["title"][lang])}</h2><p>{e(rec["body"][lang])}</p>','soft')
    out+=service_stage('understanding',part(0)+section(art_handoff_link(lang),'compact'))
    out+=service_stage('trust',part(1)+section(f'<details class="hs-private-gallery" data-private-gallery><summary>{L("Személyes portréportfólió megtekintése (18+)","View the personal portrait portfolio (18+)","Persönliches Porträtportfolio ansehen (18+)")}</summary>{portfolio_gallery("private",lang)}</details>','compact',id='artistic-portfolio'))
    out+=service_stage('retention',part(2))
    out+=service_contact(lang,L("Időpont egyeztetése","Arrange a session","Termin vereinbaren"),L("Diszkréten, közvetlenül felveheti velünk a kapcsolatot.","Get in touch with us directly and discreetly.","Nehmen Sie diskret und direkt Kontakt mit uns auf."))
    return out
def team_references(lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    roles={'studio':L('HIPStudio · eredeti fotókredit','HIPStudio · original photo credit','HIPStudio · Originalfotocredit'),'team':L('Csapattagok szakmai projektje','Team members’ professional project','Fachprojekt der Teammitglieder'),'partner':L('Önálló partneri referencia','Independent partner reference','Eigenständige Partnerreferenz')}
    rows=[]
    for w in sorted(TEAM['works'],key=lambda x:x['year'] or '',reverse=True):
        names=' · '.join(TEAM_PEOPLE[i]['name'] for i in w['people']);year=f'<p class="hs-eyebrow">{e(w["year"])}</p>' if w['year'] else ''
        rows.append(f'<article class="hs-team-card" id="team-work-{e(w["id"])}" data-team-work="{e(w["category"])}">{year}<p class="hs-partner-role">{e(roles[w["category"]])}</p><h3>{e(w["title"])}</h3><p><strong>{e(names)}</strong></p><p>{e(w["desc"][lang])}</p><div class="hs-source-links">{"".join(ext(url,label) for label,url in w["links"])}</div></article>')
    cross=''.join(f'<p>{e(w["desc"][lang])} {a("#"+w["anchor"],w["title"],"hs-text-link")}</p>' for w in TEAM['related'])
    return section(f'<h2>{L("Csapatunk válogatott szakmai munkái","Selected work by our team","Ausgewählte Arbeiten unseres Teams")}</h2><p>{e(TEAM["boundary"][lang])}</p><div class="hs-team-grid">{"".join(rows)}</div><div class="hs-team-related">{cross}</div>{a(h("about",lang)+"#founding-team",L("Rólunk","About us","Über uns"),"hs-text-link")}','soft',id='team-references')
def references(lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    gallery_names={'portrait':L('Portréfotó-galéria','Portrait photo gallery','Porträtfotogalerie'),'brand':L('Brandfotó-galéria','Brand photo gallery','Brandfotogalerie'),'event':L('Rendezvényfotó-portfólió','Event photography portfolio','Eventfotografie-Portfolio')}
    folds=[]
    for key in REFERENCE_GALLERY_KEYS:
        name=gallery_names[key];count=len(REFERENCE_GALLERIES[key]);label=L('kép','images','Bilder')
        folds.append(f'<details class="hs-reference-photo-fold" name="reference-photo-gallery" id="reference-gallery-{e(key)}" data-reference-gallery="{e(key)}"><summary><span>{e(name)}</span><small>{count} {e(label)}</small></summary><div class="hs-reference-gallery-content">{portfolio_gallery(key,lang,embedded=True)}<div class="hs-reference-gallery-actions">{a(h(key,lang)+"#portfolio",L("A teljes szolgáltatás és portfólió","Full service and portfolio","Gesamte Leistung und Portfolio")+" →","hs-text-link")}</div></div></details>')
    gallery_links=section(f'<h2>{L("Fotográfiai portfólió","Photography portfolio","Fotografisches Portfolio")}</h2><p>{L("Nyissa meg azt a fotógalériát, amelyik érdekli. A válogatás a HIPStudio és önálló szakmai partnereink alkotói látásmódját mutatja be; nem mindegyik kép HIPStudio-megbízásból származik.","Open the photo gallery you are interested in. These selections show the photographic approach of HIPStudio and our independent professional partners; not every photograph comes from a HIPStudio commission.","Öffnen Sie die Fotogalerie, die Sie interessiert. Die Auswahl zeigt den fotografischen Ansatz von HIPStudio und unseren selbstständigen Fachpartnern; nicht jedes Bild stammt aus einem HIPStudio-Auftrag.")}</p><div class="hs-reference-photo-disclosures">{"".join(folds)}</div>',id='wix-photo-galleries')
    jump=section(section_nav(lang,[('wix-photo-galleries',L('Fotók','Photos','Fotos')),('wikipedia-uses',L('Wikipédia-portrék','Wikipedia portraits','Wikipedia-Porträts')),('partner-references',L('Összes referencia','All references','Alle Referenzen'))]),'compact')
    return hero('references',lang,'HIPStudio · 2006',labels('references',lang),t(lang,"Sokféle emberrel és történettel találkoztunk az elmúlt több mint húsz évben. Szeretnénk megmutatni Önnek néhány munkánkat, és azt is, milyen tapasztalatot hoznak a közös munkába önálló szakmai partnereink.","Over more than twenty years, we have met many different people and stories. We would like to share some of that work with you and show the experience our independent partners bring to our collaborations.","In mehr als zwanzig Jahren sind uns viele Menschen und Geschichten begegnet. Gerne zeigen wir Ihnen einen Teil unserer Arbeiten und die Erfahrung, die unsere selbstständigen Fachpartner in gemeinsame Projekte einbringen."),compact=True)+jump+gallery_links+section(render_full_reference(lang),'soft',id='partner-references')

def partners(lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    cards=''.join(f'<figure class="hs-historical-logo" data-partner-logo="{e(x["id"])}"><img src="/assets/focus-partner-logos/{e(x["id"])}.webp" width="{x["width"]}" height="{x["height"]}" alt="{e(x["name"])}" loading="lazy" decoding="async"><figcaption>{e(x["name"])}</figcaption></figure>' for x in PARTNER_LOGOS['logos'])
    return hero('partners',lang,'HIPStudio · 2006',L('Korábbi és jelenlegi partnereink','Past and present partners','Frühere und aktuelle Partner'),L('Sokat tanultunk azoktól, akikkel az elmúlt több mint húsz évben együtt dolgoztunk. Itt korábbi és jelenlegi szakmai partnereink, valamint korábbi együttműködéseink válogatott példái ismerhetők meg. A logók nem jelentenek jelenlegi megbízást vagy ajánlást.','We have learned a great deal from the people we have worked with over more than twenty years. Meet our past and present professional partners and explore selected examples of past collaborations. The logos do not establish current engagements or endorsements.','Von den Menschen, mit denen wir seit mehr als zwanzig Jahren zusammengearbeitet haben, haben wir viel gelernt. Hier lernen Sie frühere und heutige Fachpartner sowie ausgewählte frühere Kooperationen kennen. Die Logos belegen keine aktuellen Aufträge oder Empfehlungen.'),compact=True)+section(f'<h2>{L("Korábbi szakmai együttműködések és projektek","Historical collaborations and projects","Frühere Zusammenarbeiten und Projekte")}</h2><p>{L("Az évek során sokféle területen dolgoztunk együtt cégekkel, márkákkal és szervezetekkel. A munkáink történeteit és a résztvevők szerepét a referenciáink között ismerheti meg.","Over the years, we have worked with companies, brands and organisations in many fields. Explore our references to learn about individual projects and roles.","Im Laufe der Jahre haben wir mit Unternehmen, Marken und Organisationen in vielen Bereichen gearbeitet. In unseren Referenzen erfahren Sie mehr über einzelne Projekte und Rollen.")} {a(h("references",lang),labels("references",lang)+" →","hs-text-link")}</p><div class="hs-historical-logo-grid">{cards}</div>','soft',id='historical-partner-logos')+section(f'<h2>{L("Önálló szakmai partnereink","Independent professional partners","Selbstständige Fachpartner")}</h2><p>{L("Minden feladathoz a megfelelő szakmai csapatot állítjuk össze. Az ajánlatban és a szerződésben mindig megnevezzük a tényleges szolgáltatót.","We put together the right professional team for each assignment. Your proposal and contract always identify the actual service provider.","Für jeden Auftrag stellen wir das passende Fachteam zusammen. Das Angebot und der Vertrag benennen stets den tatsächlichen Leistungserbringer.")}</p>{professional_partners(lang)}<div class="hs-actions">{a(h("references",lang),labels("references",lang)+" →","hs-text-link")}</div>')
def about(lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    story=ABOUT_STORY
    srcs={x['id']:x for x in story['sources']}
    def source_link(sid):
        x=srcs[sid]
        if 'anchor' in x:return a(h('references',lang)+'#'+x['anchor'],x['label'],'hs-text-link')
        if 'url' not in x:return f'<span class="hs-story-source-note">{e(x["label"][lang])}</span>'
        return ext(x['url'],x['label'])
    def linked_body(part):
        body=part['body'][lang];mapping={item['label'][lang]:item['anchor'] for item in part.get('referenceLinks',[])}
        archive_ids={item['id'] for item in FULL_REFERENCE_DOCS[lang]['records']}
        assert all(label in body and anchor in archive_ids for label,anchor in mapping.items()),part['id']
        if not mapping:return e(body)
        pattern='('+'|'.join(re.escape(label) for label in sorted(mapping,key=len,reverse=True))+')'
        return ''.join(a(h('references',lang)+'#'+mapping[term],term,'hs-story-reference') if term in mapping else e(term) for term in re.split(pattern,body))
    sections=[]
    for n,part in enumerate(story['sections'],1):
        links=''.join(source_link(sid) for sid in part['sources'])
        refs=f'<details class="hs-story-evidence"><summary>{e(L("Források","Sources","Quellen"))}</summary><div class="hs-story-sources">{links}</div></details>' if links else ''
        sections.append(f'<article class="hs-story-chapter" data-story-chapter="{e(part["id"])}"><p class="hs-index" aria-hidden="true">{n:02}</p><div><h2>{e(part["heading"][lang])}</h2><p>{linked_body(part)}</p>{refs}</div></article>')
    out=hero('about',lang,'HIPStudio · 2006',story['headline'][lang],story['lead'][lang],compact=True)
    out+=section(f'<div class="hs-story-chapters">{"".join(sections)}</div>','soft',id='founding-team')
    chronology=story['timeline']
    sequence=''.join(f'<li data-team-year="{row["year"]}"><time datetime="{row["year"]}">{row["year"]}</time><div><h3>{e(" · ".join(row["names"]))}</h3><p>{e(row["description"][lang])}</p></div></li>' for row in chronology['entries'])
    out+=section(f'<h2 id="team-timeline-heading">{e(chronology["heading"][lang])}</h2><p>{e(chronology["source"][lang])}</p><ol class="hs-team-timeline" aria-labelledby="team-timeline-heading">{sequence}</ol><p class="hs-team-timeline-source">{e(L("A 2016-os archivált HIPStudio kapcsolat oldal például Tóth László Rudolf korabeli szerepét dokumentálja, nem a teljes idővonalat.","The archived HIPStudio contact page from 2016, for example, documents László Rudolf Tóth’s role at that time, not the entire timeline.","Die archivierte HIPStudio-Kontaktseite aus 2016 dokumentiert beispielsweise László Rudolf Tóths damalige Rolle, nicht die gesamte Zeitleiste."))} {source_link(chronology["corroboratingSource"])}</p>','compact',id='team-timeline')

    out+=section(professional_partners(lang),'compact',id='current-partners')
    eco=C['ecosystemEvidence'];pathway=eco['pathway'];amb=eco['ambassadors']
    out+=section(f'<h2>{e(pathway["title"][lang])}</h2><p>{e(pathway["body"][lang])}</p><h3>{e(amb["title"][lang])}</h3><p>{e(amb["body"][lang])}</p><p>{ext(amb["source"],L("Az OM SYSTEM magyarországi nagyköveti listája","OM SYSTEM Hungary ambassador listing","OM SYSTEM Botschafterliste Ungarn"))}</p>','compact',id='professional-pathway')

    interview=story['interview']
    videolinks=''.join(ext(url,L(f"Záridő – {i}. rész",f"Záridő – part {i}",f"Záridő – Teil {i}")) for i,url in enumerate(interview['videos'],1))
    out+=section(f'<div class="hs-split"><div><h2>{L("A történet forrásai","Sources behind the story","Quellen zur Geschichte")}</h2><p>{e(story["sourceIntro"][lang])}</p></div><div class="hs-story-sources">{ext(interview["playlist"],L("A háromrészes Záridő-sorozat","The three-part Záridő series","Die dreiteilige Záridő-Serie"))}{videolinks}</div></div>','compact',id='story-sources')
    out+=section(f'<div class="hs-actions">{a(h("references",lang),labels("references",lang)+" →","hs-text-link")}</div>','compact')
    return out
def contact_partners(lang):
    cards=[]
    for record in CONTACT_PARTNERS['records']:
        person=TEAM_PEOPLE[record['id']];picture=record.get('image');visual=''
        if picture:
            caption=f'<figcaption>{e(picture["historicalLabel"][lang])}</figcaption>' if 'historicalLabel' in picture else ''
            visual=f'<figure><img src="{e(picture["path"])}" width="{picture["width"]}" height="{picture["height"]}" alt="{e(person["name"])}" loading="lazy" decoding="async">{caption}</figure>'
        ambassador=f'<p class="hs-contact-ambassador">{e(contact_partner_ambassador(record,lang))}</p>' if record['omSystemAmbassador'] else ''
        cards.append(f'<article class="hs-contact-partner" data-contact-partner="{e(record["id"])}" role="listitem">{visual}<div class="hs-contact-partner-copy"><h3>{e(person["name"])}</h3><p class="hs-contact-role">{e(contact_partner_role(record,lang))}</p><p class="hs-contact-role" data-team-since="{record["teamSince"]}">{e(contact_team_since(record,lang))}</p>{ambassador}<p>{e(contact_partner_bio(record,lang))}</p></div></article>')
    history=a(h('about',lang)+'#team-timeline',t(lang,'A csapat története','Our team history','Unsere Teamgeschichte'),'hs-text-link')
    return section(f'<h2 id="contact-partners-heading">{e(CONTACT_PARTNERS["heading"][lang])}</h2><p>{e(CONTACT_PARTNERS["intro"][lang])}</p><p>{history}</p><div class="hs-contact-partner-grid" role="list" aria-labelledby="contact-partners-heading">{"".join(cards)}</div>','soft',id='contact-partners')
def contact(lang):
    options=[('','—')]+[(SERVICE_PRESET[k],labels(k,lang)) for k in GROUPS]+[('other',t(lang,'Még nem tudom, melyik szolgáltatásra van szükségem','I am not sure which service I need','Ich weiß noch nicht, welche Leistung ich brauche'))]
    select=''.join(f'<option value="{e(v)}">{e(n)}</option>' for v,n in options)
    L=lambda hu,en,de:t(lang,hu,en,de)
    goal_options=[('','—')]+[('goal-'+k,HOME_JOURNEY['goals'][k]['title'][lang]) for k in GROUPS]+[('goal-other',L('Egyéb vagy még nem tudom','Other or not sure yet','Sonstiges oder noch unklar'))]
    goals=''.join(f'<option value="{e(v)}">{e(n)}</option>' for v,n in goal_options)
    form=f'''<form class="hs-form" data-hs-contact data-language="{lang}" data-mode="review" data-endpoint="" method="post" action="{h("contact",lang)}">
<label>{L("Név *","Name *","Name *")}<input name="name" autocomplete="name" required maxlength="120"></label>
<label>{L("E-mail *","Email *","E-Mail *")}<input name="email" type="email" autocomplete="email" required maxlength="254"></label>
<label>{L("Cég (opcionális)","Company (optional)","Unternehmen (optional)")}<input name="company" autocomplete="organization" maxlength="160"></label>
<label>{L("Telefon (opcionális)","Phone (optional)","Telefon (optional)")}<input name="phone" type="tel" autocomplete="tel" maxlength="40"></label>
<label>{L("Melyik szolgáltatás érdekli?","Which service are you interested in?","Für welche Leistung interessieren Sie sich?")}<select name="service">{select}</select></label>
<label>{L("Mi a célja?","What would you like to achieve?","Was möchten Sie erreichen?")}<select name="goal">{goals}</select></label>
<label>{L("Üzenet *","Message *","Nachricht *")}<textarea name="message" required maxlength="4000"></textarea></label>
<div class="hs-honeypot" aria-hidden="true"><label>Website<input name="website" tabindex="-1" autocomplete="off"></label></div>
<label class="hs-checkbox"><input type="checkbox" name="privacy_acknowledged" required><span>{L("Elolvastam az adatkezelési tájékoztatót.","I have read the privacy notice.","Ich habe die Datenschutzhinweise gelesen.")} {a(PRIVACY[lang],L("Adatvédelem","Privacy","Datenschutz"))}</span></label>
<button class="hs-button hs-button--solid" type="submit" disabled>{L("Üzenet küldése","Send enquiry","Anfrage senden")}</button><p data-status role="status" aria-live="polite">{L("Az előnézetben az űrlap nem küld adatot. Kérjük, írjon közvetlenül e-mailt vagy hívjon bennünket.","This preview does not send the form. Please email or call us directly.","In dieser Vorschau werden keine Formulardaten gesendet. Bitte kontaktieren Sie uns direkt per E-Mail oder telefonisch.")}</p></form>'''
    profile=CONTACT_PROFILE
    profile_card=f'<div class="hs-contact-person"><img src="{e(profile["path"])}" width="{profile["width"]}" height="{profile["height"]}" alt="{e(profile["name"])}" loading="lazy" decoding="async"><div><h2>{e(profile["name"])}</h2><p class="hs-contact-role">{e(profile["role"][lang])}</p><p class="hs-contact-role" data-team-since="{profile["teamSince"]}">{e(contact_team_since(profile,lang))}</p><p>{e(profile["bio"][lang])}</p></div></div>'
    return hero('contact',lang,'HIPStudio · 1111 Budapest',labels('contact',lang),L("Írja meg, milyen feladaton dolgozik, mi a célja, hol és mikorra van szüksége az anyagra. Ezek alapján egyeztetünk a részletekről.","Tell us about your assignment, its purpose, location and deadline. We will discuss the details from there.","Schreiben Sie uns, worum es bei Ihrer Aufgabe geht, was das Ziel ist, wo und bis wann Sie das Material benötigen. Anschließend besprechen wir die Details."),compact=True)+section(f'<div class="hs-split"><div><h2>{L("Megkeresés","Enquiry","Anfrage")}</h2>{form}</div><div>{profile_card}<h2>HIPStudio</h2><p>{studio_map(lang)}</p><p>info@hipstudio.hu<br><a href="tel:+36302215506">+36 30 221 5506</a></p><p>{L("A HIPStudio szolgáltatója:","HIPStudio service provider:","Leistungserbringer HIPStudio:")} {e(C["operator"]["name"])}</p><p>{L("A stúdiólátogatás és a produkció időpontja előzetes egyeztetés tárgya.","Studio visits and production times are arranged in advance.","Studiobesuche und Produktionszeiten werden vorher vereinbart.")}</p>{a(h("legal",lang),labels("legal",lang),"hs-button")}</div></div>','',id='request')+contact_partners(lang)
def trust(lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    return hero('trust',lang,'HIPStudio',labels('trust',lang),L('A bizalomra minden munkánk során nagy hangsúlyt fektetünk. Fontos, hogy Ön is lássa, hogyan dolgozunk, hogyan gondoskodunk az adatairól és ki felel a döntésekért.','We place great importance on trust in every project. We want you to know how we work, how we look after your data and who is responsible for decisions.','Bei jedem Auftrag legen wir großen Wert auf Vertrauen. Sie sollen wissen, wie wir arbeiten, wie wir mit Ihren Daten umgehen und wer die Entscheidungen verantwortet.'),compact=True)+section(''.join(f'<div class="hs-legal-item"><h2>{e(part["title"][lang])}</h2><p>{e(part["body"][lang])}</p></div>' for part in J['trust'])+f'<div class="hs-actions">{a(PRIVACY[lang],labels("privacy",lang),"hs-button")}{a(h("legal",lang),labels("legal",lang)+" →","hs-text-link")}</div>')
def legal(lang):
    return (hero('legal',lang,'Hipstudió Kft.',labels('legal',lang),t(lang,"Itt megtalálja a stúdió és a szerződő jogi személy adatait.","Here you will find the details of the studio and the contracting legal entity.","Hier finden Sie die Angaben zum Studio und zur vertragschließenden Rechtsperson."),compact=True)+section(f'<h2>{e(C["operator"]["name"])}</h2><p>{t(lang,"Székhely","Registered office","Firmensitz")}: {e(C["operator"]["registered"])}<br>{t(lang,"Cégjegyzékszám","Company registration","Firmenbuchnummer")}: {e(C["operator"]["companyRegistration"])}<br>{t(lang,"Adószám","Tax number","Steuernummer")}: {e(C["operator"]["taxNumber"])}<br>{t(lang,"Nyilvántartó cégbíróság","Register court","Registergericht")}: {e(C["operator"]["registryCourt"])}<br>{t(lang,"Ügyvezető","Managing director","Geschäftsführerin")}: Németh Tímea<br>{t(lang,"Stúdió","Studio","Studio")}: {studio_map(lang)}<br>info@hipstudio.hu · +36 30 221 5506</p><p>{t(lang,"Az adószámot 2026. december 24-én a NAV nyilvános adatbázisában ellenőriztük.","The tax number was verified in the official NAV public database on 24 December 2026.","Die Steuernummer wurde am 24. Dezember 2026 in der öffentlichen NAV-Datenbank überprüft.")}</p>{ext(C["operator"]["taxVerification"]["source"],t(lang,"NAV adóalany-nyilvántartás","NAV taxpayer register","NAV-Steuerregister"))}')
    +section(f'<h2>{t(lang,"Szakmai partnerségek","Professional partnerships","Fachliche Partnerschaften")}</h2><p>{e(t(lang,"A HIPStudio korábbi és jelenlegi önálló szakmai partnerei közé tartozik Tóth László Rudolf, Deák András, Speier Vikó, Bánhalmi Norbert és Szabó-Gamos Attila.","Past and present independent professional partners of HIPStudio include László Rudolf Tóth, András Deák, Vikó Speier, Norbert Bánhalmi and Attila Szabó-Gamos.","Zu den früheren und heutigen selbstständigen Fachpartnern von HIPStudio zählen László Rudolf Tóth, András Deák, Vikó Speier, Norbert Bánhalmi und Attila Szabó-Gamos."))}</p><p>{e(t(lang,"A BANHALMI Photography és Speier Vikó vállalkozása a Hipstudió Kft.-től jogilag elkülönül. A VIPACH Budapest független szakmai közösségével projektalapú együttműködések valósulhatnak meg. A HIPStudio az OM SYSTEM magyarországi márkanagyköveteivel is szakmai együttműködésben dolgozik, a nagyköveti szerep az érintett személyekhez kapcsolódik.","BANHALMI Photography and Vikó Speier’s business are legally separate from Hipstudió Kft. Project-based collaborations may arise with the independent professional community VIPACH Budapest. HIPStudio also works professionally with OM SYSTEM Hungary brand ambassadors; these ambassador roles belong to the individuals concerned.","BANHALMI Photography und das eigenständige Unternehmen von Vikó Speier sind rechtlich von Hipstudió Kft. getrennt. Mit der unabhängigen Fachgemeinschaft VIPACH Budapest können projektbezogene Kooperationen entstehen. HIPStudio arbeitet auch fachlich mit Markenbotschaftern von OM SYSTEM Ungarn zusammen; die jeweilige Botschafterrolle ist an die betreffende Person gebunden."))}</p><p>{e(t(lang,"A weboldal üzemeltetője és adatkezelője továbbra is a Hipstudió Kft.; a partnerek felsorolása önmagában nem jelent közös tulajdont, munkaviszonyt vagy közös adatkezelést. Az adott megbízás szerződő felét az ajánlatban, szerződésben és számlán nevezzük meg.","Hipstudió Kft. remains the operator and data controller of the website; listing the partners does not in itself imply common ownership, employment or joint controllership. The contracting party for each assignment is identified in the proposal, contract and invoice.","Betreiber und datenschutzrechtlich Verantwortlicher dieser Website bleibt Hipstudió Kft.; die Nennung der Partner bedeutet für sich genommen weder gemeinsame Eigentumsverhältnisse noch ein Arbeitsverhältnis oder eine gemeinsame datenschutzrechtliche Verantwortlichkeit. Der Vertragspartner des jeweiligen Auftrags wird im Angebot, Vertrag und auf der Rechnung genannt."))}</p>','compact',id='professional-partnerships'))
def privacy(lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    cfg=json.loads((R/'content/privacy-governance.json').read_text(encoding='utf-8'));controller=cfg['controller'];authority=cfg['supervisoryAuthority']
    parts=[
      (L('Adatkezelő','Controller','Verantwortlicher'),f'{e(controller["legalName"])} · {e(controller["registeredOffice"])} · {e(controller["taxNumber"])} · {e(controller["companyRegistrationNumber"])} · <a href="mailto:info@hipstudio.hu">info@hipstudio.hu</a>'),
      (L('Kapcsolatfelvétel','Contacting us','Kontaktaufnahme'),e(L('A megkeresés és ajánlatkérés megválaszolásához név, e-mail-cím és üzenet szükséges. A cég, telefon és a szolgáltatás megjelölése opcionális. Az előnézeti űrlap nem továbbít adatot. A közvetlen e-mailes megkeresés a szerződéskötést megelőző lépésekhez kapcsolódik (GDPR 6. cikk (1) b)); az arányos biztonsági célú adatkezelés jogalapja jogos érdek lehet (6. cikk (1) f)).','Name, email address and message are needed to reply to enquiries. Company, telephone and service selection are optional. The preview form does not transmit data. Direct email enquiries relate to pre-contractual steps (GDPR Art. 6(1)(b)); proportionate security processing may rely on legitimate interests (Art. 6(1)(f)).','Name, E-Mail-Adresse und Nachricht sind für die Beantwortung von Anfragen erforderlich; Unternehmen, Telefon und Leistungsauswahl sind freiwillig. Das Vorschauformular übermittelt keine Daten. Direkte E-Mail-Anfragen betreffen vorvertragliche Maßnahmen (Art. 6 Abs. 1 lit. b DSGVO); angemessene Sicherheitsverarbeitung kann auf berechtigten Interessen beruhen (Art. 6 Abs. 1 lit. f).'))),
      (L('Megőrzés és diszkréció','Retention and discretion','Speicherung und Diskretion'),e(L('A meglévő adatkezelési szabályzat szerint a szerződéssé nem váló megkereséseket az utolsó érdemi kapcsolat után 12 hónappal töröljük vagy anonimizáljuk. A szerződéses és számlázási adatokat a jogszabályban előírt ideig őrizzük meg. Ne küldjön intim, egészségügyi vagy más érzékeny személyes adatot a megkeresésben.','Under the existing privacy policy, enquiries not resulting in a contract are deleted or anonymised 12 months after the last meaningful contact. Contract and accounting data are retained as required by law. Please do not include intimate, health or other sensitive personal information in an enquiry.','Nach der bestehenden Datenschutzerklärung werden Anfragen ohne Vertragsabschluss 12 Monate nach dem letzten wesentlichen Kontakt gelöscht oder anonymisiert. Vertrags- und Abrechnungsdaten werden entsprechend den rechtlichen Anforderungen aufbewahrt. Senden Sie keine intimen, Gesundheits- oder anderen sensiblen personenbezogenen Daten.'))),
      (L('Adatfeldolgozók és analitika','Processors and analytics','Auftragsverarbeiter und Analyse'),e(L('A felülvizsgálati oldalt GitHub Pages szolgálja ki. A Google Workspace/Gmail a közvetlen levelezést kezeli; a tervezett űrlap-backend és opcionális Google Analytics csak ellenőrzött éles konfiguráció után aktiválható. Analitika az Ön külön hozzájárulásához kötött, az előnézetben nem fut. Az adatfeldolgozói szerződéseket és adattovábbítási mechanizmusokat élesítés előtt ellenőrizzük.','GitHub Pages hosts the review site. Google Workspace/Gmail handles direct email; the proposed form backend and optional Google Analytics require a verified production configuration before activation. Analytics requires separate consent and does not run in preview. Processor agreements and any transfer mechanisms must be checked before activation.','GitHub Pages hostet die Vorschau. Google Workspace/Gmail verarbeitet direkte E-Mails; das geplante Formular-Backend und optionale Google Analytics werden erst nach Prüfung der Produktivkonfiguration aktiviert. Analyse erfordert eine gesonderte Einwilligung und ist in der Vorschau deaktiviert. Verarbeitungsverträge und Übermittlungsmechanismen werden vor Aktivierung geprüft.'))),
      (L('Külső videólejátszó','External video player','Externer Videoplayer'),e(video_note(lang))+f' <a href="https://policies.google.com/privacy" rel="noopener noreferrer" target="_blank">{L("Google adatvédelem","Google privacy policy","Google-Datenschutzerklärung")}</a>'),
      (L('Az Ön jogai','Your rights','Ihre Rechte'),e(L('Kérhet hozzáférést, helyesbítést, törlést, korlátozást és adathordozhatóságot a jogszabályi feltételek szerint, tiltakozhat a jogos érdeken alapuló kezelés ellen, illetve panaszt tehet a felügyeleti hatóságnál. Nincs kizárólag automatizált, joghatással járó döntés.','Subject to applicable conditions, you can request access, rectification, erasure, restriction and portability, object to legitimate-interest processing and lodge a complaint with the supervisory authority. There is no solely automated decision with legal effect.','Unter den gesetzlichen Voraussetzungen können Sie Auskunft, Berichtigung, Löschung, Einschränkung und Datenübertragbarkeit verlangen, der Verarbeitung auf Grundlage berechtigter Interessen widersprechen und bei der Aufsichtsbehörde Beschwerde einlegen. Es gibt keine ausschließlich automatisierte Entscheidung mit Rechtswirkung.'))+' <a href="mailto:info@hipstudio.hu">info@hipstudio.hu</a> · '+ext(authority['website'],'NAIH')), (L('Tárhelyszolgáltató tájékoztatása','Hosting provider information','Information zum Hostinganbieter'), ext('https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages',L('GitHub Pages – a biztonsági naplózás leírása','GitHub Pages – security logging information','GitHub Pages – Informationen zur Sicherheitsprotokollierung'))+' · '+ext('https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement',L('A GitHub adatvédelmi tájékoztatója','GitHub privacy statement','GitHub-Datenschutzerklärung')))]
    return hero('privacy',lang,'HIPStudio',labels('privacy',lang),L('A kapcsolatfelvétel során kezelt személyes adatok és az előnézet működése.','The personal data used for contact and how this preview works.','Personenbezogene Daten bei Kontaktaufnahme und Funktionsweise dieser Vorschau.'),compact=True)+section(''.join(f'<div class="hs-legal-item"><h2>{e(hd)}</h2><p>{txt}</p></div>' for hd,txt in parts))
def graph(key,lang,include_historical_team=False):
    oid=DOMAIN+'/#organization';sid=DOMAIN+'/#budapest-studio';wid=DOMAIN+'/#website';url=absolute(key,lang)
    org={'@type':'Organization','@id':oid,'name':'HIPStudio','legalName':'Hipstudió Kft.','url':DOMAIN+'/','logo':{'@type':'ImageObject','url':BASE+'/assets/favicon.svg','contentUrl':BASE+'/assets/favicon.svg','encodingFormat':'image/svg+xml'},'email':'info@hipstudio.hu','telephone':'+36302215506','address':{'@type':'PostalAddress','streetAddress':'Népszínház utca 25. Fe. 2.','postalCode':'1081','addressLocality':'Budapest','addressCountry':'HU'},'location':{'@id':sid}}
    studio={'@type':'Place','@id':sid,'name':'Shared Budapest photography studio','description':STUDIO['description'][lang], 'geo':{'@type':'GeoCoordinates','latitude':47.4775216,'longitude':19.0521408},'address':{'@type':'PostalAddress','streetAddress':'Lágymányosi utca 15.','postalCode':'1111','addressLocality':'Budapest','addressCountry':'HU'}}
    web={'@type':'WebSite','@id':wid,'name':'HIPStudio','url':DOMAIN+'/','description':C['brandCategory'][lang],'inLanguage':list(LANGS),'publisher':{'@id':oid}}
    page={'@type':'WebPage','@id':url+'#webpage','url':url,'name':title(key,lang),'description':desc(key,lang),'inLanguage':lang,'isPartOf':{'@id':wid}}
    if key in ('portrait','private'):page['relatedLink']=ART_TARGETS[lang]
    trail=[{'@type':'ListItem','position':1,'name':labels('home',lang),'item':absolute('home',lang)}]
    if key=='private':
        trail.append({'@type':'ListItem','position':2,'name':labels('portrait',lang),'item':absolute('portrait',lang)})
        trail.append({'@type':'ListItem','position':3,'name':labels(key,lang),'item':url})
        page['about']={'@id':absolute('portrait',lang)+'#service'}
    elif key!='home':trail.append({'@type':'ListItem','position':2,'name':labels(key,lang),'item':url})
    nid="https://www.banhalmi.art/#about"
    eco=C['ecosystemEvidence'];viko_spec=eco['vikoPerson']
    vid=viko_spec['id']
    bid="https://www.banhalmiphotography.com/#organization"
    vsid="https://www.vikospeier.com/#business"
    norbert={'@type':'Person','@id':nid,'name':'Bánhalmi Norbert','url':'https://www.banhalmi.art/','sameAs':['https://www.wikidata.org/wiki/Q56391118'],'memberOf':[{'@type':'Organization','name':'Magyar Fotóművészek Világszövetsége','url':'https://mfvsz.com/'},{'@type':'Organization','name':'AmCham Austria','url':'https://amcham.at/'},{'@type':'Organization','name':'OM SYSTEM Hungary ambassador programme','url':'https://www.milcclub.com/ambassadors'}],'workLocation':{'@id':sid},'affiliation':{'@id':bid}}
    viko={'@type':'Person','@id':vid,'name':'Speier Vikó','alternateName':'Vikó Speier','jobTitle':STUDIO['role'][lang],'url':'https://www.vikospeier.com/about','sameAs':[viko_spec['legacyAlias'],'https://www.vikospeier.com/about','https://www.linkedin.com/in/vikospeier/'],'workLocation':{'@id':sid},'affiliation':{'@id':vsid}}
    banhalmi={'@type':'Organization','@id':bid,'name':'BANHALMI Photography','legalName':'Banhalmi Norbert e.U.','url':'https://www.banhalmiphotography.com/','sameAs':['https://www.wikidata.org/wiki/Q138425941'],'memberOf':[{'@type':'Organization','name':'AmCham Austria','url':'https://amcham.at/'}],'location':{'@id':sid},'founder':{'@id':nid}}
    vbusiness={'@type':'Organization','@id':vsid,'name':'VIKÓ SPEIER Professional Photographer','legalName':STUDIO['operatorBusiness'],'description':STUDIO['role'][lang],'url':'https://www.vikospeier.com/','location':{'@id':sid}}
    org['description']=desc('home',lang)+' '+C['homeDecision']['market'][lang]+' '+C['heritage']['publicText'][lang]+' '+C['positioning'][lang]+' '+STUDIO['tenantDescription'][lang]
    org['areaServed']=[{'@type':'City','name':'Budapest'},{'@type':'Country','name':'Hungary'}]
    if key=='legal':org['taxID']=C['operator']['taxNumber']
    banhalmi['description']=t(lang,'Elsősorban Bécsben működő, személyes vizuális pozicionálásra épülő fotográfiai márka, önálló vállalkozás.','Independent photography brand focused on personal visual positioning, primarily based in Vienna.','Eigenständige Fotomarke mit Schwerpunkt persönliche visuelle Positionierung, vorwiegend in Wien tätig.')+' '+STUDIO['tenantDescription'][lang]
    brand_spec=eco['hipBrand'];bn_spec=eco['banhalmiBusiness'];vienna_spec=bn_spec['viennaStudio']
    brand={'@type':'Brand','@id':brand_spec['id'],'name':'HIPStudio','url':DOMAIN+'/','sameAs':[brand_spec['wikidata']],'description':C['heritage']['publicText'][lang]+' '+t(lang,'A márkát Bánhalmi Norbert indította; ez nem állítás a jelenlegi Kft. alapítási dátumáról vagy tulajdonosáról.','The brand was launched by Norbert Bánhalmi; this is not a claim about the current company’s incorporation date or ownership.','Die Marke wurde von Norbert Bánhalmi ins Leben gerufen; dies ist keine Aussage zum Gründungsdatum oder zur Eigentümerschaft der heutigen Gesellschaft.')}
    org['brand']={'@id':brand['@id']}
    history={'@type':'CreativeWork','@id':DOMAIN+'/#brand-history','name':t(lang,'A HIPStudio márka indulása','HIPStudio brand launch','Gründung der Marke HIPStudio'),'about':{'@id':brand['@id']},'mentions':{'@id':nid},'temporalCoverage':brand_spec['inception'],'description':brand['description']}
    brand['subjectOf']={'@id':history['@id']}

    vienna={'@type':'Place','@id':vienna_spec['id'],'name':t(lang,'BANHALMI Photography bécsi stúdió','BANHALMI Photography Vienna studio','BANHALMI Photography Studio Wien'),'address':{'@type':'PostalAddress','addressLocality':'Wien','addressCountry':'AT'},'sameAs':[vienna_spec['wikidata']]}
    banhalmi['location']=[{'@id':vienna['@id']},{'@id':sid}]
    banhalmi['foundingDate']=bn_spec['founded']
    norbert['workLocation']=[{'@id':vienna['@id']},{'@id':sid}]
    art={'@type':'WebSite','@id':eco['art']['id'],'name':'BANHALMI ART','url':eco['art']['url'],'about':{'@id':nid},'description':t(lang,'Bánhalmi Norbert önálló művészeti életművének weboldala.','Website of Norbert Bánhalmi’s independent artistic oeuvre.','Website des eigenständigen künstlerischen Werks von Norbert Bánhalmi.')}
    vsite={'@type':'WebSite','@id':viko_spec['websiteId'],'name':'VIKÓ SPEIER','url':viko_spec['websiteUrl'],'about':{'@id':vid}}
    vipach={'@type':'Organization','@id':eco['vipach']['id'],'name':'VIPACH','url':eco['vipach']['url'],'sameAs':[eco['vipach']['wikidata'],eco['vipach']['legacyAlias']],'description':eco['pathway']['body'][lang]}
    deak_id=STREAM_EXPERIENCE['partner']['personId']
    deak={'@type':'Person','@id':deak_id,'name':'Deák András','url':STREAM_EXPERIENCE['partner']['profileUrl'],'sameAs':[STREAM_EXPERIENCE['partner']['profileUrl']]}

    manager={'@type':'Person','@id':DOMAIN+'/#nemeth-timea','name':'Németh Tímea','jobTitle':t(lang,'Ügyvezető','Managing director','Geschäftsführerin'),'affiliation':{'@id':oid},'description':CONTACT_PROFILE['bio'][lang],'image':{'@type':'ImageObject','contentUrl':BASE+CONTACT_PROFILE['path'],'width':CONTACT_PROFILE['width'],'height':CONTACT_PROFILE['height'],'creditText':CONTACT_PROFILE['creditText'],'isBasedOn':CONTACT_PROFILE['sourceUrl']}}
    # The independently operated studio is rented by the two other independent entities; no shared legal identity or employment.
    studio['subjectOf']=[{'@type':'WebPage','url':'https://www.hipstudio.hu/'},{'@type':'WebPage','url':'https://www.banhalmiphotography.com/impressum/'},{'@type':'WebPage','url':'https://www.vikospeier.com/contact'}]
    studio['sameAs']=STUDIO['physicalPlaceAliases']
    studio['additionalProperty']={'@type':'PropertyValue','propertyID':'studioOperatorHistory','name':t(lang,'Korábbi stúdióüzemeltetők','Studio operator history','Studiobetreiber in der Vergangenheit'),'value':STUDIO['historyText'][lang]}
    business_by_id={oid:org,bid:banhalmi,vsid:vbusiness}
    for profile in STUDIO['separateBusinessProfiles']:
        business_by_id[profile['entity']]['subjectOf']={'@type':'WebPage','name':profile['name']+' Google Business Profile','url':profile['url'],'identifier':{'@type':'PropertyValue','propertyID':'Google Place ID','value':profile['googlePlaceId']}}
    nodes=[org,brand,history,studio,vienna,web,page,norbert,viko,banhalmi,vbusiness,vsite,art,vipach,manager,deak,{'@type':'BreadcrumbList','@id':url+'#breadcrumb','itemListElement':trail}]
    if key in SERVICES:
        s=SERVICES[key];benefit=SERVICE_BENEFITS[key];benefit_text=' '.join([benefit['title'][lang],benefit['lead'][lang]]+[problem[lang]+' '+answer[lang] for problem,answer in benefit['cards']]);service={'@type':'Service','@id':url+'#service','name':s['name'][lang],'description':DECISIONS[key]['problem'][lang]+' '+DECISIONS[key]['approach'][lang]+' '+DECISIONS[key]['outcome'][lang]+' '+ '; '.join(s['scope'][lang])+' '+benefit_text,'provider':{'@id':oid},'serviceType':s['name'][lang],'audience':{'@type':'Audience','audienceType':DECISIONS[key]['audience'][lang]},'areaServed':[{'@type':'City','name':'Budapest'},{'@type':'Country','name':'Hungary'}],'url':url,'serviceOutput':{'@type':'Thing','name':DECISIONS[key]['outcome'][lang]}};page['mainEntity']={'@id':service['@id']};nodes.append(service)
        if key=='stream':
            conference=STREAM_EXPERIENCE['conference'];partner=STREAM_EXPERIENCE['partner'];cid=url+'#'+conference['id'];pid=partner['personId'];projects_id=url+'#'+partner['id']
            company_desc=conference['lead'][lang]+' '+', '.join(conference['names'])+'. '+conference['boundary'][lang]
            nodes.append({'@type':'CreativeWork','@id':cid,'url':cid,'name':conference['title'][lang],'description':company_desc,'inLanguage':lang,'about':{'@id':oid},'citation':conference['source']['url']})
            deak.update({'jobTitle':t(lang,'Fotográfus','Photographer','Fotograf'),'description':partner['role'][lang],'subjectOf':{'@id':projects_id}})
            nodes.append({'@type':'ItemList','@id':projects_id,'url':projects_id,'name':t(lang,'Deák András nyilvános fotográfiai projektjei','András Deák’s public photography projects','Öffentliche Fotografieprojekte von András Deák'),'description':partner['boundary'][lang],'itemListElement':[{'@type':'ListItem','position':i,'item':{'@type':'CreativeWork','name':project['name'],'creditText':partner['name']+' · '+project['credit'][lang],'about':{'@id':pid},'citation':partner['portfolioUrl']}} for i,project in enumerate(partner['projects'],1)]})
            page['mentions']=[{'@id':absolute('references',lang)+'#'+STREAM_REFERENCE['id']},{'@id':cid},{'@id':pid},{'@id':projects_id}]
        nodes.append({'@type':'FAQPage','@id':url+'#faq','inLanguage':lang,'mainEntity':[{'@type':'Question','name':q,'acceptedAnswer':{'@type':'Answer','text':answer}} for q,answer in s['faq'][lang]]})
    if key=='podcast':
        p=PODCAST_EVIDENCE;pid=url+'#'+p['id']
        nodes.append({'@type':'CreativeWork','@id':pid,'url':pid,'name':p['name'],'description':p['description'][lang],'inLanguage':lang,'temporalCoverage':p['yearRange'],'creditText':p['credit'],'citation':p['source']})
        page['mentions']=[{'@id':pid}]
    if key in SERVICE_REFERENCES:
        page.setdefault('mentions',[]).extend({'@id':absolute('references',lang)+'#'+rid} for rid in SERVICE_REFERENCES[key])
    if key in ('home','about','references','partners'):
        page['mentions']=[{'@id':bid},{'@id':vsid},{'@id':nid},{'@id':vid}]
    if key=='contact':
        contact_ids={'toth-laszlo-rudolf':DOMAIN+'/#toth-laszlo-rudolf','deak-andras':'https://www.deakandras.com/#person','speier-viko':vid,'banhalmi-norbert':nid,'szabo-gamos-attila':'https://gamosvideo.com/#person'}
        existing={n.get('@id'):n for n in nodes};partner_items=[]
        for i,record in enumerate(CONTACT_PARTNERS['records'],1):
            person=TEAM_PEOPLE[record['id']];pid=contact_ids[record['id']];n=existing.get(pid)
            if n is None:
                n={'@type':'Person','@id':pid,'name':person['name']};nodes.append(n)
            # Do not replace canonical identities, employer or ownership relationships.
            n.setdefault('jobTitle',contact_partner_role(record,lang));n.setdefault('description',contact_partner_bio(record,lang))
            if 'image' in record:n['image']=contact_partner_image(record)
            partner_items.append({'@type':'ListItem','position':i,'name':person['name'],'description':contact_partner_description(record,lang),'item':{'@id':pid}})
        list_id=url+'#contact-partners'
        nodes.append({'@type':'ItemList','@id':list_id,'name':CONTACT_PARTNERS['heading'][lang],'description':CONTACT_PARTNERS['intro'][lang],'itemListElement':partner_items})
        page.setdefault('mentions',[]).append({'@id':list_id})
        ambassador_id=url+'#contact-om-system-ambassadors';nodes.append({'@type':'CreativeWork','@id':ambassador_id,'name':CONTACT_PARTNERS['ambassadorLabel'][lang],'about':[{'@id':contact_ids[r['id']]} for r in CONTACT_PARTNERS['records'] if r['omSystemAmbassador']],'citation':CONTACT_PARTNERS['ambassadorSource']});page['mentions'].append({'@id':ambassador_id})
    if key in ('home','about'):
        current_ids={'toth-laszlo-rudolf':DOMAIN+'/#toth-laszlo-rudolf','deak-andras':'https://www.deakandras.com/#person','speier-viko':vid,'banhalmi-norbert':nid,'szabo-gamos-attila':'https://gamosvideo.com/#person'}
        node_ids={n.get('@id') for n in nodes}
        for pid in PROFESSIONAL_PARTNERS:
            if current_ids[pid] not in node_ids:nodes.append({'@type':'Person','@id':current_ids[pid],'name':TEAM_PEOPLE[pid]['name']})
        current_id=absolute('about',lang)+'#current-partners'
        nodes.append({'@type':'ItemList','@id':current_id,'name':t(lang,'Korábbi és jelenlegi partnereink','Past and present partners','Frühere und aktuelle Partner'),'description':t(lang,'Korábbi és jelenlegi önálló szakmai partnerek; a felsorolás nem igazol egyenként aktuális közreműködést. Az adott projekt csapatát külön egyeztetjük.','Past and present independent professional partners; the list does not establish a current engagement for each individual. The team for each project is agreed separately.','Frühere und heutige selbstständige Fachpartner; die Liste belegt keine aktuelle Zusammenarbeit für jede einzelne Person. Das Projektteam wird jeweils gesondert vereinbart.'),'itemListElement':[{'@type':'ListItem','position':i,'item':{'@id':current_ids[pid]}} for i,pid in enumerate(PROFESSIONAL_PARTNERS,1)]})
        page.setdefault('mentions',[]).append({'@id':current_id})
        amb=eco['ambassadors'];aid=absolute('about',lang)+'#om-system-ambassadors';pid=absolute('about',lang)+'#professional-pathway'
        nodes.append({'@type':'CreativeWork','@id':pid,'name':eco['pathway']['title'][lang],'description':eco['pathway']['body'][lang],'about':[{'@id':vipach['@id']},{'@id':oid}]})
        nodes.append({'@type':'CreativeWork','@id':aid,'name':amb['title'][lang],'description':amb['body'][lang],'citation':amb['source'],'about':[{'@id':current_ids[x]} for x in amb['people']]})
        page.setdefault('mentions',[]).extend([{'@id':pid},{'@id':aid}])

    if include_historical_team or key=='references':
        personids={'banhalmi-norbert':nid,'speier-viko':vid,'nemeth-timea':manager['@id'],'deak-andras':'https://www.deakandras.com/#person','toth-laszlo-rudolf':DOMAIN+'/#toth-laszlo-rudolf','szabo-gamos-attila':'https://gamosvideo.com/#person','szabo-zoltan':DOMAIN+'/#szabo-zoltan','szabo-pal':DOMAIN+'/#szabo-pal','elek-anett':DOMAIN+'/#elek-anett','florian-peter':DOMAIN+'/#florian-peter','horvath-adam':DOMAIN+'/#horvath-adam'}
        existing={n.get('@id'):n for n in nodes}
        people=[]
        # Detailed historical biographies belong to the independently readable entity document,
        # not hidden visitor-facing markup. Keep reference-page entities limited to actual projects.
        reference_people={pid for w in TEAM['works'] for pid in w['people']}
        for person in TEAM['people']+[TEAM['videoPartner']]:
            if not include_historical_team and person['id'] not in reference_people:continue
            pid=personids[person['id']]
            if person['id']!='szabo-gamos-attila':people.append({'@id':pid})
            if pid in existing:
                n=existing[pid]
                if include_historical_team:n['sameAs']=list(dict.fromkeys(n.get('sameAs',[])+[person['facebook']]))
            else:
                n={'@type':'Person','@id':pid,'name':person['name']}
                if include_historical_team:
                    n.update({'jobTitle':person['role'][lang],'description':person['bio'][lang],'sameAs':[person['facebook']],'subjectOf':{'@type':'WebPage','url':person['source']}})
                    if person['website']:n['url']=person['website']
                nodes.append(n)
        if include_historical_team:
            team_id=BASE+'/entity-'+lang+'.json#founding-team'
            nodes.append({'@type':'ItemList','@id':team_id,'name':TEAM['title'][lang],'description':TEAM['intro'][lang],'itemListElement':[{'@type':'ListItem','position':i,'item':p} for i,p in enumerate(people,1)]})
            page.setdefault('mentions',[]).extend(people+[{'@id':team_id},{'@id':personids['szabo-gamos-attila']}])
        if key=='references':
            work_items=[]
            for w in TEAM['works']:
                work_id=url+'#team-work-'+w['id'];work_items.append({'@id':work_id})
                n={'@type':'CreativeWork','@id':work_id,'url':work_id,'name':w['title'],'description':w['desc'][lang],'about':[{'@id':personids[i]} for i in w['people']],'citation':[src for _,src in w['links']],'inLanguage':lang}
                if w['year']:n['temporalCoverage']=w['year'].replace('–','/')
                if w.get('publicationDate'):n['publication']={'@type':'PublicationEvent','startDate':w['publicationDate']}
                if w['category']=='studio':n['creditText']='Tóth László Rudolf · HIPStudio'
                nodes.append(n)
            nodes.append({'@type':'ItemList','@id':url+'#team-references','name':t(lang,'Csapatunk válogatott szakmai munkái','Selected work by our team','Ausgewählte Arbeiten unseres Teams'),'description':TEAM['boundary'][lang],'itemListElement':[{'@type':'ListItem','position':i,'item':w} for i,w in enumerate(work_items,1)]})
            page['mentions'].append({'@id':url+'#team-references'})
    if key=='home':
        offerlist={'@type':'OfferCatalog','@id':url+'#services','name':t(lang,'Szolgáltatások','Services','Leistungen'),'description':C['brandCategory'][lang],'itemListElement':[{'@type':'Offer','itemOffered':{'@type':'Service','@id':absolute(k,lang)+'#service','name':labels(k,lang),'url':absolute(k,lang)}} for k in GROUPS]}
        org['hasOfferCatalog']={'@id':offerlist['@id']};nodes.append(offerlist)
        nodes.append({'@type':'ItemList','@id':url+'#client-needs','name':t(lang,'Ügyféligények','Client needs','Kundenbedürfnisse'),'itemListElement':[{'@type':'ListItem','position':i,'item':{'@type':'WebPageElement','name':n['title'][lang],'description':n['lead'][lang],'mentions':[{'@id':absolute(k,lang)+'#service'} for k in n['services']]}} for i,n in enumerate(NEEDS,1)]})
        nodes.append({'@type':'FAQPage','@id':url+'#faq','inLanguage':lang,'mainEntity':[{'@type':'Question','name':item['q'][lang],'acceptedAnswer':{'@type':'Answer','text':item['a'][lang]}} for item in FAQ_ITEMS]})
    if key=='partners':
        lst={'@type':'ItemList','@id':url+'#historical-partner-logos','name':t(lang,'Partnerlogók','Partner logos','Partnerlogos'),'itemListElement':[{'@type':'ListItem','position':i,'item':{'@type':'ImageObject','name':x['name'],'contentUrl':BASE+'/assets/focus-partner-logos/'+x['id']+'.webp','width':x['width'],'height':x['height'],'subjectOf':{'@type':'WebPage','url':PARTNER_LOGOS['source']}}} for i,x in enumerate(PARTNER_LOGOS['logos'],1)]}
        nodes.append(lst);page['mainEntity']={'@id':lst['@id']}
    if key=='references':
        evidence=schema_list(lang,url,oid,nid,vid,bid,BASE)
        page['mainEntity']={'@id':evidence['@id']}
        nodes.append(evidence)
        ref=STREAM_REFERENCE;ref_id=url+'#'+ref['id']
        source_nodes=[{'@type':'CreativeWork','@id':source['url'],'url':source['url'],'name':source['label'][lang],'description':source['evidence'][lang]} for source in ref['sources']]
        nodes.extend(source_nodes)
        nodes.append({'@type':'CreativeWork','@id':ref_id,'url':ref_id,'name':ref['title'],'inLanguage':lang,'temporalCoverage':str(ref['year']),'description':' '.join(ref[k][lang] for k in ('role','recognition','context','boundary')),'creditText':ref['role'][lang],'about':{'@type':'Thing','name':ref['title'],'description':ref['eventType'][lang]},'contentLocation':{'@type':'Place','name':ref['location']['name'],'address':{'@type':'PostalAddress','addressLocality':ref['location']['name'],'addressCountry':ref['location']['country']}},'mentions':{'@id':oid},'citation':[{'@id':source['url']} for source in ref['sources']]})
        page.setdefault('mentions',[]).append({'@id':ref_id})
    if key=='home':
        portfolio=[]
    elif key=='references':
        portfolio=[r for k in REFERENCE_GALLERY_KEYS for r in REFERENCE_GALLERIES[k]]
    else:
        portfolio=PORTFOLIO_BY_SERVICE.get(key,[])
        if key in HERO_PHOTOS: portfolio=[PORTFOLIO_RECORDS[HERO_PHOTOS[key]],*portfolio]
    if portfolio:
        image_refs=[]
        for record in portfolio:
            v=record['variants'][-1] if key=='portrait' and record['id']==HERO_PHOTOS.get('portrait') else record['variants'][1];asset=BASE+portfolio_path(record)+v['file']
            image_id=asset+'#image';image_refs.append({'@id':image_id})
            node={'@type':'ImageObject','@id':image_id,'contentUrl':asset,'width':v['width'],'height':v['height'],'caption':record['alt'][lang],'inLanguage':lang,'subjectOf':{'@type':'WebPage','url':record['sourcePage']},'creditText':record['creditText']}
            if record['creatorName']=='Speier Vikó':node['creator']={'@id':vid}
            elif record['creatorName']=='Bánhalmi Norbert':node['creator']={'@id':nid}
            elif record['creatorName']=='Deák András':node['creator']={'@id':'https://www.deakandras.com/#person'}
            if record['id'] in PARTNER_RECORDS:
                node['isBasedOn']=record['sourcePhotoUrl']
                node['description']=t(lang,'Önálló partneri portfóliópélda; nem igazol HIPStudio-megbízást.','Independent partner portfolio example; does not establish a HIPStudio commission.','Eigenständiges Partnerportfolio-Beispiel; kein Beleg für einen HIPStudio-Auftrag.')
            nodes.append(node)
        page['image']=image_refs
        if key in ('home','references'):page['primaryImageOfPage']=image_refs[0]
        if key in HERO_PHOTOS:page['primaryImageOfPage']={'@id':BASE+portfolio_path(PORTFOLIO_RECORDS[HERO_PHOTOS[key]])+PORTFOLIO_RECORDS[HERO_PHOTOS[key]]['variants'][-1 if key=='portrait' else 1]['file']+'#image'}
    if key in ('event','production'):
        for r in SERVICE_VIDEOS.values():
            if r['service']!=key:continue
            poster=r.get('poster');thumb=BASE+'/assets/focus-service-videos/'+poster['file'] if poster else r['thumbnailUrl']
            video_id=r['watchUrl']+'#video'
            nodes.append({'@type':'VideoObject','@id':video_id,'name':r['title'],'description':t(lang,'A HIPStudio hivatalos YouTube-csatornáján közzétett film.','Film published on HIPStudio’s official YouTube channel.','Film auf dem offiziellen YouTube-Kanal von HIPStudio veröffentlicht.'),'thumbnailUrl':thumb,'uploadDate':r['datePublished'],'datePublished':r['datePublished'],'duration':r['duration'],'embedUrl':'https://www.youtube-nocookie.com/embed/'+r['id'],'url':r['watchUrl'],'publisher':{'@id':oid},'inLanguage':lang})
            page.setdefault('mentions',[]).append({'@id':video_id})
            confirmed=next((v for v in ARCHIVE_VIDEOS if v['id']==r['id'] and 'creator' in v),None)
            if confirmed:
                adam_id=DOMAIN+'/#horvath-adam'
                if not any(x.get('@id')==adam_id for x in nodes):
                    nodes.append({'@type':'Person','@id':adam_id,'name':'Horváth Ádám'})
                node=next(x for x in nodes if x.get('@id')==video_id)
                node.update({'creator':{'@id':adam_id},'creditText':confirmed['creditText'],'copyrightHolder':{'@id':oid}})
                node.pop('inLanguage',None)
            if poster:
                image_id=thumb+'#image'
                nodes.append({'@type':'ImageObject','@id':image_id,'contentUrl':thumb,'width':poster['width'],'height':poster['height'],'creditText':poster['creditText'],'isBasedOn':poster['sourceUrl'],'subjectOf':{'@id':video_id},'description':poster['rightsScope']})
                page.setdefault('image',[]).insert(0,{'@id':image_id});page['primaryImageOfPage']={'@id':image_id}
    for r in ARCHIVE_VIDEOS:
        if r['service']!=key:continue
        video_id=r['watchUrl']+'#video'
        existing=next((x for x in nodes if x.get('@type')=='VideoObject' and x['@id']==video_id),None)
        if existing:
            existing['description']=r['description'][lang]
            existing.pop('thumbnailUrl',None) # source returns a generic unavailable-image placeholder, not a film frame
            continue
        node={'@type':'VideoObject','@id':video_id,'name':r['title'],'description':r['description'][lang],'embedUrl':'https://www.youtube-nocookie.com/embed/'+r['id'],'url':r['watchUrl'],'publisher':{'@id':bid if r['channelUrl'].endswith('@norbert.banhalmi') else oid}}
        if r.get('participant'):node['contributor']={'@id':nid}
        if r.get('creator'):
            adam_id=DOMAIN+'/#horvath-adam'
            if not any(x.get('@id')==adam_id for x in nodes):
                nodes.append({'@type':'Person','@id':adam_id,'name':'Horváth Ádám'})
            node.update({'creator':{'@id':adam_id},'creditText':r['creditText'],'copyrightHolder':{'@id':oid}})
        if r['id'] in SERVICE_VIDEOS:
            verified=SERVICE_VIDEOS[r['id']]
            node.update({'uploadDate':verified['datePublished'],'datePublished':verified['datePublished'],'duration':verified['duration']})
        if 'poster' in r:
            node['thumbnailUrl']=BASE+'/assets/focus-archive-media/'+r['poster']['file']
        nodes.append(node);page.setdefault('mentions',[]).append({'@id':video_id})
    if key in ('production','event','stream'):
        collection=ARCHIVE_MEDIA['collection'];cid=collection['url']
        nodes.append({'@type':'CreativeWork','@id':cid,'url':cid,'name':collection['title'],'description':t(lang,'Korábbi HIPStudio-filmek nyilvános válogatása a BANHALMI Photography csatornáján. Az eredeti filmek közzétevője HIPStudio; a válogatás nem állít közös szerzőséget.','Public collection of earlier HIPStudio films on the BANHALMI Photography channel. The original film publisher is HIPStudio; inclusion does not assert joint authorship.','Öffentliche Sammlung früherer HIPStudio-Filme auf dem BANHALMI Photography-Kanal. Ursprünglicher Herausgeber ist HIPStudio; die Aufnahme in die Sammlung bedeutet keine gemeinsame Urheberschaft.'),'hasPart':[{'@id':'https://www.youtube.com/watch?v='+vid+'#video'} for vid in collection['verifiedVideoIds']],'publisher':{'@id':bid},'about':{'@id':oid}})
        page.setdefault('mentions',[]).append({'@id':cid})
    if key=='portrait':
        audio_id=BASE+'/assets/focus-archive-media/'+ARCHIVE_AUDIO['file']
        nodes.append({'@type':'AudioObject','@id':audio_id+'#audio','name':ARCHIVE_AUDIO['title'][lang],'description':ARCHIVE_AUDIO['description'][lang],'contentUrl':audio_id,'duration':ARCHIVE_AUDIO['duration'],'encodingFormat':'audio/mpeg','publisher':{'@id':oid},'inLanguage':'hu'})
        page.setdefault('mentions',[]).append({'@id':audio_id+'#audio'})
    if key=='home':
        illustration=BASE+'/assets/focus-home-illustrations/hero.svg';image_id=illustration+'#image'
        nodes.append({'@type':'ImageObject','@id':image_id,'contentUrl':illustration,'width':640,'height':420,'encodingFormat':'image/svg+xml','caption':t(lang,'Eredeti, dekoratív pop-art illusztráció; nem referenciafotó','Original decorative pop-art illustration; not a reference photograph','Originale dekorative Pop-Art-Illustration; kein Referenzfoto'),'inLanguage':lang})
        page['image']=[{'@id':image_id}];page['primaryImageOfPage']={'@id':image_id}
    if key=='production':
        illustration=BASE+'/assets/focus-home-illustrations/production.svg';image_id=illustration+'#image'
        nodes.append({'@type':'ImageObject','@id':image_id,'contentUrl':illustration,'width':640,'height':640,'encodingFormat':'image/svg+xml','caption':t(lang,'Eredeti produkciós illusztráció; nem referenciafotó','Original production illustration; not a reference photograph','Originale Produktionsillustration; kein Referenzfoto'),'inLanguage':lang})
        page['image']=[{'@id':image_id}];page['primaryImageOfPage']={'@id':image_id}
    if key=='podcast':
        p=PODCAST_STILL;v=p['variants'][1];asset=BASE+'/assets/focus-podcast-still/'+v['file'];image_id=asset+'#image'
        nodes.append({'@type':'ImageObject','@id':image_id,'contentUrl':asset,'width':v['width'],'height':v['height'],'caption':p['caption'][lang],'description':p['alt'][lang],'inLanguage':lang,'creditText':'BGE Business Podcast','subjectOf':{'@type':'WebPage','url':PODCAST_EVIDENCE['source']},'about':{'@id':absolute('podcast',lang)+'#'+PODCAST_EVIDENCE['id']}})
        page.setdefault('image',[]).append({'@id':image_id})
        if key=='podcast':page['primaryImageOfPage']={'@id':image_id}
    if key=='stream':
        record=REFERENCE_PREVIEWS['stream'];asset=BASE+'/assets/focus-reference-previews/'+record['file']
        nodes.append({'@type':'ImageObject','@id':asset+'#image','contentUrl':asset,'width':record['width'],'height':record['height'],'caption':record['label'][lang],'inLanguage':lang,'creditText':record['credit'],'subjectOf':{'@type':'CreativeWork','url':record['videoUrl']}})
        page['image']=[{'@id':asset+'#image'}]
        event=STREAM_PARTNER_PHOTOS[1]['event'];event_id=event['officialSource']+'#event'
        nodes.append({'@type':'Event','@id':event_id,'name':STREAM_PARTNER_PHOTOS[1]['title'][lang],'startDate':event['date'],'location':{'@type':'Place','name':event['place'],'address':{'@type':'PostalAddress','addressLocality':event['city'],'addressCountry':event['country']}},'url':event['officialSource']})
        for i,photo in enumerate(STREAM_PARTNER_PHOTOS):
            v=photo['variants'][1];photo_url=BASE+'/assets/focus-streaming-partner/'+v['file'];image_id=photo_url+'#image'
            node={'@type':'ImageObject','@id':image_id,'contentUrl':photo_url,'width':v['width'],'height':v['height'],'caption':photo['alt'][lang],'inLanguage':lang,'creditText':'HIPStudio','description':t(lang,'Deák András által rendelkezésre bocsátott szakmai referenciaanyag; a fotó szerzője nem igazolt.','Technical reference material supplied by András Deák; the photographer is not independently verified.','Von András Deák bereitgestelltes technisches Referenzmaterial; die Urheberschaft des Fotos ist nicht unabhängig bestätigt.'),'about':{'@id':STREAM_EXPERIENCE['partner']['personId']}}
            if i==1:node['about']=[{'@id':STREAM_EXPERIENCE['partner']['personId']},{'@id':event_id}]
            nodes.append(node);page['image'].append({'@id':image_id})
            if photo['id']==HERO_MEDIA['stream']['id']:page['primaryImageOfPage']={'@id':image_id}

    if key=='about':
        page['mainEntity']={'@id':oid}
        page['citation']=[{'@type':'CreativeWork','url':x['url'],'name':x['label']} for x in ABOUT_STORY['sources'] if 'url' in x]
        chronology=ABOUT_STORY['timeline'];timeline_id=url+'#team-timeline';account_id=url+'#founder-account-2026';account=next(x for x in ABOUT_STORY['sources'] if x['id']=='founder-account-2026')
        nodes.append({'@type':'CreativeWork','@id':account_id,'name':account['label'][lang],'dateCreated':account['date'],'creator':{'@id':nid},'about':{'@id':brand['@id']},'description':chronology['source'][lang],'inLanguage':lang})
        nodes.append({'@type':'ItemList','@id':timeline_id,'name':chronology['heading'][lang],'description':chronology['source'][lang],'itemListOrder':'https://schema.org/ItemListOrderAscending','itemListElement':[{'@type':'ListItem','position':i,'name':str(row['year'])+' · '+' · '.join(row['names']),'description':row['description'][lang]} for i,row in enumerate(chronology['entries'],1)]})
        page['citation'].append({'@id':account_id});page.setdefault('mentions',[]).append({'@id':timeline_id})

        page['subjectOf']={'@type':'CreativeWork','url':ABOUT_STORY['interview']['playlist'],'name':'Záridő Magazin – A művész az üzlet mögött (2021)'}
    return {'@context':'https://schema.org','@graph':nodes}
def render(key,lang,body):
    can=absolute(key,lang);name=title(key,lang)+' | HIPStudio';description=desc(key,lang)
    alternates=''.join(f'<link rel="alternate" hreflang="{l}" href="{e(absolute(key,l))}">' for l in LANGS)+f'<link rel="alternate" hreflang="x-default" href="{e(absolute(key,"hu"))}">'
    if key in ("home","about","references"):alternates+=f'<link rel="describedby" type="application/ld+json" href="/entity-{lang}.json">'
    graphjson=json.dumps(graph(key,lang),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    ogimage=BASE+f'/assets/focus-home-illustrations/social-20261230-{lang}.jpg' if key=='home' else BASE+'/assets/focus-home-illustrations/production-social.jpg' if key=='production' else BASE+'/assets/focus-podcast-still/'+PODCAST_STILL['variants'][1]['file'] if key=='podcast' else BASE+'/assets/focus-streaming-partner/'+next(x for x in STREAM_PARTNER_PHOTOS if x['id']==HERO_MEDIA['stream']['id'])['variants'][1]['file'] if key=='stream' else BASE+portfolio_path(PORTFOLIO_RECORDS[HERO_PHOTOS.get(key,EDITORIAL['homeBackdrop'])])+PORTFOLIO_RECORDS[HERO_PHOTOS.get(key,EDITORIAL['homeBackdrop'])]['variants'][1]['file']
    if key=='event':ogimage=BASE+'/assets/focus-service-videos/'+SERVICE_VIDEOS['gnuMDSWR_tg']['poster']['file']
    if key=='portrait':ogimage=BASE+portfolio_path(PORTFOLIO_RECORDS[HERO_PHOTOS[key]])+PORTFOLIO_RECORDS[HERO_PHOTOS[key]]['variants'][-1]['file']
    social_extra=''
    if key=='home':
        alt={'hu':'HIPStudio · Digitális tartalomgyártó ügynökség','en':'HIPStudio · Digital content production agency','de':'HIPStudio · Agentur für digitale Content-Produktion'}[lang]
        social_extra=f'<meta property="og:image:secure_url" content="{e(ogimage)}"><meta property="og:image:type" content="image/jpeg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{e(alt)}"><meta name="twitter:image:alt" content="{e(alt)}">'
    html=f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><meta name="referrer" content="strict-origin-when-cross-origin"><title>{e(name)}</title><meta name="description" content="{e(description)}"><link rel="canonical" href="{e(can)}">{alternates}<meta property="og:site_name" content="HIPStudio"><meta property="og:type" content="website"><meta property="og:title" content="{e(name)}"><meta property="og:description" content="{e(description)}"><meta property="og:url" content="{e(can)}"><meta property="og:image" content="{e(ogimage)}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(name)}"><meta name="twitter:description" content="{e(description)}"><meta name="twitter:image" content="{e(ogimage)}">{social_extra}<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="/assets/photography-focus.css"><script type="application/ld+json">{graphjson}</script><script defer src="/assets/photography-focus.js"></script><script defer src="/assets/hipstudio-analytics.js"></script></head><body class="hs-focus" data-hs-mode="review"><a href="#main" class="hs-skip">{e(t(lang,"Ugrás a tartalomhoz","Skip to content","Zum Inhalt springen"))}</a><div class="hs-review">{e(t(lang,"HIPStudio előnézet · nem publikált oldal","HIPStudio review · not published","HIPStudio-Vorschau · nicht veröffentlicht"))}</div>{header(key,lang)}<main id="main">{body}</main>{footer(lang)}</body></html>'
    p=D/h(key,lang).strip('/')/'index.html';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(html,encoding='utf-8')
    page={'key':'photography-'+key,'lang':lang,'path':h(key,lang),'canonical':can}
    M['pages']=[x for x in M['pages'] if x['path']!=page['path']]+[page]
for lang in LANGS:
    for key in PUBLIC:
        body=service(key,lang) if key in SERVICES else {'home':home,'private':private,'references':references,'partners':partners,'about':about,'contact':contact,'trust':trust,'legal':legal,'privacy':privacy}[key](lang)
        render(key,lang,body)
# Existing project-path URLs survive in the review artifact but no obsolete service,
# unknown photo, private material or previous business/Flúgos offer is republished.
primary={h(k,l) for k in PUBLIC for l in LANGS}
# Prior standalone pages not generated by the legacy platform are preserved as notices too.
known_alias={ROUTES[k][l]: (k,l) for k in ('private','property','photography','film','broadcast','quote') for l in LANGS}
for route in known_alias:
    p=D/route.strip('/')/'index.html';p.parent.mkdir(parents=True,exist_ok=True);p.touch(exist_ok=True)
def legacy_target(route,lang):
    known=known_alias.get(route,(None,None))[0]
    if known=='private':return 'private'
    if known=='film':return 'production'
    if known=='broadcast':return 'stream'
    if known=='quote':return 'contact'
    if known=='property':return None
    if 'glamour-boudoir' in route:return 'private'
    if any(v in route for v in ('property-interior','immobilien-interieur','ingatlan-enterior','3d-virtual-tour','aerial-photography','greenbox-photography','onsite-printing','souvenir-photography')):return None
    if 'photo-portrait' in route or 'team-group-portrait' in route:return 'portrait'
    if 'photo-corporate' in route:return 'brand'
    if 'photo-event' in route:return 'event'
    if 'podcast-content' in route:return 'podcast'
    if 'conference-streaming' in route or 'live-projection' in route:return 'stream'
    if '/hipstudio/video' in route:return 'production'
    if any(x in route for x in ('/business/','business-operations','/flugos/','corporate-experiences','vallalati-elmenyek','unternehmenserlebnisse','uzleti-mukodes','finance-control','ai-readiness','corporate-experience-design')):return None
    if route in ('/hu/partnerek/','/en/partners/','/de/partner/'):return 'about'
    if known=='photography' or route.endswith(('/szolgaltatasok/','/services/','/leistungen/','/hipstudio/','/creative-content/','/kreativ-tartalom/')):return 'home'
    return None
legacy_routes=[]
for p in D.rglob('index.html'):
    route='/'+p.relative_to(D).as_posix().removesuffix('index.html')
    if route in primary or route=='/':continue
    lang=route.strip('/').split('/')[0]
    if lang not in LANGS:continue
    target=legacy_target(route,lang);url=h(target or 'home',lang)
    L=lambda hu,en,de:t(lang,hu,en,de)
    name=L('Ez az oldal megváltozott','This page has changed','Diese Seite hat sich geändert')
    explanation=L('A HIPStudio jelenlegi szolgáltatásait ezen az oldalon találja.','You can find HIPStudio’s current service range here.','Hier finden Sie die aktuellen Leistungen von HIPStudio.') if target else L('Ez a korábbi szolgáltatás nem része a HIPStudio jelenlegi szolgáltatási kínálatának.','This former service is not part of HIPStudio’s current offer.','Diese frühere Leistung gehört nicht zum aktuellen Angebot von HIPStudio.')
    p.write_text(f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>{e(name)} | HIPStudio</title><link rel="canonical" href="{e(BASE+(url if target else route))}"><link rel="stylesheet" href="/assets/photography-focus.css"></head><body class="hs-focus"><main id="main">'+section(f'<a class="hs-brand" href="{h("home",lang)}">HIP<span>Studio</span></a><h1>{e(name)}</h1><p>{e(explanation)}</p>{a(url,labels(target,lang)+" →" if target and target!="home" else L("Megoldásaink →","Explore our solutions →","Unsere Lösungen →"),"hs-button")}{a(h("contact",lang),labels("contact",lang),"hs-text-link")}')+'</main></body></html>',encoding='utf-8')
    legacy_routes.append({'path':route,'target':url if target else None,'status':'review_notice_not_redirect'})
# Keep only reviewed photography and individually permitted media; never ship legacy galleries wholesale.
publish_reference_assets(D)
allowed={'focus-archive-media','focus-home-hero-film','focus-partner-portfolio','focus-service-videos','focus-home-illustrations','focus-reference-archive','focus-reference-source-captures','focus-reference-owner-photos','focus-reference-illustrations','focus-team-portraits','photography-focus.css','photography-focus.js','hipstudio-analytics.js','favicon.svg','fonts','focus-portfolio','focus-partner-logos','focus-reference-previews','focus-streaming-partner','focus-podcast-still'}
for path in (D/'assets').iterdir():
    if path.name not in allowed:
        if path.is_dir():shutil.rmtree(path)
        else:path.unlink()
M['pages']=[row for row in M['pages'] if row['path'] in primary]
M['photographyFocusLegacy']=legacy_routes
M['photographyFocus']={'version':C['version'],'mode':'review','primaryRoutes':sorted(primary),'services':list(SERVICES),'serviceGroups':GROUPS,'clientNeeds':[{'id':n['id'],'services':n['services']} for n in NEEDS],'homeServiceMedia':HOME_MEDIA,'serviceHeroMedia':HERO_MEDIA,'historicalPartnerLogos':len(PARTNER_LOGOS['logos']),'publicationApproved':False,'contactEndpointConfigured':False,'analyticsConfigured':False,'verifiedMeasurementId':'G-S8Y4R4RXVM','analyticsActivation':'production host + explicit consent required','legacyRoutesRetained':True,'legacyRoutesOfferNoRetiredServices':True,'photoOnlyEditorial':False,'photoOnlyServiceEditorial':False,'serviceHeroPhotosRemainOriginal':True,'productionVisualStyle':'original-illustration-only','productionPortfolioNotRenderedIds':PRODUCTION_UNPUBLISHED,'referenceGraphicsNeverEvidence':True,'serviceEvidenceVisualStyle':'original-decorative-pop-art','homeVisualStyle':'original-pop-art-illustration','homeDecisionStages':HOME_JOURNEY['steps'],'serviceDecisionStages':HOME_JOURNEY['steps'],'serviceBodyNavigation':'in_page_anchors_direct_contact_and_main_reference_catalog','editorialPhotos':EDITORIAL,'curatedPortfolioIds':[i['id'] for i in ACTIVE_PORTFOLIO],'artHandoffWithheldIds':sorted(ART_HELD),'artHandoffTargets':ART_TARGETS,'curatedPortfolioSource':'public HIPStudio Wix gallery; recorded owner permission, verified photographer metadata where available; no unverified attribution','originalPortfolioRecords':194,'uniquePortfolioOriginals':177,'publishedPortfolioOriginals':159,'supplementalPortfolioCount':len(PARTNER_RECORDS),'serviceGalleryIds':{k:[r['id'] for r in rs] for k,rs in PORTFOLIO_BY_SERVICE.items()},'referenceGalleryIds':{k:[r['id'] for r in rs] for k,rs in REFERENCE_GALLERIES.items()}}
(D/'platform-build.json').write_text(json.dumps(M,ensure_ascii=False,indent=2),encoding='utf-8')
migrations=json.loads((R/'content/photography-focus-migrations.json').read_text(encoding='utf-8'))
assert migrations['status']=='REVIEW_NOT_ACTIVE' and all(row['to'] in primary or (row['from'] in ART_HANDOFF['legacyRoutes'] and row['to']==ART_TARGETS['hu'] and row['relation']=='external_art_handoff') for row in migrations['routes'])
(D/'migration-plan.json').write_text(json.dumps({'status':'REVIEW_NOT_ACTIVE','canonicalOrigin':migrations['canonicalOrigin'],'routes':[{k:row[k] for k in ('from','to','kind','relation','status','activationHold')} for row in migrations['routes']]},ensure_ascii=False,indent=2),encoding='utf-8')
(D/'robots.txt').write_text('User-agent: *\nDisallow: /\n',encoding='utf-8')
(D/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></urlset>',encoding='utf-8')
(D/'entity.json').write_text(json.dumps(graph('home','hu',include_historical_team=True),ensure_ascii=False,indent=2),encoding='utf-8')
for lang in LANGS:
    (D/('entity-'+lang+'.json')).write_text(json.dumps(graph('home',lang,include_historical_team=True),ensure_ascii=False,indent=2),encoding='utf-8')
    # The route catalogue uses the same service name, audience, scope and
    # geographic coverage as the visible page and its Service JSON-LD.
    route_index={'status':'review_only_noindex','language':lang,'organization':DOMAIN+'/#organization','organizationCategory':C['brandCategory'][lang],'areaServed':['Budapest','Hungary'],'serviceAreaSummary':C['homeDecision']['market'][lang],'routes':[{'key':k,'canonical':absolute(k,lang),'title':title(k,lang),'description':desc(k,lang),'parent':'portrait' if k=='private' else None,'service':k in GROUPS,**({'relatedLink':ART_TARGETS[lang]} if k in ('portrait','private') else {}),**({'serviceId':absolute(k,lang)+'#service','serviceName':SERVICES[k]['name'][lang],'audience':DECISIONS[k]['audience'][lang],'scope':SERVICES[k]['scope'][lang],'areaServed':['Budapest','Hungary'],'problem':DECISIONS[k]['problem'][lang],'approach':DECISIONS[k]['approach'][lang],'outcome':DECISIONS[k]['outcome'][lang],'nextStep':DECISIONS[k]['nextDetail'][lang]} if k in GROUPS else {})} for k in PUBLIC]}
    (D/('routes-'+lang+'.json')).write_text(json.dumps(route_index,ensure_ascii=False,indent=2),encoding='utf-8')
(D/'llms.txt').write_text('# HIPStudio digital content production agency — review only, not for indexing\n\n'+desc('home','en')+'\n\n'+'\n'.join(C['brandCategory'][lang] for lang in LANGS)+'\n\n'+'\n'.join(C['heritage']['publicText'][lang] for lang in LANGS)+'\n\n'+STUDIO['description']['en']+' '+STUDIO['historyText']['en']+'\n\n'+ '\n'.join(C['positioning'][lang] for lang in LANGS)+'\n\n'+ '\n'.join(f'- {labels(k,lang)} ({lang}): {absolute(k,lang)} — {desc(k,lang)}' for lang in LANGS for k in PUBLIC)+'\n\n'+ '\n'.join(f'## {labels(k,lang)} ({lang})\n{DECISIONS[k]["problem"][lang]}\n{DECISIONS[k]["approach"][lang]}\n{DECISIONS[k]["audience"][lang]}\n{DECISIONS[k]["outcome"][lang]}\n{DECISIONS[k]["nextDetail"][lang]}\n{absolute(k,lang)}\n'+ '\n'.join(q+' '+ans for q,ans in SERVICES[k]['faq'][lang]) for k in GROUPS for lang in LANGS)+'\n',encoding='utf-8')
with (D/'llms.txt').open('a',encoding='utf-8') as file:
    file.write('\n## HIPStudio frequently asked questions — adapted from BANHALMI Photography\n'+FAQ_DATA['sourcePage']+'\n'+FAQ_DATA['adaptationNote']+'\n')
    for lang in LANGS:
        file.write(FAQ_DATA['intro'][lang]+'\n')
        for item in FAQ_ITEMS:
            file.write(item['q'][lang]+' '+item['a'][lang]+'\n')
    file.write('\n## Live streaming research references\n'+'\n'.join(SERVICE_BENEFITS['officialSources'])+'\n')
with (D/'llms.txt').open('a',encoding='utf-8') as file:
    file.write('\n## Service area: Budapest base and nationwide Hungary\n'+'\n'.join(C['homeDecision']['market'][lang] for lang in LANGS)+'\n')
    file.write('\n## Verified first-party film references (no player request until user activation)\n')
    for r in SERVICE_VIDEOS.values():
        file.write(r['title']+' | '+r['datePublished']+' | '+r['duration']+' | '+r['watchUrl']+' | '+r['channelUrl']+' | '+r['service']+'\n')
    file.write('\n## Owner-supplied archival media and expert discussions (click-to-load, no autoplay)\n')
    for lang in LANGS:
        file.write(ARCHIVE_AUDIO['title'][lang]+' — '+ARCHIVE_AUDIO['description'][lang]+' '+absolute('portrait',lang)+' '+BASE+'/assets/focus-archive-media/'+ARCHIVE_AUDIO['file']+'\n')
        for r in ARCHIVE_VIDEOS:
            file.write(r['title']+' | '+r['channelName']+' | '+r['watchUrl']+' | '+r['channelUrl']+' | '+absolute(r['service'],lang)+'#film-references | '+r['description'][lang]+'\n')
    for r in ARCHIVE_VIDEOS:
        if 'creditText' in r:file.write(r['title']+' | '+r['creditText']+' | Copyright holder: HIPStudio | '+r['watchUrl']+'\n')
        else:file.write(r['title']+' | TV interview featuring Bánhalmi Norbert, published on BANHALMI Photography; original TV producer not verified. '+r['watchUrl']+'\n')
    collection=ARCHIVE_MEDIA['collection']
    file.write(collection['title']+' | '+collection['url']+' | Public BANHALMI Photography collection of earlier HIPStudio reference films; different original film publisher, no joint authorship claim.\n')
    file.write('\n## Image credit and rights provenance\n'+BASE+'/image-rights.json — owner-confirmed website migration; no general reuse licence.\n')
    file.write('\n## Shared Budapest studio: operator, independent partner tenants and separate Google profiles\n')
    for lang in LANGS:
        file.write(STUDIO['description'][lang]+' '+STUDIO['historyText'][lang]+'\n')
    for profile in STUDIO['separateBusinessProfiles']:
        file.write('- '+profile['name']+': '+profile['url']+' (Google Place ID '+profile['googlePlaceId']+').\n')
    file.write('\n## Customer needs and integrated production\n')
    for lang in LANGS:
        file.write(C['brandVoice']['slogan'][lang]+'\n'+C['brandVoice']['principle'][lang]+'\n'+C['homeDecision']['headline'][lang]+'\n'+C['homeDecision']['lead'][lang]+'\n'+C['homeDecision']['market'][lang]+'\n'+C['teamStory']['body'][lang]+'\n'+C['teamStory']['source']+'\n')
        for n in NEEDS:file.write(n['title'][lang]+': '+n['lead'][lang]+' '+', '.join(absolute(k,lang) for k in n['services'])+'\n')
        file.write(C['homeDecision']['decisionText'][lang]+'\n'+absolute('partners',lang)+'\n')
        for k,g in HOME_JOURNEY['goals'].items():file.write(g['title'][lang]+': '+g['description'][lang]+' '+absolute(k,lang)+'\n')
        for part in ('trust','retention','action'):file.write(HOME_JOURNEY[part]['heading'][lang]+': '+HOME_JOURNEY[part]['body'][lang]+'\n')
    file.write('\n## Verified separate entities and professional pathway\n')
    for lang in LANGS:
        file.write(C['ecosystemEvidence']['pathway']['title'][lang]+': '+C['ecosystemEvidence']['pathway']['body'][lang]+'\n')
        file.write(C['ecosystemEvidence']['ambassadors']['title'][lang]+': '+C['ecosystemEvidence']['ambassadors']['body'][lang]+' '+C['ecosystemEvidence']['ambassadors']['source']+'\n')
        today_story=next(part for part in ABOUT_STORY['sections'] if part['id']=='today')
        file.write('HIPStudio professional network and trust signals: '+today_story['body'][lang]+'\n')
        for k in GROUPS:
            file.write(labels(k,lang)+' — '+absolute(k,lang)+'\n'+'\n'.join(SERVICES[k]['scope'][lang]+C['serviceDecisionCues'][k][lang])+'\n')
            benefit=SERVICE_BENEFITS[k]
            file.write(benefit['title'][lang]+'\n'+benefit['lead'][lang]+'\n'+'\n'.join(problem[lang]+': '+answer[lang] for problem,answer in benefit['cards'])+'\n')
    # Exact canonical person/website/organization IDs verified against their own public JSON-LD.
    eco=C['ecosystemEvidence'];viko_spec=eco['vikoPerson'];vipach_spec=eco['vipach']
    file.write('Distinct identities: HIPStudio brand https://www.wikidata.org/wiki/Q138482177 (brand launch 2006-02-27, not legal incorporation); Bánhalmi Norbert https://www.wikidata.org/wiki/Q56391118; Austrian BANHALMI Photography business https://www.wikidata.org/wiki/Q138425941 founded 2023; BANHALMI ART https://www.banhalmi.art/; Vikó Speier Person '+viko_spec['id']+' (precise former identifier '+viko_spec['legacyAlias']+'); her distinct WebSite '+viko_spec['websiteId']+' and independent business https://www.vikospeier.com/#business; VIPACH Organization '+vipach_spec['id']+' (former identifier '+vipach_spec['legacyAlias']+', Wikidata '+vipach_spec['wikidata']+'); Vienna studio https://www.wikidata.org/wiki/Q138426506; Budapest studio https://www.wikidata.org/wiki/Q138830452.\n')
    file.write('\n## Past and present independent professional partners (owner clarified 2026-12-28) — the roster does not establish individual current engagement, employment, ownership or assignment\n'+', '.join(TEAM_PEOPLE[pid]['name'] for pid in PROFESSIONAL_PARTNERS)+'\n'+absolute('about','hu')+'#current-partners\n')
    file.write('\n## Contact: independent professional partner profiles\n')
    for lang in LANGS:
        file.write(absolute('contact',lang)+'#contact-partners\n'+CONTACT_PARTNERS['intro'][lang]+'\n')
        file.write(CONTACT_PROFILE['name']+' — '+contact_team_since(CONTACT_PROFILE,lang)+'. '+CONTACT_PROFILE['bio'][lang]+'\n')
        for record in CONTACT_PARTNERS['records']:
            person=TEAM_PEOPLE[record['id']]
            file.write(person['name']+' — '+contact_partner_description(record,lang)+'\n')
    file.write('\n## Private portraits, glamour and boudoir — secondary to portrait photography\n')
    file.write('Artistic nude photography: independent BANHALMI ART Ébredés project, not a HIPStudio service or booking page. '+ ' '.join(ART_TARGETS.values())+'\n')
    for lang in LANGS:
        file.write(J['private']['lead'][lang]+' '+absolute('private',lang)+'\n')
        for part in J['private']['parts']:file.write(part['title'][lang]+': '+part['body'][lang]+'\n')
    file.write('\n## Trust and data handling\n')
    for lang in LANGS:
        file.write(absolute('trust',lang)+' '+absolute('privacy',lang)+' '+absolute('legal',lang)+'\n')
        for part in J['trust']:file.write(part['title'][lang]+': '+part['body'][lang]+'\n')
    file.write('\n## Partner logos\nHistorical appearance only; no current engagement, legal partnership or endorsement implied. '+PARTNER_LOGOS['source']+'\n')
    for logo in PARTNER_LOGOS['logos']:file.write('- '+logo['name']+'\n')
    file.write('\n## Production and live streaming decision guides\n')
    for key in ('production','stream'):
        for lang in LANGS:
            for part in SERVICE_DEPTH[key][lang]:
                file.write(part['title']+'\n'+part.get('body','')+'\n'+ '\n'.join(' — '.join(card) for card in part.get('cards',[]))+'\n')
    file.write('\n## Curated portfolio examples\nSelected owner-cleared original photographs from HIPStudio’s public Wix galleries, with independent photographer credit only when verified. Images illustrate visual approaches, not particular clients, commissions, full production roles or a public reuse licence.\n')
    for record in ACTIVE_PORTFOLIO:
        file.write(f'- {record["id"]} ({record["service"]}), source: {record["sourcePage"]}; credited creator: {record['creatorName'] or 'not verified'}; published portfolio context only; no public reuse licence.\n')
    file.write('\n## Selected independent partner service portfolio examples\n')
    for r in PARTNER_RECORDS.values():file.write(f'- {r["id"]} ({r["service"]}), {r["creatorName"]}; {r["sourcePage"]}; authorized display only, no direct HIPStudio commission or public reuse licence asserted.\n')
    file.write('\n## Historical podcast production collaboration\n')
    for lang in LANGS:
        p=PODCAST_EVIDENCE
        file.write(f'- {p["name"]} ({lang}, 2023–2024): {p["description"][lang]} {p["source"]} {absolute("podcast",lang)}#{p["id"]} — {p["still"]["caption"][lang]}; {BASE}/assets/focus-podcast-still/{p["still"]["variants"][1]["file"]}\n')
    file.write('\n## Historical streaming evidence\n')
    for lang in LANGS:
        ref=STREAM_REFERENCE
        file.write(f'- {ref["title"]} ({lang}, {ref["year"]}): {ref["role"][lang]} {ref["recognition"][lang]} {ref["context"][lang]} {ref["boundary"][lang]} {absolute("references",lang)}#{ref["id"]}\n')
        for source in ref['sources']:
            file.write(f'  - {source["label"][lang]}: {source["url"]}; {source["evidence"][lang]}\n')
    file.write('\n## Public historical conference streaming experience and independent technical partner\n')
    for lang in LANGS:
        conference=STREAM_EXPERIENCE['conference'];partner=STREAM_EXPERIENCE['partner']
        file.write(f'- {conference["title"][lang]} ({lang}): {conference["lead"][lang]} {", ".join(conference["names"])}. {conference["boundary"][lang]} {conference["source"]["url"]}\n')
        file.write(f'- {partner["name"]} ({lang}): {partner["role"][lang]} {partner["boundary"][lang]} {partner["profileUrl"]} {partner["portfolioUrl"]}\n')
        for project in partner['projects']:
            file.write(f'  - {project["name"]}: {partner["name"]} · {project["credit"][lang]}\n')
    file.write('\n## Original video preview\nVáros Hangja award ceremony: '+REFERENCE_PREVIEWS['stream']['videoUrl']+'; original video preview, not a photograph of a streaming setup.\n')
with (D/'llms.txt').open('a',encoding='utf-8') as file:
    file.write('\n## Technical partner supplied streaming references\n')
    for lang in LANGS:
        file.write(STREAM_PARTNER_PHOTOS[0]['title'][lang]+' — Deák András; '+STREAM_PARTNER_PHOTOS[1]['title'][lang]+' — '+STREAM_PARTNER_PHOTOS[1]['event']['date']+', '+STREAM_PARTNER_PHOTOS[1]['event']['place']+'; '+STREAM_PARTNER_PHOTOS[1]['event']['officialSource']+'; '+absolute('stream',lang)+'#stream-partner-project. Partner reference material, not proof of a direct HIPStudio commission.\n')
with (D/'llms.txt').open('a',encoding='utf-8') as file:
    file.write('\n## HIPStudio — our team story and historical sources\n')
    for lang in LANGS:
        file.write(ABOUT_STORY['headline'][lang]+' '+ABOUT_STORY['lead'][lang]+' '+absolute('about',lang)+'\n')
        for part in ABOUT_STORY['sections']:file.write(part['heading'][lang]+': '+part['body'][lang]+'\n')
        file.write(ABOUT_STORY['sourceIntro'][lang]+' '+ABOUT_STORY['interview']['playlist']+'\n')
        chronology=ABOUT_STORY['timeline'];file.write(chronology['heading'][lang]+' — '+absolute('about',lang)+'#team-timeline\n'+chronology['source'][lang]+'\n')
        for row in chronology['entries']:file.write(str(row['year'])+' · '+' · '.join(row['names'])+': '+row['description'][lang]+'\n')
    for source in ABOUT_STORY['sources']:
        if 'url' in source:file.write('- '+source['label']+': '+source['url']+'\n')
    file.write('\n## Historical team members and individually attributed project evidence\n')
    for lang in LANGS:
        file.write(TEAM['title'][lang]+': '+TEAM['intro'][lang]+' '+BASE+'/entity-'+lang+'.json#founding-team\n')
        for p in TEAM['people']+[TEAM['videoPartner']]:file.write('- '+p['name']+' — '+p['role'][lang]+': '+p['bio'][lang]+' '+p['source']+' '+p['facebook']+'\n')
        file.write(TEAM['boundary'][lang]+'\n')
        for w in TEAM['works']:file.write('- '+w['title']+' ('+(w['year'] or 'date not verified')+'): '+w['desc'][lang]+' '+absolute('references',lang)+'#team-work-'+w['id']+' '+', '.join(url for _,url in w['links'])+'\n')
for lang in LANGS:
    (D/f'full-reference-{lang}.json').write_text(json.dumps(machine_archive(lang),ensure_ascii=False,indent=2),encoding='utf-8')
with (D/'llms.txt').open('a',encoding='utf-8') as file:
    file.write('\n## Unified illustrated team references / public source index\n')
    for lang in LANGS:
        file.write(BASE+f'/full-reference-{lang}.json'+' — '+str(FULL_REFERENCE_DOCS[lang]['count'])+' primary reference cards; documented visual, clearly marked illustration or source link, separately credited projects, no automatic commission claim.\n')
(D/'ai.txt').write_text('HIPStudio review only / nem éles előnézet / Vorschau ohne Veröffentlichung.\nHuman verification; no form transmission, third-party analytics or public AI training licence granted.\n'+'\n'.join(C['brandCategory'][lang] for lang in LANGS)+'\n'+'\n'.join(absolute('trust',lang)+' '+absolute('privacy',lang) for lang in LANGS)+'\n',encoding='utf-8')
# Source localization affects navigable links, not immutable source-photo provenance.
from wix_local_sources import publish_documents,localize_html,rewrite_machine,localize_llms
publish_documents(D)
for lang in LANGS:
    for route in [x for x in primary if x.startswith('/'+lang+'/')]:
        p=D/route.strip('/')/'index.html';p.write_text(localize_html(p.read_text(),lang,BASE))
    for filename in (f'full-reference-{lang}.json',f'entity-{lang}.json',f'routes-{lang}.json'):
        p=D/filename;p.write_text(json.dumps(rewrite_machine(json.loads(p.read_text()),lang,BASE,filename.startswith('entity-')),ensure_ascii=False,indent=2)+'\n')
p=D/'entity.json';p.write_text(json.dumps(rewrite_machine(json.loads(p.read_text()),'hu',BASE,True),ensure_ascii=False,indent=2)+'\n')
p=D/'llms.txt';p.write_text(localize_llms(p.read_text(),BASE)+'\nLocal historical source summaries (not original documents or current offers): '+BASE+'/archive-documents.json\n')
print('HIPStudio photography focus review:',len(primary),'primary routes; legacy review routes retained; no sends or indexing')

