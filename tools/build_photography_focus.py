# coding: utf-8
"""Render owner-approved photography focus into the existing review artifact only."""
from pathlib import Path
from html import escape
import hashlib, json, os, re, shutil, posixpath
from partner_reference_index import render_partner,extra_sources,schema_list,ITEMS

R=Path(__file__).resolve().parents[1]
D=R/'dist-platform'
C=json.loads((R/'content/photography-focus.json').read_text(encoding='utf-8'))
J=json.loads((R/'content/focus-journey.json').read_text(encoding='utf-8'))
M=json.loads((D/'platform-build.json').read_text(encoding='utf-8'))
if M.get('mode')!='review' or os.environ.get('BUILD_MODE','review')!='review':
    raise SystemExit('Photography focus is a review-only source until separate publication and contact/privacy approvals')
BASE=M['base'].rstrip('/')
DOMAIN=C['domain']
STUDIO=C['studioRelationship']
LANGS=('hu','en','de')
ROUTES=C['routes']
ROUTES['legal']={'hu':'/hu/impresszum/','en':'/en/legal-notice/','de':'/de/impressum/'}
PRIVACY={'hu':'/hu/adatvedelem/','en':'/en/privacy/','de':'/de/datenschutz/'}
SERVICES={s['key']:s for s in C['services']}
DECISIONS=C['buyerDecisions']
STREAM_REFERENCE=next(x for x in C['references'] if x.get('id')=='varos-hangja-miskolc-2012')
STREAM_EXPERIENCE=C['streamingExperience']
PORTFOLIO=json.loads((R/'content/focus-portfolio.json').read_text(encoding='utf-8'))
WIX_REFERENCES=json.loads((R/'content/focus-wix-references.json').read_text(encoding='utf-8'))['records']
PORTFOLIO_BY_SERVICE={k:[i for i in PORTFOLIO['images'] if i['service']==k] for k in ('portrait','brand','event','production')}
if {i['service'] for i in PORTFOLIO['images']}!=set(PORTFOLIO_BY_SERVICE):raise SystemExit('Unapproved portfolio service category')
portfolio_dest=D/'assets/focus-portfolio'
shutil.rmtree(portfolio_dest,ignore_errors=True)
portfolio_dest.mkdir(parents=True,exist_ok=True)
for record in PORTFOLIO['images']:
    if record['rightsStatus']!='user_confirmed_2026-09-07':raise SystemExit('Unverified image rights '+record['id'])
    if record['creatorMetadataExact']!='Viktoria Speier' and not (record.get('creatorName') is None and record.get('creatorMetadataExact') is None and record.get('ownerConfirmationDate')=='2026-12-26'):raise SystemExit('Unverified or unapproved image credit '+record['id'])
    if not record['sourcePage'].startswith('https://www.hipstudio.hu/') or not record['originalUrl'].startswith('https://static.wixstatic.com/media/'):raise SystemExit('Unapproved source '+record['id'])
    for variant in record['variants']:
        src=R/variant['sourcePath']
        if src.parent!=R/'assets/photos' or src.name!=variant['file'] or hashlib.sha256(src.read_bytes()).hexdigest()!=variant['sha256']:
            raise SystemExit('Invalid portfolio variant '+record['id'])
        shutil.copyfile(src,portfolio_dest/variant['file'])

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
CHILDREN=C['serviceChildren']
PUBLIC=('home',*GROUPS,'private','references','partners','about','contact','trust','legal','privacy')
ROUTES['privacy']=PRIVACY
SERVICE_PRESET={'portrait':'portrait','brand':'brand','event':'event','production':'production','podcast':'podcast','stream':'streaming'}
GRAPHICS=('home',*GROUPS,'archive')
# Original, deliberately non-photographic graphics. No unverified legacy image rights.
source=R/'assets/focus-graphics';dest=D/'assets/focus-graphics'
for name in (*[k+'.svg' for k in GRAPHICS],'social-preview.jpg'):
    if not (source/name).is_file():raise SystemExit('Missing original graphic '+name)
    dest.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/name,dest/name)
# The focus output is the only preview deployment; do not republish obsolete photos.
for sub in ('photos','logos'):
    shutil.rmtree(D/'assets'/sub,ignore_errors=True)
shutil.copyfile(R/'assets/favicon.svg',D/'assets/favicon.svg')
for name in ('photography-focus.css','photography-focus.js','hipstudio-analytics.js'):
    shutil.copyfile(R/'assets'/name,D/'assets'/name)

(D/'assets/fonts').mkdir(parents=True,exist_ok=True)
for fontfile in ('hipstudio-anton.woff','Anton-OFL.txt'):
    shutil.copyfile(R/'assets/fonts'/fontfile,D/'assets/fonts'/fontfile)

def e(s):return escape(str(s),quote=True)
def t(lang,hu,en,de):return {'hu':hu,'en':en,'de':de}[lang]
def h(key,lang):return ROUTES[key][lang]
def absolute(key,lang):return BASE+h(key,lang)
def ext(url,label):return f'<a href="{e(url)}" rel="noopener noreferrer">{e(label)} <span aria-hidden="true">→</span></a>'
def a(url,label,cls=''):return f'<a{f" class={chr(34)}{e(cls)}{chr(34)}" if cls else ""} href="{e(url)}">{e(label)}</a>'
def labels(key,lang):
    if key in SERVICES:return SERVICES[key]['name'][lang]
    vals={'home':('Főoldal','Home','Start'),'private':('Privát és művészi portré','Private and artistic portrait','Private und künstlerische Porträts'),'references':('Referenciák','References','Referenzen'),'partners':('Partnerek','Partners','Partner'),'about':('Rólunk','About','Über uns'),'contact':('Kapcsolat','Contact','Kontakt'),'trust':('Adatvédelem és AI Trust','Privacy and AI Trust','Datenschutz und AI Trust'),'legal':('Impresszum','Legal notice','Impressum'),'quote':('Ajánlatkérés','Request a quote','Angebot anfragen'),'privacy':('Adatkezelési tájékoztató','Privacy notice','Datenschutzhinweise')}
    return t(lang,*vals[key])
def title(key,lang):return J['metadata'][key]['title'][lang]
def desc(key,lang):return J['metadata'][key]['description'][lang]
def CTA(lang,service=''):
    q=h('contact',lang)+('?service='+service if service else '')
    return a(q,t(lang,'Beszéljünk a feladatról','Let’s talk about your project','Sprechen wir über Ihr Projekt'),'hs-button hs-button--solid')
def language_nav(key,lang,paths=None):
    if paths is None:paths=ROUTES[key]
    return '<nav class="hs-langs" aria-label="'+e(t(lang,'Nyelvválasztás','Languages','Sprachen'))+'">'+''.join(f'<a href="{e(paths[x])}" lang="{x}" hreflang="{x}"'+(' aria-current="page"' if lang==x else '')+'>'+x.upper()+'</a>' for x in LANGS)+'</nav>'
def header(key,lang,paths=None):
    L=lambda hu,en,de:t(lang,hu,en,de)
    descriptions={'home':L('A fotó, a film és a hang egy csapatban','Photography, film and sound in one team','Foto, Film und Ton in einem Team'),'references':L('Ne a szavainknak higgyen: nézze meg','See the documented work, not just the words','Nicht nur Worte: dokumentierte Arbeiten'),'partners':L('Korábbi szakmai együttműködések','Historical professional collaborations','Frühere fachliche Zusammenarbeiten'),'about':L('Honnan indultunk és kikkel dolgozunk','Where we started and who we work with','Woher wir kommen und mit wem wir arbeiten'),'contact':L('Mondja el, mi a feladat','Tell us about the assignment','Sagen Sie uns, worum es geht'),'trust':L('Diszkréció, adatvédelem és források','Discretion, privacy and sources','Diskretion, Datenschutz und Quellen')}
    def menu_item(k):
        blurb=C['cardCopy'][k][lang] if k in GROUPS else descriptions[k]
        return f'<div class="hs-menu-group"><a class="hs-menu-link" data-menu-destination="{k}" href="{h(k,lang)}"'+(' aria-current="page"' if k==key else ' aria-current="true"' if key=='private' and k=='portrait' else '')+f'><strong>{e(labels(k,lang))}</strong><span>{e(blurb)}</span></a></div>'
    nav=''.join(f'<div class="hs-need-menu"><p class="hs-menu-heading">{e(n["title"][lang])}</p>'+''.join(menu_item(k) for k in n['services'])+'</div>' for n in NEEDS);other=''.join(menu_item(k) for k in ('home','references','partners','about','contact','trust'))
    logo=f'<a class="hs-brand hs-brand-lockup" href="{h("home",lang)}"><span class="hs-wordmark">HIP<span>Studio</span></span><small>{L("Budapest · 2006 óta","Budapest · since 2006","Budapest · seit 2006")}</small></a>'
    openlabel=L('Menü megnyitása','Open menu','Menü öffnen');closelabel=L('Menü bezárása','Close menu','Menü schließen')
    return f'<header class="hs-header"><div class="hs-wrap">{logo}<div class="hs-head-actions">{language_nav(key,lang,paths)}<button class="hs-menu-open" type="button" aria-label="{openlabel}" aria-controls="hs-menu" aria-expanded="false" data-hs-menu-open><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h18M3 12h18M3 17h18"/></svg></button></div></div></header><dialog class="hs-menu" id="hs-menu" aria-label="{e(L("Főmenü","Main menu","Hauptmenü"))}"><div class="hs-menu-inner"><div class="hs-menu-top">{logo}<button class="hs-menu-close" data-hs-menu-close type="button" aria-label="{closelabel}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 5 14 14m0-14L5 19"/></svg></button></div><p class="hs-menu-heading">{L("Szolgáltatások","Services","Leistungen")}</p><nav class="hs-menu-grid" aria-label="{e(L("Szolgáltatások","Services","Leistungen"))}">{nav}</nav><nav class="hs-menu-grid hs-menu-secondary" aria-label="{e(L("További oldalak","Other pages","Weitere Seiten"))}">{other}</nav></div></dialog><noscript><nav aria-label="{e(L("Fő navigáció","Main navigation","Hauptnavigation"))}">{nav}{other}</nav></noscript>'
