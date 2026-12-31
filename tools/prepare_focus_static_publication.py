#!/usr/bin/env python3
"""Build a separately owner-approved indexable static site, not a live form/edge release.
The existing review, private candidate and full backend production guards remain intact.
"""
from pathlib import Path
from html import escape
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET
import hashlib, json, os, re, shutil, subprocess
import focus_google_contact as google_contact
DIRECT_GOOGLE=google_contact.enabled()
import focus_analytics as analytics
ANALYTICS=analytics.enabled()

R=Path(__file__).resolve().parents[1]
SRC=R/'dist-platform'; DST=R/'dist-focus-static-publication'
ORIGIN='https://www.hipstudio.hu'
P=R/'content/focus-static-publication.json'
# The isolated automatic-contact candidate cannot activate this manual publication path.
contact_release=json.loads((R/'content/focus-contact-automatic.json').read_text())
assert contact_release['productionEnabled'] is False and contact_release['endpoint'] is None and contact_release['sitekey'] is None, 'Automatic contact requires its own approved release; static mail composer remains active.'
A=json.loads(P.read_text())
assert A=={"version":"hipstudio-static-publication-v1","approvalDate":"2026-12-27","ownerApprovedScope":"indexable_gitHub_pages_email_phone_only","canonicalOrigin":ORIGIN,"contactMode":"email_phone","webFormEnabled":False,"analyticsEnabled":False,"serverRedirectsEnabled":False,"equivalentLegacyMode":"immediate_html_meta_refresh","relatedLegacyMode":"noindex_manual_relevant_link","fullBackendAndEdgeRelease":"separate_gate_remains_closed"},'Missing or different owner-approved static publication scope.'
for key in ('QUOTE_FORM_ENDPOINT','HIP_CONTACT_ENDPOINT','HIP_CONTACT_BACKEND','HIP_CONTACT_SIGNING_KEY','HIP_CONTACT_ENABLED','PRODUCTION_CUTOVER_APPROVED','PLATFORM_PUBLICATION_APPROVED','HIPSTUDIO_LEGACY_REDIRECT_ENABLED'):
    assert not os.environ.get(key), 'Static publication refuses live backend or edge configuration.'
M=json.loads((SRC/'platform-build.json').read_text());F=M['photographyFocus']
assert M['mode']==F['mode']=='review' and M['base']==ORIGIN
assert len(F['primaryRoutes'])==45 and all(not F[k] for k in ('publicationApproved','contactEndpointConfigured','analyticsConfigured'))
assert (SRC/'robots.txt').read_text()=='User-agent: *\nDisallow: /\n' and '<loc>' not in (SRC/'sitemap.xml').read_text()
assert not (SRC/'CNAME').exists() and not (SRC/'.nojekyll').exists()
if os.environ.get('GITHUB_ACTIONS')=='true':
    revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
    assert re.fullmatch(r'[0-9a-f]{40}',revision) and revision==os.environ.get('GITHUB_SHA')
else:
    revision='LOCAL-UNPUBLISHED'
if DST.exists():shutil.rmtree(DST)
shutil.copytree(SRC,DST)
primary=set(F['primaryRoutes'])
journey=json.loads((R/'content/focus-journey.json').read_text())
langs=('hu','en','de')
# Exact localized replacements apply to visible content and machine extract.
trust_title={
    'hu':'Hogyan működik a weboldal?',
    'en':'How the website works',
    'de':'So funktioniert die Website'}
trust_body={
    'hu':'A GitHub Pages-en elérhető honlap nem használ online adatküldő űrlapot, analitikát vagy automatikusan betöltött külső videókat. A YouTube-lejátszó kizárólag az Ön külön kattintása után töltődik be, amikor a YouTube hálózati és eszközadatokat kezelhet. A kapcsolatfelvételi felület az Ön levelezőprogramjához készít levelet, amelyet Ön küld el; e-mailben vagy telefonon érhet el minket. Külső hivatkozásra kattintva az adott oldal adatkezelése érvényes. Online űrlap vagy opcionális analitika csak külön ellenőrzés és megfelelő adatvédelmi feltételek mellett aktiválható.',
    'en':'The website hosted on GitHub Pages has no online data-submitting form, analytics or automatically loaded third-party video. The YouTube player loads only after your separate click, when YouTube may process network and device information. The contact panel prepares a draft for your mail app, which you send yourself; you can contact us by email or telephone. External links are governed by the destination website’s privacy practices. An online form or optional analytics will only be enabled after separate verification and appropriate privacy safeguards.',
    'de':'Die auf GitHub Pages gehostete Website enthält kein Online-Kontaktformular mit automatischer Datenübermittlung, keine Analyse und keine automatisch geladenen externen Videos. Der YouTube-Player lädt erst nach Ihrem gesonderten Klick; YouTube kann dann Netzwerk- und Geräteinformationen verarbeiten. Die Kontaktoberfläche bereitet eine E-Mail vor, die Sie selbst versenden; Sie erreichen uns per E-Mail oder telefonisch. Bei externen Links gelten die Datenschutzbestimmungen der jeweiligen Website. Ein Online-Formular oder optionale Analyse wird erst nach gesonderter Prüfung und angemessenen Datenschutzmaßnahmen aktiviert.'}
