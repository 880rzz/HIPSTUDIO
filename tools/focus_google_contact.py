"""Opt-in Google-hosted contact embed and standalone fallback; never enables the edge/form backend."""
from pathlib import Path
from html import escape
from urllib.parse import urlencode,urlsplit
import json,os,re

R=Path(__file__).resolve().parents[1]
P=R/'content/focus-contact-google-link.json'
LANGS=('hu','en','de')
SERVICE_GOALS={'portrait':'goal-portrait','brand':'goal-brand','event':'goal-event','production':'goal-production','podcast':'goal-podcast','streaming':'goal-stream','other':'goal-other'}
ROUTE_SERVICE={'portrait':'portrait','brand':'brand','event':'event','production':'production','podcast':'podcast','stream':'streaming','private':'portrait'}
COPY={
  "hu": {
    "cta": "Kapcsolatfelvételi űrlap megnyitása",
    "intro": "Az üzenetet a HIPStudio Google által működtetett űrlapján küldheti el. Az űrlapot ezen az oldalon, külön kattintással jelenítheti meg. Az űrlap betöltésekor a Google hálózati és eszközadatokat is kezelhet; az adatokat a Google által működtetett űrlapon adja meg. Az e-mail címét kétszer adja meg. Az elfogadott megkeresésről e-mailes másolatot küldünk.",
    "manual": "Inkább saját levelezőprogrammal írnék",
    "service": "Űrlap megnyitása",
    "external": "A Google által működtetett űrlap új ablakban nyílik meg.",
    "trust": "A GitHub Pages-en elérhető honlap nem továbbít űrlapadatokat, nem futtat analitikát. A külső videókat csak az Ön külön kattintására tölti be. A Google Apps Script űrlap a Kapcsolat oldalon, külön kattintásra, beágyazva töltődik be; külön ablakban is megnyitható. A hivatkozásban csak a nyelv, az esetleg kiválasztott szolgáltatás, illetve cél és a beágyazás véletlen technikai azonosítója szerepel, személyes vagy üzenetadat nem. A Google Apps Script a megkeresést két HIPStudio üzleti postafiókba továbbítja; az elfogadott megkeresésről a megadott, megerősített e-mail címre másolatot küld, külön ügyféladatbázis nélkül. A kézi e-mail küldés és telefonos kapcsolatfelvétel továbbra is rendelkezésre áll.",
    "contact": "A Kapcsolat oldalon külön kattintással betölthető Google Apps Script űrlapon küldhet megkeresést. Ez név, kétszer megadott e-mail cím, szolgáltatás, cél, üzenet, az adatkezelési tájékoztató tudomásulvétele és az e-mail cím használati jogosultságának megerősítése megadását kéri; a cég és telefon opcionális. A hivatkozás csak a nyelvet, az esetleges szolgáltatás/cél előválasztást és a beágyazás véletlen technikai azonosítóját viszi át, személyes vagy üzenetadatot nem. A kézi e-mail lehetősége változatlan.",
    "processor": "A honlap statikus tárhelyszolgáltatója a GitHub Pages. A külön kattintásra betöltött, beágyazott vagy külön megnyitott Google Apps Script felületen a Google kezeli és továbbítja az űrlapadatokat a HIPStudio két üzleti postafiókjába. Az elfogadott megkeresésről másolatot küldünk a kétszer megadott e-mail címére; biztonsági okból a hivatkozások nem kattinthatók. A kézbesítés nem garantált, a felület külön jelzi a megkeresés és a másolat küldésének állapotát. A megkeresés tartalmát a levelezésben kezeljük, külön ügyféladatbázisban, táblázatban vagy AI-rendszerben nem tároljuk. A rendszer időleges, kulccsal védett technikai kérésazonosítókat, a címhez kapcsolódó kulccsal álnevesített napi számlálót és összesített küldésszámlálókat használ; a másolat címként naponta egyszer küldhető. A kérésállapot 30 percig, a rövid számlálók 10 perces ablakban, a napi számlálók UTC éjfélig érvényesek; az időzített takarítás névleges gyakorisága 15 perc. A Google a saját technikai adatkezelési feltételei alapján hálózati és eszközadatokat is kezelhet. A GitHub hivatalos tájékoztatása szerint a Pages a látogatók IP-címét biztonsági célból naplózza és tárolja. A HIPStudio nem működtet saját látogatói analitikát. A szolgáltatók adatkezelési feltételeiről a hivatalos adatvédelmi tájékoztatókban, az adatfeldolgozók szerződéses feltételeiről és az esetleges nemzetközi adattovábbításról az adatkezelőnél tájékozódhat."
  },
  "en": {
    "cta": "Open the enquiry form",
    "intro": "Send your enquiry using HIPStudio’s Google-hosted form. Display the form on this page with a separate click. Google may process network and device information when the form loads; enter your details in the Google-hosted form. Enter your email address twice. We send an email copy of the accepted enquiry.",
    "manual": "I would rather use my own email application",
    "service": "Open enquiry form",
    "external": "The Google-hosted form opens in a new tab.",
    "trust": "The GitHub Pages website does not transmit form data or run analytics; external videos load only after your separate click. The Google Apps Script form loads inside the Contact page only after a separate click; it can also open in a separate tab. Only the language, any selected service and goal, and a random technical embedding identifier are carried in the link, never personal information or message content. Google Apps Script forwards enquiries to two HIPStudio business inboxes; after acceptance, it sends a copy to the confirmed email address, without keeping a separate customer database. You can still email us manually or call us.",
    "contact": "You can submit an enquiry using the Google Apps Script form loaded after a separate click on the Contact page. It asks for your name, email entered twice, service, goal, message, acknowledgement of the privacy notice and confirmation that you are authorised to use the email address; company and telephone are optional. Only the language, any service or goal preselection and a random technical embedding identifier are carried in the link, never personal information or message content. Manual email remains available.",
    "processor": "GitHub Pages provides static hosting. When you activate the embedded or separately opened Google Apps Script form, Google handles and forwards the form data to two HIPStudio business inboxes. After acceptance we send a copy to the email address you entered twice; links are defanged for security. Delivery is not guaranteed; the form reports enquiry and copy sending status separately. We handle the enquiry in email, without a separate customer database, spreadsheet or AI storage. The system uses short-lived keyed technical request identifiers, a keyed pseudonymous daily address counter and aggregate submission counters; one copy per address per day can be sent. Individual request state expires after 30 minutes, short counters use a 10-minute window and daily counters expire at UTC midnight; scheduled cleanup has a nominal interval of 15 minutes. Google may also process network and device information under its own technical processing terms. GitHub states that Pages records and stores visitor IP addresses for security. HIPStudio does not run its own visitor analytics. See the providers’ official privacy information for technical processing; contact the controller for precise contractual processor terms and possible international transfers."
  },
  "de": {
    "cta": "Anfrageformular öffnen",
    "intro": "Senden Sie Ihre Anfrage über das bei Google gehostete HIPStudio-Formular. Mit einem gesonderten Klick wird das Formular auf dieser Seite angezeigt. Beim Laden kann Google Netzwerk- und Geräteinformationen verarbeiten; geben Sie Ihre Daten im bei Google gehosteten Formular ein. Geben Sie Ihre E-Mail-Adresse zweimal ein. Nach Annahme der Anfrage senden wir Ihnen eine Kopie per E-Mail.",
    "manual": "Ich möchte lieber mein E-Mail-Programm verwenden",
    "service": "Anfrageformular öffnen",
    "external": "Das bei Google gehostete Formular öffnet sich in einem neuen Tab.",
    "trust": "Die auf GitHub Pages gehostete Website übermittelt keine Formulardaten und verwendet keine Analyse; externe Videos laden erst nach Ihrem gesonderten Klick. Das Google Apps Script-Formular wird erst nach gesondertem Klick auf der Kontaktseite eingebettet geladen; es lässt sich auch in einem separaten Tab öffnen. Der Link enthält nur die Sprache, gegebenenfalls die gewählte Leistung und das Ziel sowie eine zufällige technische Einbettungskennung, niemals personenbezogene Daten oder Nachrichteninhalte. Google Apps Script leitet Anfragen an zwei HIPStudio-Geschäftspostfächer weiter; nach Annahme der Anfrage sendet es eine Kopie an die bestätigte E-Mail-Adresse, ohne separate Kundendatenbank. Sie können uns weiterhin per E-Mail oder telefonisch kontaktieren.",
    "contact": "Sie können eine Anfrage über das auf der Kontaktseite nach gesondertem Klick geladene Google Apps Script-Formular senden. Es benötigt Ihren Namen, die zweimal eingegebene E-Mail-Adresse, Leistung, Ziel, Nachricht, die Kenntnisnahme der Datenschutzhinweise und die Bestätigung, dass Sie die Adresse verwenden dürfen; Unternehmen und Telefon sind freiwillig. In den Link gelangen nur die Sprache, gegebenenfalls die vorausgewählte Leistung und das Ziel sowie eine zufällige technische Einbettungskennung, niemals personenbezogene Daten oder Nachrichteninhalte. Die manuelle E-Mail bleibt möglich.",
    "processor": "GitHub Pages stellt das statische Hosting bereit. Beim Aktivieren des eingebetteten oder separat geöffneten Google Apps Script-Formulars verarbeitet Google die Formulardaten und leitet sie an zwei HIPStudio-Geschäftspostfächer weiter. Nach Annahme senden wir eine Kopie an die zweimal eingegebene E-Mail-Adresse; Links sind aus Sicherheitsgründen nicht anklickbar. Die Zustellung ist nicht garantiert; das Formular zeigt den Versandstatus der Anfrage und der Kopie getrennt an. Wir bearbeiten Anfragen per E-Mail, ohne separate Kundendatenbank, Tabelle oder KI-Speicherung. Das System verwendet kurzlebige, schlüsselgeschützte technische Anfragekennungen, einen schlüsselbasiert pseudonymisierten täglichen Adresszähler und aggregierte Sendezähler; pro Adresse und Tag kann eine Kopie versandt werden. Der individuelle Anfragestatus läuft nach 30 Minuten ab, Kurzzähler verwenden ein 10-Minuten-Fenster und die Tageszähler laufen um Mitternacht UTC ab; die geplante Bereinigung erfolgt nominell alle 15 Minuten. Google kann Netzwerk- und Geräteinformationen nach seinen eigenen technischen Verarbeitungsbedingungen verarbeiten. GitHub gibt an, dass Pages die IP-Adressen der Besucher zu Sicherheitszwecken protokolliert und speichert. HIPStudio betreibt keine eigene Besucheranalyse. Die offiziellen Datenschutzhinweise der Anbieter informieren über die technische Verarbeitung; genaue vertragliche Informationen zu Auftragsverarbeitern und möglichen internationalen Übermittlungen erhalten Sie beim Verantwortlichen."
  }
}

