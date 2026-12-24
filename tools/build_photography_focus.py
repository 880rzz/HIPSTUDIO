# coding: utf-8
"""Render owner-approved photography focus into the existing review artifact only."""
from pathlib import Path
from html import escape
import json, os, re, shutil, posixpath
from partner_reference_index import render_partner,extra_sources,schema_list,ITEMS

R=Path(__file__).resolve().parents[1]
D=R/'dist-platform'
C=json.loads((R/'content/photography-focus.json').read_text(encoding='utf-8'))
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
GROUPS=C['serviceGroups']
CHILDREN=C['serviceChildren']
PUBLIC=('home',*SERVICES,'private','references','about','contact','trust','legal')
HERO_IMAGE='commercial-21'
SERVICE_PRESET={'film':'video','podcast':'podcast','stream':'streaming','broadcast':'broadcast','production':'production','event':'event'}
IMG={x['id']:x for x in json.loads((R/'content/images.json').read_text(encoding='utf-8'))}
RIGHTS={x['id']:x for x in json.loads((R/'content/platform-media.json').read_text(encoding='utf-8'))['assets']}
MEDIA=tuple(dict.fromkeys([HERO_IMAGE,'portrait-04','commercial-41','commercial-17','commercial-11','commercial-14',*[v['image'] for v in SERVICES.values() if v['image']],*[a for imgs in C['serviceGalleries'].values() for a in imgs]]))
for id in MEDIA:
    if IMG[id].get('publicationRights')!='user_confirmed_2026-09-07' or RIGHTS[id].get('publicationRights')!='user_confirmed_2026-09-07':
        raise SystemExit('Unapproved photographic asset: '+id)
    for size in (480,960,1440):
        src=R/f'assets/photos/{id}-{size}.webp'
        if not src.is_file(): raise SystemExit('Missing governed local image: '+str(src))
        dst=D/f'assets/photos/{id}-{size}.webp';dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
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
    vals={'home':('Főoldal','Home','Start'),'private':('Privát és művészi portré','Private and artistic portrait','Private und künstlerische Porträts'),'references':('Referenciák','References','Referenzen'),'about':('Rólunk','About','Über uns'),'contact':('Kapcsolat','Contact','Kontakt'),'trust':('Adatvédelem és AI Trust','Privacy and AI Trust','Datenschutz und AI Trust'),'legal':('Impresszum','Legal notice','Impressum'),'quote':('Ajánlatkérés','Request a quote','Angebot anfragen')}
    return t(lang,*vals[key])
def title(key,lang):
    if key=='home':return t(lang,'Fotózás és kreatív produkciós ügynökség Budapesten','Photography and creative production agency in Budapest','Foto- und Kreativproduktionsagentur in Budapest')
    if key=='portrait':return t(lang,'Üzleti, executive és önéletrajzi portréfotózás Budapesten','Business, executive and CV portrait photography in Budapest','Business-, Executive- und Bewerbungsfotografie in Budapest')
    if key=='brand':return t(lang,'Brand-, vállalati és termékfotózás Budapesten','Brand, corporate and product photography in Budapest','Brand-, Unternehmens- und Produktfotografie in Budapest')
    if key=='event':return t(lang,'Céges és rendezvényfotózás Budapesten és Magyarországon','Corporate and event photography in Budapest and Hungary','Firmen- und Eventfotografie in Budapest und Ungarn')
    if key in SERVICES:return labels(key,lang)+' '+t(lang,'Budapest és Magyarország','in Budapest and Hungary','in Budapest und Ungarn')
    if key=='private':return t(lang,'Privát portré és művészi aktfotózás Budapesten','Private portraits and artistic nude photography in Budapest','Private Porträts und künstlerische Aktfotografie in Budapest')
    return labels(key,lang)
def desc(key,lang):
    if key=='home':return t(lang,'HIPStudio: portré-, brand- és rendezvényfotózás, kreatív produkció, podcast és streaming. Önálló budapesti ügynökség, Magyarország egész területén.','HIPStudio: portrait, brand and event photography, creative production, podcast and streaming. Independent Budapest agency working across Hungary.','HIPStudio: Porträt-, Brand- und Eventfotografie, Kreativproduktion, Podcast und Streaming. Eigenständige Budapester Agentur in ganz Ungarn.')
    if key in SERVICES:return DECISIONS[key]['outcome'][lang]+' '+t(lang,'Budapesten és Magyarországon, előzetes egyeztetéssel.','In Budapest and across Hungary by arrangement.','In Budapest und ganz Ungarn nach Vereinbarung.')
    if key=='private':return t(lang,'Privát portré, glamour és művészi aktfotózás Budapesten felnőtteknek, diszkrét, előre egyeztetett keretekkel. Képek publikálása csak külön megállapodással.','Private portraits, glamour and artistic nude photography for adults in Budapest, with discreet, agreed boundaries and separate publication permissions.','Private Porträts, Glamour- und künstlerische Aktfotografie für Erwachsene in Budapest, diskret und nach Vereinbarung. Veröffentlichung nur nach gesonderter Vereinbarung.')
    return t(lang,'A HIPStudio budapesti fotó- és produkciós stúdió szakmai, kapcsolati és dokumentációs információi.','Professional, contact and documentation information for HIPStudio, the Budapest photography and production studio.','Fach-, Kontakt- und Dokumentationsinformationen für HIPStudio, das Foto- und Produktionsstudio in Budapest.')
def CTA(lang,service=''):
    q=h('contact',lang)+('?service='+service if service else '')
    return a(q,t(lang,'Beszéljük meg a feladatot','Discuss your project','Projekt besprechen'),'hs-button hs-button--solid')
def language_nav(key,lang,paths=None):
    if paths is None:paths=ROUTES[key]
    return '<nav class="hs-langs" aria-label="'+e(t(lang,'Nyelvválasztás','Languages','Sprachen'))+'">'+''.join(f'<a href="{e(paths[x])}" lang="{x}" hreflang="{x}"'+(' aria-current="page"' if lang==x else '')+'>'+x.upper()+'</a>' for x in LANGS)+'</nav>'
