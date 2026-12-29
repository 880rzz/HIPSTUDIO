/* Dedicated HIPStudio contact web app v10.1: internal email only. No customer store. */
const HS_RECIPIENTS = ['info@hipstudio.hu','banhalmi.norbert@hipstudio.hu'];
const HS_REQUEST_TTL = 30*60*1000;
const HS_WINDOW = 10*60*1000;
const HS_DAY = 24*60*60*1000;
const HS_CONTACT_VERSION = 'hipstudio-contact-v1';
const HS_SERVICE_COPY = {"portrait":{"hu":"Üzleti, vezetői és személyes portréfotózás","en":"Executive, business and personal portraits","de":"Business-, Executive- und persönliche Porträts"},"brand":{"hu":"Brandfotózás","en":"Brand photography","de":"Brandfotografie"},"event":{"hu":"Rendezvényfotózás és videózás","en":"Event photography and video","de":"Eventfotografie und Eventvideo"},"production":{"hu":"Reklámfilm-készítés és videóprodukció","en":"Commercial film and video production","de":"Werbefilm und Videoproduktion"},"podcast":{"hu":"Podcastkészítés","en":"Podcast production","de":"Podcastproduktion"},"streaming":{"hu":"Live streaming","en":"Live streaming","de":"Livestreaming"},"other":{"hu":"Még nem tudom, melyik szolgáltatásra van szükségem","en":"I am not sure which service I need","de":"Ich weiß noch nicht, welche Leistung ich brauche"}};
const HS_GOAL_COPY = {"goal-portrait":{"hu":"Üzleti portré, CV vagy személyes arckép","en":"Business portrait, CV or personal headshot","de":"Businessporträt, Bewerbungsfoto oder persönliches Porträt"},"goal-brand":{"hu":"Képanyag márkához vagy alkotói munkához","en":"Images for a brand or creative work","de":"Bilder für Marke oder kreative Arbeit"},"goal-event":{"hu":"Céges rendezvény, konferencia vagy családi esemény","en":"Company event, conference or family occasion","de":"Firmenveranstaltung, Konferenz oder Familienanlass"},"goal-production":{"hu":"Reklámfilm, vállalati film vagy teljes produkció","en":"Commercial film, corporate film or complete production","de":"Werbefilm, Unternehmensfilm oder Gesamtproduktion"},"goal-podcast":{"hu":"Beszélgetés hangban vagy filmen","en":"Record a conversation in audio or video","de":"Gespräch in Ton oder Bild aufnehmen"},"goal-stream":{"hu":"Élő adás távoli nézőknek","en":"Broadcast live to remote viewers","de":"Liveübertragung für Online-Publikum"},"goal-other":{"hu":"Egyéb vagy még nem tudom","en":"Other or not sure yet","de":"Sonstiges oder noch unklar"}};
const HS_CONTACT_KEYS = ['payload_version','request_id','language','name','email','company','phone','service','goal','message','privacy_acknowledged','website'];
const HS_COPY = {
 hu:{id:'Azonosító',ownerTitle:'Új HIPStudio megkeresés',labels:['Név','E-mail','Cég','Telefon','Szolgáltatás','Cél','Üzenet']},
 en:{id:'Request ID',ownerTitle:'New HIPStudio enquiry',labels:['Name','Email','Company','Phone','Service','Goal','Message']},
 de:{id:'Anfrage-ID',ownerTitle:'Neue HIPStudio Anfrage',labels:['Name','E-Mail','Unternehmen','Telefon','Leistung','Ziel','Nachricht']}
};
function hsJson_(body){return ContentService.createTextOutput(JSON.stringify(body)).setMimeType(ContentService.MimeType.JSON);}
function doGet(){return hsJson_({ok:true,service:HS_CONTACT_VERSION});}
function hsFail_(code){ const e=new Error(code); e.hsCode=code; throw e; }
function hsEmail_(v){
 if(typeof v!=='string'||v.length>254||!/^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$/.test(v)||/\r|\n/.test(v)||v.split('@')[0].length>64)hsFail_('invalid_fields');
 return v.toLowerCase();
}
function hsText_(v,max,required,multi){
 if(v==null&&!required)return '';
 if(typeof v!=='string')hsFail_('invalid_fields');
 if(/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/.test(v)||(!multi&&/[\r\n]/.test(v)))hsFail_('invalid_fields');
 v=v.trim(); if(v.length>max||required&&!v)hsFail_('invalid_fields'); return v;
}
function hsValidate_(p){
 if(!p||Array.isArray(p)||typeof p!=='object'||Object.keys(p).some(k=>!HS_CONTACT_KEYS.includes(k)))hsFail_('invalid_fields');
 if(p.payload_version!==HS_CONTACT_VERSION||typeof p.request_id!=='string'||!/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(p.request_id))hsFail_('invalid_fields');
 if(!Object.prototype.hasOwnProperty.call(HS_COPY,p.language)||p.privacy_acknowledged!==true||typeof p.service!=='string'||typeof p.goal!=='string')hsFail_('invalid_fields');
 if(p.website!=null&&hsText_(p.website,250,false,false))hsFail_('spam_blocked');
 const out={request_id:p.request_id.toLowerCase(),language:p.language,name:hsText_(p.name,120,true,false),email:hsEmail_(p.email),company:hsText_(p.company,160,false,false),phone:hsText_(p.phone,40,false,false),service:hsText_(p.service,30,false,false),goal:hsText_(p.goal,30,false,false),message:hsText_(p.message,4000,true,true)};
 if(out.service&&!Object.prototype.hasOwnProperty.call(HS_SERVICE_COPY,out.service)||out.goal&&!Object.prototype.hasOwnProperty.call(HS_GOAL_COPY,out.goal))hsFail_('invalid_fields'); return out;
}
function hsConfig_(){
 const props=PropertiesService.getScriptProperties();
 const signing=props.getProperty('HIP_CONTACT_SIGNING_KEY'), ledger=props.getProperty('HIP_CONTACT_LEDGER_KEY');
 if(!signing||!/^[A-Za-z0-9_-]{43}$/.test(signing)||!ledger||!/^[A-Za-z0-9_-]{43}$/.test(ledger)||signing===ledger)hsFail_('unavailable');
 return {props,owners:HS_RECIPIENTS,signing,ledger};
}
function hsHash_(v,key){
 return Utilities.base64EncodeWebSafe(Utilities.computeHmacSha256Signature(v,key,Utilities.Charset.UTF_8)).replace(/=+$/,'');
}
// Verify a short-lived HMAC-SHA256 gateway signature before any email or ledger lookup.
function hsConstantTime_(a,b){
 if(typeof a!=='string'||typeof b!=='string'||a.length!==43||b.length!==43)return false;
 let diff=0; for(let i=0;i<43;i++)diff|=a.charCodeAt(i)^b.charCodeAt(i); return diff===0;
}
function hsGateway_(incoming,c){
 if(!incoming||Array.isArray(incoming)||Object.keys(incoming).sort().join(',')!=='at,ipHash,payload,signature,version'||incoming.version!=='hipstudio-gateway-v3'||!Number.isSafeInteger(incoming.at)||Math.abs(Date.now()-incoming.at)>120000||typeof incoming.ipHash!=='string'||!/^[A-Za-z0-9_-]{43}$/.test(incoming.ipHash)||typeof incoming.payload!=='string'||Utilities.newBlob(incoming.payload).getBytes().length>12000||typeof incoming.signature!=='string'||!/^[A-Za-z0-9_-]{43}$/.test(incoming.signature))hsFail_('gateway_required');
 try{
  const raw='HIPCONTACTv3\n'+incoming.at+'\n'+incoming.ipHash+'\n'+incoming.payload;
  const expected=hsHash_(raw,c.signing);
  if(!hsConstantTime_(incoming.signature,expected))hsFail_('gateway_invalid');
  return {payload:JSON.parse(incoming.payload),ipHash:incoming.ipHash};
 }catch(err){hsFail_('gateway_invalid');}
}
function hsLock_(fn){
 const lock=LockService.getScriptLock(); if(!lock.tryLock(5000))hsFail_('busy');
 try{return fn();}finally{lock.releaseLock();}
}
function hsRead_(prop,k){let raw=prop.getProperty(k);return raw?JSON.parse(raw):null;}
function hsPrune_(prop,now){
 const all=prop.getProperties();
 Object.keys(all).filter(k=>k.startsWith('hsc:')).forEach(k=>{try{
 const r=JSON.parse(all[k]);if(Number(r.exp)<=now)prop.deleteProperty(k);
 }catch(_){/* malformed scoped state is not silently discarded */}});
 return Object.keys(prop.getProperties()).filter(k=>k.startsWith('hsc:')).length;
}
function hsExisting_(p,c,hash,now){
 const k='hsc:r:'+p.request_id,x=hsRead_(c.props,k);
 if(!x||x.exp<=now)return null;
 if(x.hash!==hash)hsFail_('request_id_conflict');
 if(x.state==='accepted')return {ok:true,requestId:p.request_id,notification:x.notification};
 if(x.state==='processing')hsFail_('pending_manual_check');
 if(x.state==='rejected')hsFail_('submission_failed');
 hsFail_('pending_manual_check');
}
function hsReserve_(p,c,hash,now,ipHash){
 return hsLock_(()=>{
  const old=hsExisting_(p,c,hash,now);if(old)return old;
  const count=hsPrune_(c.props,now);if(count>=300)hsFail_('busy');
  const g='hsc:g:'+Math.floor(now/HS_WINDOW), day='hsc:d:'+Math.floor(now/HS_DAY), ip='hsc:ip:'+Math.floor(now/HS_WINDOW)+':'+ipHash;
  const recent=[g,day,ip].map(k=>hsRead_(c.props,k)||{count:0});
  if(recent[0].count>=12||recent[1].count>=35||recent[2].count>=3)hsFail_('rate_limited');
  const patch={};
  [g,day,ip].forEach((k,i)=>patch[k]=JSON.stringify({count:recent[i].count+1,exp:i===1?(Math.floor(now/HS_DAY)+1)*HS_DAY:(Math.floor(now/HS_WINDOW)+1)*HS_WINDOW}));
  patch['hsc:r:'+p.request_id]=JSON.stringify({hash,state:'processing',exp:now+HS_REQUEST_TTL});
  c.props.setProperties(patch);
  return null;
 });
}
function hsState_(p,c,hash,state,notification){
 hsLock_(()=>c.props.setProperty('hsc:r:'+p.request_id,JSON.stringify({hash,state,notification,exp:Date.now()+HS_REQUEST_TTL})));
}
function setupContact(){
 // Verification-only preflight; never sends messages.
 const c=hsConfig_();
 return {ready:true,recipientCount:c.owners.length,remainingRecipientQuota:MailApp.getRemainingDailyQuota(),version:HS_CONTACT_VERSION};
}
function doPost(e){
 let p,c,hash;
 try{
  const raw=e&&e.postData&&String(e.postData.contents||'');
  if(!raw||raw.length>28000||Utilities.newBlob(raw).getBytes().length>28000)hsFail_('invalid_payload');
  let incoming;try{incoming=JSON.parse(raw);}catch(_){hsFail_('invalid_payload');}
  c=hsConfig_(); const verified=hsGateway_(incoming,c);p=hsValidate_(verified.payload);
  hash=hsHash_(JSON.stringify(p),c.ledger);
  const old=hsLock_(()=>hsExisting_(p,c,hash,Date.now()));if(old)return hsJson_(old);
  if(MailApp.getRemainingDailyQuota()<c.owners.length)hsFail_('unavailable');
  const replay=hsReserve_(p,c,hash,Date.now(),verified.ipHash);if(replay)return hsJson_(replay);
  const copy=HS_COPY[p.language], tag='[HIPCONTACT '+p.request_id+']';
  const values=[p.name,p.email,p.company,p.phone,p.service?HS_SERVICE_COPY[p.service][p.language]:'',p.goal?HS_GOAL_COPY[p.goal][p.language]:'',p.message];
  const lines=copy.labels.flatMap((label,i)=>values[i]?[label+': '+values[i]]:[]);
  // MailApp uses the deploying account, not a forged From. Visitor is Reply-To only.
  try{
   MailApp.sendEmail({to:c.owners.join(','),subject:tag+' '+copy.ownerTitle,body:copy.id+': '+p.request_id+'\n\n'+lines.join('\n'),name:'HIPStudio',replyTo:p.email});
  }catch(_){return hsJson_({ok:false,error:'pending_manual_check',requestId:p.request_id});}
  try{
   hsState_(p,c,hash,'accepted','sent');
   return hsJson_({ok:true,requestId:p.request_id,notification:'sent'});
  }catch(_){return hsJson_({ok:false,error:'pending_manual_check',requestId:p.request_id});}
 }catch(err){
  return hsJson_({ok:false,error:err&&err.hsCode?err.hsCode:'unavailable'});
 }
}
function purgeContactLedger(){
 return hsLock_(()=>hsPrune_(PropertiesService.getScriptProperties(),Date.now()));
}

