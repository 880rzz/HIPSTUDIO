/* HIPStudio quote-request backend for Google Apps Script.
 * Deploy as a Web App after review. Do not commit deployment URLs or secrets.
 * Internal sender / Reply-To: info@hipstudio.hu
 * Customer confirmation sender / Reply-To: banhalmi.norbert@hipstudio.hu
 * Internal recipients: nemeth.timea@hipstudio.hu, banhalmi.norbert@hipstudio.hu
 */

const HIPSTUDIO = Object.freeze({
  CENTRAL_EMAIL: 'info@hipstudio.hu',
  CONFIRMATION_SENDER_EMAIL: 'banhalmi.norbert@hipstudio.hu',
  INTERNAL_RECIPIENTS: [
    'nemeth.timea@hipstudio.hu',
    'banhalmi.norbert@hipstudio.hu'
  ],
  PAYLOAD_VERSION: 'hipstudio-quote-v1',
  MAX_PAYLOAD_BYTES: 80000,
  MAX_SUBMISSIONS_PER_EMAIL_10_MIN: 5,
  RESPONSE_HOURS: 24
});

const HEADERS = [
  'request_id','received_at','response_due_at','status','owner','owner_suggestion',
  'route','queue','priority','complexity_score','completeness_score','next_action','routing_flags','routing_version',
  'language','name','company','email','phone','preferred_contact',
  'pillars','services','goals','project_summary','desired_outcome','must_have',
  'deadline','preferred_date_1','preferred_date_2','preferred_date_3','date_flexibility',
  'location_type','location_details','reference_url','page_url',
  'business_company_size','business_entities','business_payroll_headcount','business_monthly_invoices',
  'business_countries','business_engagement','business_current_systems','business_process_scope','business_reporting_need',
  'creative_people_count','creative_final_assets','creative_locations_count','creative_languages','creative_addons',
  'creative_channels','creative_usage_rights','creative_brand_requirements',
  'photo_outfits_setups','photo_retouched_images','photo_event_guests','photo_parallel_tracks','photo_property_spaces','photo_area_sqm','photo_print_quantity','photo_key_people_moments','photo_aerial_requirements',
  'video_final_length','video_shoot_days','video_speakers','video_script_status','stream_platform','stream_viewers','video_audio_music','video_deliverables',
  'podcast_speakers','podcast_episodes','podcast_episode_length','podcast_distribution','repurposing_outputs',
  'experience_participants','experience_duration','experience_languages','experience_environment','experience_travel','experience_team_profile','experience_objective','experience_constraints','experience_branding','experience_logistics',
  'raw_json'
];

function doGet() {
  return json_({ok:true, service:'HIPStudio quote request', version:HIPSTUDIO.PAYLOAD_VERSION, routingVersion:typeof HIPSTUDIO_ROUTING_VERSION==='undefined'?'missing':HIPSTUDIO_ROUTING_VERSION});
}

function doPost(e) {
  try {
    const raw = String(e && e.postData && e.postData.contents || '');
    if (!raw || raw.length > HIPSTUDIO.MAX_PAYLOAD_BYTES) return json_({ok:false,error:'invalid_payload'});
    const incoming = JSON.parse(raw);
    if (clean_(incoming.website, 200)) return json_({ok:true});

    const p = normalize_(incoming);
    validate_(p);
    rateLimit_(p.email);

    const now = new Date();
    const requestId = requestId_(now);
    const responseDue = new Date(now.getTime() + HIPSTUDIO.RESPONSE_HOURS * 60 * 60 * 1000);
    const triage = triage_(p, now);
    const record = Object.assign({}, p, triage, {
      request_id: requestId,
      received_at: now.toISOString(),
      response_due_at: responseDue.toISOString(),
      status: 'NEW',
      owner: '',
      raw_json: JSON.stringify(Object.assign({},p,{triage:triage}))
    });

    sendInternal_(record);
    sendConfirmation_(record);
    return json_({ok:true, requestId:requestId});
  } catch (err) {
    console.error('HIPStudio quote error', safeError_(err));
    return json_({ok:false,error:'submission_failed'});
  }
}

