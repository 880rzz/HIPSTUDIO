import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {createLegacyHostHandler} from '../workers/hipstudio-legacy-host-adapter.mjs';
const plan=JSON.parse(await fs.readFile('dist-focus-candidate/migration-plan.json','utf8'));
const origin=plan.canonicalOrigin;
let pass=0;
const originHandler=async request=>{
  pass++;
  const u=new URL(request.url);
  return new Response('existing origin '+u.pathname,{status:200});
};
const disabled=createLegacyHostHandler({plan,originHandler});
const held=createLegacyHostHandler({plan,originHandler,activationApproved:true,originFallbackVerified:true});
const enabled=createLegacyHostHandler({plan,originHandler,activationApproved:true,originFallbackVerified:true,bookingVerified:true});
const query='?utm_campaign=legacy&x=%C3%B6&x=2';
assert.throws(()=>createLegacyHostHandler({plan,originHandler,activationApproved:'true'}));
const fallbackUnverified=createLegacyHostHandler({plan,originHandler,activationApproved:true,bookingVerified:true});
assert.equal((await fallbackUnverified(new Request(origin+'/kapcsolat'))).status,200);
assert.equal(plan.routes.filter(r=>r.activationHold==='VERIFY_BOOKING_FLOW').length,9);
for(const row of plan.routes){
  const before=pass;
  const path=row.from;
  assert.equal((await disabled(new Request(origin+path+query))).status,200);
  assert.equal(pass,before+1);
  if(row.relation==='external_art_handoff'){assert.equal((await enabled(new Request(origin+path+query))).status,200);assert.equal((await enabled(new Request('https://hipstudio.hu'+path+query,{method:'HEAD'}))).status,200);continue;}
  const local=await enabled(new Request(origin+path+query));
  if(row.kind==='identity'){
    assert.equal(local.status,200);assert.equal(pass,before+2);
  }else{
    assert.equal(local.status,301);assert.equal(local.headers.get('Location'),origin+row.to+query);
    assert.equal(pass,before+1);
  }
  const apex=await enabled(new Request('https://hipstudio.hu'+path+query,{method:'HEAD'}));
  assert.equal(apex.status,301);assert.equal(apex.headers.get('Location'),origin+row.to+query);
  const next=await enabled(new Request(origin+row.to+query));
  assert.equal(next.status,200,'no redirect chain');
  if(row.activationHold==='VERIFY_BOOKING_FLOW'){
    assert.equal((await held(new Request(origin+path+query))).status,200);
  }
}
for(const request of [new Request(origin+'/not-known'),new Request('https://other.invalid/kapcsolat'),new Request(origin+'/kapcsolat',{method:'POST'}),new Request(origin+'/service-page%2Fmuveszi-aktfotozas')]){
  assert.equal((await enabled(request)).status,200);
}
console.log('Host adapter PASS: all 39 routes, disabled pass-through, booking hold, exact WWW/apex HTTP301, query/no chain, unknown requests preserved. No deployed adapter or DNS.');
