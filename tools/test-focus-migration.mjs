import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {legacyRedirectResponse,normalizedLegacyPath} from '../workers/hipstudio-legacy-redirects.mjs';
const plan=JSON.parse(await fs.readFile('content/photography-focus-migrations.json','utf8'));
const art=JSON.parse(await fs.readFile('content/focus-art-handoff.json','utf8'));
const manifest=JSON.parse(await fs.readFile('dist-platform/platform-build.json','utf8'));
const gsc=plan.sources.gscHistorical, extra=plan.sources.additionalWixInventory, post=plan.sources.postMigrationGscVerified;
assert.equal(gsc.length,34);assert.equal(extra.length,4);assert.equal(plan.routes.length,39);assert.deepEqual(post,['/aktfotozas']);
assert.deepEqual(new Set(plan.routes.map(r=>normalizedLegacyPath(r.from))),new Set([...gsc,...extra,...post].map(normalizedLegacyPath)));
assert.equal(plan.status,'REVIEW_NOT_ACTIVE');
const sitemap=plan.sources.liveSitemapPaths;assert.equal(sitemap.length,29);
const sitemapSet=new Set(sitemap.map(normalizedLegacyPath));
assert.equal(sitemapSet.size,29);
assert.ok([...sitemapSet].every(p=>plan.routes.some(r=>normalizedLegacyPath(r.from)===p)));
assert.equal(plan.routes.filter(r=>!sitemapSet.has(normalizedLegacyPath(r.from))).length,10);
assert.equal(plan.sources.liveSitemapChildren.reduce((n,x)=>n+x.count,0),29);
const origin=plan.canonicalOrigin,review={activationApproved:true,bookingVerified:true},q='?utm_source=legacy&test=%C3%B6&x=1&x=2';
for(const row of plan.routes){
 assert.equal(row.status,'REVIEW_NOT_ACTIVE');
 if(row.relation==='external_art_handoff'){assert.ok(art.legacyRoutes.includes(row.from));assert.equal(row.to,art.targets.hu);assert.equal(row.activationHold,'EXTERNAL_ART_STATIC_ONLY');assert.equal(legacyRedirectResponse(new Request(origin+row.from+q),plan,review),null);continue;}
 assert.ok(manifest.photographyFocus.primaryRoutes.includes(row.to),row.from);
 assert.ok(row.intent&&row.relation);
 const target=await fs.readFile('dist-platform'+row.to+'index.html','utf8');
 assert.ok(target.includes('content="noindex,nofollow"')&&target.includes('data-hs-mode="review"'),row.to);
 for(const variant of [row.from,encodeURI(row.from),row.from==='/'?'/':row.from.replace(/\/$/,'')+'/']){
  const req=new Request(origin+variant+q);
  assert.equal(legacyRedirectResponse(req,plan),null);
  const res=legacyRedirectResponse(req,plan,review);
  if(new URL(req.url).pathname===row.to){assert.equal(res,null);continue;}
  assert.equal(res.status,301,row.from);
  assert.equal(res.headers.get('Location'),origin+row.to+q);
  assert.equal(legacyRedirectResponse(new Request(res.headers.get('Location')),plan,review),null,'redirect chain or loop');
 }
}
const bookingRows=plan.routes.filter(r=>r.from.startsWith('/service-page/')||r.from.startsWith('/fotozas-arak-idopontfoglalas'));
assert.equal(bookingRows.length,10,'All 8 service booking paths, pricing hub and historical booking package path');
for(const row of bookingRows){
 if(row.relation==='external_art_handoff'){assert.equal(legacyRedirectResponse(new Request(origin+row.from+q),plan,review),null);continue;}
 assert.equal(row.activationHold,'VERIFY_BOOKING_FLOW');assert.equal(row.relation,'related');
 for(const host of ['https://www.hipstudio.hu','https://hipstudio.hu']){
  assert.equal(legacyRedirectResponse(new Request(host+row.from+q),plan,{activationApproved:true,bookingVerified:false}),null);
  assert.equal(legacyRedirectResponse(new Request(host+row.from+q),plan,{activationApproved:true,bookingVerified:true}).status,301);
 }
}
for(const legacy of ['/catering','/webdesign','/gyerekiatora'])assert.equal(plan.routes.find(r=>r.from===legacy).relation,'related');
assert.equal(plan.routes.filter(r=>r.kind==='identity').length,1);
assert.deepEqual(plan.routes.find(r=>r.from==='/aktfotozas').to,art.targets.hu);
assert.equal(plan.routes.find(r=>r.kind==='identity').from,'/hu/');
assert.equal(legacyRedirectResponse(new Request(origin+'/unknown-not-mapped'),plan,review),null);
assert.equal(legacyRedirectResponse(new Request(origin+'/fotozas-arak-idopontfoglalas'),plan,{activationApproved:true}),null,'Booking hold must fail closed until verified');
assert.equal(legacyRedirectResponse(new Request('https://hipstudio.hu/kapcsolat?x=1',{method:'HEAD'}),plan,review).headers.get('Location'),origin+'/hu/kapcsolat/?x=1');
assert.equal(legacyRedirectResponse(new Request(origin+'/service-page%2Fmuveszi-aktfotozas'),plan,review),null);
assert.equal(legacyRedirectResponse(new Request('https://not-hipstudio.example/kapcsolat'),plan,review),null);
assert.equal(legacyRedirectResponse(new Request(origin+'/kapcsolat',{method:'POST'}),plan,review),null);
assert.equal(legacyRedirectResponse(new Request(origin+'/kapcsolat#old-heading'),plan,review).headers.get('Location'),origin+'/hu/kapcsolat/','Location must not overwrite incoming fragments');
console.log('Migration plan PASS: 39 GSC/Wix URLs, 34 guarded HTTP 301 candidates + 1 identity + 4 ART-only static handoffs, final primary routes, encoded/trailing-slash and query/loop/unknown-path safety. No activation.');