def config():
    x=json.loads(P.read_text())
    assert set(x)=={'version','endpoint','backendVersion','backendSourceSha256','backendHealthVerified','ownerPublicationApproved','dualRecipientSendVerified','ownerAliasDestinationConfirmed', 'infoInboxReceiptIndependentlyVerified','privacyNoticeReviewed','visitorCopySentVerified','visitorCopyInboxVerified'}
    assert x['version']=='hipstudio-direct-google-form-embed-v3' and x['backendVersion']=='10.5'
    assert x['backendSourceSha256']=='1ba8eb4b76e3fea0116adde9efcba197c503bda392c44f34e293717efde1def6'
    u=urlsplit(x['endpoint'])
    assert u.scheme=='https' and u.netloc=='script.google.com' and re.fullmatch(r'/macros/s/AKfy[A-Za-z0-9_-]{20,200}/exec',u.path) and not u.query and not u.fragment
    assert all(type(x[k]) is bool for k in ('backendHealthVerified','ownerPublicationApproved','dualRecipientSendVerified','ownerAliasDestinationConfirmed', 'infoInboxReceiptIndependentlyVerified','privacyNoticeReviewed','visitorCopySentVerified','visitorCopyInboxVerified'))
    if x['ownerPublicationApproved']:
        assert all(x[k] for k in ('backendHealthVerified','dualRecipientSendVerified', 'ownerAliasDestinationConfirmed','privacyNoticeReviewed','visitorCopySentVerified','visitorCopyInboxVerified')), 'Direct Google link release gate is incomplete'
    return x