function setup() {
  if (typeof runRoutingSelfTest === 'function') runRoutingSelfTest();
  const sender = senderOptions_(HIPSTUDIO.CENTRAL_EMAIL);
  const confirmationSender = senderOptions_(HIPSTUDIO.CONFIRMATION_SENDER_EMAIL);
  console.log('Central sender alias available=' + sender.aliasAvailable);
  console.log('Confirmation sender alias available=' + confirmationSender.aliasAvailable);
  console.log('Routing version=' + HIPSTUDIO_ROUTING_VERSION);
  return {senderAliasAvailable:sender.aliasAvailable, confirmationSenderAliasAvailable:confirmationSender.aliasAvailable, routingVersion:HIPSTUDIO_ROUTING_VERSION};
}

function normalize_(src) {
  const out = {};
  HEADERS.forEach(function(key){ if (key !== 'raw_json') out[key] = ''; });
  Object.keys(src || {}).forEach(function(key){
    if (!/^[a-z0-9_]+$/i.test(key)) return;
    const value = src[key];
    if (Array.isArray(value)) out[key] = value.slice(0,50).map(function(v){return clean_(v,1000);}).join(', ');
    else out[key] = clean_(value, key === 'project_summary' || key === 'desired_outcome' || key === 'must_have' ? 8000 : 4000);
  });
  out.language = ['hu','en','de'].indexOf(out.language) >= 0 ? out.language : 'hu';
  out.email = out.email.toLowerCase();
  out.payload_version = clean_(src.payload_version,100);
  return out;
}

function validate_(p) {
  if (p.payload_version && p.payload_version !== HIPSTUDIO.PAYLOAD_VERSION) throw new Error('payload_version');
  if (!p.name || !p.company || !p.email || !p.project_summary) throw new Error('required_fields');
  if (!p.pillars || !p.services) throw new Error('scope_required');
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(p.email)) throw new Error('invalid_email');
  if (String(p.privacy_acknowledged).toLowerCase() !== 'on' && String(p.privacy_acknowledged).toLowerCase() !== 'true') throw new Error('privacy_required');
  if (p.reference_url && !/^https?:\/\//i.test(p.reference_url)) throw new Error('reference_url');
  if (p.page_url && p.page_url.length > 2000) throw new Error('page_url');
}

function rateLimit_(email) {
  const digest = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, email, Utilities.Charset.UTF_8);
  const key = 'q:' + Utilities.base64EncodeWebSafe(digest).slice(0,32);
  const cache = CacheService.getScriptCache();
  const count = Number(cache.get(key) || 0) + 1;
  if (count > HIPSTUDIO.MAX_SUBMISSIONS_PER_EMAIL_10_MIN) throw new Error('rate_limit');
  cache.put(key, String(count), 600);
}

const CUSTOMER_FIELDS = [
  'name','company','email','phone','preferred_contact','pillars','services','goals','project_summary','desired_outcome','must_have',
  'deadline','preferred_date_1','preferred_date_2','preferred_date_3','date_flexibility','location_type','location_details','reference_url',
  'business_company_size','business_entities','business_payroll_headcount','business_monthly_invoices','business_countries','business_engagement','business_current_systems','business_process_scope','business_reporting_need',
  'creative_people_count','creative_final_assets','creative_locations_count','creative_languages','creative_addons','creative_channels','creative_usage_rights','creative_brand_requirements',
  'photo_outfits_setups','photo_retouched_images','photo_event_guests','photo_parallel_tracks','photo_property_spaces','photo_area_sqm','photo_print_quantity','photo_key_people_moments','photo_aerial_requirements',
  'video_final_length','video_shoot_days','video_speakers','video_script_status','stream_platform','stream_viewers','video_audio_music','video_deliverables',
  'podcast_speakers','podcast_episodes','podcast_episode_length','podcast_distribution','repurposing_outputs',
  'experience_participants','experience_duration','experience_languages','experience_environment','experience_travel','experience_team_profile','experience_objective','experience_constraints','experience_branding','experience_logistics'
];