def header(key,lang,paths=None):
    menu=('home',*GROUPS,'references','about','contact','trust')
    def menu_item(k):
        children=''.join(a(h(ch,lang),labels(ch,lang),'hs-menu-sub') for ch in CHILDREN.get(k,[]))
        link=f'<a class="hs-menu-link" href="{h(k,lang)}"'+(' aria-current="page"' if k==key else '')+f'><strong>{e(labels(k,lang))}</strong><span>{e(SERVICES[k]["tag"][lang] if k in SERVICES else t(lang,"Tájékozódás és elérhetőség","Information and contact","Information und Kontakt"))}</span></a>'
        return f'<div class="hs-menu-group">{link}'+(f'<div class="hs-menu-sublist">{children}</div>' if children else '')+'</div>'
    nav=''.join(menu_item(k) for k in menu)
    logo=f'<a class="hs-brand" href="{h("home",lang)}">HIP<span>Studio</span></a>'
    openlabel=t(lang,'Menü megnyitása','Open menu','Menü öffnen')
    closelabel=t(lang,'Menü bezárása','Close menu','Menü schließen')
    return f'<header class="hs-header"><div class="hs-wrap">{logo}<div class="hs-head-actions">{language_nav(key,lang,paths)}<button class="hs-menu-open" type="button" aria-label="{openlabel}" aria-controls="hs-menu" aria-expanded="false" data-hs-menu-open><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h18M3 12h18M3 17h18"/></svg></button></div></div></header><dialog class="hs-menu" id="hs-menu" aria-label="{e(t(lang,"Főmenü","Main menu","Hauptmenü"))}"><div class="hs-menu-inner"><div class="hs-menu-top">{logo}<button class="hs-menu-close" data-hs-menu-close type="button" aria-label="{closelabel}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 5 14 14m0-14L5 19"/></svg></button></div><nav class="hs-menu-grid" aria-label="{e(t(lang,"Fő navigáció","Main navigation","Hauptnavigation"))}">{nav}</nav></div></dialog><noscript><nav aria-label="{e(t(lang,"Fő navigáció","Main navigation","Hauptnavigation"))}">{nav}</nav></noscript>'
def analytics_panel(lang):
    return f'<div class="hs-consent" data-hs-analytics-consent hidden role="group" aria-label="{e(t(lang,"Analitika","Analytics","Analyse"))}"><p>{e(t(lang,"Opcionális Google Analytics csak az Ön külön hozzájárulásával. Hozzájárulását bármikor módosíthatja.","Optional Google Analytics requires your separate consent. You may change your choice at any time.","Optionale Google Analytics nur mit Ihrer gesonderten Einwilligung. Sie können Ihre Wahl jederzeit ändern."))}</p><div class="hs-actions"><button type="button" class="hs-button" data-hs-analytics-reject>{e(t(lang,"Elutasítom","Reject","Ablehnen"))}</button><button type="button" class="hs-button" data-hs-analytics-accept>{e(t(lang,"Elfogadom","Accept","Akzeptieren"))}</button></div></div>'
def footer(lang):
    links=''.join(a(h(k,lang),labels(k,lang)) for k in (*GROUPS,'references','about','contact'))
    l=t(lang,'Weboldal üzemeltetője és székhelye','Website operator and registered office','Websitebetreiber und Firmensitz')
    studio=t(lang,'Budapesti stúdió','Budapest studio','Budapester Studio')
    return f'<footer class="hs-footer"><div class="hs-wrap"><div><a class="hs-brand" href="{h("home",lang)}">HIP<span>Studio</span></a><p>{e(studio)}: {e(C["operator"]["studio"])}</p><p><a href="mailto:info@hipstudio.hu">info@hipstudio.hu</a><br><a href="tel:+36302215506">+36 30 221 5506</a></p></div><nav aria-label="{e(t(lang,"Szolgáltatások","Services","Leistungen"))}">{links}</nav><div><p>{e(l)}: {e(C["operator"]["name"])}<br>{e(C["operator"]["registered"])}</p><nav aria-label="{e(t(lang,"Jogi tájékoztatás","Legal information","Rechtliche Informationen"))}">{a(h("legal",lang),labels("legal",lang))}{a(PRIVACY[lang],t(lang,"Adatvédelem","Privacy","Datenschutz"))}{a(h("trust",lang),labels("trust",lang))}<button type="button" class="hs-analytics-open" data-hs-analytics-open hidden>{e(t(lang,"Analitika beállításai","Analytics preferences","Analyse-Einstellungen"))}</button></nav></div></div></footer>'+analytics_panel(lang)
def media(id,key,lang,hero=False):
    item=IMG[id];variant=item['variants']['1440']
    src=f'/assets/photos/{id}-1440.webp'
    relroot=posixpath.relpath('/assets/photos',h(key,lang))
    srcset=', '.join(f'{relroot}/{id}-{n}.webp {item["variants"][str(n)]["width"]}w' for n in (480,960,1440))
    alt=e(item['alt'][lang])
    sizes='(max-width:850px) 100vw, 45vw' if hero else '(max-width:850px) 35vw, 24vw'
    img=f'<img src="{src}" srcset="{e(srcset)}" sizes="{sizes}" alt="{alt}" width="{variant["width"]}" height="{variant["height"]}" '+('fetchpriority="high" decoding="async"' if hero else 'loading="lazy" decoding="async"')+'>'
    if hero:return f'<figure class="hs-hero-visual" data-orientation="{"portrait" if variant["height"]>variant["width"] else "landscape"}">{img}<figcaption>{e(t(lang,"HIPStudio portfólió · képminta","HIPStudio portfolio · image example","HIPStudio-Portfolio · Bildbeispiel"))}</figcaption></figure>'
    return '<figure>'+img+'</figure>'
def hero(key,lang,eyebrow,heading,lead,image=None,service='',compact=False,problem=''):
    visual=media(image,key,lang,True) if image else ('<div class="hs-hero-visual hs-abstract-frame hs-abstract-'+key+'" aria-hidden="true"><span>'+('AUDIO / VOICE' if key=='podcast' else 'LIVE / MULTICAM')+'</span><i></i><b>'+('∿' if key=='podcast' else 'LIVE')+'</b></div>' if key in ('podcast','stream') else '')
    clazz='hs-hero hs-hero--compact' if compact else 'hs-hero'
    layout='hs-hero-layout' if visual else 'hs-wrap'
    action=CTA(lang,service) if key not in ('contact','legal','trust') else (a('mailto:info@hipstudio.hu',t(lang,'Írjon nekünk','Email us','Schreiben Sie uns'),'hs-button hs-button--solid') if key=='contact' else '')
    problem_html=f'<p class="hs-hero-problem"><strong>{e(problem)}</strong></p>' if problem else ''
    return f'<section class="{clazz}"><div class="{layout}"><div class="hs-hero-copy"><p class="hs-eyebrow">{e(eyebrow)}</p><div class="hs-rule" aria-hidden="true"></div><h1>{e(heading)}</h1>{problem_html}<p>{e(lead)}</p><div class="hs-actions">{action}</div></div>{visual}</div></section>'
def section(inside,kind='',id=None):
    return '<section class="hs-section'+(' hs-section--'+kind if kind else '')+'"'+(f' id="{e(id)}"' if id else '')+'><div class="hs-wrap">'+inside+'</div></section>'
