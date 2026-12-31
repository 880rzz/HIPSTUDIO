#!/usr/bin/env python3
"""Verify the complete static publication contract; never activate full backend or edge."""
from pathlib import Path
from focus_static_verification_contract import verify_static_target_contract
from html.parser import HTMLParser
from urllib.parse import unquote,urlsplit
from xml.etree import ElementTree as ET
import hashlib,json,re
import focus_google_contact as google_contact
DIRECT_GOOGLE=google_contact.enabled()
import focus_analytics as analytics
ANALYTICS=analytics.enabled()
R=Path(__file__).resolve().parents[1];D=R/'dist-focus-static-publication';S=R/'dist-platform';ORIGIN='https://www.hipstudio.hu'
approval=json.loads((R/'content/focus-static-publication.json').read_text())
m=json.loads((D/'platform-build.json').read_text());source=json.loads((S/'platform-build.json').read_text())
f=m['photographyFocus'];sf=source['photographyFocus'];primary=set(f['primaryRoutes'])
assert source['mode']==sf['mode']=='review' and len(primary)==45 and primary==set(sf['primaryRoutes'])
assert m['mode']==f['mode']=='static_publication' and f['publicationApproved'] and f['indexingApproved']
assert f['publicationScope']==('static_google_hosted_contact_embed_on_contact_load' if DIRECT_GOOGLE else 'static_email_phone_only') and not f['contactEndpointConfigured'] and f['analyticsConfigured']==ANALYTICS
assert m['quoteRequest']['webFormPublished'] is False and m['quoteRequest']['contactMode']==google_contact.mode(DIRECT_GOOGLE) and m['quoteRequest']['manualEmailComposer'] is True and m['quoteRequest']['manualEmailRecipients']==['info@hipstudio.hu','banhalmi.norbert@hipstudio.hu']
if DIRECT_GOOGLE:
    q=m['quoteRequest'];assert not q['externalGoogleFormLink'] and q['externalGoogleFormEmbeddedOnContactLoad'] and not q['inlineWebFormPublished'] and q['externalGoogleFormVisitorCopy']=='localized_after_internal_acceptance' and not q['externalGoogleFormVisitorCopyDeliveryGuaranteed'] and q['externalGoogleFormLanguages']==['hu','en','de'] and q['externalGoogleFormNoCustomerDatabase']
    assert all(google_contact.COPY[l]['contact'] in (D/'llms.txt').read_text() for l in google_contact.LANGS)