function customerLabels_(lang) {
  const labels = {
    hu:{
      name:'Név',company:'Cég / szervezet',email:'E-mail',phone:'Telefon',preferred_contact:'Preferált kapcsolattartás',pillars:'Terület',services:'Szolgáltatás',goals:'Cél',project_summary:'Projekt / kiinduló helyzet',desired_outcome:'Elvárt eredmény',must_have:'Kötelező elem',deadline:'Határidő',preferred_date_1:'Első választott időpont',preferred_date_2:'Második választott időpont',preferred_date_3:'Harmadik választott időpont',date_flexibility:'Időpont rugalmassága',location_type:'Helyszíntípus',location_details:'Helyszín részletei',reference_url:'Referencia / brief',
      business_company_size:'Cégméret',business_entities:'Érintett cégek / jogi entitások',business_payroll_headcount:'Bérszámfejtési létszám',business_monthly_invoices:'Havi számlamennyiség',business_countries:'Érintett országok',business_engagement:'Együttműködés típusa',business_current_systems:'Jelenlegi rendszerek',business_process_scope:'Érintett folyamatok',business_reporting_need:'Riporting igény',
      creative_people_count:'Résztvevők / szereplők száma',creative_final_assets:'Kért végleges anyagok',creative_locations_count:'Helyszínek száma',creative_languages:'Tartalom nyelvei',creative_addons:'Kiegészítő igények',creative_channels:'Felhasználási csatornák',creative_usage_rights:'Felhasználási jogok / terület',creative_brand_requirements:'Márka- és arculati követelmények',
      photo_outfits_setups:'Ruhák / beállítások száma',photo_retouched_images:'Retusált képek száma',photo_event_guests:'Rendezvény vendégszáma',photo_parallel_tracks:'Párhuzamos programok / termek',photo_property_spaces:'Fotózandó terek száma',photo_area_sqm:'Terület (m²)',photo_print_quantity:'Helyszíni nyomatok mennyisége',photo_key_people_moments:'Kiemelt személyek / pillanatok',photo_aerial_requirements:'Légi fotózási igény',
      video_final_length:'Végleges videó hossza',video_shoot_days:'Forgatási napok száma',video_speakers:'Szereplők / megszólalók száma',video_script_status:'Forgatókönyv állapota',stream_platform:'Streaming platform',stream_viewers:'Várható nézőszám',video_audio_music:'Hang / zene igény',video_deliverables:'Kért videós átadások',
      podcast_speakers:'Podcast résztvevők száma',podcast_episodes:'Epizódok száma',podcast_episode_length:'Epizódok tervezett hossza',podcast_distribution:'Terjesztési platformok',repurposing_outputs:'Újrafelhasználandó tartalmak',
      experience_participants:'Résztvevők száma',experience_duration:'Program időtartama',experience_languages:'Program nyelvei',experience_environment:'Helyszín / környezet',experience_travel:'Utazási igény',experience_team_profile:'Csapat profilja',experience_objective:'Program célja',experience_constraints:'Korlátok / speciális szempontok',experience_branding:'Márkázási igény',experience_logistics:'Logisztikai igények'
    },
    en:{
      name:'Name',company:'Company / organisation',email:'Email',phone:'Phone',preferred_contact:'Preferred contact method',pillars:'Area',services:'Service',goals:'Goal',project_summary:'Project / starting point',desired_outcome:'Desired outcome',must_have:'Must-have',deadline:'Deadline',preferred_date_1:'First preferred date',preferred_date_2:'Second preferred date',preferred_date_3:'Third preferred date',date_flexibility:'Date flexibility',location_type:'Location type',location_details:'Location details',reference_url:'Reference / brief',
      business_company_size:'Company size',business_entities:'Companies / legal entities involved',business_payroll_headcount:'Payroll headcount',business_monthly_invoices:'Monthly invoice volume',business_countries:'Countries involved',business_engagement:'Engagement type',business_current_systems:'Current systems',business_process_scope:'Processes in scope',business_reporting_need:'Reporting requirements',
      creative_people_count:'Number of participants / talent',creative_final_assets:'Final assets required',creative_locations_count:'Number of locations',creative_languages:'Content languages',creative_addons:'Additional requirements',creative_channels:'Usage channels',creative_usage_rights:'Usage rights / territory',creative_brand_requirements:'Brand and visual requirements',
      photo_outfits_setups:'Number of outfits / setups',photo_retouched_images:'Number of retouched images',photo_event_guests:'Event guest count',photo_parallel_tracks:'Parallel sessions / rooms',photo_property_spaces:'Number of spaces to photograph',photo_area_sqm:'Area (m²)',photo_print_quantity:'On-site print quantity',photo_key_people_moments:'Key people / moments',photo_aerial_requirements:'Aerial photography requirements',
      video_final_length:'Final video length',video_shoot_days:'Number of shoot days',video_speakers:'Number of speakers / talent',video_script_status:'Script status',stream_platform:'Streaming platform',stream_viewers:'Expected viewers',video_audio_music:'Audio / music requirements',video_deliverables:'Video deliverables required',
      podcast_speakers:'Number of podcast speakers',podcast_episodes:'Number of episodes',podcast_episode_length:'Planned episode length',podcast_distribution:'Distribution platforms',repurposing_outputs:'Repurposed content required',
      experience_participants:'Number of participants',experience_duration:'Programme duration',experience_languages:'Programme languages',experience_environment:'Venue / environment',experience_travel:'Travel requirements',experience_team_profile:'Team profile',experience_objective:'Programme objective',experience_constraints:'Constraints / special considerations',experience_branding:'Branding requirements',experience_logistics:'Logistics requirements'
    },
    de:{
      name:'Name',company:'Unternehmen / Organisation',email:'E-Mail',phone:'Telefon',preferred_contact:'Bevorzugter Kontaktweg',pillars:'Bereich',services:'Leistung',goals:'Ziel',project_summary:'Projekt / Ausgangslage',desired_outcome:'Gewünschtes Ergebnis',must_have:'Pflichtanforderung',deadline:'Frist',preferred_date_1:'Erster Wunschtermin',preferred_date_2:'Zweiter Wunschtermin',preferred_date_3:'Dritter Wunschtermin',date_flexibility:'Terminflexibilität',location_type:'Ortstyp',location_details:'Ortsangaben',reference_url:'Referenz / Briefing',
      business_company_size:'Unternehmensgröße',business_entities:'Beteiligte Unternehmen / Rechtsträger',business_payroll_headcount:'Anzahl der Lohnabrechnungen',business_monthly_invoices:'Monatliches Rechnungsvolumen',business_countries:'Beteiligte Länder',business_engagement:'Art der Zusammenarbeit',business_current_systems:'Aktuelle Systeme',business_process_scope:'Betroffene Prozesse',business_reporting_need:'Reporting-Anforderungen',
      creative_people_count:'Anzahl Teilnehmende / Mitwirkende',creative_final_assets:'Benötigte finale Inhalte',creative_locations_count:'Anzahl der Locations',creative_languages:'Sprachen der Inhalte',creative_addons:'Zusätzliche Anforderungen',creative_channels:'Nutzungskanäle',creative_usage_rights:'Nutzungsrechte / Gebiet',creative_brand_requirements:'Marken- und Gestaltungsanforderungen',
      photo_outfits_setups:'Anzahl Outfits / Setups',photo_retouched_images:'Anzahl retuschierter Bilder',photo_event_guests:'Anzahl Veranstaltungsgäste',photo_parallel_tracks:'Parallele Sessions / Räume',photo_property_spaces:'Anzahl zu fotografierender Räume',photo_area_sqm:'Fläche (m²)',photo_print_quantity:'Anzahl Vor-Ort-Ausdrucke',photo_key_people_moments:'Wichtige Personen / Momente',photo_aerial_requirements:'Anforderungen an Luftaufnahmen',
      video_final_length:'Länge des finalen Videos',video_shoot_days:'Anzahl Drehtage',video_speakers:'Anzahl Sprecher / Mitwirkende',video_script_status:'Status des Drehbuchs',stream_platform:'Streaming-Plattform',stream_viewers:'Erwartete Zuschauerzahl',video_audio_music:'Audio- / Musikanforderungen',video_deliverables:'Benötigte Videoformate',
      podcast_speakers:'Anzahl Podcast-Sprecher',podcast_episodes:'Anzahl Episoden',podcast_episode_length:'Geplante Episodenlänge',podcast_distribution:'Verbreitungsplattformen',repurposing_outputs:'Benötigte weiterverwendete Inhalte',
      experience_participants:'Anzahl Teilnehmende',experience_duration:'Programmdauer',experience_languages:'Programmsprachen',experience_environment:'Veranstaltungsort / Umgebung',experience_travel:'Reiseanforderungen',experience_team_profile:'Teamprofil',experience_objective:'Programmziel',experience_constraints:'Einschränkungen / besondere Aspekte',experience_branding:'Branding-Anforderungen',experience_logistics:'Logistikanforderungen'
    }
  }[lang] || null;
  if (!labels) throw new Error('customer_labels_language');
  CUSTOMER_FIELDS.forEach(function(k){ if (!labels[k]) throw new Error('customer_label_missing:' + lang + ':' + k); });
  return labels;
}