def home(lang):
    L=lambda hu,en,de:t(lang,hu,en,de)
    headline=C['homeDecision']['headline'][lang]
    sub=C['homeDecision']['lead'][lang]
    out=f'<section class="hs-hero hs-cinema"><div class="hs-wrap hs-cinema-inner"><div class="hs-cinema-copy"><div class="hs-home-wordmark hs-brand">HIP<span>Studio</span></div><p class="hs-eyebrow">{L("Budapest · 2006 óta","Budapest · since 2006","Budapest · seit 2006")}</p><h1>{e(headline)}</h1><p class="hs-cinema-lead">{e(sub)}</p><p>{e(C["homeDecision"]["market"][lang])}</p><div class="hs-actions">{CTA(lang)}{a("#services",L("Szolgáltatások","Services","Leistungen"),"hs-button")}</div></div><div class="hs-cinema-picture">{media(HERO_IMAGE,"home",lang,True)}<div class="hs-frame-label" aria-hidden="true"><span>HIP / 01</span><span>CREATIVE PRODUCTION</span></div></div></div></section>'
    situations=[
        ('portrait',L('Hiteles portrét szeretnék.','I need a credible portrait.','Ich brauche ein glaubwürdiges Porträt.'),L('CV, személyes vagy üzleti bemutatkozás.','CV, personal or business profile.','Lebenslauf, persönliches oder berufliches Profil.')),
        ('brand',L('Egységes képekkel mutatnám be a munkánkat.','I want consistent images to present our work.','Ich möchte unsere Arbeit mit einheitlichen Bildern präsentieren.'),L('Márka, termék és kampány.','Brand, product and campaign.','Marke, Produkt und Kampagne.')),
        ('event',L('Fontos eseményünk lesz.','We have an important event coming up.','Wir planen eine wichtige Veranstaltung.'),L('A lényeges pillanatok képi dokumentációja.','Photographic coverage of the key moments.','Fotografische Dokumentation der wichtigen Momente.')),
        ('production',L('A teljes produkció szervezését átadnám.','I want someone to coordinate the entire production.','Ich möchte die ganze Produktion organisieren lassen.'),L('Helyszín, szereplők, szerződések, stáb, film.','Locations, talent, contracts, crew, film.','Locations, Mitwirkende, Verträge, Team, Film.')),
        ('podcast',L('Rendszeresen szeretnénk megszólalni.','We want to talk to our audience regularly.','Wir möchten regelmäßig unser Publikum erreichen.'),L('Felvétel, szerkesztett podcast és rövid részletek.','Recording, edited podcast and short clips.','Aufnahme, geschnittener Podcast und kurze Ausschnitte.')),
        ('stream',L('Távolról is követhető rendezvényt vagy bemutatót szeretnék.','I want an event or demonstration people can follow remotely.','Ich möchte eine Veranstaltung oder Demo online erlebbar machen.'),L('Élő kép, hang, prezentáció és termékbemutató.','Live picture, sound, presentation and product demo.','Livebild, Ton, Präsentation und Produktdemo.')),
    ]
    needs={k:(q,d) for k,q,d in situations}
    cards=[]
    for i,k in enumerate(GROUPS):
        v=SERVICES[k];children=''.join(a(h(ch,lang),labels(ch,lang),'hs-sub-link') for ch in CHILDREN.get(k,[]));imgid={'portrait':'portrait-12','brand':'commercial-17','event':'commercial-11','production':'commercial-41'}.get(k)
        visual=media(imgid,'home',lang) if imgid else f'<div class="hs-abstract-frame hs-abstract-{k}" aria-hidden="true"><span>{"AUDIO / VOICE" if k=="podcast" else "LIVE / MULTICAM"}</span><i></i><b>{"∿" if k=="podcast" else "LIVE"}</b></div>'
        cards.append(f'<article class="hs-service-card hs-editorial-card"><div><p class="hs-index">0{i+1} / 06</p><h3>{a(h(k,lang),v["name"][lang])}</h3><p class="hs-card-need" data-client-need="{e(k)}">{e(needs[k][0])}</p><p>{e(DECISIONS[k]["outcome"][lang])}</p><div class="hs-sub-links">{children}</div>{a(h(k,lang),L("A szolgáltatás részletei →","Service details →","Leistungsdetails →"),"hs-text-link")}</div>{visual}</article>')
    out+=section(f'<p class="hs-eyebrow">HIPSTUDIO / SERVICES</p><h2>{L("Mire van szüksége?","What do you need?","Was benötigen Sie?")}</h2><div class="hs-editorial-list">{"".join(cards)}</div><p class="hs-undecided">{a(h("contact",lang)+"?service=other",L("Még nem tudom, melyik szolgáltatásra van szükségem →","I am not sure which service I need →","Ich weiß noch nicht, welche Leistung ich brauche →"))}</p>','soft',id='services')
    phases=[(L('Tervezés','Plan','Planung'),L('Cél, közönség, formátum, költségkeret és szereplők.','Objective, audience, format, budget and people.','Ziel, Publikum, Format, Budget und Mitwirkende.')),(L('Megvalósítás','Produce','Produktion'),L('Fotó, film, hang vagy élő műsor, összehangolt stábbal.','Photo, film, sound or a live show with a coordinated crew.','Foto, Film, Ton oder Livesendung mit koordiniertem Team.')),(L('Átadás','Deliver','Übergabe'),L('Egyeztetett változatok, felhasználási jogok és következő lépések.','Agreed versions, usage rights and next steps.','Vereinbarte Versionen, Nutzungsrechte und nächste Schritte.'))]
    out+=section(f'<p class="hs-eyebrow">{L("A produkció menete","The production process","Der Produktionsablauf")}</p><h2>{L("Ne Ön szervezze meg a teljes stábot.","You do not need to organise the entire crew.","Sie müssen nicht das gesamte Team organisieren.")}</h2><div class="hs-process">'+''.join(f'<article><p class="hs-index">0{i+1}</p><h3>{e(title)}</h3><p>{e(txt)}</p></article>' for i,(title,txt) in enumerate(phases))+'</div>'+a(h('production',lang),L('A teljes produkciós szolgáltatás →','Full production coordination →','Gesamte Produktionsorganisation →'),'hs-text-link'))
    out+=section(f'<div class="hs-split"><div><p class="hs-eyebrow">HIPStudio / Budapest</p><h2>{L("Önálló vállalkozások, együttműködő szakemberek.","Independent businesses, collaborating professionals.","Eigenständige Unternehmen, zusammenarbeitende Fachleute.")}</h2></div><div><p>{e(C["positioning"][lang])}</p>{a(h("about",lang),labels("about",lang),"hs-text-link")}</div></div>','dark',id='independent-studio')
    out+=section(f'<div class="hs-proof"><div><p class="hs-eyebrow">2006 — {L("MA","TODAY","HEUTE")}</p><h2>{L("Történetek a HIPStudio archívumából.","Stories from the HIPStudio archive.","Geschichten aus dem HIPStudio-Archiv.")}</h2><p>{L("A korábbi munkákat, saját filmeket és szakmai partnereink dokumentált tapasztalatait külön jelölve mutatjuk be.","We distinguish our historical projects and films from documented work by our independent partners.","Wir unterscheiden eigene historische Projekte und Filme von dokumentierten Arbeiten unserer selbstständigen Partner.")}</p>{a(h("references",lang),labels("references",lang),"hs-button")} {a(h("about",lang),labels("about",lang),"hs-text-link")}</div>{media("commercial-11","home",lang)}</div>','soft')
    out+=section(f'<div class="hs-split"><div><p class="hs-eyebrow">HIPStudio / 1111 BUDAPEST</p><h2>{L("Beszéljünk a következő projektjéről.","Let’s discuss your next project.","Sprechen wir über Ihr nächstes Projekt.")}</h2></div><div><p>{e(C["operator"]["studio"])} · {L("Helyszíni produkció egyeztetett keretben egész Magyarországon.","On-location production across Hungary by agreement.","Vor-Ort-Produktion in ganz Ungarn nach Vereinbarung.")}</p>{CTA(lang)}</div></div>','dark')
    return out