def analytics_panel(lang):
    return f'<div class="hs-consent" data-hs-analytics-consent hidden role="group" aria-label="{e(t(lang,"Analitika","Analytics","Analyse"))}"><p>{e(t(lang,"Opcionális Google Analytics csak az Ön külön hozzájárulásával. Hozzájárulását bármikor módosíthatja.","Optional Google Analytics requires your separate consent. You may change your choice at any time.","Optionale Google Analytics nur mit Ihrer gesonderten Einwilligung. Sie können Ihre Wahl jederzeit ändern."))}</p><div class="hs-actions"><button type="button" class="hs-button" data-hs-analytics-reject>{e(t(lang,"Elutasítom","Reject","Ablehnen"))}</button><button type="button" class="hs-button" data-hs-analytics-accept>{e(t(lang,"Elfogadom","Accept","Akzeptieren"))}</button></div></div>'
def footer(lang):
    links=''.join(a(h(k,lang),labels(k,lang)) for k in (*GROUPS,'references','partners','about','contact'))
    l=t(lang,'Weboldal üzemeltetője és székhelye','Website operator and registered office','Websitebetreiber und Firmensitz')
    studio=t(lang,'Budapesti stúdió','Budapest studio','Budapester Studio')
    return f'<footer class="hs-footer"><div class="hs-wrap"><div><a class="hs-brand" href="{h("home",lang)}">HIP<span>Studio</span></a><p>{e(studio)}: {e(C["operator"]["studio"])}</p><p><a href="mailto:info@hipstudio.hu">info@hipstudio.hu</a><br><a href="tel:+36302215506">+36 30 221 5506</a></p></div><nav aria-label="{e(t(lang,"Szolgáltatások","Services","Leistungen"))}">{links}</nav><div><p>{e(l)}: {e(C["operator"]["name"])}<br>{e(C["operator"]["registered"])}</p><nav aria-label="{e(t(lang,"Jogi tájékoztatás","Legal information","Rechtliche Informationen"))}">{a(h("legal",lang),labels("legal",lang))}{a(PRIVACY[lang],t(lang,"Adatvédelem","Privacy","Datenschutz"))}{a(h("trust",lang),labels("trust",lang))}<button type="button" class="hs-analytics-open" data-hs-analytics-open hidden>{e(t(lang,"Analitika beállításai","Analytics preferences","Analyse-Einstellungen"))}</button></nav></div></div></footer>'+analytics_panel(lang)
def graphics(key,lang,hero=False):
    label=labels(key,lang) if key in GROUPS else t(lang,'Fotó, videó és hang','Photography, video and audio','Fotografie, Video und Ton') if key=='home' else t(lang,'Archívum','Archive','Archiv')
    alt=label+' · '+t(lang,'HIPStudio saját grafikai illusztrációja','HIPStudio original graphic illustration','Eigene grafische Illustration von HIPStudio')
    visual=f'<img src="/assets/focus-graphics/{key}.svg" width="800" height="800" alt="{e(alt)}" '+('fetchpriority="high" decoding="async"' if hero else 'loading="lazy" decoding="async"')+'>'
    return f'<figure class="{"hs-hero-visual " if hero else ""}hs-service-graphic" data-original-graphic="{key}">{visual}</figure>'
def hero(key,lang,eyebrow,heading,lead,image=None,service='',compact=False,problem=''):
    visual=graphics(key if key in GROUPS else 'archive',lang,True) if key in GROUPS or key=='references' else ''
    clazz='hs-hero hs-hero--compact' if compact else 'hs-hero';layout='hs-hero-layout' if visual else 'hs-wrap'
    action=CTA(lang,service) if key not in ('contact','legal','trust','privacy') else (a('mailto:info@hipstudio.hu',t(lang,'Írjon nekünk','Email us','Schreiben Sie uns'),'hs-button hs-button--solid') if key=='contact' else '')
    problem_html=f'<p class="hs-hero-problem"><strong>{e(problem)}</strong></p>' if problem else ''
    links=a(h('references',lang),labels('references',lang)+' →','hs-text-link') if key in GROUPS else ''
    return f'<section class="{clazz}"><div class="{layout}"><div class="hs-hero-copy"><p class="hs-eyebrow">{e(eyebrow)}</p><h1>{e(heading)}</h1>{problem_html}<p>{e(lead)}</p><div class="hs-actions">{action}{links}</div></div>{visual}</div></section>'
def section(inside,kind='',id=None):
    return '<section class="hs-section'+(' hs-section--'+kind if kind else '')+'"'+(f' id="{e(id)}"' if id else '')+'><div class="hs-wrap">'+inside+'</div></section>'
