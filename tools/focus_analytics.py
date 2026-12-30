"""Separate owner-approved HIPStudio GA4 static publication gate.

The original Wix marketing tag and current Google Analytics stream were independently
matched; only the public measurement ID is stored here. No account IDs or secrets.
"""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[1]
APPROVAL_PATH=R/'content/focus-analytics-publication.json'
EXPECTED={
    'version':'hipstudio-ga4-basic-consent-v1',
    'ownerApprovalDate':'2026-12-30',
    'canonicalOrigin':'https://www.hipstudio.hu',
    'measurementId':'G-S8Y4R4RXVM',
    'sourceWixDomain':'hipstudio.hu',
    'sameWebStreamVerified':True,
    'enhancedMeasurementDisabled':True,
    'mode':'basic_explicit_opt_in',
    'scope':'canonical_page_views_standard_session_metrics_and_fixed_first_party_click_events',
    'advertisingConsent':False,
}
def enabled(root=R):
    p=Path(root)/'content/focus-analytics-publication.json'
    if not p.exists():return False
    record=json.loads(p.read_text())
    assert record==EXPECTED, 'GA4 requires exact owner approval, verified original stream, and enhanced measurement disabled'
    return True

TRUST={
 'hu':'A GitHub Pages-en elérhető honlap nem továbbít űrlapadatokat. A Google Analytics statisztikai mérése kizárólag az Ön külön hozzájárulásával indulhat; elutasításakor a Google-mérési címke nem töltődik be.',
 'en':'The GitHub Pages website does not transmit form data. Optional Google Analytics statistics run only after your separate consent; if you reject, the Google measurement tag does not load.',
 'de':'Die auf GitHub Pages gehostete Website übermittelt keine Formulardaten. Die optionale Google-Analytics-Statistik startet nur nach Ihrer gesonderten Einwilligung; bei Ablehnung wird der Google-Mess-Tag nicht geladen.'
}
NOTICE={
 'hu':'A korábbi HIPStudio Google Analytics 4 adatfolyamot kizárólag az Ön előzetes, önkéntes hozzájárulásával használjuk a nyilvános oldalak megtekintésének, látogatottságának és forgalmi forrásainak mérésére (GDPR 6. cikk (1) a)). A Google mérési címke hozzájárulás nélkül nem töltődik be és nem küld mérési kérést. Hozzájárulás esetén a Google kezelhet technikai böngésző- és eszközadatokat, véletlenszerű sütiazonosítókat, a nyilvános oldalcímet, időpontot és szokásos munkamenet-statisztikákat, valamint előre meghatározott, személyes adatot nem tartalmazó kattintási kategóriákat (szolgáltatás, ajánlatkérés, galéria megnyitása, videó aktiválása); a külső hivatkozó oldalnak csak a domainjét adjuk meg. Lekérdezési paramétereket tartalmazó URL-en nem indítjuk el az analitikát. Űrlapmezőket, üzeneteket, e-mail címeket, keresési kifejezéseket, tényleges videólejátszást, letöltéseket és kimenő kattintásokat nem mérünk; reklámcélú tárolás, személyre szabott hirdetés és remarketing nincs engedélyezve a honlap mérési integrációjában. A hozzájárulás választását az Ön böngészőjében tároljuk; a mérési sütik lejárata legfeljebb 180 nap, nem hosszabbodik meg minden látogatáskor. A Google Analytics ellenőrzött beállítása szerint az eseményadatok megőrzése 2 hónap, a felhasználói adatoké 14 hónap; utóbbi időszak új felhasználói aktivitáskor újraindul. A legtöbb összesített standard jelentésre e megőrzési korlátok nem vonatkoznak. A további megőrzési és szerződéses feltételekről az adatkezelő ad tájékoztatást. A lábléc Analitika beállításai pontjában Önt bármikor megilleti a visszavonás, ami leállítja a további mérést és törli a mérési sütiket ezen a domainen; a már elküldött adatok kezelésének jogszerűségét a visszavonás nem érinti.',
 'en':'We use the existing HIPStudio Google Analytics 4 stream solely with your prior, voluntary consent to measure views, traffic and traffic sources on public pages (GDPR Article 6(1)(a)). Without consent the Google measurement tag does not load or send measurement requests. If you consent, Google may process technical browser and device data, random cookie identifiers, the public page title and path, time and standard session statistics, and fixed non-personal click categories (service navigation, quote request CTA, gallery opening and video activation); we provide only the origin of an external referring site. Analytics does not initialize on URLs containing query parameters. We do not measure form fields, messages, email addresses, search terms, actual video playback, file downloads, or outbound clicks; advertising storage, personalized ads and remarketing are disabled in this website’s measurement integration. Your consent choice is stored in your browser; measurement cookies expire after at most 180 days without being extended on every visit. The verified Google Analytics retention settings are 2 months for event data and 14 months for user data; the user-data period resets on new user activity. These settings do not apply to most aggregated standard reports. The controller can provide further retention and contractual information. You can withdraw consent at any time using Analytics preferences in the footer; this stops further measurement and removes measurement cookies on this domain. Withdrawal does not affect the lawfulness of processing before withdrawal.',
 'de':'Wir nutzen den bestehenden HIPStudio Google-Analytics-4-Datenstrom ausschließlich mit Ihrer vorherigen, freiwilligen Einwilligung zur Messung von Seitenaufrufen, Besuchszahlen und Zugriffsquellen öffentlicher Seiten (Art. 6 Abs. 1 lit. a DSGVO). Ohne Einwilligung wird der Google-Mess-Tag nicht geladen und sendet keine Messanfragen. Bei Einwilligung kann Google technische Browser- und Gerätedaten, zufällige Cookie-Kennungen, den öffentlichen Seitentitel und Seitenpfad, Zeitpunkte und übliche Sitzungsstatistiken sowie fest definierte Klickkategorien ohne personenbezogene Angaben (Leistungsnavigation, Angebotsanfrage-Schaltfläche, Galerieöffnung und Videoaktivierung) verarbeiten; bei externen Verweisen übermitteln wir nur deren Herkunfts-Domain. Bei URLs mit Abfrageparametern wird die Analyse nicht gestartet. Formularfelder, Nachrichten, E-Mail-Adressen, Suchbegriffe, tatsächliche Videowiedergabe, Downloads sowie ausgehende Klicks werden nicht gemessen; Werbespeicherung, personalisierte Werbung und Remarketing sind in der Messintegration dieser Website deaktiviert. Ihre Einwilligungsauswahl speichern wir in Ihrem Browser; Mess-Cookies laufen spätestens nach 180 Tagen ab, ohne bei jedem Besuch verlängert zu werden. Die überprüfte Google-Analytics-Einstellung beträgt 2 Monate für Ereignisdaten und 14 Monate für Nutzerdaten; letztere Frist beginnt bei neuer Nutzeraktivität erneut. Für die meisten aggregierten Standardberichte gelten diese Aufbewahrungsfristen nicht. Über weitere Aufbewahrungs- und Vertragsbedingungen informiert der Verantwortliche. Sie können Ihre Einwilligung jederzeit über Analyse-Einstellungen in der Fußzeile widerrufen. Dadurch wird die weitere Messung beendet und Mess-Cookies dieser Domain werden gelöscht. Die Rechtmäßigkeit der Verarbeitung vor dem Widerruf bleibt unberührt.'
}
PROVIDER_LABEL={'hu':'Hogyan használja a Google a partnerek webhelyeiről származó adatokat?','en':'How Google uses information from partner websites','de':'Wie Google Informationen von Partner-Websites nutzt'}
PROVIDER_URL='https://policies.google.com/technologies/partner-sites'
OLD_NO_ANALYTICS={
 'hu':'A HIPStudio nem működtet saját látogatói analitikát.',
 'en':'HIPStudio does not run its own visitor analytics.',
 'de':'HIPStudio betreibt keine eigene Besucheranalyse.'
}
OLD_TRUST_PREFIX={
 'hu':'A GitHub Pages-en elérhető honlap nem továbbít űrlapadatokat, nem futtat analitikát.',
 'en':'The GitHub Pages website does not transmit form data or run analytics;',
 'de':'Die auf GitHub Pages gehostete Website übermittelt keine Formulardaten und verwendet keine Analyse;'
}
def trust_text(lang,source):
    assert source.startswith(OLD_TRUST_PREFIX[lang])
    tail=source[len(OLD_TRUST_PREFIX[lang]):]
    # The next English/German clause starts lowercase after a semicolon.
    if lang=='en':tail=tail.replace(' external videos',' External videos',1)
    if lang=='de':tail=tail.replace(' externe Videos',' Externe Videos',1)
    return TRUST[lang]+tail
def processor_text(lang,source):
    assert source.count(OLD_NO_ANALYTICS[lang])==1
    return source.replace(OLD_NO_ANALYTICS[lang],NOTICE[lang])