def decision_section(key,lang):
    d=DECISIONS[key]
    return section(f'<div class="hs-buyer-grid" data-buyer-decision="{e(key)}"><div><p class="hs-eyebrow">{t(lang,"Kinek segítünk?","Who is it for?","Für wen?")}</p><h2>{e(d["audience"][lang])}</h2></div><div><p class="hs-eyebrow">{t(lang,"Mit kap?","What do you receive?","Was erhalten Sie?")}</p><p class="hs-outcome">{e(d["outcome"][lang])}</p></div></div>','soft')
def service(key,lang):
    s=SERVICES[key];name=s['name'][lang]
    d=DECISIONS[key]
    out=hero(key,lang,s['tag'][lang],name,d['approach'][lang],s['image'], SERVICE_PRESET.get(key,'photo'),True,problem=d['problem'][lang])
    out+=decision_section(key,lang)
    related=''
    if key in CHILDREN:
        related='<div class="hs-related-group">'+''.join(a(h(ch,lang),labels(ch,lang),'hs-button') for ch in CHILDREN[key])+'</div>'
    items=''.join('<li>'+e(x)+'</li>' for x in s['scope'][lang])
    out+=section(f'<div class="hs-split"><div><p class="hs-eyebrow">{t(lang,"Ahogyan dolgozunk","How we work","So arbeiten wir")}</p><h2>{t(lang,"A céltól a megvalósításig","From objective to delivery","Vom Ziel zur Umsetzung")}</h2></div><div><p>{t(lang,"Előre tisztázzuk a feladatot, a határidőt, a helyszínt és az átadandó anyagokat. A megbízás részleteit és felhasználási feltételeit az ajánlatban rögzítjük.","We clarify the assignment, deadline, venue and deliverables in advance. The proposal records the details and usage conditions.","Wir klären Aufgabe, Termin, Ort und Lieferumfang vorab. Das Angebot hält Details und Nutzungsbedingungen fest.")}</p>{related}</div></div>','dark')
    if key=='portrait':
        out+=section(f'<h2>{labels("private",lang)}</h2><p>{t(lang,"Személyes, bizalmas portréfotózáshoz külön egyeztetés és diszkrét felhasználási keret.","Personal and confidential portrait work is arranged individually, with discreet usage boundaries.","Persönliche und vertrauliche Porträts werden individuell und mit diskreten Nutzungsgrenzen vereinbart.")}</p>{a(h("private",lang),t(lang,"További információ","More information","Weitere Informationen"),"hs-button")}')
    if key=='stream':
        out+=section(f'<h2>{t(lang,"Más a feladat, ha egy terméket mutat be","A product demonstration is a different assignment","Eine Produktdemo ist eine andere Aufgabe")}</h2><p>{t(lang,"Élő termékbemutatókhoz és kampányokhoz külön broadcast és live commerce szolgáltatásunkat ajánljuk.","For live product demonstrations and campaigns, explore our dedicated broadcast and live commerce service.","Für Live-Produktdemos und Kampagnen bieten wir eine eigene Broadcast- und Live-Commerce-Leistung.")}</p>{a(h("broadcast",lang),labels("broadcast",lang),"hs-button")}','dark')
    if key=='film':
        videos=json.loads((R/'content/videos.json').read_text(encoding='utf-8'))
        archive=''.join(f'<li>{e(v["sourceTitle"])} {ext(v["url"],t(lang,"Eredeti film · Wix","Original film · Wix","Originalfilm · Wix"))}</li>' for v in videos if v['id']!='showreel')
        out+=section(f'<p class="hs-eyebrow">HIPStudio / FILM ARCHIVE</p><h2>{t(lang,"Filmjeink és showreel","Films and showreel","Filme und Showreel")}</h2><p>{t(lang,"Korábbi filmjeink nyilvános forrásai; nem élő közvetítési referenciák. A filmek külső felületen nyithatók meg.","Public sources for earlier films, not live-streaming references. Films open on external sites.","Öffentliche Quellen früherer Filme, keine Livestream-Referenzen. Filme öffnen sich auf externen Seiten.")}</p>{ext("https://youtu.be/gnuMDSWR_tg","HIPStudio Showreel · YouTube")}<details class="hs-film-archive"><summary>{t(lang,"Filmes archívum megnyitása","Open film archive","Filmarchiv öffnen")}</summary><ul>{archive}</ul></details>','dark',id='film-archive')
    if key=='brand':out+=section(f'<h2>{labels("production",lang)}</h2><p>{e(t(lang,"Ha a fotózáshoz helyszínt, szereplőket és teljes stábot kell megszervezni, a produkciós szolgáltatásunk ezt is lefedi.","If the shoot requires locations, talent and a complete crew, our production service covers that too.","Wenn für Ihr Shooting Locations, Darsteller und ein vollständiges Team organisiert werden müssen, übernimmt das unsere Fotoproduktion."))}</p>{a(h("production",lang),labels("production",lang),"hs-button")}')
    if key=='production':out+=section(f'<h2>{t(lang,"A terméktől a kész képig","From product to finished image","Vom Produkt zum fertigen Bild")}</h2><p>{e(t(lang,"Ön hozza a terméket és a célt; mi összefogjuk a fotózást, a helyszínt, a szereplőket és a háttérmunkát. A döntéseket és költségeket a jóváhagyási pontokon egyeztetjük.","You bring the product and objective; we coordinate the photography, location, talent and behind-the-scenes organisation. Decisions and costs are aligned at agreed approval points.","Sie bringen Produkt und Ziel; wir koordinieren Fotografie, Location, Darsteller und Organisation im Hintergrund. Entscheidungen und Kosten stimmen wir an den vereinbarten Freigabepunkten ab."))}</p>{a(h("brand",lang),labels("brand",lang),"hs-button")} {CTA(lang,"production")}','dark')
    faqs=[]
    for i,(q,ans) in enumerate(s['faq'][lang]):
        scope_extra=f'<h3>{t(lang,"Mit foglalhat magában a szolgáltatás?","What can the service include?","Was kann die Leistung umfassen?")}</h3><ul class="hs-scope">{items}</ul>' if i==0 else ''
        faqs.append(f'<details><summary>{e(q)}</summary><div class="hs-disclosure"><p>{e(ans)}</p>{scope_extra}</div></details>')
    out+=section(f'<h2>{t(lang,"Tudnivalók a megbízás előtt","What to know before booking","Was Sie vor der Beauftragung wissen sollten")}</h2><div class="hs-faq">{"".join(faqs)}</div>','soft')
    gallery=C['serviceGalleries'].get(key,[])
    if gallery:
        out+=section(f'<h2>{t(lang,"Válogatott HIPStudio képminták","Selected HIPStudio image examples","Ausgewählte HIPStudio-Bildbeispiele")}</h2><p>{t(lang,"A képek a HIPStudio portfóliójából származnak. A konkrét megbízások és eredeti források a referenciaoldalon szerepelnek.","Images from the HIPStudio portfolio. Specific projects and original sources are listed in the reference archive.","Bilder aus dem HIPStudio-Portfolio. Konkrete Projekte und Originalquellen stehen im Referenzarchiv.")}</p><div class="hs-gallery">{"".join(media(i,key,lang) for i in gallery)}</div>')
    out+=section(f'<div class="hs-next-links">{a(h("references",lang),labels("references",lang),"hs-text-link")}{a(h("about",lang),labels("about",lang),"hs-text-link")}</div>','soft')
    out+=section(f'<h2>{e(d["next"][lang])}</h2>{CTA(lang,SERVICE_PRESET.get(key,'photo'))}','dark')
    return out