def enabled():
    x=config()
    preview=os.environ.get('HIP_CONTACT_DIRECT_LINK_LOCAL_PREVIEW')
    if preview:
        assert preview=='1' and os.environ.get('GITHUB_ACTIONS')!='true', 'Local preview is forbidden in CI'
        assert x['backendHealthVerified']
    return x['ownerPublicationApproved'] or bool(preview)

def mode(active):
    return 'google_hosted_embedded_on_request' if active else 'email_phone'

def url(lang,service=None,goal=None):
    assert lang in LANGS
    q={'lang':lang}
    if service in SERVICE_GOALS:q['service']=service
    if goal in SERVICE_GOALS.values():q['goal']=goal
    return config()['endpoint']+'?'+urlencode(q)

def link(lang,service=None,goal=None,contact=False):
    c=COPY[lang];label=c['cta'] if contact else c['service']
    return f'<a class="hs-button hs-button--solid" data-hs-google-contact{" data-google-contact-primary" if contact else ""} href="{escape(url(lang,service,goal),quote=True)}" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">{escape(label)}</a>'

EMBED_COPY={
 'hu':('Űrlap megjelenítése','Betöltés…','Nem sikerült betölteni az űrlapot. Kérjük, nyissa meg külön ablakban, vagy írjon e-mailt.','HIPStudio kapcsolati űrlap','Megnyitás külön ablakban'),
 'en':('Display enquiry form','Loading…','The form could not be loaded. Please open it in a separate tab or email us.','HIPStudio enquiry form','Open in a separate tab'),
 'de':('Anfrageformular anzeigen','Wird geladen…','Das Formular konnte nicht geladen werden. Bitte öffnen Sie es in einem separaten Tab oder schreiben Sie uns eine E-Mail.','HIPStudio Anfrageformular','In separatem Tab öffnen'),
}
def contact_wrap(fields,lang):
    c=COPY[lang];open_label,loading,error,title,standalone=EMBED_COPY[lang]
    launch=f'<button class="hs-button hs-button--solid" type="button" data-google-contact-embed-open hidden aria-controls="hs-google-form-frame" aria-expanded="false">{escape(open_label)}</button>'
    frame=f'<div id="hs-google-form-frame" data-google-contact-embed-panel data-title="{escape(title,quote=True)}" data-loading="{escape(loading,quote=True)}" data-error="{escape(error,quote=True)}" hidden><p role="status" aria-live="polite" data-google-contact-embed-status></p></div>'
    fallback=link(lang,contact=True).replace("hs-button hs-button--solid","hs-button").replace(escape(c['cta']),escape(standalone))
    return f'<div class="hs-google-contact-panel"><p>{escape(c["intro"])}</p>{launch}{frame}{fallback}<details class="hs-contact-manual" data-hs-manual-fallback><summary>{escape(c["manual"])}</summary>{fields}</details></div>'

