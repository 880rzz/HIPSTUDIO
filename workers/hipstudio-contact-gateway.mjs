// HIPStudio contact only. Mandatory origin-bound Turnstile; no cookies, analytics or mail from Worker.
const ORIGINS=new Set(['https://www.hipstudio.hu','https://hipstudio.hu']);
const LIMIT=16000;
const SIGNED_LIMIT=12000;
const TURNSTILE_ACTION='hipstudio_contact';
const encoder=new TextEncoder();
const b64url=bytes=>btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
async function boundedBody(request,max=LIMIT){
 const size=request.headers.get('Content-Length');if(size&&(!/^\d+$/.test(size)||Number(size)>max))throw Error('too_large');
 const reader=request.body?.getReader();if(!reader)throw Error('invalid_payload');
 const chunks=[];let total=0;
 try{while(true){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>max){await reader.cancel();throw Error('too_large');}chunks.push(value);}}
 finally{reader.releaseLock();}
 const data=new Uint8Array(total);let off=0;for(const c of chunks){data.set(c,off);off+=c.byteLength;}
 return new TextDecoder('utf-8',{fatal:true}).decode(data);
}
const allowedKeys=new Set(['payload_version','request_id','language','name','email','company','phone','service','goal','message','privacy_acknowledged','website','cf-turnstile-response']);
const SERVICES = new Set(["","portrait","brand","event","production","podcast","streaming","other"]);
const GOALS = new Set(["","goal-portrait","goal-brand","goal-event","goal-production","goal-podcast","goal-stream","goal-other"]);
function validate(raw){
 const p=JSON.parse(raw);if(!p||Array.isArray(p)||typeof p!=='object'||Object.keys(p).some(k=>!allowedKeys.has(k)))throw Error('invalid_payload');
 if(p.payload_version!=='hipstudio-contact-v1'||!['hu','en','de'].includes(p.language)||p.privacy_acknowledged!==true||typeof p.request_id!=='string'||!/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(p.request_id)||typeof p.name!=='string'||!p.name.trim()||p.name.length>120||typeof p.email!=='string'||p.email.length>254||!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(p.email)||typeof p.message!=='string'||!p.message.trim()||p.message.length>4000||!SERVICES.has(p.service)||!GOALS.has(p.goal)||p.website)throw Error('invalid_payload');
 return p;
}
export function response(status,body,origin){
 const headers={'Content-Type':'application/json;charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Vary':'Origin'};
 if(ORIGINS.has(origin))headers['Access-Control-Allow-Origin']=origin;
 return new Response(JSON.stringify(body),{status,headers});
}
export async function makeEnvelope(raw,ip,secret,now=Date.now()){
 if(typeof secret!=='string'||!/^[A-Za-z0-9_-]{43}$/.test(secret))throw Error('signing_config');
 const key=await crypto.subtle.importKey('raw',encoder.encode(secret),{name:'HMAC',hash:'SHA-256'},false,['sign']);
 const ipHash=b64url(await crypto.subtle.sign('HMAC',key,encoder.encode('hipstudio-ip-v1\n'+Math.floor(now/86400000)+'\n'+ip)));
 const signBody='HIPCONTACTv3\n'+now+'\n'+ipHash+'\n'+raw;
 const signature=b64url(await crypto.subtle.sign('HMAC',key,encoder.encode(signBody)));
 return {version:'hipstudio-gateway-v3',at:now,ipHash,payload:raw,signature};
}
async function verifyTurnstile(token,origin,ip,secret){
 if(typeof token!=='string'||!token||token.length>2048||!secret)return false;
 try{
  const result=await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({secret,response:token,remoteip:ip}),redirect:'error',signal:AbortSignal.timeout(8000)});
  if(!result.ok)return false;
  const data=JSON.parse(await boundedBody(result,4096));
  return data.success===true&&String(data.hostname||'').toLowerCase()===new URL(origin).hostname&&data.action===TURNSTILE_ACTION;
 }catch{return false;}
}
async function callBackend(url,envelope){
 let result=await fetch(url,{method:'POST',headers:{'Content-Type':'text/plain;charset=utf-8'},body:JSON.stringify(envelope),redirect:'manual',signal:AbortSignal.timeout(20000)});
 if([301,302,303].includes(result.status)){
  const destination=new URL(result.headers.get('Location')||'',url);
  if(destination.protocol!=='https:'||destination.hostname!=='script.googleusercontent.com'||destination.username||destination.password)throw Error('backend');
  result=await fetch(destination.href,{method:'GET',redirect:'error',signal:AbortSignal.timeout(15000)});
 }
 if(!result.ok||!/^https:\/\/(?:script\.google\.com|script\.googleusercontent\.com)\//.test(result.url))throw Error('backend');
 return JSON.parse(await boundedBody(result,4096));
}
export default{async fetch(request,env){
 const url=new URL(request.url),origin=request.headers.get('Origin')||'';
 if(url.pathname==='/health'&&request.method==='GET')return response(200,{service:'hipstudio-contact-gateway-v3',ready:env.HIP_CONTACT_ENABLED==='1'&&!!env.HIP_CONTACT_BACKEND&&!!env.HIP_CONTACT_SIGNING_KEY&&!!env.HIP_CONTACT_TURNSTILE_SECRET},origin);
 if(url.pathname!=='/contact')return response(404,{ok:false,error:'not_found'},origin);
 if(!ORIGINS.has(origin))return response(403,{ok:false,error:'origin_denied'},origin);
 if(request.method==='OPTIONS')return new Response(null,{status:204,headers:{'Access-Control-Allow-Origin':origin,'Access-Control-Allow-Methods':'POST, OPTIONS','Access-Control-Allow-Headers':'Content-Type','Vary':'Origin','Cache-Control':'no-store'}});
 if(request.method!=='POST')return response(405,{ok:false,error:'method'},origin);
 if(env.HIP_CONTACT_ENABLED!=='1'||!env.HIP_CONTACT_SIGNING_KEY||!env.HIP_CONTACT_BACKEND||!env.HIP_CONTACT_TURNSTILE_SECRET||!/^https:\/\/script\.google\.com\/macros\/s\/[A-Za-z0-9_-]+\/exec$/.test(env.HIP_CONTACT_BACKEND))return response(503,{ok:false,error:'unavailable'},origin);
 const ip=request.headers.get('CF-Connecting-IP');if(!ip||ip.length>64)return response(403,{ok:false,error:'origin_denied'},origin);
 if(!/^text\/plain(?:;|$)/i.test(request.headers.get('Content-Type')||''))return response(415,{ok:false,error:'invalid_payload'},origin);
 let raw,p;try{raw=await boundedBody(request);p=validate(raw);}catch(e){return response(e.message==='too_large'?413:400,{ok:false,error:'invalid_payload'},origin);}
 // Origin allowlist is not anti-bot authentication; verify a single-use token first.
 if(!await verifyTurnstile(p['cf-turnstile-response'],origin,ip,env.HIP_CONTACT_TURNSTILE_SECRET))return response(400,{ok:false,error:'challenge_failed'},origin);
 delete p['cf-turnstile-response'];const signed=JSON.stringify(p);
 if(encoder.encode(signed).length>SIGNED_LIMIT)return response(413,{ok:false,error:'invalid_payload'},origin);
 let envelope;try{envelope=await makeEnvelope(signed,ip,env.HIP_CONTACT_SIGNING_KEY);}catch{return response(503,{ok:false,error:'unavailable'},origin);}
 try{
  const result=await callBackend(env.HIP_CONTACT_BACKEND,envelope);
  if(result.ok===true&&result.requestId===p.request_id.toLowerCase()&&result.notification==='sent')return response(200,{ok:true,requestId:result.requestId,notification:'sent'},origin);
  if(result.error==='rate_limited')return response(429,{ok:false,error:'rate_limited'},origin);
  if(result.error==='pending_manual_check'||result.ok===true)return response(409,{ok:false,error:'pending_manual_check'},origin);
  if(['invalid_fields','invalid_payload','spam_blocked','request_id_conflict','gateway_required','gateway_invalid'].includes(result.error))return response(400,{ok:false,error:'submission_rejected'},origin);
  if(['unavailable','busy','submission_failed'].includes(result.error)&&result.ok===false)return response(503,{ok:false,error:'unavailable'},origin);
  return response(409,{ok:false,error:'pending_manual_check'},origin);
 }catch{return response(409,{ok:false,error:'pending_manual_check'},origin);}
}};