def private(lang):
    d=DECISIONS['private']
    return hero('private',lang,t(lang,"Bizalmas egyeztetés · Budapest","Confidential discussion · Budapest","Vertrauliche Abstimmung · Budapest"),title('private',lang),d['approach'][lang],service='photo',compact=True,problem=d['problem'][lang])+decision_section('private',lang)+section(f'<h2>{t(lang,"Diszkréció és egyéni keretek","Discretion and individual boundaries","Diskretion und individueller Rahmen")}</h2><p>{t(lang,"A megkeresésben nem kérünk intim képet vagy szükségtelen személyes adatot. A helyszín, stílus, képfelhasználás és a részvétel feltételei előzetes egyeztetés tárgyai.","We do not request intimate images or unnecessary personal data in an enquiry. Location, style, usage and participation conditions are discussed in advance.","Bei der Anfrage werden keine intimen Bilder oder unnötigen personenbezogenen Daten verlangt. Ort, Stil, Nutzung und Teilnahmebedingungen werden vorher besprochen.")}</p><h3>{e(d["next"][lang])}</h3>{CTA(lang,"photo")}','soft')
def references(lang):
    rows=''.join(f'<li><time>{x["year"]}</time><article><h3>{e(x["title"])}</h3><p>{e(x["role"][lang])}</p><div class="hs-source-links">{"".join(ext(url,label) for label,url in x["links"])}</div>{extra_sources(i,lang)}</article></li>' for i,x in enumerate(C['references']))
    return hero('references',lang,'HIPStudio · 2006',labels('references',lang),t(lang,"Saját stúdiótörténetünk és az önálló szakmai partnereink dokumentált munkái. A forrás és a szerep minden referenciánál külön látható.","Our studio history and documented work by our independent professional partners. Each reference identifies its source and original role.","Unsere Studiogeschichte und dokumentierte Arbeiten der selbstständigen Fachpartner. Jede Referenz kennzeichnet Quelle und ursprüngliche Rolle."),compact=True)+section(f'<h2>{t(lang,"HIPStudio saját történeti referenciái","HIPStudio’s documented studio history","Eigene dokumentierte HIPStudio-Referenzen")}</h2><ul class="hs-reference-list">{rows}</ul>')+section(f'<h2>{t(lang,"Bánhalmi Norbert és Speier Vikó szakmai referenciái","Norbert Bánhalmi and Vikó Speier’s professional references","Fachreferenzen von Norbert Bánhalmi und Vikó Speier")}</h2>{render_partner(lang)}','soft',id='partner-references')
def about(lang):
    return hero('about',lang,'HIPStudio · Budapest',labels('about',lang),t(lang,"Budapesti kreatív produkciós és audiovizuális tartalomgyártó ügynökség, saját történettel és egyértelmű felelősségi keretekkel.","Budapest creative production and audiovisual agency with its own history and clearly defined responsibilities.","Budapester Kreativproduktions- und audiovisuelle Agentur mit eigener Geschichte und klaren Verantwortlichkeiten."),compact=True)+section(f'<div class="hs-split"><div><h2>{t(lang,"2006-tól","Since 2006","Seit 2006")}</h2><p>{t(lang,"Bánhalmi Norbert 2006. február 27-én alapította a HIPStudio márkát. Norbert korábban ügyvezető is volt. Ma önálló vállalkozása, a Banhalmi Norbert e.U. útján is dolgozik.","Norbert Bánhalmi founded the HIPStudio brand on 27 February 2006. Norbert previously served as managing director. Today he also works through his independent business, Banhalmi Norbert e.U.","Norbert Bánhalmi gründete die Marke HIPStudio am 27. Februar 2006. Norbert war früher auch Geschäftsführer. Heute arbeitet er auch über sein eigenständiges Unternehmen Banhalmi Norbert e.U.")}</p>{a(h("references",lang),labels("references",lang),"hs-button")}</div><div><h2>Németh Tímea</h2><p>{t(lang,"A Hipstudió Kft. jelenlegi ügyvezetője.","Current managing director of Hipstudió Kft.","Aktuelle Geschäftsführerin der Hipstudió Kft.")}</p><h3>Speier Vikó</h3><p>{t(lang,"Önálló vállalkozó, fotográfus, kreatív produkciós partner és a budapesti stúdió üzemeltetője. Az adott feladathoz tartozó szerződő fél külön kerül megnevezésre.","Independent business owner, photographer, creative production partner and operator of the Budapest studio. The contracting party is identified separately for each assignment.","Selbstständige Unternehmerin, Fotografin, kreative Produktionspartnerin und Betreiberin des Budapester Studios. Der Vertragspartner wird für jeden Auftrag separat benannt.")}</p></div></div>','soft')+section(f'<h2>{t(lang,"Három önálló vállalkozás, közös budapesti stúdió","Three independent businesses, one Budapest studio","Drei selbstständige Unternehmen, ein Budapester Studio")}</h2><p>{t(lang,"A Hipstudió Kft., a Banhalmi Norbert e.U. (BANHALMI Photography) és Speier Vikó önálló vállalkozása közös budapesti stúdióhelyszínen, a 1111 Budapest, Lágymányosi utca 15. címen dolgozik. A HIPStudio elsődlegesen Budapesten és Magyarországon, a BANHALMI Photography elsődlegesen Bécsben dolgozik.","Hipstudió Kft., Banhalmi Norbert e.U. (BANHALMI Photography) and Vikó Speier’s independent business use the same Budapest studio at 1111 Budapest, Lágymányosi utca 15. HIPStudio focuses on Budapest and Hungary, BANHALMI Photography primarily on Vienna.","Hipstudió Kft., Banhalmi Norbert e.U. (BANHALMI Photography) und das selbstständige Unternehmen von Vikó Speier nutzen gemeinsam das Studio in 1111 Budapest, Lágymányosi utca 15. HIPStudio konzentriert sich auf Budapest und Ungarn, BANHALMI Photography vor allem auf Wien.")}</p><p>{e(C["positioning"][lang])}</p><p>{e(STUDIO["description"][lang])}</p><p>{e(STUDIO["historyText"][lang])}</p>{ext("https://www.banhalmiphotography.com/", "BANHALMI Photography")} · {ext("https://www.vikospeier.com/", "VIKÓ SPEIER")}')