function customerSubmittedRows_(r, lang) {
  const labels = customerLabels_(lang);
  return CUSTOMER_FIELDS.filter(function(k){ return r[k] !== '' && r[k] != null; }).map(function(k){ return [labels[k], r[k]]; });
}

function sendInternal_(r) {
  const copy = {
    hu:{subject:'Új HIPStudio ajánlatkérés',title:'Új HIPStudio ajánlatkérés',id:'Azonosító',due:'Válasz-határidő',details:'Beküldött adatok',triage:'Belső triage — emberi felülvizsgálattal',note:'A triage csak munkaszervezési javaslat. Nem jelent automatikus elfogadást, árat vagy szerződéses döntést.',reply:'Az ügyfélnek a központi HIPStudio címről válaszolj.'},
    en:{subject:'New HIPStudio quote request',title:'New HIPStudio quote request',id:'Request ID',due:'Response due',details:'Submitted information',triage:'Internal triage — human review required',note:'Triage is only an operational suggestion. It is not an automatic acceptance, price or contractual decision.',reply:'Reply to the customer from the central HIPStudio address.'},
    de:{subject:'Neue HIPStudio Angebotsanfrage',title:'Neue HIPStudio Angebotsanfrage',id:'Anfrage-ID',due:'Antwortfrist',details:'Übermittelte Angaben',triage:'Interne Zuordnung — menschliche Prüfung erforderlich',note:'Die Zuordnung ist nur ein organisatorischer Vorschlag. Sie ist keine automatische Annahme, Preisfestlegung oder vertragliche Entscheidung.',reply:'Antworten Sie dem Kunden über die zentrale HIPStudio-Adresse.'}
  }[r.language];
  const subject = '[' + r.priority + '][' + r.queue + '][' + r.request_id + '] ' + copy.subject + ' — ' + (r.company || r.name);
  const body = '<p style="margin:0 0 18px;color:#a28652;font-size:12px;letter-spacing:2px;text-transform:uppercase">HIPSTUDIO · BUDAPEST</p>' +
    '<h1 style="margin:0 0 12px;font-size:30px;line-height:1.12;letter-spacing:-.7px;color:#183b38">' + h_(copy.title) + '</h1>' +
    '<table role="presentation" cellpadding="0" cellspacing="0" style="width:100%;margin:22px 0 26px;border-collapse:separate;border-spacing:8px 0"><tr>' +
      '<td style="padding:14px 16px;background:#f5f5f7;border-radius:12px;width:50%;vertical-align:top"><span style="display:block;color:#6b7074;font-size:11px;text-transform:uppercase;letter-spacing:1px">' + h_(copy.id) + '</span><strong style="display:block;margin-top:5px;color:#183b38">' + h_(r.request_id) + '</strong></td>' +
      '<td style="padding:14px 16px;background:#f5f5f7;border-radius:12px;width:50%;vertical-align:top"><span style="display:block;color:#6b7074;font-size:11px;text-transform:uppercase;letter-spacing:1px">' + h_(copy.due) + '</span><strong style="display:block;margin-top:5px;color:#183b38">' + h_(formatDate_(r.response_due_at)) + '</strong></td>' +
    '</tr></table>' +
    section_(copy.details, customerSubmittedRows_(r, r.language)) +
    section_(copy.triage, [['Queue',r.queue],['Priority',r.priority],['Complexity',r.complexity_score+'/10'],['Brief completeness',r.completeness_score+'%'],['Next action',r.next_action],['Routing flags',r.routing_flags],['Owner suggestion',r.owner_suggestion],['Routing version',r.routing_version]]) +
    '<div style="margin-top:24px;padding:16px 18px;background:#edf4f2;border-left:3px solid #2f5853;border-radius:10px;color:#183b38"><strong>' + h_(copy.note) + '</strong></div>' +
    '<p style="margin:22px 0 0;color:#586066">' + h_(copy.reply) + ' <a style="color:#2f5853" href="mailto:' + h_(HIPSTUDIO.CENTRAL_EMAIL) + '">' + h_(HIPSTUDIO.CENTRAL_EMAIL) + '</a></p>';
  const html = emailFrame_(body, copy.title, r.language);
  sendMail_(HIPSTUDIO.INTERNAL_RECIPIENTS.join(','), subject, stripHtml_(html), html, HIPSTUDIO.CENTRAL_EMAIL, HIPSTUDIO.CENTRAL_EMAIL);
}

