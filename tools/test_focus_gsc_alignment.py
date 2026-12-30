#!/usr/bin/env python3
"""Verify six public service intents in their three languages plus home/private.
No GSC credentials or query volume are published; this is a source/output parity gate."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
import json,re,sys

R=Path(__file__).resolve().parents[1]
D=Path(sys.argv[1]) if len(sys.argv)>1 else R/'dist-focus-static-publication'
content=lambda f:json.loads((R/'content'/f).read_text())
C=content('photography-focus.json');J=content('focus-journey.json');H=content('focus-home-journey.json')
SERV={s['key']:s for s in C['services']};LANGS=('hu','en','de')
TARGET=('home',*C['serviceGroups'],'private')
ORIGIN='https://www.hipstudio.hu'
llms=(D/'llms.txt').read_text()
class Page(HTMLParser):
    def __init__(self,src):
        super().__init__(convert_charrefs=True);self.main=False;self.main_text=[];self.main_links=[];self.h1=[];self.current_h1=False;self.title='';self.current_title=False;self.meta={};self.canonical='';self.stages=[];self.ld=[];self.ld_current=False
        self.feed(src)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='main':self.main=True
        if tag=='h1':self.current_h1=True;self.h1.append('')
        if tag=='title':self.current_title=True
        if tag=='meta' and a.get('name'):self.meta[a['name']]=a.get('content')
        if tag=='link' and a.get('rel')=='canonical':self.canonical=a.get('href')
        if tag=='script' and a.get('type')=='application/ld+json':self.ld_current=True;self.ld.append('')
        if self.main and tag=='a':self.main_links.append(a.get('href',''))
        if self.main and 'data-service-stage' in a:self.stages.append(a['data-service-stage'])
    def handle_endtag(self,tag):
        if tag=='main':self.main=False
        elif tag=='h1':self.current_h1=False
        elif tag=='title':self.current_title=False
        elif tag=='script':self.ld_current=False
    def handle_data(self,x):
        if self.main:self.main_text.append(x)
        if self.current_h1:self.h1[-1]+=x
        if self.current_title:self.title+=x
        if self.ld_current:self.ld[-1]+=x

def norm(x):return ' '.join(x.split())
count=0
for lang in LANGS:
    idx=json.loads((D/f'routes-{lang}.json').read_text())
    routes={r['key']:r for r in idx['routes']}
    assert len(routes)==15 and idx['organization']==ORIGIN+'/#organization'
    assert idx['areaServed']==['Budapest','Hungary'] and idx['serviceAreaSummary']==C['homeDecision']['market'][lang]
    assert C['homeDecision']['market'][lang] in llms
    assert idx['organizationCategory']==C['brandCategory'][lang] and C['brandCategory'][lang] in llms
    for k in TARGET:
        path=C['routes'][k][lang];u=ORIGIN+path
        p=Page((D/path.strip('/')/'index.html').read_text())
        m=J['metadata'][k]
        assert p.canonical==u and p.title==m['title'][lang]+' | HIPStudio' and p.meta['description']==m['description'][lang],(k,lang,'metadata')
        assert len(p.h1)==1 and routes[k]['title']==m['title'][lang] and routes[k]['description']==m['description'][lang],(k,lang,'route parity')
        nodes=[n for ld in p.ld for n in json.loads(ld)['@graph']]
        web=next(n for n in nodes if n.get('@type')=='WebPage')
        assert web['name']==m['title'][lang] and web['description']==m['description'][lang] and web['url']==u
        org=next(n for n in nodes if n.get('@id')==idx['organization'])
        assert [x['name'] for x in org['areaServed']]==['Budapest','Hungary'] and C['homeDecision']['market'][lang] in org['description'] and C['heritage']['publicText'][lang] in org['description']
        assert 'Budapest' in m['description'][lang] and any(x in m['description'][lang] for x in {'hu':('ország','Magyarország'),'en':('Hungary',),'de':('Ungarn',)}[lang])
        if k in SERV:
            s=SERV[k];de=C['buyerDecisions'][k];g=next(n for n in nodes if n.get('@type')=='Service')
            name=s['name'][lang]
            assert p.h1==[name] and g['name']==g['serviceType']==name and g['@id']==u+'#service' and g['provider']['@id']==idx['organization']
            assert routes[k]['serviceId']==g['@id'] and routes[k]['serviceName']==name and routes[k]['audience']==g['audience']['audienceType']==de['audience'][lang]
            assert routes[k]['scope']==s['scope'][lang] and routes[k]['areaServed']==[x['name'] for x in g['areaServed']]==['Budapest','Hungary']
            actual=norm(' '.join(p.main_text))
            assert actual.index(de['problem'][lang])<actual.index(name)<actual.index(de['approach'][lang]),(k,lang,'first customer-facing problem must precede service heading')
            for value in [de['problem'][lang],de['approach'][lang],de['audience'][lang],de['outcome'][lang],de['nextDetail'][lang],*s['scope'][lang]]:
                assert norm(value) in actual,(k,lang,'visible content missing',value)
                assert value in llms,(k,lang,'LLM extract missing',value)
            for value in [de['problem'][lang],de['approach'][lang],de['outcome'][lang],*s['scope'][lang]]:assert value in g['description']
            for field in ('problem','approach','outcome'):assert routes[k][field]==de[field][lang]
            assert routes[k]['nextStep']==de['nextDetail'][lang]
            assert p.stages==H['steps'],(k,lang,p.stages)
            for other in set(SERV)-{k}:
                assert C['routes'][other][lang] not in p.main_links,(k,lang,'cross-service CTA',other)
            if k=='production':
                assert p.main_links.count('https://www.youtube.com/@wearehipstudio')==2
                assert C['routes']['references'][lang] not in p.main_links
            else:
                assert C['routes']['references'][lang] in p.main_links
                assert 'https://www.youtube.com/@wearehipstudio' not in p.main_links
            # Contact is the standard navigation entry plus the single localized
            # production dock; service copy must not duplicate it.
            assert not any(h.startswith(('mailto:','tel:')) or h=='#request' or h.startswith(C['routes']['contact'][lang]) for h in p.main_links),(k,lang,'redundant contact CTA')
        elif k=='private':
            assert not any(n.get('@type')=='Service' for n in nodes) and not routes[k]['service']
            assert routes[k]['relatedLink'].startswith('https://www.banhalmi.art/')
        else:
            assert p.h1==[H['hero']['heading'][lang]] and H['hero']['lead'][lang] in norm(' '.join(p.main_text))
            assert C['brandCategory'][lang] in norm(' '.join(p.main_text)) and C['brandCategory'][lang].casefold() in m['description'][lang].casefold()
            offers=next(n for n in nodes if n.get('@type')=='OfferCatalog')
            assert offers['description']==C['brandCategory'][lang]
            for item in offers['itemListElement']:
                row=item['itemOffered'];key=next(k for k in SERV if ORIGIN+C['routes'][k][lang]==row['url'])
                assert row['name']==SERV[key]['name'][lang]
        count+=1
# Exact user-aligned semantic intentions, without geographic overreach or SEO guarantee.
expected={
 'portrait':('vezetői','üzleti','CV','LinkedIn','cég','orvos','jogász','informatikai','munkatárs','művészi','társkereső','közösségi média'),
 'brand':('vizuális pozicionálás','munkáltatói','emberekre épülő','művész','sportoló','kampány'),
 'event':('céges rendezvényfotózás','rendezvényvideózás','konferenci','diplomáciai','családi'),
 'production':('reklámfilm','videóprodukció','imázsfilm','koncepció','forgatás','vágás'),
 'podcast':('podcastkészítés','stúdió','hang','videó'),
 'stream':('élő közvetítés','konferenci','többkamerás','webinárium','live commerce')
}
for k,terms in expected.items():
    text=norm(' '.join(Page((D/C['routes'][k]['hu'].strip('/')/'index.html').read_text()).main_text)).casefold()
    assert all(t.casefold() in text for t in terms),(k,[t for t in terms if t.casefold() not in text])
for lang,pattern in {'hu':r'termékfotó|termékbevezetés|termékmárka','en':r'product photography|product launch|product brand|product photos','de':r'produktfotografie|produkteinführung|produktlaunch|produktmarke|produktbilder'}.items():
    path=D/C['routes']['brand'][lang].strip('/')/'index.html'
    assert not re.search(pattern,norm(' '.join(Page(path.read_text()).main_text)),re.I),lang
# Legacy handoff remains HTML semantic, not server 301 or restored old booking.
for old,k in [('rovidfilm-keszites','production'),('oneletrajz-cv-fotozas-budapest','portrait'),('rendezvenyfotozas-budapest','event'),('reklam-fotozas-budapest','brand')]:
    src=(D/old/'index.html').read_text()
    assert 'http-equiv="refresh" content="0;url='+C['routes'][k]['hu']+'"' in src and 'href="'+ORIGIN+C['routes'][k]['hu']+'"' in src
for old in ('fotostudio-budapest','fotozas-arak-idopontfoglalas'):
    src=(D/old/'index.html').read_text()
    assert 'noindex,follow' in src and 'http-equiv="refresh"' not in src
art=(D/'muveszi-aktfotozas-budapest/index.html').read_text()
assert 'http-equiv="refresh" content="0;url=https://www.banhalmi.art/hu/exhibitions/ebredes.html"' in art
assert count==24
# Decorative thematic graphics must be present on every localized top-level hero,
# identical for translations of the same route, distinct across different routes.
thematic={}
for lang in LANGS:
    idx=json.loads((D/f'routes-{lang}.json').read_text())
    for r in idx['routes']:
        k=r['key'];src=(D/urlsplit(r['canonical']).path.strip('/')/'index.html').read_text()
        if k=='home':
            assert src.count('data-home-line-art="hero"')==1
            continue
        matches=re.findall(r'<svg class="hs-thematic-backdrop" data-hero-backdrop="([^"]+)"[^>]*>.*?</svg>',src,re.S)
        assert matches==[k],(lang,k,matches)
        raw=re.search(r'<svg class="hs-thematic-backdrop"[^>]*>.*?</svg>',src,re.S).group()
        assert 'aria-hidden="true"' in raw and 'focusable="false"' in raw
        drawing=raw.split('>',1)[1]
        if k in thematic:assert thematic[k]==drawing,(lang,k)
        else:thematic[k]=drawing
assert len(thematic)==14 and len(set(thematic.values()))==14
print('GSC intent parity PASS: 24 localized primary pages, service/name/scope/audience/geography/route/LLM parity, five stages, direct contact and no other service CTA, legacy static handoff and independent ART boundaries.')