def contact(lang):
    options=[('','—'),('photo',t(lang,'Portré / brandfotózás','Portrait / brand photography','Porträt- / Brandfotografie')),('event',t(lang,'Rendezvényfotózás','Event photography','Eventfotografie')),('production',t(lang,'Teljes fotóprodukció és szervezés','Full photo production and coordination','Komplette Fotoproduktion und Organisation')),('streaming',t(lang,'Rendezvény-streaming','Event streaming','Event-Livestreaming')),('broadcast','Broadcast / live commerce'),('video',t(lang,'Videó','Video','Video')),('podcast','Podcast'),('business',t(lang,'Üzleti megkeresés','Business enquiry','Geschäftliche Anfrage')),('other',t(lang,'Még nem tudom, melyik formátumra van szükségem','I am not sure which format I need','Ich weiß noch nicht, welches Format ich brauche'))]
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
    return hero('contact',lang,'HIPStudio · 1111 Budapest',labels('contact',lang),L("Írja meg röviden a feladatot, a helyszínt és az időkeretet. Az ajánlatot a konkrét igények alapján egyeztetjük.","Briefly describe your assignment, location and timing. We agree a quote according to your requirements.","Beschreiben Sie kurz Auftrag, Ort und Zeitrahmen. Das Angebot stimmen wir auf Ihren Bedarf ab."),compact=True)+section(f'<div class="hs-split"><div><h2>{L("Közvetlen megkeresés","Direct enquiry","Direkte Anfrage")}</h2>{form}</div><div><h2>HIPStudio</h2><p>{e(C["operator"]["studio"])}</p><p><a href="mailto:info@hipstudio.hu">info@hipstudio.hu</a><br><a href="tel:+36302215506">+36 30 221 5506</a></p><p>{L("A HIPStudio szolgáltatója:","HIPStudio service provider:","Leistungserbringer HIPStudio:")} {e(C["operator"]["name"])}</p><p>{L("Stúdióüzemeltető: Speier Vikó. A HIPStudio bérlőként használja a budapesti stúdiót.","Studio operator: Vikó Speier. HIPStudio uses the Budapest studio as a tenant.","Studiobetreiberin: Vikó Speier. HIPStudio nutzt das Budapester Studio als Mieter.")}</p><p>{L("A stúdiólátogatás és a produkció időpontja előzetes egyeztetés tárgya.","Studio visits and production times are arranged in advance.","Studiobesuche und Produktionszeiten werden vorher vereinbart.")}</p>{a(h("legal",lang),labels("legal",lang),"hs-button")}</div></div>')
def trust(lang):
    return hero('trust',lang,'HIPStudio',labels('trust',lang),t(lang,"Átláthatóság, emberi kontroll és a megbízás céljához igazított adatkezelés.","Transparency, human control and data handling suited to the assignment.","Transparenz, menschliche Kontrolle und zweckbezogene Datenverarbeitung."),compact=True)+section(f'<h2>{t(lang,"Adatminimalizálás","Data minimisation","Datenminimierung")}</h2><p>{t(lang,"A megkereséshez csak a feladat megértéséhez szükséges adatokat kérjük. Az előnézet nem küld űrlapadatot, nem tölt be külső videót vagy analitikai címkét.","We ask only for the data needed to understand an enquiry. This preview does not send form data or load third-party video or analytics tags.","Wir erfragen nur die zur Bearbeitung der Anfrage erforderlichen Daten. Diese Vorschau versendet keine Formulardaten und lädt keine externen Videos oder Analyse-Tags.")}</p><h2>{t(lang,"Emberi döntés és források","Human decisions and sources","Menschliche Entscheidungen und Quellen")}</h2><p>{t(lang,"Az ajánlatot és a szerződés feltételeit ember ellenőrzi. Nem állítunk nem ellenőrzött ügyfélkapcsolatot, eredményt vagy képlicencet. A mesterséges intelligenciával kapcsolatos konkrét felhasználást a feladat és a megállapodás alapján tisztázzuk.","A person verifies the quote and contractual terms. We do not assert unverified client relationships, results or image licences. Any specific AI use is clarified according to the assignment and agreement.","Ein Mensch prüft Angebot und Vertragsbedingungen. Wir behaupten keine unbelegten Kundenbeziehungen, Ergebnisse oder Bildlizenzen. Eine konkrete KI-Nutzung wird entsprechend Auftrag und Vereinbarung geklärt.")}</p>{a(PRIVACY[lang],t(lang,"Adatkezelési tájékoztató","Privacy notice","Datenschutzhinweise"),"hs-button")}')