def service_link(html,lang,service):
    if service not in SERVICE_GOALS:return html
    marker='<div class="hs-actions hs-service-contact-actions">'
    assert html.count(marker)==1
    old='<a class="hs-button hs-button--solid" href="mailto:info@hipstudio.hu"'
    assert html.count(old)==1
    html=html.replace(old,'<a class="hs-button" href="mailto:info@hipstudio.hu"',1)
    return html.replace(marker,marker+link(lang,service,SERVICE_GOALS[service])+f'<span class="hs-google-external-note">{escape(COPY[lang]["external"])}</span>',1)

CSS="""
.hs-google-contact-panel{display:grid;gap:1rem;justify-items:start}
.hs-google-contact-panel>p{margin:0}
.hs-google-contact-panel [hidden]{display:none!important}
[data-google-contact-embed-panel]{width:100%;min-width:0}
[data-google-contact-embed-panel] iframe{display:block;width:100%;height:240px;border:0;border-radius:10px;background:#fff}
[data-google-contact-embed-panel] [role=status]:empty{display:none}
body:has([data-google-contact-embed-open][aria-expanded=true]) .hs-direct-contact{display:none}
.hs-contact-manual{width:100%;border:1px solid rgba(95,95,95,.24);border-radius:10px;padding:1rem;margin-top:.4rem}
.hs-contact-manual>summary{cursor:pointer;font-weight:600;line-height:1.55}
.hs-contact-manual[open]>.hs-form{margin-top:1rem}
.hs-google-external-note{flex-basis:100%;font-size:.875rem;line-height:1.5;order:4}
"""
JS=r"""
  // Only preselect fixed non-PII enums on this explicitly linked form.
  const googleLink=document.querySelector('[data-google-contact-primary]');
  if(googleLink){
    const target=new URL(googleLink.href);
    const qs=new URLSearchParams(location.search);
    const services=new Set(['portrait','brand','event','production','podcast','streaming','other']);
    const goals=new Set(['goal-portrait','goal-brand','goal-event','goal-production','goal-podcast','goal-stream','goal-other']);
    const alias={photo:'other',broadcast:'streaming',video:'production',business:'other'};
    const raw=qs.get('service'),service=Object.prototype.hasOwnProperty.call(alias,raw)?alias[raw]:raw,goal=qs.get('goal');
    if(services.has(service))target.searchParams.set('service',service);
    if(goals.has(goal))target.searchParams.set('goal',goal);
    googleLink.href=target.href;
    const launch=document.querySelector('[data-google-contact-embed-open]');
    const panel=document.querySelector('[data-google-contact-embed-panel]');
    if(launch&&panel&&window.crypto?.getRandomValues){
      launch.hidden=false;
      launch.addEventListener('click',()=>{
        if(launch.getAttribute('aria-expanded')==='true')return;
        launch.setAttribute('aria-expanded','true');
        launch.disabled=true;
        const status=panel.querySelector('[data-google-contact-embed-status]');
        const channel=Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,'0')).join('');
        const embed=new URL(target.href);embed.searchParams.set('embed',channel);
        const frame=document.createElement('iframe');
        frame.title=panel.dataset.title;
        frame.referrerPolicy='no-referrer';
        frame.setAttribute('sandbox','allow-scripts allow-same-origin allow-forms allow-popups allow-popups-to-escape-sandbox');
        panel.hidden=false;status.textContent=panel.dataset.loading;
        let peer=null,peerOrigin='',connected=false;
        const permittedOrigin=o=>o==='https://script.google.com'||/^https:\/\/[a-z0-9-]+-script\.googleusercontent\.com$/.test(o)||o==='https://script.googleusercontent.com';
        const listener=e=>{
          if(!e.source||!permittedOrigin(e.origin)||!e.data||e.data.channel!==channel)return;
          if(e.data.hipstudioEmbed==='hello'&&!peer){
            peer=e.source;peerOrigin=e.origin;
            peer.postMessage({hipstudioEmbed:'accept',channel},peerOrigin);
          }
          if(e.source!==peer||e.origin!==peerOrigin)return;
          if(e.data.hipstudioEmbed==='hello'&&!connected)peer.postMessage({hipstudioEmbed:'accept',channel},peerOrigin);
          if(e.data.hipstudioEmbed==='height'&&Number.isFinite(e.data.height)&&e.data.height>=80){
            connected=true;status.textContent='';
            frame.style.height=Math.min(6000,Math.ceil(e.data.height))+'px';
          }
        };
        window.addEventListener('message',listener);
        frame.src=embed.href;panel.append(frame);
        setTimeout(()=>{
          if(connected)return;
          window.removeEventListener('message',listener);
          frame.remove();status.textContent=panel.dataset.error;
          launch.disabled=false;launch.setAttribute('aria-expanded','false');
        },15000);
      });
    }
  }
"""