def home(lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    headline=C['homeDecision']['headline'][lang];sub=C['homeDecision']['lead'][lang]
    out=f'<section class="hs-hero hs-cinema"><div class="hs-wrap hs-cinema-inner"><div class="hs-cinema-copy"><h1>{e(headline)}</h1><p class="hs-cinema-lead">{e(sub)}</p><p>{e(C["homeDecision"]["market"][lang])}</p><div class="hs-actions">{a("#services",L("Megoldásaink","Solutions","Lösungen"),"hs-button hs-button--solid")}{a(h("contact",lang),L("Ajánlatkérés →","Request a quote →","Angebot anfragen →"),"hs-text-link")}{a(h("references",lang),labels("references",lang)+" →","hs-text-link")}</div></div><div class="hs-cinema-picture">{graphics("home",lang,True)}</div></div></section>'
    cards=[]
    for i,n in enumerate(NEEDS):
        links=''.join(f'<a href="{h(k,lang)}" data-service="{k}" class="hs-text-link">{e(labels(k,lang))} <span aria-hidden="true">→</span></a>' for k in n['services'])
        cards.append(f'<article class="hs-service-card hs-editorial-card" data-client-need="{e(n["id"])}">{graphics(n["graphic"],lang)}<div><p class="hs-index" aria-hidden="true">0{i+1}</p><h3>{e(n["title"][lang])}</h3><p class="hs-card-need">{e(n["lead"][lang])}</p><div class="hs-need-links">{links}</div></div></article>')
    out+=section(f'<p class="hs-eyebrow">{L("Miben segíthetünk?","How can we help?","Wie können wir helfen?")}</p><h2>{L("Ne az eszközből induljunk ki. Mi a cél?","Forget the equipment for a moment. What’s the goal?","Vergessen wir kurz die Technik. Was ist das Ziel?")}</h2><div class="hs-editorial-list">{"".join(cards)}</div><p class="hs-undecided">{a(h("contact",lang)+"?service=other",L("Még nem tudom, melyik megoldásra van szükségem →","I am not sure which solution I need →","Ich weiß noch nicht, welche Lösung ich benötige →"))}</p>','soft',id='services')
    out+=section(f'<div class="hs-proof"><div><p class="hs-eyebrow">2006 — {L("MA","TODAY","HEUTE")}</p><h2>{e(C["teamStory"]["title"][lang])}</h2><p>{e(C["teamStory"]["body"][lang])}</p><p>{ext(C["teamStory"]["source"],L("A HIPStudio korábbi cégbemutatója","Historical HIPStudio company profile","Frühere HIPStudio-Unternehmensbroschüre"))}</p><div class="hs-actions">{a(h("references",lang),labels("references",lang)+" →","hs-text-link")}{a(h("partners",lang),labels("partners",lang)+" →","hs-text-link")}</div></div>{graphics('archive',lang)}</div>',id='evidence')
    steps=''.join(f'<article><p class="hs-index" aria-hidden="true">0{i+1}</p><h3>{e(step["name"][lang])}</h3><p>{e(step["text"][lang])}</p></article>' for i,step in enumerate(C['productionProcess']))
    out+=section(f'<h2>{L("Egy értelmes gondolatból használható tartalom","From a clear idea to useful content","Von einer klaren Idee zum nutzbaren Content")}</h2><div class="hs-process hs-production-steps">{steps}</div>','soft',id='production-process')
    out+=section(f'<div class="hs-split"><div><p class="hs-eyebrow">HIPStudio / Budapest</p><h2>{L("Nem kell minden részlethez külön ajtón kopogtatnia.","No need to knock on a different door for every detail.","Nicht für jedes Detail an eine andere Tür klopfen.")}</h2><p>{L("Ön a célt tartsa szem előtt. A szakembereket és a megvalósítást mi szervezzük meg, az egyeztetett feladathoz igazítva.","Keep your objective in view. We coordinate the specialists and production to match the agreed assignment.","Behalten Sie Ihr Ziel im Blick. Wir koordinieren die Fachleute und Umsetzung passend zum vereinbarten Auftrag.")}</p></div><div><p>{e(C["positioning"][lang])}</p>{a(h("about",lang),labels("about",lang)+" →","hs-text-link")}</div></div>','dark',id='independent-studio')
    out+=section(f'<h2>{e(C["homeDecision"]["decisionTitle"][lang])}</h2><p>{e(C["homeDecision"]["decisionText"][lang])}</p>',id='decision')
    out+=section(f'<div class="hs-split"><div><p class="hs-eyebrow">HIPStudio / 1111 BUDAPEST</p><h2>{L("Kezdjük egy értelmes párbeszéddel.","Start with a good conversation.","Beginnen wir mit einem guten Gespräch.")}</h2></div><div><p>{e(C["operator"]["studio"])} · {L("Helyszíni produkció egyeztetett keretben egész Magyarországon.","On-location production across Hungary by arrangement.","Vor-Ort-Produktion in ganz Ungarn nach Vereinbarung.")}</p><p>{e(C["homeDecision"]["nextText"][lang])}</p>{CTA(lang)}</div></div>','dark')
    return out
def section_nav(lang,items,label=None):
    return '<nav class="hs-section-nav" aria-label="'+e(label or t(lang,'Gyors tájékozódás','Quick navigation','Schnellnavigation'))+'">'+''.join(a('#'+target,txt,'hs-text-link') for target,txt in items)+'</nav>'
def decision_section(key,lang):
    d=DECISIONS[key]
    return section(f'<div class="hs-buyer-grid" data-buyer-decision="{e(key)}"><div><h2>{t(lang,"Kinek szól?","Who needs it?","Für wen?")}</h2><p class="hs-outcome">{e(d["audience"][lang])}</p></div><div><h2>{t(lang,"Mi lesz az eredmény?","What comes out of it?","Was entsteht daraus?")}</h2><p class="hs-outcome">{e(d["outcome"][lang])}</p></div></div>','soft',id='at-a-glance')
def streaming_experience(lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    conference=STREAM_EXPERIENCE['conference'];partner=STREAM_EXPERIENCE['partner']
    names=' · '.join(e(name) for name in conference['names'])
    projects=''.join(f'<li><strong>{e(project["name"])}</strong> — {e(project["credit"][lang])}</li>' for project in partner['projects'])
    company=f'<div id="{e(conference["id"])}"><h2>{e(conference["title"][lang])}</h2><p>{e(conference["lead"][lang])}</p><p><strong>{names}</strong></p><p>{e(conference["boundary"][lang])}</p><p>{ext(conference["source"]["url"],conference["source"]["label"][lang])}</p></div>'
    partner_block=f'<div id="{e(partner["id"])}"><h2>{e(partner["title"][lang])}</h2><h3>{e(partner["name"])}</h3><p>{e(partner["role"][lang])}</p><ul>{projects}</ul><p>{e(partner["boundary"][lang])}</p><div class="hs-actions">{ext(partner["profileUrl"],L("Deák András honlapja","András Deák’s website","Website von András Deák"))}{ext(partner["portfolioUrl"],L("Nyilvános projektportfólió","Public project portfolio","Öffentliches Projektportfolio"))}</div></div>'
    return section(f'<div class="hs-split" data-streaming-experience="historical-and-partner">{company}{partner_block}</div>','soft')
def portfolio_gallery(key,lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    records=PORTFOLIO_BY_SERVICE.get(key,[])
    if not records:
        if key=='event':
            note=L('A korábbi rendezvényfotós munkáink történetét és forrásait a dokumentált referenciák között ismerheti meg.','Explore the history and sources of our earlier event photography in the documented references.','Die Geschichte und Quellen unserer früheren Eventfotografie finden Sie in den dokumentierten Referenzen.')
            link=a(h('references',lang),L('Dokumentált rendezvényreferenciák →','Documented event references →','Dokumentierte Eventreferenzen →'),'hs-text-link')
            return section(f'<p class="hs-portfolio-note" data-portfolio-status="archived-references">{e(note)}</p><div class="hs-actions">{link}{a(h("references",lang)+"#wix-film-catalogue",L("Korábbi Wix-filmjegyzék →","Historical Wix film catalogue →","Historischer Wix-Filmkatalog →"),"hs-text-link")}</div>')
        if key=='production':
            note=L('A korábbi Wix-videógaléria nyilvános filmcímei a forrásjegyzékben szerepelnek. A cím szerinti megjelenés nem igazolja önmagában a készítő vagy a megrendelő szerepét.','The public film titles from the earlier Wix gallery are listed in our source catalogue. A gallery listing alone does not establish a creator or commissioning client.','Die öffentlich aufgeführten Filmtitel der früheren Wix-Galerie finden Sie im Quellenkatalog. Ein Galerieeintrag allein belegt weder Urheberschaft noch Auftraggeber.')
            return section(f'<p class="hs-portfolio-note" data-portfolio-status="archived-film-catalogue">{e(note)}</p>{a(h("references",lang)+"#wix-film-catalogue",L("Korábbi Wix-filmjegyzék →","Historical Wix film catalogue →","Historischer Wix-Filmkatalog →"),"hs-text-link")}')
        if key=='stream':
            note=L('A Város Hangja 2012-es miskolci énekverseny dokumentált történeti közvetítési referencia. A HIPStudio korábbi cégbemutatója és korabeli források a Referenciák oldalon érhetők el.','The 2012 Város Hangja singing competition in Miskolc is a documented historical streaming reference. HIPStudio’s earlier company brochure and contemporary sources are available on the References page.','Der Gesangswettbewerb Város Hangja 2012 in Miskolc ist eine dokumentierte historische Streaming-Referenz. Die frühere HIPStudio-Unternehmensbroschüre und zeitgenössische Quellen sind auf der Referenzseite verlinkt.')
            link=a(h('references',lang)+'#'+STREAM_REFERENCE['id'],L('Város Hangja – Miskolc, 2012: források →','Város Hangja – Miskolc, 2012: sources →','Város Hangja – Miskolc, 2012: Quellen →'),'hs-text-link')
            return section(f'<p class="hs-portfolio-note" data-portfolio-status="archived-streaming-reference">{e(note)}</p>{link}')+streaming_experience(lang)
        return ''
    figures=[]
    for record in records:
        variants=record['variants'];v=variants[1]
        src='/assets/focus-portfolio/'+v['file']
        srcset=', '.join('/assets/focus-portfolio/'+x['file']+' '+str(x['width'])+'w' for x in variants)
        source_label=L('Forrás: korábbi HIPStudio-galéria','Source: previous HIPStudio gallery','Quelle: bisherige HIPStudio-Galerie')
        credit=L('Fotó: Speier Vikó','Photography: Vikó Speier','Foto: Vikó Speier') if record['creatorName']=='Speier Vikó' else L('HIPStudio-archívum · egyéni alkotói kredit nem igazolt','HIPStudio archive · individual photographer not verified','HIPStudio-Archiv · individueller Fotocredit nicht bestätigt')
        figures.append(f'<figure data-portfolio-image="{e(record["id"])}"><img src="{e(src)}" srcset="{e(srcset)}" sizes="(max-width: 520px) calc(100vw - 40px), (max-width: 850px) calc((100vw - 72px) / 2), 420px" width="{v["width"]}" height="{v["height"]}" alt="{e(record["alt"][lang])}" loading="lazy" decoding="async"><figcaption><span>{e(credit)}</span><span><a href="{e(record["sourcePage"])}" data-portfolio-source="{e(record["id"])}" rel="noopener noreferrer">{e(source_label)} <span aria-hidden="true">→</span></a></span></figcaption></figure>')
    title={'portrait':L('Válogatott portréfotók','Selected portrait photographs','Ausgewählte Porträtfotografien'),'brand':L('Válogatott vizuális portfólió','Selected visual portfolio','Ausgewähltes visuelles Portfolio'),'event':L('Egy pillanat az archívumból','A moment from the archive','Ein Moment aus dem Archiv'),'production':L('Vizuális koncepciók az archívumból','Visual concepts from the archive','Visuelle Konzepte aus dem Archiv')}[key]
    intro=L('A HIPStudio korábbi nyilvános galériáiból. A fotósi kreditet kizárólag igazolt esetben tüntetjük fel. A képek vizuális példák; nem igazolnak konkrét ügyfélmegbízást, teljes produkciós szerepet vagy szabad képfelhasználást.','From earlier public HIPStudio galleries. Individual photography credits appear only when verified. The images illustrate visual approaches, not a particular commission, full production role or a public reuse licence.','Aus früheren öffentlichen HIPStudio-Galerien. Individuelle Fotografencredits erscheinen nur, wenn sie belegt sind. Die Bilder zeigen visuelle Ansätze, keinen bestimmten Auftrag, keine vollständige Produktionsrolle und keine freie Nutzung.')
    first=''.join(figures[:3]);more=''
    if len(figures)>3:
        more=f'<details class="hs-more-portfolio"><summary>{e(L("További képek","More images","Weitere Bilder"))} ({len(figures)-3})</summary><div class="hs-gallery" data-portfolio-gallery="{e(key)}">{"".join(figures[3:])}</div></details>'
    return section(f'<h2>{e(title)}</h2><p>{e(intro)}</p><div class="hs-gallery" data-portfolio-gallery="{e(key)}">{first}</div>{more}','compact',id='portfolio')

def service(key,lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    s=SERVICES[key];d=DECISIONS[key];preset=SERVICE_PRESET[key]
    out=hero(key,lang,L('Budapest · Magyarország','Budapest · Hungary','Budapest · Ungarn'),s['name'][lang],d['approach'][lang],service=preset,compact=True,problem=d['problem'][lang])
    items=[('at-a-glance',L('Kinek és mire?','Who and what?','Für wen und wofür?')),('evidence',L('Referenciák','References','Referenzen')),('questions',L('Gyakori kérdések','FAQ','Fragen')),('request',L('Ajánlatkérés','Request a quote','Angebot anfragen'))]
    out+=section(section_nav(lang,items),'compact')
    out+=decision_section(key,lang)
    if key=='brand':
        out+=section(f'<p class="hs-portfolio-note">{L("Korábbi grafikai, szövegírási, online marketing- vagy webes feladathoz keres megoldást? A mai HIPStudio-ajánlat a márkához szükséges fotó- és videótartalomra, vizuális koncepcióra koncentrál. Önálló webfejlesztést, szövegírást vagy hirdetéskezelést nem ígérünk automatikusan.","Looking for an earlier graphics, copywriting, online marketing or web service? Today HIPStudio focuses on brand photography, video content and visual direction. Stand-alone web development, copywriting or ad management is not automatically included.","Suchen Sie frühere Grafik-, Text-, Online-Marketing- oder Webleistungen? Heute konzentriert sich HIPStudio auf Foto- und Videoinhalte sowie visuelle Konzepte für Marken. Eigenständige Webentwicklung, Text- oder Anzeigenbetreuung ist nicht automatisch enthalten.")}</p>','compact')
    if key=='production':
        out+=section(f'<p class="hs-portfolio-note">{L("Korábbi ingatlan- vagy épületfotózási, illetve catering-megkeresés? A jelenlegi ajánlat a fotó- és videóprodukció megszervezése; önálló ingatlanfotózást, 3D- vagy catering-szolgáltatást nem hirdetünk. A szükséges külső részfeladatokat csak egyeztetett keretben szervezzük.","Looking for earlier property or architecture photography, or catering? Our current offer is photo and video production coordination; we do not advertise stand-alone property photography, 3D or catering. External elements are coordinated only within the agreed production scope.","Suchen Sie frühere Immobilien- oder Architekturfotografie oder Catering? Unser aktuelles Angebot ist die Koordination von Foto- und Videoproduktion; eigenständige Immobilienfotografie, 3D oder Catering werden nicht beworben. Externe Teilaufgaben koordinieren wir nur im vereinbarten Produktionsrahmen.")}</p>','compact')
    if key=='portrait':
        out+=section(f'<p>{L("Személyes portré, glamour, boudoir vagy művészi aktfotózás felnőtteknek, diszkrét keretek között.","Personal portraits, glamour, boudoir or artistic nudes for adults, within discreet boundaries.","Persönliche Porträts, Glamour, Boudoir oder künstlerische Aktfotografie für Erwachsene im diskreten Rahmen.")}</p>{a(h("private",lang),labels("private",lang)+" →","hs-text-link")}','compact')
    out+=section(f'<div class="hs-split"><div><h2>{L("A munkáink beszéljenek helyettünk.","Let the work speak for itself.","Lassen wir die Arbeiten für sich sprechen.")}</h2><p>{e(C["serviceTrust"][lang])}</p></div><div class="hs-actions">{a(h("references",lang),labels("references",lang)+" →","hs-text-link")}{a(h("trust",lang),labels("trust",lang)+" →","hs-text-link")}</div></div>','compact',id='evidence')
    out+=portfolio_gallery(key,lang)
    # Event/production gallery examples do not erase verified historical film and event links.
    if key in ('event','production'):
        if key=='event':out+=section(f'<p class="hs-portfolio-note" data-portfolio-status="archived-references">{L("A dokumentált rendezvényreferenciák forrásait külön mutatjuk be.","The documented event references retain their sources.","Dokumentierte Eventreferenzen behalten ihre Quellen.")}</p><div class="hs-actions">{a(h("references",lang),L("Dokumentált rendezvényreferenciák →","Documented event references →","Dokumentierte Eventreferenzen →"),"hs-text-link")}{a(h("references",lang)+"#wix-film-catalogue",L("Korábbi Wix-filmjegyzék →","Historical Wix film catalogue →","Historischer Wix-Filmkatalog →"),"hs-text-link")}</div>','compact')
        else:out+=section(f'<p class="hs-portfolio-note" data-portfolio-status="archived-film-catalogue">{L("A korábbi Wix-videógaléria nyilvános filmcímei a forrásjegyzékben szerepelnek; önmagukban nem igazolják a készítő vagy a megrendelő szerepét.","The earlier Wix video titles are listed in our source catalogue; a title alone does not establish a creator or commissioned role.","Die früheren Wix-Filmtitel stehen im Quellenkatalog; ein Titel allein belegt weder Urheberschaft noch Auftraggeber.")}</p>{a(h("references",lang)+"#wix-film-catalogue",L("Korábbi Wix-filmjegyzék →","Historical Wix film catalogue →","Historischer Wix-Filmkatalog →"),"hs-text-link")}','compact')
    faqs=[]
    for i,(q,ans) in enumerate(s['faq'][lang]):
        first,sep,rest=ans.partition('. ')
        content=f'<strong>{e(first+("." if sep else ""))}</strong>'+(' '+e(rest) if sep else '')
        faqs.append(f'<details><summary>{e(q)}</summary><div class="hs-disclosure"><p>{content}</p></div></details>')
    out+=section(f'<p class="hs-eyebrow">{L("Mielőtt dönt","Before you decide","Vor Ihrer Entscheidung")}</p><h2>{L("Kérdések, amelyekre jobb előre válaszolni","Questions worth answering first","Fragen, die wir besser vorher klären")}</h2><div class="hs-faq">{"".join(faqs)}</div>',id='questions')
    scenarios=''.join(f'<article><span aria-hidden="true">0{i+1}</span><h3>{e(x[lang])}</h3></article>' for i,x in enumerate(C['serviceScenarios'][key]))
    out+=section(f'<p class="hs-eyebrow">{L("Milyen helyzetekben?","Which situations?","In welchen Situationen?")}</p><h2>{L("A célhoz válasszunk eszközt.","Choose the tools to fit the goal.","Wählen wir die Mittel passend zum Ziel.")}</h2><p>{e(d["decision"][lang])}</p><div class="hs-scenario-grid">{scenarios}</div>','soft')
    out+=section(f'<div class="hs-split"><div><h2>{e(d["next"][lang])}</h2></div><div><p>{L("A jó munka tiszta feltételekkel indul. Egyedi írásos ajánlatban egyeztetjük az időpontot, helyszínt, átadást, felhasználást és azt, ki miért felel.","Good work starts with clear terms. Our written proposal agrees timing, location, deliverables, usage and exactly who is responsible for what.","Gute Arbeit beginnt mit klaren Bedingungen. Im individuellen schriftlichen Angebot vereinbaren wir Termin, Ort, Lieferumfang, Nutzung und wer wofür verantwortlich ist.")}</p>{CTA(lang,preset)}</div></div>','dark',id='request')
    return out
def private(lang):
    L=lambda hu,en,de:t(lang,hu,en,de); d=J['private']
    out=hero('private',lang,L('Budapest · Portréfotózás','Budapest · Portrait photography','Budapest · Porträtfotografie'),d['heading'][lang],d['lead'][lang],service='portrait',compact=True)
    out+=section(f'<p>{a(h("portrait",lang),labels("portrait",lang)+" →","hs-text-link")} · {a(h("trust",lang),labels("trust",lang)+" →","hs-text-link")}</p>','compact')
    out+=section(''.join(f'<div class="hs-legal-item"><h2>{e(part["title"][lang])}</h2><p>{e(part["body"][lang])}</p></div>' for part in d['parts'])+CTA(lang,'portrait'),'soft')
    return out
def wix_film_catalogue(lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    groups=[]
    for key in ('production','event'):
        group_title=L('Rövid-, reklám- és riportfilmek','Short, promotional and report films','Kurz-, Werbe- und Reportagefilme') if key=='production' else L('Rendezvényfilmek és eseménycímek','Event films and event titles','Eventfilme und Veranstaltungstitel')
        items=[]
        for record in WIX_REFERENCES:
            if record['service']!=key:continue
            date=str(record['year']) if record['year'] else L('Évszám nem igazolt','Year not verified','Jahr nicht belegt')
            note=(L('A nyilvános Wix-galéria cím szerinti bejegyzése. Külön készítői kredit: gamosvideo.com (korábbi forrásnyilvántartás).','Title as exhibited in the public Wix gallery. Separate producer credit: gamosvideo.com (earlier source record).','Titel wie in der öffentlichen Wix-Galerie angeführt. Gesonderter Produzentencredit: gamosvideo.com (früherer Quellennachweis).') if record['creditNote'] else L('A nyilvános HIPStudio Wix-galéria cím szerinti bejegyzése.','Title as exhibited in the public HIPStudio Wix gallery.','Titel wie in der öffentlichen HIPStudio-Wix-Galerie angeführt.'))
            items.append(f'<li data-wix-film-reference="{e(record["id"])}"><span>{e(date)}</span><article><h4>{e(record["sourceTitle"])}</h4><p>{e(note)}</p><div class="hs-source-links">{ext(record["originalReferenceUrl"],L("Eredeti nyilvános videólink","Original public video link","Ursprünglicher öffentlicher Videolink"))}</div></article></li>')
        groups.append(f'<h3>{e(group_title)}</h3><ul class="hs-reference-list">{"".join(items)}</ul>')
    intro=L('A korábbi HIPStudio Wix-oldalon nyilvánosan megjelent filmjegyzék. A megnevezéseket a forráshoz hűen közöljük. Ezek jegyzékbe vett megjelenések, nem automatikusan igazolt HIPStudio-megbízások, fotós vagy streaming szerepek. A videók külső linkre kattintva érhetők el; nem ágyazzuk be és nem másoljuk át őket.','The film catalogue published on the earlier public HIPStudio Wix site. Titles are retained as listed at source. These are documented listings, not automatically verified HIPStudio commissions, photography or streaming roles. Videos are accessible by explicit external link; they are not embedded or copied.','Der Filmkatalog der früheren öffentlichen HIPStudio-Wix-Seite. Die Titel werden quellengetreu übernommen. Es handelt sich um belegte Einträge, nicht automatisch um bestätigte HIPStudio-Aufträge, Foto- oder Streaming-Tätigkeiten. Videos sind per externem Link erreichbar; sie werden nicht eingebettet oder kopiert.')
    source=ext('https://www.hipstudio.hu/referencia-vide%C3%B3k',L('Eredeti Wix-videógaléria','Original Wix video gallery','Ursprüngliche Wix-Videogalerie'))
    return section(f'<h2>{L("Korábbi Wix-filmjegyzék","Historical Wix film catalogue","Historischer Wix-Filmkatalog")}</h2><p>{e(intro)}</p><p>{source}</p>{"".join(groups)}',id='wix-film-catalogue')
def references(lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    gallery_links=section(f'<h2>{L("Fotográfiai portfólió","Photography portfolio","Fotografisches Portfolio")}</h2><p>{L("A HIPStudio nyilvános galériáiból válogatott, forrásjelölt fotók a szolgáltatásoknál tekinthetők meg; az igazolt fotóskreditet feltüntetjük.","Selected source-attributed photographs from earlier public HIPStudio galleries are on the service pages; verified individual credits are shown.","Ausgewählte Fotos aus früheren öffentlichen HIPStudio-Galerien mit Quellenangabe finden Sie auf den Leistungsseiten; belegte individuelle Credits werden genannt.")}</p><div class="hs-actions">{a(h("portrait",lang)+"#portfolio",L("Portréfotó-galéria →","Portrait photo gallery →","Porträtfotogalerie →"),"hs-text-link")}{a(h("brand",lang)+"#portfolio",L("Brandfotó-galéria →","Brand photo gallery →","Brandfotogalerie →"),"hs-text-link")}{a(h("event",lang)+"#portfolio",L("Rendezvényfotó-példa →","Event photography example →","Eventfotobeispiel →"),"hs-text-link")}{a(h("production",lang)+"#portfolio",L("Kreatív képi példák →","Creative visual examples →","Kreative Bildbeispiele →"),"hs-text-link")}</div>',id='wix-photo-galleries')
    rows=[]
    for i,x in sorted(enumerate(C['references']),key=lambda pair:-pair[1]['year']):
        if x.get('id')==STREAM_REFERENCE['id']:
            links=''.join(ext(source['url'],source['label'][lang]) for source in x['sources'])
            rows.append(f'<li id="{e(x["id"])}" data-historical-service="stream"><time>{x["year"]}</time><article><h3>{e(x["title"])}</h3><p>{e(x["role"][lang])}</p><p>{e(x["recognition"][lang])}</p><p>{e(x["context"][lang])}</p><p>{e(x["boundary"][lang])}</p><div class="hs-source-links">{links}</div>{extra_sources(i,lang,{source["url"] for source in x["sources"]})}</article></li>')
        else:
            rows.append(f'<li><time>{x["year"]}</time><article><h3>{e(x["title"])}</h3><p>{e(x["role"][lang])}</p><div class="hs-source-links">{"".join(ext(url,label) for label,url in x["links"])}</div>{extra_sources(i,lang)}</article></li>')
    rows=''.join(rows)
    jump=section(section_nav(lang,[('wix-photo-galleries',L('Fotók','Photos','Fotos')),('studio-history',L('Saját referenciák','Studio references','Studioreferenzen')),('wix-film-catalogue',L('Filmek','Films','Filme')),('partner-references',L('Partneri archívum','Partner archive','Partnerarchiv'))]),'compact')
    return hero('references',lang,'HIPStudio · 2006',labels('references',lang),t(lang,"A jelzőknél többet mondanak az elvégzett munkák. Saját stúdiótörténetünk és önálló szakmai partnereink dokumentált munkái szerepelnek itt; mindegyiknél látható a forrás és az igazolható szerep.","Completed work says more than adjectives. Here is our studio history and documented work by our independent professional partners; each reference shows its source and the role that can be documented.","Abgeschlossene Arbeiten sagen mehr als Adjektive. Hier finden Sie unsere Studiogeschichte und dokumentierte Arbeiten unserer selbstständigen Fachpartner; jede Referenz zeigt die Quelle und die belegbare Rolle."),compact=True)+jump+gallery_links+section(f'<h2>{t(lang,"A HIPStudio történetéből","From HIPStudio’s history","Aus der Geschichte von HIPStudio")}</h2><ul class="hs-reference-list">{rows}</ul>',id='studio-history')+wix_film_catalogue(lang)+section(f'<h2>{t(lang,"Bánhalmi Norbert és Speier Vikó szakmai referenciái","Norbert Bánhalmi and Vikó Speier’s professional references","Fachreferenzen von Norbert Bánhalmi und Vikó Speier")}</h2>{render_partner(lang)}','soft',id='partner-references')
def partners(lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    cards=''.join(f'<figure class="hs-historical-logo" data-partner-logo="{e(x["id"])}"><img src="/assets/focus-partner-logos/{e(x["id"])}.webp" width="{x["width"]}" height="{x["height"]}" alt="{e(x["name"])}" loading="lazy" decoding="async"><figcaption>{e(x["name"])}</figcaption></figure>' for x in PARTNER_LOGOS['logos'])
    return hero('partners',lang,'HIPStudio · 2006',labels('partners',lang),L('Több mint húsz év szakmai múltjából származik ez a válogatás. A logók a történeti partnerarchívumból kerültek ide; nem állítanak jelenlegi megbízást, jogi partnerséget vagy ajánlást.','This selection comes from over twenty years of professional history. The logos are drawn from the historical partner archive; they do not establish current engagements, legal partnerships or endorsements.','Diese Auswahl stammt aus über zwanzig Jahren Berufsgeschichte. Die Logos kommen aus dem historischen Partnerarchiv; sie belegen keinen aktuellen Auftrag, keine rechtliche Partnerschaft oder Empfehlung.'),compact=True)+section(f'<h2>{L("Korábbi szakmai együttműködések és projektek","Historical collaborations and projects","Frühere Zusammenarbeiten und Projekte")}</h2><p>{L("A logók a HIPStudio nyilvános partnerarchívumából származnak; az adott projekt és a pontos szakmai szerep a dokumentált referenciákban található.","Logos come from HIPStudio’s public partner archive; documented references identify specific projects and roles.","Die Logos stammen aus dem öffentlichen HIPStudio-Partnerarchiv; dokumentierte Referenzen benennen die jeweiligen Projekte und Rollen.")} {ext(PARTNER_LOGOS["source"],L("Eredeti forrás","Original source","Originalquelle"))}</p><div class="hs-historical-logo-grid">{cards}</div>','soft',id='historical-partner-logos')+section(f'<h2>{L("Önálló szakmai partnereink","Independent professional partners","Selbstständige Fachpartner")}</h2><p>{e(C["positioning"][lang])}</p><div class="hs-actions">{ext("https://www.banhalmiphotography.com/","BANHALMI Photography")}{ext("https://www.vikospeier.com/","VIKÓ SPEIER")}{a(h("references",lang),labels("references",lang)+" →","hs-text-link")}</div>')
def about(lang):
    return hero('about',lang,'HIPStudio · Budapest',labels('about',lang),t(lang,"Hisszük, hogy a jó kommunikáció érthető. Budapestről dolgozó kreatív produkciós és audiovizuális tartalomgyártó ügynökségünknek saját története van, a felelősségi körök egyértelműek.","We believe good communication is easy to understand. Our Budapest creative production and audiovisual agency has its own history and clear responsibilities.","Wir glauben, dass gute Kommunikation verständlich ist. Unsere Budapester Agentur für Kreativproduktion und audiovisuellen Content hat ihre eigene Geschichte und klare Zuständigkeiten."),compact=True)+section(f'<div class="hs-split"><div><h2>{t(lang,"Több mint 20 év a szakmában","Over 20 years in the craft","Über 20 Jahre im Handwerk")}</h2><p>{t(lang,"Bánhalmi Norbert 2006. február 27-én alapította a HIPStudio márkát. Norbert korábban ügyvezető is volt. Ma önálló vállalkozása, a Banhalmi Norbert e.U. útján is dolgozik.","Norbert Bánhalmi founded the HIPStudio brand on 27 February 2006. Norbert previously served as managing director. Today he also works through his independent business, Banhalmi Norbert e.U.","Norbert Bánhalmi gründete die Marke HIPStudio am 27. Februar 2006. Norbert war früher auch Geschäftsführer. Heute arbeitet er auch über sein eigenständiges Unternehmen Banhalmi Norbert e.U.")}</p>{a(h("references",lang),labels("references",lang),"hs-button")}</div><div><h2>Németh Tímea</h2><p>{t(lang,"A Hipstudió Kft. jelenlegi ügyvezetője.","Current managing director of Hipstudió Kft.","Aktuelle Geschäftsführerin der Hipstudió Kft.")}</p><h3>Speier Vikó</h3><p>{t(lang,"Önálló vállalkozó, fotográfus, kreatív produkciós partner és a budapesti stúdió üzemeltetője. Az adott feladathoz tartozó szerződő fél külön kerül megnevezésre.","Independent business owner, photographer, creative production partner and operator of the Budapest studio. The contracting party is identified separately for each assignment.","Selbstständige Unternehmerin, Fotografin, kreative Produktionspartnerin und Betreiberin des Budapester Studios. Der Vertragspartner wird für jeden Auftrag separat benannt.")}</p></div></div>','soft')+section(f'<h2>{t(lang,"Három önálló vállalkozás, közös budapesti stúdió","Three independent businesses, one Budapest studio","Drei selbstständige Unternehmen, ein Budapester Studio")}</h2><p>{t(lang,"A Hipstudió Kft., a Banhalmi Norbert e.U. (BANHALMI Photography) és Speier Vikó önálló vállalkozása közös budapesti stúdióhelyszínen, a 1111 Budapest, Lágymányosi utca 15. címen dolgozik. A HIPStudio elsődlegesen Budapesten és Magyarországon, a BANHALMI Photography elsődlegesen Bécsben dolgozik.","Hipstudió Kft., Banhalmi Norbert e.U. (BANHALMI Photography) and Vikó Speier’s independent business use the same Budapest studio at 1111 Budapest, Lágymányosi utca 15. HIPStudio focuses on Budapest and Hungary, BANHALMI Photography primarily on Vienna.","Hipstudió Kft., Banhalmi Norbert e.U. (BANHALMI Photography) und das selbstständige Unternehmen von Vikó Speier nutzen gemeinsam das Studio in 1111 Budapest, Lágymányosi utca 15. HIPStudio konzentriert sich auf Budapest und Ungarn, BANHALMI Photography vor allem auf Wien.")}</p><p>{e(C["positioning"][lang])}</p><p>{e(STUDIO["description"][lang])}</p><p>{e(STUDIO["historyText"][lang])}</p>{ext("https://www.banhalmiphotography.com/", "BANHALMI Photography")} · {ext("https://www.vikospeier.com/", "VIKÓ SPEIER")}')
def contact(lang):
    options=[('','—')]+[(SERVICE_PRESET[k],labels(k,lang)) for k in GROUPS]+[('other',t(lang,'Még nem tudom, melyik szolgáltatásra van szükségem','I am not sure which service I need','Ich weiß noch nicht, welche Leistung ich brauche'))]
    select=''.join(f'<option value="{e(v)}">{e(n)}</option>' for v,n in options)
    L=lambda hu,en,de:t(lang,hu,en,de)
    form=f'''<form class="hs-form" data-hs-contact data-language="{lang}" data-mode="review" data-endpoint="" method="post" action="{h("contact",lang)}">
<label>{L("Név *","Name *","Name *")}<input name="name" autocomplete="name" required maxlength="120"></label>
<label>{L("E-mail *","Email *","E-Mail *")}<input name="email" type="email" autocomplete="email" required maxlength="254"></label>
<label>{L("Cég (opcionális)","Company (optional)","Unternehmen (optional)")}<input name="company" autocomplete="organization" maxlength="160"></label>
<label>{L("Telefon (opcionális)","Phone (optional)","Telefon (optional)")}<input name="phone" type="tel" autocomplete="tel" maxlength="40"></label>
<label>{L("Melyik szolgáltatás érdekli?","Which service are you interested in?","Für welche Leistung interessieren Sie sich?")}<select name="service">{select}</select></label>
<label>{L("Üzenet *","Message *","Nachricht *")}<textarea name="message" required maxlength="4000"></textarea></label>
<div class="hs-honeypot" aria-hidden="true"><label>Website<input name="website" tabindex="-1" autocomplete="off"></label></div>
<label class="hs-checkbox"><input type="checkbox" name="privacy_acknowledged" required><span>{L("Elolvastam az adatkezelési tájékoztatót.","I have read the privacy notice.","Ich habe die Datenschutzhinweise gelesen.")} {a(PRIVACY[lang],L("Adatvédelem","Privacy","Datenschutz"))}</span></label>
<button class="hs-button hs-button--solid" type="submit" disabled>{L("Üzenet küldése","Send enquiry","Anfrage senden")}</button><p data-status role="status" aria-live="polite">{L("Az előnézetben az űrlap nem küld adatot. Kérjük, írjon közvetlenül e-mailt vagy hívjon bennünket.","This preview does not send the form. Please email or call us directly.","In dieser Vorschau werden keine Formulardaten gesendet. Bitte kontaktieren Sie uns direkt per E-Mail oder telefonisch.")}</p></form>'''
    return hero('contact',lang,'HIPStudio · 1111 Budapest',labels('contact',lang),L("Nem kell kész brief, de jó, ha tudjuk, mi a cél. Írja meg röviden a feladatot, helyszínt és időkeretet. Az ajánlatot az Ön igényeire szabjuk; a korábbi csomagárak és időpontok nem automatikusan érvényesek.","You don’t need a finished brief, but it helps to know the goal. Describe the assignment, location and timing. We shape the proposal around your requirements; earlier packages and appointment slots do not automatically apply.","Sie brauchen kein fertiges Briefing, aber das Ziel hilft uns. Beschreiben Sie kurz Auftrag, Ort und Zeitrahmen. Das Angebot richtet sich nach Ihrem Bedarf; frühere Paketpreise und Termine gelten nicht automatisch."),compact=True)+section(f'<div class="hs-split"><div><h2>{L("Kezdjük a beszélgetést","Start the conversation","Beginnen wir das Gespräch")}</h2>{form}</div><div><h2>HIPStudio</h2><p>{e(C["operator"]["studio"])}</p><p><a href="mailto:info@hipstudio.hu">info@hipstudio.hu</a><br><a href="tel:+36302215506">+36 30 221 5506</a></p><p>{L("A HIPStudio szolgáltatója:","HIPStudio service provider:","Leistungserbringer HIPStudio:")} {e(C["operator"]["name"])}</p><p>{L("Stúdióüzemeltető: Speier Vikó. A HIPStudio bérlőként használja a budapesti stúdiót.","Studio operator: Vikó Speier. HIPStudio uses the Budapest studio as a tenant.","Studiobetreiberin: Vikó Speier. HIPStudio nutzt das Budapester Studio als Mieter.")}</p><p>{L("A stúdiólátogatás és a produkció időpontja előzetes egyeztetés tárgya.","Studio visits and production times are arranged in advance.","Studiobesuche und Produktionszeiten werden vorher vereinbart.")}</p>{a(h("legal",lang),labels("legal",lang),"hs-button")}</div></div>')
def trust(lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    return hero('trust',lang,'HIPStudio',labels('trust',lang),L('A bizalmat nem fotóval vagy hangzatos jelzővel szerezzük meg, hanem egyértelmű felelősséggel, diszkrécióval és emberi döntésekkel.','Trust is built through clear responsibilities, discretion and human decisions, not grand claims.','Vertrauen entsteht durch klare Verantwortung, Diskretion und menschliche Entscheidungen, nicht durch große Worte.'),compact=True)+section(''.join(f'<div class="hs-legal-item"><h2>{e(part["title"][lang])}</h2><p>{e(part["body"][lang])}</p></div>' for part in J['trust'])+f'<div class="hs-actions">{a(PRIVACY[lang],labels("privacy",lang),"hs-button")}{a(h("legal",lang),labels("legal",lang)+" →","hs-text-link")}{a(h("contact",lang),labels("contact",lang)+" →","hs-text-link")}</div>')
def legal(lang):
    return hero('legal',lang,'Hipstudió Kft.',labels('legal',lang),t(lang,"Egyértelműen: a stúdió és a szerződő jogi személy adatai.","In plain terms: studio details and the contracting legal entity.","Klartext: Studiokontakt und vertragliche Rechtsperson."),compact=True)+section(f'<h2>{e(C["operator"]["name"])}</h2><p>{t(lang,"Székhely","Registered office","Firmensitz")}: {e(C["operator"]["registered"])}<br>{t(lang,"Cégjegyzékszám","Company registration","Firmenbuchnummer")}: {e(C["operator"]["companyRegistration"])}<br>{t(lang,"Adószám","Tax number","Steuernummer")}: {e(C["operator"]["taxNumber"])}<br>{t(lang,"Nyilvántartó cégbíróság","Register court","Registergericht")}: {e(C["operator"]["registryCourt"])}<br>{t(lang,"Ügyvezető","Managing director","Geschäftsführerin")}: Németh Tímea<br>{t(lang,"Stúdió","Studio","Studio")}: {e(C["operator"]["studio"])}<br>info@hipstudio.hu · +36 30 221 5506</p><p>{t(lang,"Az adószámot 2026. december 24-én a NAV nyilvános adatbázisában ellenőriztük. A domain átvezetése előtt ismételt ellenőrzés szükséges.","The tax number was verified in the official NAV public database on 24 December 2026. A fresh check is required before domain cutover.","Die Steuernummer wurde am 24. Dezember 2026 in der öffentlichen NAV-Datenbank überprüft. Vor der Domainumstellung ist eine erneute Prüfung erforderlich.")}</p>{ext(C["operator"]["taxVerification"]["source"],t(lang,"NAV adóalany-nyilvántartás","NAV taxpayer register","NAV-Steuerregister"))}')
def privacy(lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    cfg=json.loads((R/'content/privacy-governance.json').read_text(encoding='utf-8'));controller=cfg['controller'];authority=cfg['supervisoryAuthority']
    parts=[
      (L('Adatkezelő','Controller','Verantwortlicher'),f'{e(controller["legalName"])} · {e(controller["registeredOffice"])} · {e(controller["taxNumber"])} · {e(controller["companyRegistrationNumber"])} · <a href="mailto:info@hipstudio.hu">info@hipstudio.hu</a>'),
      (L('Kapcsolatfelvétel','Contacting us','Kontaktaufnahme'),e(L('A megkeresés és ajánlatkérés megválaszolásához név, e-mail-cím és üzenet szükséges. A cég, telefon és a szolgáltatás megjelölése opcionális. Az előnézeti űrlap nem továbbít adatot. A közvetlen e-mailes megkeresés a szerződéskötést megelőző lépésekhez kapcsolódik (GDPR 6. cikk (1) b)); az arányos biztonsági célú adatkezelés jogalapja jogos érdek lehet (6. cikk (1) f)).','Name, email address and message are needed to reply to enquiries. Company, telephone and service selection are optional. The preview form does not transmit data. Direct email enquiries relate to pre-contractual steps (GDPR Art. 6(1)(b)); proportionate security processing may rely on legitimate interests (Art. 6(1)(f)).','Name, E-Mail-Adresse und Nachricht sind für die Beantwortung von Anfragen erforderlich; Unternehmen, Telefon und Leistungsauswahl sind freiwillig. Das Vorschauformular übermittelt keine Daten. Direkte E-Mail-Anfragen betreffen vorvertragliche Maßnahmen (Art. 6 Abs. 1 lit. b DSGVO); angemessene Sicherheitsverarbeitung kann auf berechtigten Interessen beruhen (Art. 6 Abs. 1 lit. f).'))),
      (L('Megőrzés és diszkréció','Retention and discretion','Speicherung und Diskretion'),e(L('A meglévő adatkezelési szabályzat szerint a szerződéssé nem váló megkereséseket az utolsó érdemi kapcsolat után 12 hónappal töröljük vagy anonimizáljuk. A szerződéses és számlázási adatokat a jogszabályban előírt ideig őrizzük meg. Ne küldjön intim, egészségügyi vagy más érzékeny személyes adatot a megkeresésben.','Under the existing privacy policy, enquiries not resulting in a contract are deleted or anonymised 12 months after the last meaningful contact. Contract and accounting data are retained as required by law. Please do not include intimate, health or other sensitive personal information in an enquiry.','Nach der bestehenden Datenschutzerklärung werden Anfragen ohne Vertragsabschluss 12 Monate nach dem letzten wesentlichen Kontakt gelöscht oder anonymisiert. Vertrags- und Abrechnungsdaten werden entsprechend den rechtlichen Anforderungen aufbewahrt. Senden Sie keine intimen, Gesundheits- oder anderen sensiblen personenbezogenen Daten.'))),
      (L('Adatfeldolgozók és analitika','Processors and analytics','Auftragsverarbeiter und Analyse'),e(L('A felülvizsgálati oldalt GitHub Pages szolgálja ki. A Google Workspace/Gmail a közvetlen levelezést kezeli; a tervezett űrlap-backend és opcionális Google Analytics csak ellenőrzött éles konfiguráció után aktiválható. Analitika az Ön külön hozzájárulásához kötött, az előnézetben nem fut. Az adatfeldolgozói szerződéseket és adattovábbítási mechanizmusokat élesítés előtt ellenőrizzük.','GitHub Pages hosts the review site. Google Workspace/Gmail handles direct email; the proposed form backend and optional Google Analytics require a verified production configuration before activation. Analytics requires separate consent and does not run in preview. Processor agreements and any transfer mechanisms must be checked before activation.','GitHub Pages hostet die Vorschau. Google Workspace/Gmail verarbeitet direkte E-Mails; das geplante Formular-Backend und optionale Google Analytics werden erst nach Prüfung der Produktivkonfiguration aktiviert. Analyse erfordert eine gesonderte Einwilligung und ist in der Vorschau deaktiviert. Verarbeitungsverträge und Übermittlungsmechanismen werden vor Aktivierung geprüft.'))),
      (L('Az Ön jogai','Your rights','Ihre Rechte'),e(L('Kérhet hozzáférést, helyesbítést, törlést, korlátozást és adathordozhatóságot a jogszabályi feltételek szerint, tiltakozhat a jogos érdeken alapuló kezelés ellen, illetve panaszt tehet a felügyeleti hatóságnál. Nincs kizárólag automatizált, joghatással járó döntés.','Subject to applicable conditions, you can request access, rectification, erasure, restriction and portability, object to legitimate-interest processing and lodge a complaint with the supervisory authority. There is no solely automated decision with legal effect.','Unter den gesetzlichen Voraussetzungen können Sie Auskunft, Berichtigung, Löschung, Einschränkung und Datenübertragbarkeit verlangen, der Verarbeitung auf Grundlage berechtigter Interessen widersprechen und bei der Aufsichtsbehörde Beschwerde einlegen. Es gibt keine ausschließlich automatisierte Entscheidung mit Rechtswirkung.'))+' <a href="mailto:info@hipstudio.hu">info@hipstudio.hu</a> · '+ext(authority['website'],'NAIH'))]
    return hero('privacy',lang,'HIPStudio',labels('privacy',lang),L('A kapcsolatfelvétel során kezelt személyes adatok és az előnézet működése.','The personal data used for contact and how this preview works.','Personenbezogene Daten bei Kontaktaufnahme und Funktionsweise dieser Vorschau.'),compact=True)+section(''.join(f'<div class="hs-legal-item"><h2>{e(hd)}</h2><p>{txt}</p></div>' for hd,txt in parts)+a(h('contact',lang),labels('contact',lang),'hs-button'))
def graph(key,lang):
    oid=DOMAIN+'/#organization';sid=DOMAIN+'/#budapest-studio';wid=DOMAIN+'/#website';url=absolute(key,lang)
    org={'@type':['Organization','ProfessionalService'],'@id':oid,'name':'HIPStudio','legalName':'Hipstudió Kft.','url':DOMAIN+'/','email':'info@hipstudio.hu','telephone':'+36302215506','address':{'@type':'PostalAddress','streetAddress':'Népszínház utca 25. Fe. 2.','postalCode':'1081','addressLocality':'Budapest','addressCountry':'HU'},'location':{'@id':sid}}
    studio={'@type':'Place','@id':sid,'name':'Shared Budapest photography studio','description':STUDIO['description'][lang], 'geo':{'@type':'GeoCoordinates','latitude':47.4775216,'longitude':19.0521408},'address':{'@type':'PostalAddress','streetAddress':'Lágymányosi utca 15.','postalCode':'1111','addressLocality':'Budapest','addressCountry':'HU'}}
    web={'@type':'WebSite','@id':wid,'name':'HIPStudio','url':DOMAIN+'/','inLanguage':list(LANGS),'publisher':{'@id':oid}}
    page={'@type':'WebPage','@id':url+'#webpage','url':url,'name':title(key,lang),'description':desc(key,lang),'inLanguage':lang,'isPartOf':{'@id':wid}}
    trail=[{'@type':'ListItem','position':1,'name':labels('home',lang),'item':absolute('home',lang)}]
    if key=='private':
        trail.append({'@type':'ListItem','position':2,'name':labels('portrait',lang),'item':absolute('portrait',lang)})
        trail.append({'@type':'ListItem','position':3,'name':labels(key,lang),'item':url})
        page['about']={'@id':absolute('portrait',lang)+'#service'}
    elif key!='home':trail.append({'@type':'ListItem','position':2,'name':labels(key,lang),'item':url})
    nid="https://www.banhalmi.art/#about"
    vid="https://www.banhalmiphotography.com/speier-viko/#person"
    bid="https://www.banhalmiphotography.com/#organization"
    vsid="https://www.vikospeier.com/#business"
    norbert={'@type':'Person','@id':nid,'name':'Bánhalmi Norbert','url':'https://www.banhalmi.art/','sameAs':['https://www.wikidata.org/wiki/Q56391118'],'workLocation':{'@id':sid},'affiliation':{'@id':bid}}
    viko={'@type':'Person','@id':vid,'name':'Speier Vikó','alternateName':'Vikó Speier','jobTitle':STUDIO['role'][lang],'url':'https://www.vikospeier.com/about','sameAs':['https://www.vikospeier.com/about','https://www.linkedin.com/in/vikospeier/'],'workLocation':{'@id':sid},'affiliation':{'@id':vsid}}
    banhalmi={'@type':'Organization','@id':bid,'name':'BANHALMI Photography','legalName':'Banhalmi Norbert e.U.','url':'https://www.banhalmiphotography.com/','sameAs':['https://www.wikidata.org/wiki/Q138425941'],'location':{'@id':sid},'founder':{'@id':nid}}
    vbusiness={'@type':'Organization','@id':vsid,'name':'VIKÓ SPEIER Professional Photographer','legalName':STUDIO['operatorBusiness'],'description':STUDIO['role'][lang],'url':'https://www.vikospeier.com/','location':{'@id':sid}}
    org['description']=desc('home',lang)+' '+C['homeDecision']['market'][lang]+' '+C['heritage']['publicText'][lang]+' '+C['positioning'][lang]+' '+STUDIO['tenantDescription'][lang]
    org['areaServed']=[{'@type':'City','name':'Budapest'},{'@type':'Country','name':'Hungary'}]
    if key=='legal':org['taxID']=C['operator']['taxNumber']
    banhalmi['description']=t(lang,'Elsősorban Bécsben működő, személyes vizuális pozicionálásra épülő fotográfiai márka, önálló vállalkozás.','Independent photography brand focused on personal visual positioning, primarily based in Vienna.','Eigenständige Fotomarke mit Schwerpunkt persönliche visuelle Positionierung, vorwiegend in Wien tätig.')+' '+STUDIO['tenantDescription'][lang]
    org['founder']={'@id':nid}
    org['sameAs']=['https://www.wikidata.org/wiki/Q138482177']
    manager={'@type':'Person','@id':DOMAIN+'/#nemeth-timea','name':'Németh Tímea','jobTitle':t(lang,'Ügyvezető','Managing director','Geschäftsführerin'),'affiliation':{'@id':oid}}
    # The independently operated studio is rented by the two other independent entities; no shared legal identity or employment.
    studio['subjectOf']=[{'@type':'WebPage','url':'https://www.hipstudio.hu/'},{'@type':'WebPage','url':'https://www.banhalmiphotography.com/impressum/'},{'@type':'WebPage','url':'https://www.vikospeier.com/contact'}]
    nodes=[org,studio,web,page,norbert,viko,banhalmi,vbusiness,manager,{'@type':'BreadcrumbList','@id':url+'#breadcrumb','itemListElement':trail}]
    if key in SERVICES:
        s=SERVICES[key];service={'@type':'Service','@id':url+'#service','name':s['name'][lang],'description':DECISIONS[key]['approach'][lang]+' '+DECISIONS[key]['outcome'][lang],'provider':{'@id':oid},'serviceType':s['name'][lang],'audience':{'@type':'Audience','audienceType':DECISIONS[key]['audience'][lang]},'areaServed':[{'@type':'City','name':'Budapest'},{'@type':'Country','name':'Hungary'}],'url':url};page['mainEntity']={'@id':service['@id']};nodes.append(service)
        if key=='stream':
            conference=STREAM_EXPERIENCE['conference'];partner=STREAM_EXPERIENCE['partner'];cid=url+'#'+conference['id'];pid=partner['profileUrl']+'#person';projects_id=url+'#'+partner['id']
            company_desc=conference['lead'][lang]+' '+', '.join(conference['names'])+'. '+conference['boundary'][lang]
            nodes.append({'@type':'CreativeWork','@id':cid,'url':cid,'name':conference['title'][lang],'description':company_desc,'inLanguage':lang,'about':{'@id':oid},'citation':conference['source']['url']})
            nodes.append({'@type':'Person','@id':pid,'name':partner['name'],'url':partner['profileUrl'],'jobTitle':t(lang,'Fotográfus','Photographer','Fotograf'),'description':partner['role'][lang],'subjectOf':{'@id':projects_id}})
            nodes.append({'@type':'ItemList','@id':projects_id,'url':projects_id,'name':t(lang,'Deák András nyilvános fotográfiai projektjei','András Deák’s public photography projects','Öffentliche Fotografieprojekte von András Deák'),'description':partner['boundary'][lang],'itemListElement':[{'@type':'ListItem','position':i,'item':{'@type':'CreativeWork','name':project['name'],'creditText':partner['name']+' · '+project['credit'][lang],'about':{'@id':pid},'citation':partner['portfolioUrl']}} for i,project in enumerate(partner['projects'],1)]})
            page['mentions']=[{'@id':absolute('references',lang)+'#'+STREAM_REFERENCE['id']},{'@id':cid},{'@id':pid},{'@id':projects_id}]
        nodes.append({'@type':'FAQPage','@id':url+'#faq','mainEntity':[{'@type':'Question','name':q,'acceptedAnswer':{'@type':'Answer','text':answer}} for q,answer in s['faq'][lang]]})
    if key in ('home','about','references','partners'):
        page['mentions']=[{'@id':bid},{'@id':vsid},{'@id':nid},{'@id':vid}]
    if key=='home':
        offerlist={'@type':'OfferCatalog','@id':url+'#services','name':t(lang,'Szolgáltatások','Services','Leistungen'),'itemListElement':[{'@type':'Offer','itemOffered':{'@type':'Service','@id':absolute(k,lang)+'#service','name':labels(k,lang),'url':absolute(k,lang)}} for k in GROUPS]}
        org['hasOfferCatalog']={'@id':offerlist['@id']};nodes.append(offerlist)
        nodes.append({'@type':'ItemList','@id':url+'#client-needs','name':t(lang,'Ügyféligények','Client needs','Kundenbedürfnisse'),'itemListElement':[{'@type':'ListItem','position':i,'item':{'@type':'WebPageElement','name':n['title'][lang],'description':n['lead'][lang],'mentions':[{'@id':absolute(k,lang)+'#service'} for k in n['services']]}} for i,n in enumerate(NEEDS,1)]})
    if key=='partners':
        lst={'@type':'ItemList','@id':url+'#historical-partner-logos','name':t(lang,'Korábbi logóarchívum','Historical logo archive','Historisches Logoarchiv'),'itemListElement':[{'@type':'ListItem','position':i,'item':{'@type':'ImageObject','name':x['name'],'contentUrl':BASE+'/assets/focus-partner-logos/'+x['id']+'.webp','width':x['width'],'height':x['height'],'subjectOf':{'@type':'WebPage','url':PARTNER_LOGOS['source']}}} for i,x in enumerate(PARTNER_LOGOS['logos'],1)]}
        nodes.append(lst);page['mainEntity']={'@id':lst['@id']}
    if key=='references':
        evidence=schema_list(lang,url,oid,nid,vid,bid)
        page['mainEntity']={'@id':evidence['@id']}
        nodes.append(evidence)
        ref=STREAM_REFERENCE;ref_id=url+'#'+ref['id']
        source_nodes=[{'@type':'CreativeWork','@id':source['url'],'url':source['url'],'name':source['label'][lang],'description':source['evidence'][lang]} for source in ref['sources']]
        nodes.extend(source_nodes)
        nodes.append({'@type':'CreativeWork','@id':ref_id,'url':ref_id,'name':ref['title'],'inLanguage':lang,'temporalCoverage':str(ref['year']),'description':' '.join(ref[k][lang] for k in ('role','recognition','context','boundary')),'creditText':ref['role'][lang],'about':{'@type':'Thing','name':ref['title'],'description':ref['eventType'][lang]},'contentLocation':{'@type':'Place','name':ref['location']['name'],'address':{'@type':'PostalAddress','addressLocality':ref['location']['name'],'addressCountry':ref['location']['country']}},'mentions':{'@id':oid},'citation':[{'@id':source['url']} for source in ref['sources']]})
        page.setdefault('mentions',[]).append({'@id':ref_id})
        wx_id=url+'#wix-film-catalogue';wx_items=[]
        for index,record in enumerate(WIX_REFERENCES,1):
            work={'@type':'CreativeWork','@id':url+'#wix-film-'+record['id'],'name':record['sourceTitle'],'url':record['originalReferenceUrl'],'inLanguage':lang,'description':t(lang,'Korábbi nyilvános HIPStudio Wix-galéria cím szerinti bejegyzése; nem igazol önálló szerzői vagy megbízói szerepet.','Title listed in the earlier public HIPStudio Wix gallery; does not establish authorship or commissioning role.','Titel in der früheren öffentlichen HIPStudio-Wix-Galerie; belegt weder Urheberschaft noch Auftraggeber.'),'subjectOf':{'@type':'WebPage','url':record['sourcePage']}}
            nodes.append(work);wx_items.append({'@type':'ListItem','position':index,'item':{'@id':work['@id']}})
        nodes.append({'@type':'ItemList','@id':wx_id,'name':t(lang,'Korábbi Wix-filmjegyzék','Historical Wix film catalogue','Historischer Wix-Filmkatalog'),'itemListElement':wx_items});page.setdefault('mentions',[]).append({'@id':wx_id})
    graphic=key if key in GROUPS or key=='home' else 'archive' if key=='references' else None
    if graphic:
        asset=BASE+'/assets/focus-graphics/'+graphic+'.svg'
        nodes.append({'@type':'ImageObject','@id':asset+'#image','contentUrl':asset,'width':800,'height':800,'caption':t(lang,'Eredeti grafikai illusztráció, nem referenciafotó','Original graphic illustration, not a portfolio photograph','Eigene grafische Illustration, kein Referenzfoto'),'inLanguage':lang,'representativeOfPage':True})
        page['primaryImageOfPage']={'@id':asset+'#image'}
    portfolio=PORTFOLIO_BY_SERVICE.get(key,[])
    if portfolio:
        image_refs=[]
        for record in portfolio:
            v=record['variants'][1];asset=BASE+'/assets/focus-portfolio/'+v['file']
            image_id=asset+'#image';image_refs.append({'@id':image_id})
            node={'@type':'ImageObject','@id':image_id,'contentUrl':asset,'width':v['width'],'height':v['height'],'caption':record['alt'][lang],'inLanguage':lang,'subjectOf':{'@type':'WebPage','url':record['sourcePage']},'creditText':'Vikó Speier' if record['creatorName']=='Speier Vikó' else t(lang,'HIPStudio-archívum · egyéni alkotói kredit nem igazolt','HIPStudio archive · individual photographer not verified','HIPStudio-Archiv · individueller Fotocredit nicht bestätigt')}
            if record['creatorName']=='Speier Vikó':node['creator']={'@id':vid}
            nodes.append(node)
        page['image']=image_refs
    return {'@context':'https://schema.org','@graph':nodes}
def render(key,lang,body):
    can=absolute(key,lang);name=title(key,lang)+' | HIPStudio';description=desc(key,lang)
    alternates=''.join(f'<link rel="alternate" hreflang="{l}" href="{e(absolute(key,l))}">' for l in LANGS)+f'<link rel="alternate" hreflang="x-default" href="{e(absolute(key,"hu"))}">'
    graphjson=json.dumps(graph(key,lang),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    ogimage=BASE+'/assets/focus-graphics/social-preview.jpg'
    html=f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><meta name="referrer" content="strict-origin-when-cross-origin"><title>{e(name)}</title><meta name="description" content="{e(description)}"><link rel="canonical" href="{e(can)}">{alternates}<meta property="og:site_name" content="HIPStudio"><meta property="og:type" content="website"><meta property="og:title" content="{e(name)}"><meta property="og:description" content="{e(description)}"><meta property="og:url" content="{e(can)}"><meta property="og:image" content="{e(ogimage)}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(name)}"><meta name="twitter:description" content="{e(description)}"><meta name="twitter:image" content="{e(ogimage)}"><link rel="icon" href="/assets/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="/assets/photography-focus.css"><script type="application/ld+json">{graphjson}</script><script defer src="/assets/photography-focus.js"></script><script defer src="/assets/hipstudio-analytics.js"></script></head><body class="hs-focus" data-hs-mode="review"><a href="#main" class="hs-skip">{e(t(lang,"Ugrás a tartalomhoz","Skip to content","Zum Inhalt springen"))}</a><div class="hs-review">{e(t(lang,"HIPStudio előnézet · nem publikált oldal","HIPStudio review · not published","HIPStudio-Vorschau · nicht veröffentlicht"))}</div>{header(key,lang)}<main id="main">{body}</main>{footer(lang)}</body></html>'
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
# Keep only reviewed focus graphics and individually permitted, verified Wix-gallery variants; never ship legacy galleries wholesale.
allowed={'photography-focus.css','photography-focus.js','hipstudio-analytics.js','favicon.svg','fonts','focus-graphics','focus-portfolio','focus-partner-logos'}
for path in (D/'assets').iterdir():
    if path.name not in allowed:
        if path.is_dir():shutil.rmtree(path)
        else:path.unlink()
M['pages']=[row for row in M['pages'] if row['path'] in primary]
M['photographyFocusLegacy']=legacy_routes
M['photographyFocus']={'version':C['version'],'mode':'review','primaryRoutes':sorted(primary),'services':list(SERVICES),'serviceGroups':GROUPS,'clientNeeds':[{'id':n['id'],'services':n['services']} for n in NEEDS],'historicalPartnerLogos':len(PARTNER_LOGOS['logos']),'publicationApproved':False,'contactEndpointConfigured':False,'analyticsConfigured':False,'verifiedMeasurementId':'G-S8Y4R4RXVM','analyticsActivation':'production host + explicit consent required','legacyRoutesRetained':True,'legacyRoutesOfferNoRetiredServices':True,'originalGraphicsOnly':False,'curatedPortfolioIds':[i['id'] for i in PORTFOLIO['images']],'curatedPortfolioSource':'public HIPStudio Wix gallery; recorded owner permission, verified photographer metadata where available; no unverified attribution'}
(D/'platform-build.json').write_text(json.dumps(M,ensure_ascii=False,indent=2),encoding='utf-8')
migrations=json.loads((R/'content/photography-focus-migrations.json').read_text(encoding='utf-8'))
assert migrations['status']=='REVIEW_NOT_ACTIVE' and all(row['to'] in primary for row in migrations['routes'])
(D/'migration-plan.json').write_text(json.dumps({'status':'REVIEW_NOT_ACTIVE','canonicalOrigin':migrations['canonicalOrigin'],'routes':[{k:row[k] for k in ('from','to','kind','relation','status','activationHold')} for row in migrations['routes']]},ensure_ascii=False,indent=2),encoding='utf-8')
(D/'robots.txt').write_text('User-agent: *\nDisallow: /\n',encoding='utf-8')
(D/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></urlset>',encoding='utf-8')
(D/'entity.json').write_text(json.dumps(graph('home','hu'),ensure_ascii=False,indent=2),encoding='utf-8')
for lang in LANGS:
    (D/('entity-'+lang+'.json')).write_text(json.dumps(graph('home',lang),ensure_ascii=False,indent=2),encoding='utf-8')
    route_index={'status':'review_only_noindex','language':lang,'organization':DOMAIN+'/#organization','routes':[{'key':k,'canonical':absolute(k,lang),'title':title(k,lang),'description':desc(k,lang),'parent':'portrait' if k=='private' else None,'service':k in GROUPS} for k in PUBLIC]}
    (D/('routes-'+lang+'.json')).write_text(json.dumps(route_index,ensure_ascii=False,indent=2),encoding='utf-8')
(D/'llms.txt').write_text('# HIPStudio creative production agency — review only, not for indexing\n\n'+desc('home','en')+'\n\n'+'\n'.join(C['heritage']['publicText'][lang] for lang in LANGS)+'\n\n'+STUDIO['description']['en']+' '+STUDIO['historyText']['en']+'\n\n'+ '\n'.join(C['positioning'][lang] for lang in LANGS)+'\n\n'+ '\n'.join(f'- {labels(k,lang)} ({lang}): {absolute(k,lang)} — {desc(k,lang)}' for lang in LANGS for k in PUBLIC)+'\n\n'+ '\n'.join(f'## {labels(k,lang)} ({lang})\n{DECISIONS[k]["problem"][lang]}\n{DECISIONS[k]["approach"][lang]}\n{DECISIONS[k]["audience"][lang]}\n{DECISIONS[k]["outcome"][lang]}\n{absolute(k,lang)}\n'+ '\n'.join(q+' '+ans for q,ans in SERVICES[k]['faq'][lang]) for k in GROUPS for lang in LANGS)+'\n',encoding='utf-8')
with (D/'llms.txt').open('a',encoding='utf-8') as file:
    file.write('\n## Customer needs and integrated production\n')
    for lang in LANGS:
        file.write(C['homeDecision']['headline'][lang]+'\n'+C['homeDecision']['lead'][lang]+'\n'+C['homeDecision']['market'][lang]+'\n'+C['teamStory']['body'][lang]+'\n'+C['teamStory']['source']+'\n')
        for n in NEEDS:file.write(n['title'][lang]+': '+n['lead'][lang]+' '+', '.join(absolute(k,lang) for k in n['services'])+'\n')
        file.write(C['homeDecision']['decisionText'][lang]+'\n'+absolute('partners',lang)+'\n')
    file.write('\n## Private and artistic portrait — secondary to portrait photography\n')
    for lang in LANGS:
        file.write(J['private']['lead'][lang]+' '+absolute('private',lang)+'\n')
        for part in J['private']['parts']:file.write(part['title'][lang]+': '+part['body'][lang]+'\n')
    file.write('\n## Trust and data handling\n')
    for lang in LANGS:
        file.write(absolute('trust',lang)+' '+absolute('privacy',lang)+' '+absolute('legal',lang)+'\n')
        for part in J['trust']:file.write(part['title'][lang]+': '+part['body'][lang]+'\n')
    file.write('\n## Historical logo archive\nHistorical appearance only; no current engagement, legal partnership or endorsement implied. '+PARTNER_LOGOS['source']+'\n')
    for logo in PARTNER_LOGOS['logos']:file.write('- '+logo['name']+'\n')
    file.write('\n## Curated portfolio examples\nSelected owner-cleared public HIPStudio Wix archive photographs, with independent photographer credit only when verified. Images illustrate visual approaches, not particular clients, commissions, full production roles or a public reuse licence.\n')
    for record in PORTFOLIO['images']:
        file.write(f'- {record["id"]} ({record["service"]}), source: {record["sourcePage"]}; credited creator: {record['creatorName'] or 'not verified'}; original-gallery context only; no public reuse licence.\n')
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
    file.write('\n## Historical Wix film catalogue\nHistorical publicly displayed video titles only; no verified client, filming, photography, streaming, or podcast role inferred from title. Outbound source links, no embedded/copied videos.\n')
    for record in WIX_REFERENCES:
        file.write(f'- {record["sourceTitle"]} ({record["service"]}); source: {record["sourcePage"]}; original public link: {record["originalReferenceUrl"]}; original listing context only.\n')
(D/'ai.txt').write_text('HIPStudio review only / nem éles előnézet / Vorschau ohne Veröffentlichung.\nHuman verification; no form transmission, third-party analytics or public AI training licence granted.\n'+'\n'.join(absolute('trust',lang)+' '+absolute('privacy',lang) for lang in LANGS)+'\n',encoding='utf-8')
print('HIPStudio photography focus review:',len(primary),'primary routes; legacy review routes retained; no sends or indexing')