function sendConfirmation_(r) {
  const copy = {
    hu:{subject:'HIPStudio — megérkezett az ajánlatkérésed',hello:'Köszönjük, megérkezett az ajánlatkérésed.',promise:'Hamarosan felvesszük veled a kapcsolatot.',id:'Ajánlatkérés azonosítója',details:'Az általad beküldött adatok',contact:'Ha szeretné kiegészíteni az üzenetét, válaszoljon erre a levélre, vagy írjon közvetlenül a'},
    en:{subject:'HIPStudio — your quote request has arrived',hello:'Thank you, we received your quote request.',promise:'We will contact you shortly.',id:'Request ID',details:'The information you submitted',contact:'If you would like to add anything, reply to this email or write directly to'},
    de:{subject:'HIPStudio — Ihre Angebotsanfrage ist eingegangen',hello:'Vielen Dank, Ihre Angebotsanfrage ist bei uns eingegangen.',promise:'Wir melden uns in Kürze bei Ihnen.',id:'Anfrage-ID',details:'Ihre übermittelten Angaben',contact:'Wenn Sie noch etwas ergänzen möchten, antworten Sie auf diese E-Mail oder schreiben Sie direkt an'}
  }[r.language] || null;
  if (!copy) throw new Error('confirmation_language');
  const body = '<p style="margin:0 0 18px;color:#a28652;font-size:12px;letter-spacing:2px;text-transform:uppercase">HIPSTUDIO · BUDAPEST</p>' +
    '<p style="display:inline-block;margin:0 0 18px;padding:7px 10px;background:#edf4f2;border-radius:999px;color:#2f5853;font-size:12px;font-weight:700;letter-spacing:.2px">' + h_(copy.id) + ' · ' + h_(r.request_id) + '</p>' +
    '<h1 style="margin:0 0 14px;font-size:32px;line-height:1.1;letter-spacing:-.8px;color:#183b38">' + h_(copy.hello) + '</h1>' +
    '<p style="margin:0 0 22px;font-size:18px;line-height:1.5;color:#3f494d">' + h_(copy.promise) + '</p>' +
    section_(copy.details, customerSubmittedRows_(r, r.language)) +
    '<div style="margin-top:24px;padding:17px 18px;background:#f5f5f7;border-radius:12px;color:#586066">' + h_(copy.contact) + ' <a style="color:#2f5853;font-weight:700" href="mailto:' + h_(HIPSTUDIO.CONFIRMATION_SENDER_EMAIL) + '">' + h_(HIPSTUDIO.CONFIRMATION_SENDER_EMAIL) + '</a>.</div>';
  const html = emailFrame_(body, copy.hello, r.language);
  sendMail_(r.email, copy.subject + ' — ' + r.request_id, stripHtml_(html), html, HIPSTUDIO.CONFIRMATION_SENDER_EMAIL, HIPSTUDIO.CONFIRMATION_SENDER_EMAIL);
}