trust_desc={
    'hu':'Hogyan kezeljük a forrásokat, képek jogait és az adatokat? Emberi ellenőrzés, diszkréció, AI-használat és a honlap működése.',
    'en':'How we handle sources, image rights and data: human review, discretion, AI use and how this website works.',
    'de':'Umgang mit Quellen, Bildrechten und Daten: menschliche Kontrolle, Diskretion, KI-Nutzung und Funktionsweise dieser Website.'}
if DIRECT_GOOGLE:
    trust_body={l:google_contact.COPY[l]["trust"] for l in langs}
if ANALYTICS:
    assert DIRECT_GOOGLE
    trust_body={l:analytics.trust_text(l,trust_body[l]) for l in langs}
replacements={}
for l in langs:
    replacements[journey['trust'][0]['title'][l]]=trust_title[l]
    replacements[journey['trust'][0]['body'][l]]=trust_body[l]
    replacements[journey['metadata']['trust']['description'][l]]=trust_desc[l]
replacements.update({
 'A kapcsolatfelvétel során kezelt személyes adatok és az előnézet működése.':'A kapcsolatfelvétel során kezelt személyes adatok és a honlap működése.',
 'The personal data used for contact and how this preview works.':'The personal data used for contact and how this website works.',
 'Personenbezogene Daten bei Kontaktaufnahme und Funktionsweise dieser Vorschau.':'Personenbezogene Daten bei Kontaktaufnahme und Funktionsweise dieser Website.',
 'Az előnézeti űrlap nem továbbít adatot.':'A weboldalon nincs online adatküldő űrlap. A kapcsolatfelvételi felület helyben készít e-mailt, amelyet Ön küld el.',
 'The preview form does not transmit data.':'The website has no online data-submitting form. The contact panel prepares an email locally for you to send.',
 'Das Vorschauformular übermittelt keine Daten.':'Die Website enthält kein Online-Kontaktformular mit automatischer Datenübermittlung. Die Kontaktoberfläche bereitet lokal eine E-Mail vor, die Sie selbst versenden.',
 'A felülvizsgálati oldalt GitHub Pages szolgálja ki. A Google Workspace/Gmail a közvetlen levelezést kezeli; a tervezett űrlap-backend és opcionális Google Analytics csak ellenőrzött éles konfiguráció után aktiválható. Analitika az Ön külön hozzájárulásához kötött, az előnézetben nem fut. Az adatfeldolgozói szerződéseket és adattovábbítási mechanizmusokat élesítés előtt ellenőrizzük.':'A honlap statikus tárhelyszolgáltatója a GitHub Pages. A megkeresés az Ön levelezőprogramján vagy telefonján keresztül történik; a honlap nem küld űrlapadatot és nem futtat Google Analytics szolgáltatást. A közvetlen levelezésnél a levelezőszolgáltató adatkezelése is releváns. A GitHub hivatalos tájékoztatása szerint a Pages a látogatók IP-címét biztonsági célból naplózza és tárolja. A HIPStudio nem működtet saját látogatói analitikát. A szolgáltató technikai adatkezeléséről és megőrzési feltételeiről a GitHub tájékoztatása ad további információt; az adatfeldolgozókra és az esetleges nemzetközi adattovábbításra vonatkozó pontos szerződéses információkért az adatkezelőhöz fordulhat; új űrlap vagy elemzési szolgáltatás csak külön ellenőrzés után aktiválható.',
 'GitHub Pages hosts the review site. Google Workspace/Gmail handles direct email; the proposed form backend and optional Google Analytics require a verified production configuration before activation. Analytics requires separate consent and does not run in preview. Processor agreements and any transfer mechanisms must be checked before activation.':'GitHub Pages provides the static hosting. Enquiries use your email application or telephone; this website does not transmit form data or run Google Analytics. The privacy practices of the email provider are also relevant to direct correspondence. GitHub states that Pages records and stores visitor IP addresses for security. HIPStudio does not run its own visitor analytics. GitHub’s privacy information explains its technical processing and retention criteria; contact the controller for precise contractual information about processors and possible international transfers. An online form or analytics service will only be activated after separate verification.',
 'GitHub Pages hostet die Vorschau. Google Workspace/Gmail verarbeitet direkte E-Mails; das geplante Formular-Backend und optionale Google Analytics werden erst nach Prüfung der Produktivkonfiguration aktiviert. Analyse erfordert eine gesonderte Einwilligung und ist in der Vorschau deaktiviert. Verarbeitungsverträge und Übermittlungsmechanismen werden vor Aktivierung geprüft.':'GitHub Pages stellt das statische Hosting bereit. Anfragen erfolgen über Ihr E-Mail-Programm oder telefonisch; die Website übermittelt keine Formulardaten und verwendet kein Google Analytics. Bei direkter Korrespondenz gelten auch die Datenschutzpraktiken des E-Mail-Anbieters. GitHub gibt an, dass Pages die IP-Adressen der Besucher zu Sicherheitszwecken protokolliert und speichert. HIPStudio betreibt keine eigene Besucheranalyse. Die Datenschutzerklärung von GitHub erläutert die technische Verarbeitung und Speicherkriterien; genaue vertragliche Informationen zu Auftragsverarbeitern und möglichen internationalen Übermittlungen erhalten Sie beim Verantwortlichen. Ein Online-Formular oder Analyse-Dienst wird erst nach gesonderter Prüfung aktiviert.'
})
if DIRECT_GOOGLE:
    # Preserve the static transport statement while describing the separate form accurately.
    for l,old in {
        'hu':'A weboldalon nincs online adatküldő űrlap. A kapcsolatfelvételi felület helyben készít e-mailt, amelyet Ön küld el.',
        'en':'The website has no online data-submitting form. The contact panel prepares an email locally for you to send.',
        'de':'Die Website enthält kein Online-Kontaktformular mit automatischer Datenübermittlung. Die Kontaktoberfläche bereitet lokal eine E-Mail vor, die Sie selbst versenden.'
    }.items():replacements[old]=google_contact.COPY[l]['contact']
    for l,old in {
        'hu':'A cég, telefon és a szolgáltatás megjelölése opcionális.',
        'en':'Company, telephone and service selection are optional.',
        'de':'Unternehmen, Telefon und Leistungsauswahl sind freiwillig.'
    }.items():replacements[old]={'hu':'A cég és telefon opcionális. A kézi e-mailben a szolgáltatás megjelölése is opcionális.','en':'Company and telephone are optional. Service selection is also optional when preparing manual email.','de':'Unternehmen und Telefon sind freiwillig. Bei der manuellen E-Mail ist auch die Leistungsauswahl freiwillig.'}[l]
    # The previously reviewed processor sentences are each a separate replacement.
    for old,new in list(replacements.items()):
        for l,prefix in {'hu':'A honlap statikus tárhelyszolgáltatója a GitHub Pages.','en':'GitHub Pages provides the static hosting.','de':'GitHub Pages stellt das statische Hosting bereit.'}.items():
            if new.startswith(prefix):replacements[old]=analytics.processor_text(l,google_contact.COPY[l]['processor']) if ANALYTICS else google_contact.COPY[l]['processor']
    # Preserve existing legal and machine text. The new form notice describes actual data flow.