def legal(lang):
    return hero('legal',lang,'Hipstudió Kft.',labels('legal',lang),t(lang,"A stúdió és a szerződő jogi személy adatai.","Studio details and contracting legal entity.","Studiokontakt und vertragliche Rechtsperson."),compact=True)+section(f'<h2>{e(C["operator"]["name"])}</h2><p>{t(lang,"Székhely","Registered office","Firmensitz")}: {e(C["operator"]["registered"])}<br>{t(lang,"Cégjegyzékszám","Company registration","Firmenbuchnummer")}: {e(C["operator"]["companyRegistration"])}<br>{t(lang,"Adószám","Tax number","Steuernummer")}: {e(C["operator"]["taxNumber"])}<br>{t(lang,"Nyilvántartó cégbíróság","Register court","Registergericht")}: {e(C["operator"]["registryCourt"])}<br>{t(lang,"Ügyvezető","Managing director","Geschäftsführerin")}: Németh Tímea<br>{t(lang,"Stúdió","Studio","Studio")}: {e(C["operator"]["studio"])}<br>info@hipstudio.hu · +36 30 221 5506</p><p>{t(lang,"Az adószámot 2026. december 24-én a NAV nyilvános adatbázisában ellenőriztük.","The tax number was verified in the official NAV public database on 24 December 2026.","Die Steuernummer wurde am 24. Dezember 2026 in der öffentlichen NAV-Datenbank überprüft.")}</p>{ext(C["operator"]["taxVerification"]["source"],t(lang,"NAV adóalany-nyilvántartás","NAV taxpayer register","NAV-Steuerregister"))}')
def graph(key,lang):
    oid=DOMAIN+'/#organization';sid=DOMAIN+'/#budapest-studio';wid=DOMAIN+'/#website';url=absolute(key,lang)
    org={'@type':['Organization','ProfessionalService'],'@id':oid,'name':'HIPStudio','legalName':'Hipstudió Kft.','url':DOMAIN+'/','email':'info@hipstudio.hu','telephone':'+36302215506','address':{'@type':'PostalAddress','streetAddress':'Népszínház utca 25. Fe. 2.','postalCode':'1081','addressLocality':'Budapest','addressCountry':'HU'},'location':{'@id':sid}}
    studio={'@type':'Place','@id':sid,'name':'Shared Budapest photography studio','description':STUDIO['description'][lang], 'geo':{'@type':'GeoCoordinates','latitude':47.4775216,'longitude':19.0521408},'address':{'@type':'PostalAddress','streetAddress':'Lágymányosi utca 15.','postalCode':'1111','addressLocality':'Budapest','addressCountry':'HU'}}
    web={'@type':'WebSite','@id':wid,'name':'HIPStudio','url':DOMAIN+'/','inLanguage':list(LANGS),'publisher':{'@id':oid}}
    page={'@type':'WebPage','@id':url+'#webpage','url':url,'name':title(key,lang),'description':desc(key,lang),'inLanguage':lang,'isPartOf':{'@id':wid}}
    trail=[{'@type':'ListItem','position':1,'name':labels('home',lang),'item':absolute('home',lang)}]
    if key!='home':trail.append({'@type':'ListItem','position':2,'name':labels(key,lang),'item':url})
    nid="https://www.banhalmi.art/#about"
    vid="https://www.banhalmiphotography.com/speier-viko/#person"
    bid="https://www.banhalmiphotography.com/#organization"
    vsid="https://www.vikospeier.com/#business"
    norbert={'@type':'Person','@id':nid,'name':'Bánhalmi Norbert','url':'https://www.banhalmi.art/','sameAs':['https://www.wikidata.org/wiki/Q56391118'],'workLocation':{'@id':sid},'affiliation':{'@id':bid}}
    viko={'@type':'Person','@id':vid,'name':'Speier Vikó','alternateName':'Vikó Speier','jobTitle':STUDIO['role'][lang],'url':'https://www.vikospeier.com/about','sameAs':['https://www.vikospeier.com/about','https://www.linkedin.com/in/vikospeier/'],'workLocation':{'@id':sid},'affiliation':{'@id':vsid}}
    banhalmi={'@type':'Organization','@id':bid,'name':'BANHALMI Photography','legalName':'Banhalmi Norbert e.U.','url':'https://www.banhalmiphotography.com/','sameAs':['https://www.wikidata.org/wiki/Q138425941'],'location':{'@id':sid},'founder':{'@id':nid}}
    vbusiness={'@type':'Organization','@id':vsid,'name':'VIKÓ SPEIER Professional Photographer','legalName':STUDIO['operatorBusiness'],'description':STUDIO['role'][lang],'url':'https://www.vikospeier.com/','location':{'@id':sid}}
    org['description']=desc('home',lang)+' '+STUDIO['tenantDescription'][lang]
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
        s=SERVICES[key];service={'@type':'Service','@id':url+'#service','name':s['name'][lang],'description':DECISIONS[key]['approach'][lang]+' '+DECISIONS[key]['outcome'][lang],'provider':{'@id':oid},'serviceType':s['name'][lang],'areaServed':[{'@type':'City','name':'Budapest'},{'@type':'Country','name':'Hungary'}],'url':url};page['mainEntity']={'@id':service['@id']};nodes.append(service)
        nodes.append({'@type':'FAQPage','@id':url+'#faq','mainEntity':[{'@type':'Question','name':q,'acceptedAnswer':{'@type':'Answer','text':answer}} for q,answer in s['faq'][lang]]})
    if key=='home':
        offerlist={'@type':'OfferCatalog','@id':url+'#services','name':t(lang,'Szolgáltatások','Services','Leistungen'),'itemListElement':[{'@type':'Offer','itemOffered':{'@type':'Service','@id':absolute(k,lang)+'#service','name':labels(k,lang),'url':absolute(k,lang)}} for k in GROUPS]}
        org['hasOfferCatalog']={'@id':offerlist['@id']};nodes.append(offerlist)
    if key=='references':
        evidence=schema_list(lang,url,oid,nid,vid,bid)
        page['mainEntity']={'@id':evidence['@id']}
        nodes.append(evidence)
    id=HERO_IMAGE if key=='home' else SERVICES.get(key,{}).get('image')
    if id:
        item=IMG[id];v=item['variants']['1440'];asset=BASE+'/assets/photos/'+id+'-1440.webp'
        nodes.append({'@type':'ImageObject','@id':asset+'#image','contentUrl':asset,'width':v['width'],'height':v['height'],'caption':item['alt'][lang],'inLanguage':lang,'representativeOfPage':True})
        page['primaryImageOfPage']={'@id':asset+'#image'}
    return {'@context':'https://schema.org','@graph':nodes}