function sendMail_(to, subject, plain, html, replyTo, senderAddress) {
  const sender = senderOptions_(senderAddress || HIPSTUDIO.CENTRAL_EMAIL);
  const options = {htmlBody:html, name:'HIPStudio', replyTo:replyTo || sender.address};
  if (sender.aliasAvailable) options.from = sender.address;
  GmailApp.sendEmail(to, subject, plain, options);
}

function senderOptions_(address) {
  address = address || HIPSTUDIO.CENTRAL_EMAIL;
  let aliases = [];
  try { aliases = GmailApp.getAliases() || []; } catch (e) {}
  return {address:address, aliasAvailable:aliases.indexOf(address) >= 0};
}

function emailFrame_(body, preheader, lang) {
  const footer = {
    hu:{category:'Digitális tartalomgyártó ügynökség',city:'Budapest'},
    en:{category:'Digital content production agency',city:'Budapest'},
    de:{category:'Agentur für digitale Content-Produktion',city:'Budapest'}
  }[lang] || {category:'Digital content production agency',city:'Budapest'};
  return '<!doctype html><html lang="' + h_(lang || 'hu') + '"><head><meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light"></head><body style="margin:0;padding:0;background:#f5f5f7;color:#182025;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;line-height:1.55">' +
    '<div style="display:none;max-height:0;overflow:hidden;opacity:0">' + h_(preheader) + '</div>' +
    '<table role="presentation" cellpadding="0" cellspacing="0" style="width:100%;background:#f5f5f7"><tr><td style="padding:30px 12px">' +
      '<table role="presentation" cellpadding="0" cellspacing="0" style="width:100%;max-width:680px;margin:0 auto;background:#fff;border-radius:20px;overflow:hidden;box-shadow:0 14px 44px rgba(24,59,56,.09)">' +
        '<tr><td style="height:6px;background:#2f5853;font-size:0;line-height:0">&nbsp;</td></tr>' +
        '<tr><td style="padding:30px 30px 34px">' + body + '</td></tr>' +
        '<tr><td style="padding:18px 30px 22px;background:#183b38;color:#dfe9e6;font-size:12px"><strong style="color:#fff">HIPStudio</strong><br>' + h_(footer.category) + ' · ' + h_(footer.city) + '<br><a style="color:#d9c596" href="mailto:' + h_(HIPSTUDIO.CENTRAL_EMAIL) + '">' + h_(HIPSTUDIO.CENTRAL_EMAIL) + '</a></td></tr>' +
      '</table>' +
    '</td></tr></table></body></html>';
}