def replace_plain(s):
    for old,new in replacements.items():s=s.replace(old,new)
    return s
def replace_html(s):
    for old,new in replacements.items():
        s=s.replace(escape(old,quote=True),escape(new,quote=True))
        if escape(old,quote=True)!=old:s=s.replace(old,new)
    return s
def update_json(x):
    if isinstance(x,str):return replace_plain(x)
    if isinstance(x,list):return [update_json(v) for v in x]
    if isinstance(x,dict):return {k:update_json(v) for k,v in x.items()}
    return x
def write_json(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
notices={
 'hu':'Kérjük, írjon e-mailt vagy hívjon bennünket. Mondja el, milyen feladaton gondolkodik, hol és mikorra.',
 'en':'Please email or call us. Tell us about the assignment, where and when you need it.',
 'de':'Bitte kontaktieren Sie uns per E-Mail oder telefonisch. Teilen Sie uns mit, worum es geht, wo und wann.'}
routes=json.loads((R/'content/photography-focus.json').read_text())['routes']
private=set(routes['private'].values())
service_routes={route for key in ('portrait','brand','event','production','podcast','stream','private') for route in routes[key].values()}
def direct_contact(lang,route):
    if route in routes['contact'].values():return ''
    labels={
        'hu':('Kapcsolat','Kapcsolati menü bezárása','Írjon nekünk','Űrlap megnyitása','Telefon'),
        'en':('Contact','Close contact menu','Write to us','Open enquiry form','Phone'),
        'de':('Kontakt','Kontaktmenü schließen','Schreiben Sie uns','Anfrageformular öffnen','Telefon')
    }[lang]
    label,close,write,form,call=map(escape,labels)
    service=next((google_contact.ROUTE_SERVICE[k] for k in google_contact.ROUTE_SERVICE if route in routes[k].values()),None)
    form_href=escape(google_contact.contact_href(lang,service),quote=True)
    return f'''<aside class="hs-direct-contact" aria-label="{label}" data-hs-direct-contact hidden>
    <button class="hs-direct-trigger" type="button" aria-expanded="false" aria-controls="hs-direct-panel">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M4 5h16v11H9l-5 4V5Z"/><path d="M8 9h8M8 12h5"/></svg><span>{label}</span>
    </button>
    <div class="hs-direct-panel" id="hs-direct-panel" hidden>
      <div class="hs-direct-head"><strong>{label}</strong><button class="hs-direct-close" type="button" aria-label="{close}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg></button></div>
      <a href="{form_href}" class="hs-direct-link hs-direct-form-link"><strong>{write}</strong><span>{form} →</span></a>
      <a href="tel:+36302215506" class="hs-direct-link"><strong>{call}</strong><span>+36 30 221 5506</span></a>
    </div>
    </aside>'''

for route in primary:
    p=DST/route.strip('/')/'index.html';lang=route.split('/')[1];s=p.read_text()
    assert s.count('content="noindex,nofollow"')==1 and f'href="{ORIGIN}{route}"' in s
    assert '/HIPSTUDIO/' not in s and 'data-hs-mode="review"' in s
    s=s.replace('content="noindex,nofollow"','content="index,follow,max-image-preview:large"',1)
    if route in private:
        s=s.replace('<meta name="robots" content="index,follow,max-image-preview:large">','<meta name="robots" content="index,follow,max-image-preview:large"><meta name="rating" content="adult">',1)
    s=s.replace('data-hs-mode="review"','data-hs-mode="static-publication"')
    s,n=re.subn(r'<div class="hs-review">.*?</div>','',s,count=1);assert n==1,route
    if ANALYTICS:
        assert s.count('src="/assets/hipstudio-analytics.js"')==1 and s.count('data-hs-analytics-consent')==1 and s.count('data-hs-analytics-open')==1,route
    else:
        s,n=re.subn(r'<script defer src="/assets/hipstudio-analytics.js"></script>','',s,count=1);assert n==1,route
        s,n=re.subn(r'<button type="button" class="hs-analytics-open" data-hs-analytics-open hidden[^>]*>.*?</button>','',s,count=1);assert n==1,route
        s,n=re.subn(r'<div class="hs-consent"[^>]*data-hs-analytics-consent hidden.*?</div></div>','',s,count=1,flags=re.S);assert n==1,route
    if 'data-hs-contact' in s:
        assert 'data-mode="review" data-endpoint=""' in s and 'type="submit" disabled' in s
        # Reuse the reviewed fields as a strictly local mail composer. No HTML form action,
        # POST, network call, hidden backend or implied delivery. User sends from own mail app.
        copy={
          'hu':('A kitöltött adatokból e-mailt készítünk az Ön levelezőprogramjához, az info@hipstudio.hu és a banhalmi.norbert@hipstudio.hu címekre. Az oldal nem küldi el automatikusan; a levelet Ön ellenőrzi és küldi el.','E-mail előkészítése','Megnyitás a levelezőben','Megkeresés','Név','E-mail','Cég','Telefon','Szolgáltatás','Cél','Üzenet'),
          'en':('We prepare an email in your mail application for info@hipstudio.hu and banhalmi.norbert@hipstudio.hu. The website does not send it automatically; you review and send the email.','Prepare email','Open in your mail app','Enquiry','Name','Email','Company','Phone','Service','Goal','Message'),
          'de':('Aus Ihren Angaben wird eine E-Mail an info@hipstudio.hu und banhalmi.norbert@hipstudio.hu in Ihrem E-Mail-Programm vorbereitet. Die Website versendet sie nicht automatisch; Sie prüfen und versenden die E-Mail selbst.','E-Mail vorbereiten','Im E-Mail-Programm öffnen','Anfrage','Name','E-Mail','Unternehmen','Telefon','Leistung','Ziel','Nachricht')
        }[lang]
        def compose(m):
            fields=m.group(0)
            fields=re.sub(r'<form\b[^>]*>',f'<div class="hs-form" role="form" aria-label="{escape(copy[3])}" data-hs-mailto data-language="{lang}">',fields,count=1)
            fields=re.sub(r'<div class="hs-honeypot".*?</div>','',fields,flags=re.S)
            fields=fields.replace('maxlength="4000"','maxlength="1500"')
            fields=re.sub(r'<button\b[^>]*type="submit"[^>]*>.*?</button>',f'<button class="hs-button hs-button--solid" type="button" data-hs-prepare-mail disabled>{escape(copy[1])}</button><a class="hs-button" data-hs-mail-draft hidden>{escape(copy[2])}</a>',fields,count=1,flags=re.S)
            fields=re.sub(r'<p data-status[^>]*>.*?</p>',f'<p data-status role="status" aria-live="polite">{escape(copy[0])}</p>',fields,count=1,flags=re.S)
            fields=fields.replace('</form>','</div>')
            return google_contact.contact_wrap(fields,lang) if DIRECT_GOOGLE else fields
        s,n=re.subn(r'<form\b[^>]*data-hs-contact[^>]*>.*?</form>',compose,s,count=1,flags=re.S)
        assert n==1 and 'data-hs-contact' not in s and 'data-hs-mailto' in s
    s=replace_html(s)
    if DIRECT_GOOGLE and route in M['privacy']['routes'].values():
        # A visible provider link accompanies the processor paragraph, not a loaded frame.
        processor=escape(analytics.processor_text(lang,google_contact.COPY[lang]['processor']) if ANALYTICS else google_contact.COPY[lang]['processor'],quote=True)
        label={'hu':'Google adatvédelmi tájékoztató','en':'Google privacy policy','de':'Google-Datenschutzerklärung'}[lang]
        assert s.count(processor)==1
        s=s.replace(processor,processor+f' <a href="https://policies.google.com/privacy" target="_blank" rel="noopener noreferrer">{escape(label)}</a>',1)
    if ANALYTICS and route in M['privacy']['routes'].values():
        s=s.replace(processor,processor+f' <a href="{analytics.PROVIDER_URL}" target="_blank" rel="noopener noreferrer">{escape(analytics.PROVIDER_LABEL[lang])}</a>',1)
    assert 'noindex' not in re.search(r'<meta name="robots"[^>]+>',s)[0]
    assert not re.search(r'<form\b|data-hs-contact',s,re.I),route
    if not ANALYTICS:assert not re.search(r'data-hs-analytics|hipstudio-analytics\.js',s,re.I),route
    else:assert 'googletagmanager.com' not in s,route
    assert s.count('</body>')==1
    s=s.replace('</body>',direct_contact(lang,route)+'</body>',1)
    p.write_text(s)
# The static release never serves the analytics runtime. Review artifacts keep it.
if not ANALYTICS:(DST/'assets/hipstudio-analytics.js').unlink()
# Remove dormant form submission logic as well, preserving only menu and archive UI.
runtime=DST/'assets/photography-focus.js'
js=runtime.read_text();marker="  const form=document.querySelector('[data-hs-contact]');"
assert js.count(marker)==1 and js.rstrip().endswith('})();')
# Static browser code has no network submission capability.
email_composer=r"""
  const composer=document.querySelector('[data-hs-mailto]');
  if(composer){
    const button=composer.querySelector('[data-hs-prepare-mail]'),draft=composer.querySelector('[data-hs-mail-draft]'),status=composer.querySelector('[data-status]');
    const locale=composer.dataset.language;
    const c={
      hu:{subject:'HIPStudio – megkeresés',labels:['Név','E-mail','Cég','Telefon','Szolgáltatás','Cél','Üzenet'],ready:'A levél elkészült. Nyissa meg a levelezőben, ellenőrizze, és küldje el.'},
      en:{subject:'HIPStudio – enquiry',labels:['Name','Email','Company','Phone','Service','Goal','Message'],ready:'Your email is prepared. Open it in your mail application, review it and send it.'},
      de:{subject:'HIPStudio – Anfrage',labels:['Name','E-Mail','Unternehmen','Telefon','Leistung','Ziel','Nachricht'],ready:'Die E-Mail ist vorbereitet. Öffnen Sie sie im E-Mail-Programm, prüfen Sie sie und versenden Sie sie.'}
    }[locale];
    const fields=['name','email','company','phone','service','goal','message'];
    const get=name=>composer.querySelector('[name="'+name+'"]');
    const original=status.textContent;
    const qs=new URLSearchParams(location.search);
    const alias={photo:'other',broadcast:'streaming',video:'production',business:'other'};
    const preset=alias[qs.get('service')]||qs.get('service');
    if([...get('service').options].some(o=>o.value===preset))get('service').value=preset;
    if([...get('goal').options].some(o=>o.value===qs.get('goal')))get('goal').value=qs.get('goal');
    const reset=()=>{draft.hidden=true;draft.removeAttribute('href');status.textContent=original;};
    composer.addEventListener('input',reset);composer.addEventListener('change',reset);
    button.disabled=false;
    button.addEventListener('click',()=>{
      for(const field of [...composer.querySelectorAll('input,select,textarea')])if(!field.reportValidity())return;
      const lines=fields.map((name,i)=>{const node=get(name);const value=node.tagName==='SELECT'?(node.value?node.selectedOptions[0].textContent.trim():''):node.value.trim();return value?c.labels[i]+': '+value:null;}).filter(Boolean);
      draft.href='mailto:info@hipstudio.hu,banhalmi.norbert@hipstudio.hu?subject='+encodeURIComponent(c.subject)+'&body='+encodeURIComponent(lines.join('\r\n'));
      draft.hidden=false;status.textContent=c.ready;draft.focus();
    });
  }
"""
js=js.split(marker,1)[0].replace('HIPStudio photography review shell. No external runtime requests in review.','HIPStudio static publication: local menu, reference archive and manual email composer.')+email_composer+(google_contact.JS if DIRECT_GOOGLE else '')+'})();\n'
if DIRECT_GOOGLE:
    stylesheet=DST/'assets/photography-focus.css'
    stylesheet.write_text(stylesheet.read_text()+google_contact.CSS)
assert 'fetch(' not in js and 'FormData' not in js and 'data-hs-contact' not in js
runtime.write_text(js)

# Existing unindexed preview-only retired paths remain notices, not false redirects.
plan=json.loads((R/'content/photography-focus-migrations.json').read_text());assert len(plan['routes'])==39
art=json.loads((R/'content/focus-art-handoff.json').read_text()); art_targets=art['targets']
assert art_targets=={'hu':'https://www.banhalmi.art/hu/exhibitions/ebredes.html','en':'https://www.banhalmi.art/exhibitions/ebredes.html','de':'https://www.banhalmi.art/de-at/exhibitions/ebredes.html'}
counts={'equivalent':0,'related':0,'identity':0,'external_art_handoff':0};published_rows=[]
def landing(target,kind,fragment=None,label='HIPStudio'):
    canonical=escape(target);addr=ORIGIN+canonical
    target=escape(target+('#'+fragment if fragment else ''));label=escape(label)
    if kind=='meta-refresh':
        return f'<!doctype html><html lang="hu"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="index,follow"><link rel="canonical" href="{addr}"><meta http-equiv="refresh" content="0;url={target}"><title>HIPStudio</title></head><body><main><p>Az oldal új címe: <a href="{target}">{label}</a></p></main></body></html>'
    return f'<!doctype html><html lang="hu"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,follow"><link rel="stylesheet" href="/assets/photography-focus.css"><title>HIPStudio — Az oldal megváltozott</title></head><body class="hs-focus"><main class="hs-wrap hs-section"><h1>Ez az oldal megváltozott.</h1><p>A korábbi oldal tartalma vagy szolgáltatási köre megváltozott. A jelenlegi, kapcsolódó szolgáltatás nem feltétlenül azonos a régivel.</p><a class="hs-button hs-button--solid" href="{target}">Kapcsolódó szolgáltatás</a><p><a href="/hu/kapcsolat/#request">Kapcsolat</a></p></main></body></html>'
def root_landing(target):
    # Preserve the immediate, crawlable static redirect. No script, tracking or
    # transient redirect explanation: the accessible link remains if navigation is blocked.
    assert target=='/hu/'
    addr=ORIGIN+target
    # The canonical Hungarian homepage already holds the reviewed localized
    # metadata. Copy it exactly for unfollowed link previews, not a second schema.
    head=(DST/'hu/index.html').read_text().split('</head>',1)[0]
    social=''.join(re.findall(r'<meta (?:name="description"|property="og:[^"]+"|name="twitter:[^"]+")[^>]*>',head))
    title=re.search(r'<title>[^<]+</title>',head).group()
    assert 'og:image:width' in social and 'social-20261230-hu.jpg' in social
    return '<!doctype html><html lang="hu"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="index,follow"><link rel="canonical" href="'+addr+'"><meta http-equiv="refresh" content="0;url='+target+'">'+title+social+'<style>body{margin:0;background:#fff;color:#1d1d1f;font-family:-apple-system,BlinkMacSystemFont,system-ui,sans-serif}main{min-height:100vh;display:grid;place-items:center}a{font-weight:700;font-size:1.75rem;color:#1d1d1f;text-decoration:none;padding:18px;opacity:0;animation:show .001s 1.2s forwards}a:focus-visible{opacity:1;animation:none;outline:2px solid #a28652;outline-offset:3px}a span{color:#8e713f}@keyframes show{to{opacity:1}}@media(forced-colors:active){a{color:LinkText}a span{color:LinkText}}</style></head><body><main><a href="'+target+'" aria-label="HIPStudio – kezdőlap"><span>HIP</span>Studio</a></main></body></html>'
def external_art_landing(target,lang):
    assert target==art_targets[lang]
    label={'hu':'Ébredés – BANHALMI ART','en':'Awakening – BANHALMI ART','de':'Erwachen – BANHALMI ART'}[lang]
    notice={'hu':'A művészi aktfotográfia önálló művészeti oldalra költözött. Ez nem HIPStudio időpontfoglalás.','en':'Artistic nude photography has moved to the independent art website. This is not a HIPStudio booking.','de':'Künstlerische Aktfotografie finden Sie auf der eigenständigen Kunstwebsite. Dies ist keine HIPStudio-Terminbuchung.'}[lang]
    return f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="index,follow"><meta name="referrer" content="no-referrer"><link rel="canonical" href="{escape(target)}"><meta http-equiv="refresh" content="0;url={escape(target)}"><title>{escape(label)}</title></head><body><main><h1>{escape(label)}</h1><p>{escape(notice)}</p><a href="{escape(target)}" rel="noreferrer">{escape(label)}</a></main></body></html>'
for row in plan['routes']:
    old=unquote(row['from']);target=row['to'];relation=row['relation']
    assert old.startswith('/') and '..' not in old and relation in counts
    assert target in primary or (relation=='external_art_handoff' and old in art['legacyRoutes'] and target==art_targets['hu'])
    counts[relation]+=1
    if relation=='external_art_handoff':
        p=DST/old.strip('/')/'index.html';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(external_art_landing(target,'hu'));mode='external_art_meta_refresh_0'
    elif relation=='identity':
        assert old.rstrip('/')+'/'==target;mode='canonical_identity'
    else:
        assert old.rstrip('/')+'/' not in primary
        p=DST/old.strip('/')/'index.html' if old!='/' else DST/'index.html';p.parent.mkdir(parents=True,exist_ok=True)
        mode='meta_refresh_0_permanent_signal' if relation=='equivalent' else 'noindex_manual_relevant_link'
        fragment=row.get('staticFragment');label=row.get('staticFallbackLabel','HIPStudio')
        if fragment:
            # One content-equivalent gallery: anchor outside closed details.
            assert old=='/muveszi-aktfotozas-galeria' and relation=='equivalent' and fragment=='artistic-portfolio'
            assert target in private and label=='Művészi portfólió (18+)'
            destination=(DST/target.strip('/')/'index.html').read_text()
            assert re.search(r'<section\b[^>]*id="artistic-portfolio"[^>]*><div class="hs-wrap"><details\b[^>]*data-private-gallery[^>]*><summary>',destination)
            assert not re.search(r'<details\b[^>]*data-private-gallery[^>]*\bopen(?:[\s=>])',destination)
        p.write_text(root_landing(target) if old=='/' else landing(target,'meta-refresh' if relation=='equivalent' else 'notice',fragment,label))
    published={'from':row['from'],'to':target,'relation':relation,'status':mode,'serverHttp301':False}
    if row.get('staticFragment'):published['navigationTarget']=target+'#'+row['staticFragment']
    published_rows.append(published)
assert counts=={'equivalent':15,'related':19,'identity':1,'external_art_handoff':4}
for lang,old in art['localizedAliases'].items():
    target=art_targets[lang];assert old not in primary and old not in {r['from'] for r in published_rows}
    p=DST/old.strip('/')/'index.html';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(external_art_landing(target,lang));published_rows.append({'from':old,'to':target,'relation':'external_art_handoff','status':'external_art_meta_refresh_0','serverHttp301':False,'source':'historical localized service slug'});counts['external_art_handoff']+=1
assert counts=={'equivalent':15,'related':19,'identity':1,'external_art_handoff':7}
(DST/'404.html').write_text('<!doctype html><html lang="hu"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,follow"><title>Az oldal nem található | HIPStudio</title><link rel="stylesheet" href="/assets/photography-focus.css"></head><body class="hs-focus"><main class="hs-wrap hs-section"><h1>Az oldal nem található.</h1><p><a href="/hu/">Vissza a kezdőlapra</a> · <a href="/hu/kapcsolat/#request">Kapcsolat</a></p></main></body></html>')
(DST/'.nojekyll').write_text('')
(DST/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+ORIGIN+'/sitemap.xml\n')
# Every sitemap loc is a real localized canonical human page; never add notices.
NS='http://www.sitemaps.org/schemas/sitemap/0.9';XHTML='http://www.w3.org/1999/xhtml';IMAGE='http://www.google.com/schemas/sitemap-image/1.1'
ET.register_namespace('',NS);ET.register_namespace('xhtml',XHTML);ET.register_namespace('image',IMAGE)
root=ET.Element('{'+NS+'}urlset')
class ImagePaths(HTMLParser):
    def __init__(self):super().__init__();self.images=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='img' and a.get('src','').startswith('/assets/') and re.search(r'\.(?:webp|jpe?g|png)$',a['src'],re.I):self.images.append(a['src'])
route_indexes={l:json.loads((DST/f'routes-{l}.json').read_text()) for l in langs}
by_key={l:{r['key']:r['canonical'] for r in route_indexes[l]['routes']} for l in langs}
for l in langs:
    for r in route_indexes[l]['routes']:
        canonical=r['canonical'];path=urlsplit(canonical).path
        assert path in primary and canonical==ORIGIN+path
        el=ET.SubElement(root,'{'+NS+'}url');ET.SubElement(el,'{'+NS+'}loc').text=canonical
        if r['key'] in ('portrait','brand','event','production','podcast','stream','references','home','contact','legal') or (ANALYTICS and (r['key']=='trust' or path in M['privacy']['routes'].values())):
            ET.SubElement(el,'{'+NS+'}lastmod').text='2026-12-30'
        for alt in langs:ET.SubElement(el,'{'+XHTML+'}link',{'rel':'alternate','hreflang':alt,'href':by_key[alt][r['key']]})
        ET.SubElement(el,'{'+XHTML+'}link',{'rel':'alternate','hreflang':'x-default','href':by_key['hu'][r['key']]})
        ip=ImagePaths();ip.feed((DST/path.strip('/')/'index.html').read_text())
        for image in dict.fromkeys(ip.images):
            assert (DST/image.lstrip('/')).is_file()
            node=ET.SubElement(el,'{'+IMAGE+'}image');ET.SubElement(node,'{'+IMAGE+'}loc').text=ORIGIN+image
ET.ElementTree(root).write(DST/'sitemap.xml',encoding='utf-8',xml_declaration=True)
# Align public discovery documents and state with the actual static-only scope.
for l in langs:
    p=DST/f'routes-{l}.json';v=update_json(route_indexes[l]);v['status']='public_indexable_static';write_json(p,v)
for name in ('entity.json','entity-hu.json','entity-en.json','entity-de.json'):
    p=DST/name;write_json(p,update_json(json.loads(p.read_text())))
llms=DST/'llms.txt';s=replace_plain(llms.read_text());assert '# HIPStudio digital content production agency — review only, not for indexing' in s
s=s.replace('# HIPStudio digital content production agency — review only, not for indexing','# HIPStudio digital content production agency — public website')
if ANALYTICS:s+='\n## Optional analytics\nGoogle Analytics loads only after explicit consent, for canonical page views and fixed service, enquiry, gallery and video activation clicks. No form fields or URL queries are sent; no advertising measurement. See the localized privacy policy.\n'
llms.write_text(s)
ai=DST/'ai.txt';s=ai.read_text();assert 'HIPStudio review only / nem éles előnézet / Vorschau ohne Veröffentlichung.' in s
if ANALYTICS:s=s.replace('Human verification; no form transmission, third-party analytics or public AI training licence granted.','Human verification; optional consent-based analytics and contact form are described in the privacy policy; no public AI training licence granted.')
ai.write_text(s.replace('HIPStudio review only / nem éles előnézet / Vorschau ohne Veröffentlichung.','HIPStudio public static website / nyilvános statikus weboldal / öffentliche statische Website.'))
write_json(DST/'migration-plan.json',{'status':'PUBLIC_STATIC_MIGRATION_NOT_SERVER_HTTP_301','canonicalOrigin':ORIGIN,'counts':counts,'routes':published_rows,'futureFullEdgeRedirects':'not activated; separate gate remains closed'})
M['mode']=F['mode']='static_publication';F['publicationApproved']=True;F['indexingApproved']=True;F['publicationScope']='static_email_phone_only';F['analyticsActivation']='not enabled; separate verified configuration and consent required'
F['analyticsConfigured']=ANALYTICS
if ANALYTICS:F['analyticsActivation']='basic_explicit_opt_in'
M['quoteRequest']['pages']=0;M['quoteRequest']['contactMode']=google_contact.mode(DIRECT_GOOGLE);M['quoteRequest']['webFormPublished']=False;M['quoteRequest']['manualEmailComposer']=True;M['quoteRequest']['manualEmailRecipients']=['info@hipstudio.hu','banhalmi.norbert@hipstudio.hu']
if DIRECT_GOOGLE:
    F['publicationScope']='static_google_hosted_contact_embed_on_contact_load'
    M['quoteRequest']['externalGoogleFormLink']=False
    M['quoteRequest']['inlineWebFormPublished']=False
    M['quoteRequest']['externalGoogleFormEmbeddedOnContactLoad']=True
    M['quoteRequest']['externalGoogleFormVisitorCopy']='localized_after_internal_acceptance'
    M['quoteRequest']['externalGoogleFormVisitorCopyDeliveryGuaranteed']=False
    M['quoteRequest']['externalGoogleFormLanguages']=list(langs)
    M['quoteRequest']['externalGoogleFormNoCustomerDatabase']=True
    llms.write_text(llms.read_text()+'\n## Contact and privacy / Kapcsolat / Kontakt\n'+ '\n'.join(f'- {l}: {ORIGIN+routes["contact"][l]} — {google_contact.COPY[l]["contact"]}' for l in langs)+'\n')
for legacy in M['photographyFocusLegacy']:
    legacy['status']='public_noindex_legacy_notice_not_server_redirect'
write_json(DST/'platform-build.json',M)
# Exact-live parity manifest: canonical routes, intended legacy paths, legal machine
# surfaces and core assets. Public paths only, no hidden configuration or source data.
files={route:route.strip('/')+'/index.html' for route in sorted(primary)}
files['/']='index.html'
for row in published_rows:
    old=unquote(row['from'])
    if old=='/' or row['relation']=='identity':continue
    files[old.rstrip('/')+'/']=old.strip('/')+'/index.html'
for name in ('archive-documents.json','robots.txt','sitemap.xml','llms.txt','ai.txt','migration-plan.json','platform-build.json','image-rights.json','entity.json','entity-hu.json','entity-en.json','entity-de.json','routes-hu.json','routes-en.json','routes-de.json','full-reference-hu.json','full-reference-en.json','full-reference-de.json','404.html','assets/photography-focus.css','assets/photography-focus.js','assets/focus-home-illustrations/hero.svg','assets/focus-home-illustrations/social.jpg','assets/focus-reference-source-captures/reference-entry-9a98231d01067d21d5d3.webp'):
    files['/'+name]=name
for record in json.loads((R/'audit/reference-visual-supplement-2026-12-31.json').read_text())['records']:
    path=record['currentPath'];files[path]=path.lstrip('/')
if ANALYTICS:files['/assets/hipstudio-analytics.js']='assets/hipstudio-analytics.js'
for lang in langs:
    name=f'assets/focus-home-illustrations/social-20261230-{lang}.jpg';files['/'+name]=name
for image in sorted((DST/'assets/focus-reference-owner-photos').glob('*.webp'))+sorted((DST/'assets/focus-reference-illustrations').glob('*.svg'))+sorted((DST/'assets/focus-team-portraits').glob('*.webp'))+sorted((DST/'assets/focus-partner-portfolio').glob('*.webp'))+sorted((DST/'assets/focus-service-videos').glob('*.webp'))+[DST/'assets/focus-home-illustrations/production.svg',DST/'assets/focus-home-illustrations/production-social.jpg']:
    name=str(image.relative_to(DST))
    files['/'+name]=name
archive_media=json.loads((R/'content/focus-archive-media.json').read_text())
for record in [archive_media['audio']]+[v['poster'] for v in archive_media['videos'] if 'poster' in v]:
    path='assets/focus-archive-media/'+record['file'];files['/'+path]=path
for record in json.loads((R/'content/focus-home-hero-film.json').read_text()).values():
    if isinstance(record,dict) and 'path' in record:files[record['path']]=record['path'].lstrip('/')
archive_sources=json.loads((R/'content/focus-wix-local-sources.json').read_text())['documents']
for record in archive_sources:
    for path in record['paths'].values():files[path]=path.lstrip('/')
digests={route:hashlib.sha256((DST/filename).read_bytes()).hexdigest() for route,filename in sorted(files.items())}
write_json(DST/'static-publication.json',{'status':'PUBLIC_INDEXABLE_STATIC_GOOGLE_FORM_EMBED_ON_CONTACT_LOAD' if DIRECT_GOOGLE else 'PUBLIC_INDEXABLE_STATIC_EMAIL_PHONE','sourceCommit':revision,'canonicalOrigin':ORIGIN,'primaryRoutes':45,'legacy':counts,'publicationApproved':True,'indexingApproved':True,'contactMode':google_contact.mode(DIRECT_GOOGLE),'contactEndpointConfigured':False,'analyticsConfigured':ANALYTICS,'serverHttp301':False,'fullBackendAndEdgeRelease':'separate_gate_remains_closed','sha256':digests})
assert not (DST/'CNAME').exists()
print('Owner-approved static publication prepared: 45 indexable canonical URLs, 15 equivalent redirects, 19 related notices and seven approved external ART HTML handoffs; '+('automatic Google contact embed and manual email fallback with localized visitor copy; ' if DIRECT_GOOGLE else '')+'no inline form or HTTP 301; '+('explicit consent-only analytics.' if ANALYTICS else 'no analytics.'))
