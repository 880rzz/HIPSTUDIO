/* HIPStudioContact.gs — dedicated Google Apps Script project, V8.
 * Strict verified Gmail alias; separate from existing quote project. No external sends during setup().
 */
const HS_CONTACT_VERSION = 'hipstudio-contact-v1';
const HS_CONTACT_TYPES = ['portrait','brand','streaming','broadcast','photo','video','podcast','event','production','business','other'];
const HS_CONTACT_KEYS = ['payload_version','request_id','language','name','email','company','phone','service','message','privacy_acknowledged','website'];
const HS_COPY = {
 hu:{customerSubject:'HIPStudio – megérkezett a megkeresése',customerBody:'Köszönjük, megkeresését rögzítettük. Munkatársunk felveszi Önnel a kapcsolatot. Ez a visszaigazolás nem ajánlat vagy megrendelés elfogadása.',id:'Azonosító',ownerTitle:'Új HIPStudio megkeresés',labels:['Név','E-mail','Cég','Telefon','Szolgáltatás','Üzenet']},
 en:{customerSubject:'HIPStudio – your message has arrived',customerBody:'Thank you. We have received your message and will follow up. This acknowledgement is not a quote or acceptance of an order.',id:'Request ID',ownerTitle:'New HIPStudio enquiry',labels:['Name','Email','Company','Phone','Service','Message']},
 de:{customerSubject:'HIPStudio – Ihre Anfrage ist eingegangen',customerBody:'Vielen Dank. Ihre Anfrage ist eingegangen und wir werden uns bei Ihnen melden. Diese Bestätigung ist weder ein Angebot noch eine Auftragsannahme.',id:'Anfrage-ID',ownerTitle:'Neue HIPStudio Anfrage',labels:['Name','E-Mail','Unternehmen','Telefon','Leistung','Nachricht']}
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
 if(!Object.prototype.hasOwnProperty.call(HS_COPY,p.language)||p.privacy_acknowledged!==true)hsFail_('invalid_fields');
 if(p.website!=null&&hsText_(p.website,250,false,false))hsFail_('spam_blocked');
 const out={request_id:p.request_id.toLowerCase(),language:p.language,name:hsText_(p.name,120,true,false),email:hsEmail_(p.email),company:hsText_(p.company,180,false,false),phone:hsText_(p.phone,70,false,false),service:hsText_(p.service,30,false,false),message:hsText_(p.message,5000,true,true)};
 if(out.service&&!HS_CONTACT_TYPES.includes(out.service))hsFail_('invalid_fields'); return out;
}
function hsConfig_(){
 const props=PropertiesService.getScriptProperties(), ownerRaw=props.getProperty('HIP_CONTACT_OWNER_RECIPIENTS')||'';
 const owners=ownerRaw.split(',').map(s=>s.trim()).filter(Boolean).map(hsEmail_);
 const modulus=props.getProperty('HIP_CONTACT_GATEWAY_PUBLIC_N'), ledger=props.getProperty('HIP_CONTACT_LEDGER_KEY');
 if(!modulus||!/^[A-Za-z0-9_-]{342}$/.test(modulus)||!ledger||ledger.length<32||!owners.length||owners.length>3)hsFail_('unavailable');
 if(owners.some(x=>!x.endsWith('@hipstudio.hu')))hsFail_('unavailable');
 const from=hsEmail_(props.getProperty('HIP_CONTACT_FROM')||'');
 const aliases=(GmailApp.getAliases()||[]).map(x=>String(x).toLowerCase());
 if(!from.endsWith('@hipstudio.hu')||!aliases.includes(from))hsFail_('sender_unverified');
 return {props,owners:[...new Set(owners)],modulus,ledger,from};
}
function hsHash_(v,key){
 return Utilities.base64EncodeWebSafe(Utilities.computeHmacSha256Signature(v,key,Utilities.Charset.UTF_8)).replace(/=+$/,'');
}
// Verify an asymmetric, short-lived gateway signature before any email or ledger lookup.
function hsB64_(v){return Utilities.base64DecodeWebSafe(v+'='.repeat((4-v.length%4)%4)).map(x=>x&255);}
function hsHex_(bytes){return Array.from(bytes,x=>(x&255).toString(16).padStart(2,'0')).join('');}
function hsGateway_(incoming,c){
 if(!incoming||Array.isArray(incoming)||Object.keys(incoming).sort().join(',')!=='at,ipHash,payload,signature,version'||incoming.version!=='hipstudio-gateway-v2'||!Number.isSafeInteger(incoming.at)||Math.abs(Date.now()-incoming.at)>120000||typeof incoming.ipHash!=='string'||!/^[A-Za-z0-9_-]{43}$/.test(incoming.ipHash)||typeof incoming.payload!=='string'||Utilities.newBlob(incoming.payload).getBytes().length>12000||typeof incoming.signature!=='string'||!/^[A-Za-z0-9_-]{342}$/.test(incoming.signature))hsFail_('gateway_required');
 try{
  const n=BigInt('0x'+hsHex_(hsB64_(c.modulus))),sig=BigInt('0x'+hsHex_(hsB64_(incoming.signature)));
  if(sig<=0n||sig>=n)hsFail_('gateway_invalid');
  let value=1n,base=sig,exp=65537n;
  while(exp>0n){if(exp&1n)value=value*base%n;base=base*base%n;exp>>=1n;}
  const raw='HIPCONTACTv2\n'+incoming.at+'\n'+incoming.ipHash+'\n'+incoming.payload;
  const digest=hsHex_(Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,raw,Utilities.Charset.UTF_8));
  const digestInfo='3031300d060960864801650304020105000420'+digest;
  const expected='0001'+'ff'.repeat(256-3-digestInfo.length/2)+'00'+digestInfo;
  if(value.toString(16).padStart(512,'0')!==expected)hsFail_('gateway_invalid');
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
  const g='hsc:g:'+Math.floor(now/600000),em='hsc:e:'+Math.floor(now/600000)+':'+hsHash_(p.email,c.ledger).slice(0,32);
  const day='hsc:d:'+Math.floor(now/86400000),ip='hsc:ip:'+Math.floor(now/600000)+':'+ipHash;
  const emailDay='hsc:ed:'+Math.floor(now/86400000)+':'+hsHash_(p.email,c.ledger).slice(0,32);
  const recent=[g,em,day,ip,emailDay].map(k=>hsRead_(c.props,k)||{count:0});
  if(recent[0].count>=12||recent[1].count>=2||recent[2].count>=35||recent[3].count>=3||recent[4].count>=3)hsFail_('rate_limited');
  const patch={};
  [g,em,day,ip,emailDay].forEach((k,i)=>patch[k]=JSON.stringify({count:recent[i].count+1,exp:now+([2,4].includes(i)?172800000:1200000)}));
  patch['hsc:r:'+p.request_id]=JSON.stringify({hash,state:'processing',exp:now+7*86400000});
  c.props.setProperties(patch);
  return null;
 });
}
function hsState_(p,c,hash,state,notification){
 hsLock_(()=>c.props.setProperty('hsc:r:'+p.request_id,JSON.stringify({hash,state,notification,exp:Date.now()+7*86400000})));
}
function setupContact(){
 // Verification-only preflight; never sends messages.
 const c=hsConfig_();
 return {ready:true,senderAliasVerified:true,recipientCount:c.owners.length,version:HS_CONTACT_VERSION};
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
  if(MailApp.getRemainingDailyQuota()<c.owners.length+1)hsFail_('unavailable');
  const replay=hsReserve_(p,c,hash,Date.now(),verified.ipHash);if(replay)return hsJson_(replay);
  const copy=HS_COPY[p.language], tag='[HIPCONTACT '+p.request_id+']';
  const lines=copy.labels.map((label,i)=>label+': '+[p.name,p.email,p.company,p.phone,p.service,p.message][i]).filter((s,i)=>[p.name,p.email,p.company,p.phone,p.service,p.message][i]);
  const opts={from:c.from,name:'HIPStudio',replyTo:c.from};
  // Keep the accepted internal notification distinct from auto-confirmation.
  // Never claim success on an unknown/failed internal send. A possibly interrupted request remains processing for manual resolution.
  try{
   GmailApp.sendEmail(c.owners.join(','),tag+' '+copy.ownerTitle,copy.id+': '+p.request_id+'\n\n'+lines.join('\n'),opts);
  }catch(_){return hsJson_({ok:false,error:'pending_manual_check',requestId:p.request_id});}
  try{hsState_(p,c,hash,'accepted','pending');}catch(_){return hsJson_({ok:false,error:'pending_manual_check',requestId:p.request_id});}
  try{
   GmailApp.sendEmail(p.email,tag+' '+copy.customerSubject,copy.customerBody+'\n\n'+copy.id+': '+p.request_id+'\n\nHIPStudio\n'+c.from,opts);
   hsState_(p,c,hash,'accepted','sent');
   return hsJson_({ok:true,requestId:p.request_id,notification:'sent'});
  }catch(_){return hsJson_({ok:true,requestId:p.request_id,notification:'pending'});}
 }catch(err){
  return hsJson_({ok:false,error:err&&err.hsCode?err.hsCode:'unavailable'});
 }
}
function purgeContactLedger(){
 return hsLock_(()=>hsPrune_(PropertiesService.getScriptProperties(),Date.now()));
}