function section_(title, rows) {
  rows = (rows || []).filter(function(x){return x[1] !== '' && x[1] != null;});
  if (!rows.length) return '';
  return '<h2 style="margin:28px 0 10px;font-size:15px;letter-spacing:.2px;color:#183b38">' + h_(title) + '</h2><table cellpadding="0" cellspacing="0" border="0" style="border-collapse:collapse;width:100%;font-size:14px">' + rows.map(function(row){return '<tr><td style="vertical-align:top;width:34%;padding:10px 12px 10px 0;border-top:1px solid #e6e9e9;color:#586066"><strong>'+h_(row[0])+'</strong></td><td style="vertical-align:top;padding:10px 0;border-top:1px solid #e6e9e9;color:#182025">'+linkify_(row[1])+'</td></tr>';}).join('') + '</table>';
}

function pickRows_(r, keys) { return keys.filter(function(k){return r[k];}).map(function(k){return [k.replace(/_/g,' '),r[k]];}); }
function requestId_(d) { return 'HIP-' + Utilities.formatDate(d, Session.getScriptTimeZone() || 'Europe/Budapest', 'yyyyMMdd-HHmmss') + '-' + Utilities.getUuid().slice(0,6).toUpperCase(); }
function formatDate_(iso) { try { return Utilities.formatDate(new Date(iso), Session.getScriptTimeZone() || 'Europe/Budapest', 'yyyy-MM-dd HH:mm'); } catch(e){ return iso; } }
function clean_(v,max) { return String(v == null ? '' : v).replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g,'').trim().slice(0,max || 4000); }
function compact_(v,max) { v=clean_(v,max||100); return v || 'n/a'; }
function h_(v) { return String(v == null ? '' : v).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];}); }
function linkify_(v) { const s=h_(v); return /^https?:\/\//i.test(String(v||'')) ? '<a href="'+s+'">'+s+'</a>' : s.replace(/\n/g,'<br>'); }
function stripHtml_(s) { return String(s).replace(/<br\s*\/?\s*>/gi,'\n').replace(/<\/p>/gi,'\n').replace(/<\/h[1-6]>/gi,'\n').replace(/<[^>]+>/g,'').replace(/&nbsp;/g,' ').replace(/&amp;/g,'&').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&#39;/g,"'").replace(/&quot;/g,'"'); }
function safeError_(err) { return String(err && err.message || err || 'error').slice(0,300); }
function json_(obj) { return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON); }