def render(key,lang,body):
    can=absolute(key,lang);name=title(key,lang)+' | HIPStudio';description=desc(key,lang)
    alternates=''.join(f'<link rel="alternate" hreflang="{l}" href="{e(absolute(key,l))}">' for l in LANGS)+f'<link rel="alternate" hreflang="x-default" href="{e(absolute(key,"hu"))}">'
    graphjson=json.dumps(graph(key,lang),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    ogimage=BASE+'/assets/photos/'+(SERVICES.get(key,{}).get('image') or HERO_IMAGE)+'-960.webp'
    html=f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><meta name="referrer" content="strict-origin-when-cross-origin"><title>{e(name)}</title><meta name="description" content="{e(description)}"><link rel="canonical" href="{e(can)}">{alternates}<meta property="og:site_name" content="HIPStudio"><meta property="og:type" content="website"><meta property="og:title" content="{e(name)}"><meta property="og:description" content="{e(description)}"><meta property="og:url" content="{e(can)}"><meta property="og:image" content="{e(ogimage)}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(name)}"><meta name="twitter:description" content="{e(description)}"><meta name="twitter:image" content="{e(ogimage)}"><link rel="stylesheet" href="/assets/photography-focus.css"><script type="application/ld+json">{graphjson}</script><script defer src="/assets/photography-focus.js"></script><script defer src="/assets/hipstudio-analytics.js"></script></head><body class="hs-focus" data-hs-mode="review"><a href="#main" class="hs-skip">{e(t(lang,"Ugrás a tartalomhoz","Skip to content","Zum Inhalt springen"))}</a><div class="hs-review">{e(t(lang,"HIPStudio előnézet · nem publikált oldal","HIPStudio review · not published","HIPStudio-Vorschau · nicht veröffentlicht"))}</div>{header(key,lang)}<main id="main">{body}</main>{footer(lang)}</body></html>'
    p=D/h(key,lang).strip('/')/'index.html';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(html,encoding='utf-8')
    page={'key':'photography-'+key,'lang':lang,'path':h(key,lang),'canonical':can}
    M['pages']=[x for x in M['pages'] if x['path']!=page['path']]+[page]
for lang in LANGS:
    for key in PUBLIC:
        body=service(key,lang) if key in SERVICES else {'home':home,'private':private,'references':references,'about':about,'contact':contact,'trust':trust,'legal':legal}[key](lang)
        render(key,lang,body)
# Preserve legacy review pages (all noindex) and their functionality; give each
# the same updated main navigation and footer without altering legacy content.
primary={h(k,l) for k in PUBLIC for l in LANGS}
for p in D.rglob('index.html'):
    route='/'+p.relative_to(D).as_posix().removesuffix('index.html')
    if route in primary or route=='/':continue
    html=p.read_text(encoding='utf-8')
    mat=re.search(r'<html lang="(hu|en|de)"',html)
    if not mat:continue
    lang=mat.group(1)
    old=re.search(r'<header class="header editorial-header">.*?</header>\s*<div class="menu-overlay"[^>]*>.*?</div></div></div>',html,re.S)
    if old:
        # Legacy page language equivalents from the canonical existing hreflang.
        paths={x:h('home',x) for x in LANGS}
        for match in re.finditer(r'<link rel="alternate" hreflang="(hu|en|de)" href="([^"]+)">',html):
            if match.group(2).startswith(BASE+'/'):paths[match.group(1)]=match.group(2)[len(BASE):]
        html=html[:old.start()]+header('home',lang,paths)+html[old.end():]
        html=re.sub(r'<footer class="footer editorial-footer">.*?</footer>',lambda _:footer(lang),html,count=1,flags=re.S)
        html=html.replace('</head>','<link rel="stylesheet" href="/assets/photography-focus.css"><script defer src="/assets/photography-focus.js"></script></head>',1)
        p.write_text(html,encoding='utf-8')
# Do not republish a recognizable child from the earlier review gallery. The
# repository's original asset and migration baseline remain intact.
child_routes=('hu/kreativ-tartalom/index.html','en/creative-content/index.html','de/creative-content/index.html')
child_figure=re.compile(r'<figure>\s*<img\b[^>]*src="/assets/photos/commercial-30-1440\.webp"[^>]*>\s*<figcaption>[^<]*</figcaption>\s*</figure>')
for rel in child_routes:
    path=D/rel
    html=path.read_text(encoding='utf-8')
    updated,count=child_figure.subn('',html)
    if count!=1: raise SystemExit('Unexpected child asset gallery occurrence: '+rel)
    path.write_text(updated,encoding='utf-8')
legacy_css=D/'assets/editorial-shell.css'
css=legacy_css.read_text(encoding='utf-8')
if css.count('commercial-30-1440.webp')!=1: raise SystemExit('Unexpected legacy child fallback CSS')
legacy_css.write_text(css.replace('commercial-30-1440.webp','commercial-05-1440.webp'),encoding='utf-8')
for asset in (D/'assets/photos').glob('commercial-30-*.webp'):
    asset.unlink()
if any((D/'assets/photos').glob('commercial-30-*')): raise SystemExit('Child asset remains in focus preview')
for path in D.rglob('*'):
    if path.is_file() and path.suffix in ('.html','.css','.js','.json','.xml','.txt'):
        if 'commercial-30-1440.webp' in path.read_text(encoding='utf-8',errors='strict'):
            raise SystemExit('Unreviewed child asset occurrence in focus preview: '+str(path))
M['photographyFocus']={'version':C['version'],'mode':'review','primaryRoutes':sorted(primary),'services':list(SERVICES),'serviceGroups':GROUPS,'publicationApproved':False,'contactEndpointConfigured':False,'analyticsConfigured':False,'verifiedMeasurementId':'G-S8Y4R4RXVM','analyticsActivation':'production host + explicit consent required','legacyRoutesRetained':True}
(D/'platform-build.json').write_text(json.dumps(M,ensure_ascii=False,indent=2),encoding='utf-8')
(D/'robots.txt').write_text('User-agent: *\nDisallow: /\n',encoding='utf-8')
(D/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></urlset>',encoding='utf-8')
(D/'entity.json').write_text(json.dumps(graph('home','hu'),ensure_ascii=False,indent=2),encoding='utf-8')
(D/'llms.txt').write_text('# HIPStudio creative production agency — review only, not for indexing\n\n'+desc('home','en')+'\n\n'+STUDIO['description']['en']+' '+STUDIO['historyText']['en']+'\n\n'+ '\n'.join(C['positioning'][lang] for lang in LANGS)+'\n\n'+ '\n'.join(f'- {labels(k,"en")}: {absolute(k,"en")}' for k in PUBLIC)+'\n\n'+ '\n'.join(f'## {labels(k,lang)} ({lang})\n{DECISIONS[k]["problem"][lang]}\n{DECISIONS[k]["approach"][lang]}\n{DECISIONS[k]["audience"][lang]}\n{DECISIONS[k]["outcome"][lang]}\n{absolute(k,lang)}' for k in DECISIONS for lang in LANGS)+'\n',encoding='utf-8')
(D/'ai.txt').write_text('HIPStudio review: human verification, no automated publication or quote submission; no public AI training licence granted.\n',encoding='utf-8')
print('HIPStudio photography focus review:',len(primary),'primary routes; legacy review routes retained; no sends or indexing')

