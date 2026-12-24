// HIPStudio contact only. No CAPTCHA, cookies, or analytics. No mail sending from this Worker.
const ORIGINS=new Set(['https://www.hipstudio.hu','https://hipstudio.hu']);
const LIMIT=12000;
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
const allowedKeys=new Set(['payload_version','request_id','language','name','email','company','phone','service','message','privacy_acknowledged','website']);
function validate(raw){
 const p=JSON.parse(raw);if(!p||Array.isArray(p)||typeof p!=='object'||Object.keys(p).some(k=>!allowedKeys.has(k)))throw Error('invalid_payload');
 if(p.payload_version!=='hipstudio-contact-v1'||!['hu','en','de'].includes(p.language)||p.privacy_acknowledged!==true||typeof p.request_id!=='string'||!/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(p.request_id)||typeof p.name!=='string'||!p.name.trim()||p.name.length>120||typeof p.email!=='string'||p.email.length>254||!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(p.email)||typeof p.message!=='string'||!p.message.trim()||p.message.length>5000||p.website)throw Error('invalid_payload');
 return p;
}
export function response(status,body,origin){
 const headers={'Content-Type':'application/json;charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Vary':'Origin'};
 if(ORIGINS.has(origin))headers['Access-Control-Allow-Origin']=origin;
 return new Response(JSON.stringify(body),{status,headers});
}
export async function makeEnvelope(raw,ip,privateJwk,now=Date.now()){
 const key=await crypto.subtle.importKey('jwk',JSON.parse(privateJwk),{name:'RSASSA-PKCS1-v1_5',hash:'SHA-256'},false,['sign']);
 const ipKey=await crypto.subtle.importKey('raw',encoder.encode(privateJwk),{name:'HMAC',hash:'SHA-256'},false,['sign']);
 const ipHash=b64url(await crypto.subtle.sign('HMAC',ipKey,encoder.encode('hipstudio-ip-v1\n'+Math.floor(now/86400000)+'\n'+ip)));
 const signBody='HIPCONTACTv2\n'+now+'\n'+ipHash+'\n'+raw;
 const signature=b64url(await crypto.subtle.sign('RSASSA-PKCS1-v1_5',key,encoder.encode(signBody)));
 return {version:'hipstudio-gateway-v2',at:now,ipHash,payload:raw,signature};
}
export default{async fetch(request,env){
 const url=new URL(request.url),origin=request.headers.get('Origin')||'';
 if(url.pathname==='/health'&&request.method==='GET')return response(200,{service:'hipstudio-contact-gateway-v2',ready:env.HIP_CONTACT_ENABLED==='1'&&!!env.HIP_CONTACT_BACKEND&&!!env.HIP_CONTACT_SIGNING_KEY},origin);
 if(url.pathname!=='/contact')return response(404,{ok:false,error:'not_found'},origin);
 if(!ORIGINS.has(origin))return response(403,{ok:false,error:'origin_denied'},origin);
 if(request.method==='OPTIONS')return new Response(null,{status:204,headers:{'Access-Control-Allow-Origin':origin,'Access-Control-Allow-Methods':'POST, OPTIONS','Access-Control-Allow-Headers':'Content-Type','Vary':'Origin','Cache-Control':'no-store'}});
 if(request.method!=='POST')return response(405,{ok:false,error:'method'},origin);
 if(env.HIP_CONTACT_ENABLED!=='1'||!env.HIP_CONTACT_SIGNING_KEY||!env.HIP_CONTACT_BACKEND||!/^https:\/\/script\.google\.com\/macros\/s\/[A-Za-z0-9_-]+\/exec$/.test(env.HIP_CONTACT_BACKEND))return response(503,{ok:false,error:'unavailable'},origin);
 const ip=request.headers.get('CF-Connecting-IP');if(!ip||ip.length>64)return response(403,{ok:false,error:'origin_denied'},origin);
 if(!/^text\/plain(?:;|$)/i.test(request.headers.get('Content-Type')||''))return response(415,{ok:false,error:'invalid_payload'},origin);
 let raw,p;try{raw=await boundedBody(request);p=validate(raw);}catch(e){return response(e.message==='too_large'?413:400,{ok:false,error:'invalid_payload'},origin);}
 try{
  const envelope=await makeEnvelope(raw,ip,env.HIP_CONTACT_SIGNING_KEY);
  const backend=await fetch(env.HIP_CONTACT_BACKEND,{method:'POST',headers:{'Content-Type':'text/plain;charset=utf-8'},body:JSON.stringify(envelope),redirect:'follow',signal:AbortSignal.timeout(20000)});
  if(!backend.ok||!/^https:\/\/(?:script\.google\.com|script\.googleusercontent\.com)\//.test(backend.url))throw Error('backend');
  const result=JSON.parse(await boundedBody(backend,4096));
  if(result.ok===true&&result.requestId===p.request_id.toLowerCase()&&['sent','pending'].includes(result.notification))return response(200,{ok:true,requestId:result.requestId,notification:result.notification},origin);
  if(result.error==='rate_limited')return response(429,{ok:false,error:'rate_limited'},origin);
  if(result.error==='pending_manual_check')return response(409,{ok:false,error:'pending_manual_check'},origin);
  return response(400,{ok:false,error:'submission_rejected'},origin);
 }catch{return response(503,{ok:false,error:'unavailable'},origin);}
}};