assert (D/'assets/hipstudio-analytics.js').exists()==ANALYTICS and 'fetch(' not in (D/'assets/photography-focus.js').read_text()
assert (D/'.nojekyll').is_file() and not (D/'CNAME').exists()
assert (D/'robots.txt').read_text()=='User-agent: *\nAllow: /\nSitemap: '+ORIGIN+'/sitemap.xml\n'
assert not any('noindex' not in p.read_text() for p in (S/r.strip('/')/'index.html' for r in primary))
class Parser(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.tags=[]
    def handle_starttag(self,k,a):self.tags.append((k,dict(a)))
    def values(self,tag,key):return [a.get(key) for k,a in self.tags if k==tag and key in a]
def parse(html):
    p=Parser();p.feed(html);return p
catalog=json.loads((R/'content/photography-focus.json').read_text())
private=set(catalog['routes']['private'].values())
service_routes={route for key in catalog['serviceGroups'] for route in catalog['routes'][key].values()}|private
trust=set(catalog['routes']['trust'].values());privacy=set(m['privacy']['routes'].values())
review_fragments=('HIPStudio előnézet · nem publikált oldal','HIPStudio review · not published','HIPStudio-Vorschau · nicht veröffentlicht','A weboldal átállítás alatt áll','The website is being migrated','Die Website wird umgestellt','előnézet korlátai','limits of this preview','Grenzen dieser Vorschau','Ami ténylegesen történik az előnézetben','What actually happens in this preview','Was in dieser Vorschau tatsächlich passiert','Az előnézeti űrlap nem továbbít adatot','The preview form does not transmit data','Das Vorschauformular übermittelt keine Daten','A felülvizsgálati oldalt GitHub Pages szolgálja ki','GitHub Pages hosts the review site','GitHub Pages hostet die Vorschau')
local_images={}
def photos(p):return sorted(a['src'] for tag,a in p.tags if tag=='img' and 'src' in a)
for route in primary:
    p=D/route.strip('/')/'index.html';html=p.read_text();old=(S/route.strip('/')/'index.html').read_text();parser=parse(html);old_parser=parse(old)
    assert not any(x in html for x in review_fragments),(route,'review wording')
    assert all(x not in html for x in ('data-hs-mode="review"','/HIPSTUDIO/','data-hs-contact'))
    if ANALYTICS:
        assert html.count('src="/assets/hipstudio-analytics.js"')==1 and html.count('data-hs-analytics-consent')==1 and html.count('data-hs-analytics-open')==1 and 'googletagmanager.com' not in html
    else:assert 'data-hs-analytics' not in html and 'hipstudio-analytics.js' not in html
    tags=parser.tags
    robots=[a['content'] for k,a in tags if k=='meta' and a.get('name')=='robots']
    assert robots==['index,follow,max-image-preview:large']
    assert [a['href'] for k,a in tags if k=='link' and a.get('rel')=='canonical']==[ORIGIN+route]
    assert len([a for k,a in tags if k=='h1'])==1
    assert not any(k in ('form','iframe') for k,a in tags)
    contact_route=route in catalog['routes']['contact'].values()
    assert ('data-hs-mailto' in html)==contact_route

    google_links=[a for k,a in tags if k=='a' and 'data-hs-google-contact' in a]
    embed=[a for k,a in tags if k=='div' and 'data-google-contact-embed-panel' in a]
    assert not google_links,(route,'duplicate in-content contact link')
    assert len(embed)==(1 if DIRECT_GOOGLE and contact_route else 0),(route,'unexpected contact embed')
    assert not any(k=='a' and urlsplit(a.get('href','')).netloc=='script.google.com' for k,a in tags),(route,'standalone Google form link')
    assert not any('data-google-contact-embed-open' in a or 'data-google-contact-primary' in a for k,a in tags)
    lang=route.split('/')[1]
    dock=re.search(r'<aside class="hs-direct-contact".*?</aside>',html,re.S)
    assert bool(dock)==(not contact_route),route
    if dock:
        service=next((google_contact.ROUTE_SERVICE[k] for k in google_contact.ROUTE_SERVICE if route in catalog['routes'][k].values()),None)
        assert parse(dock.group(0)).values('a','href')==[google_contact.contact_href(lang,service),'tel:+36302215506'],route
    # Legal/privacy emails and no-JavaScript contact failure are intentional exceptions only.
    ordinary=re.sub(r'<noscript>.*?</noscript>','',html,flags=re.S)
    mail=[a for k,a in parse(ordinary).tags if k=='a' and a.get('href','').startswith('mailto:')]
    assert len(mail)==(2 if route in privacy else 0),(route,'unintended direct-email CTA')
    if embed:
        from urllib.parse import parse_qs
        a=embed[0];u=urlsplit(a['data-src']);q=parse_qs(u.query)
        assert u._replace(query='').geturl()==google_contact.config()['endpoint']
        assert q=={'lang':[lang]}
        assert 'hidden' not in a and a['id']=='hs-google-form-frame'
        fallback=[a for k,a in tags if k=='details' and 'data-hs-manual-fallback' in a]
        assert len(fallback)==1 and 'hidden' in fallback[0] and 'open' not in fallback[0]
        assert m['quoteRequest']['externalGoogleFormEmbeddedOnContactLoad'] is True
    if contact_route:
        assert 'name="goal"' in html and 'name="service"' in html and 'data-hs-prepare-mail disabled' in html and 'Németh Tímea' in html
        assert '/assets/focus-team-portraits/nemeth-timea.webp' in html
    assert parser.values('script','src')==['/assets/photography-focus.js']+(['/assets/hipstudio-analytics.js'] if ANALYTICS else [])
    if route in service_routes:
        body=re.search(r'<main id="main">(.*?)</main>',html,re.S).group(1)
        assert re.findall(r'data-service-stage="([^"]+)"',body)==['attention','understanding','trust','retention','action'],route
        bp=parse(body);ids={attrs['id'] for _,attrs in bp.tags if 'id' in attrs}
        for tag,attrs in bp.tags:
            if tag!='a':continue
            href=attrs.get('href','')
            assert href==catalog['routes']['references'][route.split('/')[1]] or href.startswith('#') or (urlsplit(href).scheme=='https' and urlsplit(href).netloc not in ('www.hipstudio.hu','hipstudio.hu') and attrs.get('target')=='_blank' and 'noopener' in attrs.get('rel','')), (route,href)
            if href.startswith('#'):assert href[1:] in ids,(route,href)
        assert 'request' in ids and not any(href=='#request' or href.startswith(('mailto:','tel:')) for href in bp.values('a','href')),route
    rating=[a.get('content') for k,a in tags if k=='meta' and a.get('name')=='rating']
    assert rating==(['adult'] if route in private else [])
    hs=[(a.get('hreflang'),a.get('href')) for k,a in tags if k=='link' and a.get('rel')=='alternate']
    assert hs==[(a.get('hreflang'),a.get('href')) for k,a in old_parser.tags if k=='link' and a.get('rel')=='alternate']
    assert set(dict(hs))=={'hu','en','de','x-default'}
    assert all(urlsplit(url).netloc=='www.hipstudio.hu' and urlsplit(url).path in primary for _,url in hs)
    schema=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',html,re.S)[1])['@graph']
    web=next(x for x in schema if x.get('@type')=='WebPage')
    meta={a.get('name') or a.get('property'):a.get('content') for k,a in tags if k=='meta'}
    assert web['url']==ORIGIN+route and web['description']==meta['description']==meta['og:description']==meta['twitter:description']
    locale=route.split('/')[1]
    if route==f'/{locale}/':
        target=ORIGIN+f'/assets/focus-home-illustrations/social-20261230-{locale}.jpg'
        assert meta['og:image']==meta['og:image:secure_url']==meta['twitter:image']==target
        assert meta['og:image:type']=='image/jpeg' and meta['og:image:width']=='1200' and meta['og:image:height']=='630'
        assert meta['og:image:alt']==meta['twitter:image:alt'] and meta['og:image:alt'].startswith('HIPStudio')
        from focus_social_preview import verify_asset
        verify_asset(R,locale);verify_asset(D,locale)
    else:
        assert 'social-20261230-' not in meta.get('og:image','') and 'social-20261230-' not in meta.get('twitter:image','')
    assert photos(parser)==photos(old_parser),(route,'photographic evidence changed by publishing')
    local_images[route]={ORIGIN+a['src'] for k,a in tags if k=='img' and a.get('src','').startswith('/assets/') and re.search(r'\.(?:webp|jpe?g|png)$',a['src'],re.I)}
    for k,a in tags:
        if k not in ('a','img','script','link'):continue
        v=a.get('href') or a.get('src')
        if not v:continue
        u=urlsplit(v)
        if u.scheme in ('mailto','tel') or (u.netloc and u.netloc!='www.hipstudio.hu') or not u.path:continue
        path=unquote(u.path)
        if not path.startswith('/'):continue
        file=(D/path.lstrip('/'))
        assert file.is_file() or (file/'index.html').is_file(),(route,v)
    if route in trust|privacy:
        if DIRECT_GOOGLE:
            l=route.split('/')[1];assert 'Google Apps Script' in html and ('másolat' in html or 'copy' in html or 'Kopie' in html) and ('15 perc' in html or '15 minutes' in html or '15 Minuten' in html or route in trust),route
        else:assert 'no online' in html or 'nincs online' in html or 'nem használ online' in html or 'kein Online-Kontaktformular' in html,route
# Sitemaps include exactly the human canonical pages, plus safe photo discovery.
ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9','x':'http://www.w3.org/1999/xhtml','i':'http://www.google.com/schemas/sitemap-image/1.1'}
root=ET.parse(D/'sitemap.xml').getroot()
urls=root.findall('s:url',ns);locs=[r.findtext('s:loc',namespaces=ns) for r in urls]
assert len(locs)==45 and len(set(locs))==45 and set(locs)=={ORIGIN+r for r in primary}
expected_faq_dates={ORIGIN+route:'2026-12-30' for key in [*catalog['serviceGroups'],'references','home','contact'] for route in catalog['routes'][key].values()}
expected_faq_dates.update({ORIGIN+route:'2026-12-30' for route in ('/hu/impresszum/','/en/legal-notice/','/de/impressum/')})
if ANALYTICS:expected_faq_dates.update({ORIGIN+route:'2026-12-30' for route in [*catalog['routes']['trust'].values(),'/hu/adatvedelem/','/en/privacy/','/de/datenschutz/']})
assert {u.findtext('s:loc',namespaces=ns):u.findtext('s:lastmod',namespaces=ns) for u in urls if u.findtext('s:lastmod',namespaces=ns)}==expected_faq_dates
for u,loc in zip(urls,locs):
    links={l.attrib['hreflang']:l.attrib['href'] for l in u.findall('x:link',ns)}
    assert set(links)=={'hu','en','de','x-default'} and all(v in locs for v in links.values())
    assert {i.findtext('i:loc',namespaces=ns) for i in u.findall('i:image',ns)}==local_images[urlsplit(loc).path]
# Only reviewed, equivalent former pages get a permanent HTML signal. No false 301.
plan=json.loads((D/'migration-plan.json').read_text());srcplan=json.loads((R/'content/photography-focus-migrations.json').read_text())
art=json.loads((R/'content/focus-art-handoff.json').read_text())
assert len(plan['routes'])==42 and len(srcplan['routes'])==39
assert plan['counts']=={'equivalent':15,'related':19,'identity':1,'external_art_handoff':7}
assert next(r for r in plan['routes'] if r['from']=='/aktfotozas')['to']==art['targets']['hu']
assert plan['status']=='PUBLIC_STATIC_MIGRATION_NOT_SERVER_HTTP_301'
indexable_redirects=set()
for r,old in zip(plan['routes'],srcplan['routes']):
    assert (r['from'],r['to'],r['relation'])==(old['from'],old['to'],old['relation']) and r['serverHttp301'] is False
    path=unquote(r['from']);relation=r['relation']
    if relation=='identity':continue
    fpath=D/path.strip('/')/'index.html' if path!='/' else D/'index.html'
    html=fpath.read_text();p=parse(html)
    refresh=[a.get('content') for k,a in p.tags if k=='meta' and a.get('http-equiv')=='refresh']
    if relation=='external_art_handoff':
        assert r['from'] in art['legacyRoutes'] and r['to']==art['targets']['hu'] and refresh==['0;url='+r['to']]
        assert f'href="{r["to"]}"' in html and 'content="index,follow"' in html and 'időpontfoglalás' in html;indexable_redirects.add(fpath)
    elif relation=='equivalent':
        navigation=r['to']+('#'+old['staticFragment'] if old.get('staticFragment') else '')
        assert refresh==['0;url='+navigation] and f'href="{ORIGIN+r["to"]}"' in html
        if old.get('staticFragment'):
            assert r['from']=='/muveszi-aktfotozas-galeria' and r['navigationTarget']==navigation
            assert old['staticFallbackLabel']=='Művészi portfólió (18+)' and f'href="{navigation}"' in html and old['staticFallbackLabel'] in html
        else:assert 'navigationTarget' not in r
        if r['from']=='/':
            assert r['to']=='/hu/' and 'Az oldal új címe' not in html and 'átirányítás' not in html.lower()
            assert 'href="/hu/" aria-label="HIPStudio – kezdőlap"' in html and '<script' not in html and 'a:focus-visible' in html
            hu=parse((D/'hu/index.html').read_text())
            share=lambda parsed:{a.get('name') or a.get('property'):a.get('content') for k,a in parsed.tags if k=='meta' and ((a.get('property') or '').startswith('og:') or (a.get('name') or '').startswith('twitter:') or a.get('name')=='description')}
            assert share(p)==share(hu) and share(p)['og:url']==ORIGIN+'/hu/' and share(p)['og:image']==ORIGIN+'/assets/focus-home-illustrations/social-20261230-hu.jpg'
            assert re.search(r'<title>[^<]+</title>',html).group()==re.search(r'<title>[^<]+</title>',(D/'hu/index.html').read_text()).group()
        assert 'content="index,follow"' in html;indexable_redirects.add(fpath)
    else:
        assert not refresh and 'noindex,follow' in html and f'href="{r["to"]}"' in html
        assert not any(a.get('rel')=='canonical' for k,a in p.tags if k=='link'),r
for r in plan['routes'][39:]:
    lang=r['from'].split('/')[1];assert r['from']==art['localizedAliases'][lang] and r['to']==art['targets'][lang] and r['serverHttp301'] is False
    fpath=D/r['from'].strip('/')/'index.html';html=fpath.read_text();p=parse(html)
    assert [a.get('content') for k,a in p.tags if k=='meta' and a.get('http-equiv')=='refresh']==['0;url='+r['to']]
    assert f'href="{r["to"]}"' in html and 'content="index,follow"' in html;indexable_redirects.add(fpath)
# Legacy art source inventory remains untouched; active private portfolio is distinct.
portfolio=json.loads((R/'content/focus-full-portfolio.json').read_text())
legacy_art={r['id'] for r in portfolio['images'] if r['sourcePage'].rstrip('/')==ORIGIN+'/muveszi-aktfotozas-galeria'}
assert legacy_art=={f'art-{i:02d}' for i in range(1,17)}
for route in private:
    html=(D/route.strip('/')/'index.html').read_text();p=parse(html)
    assert len([a for k,a in p.tags if k=='section' and a.get('id')=='artistic-portfolio'])==1
    assert len([a for k,a in p.tags if k=='details' and 'data-private-gallery' in a and 'open' not in a])==1
    assert {a['data-portfolio-image'] for k,a in p.tags if k=='figure' and 'data-portfolio-image' in a}==set(art['retainedPrivatePortraits'])
    assert art['targets'][route.split('/')[1]] in html and 'data-art-handoff' in html
    assert '<meta name="rating" content="adult">' in html
# All other old preview paths and 404 remain noindex and cannot activate a form.
primary_files={D/r.strip('/')/'index.html' for r in primary}
for p in D.rglob('*.html'):
    txt=p.read_text();assert not re.search(r'<form\b|data-hs-contact',txt,re.I),p
    if not ANALYTICS or p not in primary_files:assert not re.search(r'data-hs-analytics|hipstudio-analytics\.js',txt,re.I),p
    if p not in primary_files|indexable_redirects:assert 'noindex' in txt,p
assert 'noindex' in (D/'404.html').read_text()
for route in ['/hu/adatvedelem/','/en/privacy/','/de/datenschutz/']:
    page=(D/route.strip('/')/'index.html').read_text()
    assert 'https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages' in page
    assert {'hu':'IP-címét biztonsági célból naplózza és tárolja','en':'records and stores visitor IP addresses for security','de':'IP-Adressen der Besucher zu Sicherheitszwecken protokolliert und speichert'}[route.split('/')[1]] in page

llms=(D/'llms.txt').read_text();assert llms.startswith('# HIPStudio digital content production agency — public website') and not any(x in llms for x in review_fragments)
assert (D/'ai.txt').read_text().startswith('HIPStudio public static website')
for l in ('hu','en','de'):
    r=json.loads((D/f'routes-{l}.json').read_text());assert r['status']=='public_indexable_static' and len(r['routes'])==15
public_m=json.loads((D/'static-publication.json').read_text())
assert public_m['primaryRoutes']==45 and public_m['contactMode']==google_contact.mode(DIRECT_GOOGLE) and public_m['analyticsConfigured']==ANALYTICS and not any(public_m[k] for k in ('serverHttp301','contactEndpointConfigured'))
assert public_m['fullBackendAndEdgeRelease']=='separate_gate_remains_closed'
contact_release=json.loads((R/'content/focus-contact-automatic.json').read_text())
assert contact_release['productionEnabled'] is False and contact_release['endpoint'] is None and contact_release['sitekey'] is None
assert set(contact_release['privacyAddendum'])=={'hu','en','de'} and all(not contact_release[k] for k in ('backendHealthVerified','testDeliveryVerified','privacyProcessorReviewApproved'))
for path,hash0 in public_m['sha256'].items():
    fpath=D/path.lstrip('/')
    if fpath.is_dir():fpath=fpath/'index.html'
    assert fpath.is_file() and hashlib.sha256(fpath.read_bytes()).hexdigest()==hash0,path
owner_assets={x['path'] for x in json.loads((R/'content/focus-reference-owner-replacements.json').read_text())['records']}
illustration_assets={x['path'] for x in json.loads((R/'content/focus-reference-illustrations.json').read_text())['records']}
assert len(illustration_assets)==10
assert not any(path in (D/'sitemap.xml').read_text() for path in illustration_assets)
assert {k for k in public_m['sha256'] if k.startswith('/assets/focus-reference-illustrations/')}==illustration_assets
archive_docs={p for x in json.loads((R/'content/focus-wix-local-sources.json').read_text())['documents'] for p in x['paths'].values()}
assert archive_docs<=set(public_m['sha256']) and '/archive-documents.json' in public_m['sha256']
assert not list(D.rglob('commercial-30-*.webp'))
partner_assets={'/'+v['sourcePath'] for r in json.loads((R/'content/focus-partner-portfolio.json').read_text())['images'] for v in r['variants']}
production_graphics={'/assets/focus-home-illustrations/production.svg','/assets/focus-home-illustrations/production-social.jpg'}
contact_partner_assets={r['image']['path'] for r in json.loads((R/'content/focus-contact-partners.json').read_text())['records'] if 'image' in r}
assert {k for k in public_m['sha256'] if k.startswith('/assets/focus-team-portraits/')}==contact_partner_assets|{'/assets/focus-team-portraits/nemeth-timea.webp'}
home_film=json.loads((R/'content/focus-home-hero-film.json').read_text()); home_assets={home_film[k]['path'] for k in ('video','poster')}
assert {k for k in public_m['sha256'] if k.startswith('/assets/focus-home-hero-film/')}==home_assets
archive_media=json.loads((R/'content/focus-archive-media.json').read_text())
media_paths={'/assets/focus-archive-media/'+a['file']:a['sha256'] for a in [archive_media['audio']]+[r['poster'] for r in archive_media['videos'] if 'poster' in r]}
assert len(media_paths)==3 and {k:v for k,v in public_m['sha256'].items() if k.startswith('/assets/focus-archive-media/')}==media_paths
new_photo_use=json.loads((R/'audit/reference-visual-supplement-2026-12-31.json').read_text())['records'][0]
assert public_m['sha256'][new_photo_use['currentPath']]==new_photo_use['sha256']
assert len(public_m['sha256'])==124+int(ANALYTICS)+len(media_paths)+len(owner_assets)+len(contact_partner_assets)+len(partner_assets)+len(production_graphics)+len(illustration_assets)
assert {k for k in public_m['sha256'] if k.startswith('/assets/focus-partner-portfolio/')}==partner_assets
assert production_graphics<=set(public_m['sha256'])
assert {k for k in public_m['sha256'] if k.startswith('/assets/focus-reference-owner-photos/')}==owner_assets
assert verify_static_target_contract(public_m['sha256'],R)==124+int(ANALYTICS)+len(media_paths)+len(owner_assets)+len(contact_partner_assets)+len(partner_assets)+len(production_graphics)+len(illustration_assets)
# The independent contract must reject missing, extra and corrupted owner-source entries.
for broken in ({**public_m['sha256'],new_photo_use['currentPath']:'0'*64},{k:v for k,v in public_m['sha256'].items() if k!='/robots.txt'}, {**public_m['sha256'],'/unexpected-public-file':'0'*64}, {**public_m['sha256'],next(iter(owner_assets)):'0'*64}, {**public_m['sha256'],next(iter(partner_assets)):'0'*64}, {**public_m['sha256'],next(iter(production_graphics)):'0'*64}, {**public_m['sha256'],next(iter(illustration_assets)):'0'*64}, {**public_m['sha256'],next(iter(contact_partner_assets)):'0'*64}, {**public_m['sha256'],home_film['video']['path']:'0'*64}, {**public_m['sha256'],home_film['poster']['path']:'0'*64}):
    try:verify_static_target_contract(broken,R)
    except AssertionError:pass
    else:raise AssertionError('Expected strict static target contract rejection')
for path in primary:
    html=(D/path.strip('/')/'index.html').read_text()
    home=path in json.loads((R/'content/photography-focus.json').read_text())['routes']['home'].values()
    if home:
        tag=re.search(r'<video id="hs-home-film"[^>]+>',html).group()
        assert 'preload="none"' in tag and ' muted playsinline' in tag and ' controls ' in tag and ' autoplay' not in tag and 'data-hs-start-muted' in tag and f'src="{home_film["video"]["path"]}"' in tag
        assert all(home_film[k]['path'] in tag for k in ('video','poster')) and all(control not in html for control in ('data-hs-home-film-play','data-hs-home-film-sound','data-hs-home-film-status'))
    else:assert 'data-hs-home-film' not in html
print('Static publication PASS: 45 canonical pages, 45 hreflang/image sitemap contracts, 15 equivalent redirects, 19 related notices, 7 explicit ART handoffs, links/photos/schema/robots/privacy, exact gated local analytics runtime, no inline form or ungated tracking, complete exact-file hashes.')
