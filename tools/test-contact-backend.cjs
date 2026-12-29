const vm=require('vm'),crypto=require('crypto'),assert=require('assert');
const signing=crypto.randomBytes(32).toString('base64url'),ledger=crypto.randomBytes(32).toString('base64url');
const properties=new Map(Object.entries({HIP_CONTACT_SIGNING_KEY:signing,HIP_CONTACT_LEDGER_KEY:ledger}));
const mail=[];let failMode='',quota=100;
const prop={getProperty:k=>properties.get(k)||null,setProperty:(k,v)=>properties.set(k,v),getProperties:()=>Object.fromEntries(properties),deleteProperty:k=>properties.delete(k),setProperties:p=>Object.entries(p).forEach(([k,v])=>properties.set(k,v))};
const sandbox={ContentService:{MimeType:{JSON:'application/json'},createTextOutput:t=>({text:t,setMimeType(){return this;}})},MailApp:{getRemainingDailyQuota:()=>quota,sendEmail:o=>{if(failMode==='owner')throw Error('mock');mail.push(o);}},Utilities:{Charset:{UTF_8:'UTF-8'},DigestAlgorithm:{SHA_256:'SHA_256'},base64EncodeWebSafe:x=>Buffer.from(x).toString('base64url'),base64DecodeWebSafe:x=>[...Buffer.from(x,'base64url')],computeDigest:(alg,v)=>crypto.createHash('sha256').update(v).digest(),computeHmacSha256Signature:(v,key)=>crypto.createHmac('sha256',key).update(v).digest(),newBlob:s=>({getBytes:()=>Buffer.from(s)})},PropertiesService:{getScriptProperties:()=>prop},LockService:{getScriptLock:()=>({tryLock:()=>true,releaseLock(){}})}};
vm.createContext(sandbox);vm.runInContext(require('fs').readFileSync('apps-script/HIPStudioContact.gs','utf8'),sandbox);
const valid=(lang='hu')=>({payload_version:'hipstudio-contact-v1',request_id:crypto.randomUUID(),language:lang,name:'Test name',email:crypto.randomUUID()+'@example.invalid',service:'streaming',goal:'goal-stream',message:'Private brief, <markup> and newline\n line',privacy_acknowledged:true,website:''});
const ip=()=>crypto.randomBytes(32).toString('base64url');
function wrap(p,ipHash=ip(),at=Date.now()){const payload=JSON.stringify(p),signature=crypto.createHmac('sha256',signing).update('HIPCONTACTv3\n'+at+'\n'+ipHash+'\n'+payload).digest('base64url');return {version:'hipstudio-gateway-v3',at,ipHash,payload,signature};}
function envelope(e){return JSON.parse(sandbox.doPost({postData:{contents:JSON.stringify(e)}}).text);}
function send(p,ipHash){return envelope(wrap(p,ipHash));}
(async()=>{
assert.equal(sandbox.setupContact().ready,true);assert.equal(mail.length,0);
properties.set('HIP_CONTACT_SIGNING_KEY',ledger);assert.throws(()=>sandbox.setupContact());properties.set('HIP_CONTACT_SIGNING_KEY',signing);
properties.delete('HIP_CONTACT_SIGNING_KEY');assert.throws(()=>sandbox.setupContact());properties.set('HIP_CONTACT_SIGNING_KEY',signing);
for(const lang of ['hu','en','de']){
 const p={...valid(lang),service:'production'},n=mail.length,e=wrap(p),r=envelope(e);
 assert(r.ok,JSON.stringify(r));assert.equal(r.notification,'sent');assert.equal(mail.length,n+1);
 assert.equal(mail[n].to,'info@hipstudio.hu,banhalmi.norbert@hipstudio.hu');
 assert.equal(mail[n].replyTo,p.email);assert(mail[n].body.includes(p.message));assert(mail[n].body.includes(({hu:'Cél: Élő adás távoli nézőknek',en:'Goal: Broadcast live to remote viewers',de:'Ziel: Liveübertragung für Online-Publikum'})[lang]));assert(mail[n].body.includes(({hu:'Szolgáltatás: Reklámfilm-készítés és videóprodukció',en:'Service: Commercial film and video production',de:'Leistung: Werbefilm und Videoproduktion'})[lang]));assert(!('cc' in mail[n])&&!('bcc' in mail[n])&&!('htmlBody' in mail[n]));
 assert.deepEqual(envelope(e),r);assert.equal(mail.length,n+1);
 assert.equal(send({...p,message:'changed'}).error,'request_id_conflict');
}
const count=mail.length;
assert.equal(envelope(valid()).error,'gateway_required');
assert.equal(envelope({...wrap(valid()),signature:'A'.repeat(43)}).error,'gateway_invalid');
const e=wrap(valid());assert.equal(envelope({...e,payload:JSON.stringify(valid())}).error,'gateway_invalid');assert.equal(envelope({...e,ipHash:ip()}).error,'gateway_invalid');assert.equal(envelope({...e,at:e.at-1}).error,'gateway_invalid');assert.equal(envelope({...e,signature:e.signature.slice(0,-1)+(e.signature.at(-1)==='A'?'B':'A')}).error,'gateway_invalid');assert.equal(envelope({...e,version:'hipstudio-gateway-v2'}).error,'gateway_required');
assert.equal(envelope(wrap(valid(),ip(),Date.now()-121000)).error,'gateway_required');
assert.equal(send({...valid(),website:'bot'}).error,'spam_blocked');
assert.equal(send({...valid(),privacy_acknowledged:false}).error,'invalid_fields');
assert.equal(send({...valid(),email:'a@example.invalid\nBCC:evil@example.invalid'}).error,'invalid_fields');
assert.equal(send({...valid(),to:'evil@example.invalid'}).error,'invalid_fields');
for(const goal of ['goal-unknown','__proto__','goal-brand\nBCC: evil@example.invalid',null,7])assert.equal(send({...valid(),goal}).error,'invalid_fields');
for(const service of ['unknown','toString','production\rBCC: evil@example.invalid',null,7])assert.equal(send({...valid(),service}).error,'invalid_fields');
let missing=valid();delete missing.goal;assert.equal(send(missing).error,'invalid_fields');
missing=valid();delete missing.service;assert.equal(send(missing).error,'invalid_fields');
assert.equal(mail.length,count);
const blank=valid();blank.goal='';blank.service='';assert.equal(send(blank).ok,true);assert.equal(mail.length,count+1);assert(!mail.at(-1).body.includes('Cél:')&&!mail.at(-1).body.includes('Szolgáltatás:'));
quota=1;assert.equal(send(valid()).error,'unavailable');assert.equal(mail.length,count+1);quota=100;
failMode='owner';const op=valid(),n=mail.length;assert.equal(send(op).error,'pending_manual_check');assert.equal(send(op).error,'pending_manual_check');assert.equal(mail.length,n);failMode='';
const sharedIp=ip();for(let i=0;i<3;i++)assert.equal(send(valid(),sharedIp).ok,true);assert.equal(send(valid(),sharedIp).error,'rate_limited');
assert(!JSON.stringify([...properties]).includes('Private brief')&&!JSON.stringify([...properties]).includes('192.0.2.1')&&!JSON.stringify([...properties]).includes('@example.invalid'));
for(const [k,v] of properties)if(k.startsWith('hsc:r:'))assert(JSON.parse(v).exp-Date.now()<=1800000);
const gateway=await import('../workers/hipstudio-contact-gateway.mjs'),handler=gateway.default;
const wrong=await handler.fetch(new Request('https://mock.workers.dev/contact',{method:'POST',headers:{Origin:'https://external.invalid'}}),{});assert.equal(wrong.status,403);
const disabled=await handler.fetch(new Request('https://mock.workers.dev/contact',{method:'POST',headers:{Origin:'https://www.hipstudio.hu'}}),{});assert.equal(disabled.status,503);
const env={HIP_CONTACT_ENABLED:'1',HIP_CONTACT_BACKEND:'https://script.google.com/macros/s/TEST_ONLY/exec',HIP_CONTACT_SIGNING_KEY:signing,HIP_CONTACT_TURNSTILE_SECRET:'mock-only'};
const makeReq=(p,token='test-token')=>new Request('https://mock.workers.dev/contact',{method:'POST',headers:{Origin:'https://www.hipstudio.hu','CF-Connecting-IP':'192.0.2.1','Content-Type':'text/plain'},body:JSON.stringify({...p,'cf-turnstile-response':token})});
const response=(body,url,status=200,headers={})=>{const r=new Response(body,{status,headers});Object.defineProperty(r,'url',{value:url});return r;};
let behavior='sent',backendHits=0,staged=null,siteHits=0,used=new Set();
const previousFetch=global.fetch;
global.fetch=async (url,options)=>{
 const u=String(url);
 if(u==='https://challenges.cloudflare.com/turnstile/v0/siteverify'){
  siteHits++;const token=options.body.get('response'),replay=used.has(token);used.add(token);
  return response(JSON.stringify({success:!replay&&behavior!=='bad_challenge',hostname:behavior==='bad_hostname'?'other.invalid':'www.hipstudio.hu',action:behavior==='bad_action'?'other':'hipstudio_contact'}),u);
 }
 if(u===env.HIP_CONTACT_BACKEND){
  backendHits++;staged=JSON.parse(options.body);assert(!staged.payload.includes('cf-turnstile-response'));assert.equal(options.redirect,'manual');
  return response(null,u,302,{Location:behavior==='bad_redirect'?'https://evil.invalid/':'https://script.googleusercontent.com/macros/echo?test=1'});
 }
 if(u==='https://script.googleusercontent.com/macros/echo?test=1'){
  assert.equal(options.method,'GET');
  if(behavior==='malformed')return response('not-json',u);
  if(behavior==='wrong_id')return response(JSON.stringify({ok:true,requestId:'wrong',notification:'sent'}),u);
  return response(JSON.stringify(envelope(staged)),u);
 }
 throw Error('Unexpected mocked fetch '+u);
};
try{
 for(const badGoal of ['goal-x',null,'goal-brand\nBCC: evil@example.invalid']){const hits=backendHits;assert.equal((await handler.fetch(makeReq({...valid(),goal:badGoal},'bad-goal'),env)).status,400);assert.equal(backendHits,hits);}
 let missing=valid();delete missing.goal;assert.equal((await handler.fetch(makeReq(missing,'missing-goal'),env)).status,400);let p=valid(),before=mail.length;
 let result=await handler.fetch(makeReq(p,'first'),env);assert.equal(result.status,200);assert.equal((await result.json()).notification,'sent');assert.equal(mail.length,before+1);
 result=await handler.fetch(makeReq(p,'first'),env);assert.equal(result.status,400);assert.equal(mail.length,before+1);
 result=await handler.fetch(makeReq(p,'retry'),env);assert.equal(result.status,200);assert.equal(mail.length,before+1);
 for(const mode of ['bad_challenge','bad_hostname','bad_action']){behavior=mode;const hits=backendHits;result=await handler.fetch(makeReq(valid(),mode),env);assert.equal(result.status,400);assert.equal(backendHits,hits);}
 for(const mode of ['bad_redirect','malformed','wrong_id']){behavior=mode;result=await handler.fetch(makeReq(valid(),mode),env);assert.equal(result.status,409);assert.equal((await result.json()).error,'pending_manual_check');}
 assert(siteHits>=9);
 const signRaw=JSON.stringify(valid()),when=Date.now();const signed=await gateway.makeEnvelope(signRaw,'192.0.2.1',signing,when);assert.equal(signed.signature,crypto.createHmac('sha256',signing).update('HIPCONTACTv3\n'+when+'\n'+signed.ipHash+'\n'+signRaw).digest('base64url'));await assert.rejects(()=>gateway.makeEnvelope(signRaw,'192.0.2.1','short',when));
}finally{global.fetch=previousFetch;}
console.log('PASS mock internal-only contact, strict fixed recipients, signed gateway, Turnstile validation, limits, replay, malformed upstream and privacy. No real emails.');
})().catch(err=>{console.error(err);process.exit(1);});
