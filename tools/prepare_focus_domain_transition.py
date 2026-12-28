#!/usr/bin/env python3
"""Root-path, noindex transition artifact for the owner-attached HIPStudio domain.
This is NOT a production activation. No live form, analytics, indexing, or
server-side rewrite is enabled. Keep the prior reviewed source and fallbacks.
"""
from pathlib import Path
from html import escape
from urllib.parse import unquote
import json,re,shutil

R=Path(__file__).resolve().parents[1]
SRC=R/'dist-platform'; DST=R/'dist-focus-domain-transition'
ORIGIN='https://www.hipstudio.hu'
M=json.loads((SRC/'platform-build.json').read_text())
F=M['photographyFocus']
assert M['mode']==F['mode']=='review' and M['base']==ORIGIN
assert len(F['primaryRoutes'])==45 and all(not F[k] for k in ('publicationApproved','contactEndpointConfigured','analyticsConfigured'))
assert (SRC/'robots.txt').read_text()=='User-agent: *\nDisallow: /\n'
assert '<loc>' not in (SRC/'sitemap.xml').read_text()
if DST.exists():shutil.rmtree(DST)
shutil.copytree(SRC,DST)
# The contact form is inoperative in review. Do not expose a false submission
# promise on a temporarily public root host; leave direct contact links.
notices={
 'hu':('A weboldal átállítás alatt áll.','Átmenetileg e-mailben vagy telefonon érhet el minket:','Kapcsolat'),
 'en':('The website is being migrated.','For now, please contact us by email or phone:','Contact'),
 'de':('Die Website wird umgestellt.','Vorübergehend erreichen Sie uns per E-Mail oder Telefon:','Kontakt')}
primary=set(F['primaryRoutes'])
for route in primary:
 p=DST/route.strip('/')/'index.html';lang=route.split('/')[1];s=p.read_text()
 assert 'content="noindex,nofollow"' in s and f'href="{ORIGIN}{route}"' in s
 assert '/HIPSTUDIO/' not in s and 'data-hs-mode="review"' in s
 banner=escape(notices[lang][0])
 s,n=re.subn(r'<div class="hs-review">.*?</div>',f'<div class="hs-review">{banner}</div>',s,count=1)
 assert n==1,route
 if 'data-hs-contact' in s:
  assert 'data-mode="review" data-endpoint=""' in s and 'type="submit" disabled' in s
  link=f'<div class="hs-legal-item"><p>{escape(notices[lang][1])}</p><p><a href="mailto:info@hipstudio.hu">info@hipstudio.hu</a> · <a href="tel:+36302215506">+36 30 221 5506</a></p></div>'
  s,n=re.subn(r'<form\b[^>]*data-hs-contact[^>]*>.*?</form>',link,s,count=1,flags=re.S)
  assert n==1 and 'data-hs-contact' not in s
 p.write_text(s)
# Preserve only the evidence-based migration table. Static pages are explicitly
# not HTTP 301s; only equivalent targets may use an immediate client redirect.
plan=json.loads((R/'content/photography-focus-migrations.json').read_text())
assert len(plan['routes'])==39
# The owner-approved independent ART handoffs are the only external targets.
# The temporary rollback remains noindex/nofollow and has no HIPStudio booking.
art=json.loads((R/'content/focus-art-handoff.json').read_text()); art_targets=art['targets']
assert art_targets=={'hu':'https://www.banhalmi.art/hu/exhibitions/ebredes.html','en':'https://www.banhalmi.art/exhibitions/ebredes.html','de':'https://www.banhalmi.art/de-at/exhibitions/ebredes.html'}
assert set(art['legacyRoutes'])=={'/muveszi-aktfotozas-budapest','/muveszi-aktfotozas-galeria','/service-page/művészi-aktfotózás','/aktfotozas'}
assert art['localizedAliases']=={'hu':'/hu/szolgaltatasok/muveszi-akt/','en':'/en/services/fine-art-nude/','de':'/de/leistungen/kuenstlerischer-akt/'}
def art_landing(old,lang,target):
 assert target==art_targets[lang] and old not in primary and '..' not in old
 label={'hu':'Ébredés – BANHALMI ART','en':'Awakening – BANHALMI ART','de':'Erwachen – BANHALMI ART'}[lang]
 notice={'hu':'A művészi aktfotográfia önálló művészeti oldalra költözött. Ez nem HIPStudio időpontfoglalás.','en':'Artistic nude photography has moved to the independent art website. This is not a HIPStudio booking.','de':'Künstlerische Aktfotografie finden Sie auf der eigenständigen Kunstwebsite. Dies ist keine HIPStudio-Terminbuchung.'}[lang]
 p=DST/old.strip('/')/'index.html';p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><meta name="referrer" content="no-referrer"><link rel="canonical" href="{escape(target)}"><meta http-equiv="refresh" content="0;url={escape(target)}"><title>{escape(label)}</title></head><body><main><h1>{escape(label)}</h1><p>{escape(notice)}</p><a href="{escape(target)}" rel="noreferrer">{escape(label)}</a></main></body></html>')
count=0;counts={'equivalent':0,'related':0,'identity':0,'external_art_handoff':0}
for row in plan['routes']:
 old=unquote(row['from']);target=row['to'];relation=row['relation']
 assert old.startswith('/') and '..' not in old and relation in counts
 assert target in primary or (relation=='external_art_handoff' and old in art['legacyRoutes'] and target==art_targets['hu'])
 counts[relation]+=1
 if relation=='external_art_handoff':
  art_landing(old,'hu',target);continue
 if old=='/' or old.rstrip('/')+'/' in primary:continue
 p=DST/old.strip('/')/'index.html';p.parent.mkdir(parents=True,exist_ok=True)
 refresh=f'<meta http-equiv="refresh" content="0;url={escape(target)}">' if row['relation']=='equivalent' else ''
 p.write_text(f'<!doctype html><html lang="hu"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><link rel="canonical" href="{ORIGIN}{escape(target)}">{refresh}<link rel="stylesheet" href="/assets/photography-focus.css"><title>HIPStudio — Az oldal megváltozott</title></head><body class="hs-focus"><main class="hs-wrap hs-section"><h1>Ez az oldal megváltozott.</h1><p>A HIPStudio weboldala átállítás alatt áll. A jelenlegi információ itt található:</p><a class="hs-button hs-button--solid" href="{escape(target)}">Tovább a kapcsolódó oldalra</a><p><a href="/hu/kapcsolat/">Kapcsolat</a> · <a href="mailto:info@hipstudio.hu">info@hipstudio.hu</a></p></main></body></html>')
 count+=1
assert counts=={'equivalent':15,'related':19,'identity':1,'external_art_handoff':4}
for lang,old in art['localizedAliases'].items():
 assert old not in {unquote(row['from']) for row in plan['routes']}
 art_landing(old,lang,art_targets[lang]);counts['external_art_handoff']+=1
assert counts=={'equivalent':15,'related':19,'identity':1,'external_art_handoff':7}
(DST/'index.html').write_text('<!doctype html><html lang="hu"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><link rel="canonical" href="https://www.hipstudio.hu/hu/"><meta http-equiv="refresh" content="0;url=/hu/"><title>HIPStudio</title></head><body><a href="/hu/">HIPStudio</a></body></html>')
(DST/'404.html').write_text('<!doctype html><html lang="hu"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Az oldal nem található | HIPStudio</title><link rel="stylesheet" href="/assets/photography-focus.css"></head><body class="hs-focus"><main class="hs-wrap hs-section"><h1>Az oldal nem található.</h1><p><a href="/hu/">Vissza a kezdőlapra</a> · <a href="/hu/kapcsolat/">Kapcsolat</a></p></main></body></html>')
(DST/'.nojekyll').write_text('')
assert not (DST/'CNAME').exists()
# The transition artifact records the review-verified gallery and source-image inventory
# so a subsequent approved gallery release can be identified on the actual root host.
source_captures=json.loads((R/'content/focus-reference-source-captures.json').read_text())['records']
assert len(source_captures)==59
ref_improved=sum(x['captureKind'] not in ('original-archive-source-screenshot','partner-public-title-screenshot') for x in source_captures)
partners=json.loads((R/'content/focus-partner-portfolio.json').read_text())
assert F['supplementalPortfolioCount']==partners['sourceCount']==len(partners['images'])==94 and ref_improved>=53
(DST/'domain-transition.json').write_text(json.dumps({'supplementalPortfolioCount':F['supplementalPortfolioCount'],'referenceSourceAssetUpgrades':ref_improved,'status':'TEMPORARY_REVIEW_ONLY_NOINDEX','origin':ORIGIN,'primaryRoutes':45,'legacyStaticNotices':count,'externalArtHandoffs':counts['external_art_handoff'],'http301Activated':False,'publicationApproved':False,'indexingApproved':False,'contactEndpointConfigured':False,'analyticsConfigured':False},indent=2)+'\n')
for p in DST.rglob('*.html'):
 s=p.read_text()
 assert 'content="noindex,nofollow"' in s and '/HIPSTUDIO/' not in s and 'data-hs-contact' not in s,p
 assert not re.search(r'<form\b',s,re.I),p
print('Custom-domain transition artifact: 45 primary routes,',count,'explicit legacy notices, no index or forms.')
