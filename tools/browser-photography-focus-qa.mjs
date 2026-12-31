import { chromium } from 'playwright';
import AxeBuilder from '@axe-core/playwright';
import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';
import { gunzipSync } from 'node:zlib';
const refManifest=JSON.parse(await fs.readFile('content/full-reference-assets.json','utf8')).assets;
const refReplacements=JSON.parse(await fs.readFile('content/focus-reference-owner-replacements.json','utf8')).records;
const refCaptures=JSON.parse(await fs.readFile('content/focus-reference-source-captures.json','utf8')).records;
const refIllustrations=new Map(JSON.parse(await fs.readFile("content/focus-reference-illustrations.json","utf8")).records.map(x=>[x.archivePath,x]));
const refOwners=new Map(refReplacements.map(x=>[x.withheldPath,x.path]));
const refSourceCaptures=new Set(refCaptures.map(x=>x.withheldPath).filter(x=>!refOwners.has(x)&&!refIllustrations.has(x)));
const refSourceArchives=new Set(refManifest.filter(x=>x.reuseDecision.status==='publish'&&!refOwners.has(x.path)&&!refIllustrations.has(x.path)).map(x=>x.path));
const root=path.resolve('dist-platform');
const m=JSON.parse(await fs.readFile(path.join(root,'platform-build.json'),'utf8'));
const c=JSON.parse(await fs.readFile('content/photography-focus.json','utf8'));
const homeJourney=JSON.parse(await fs.readFile('content/focus-home-journey.json','utf8'));
const portfolio=JSON.parse(await fs.readFile('content/focus-full-portfolio.json','utf8'));
const partnerPortfolio=JSON.parse(await fs.readFile('content/focus-partner-portfolio.json','utf8'));
const partnerIds=new Set(partnerPortfolio.images.map(i=>i.id));
const galleryIds=m.photographyFocus.serviceGalleryIds;
const art=JSON.parse(await fs.readFile('content/focus-art-handoff.json','utf8'));
const wix=JSON.parse(await fs.readFile('content/focus-wix-local-sources.json','utf8'));
const history=wix.documents.find(x=>x.title.includes('2021'));assert.ok(history);
const logos=JSON.parse(await fs.readFile('content/focus-partner-logos.json','utf8')).logos;
const streamPhotos=JSON.parse(await fs.readFile('content/focus-streaming-partner.json','utf8')).records;
const portfolioById=new Map([...portfolio.images,...partnerPortfolio.images].map(i=>[i.id,i]));
const origin=process.env.HIPSTUDIO_FOCUS_ORIGIN||'http://127.0.0.1:4176';
const prefix=process.env.HIPSTUDIO_FOCUS_PREFIX||'';
const browser=await chromium.launch({...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{}),headless:true});
const context=await browser.newContext();
const page=await context.newPage();
const external=[],errors=[],posts=[],failures=[];
page.on('pageerror',e=>errors.push(e.message));
page.on('request',r=>{if(r.method()==='POST')posts.push(r.url());if(!r.url().startsWith(origin)&&!r.url().startsWith('data:'))external.push(r.url());});
await page.route('**/*',r=>r.request().url().startsWith(origin)?r.continue():r.abort());
let rendered=0;
try{
 for(const width of [320,390,768,1024,1440,1920]){
  await page.setViewportSize({width,height:900});
  for(const route of m.photographyFocus.primaryRoutes){
   const response=await page.goto(origin+prefix+route,{waitUntil:'load'});
   assert.equal(await page.locator('[href],[src],[srcset],[poster],[action]').evaluateAll(nodes=>nodes.filter(n=>['href','src','srcset','poster','action'].some(k=>/(?:https?:)?\/\/[^\s/]*(?:wixstatic\.com|wixsite\.com|wix\.com|wixpress\.com|wixapps\.net)(?:[/:]|$)/i.test(n.getAttribute(k)||''))).length),0,`No active Wix navigation or asset: ${route} @ ${width}`);
   await page.evaluate(async()=>{for(const image of document.images){if(image.loading==='lazy')image.loading='eager';}await Promise.all([...document.images].map(i=>i.decode().catch(()=>{})));});
   const geometry=await page.evaluate(()=>({nonwhiteGraphics:[...document.querySelectorAll('[data-original-graphic],img[src*="focus-graphics/"]')].map(n=>n.outerHTML.slice(0,200)),overflow:document.documentElement.scrollWidth>innerWidth+1,overflowNodes:document.documentElement.scrollWidth>innerWidth+1?[...document.querySelectorAll("main *, header *, footer *")].filter(n=>{const r=n.getBoundingClientRect();return r.width>0&&r.right>innerWidth+1}).slice(0,20).map(n=>({tag:n.tagName,className:typeof n.className==="string"?n.className:"",text:n.textContent.slice(0,80),right:Math.round(n.getBoundingClientRect().right)})):[],h1:document.querySelectorAll('h1').length,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.currentSrc),robots:document.querySelector('meta[name=robots]')?.content,photoImages:[...document.querySelectorAll('[data-portfolio-image] img')].map(i=>({id:i.closest('[data-portfolio-image]')?.dataset.portfolioImage||'',url:i.currentSrc,alt:i.alt,loading:i.getAttribute('loading')})),categoryImages:[...document.querySelectorAll('[data-category-visual] img')].map(i=>({id:i.closest('[data-category-visual]').dataset.categoryVisual,url:i.currentSrc,alt:i.alt})),referencePreviews:[...document.querySelectorAll('[data-reference-preview] img')].map(i=>i.currentSrc),streamPhotos:[...document.querySelectorAll('[data-stream-partner-photo] img')].map(i=>({id:i.closest('[data-stream-partner-photo]').dataset.streamPartnerPhoto,url:i.currentSrc,alt:i.alt}))}));
   const key=c.serviceGroups.find(k=>Object.values(c.routes[k]).includes(route));
   const lang=route.split('/')[1]; const galleryKey=Object.values(c.routes.private).includes(route)?'private':key; const isReference=Object.values(c.routes.references).includes(route);const expected=isReference?Object.values(m.photographyFocus.referenceGalleryIds).flat():galleryIds[galleryKey]||[];
   const heroPhotos=Object.fromEntries(Object.entries(c.serviceHeroMedia).filter(([,v])=>['photo','portfolio-partner-photo'].includes(v.kind)).map(([k,v])=>[k,v.id]));const isHome=Object.values(c.routes.home).includes(route);const categoryExpected=isHome||isReference?[]:heroPhotos[key]?[heroPhotos[key]]:[];
   assert.deepEqual(geometry.categoryImages.map(i=>i.id),categoryExpected);
   const language=route.split('/')[1];
   assert.equal(await page.locator('.hs-header .hs-brand-lockup small').count(),0);
   const compactHeader=await page.locator('.hs-header').evaluate(n=>{const q=s=>n.querySelector(s),box=q('.hs-header-wordmark').getBoundingClientRect(),a=q('.hs-head-actions').getBoundingClientRect();return {compact:n.querySelector('.hs-header-details')===null,height:n.getBoundingClientRect().height,oneRow:box.right<=a.left+1&&Math.abs((box.top+box.bottom-a.top-a.bottom)/2)<2,targets:[...n.querySelectorAll('.hs-langs a,.hs-menu-open')].every(x=>{const r=x.getBoundingClientRect();return r.width>=43.5&&r.height>=43.5})};});
   if(width<=850){assert.ok(compactHeader.compact&&compactHeader.height<=65&&compactHeader.oneRow&&compactHeader.targets,JSON.stringify({route,width,compactHeader}));}
   else{assert.equal(compactHeader.compact,true);const compactFit=await page.locator('.hs-header .hs-header-wordmark').evaluate(n=>{const r=n.getBoundingClientRect(),a=document.querySelector('.hs-header .hs-head-actions').getBoundingClientRect();return {fits:r.right<=a.left+1,scrollWidth:n.scrollWidth,width:r.width,left:r.left,right:r.right,actionsLeft:a.left};});assert.ok(compactFit.fits&&compactFit.scrollWidth<=compactFit.width+1,`Compact wordmark must fit without header overlap: ${route} @ ${width} ${JSON.stringify(compactFit)}`);}
   if(key==='production'){assert.equal(await page.locator('main img').count(),1);assert.equal(await page.locator('[data-production-illustration]').count(),1);assert.equal(await page.locator('[data-depth-card]').count(),5);}
   if(key==='stream')assert.equal(await page.locator('[data-depth-card]').count(),4);
   if(expected.length>15&&!isReference)assert.ok(await page.locator('.hs-more-portfolio').evaluate(n=>{
     // Private artistic portfolio is intentionally closed on initial render;
     // measure the interactive button only after making its parent visible.
     const parents=[];for(let p=n.parentElement;p;p=p.parentElement){if(p instanceof HTMLDetailsElement&&!p.open){parents.push(p);p.open=true;}}
     const box=n.getBoundingClientRect(), summary=n.querySelector('summary').getBoundingClientRect();
     const gap=box.width>0&&summary.width>0&&summary.top-box.top>=12;
     for(const p of parents)p.open=false;
     return gap;
   }),`Gallery button must not touch the line: ${route} @ ${width}`);

   const photoGeometry=await page.locator('[data-category-visual] img,[data-podcast-still] img,[data-stream-partner-photo] img,[data-service-card] figure img,[data-portfolio-image] img').evaluateAll(imgs=>imgs.map(i=>{const r=i.getBoundingClientRect();return {w:r.width,h:r.height,nw:i.naturalWidth,nh:i.naturalHeight,closed:!!i.closest('details:not([open])'),square:!!i.closest('[data-service-stage=attention] figure.hs-hero-visual')};}));
   assert.ok(photoGeometry.filter(i=>!i.closed).every(i=>i.w>0&&i.h>0&&i.nw>0&&i.nh>0&&Math.abs(i.h-(i.square?i.w:i.w*i.nh/i.nw))<2),`Native photograph aspect ratio: ${route} @ ${width}`);
   if(key==='event'){const v=page.locator('[data-hs-video=gnuMDSWR_tg]');assert.equal(await v.count(),1);assert.equal(await v.locator('iframe').count(),0);const r=await v.locator('img').boundingBox();assert.ok(r.width>0&&Math.abs(r.width-r.height)<2);}
   if(key){assert.equal(await page.locator('.hs-hero-layout figure.hs-hero-visual').first().evaluate(n=>getComputedStyle(n).borderTopWidth),'0px');}
   if(isHome){
     assert.deepEqual(await page.locator('[data-home-stage]').evaluateAll(ns=>ns.map(n=>n.dataset.homeStage)),homeJourney.steps);
     assert.deepEqual(await page.locator('[data-home-line-art]').evaluateAll(ns=>ns.map(n=>n.dataset.homeLineArt)),['hero',...c.serviceGroups,'references']);
     assert.equal(await page.locator('main img').count(),1);
     assert.equal(await page.locator('#evidence [data-home-line-art=references]').count(),1);
     const artSizes=await page.locator('main .hs-pop-art').evaluateAll(ns=>ns.map(n=>{const r=n.getBoundingClientRect();return [r.width,r.height]}));assert.equal(artSizes.length,7);assert.ok(artSizes.every(([w,h])=>w>55&&h>44));
     assert.equal(await page.locator('[data-home-line-art="hero"] img').evaluate(i=>i.complete&&i.naturalWidth===640&&i.naturalHeight===420),true);
     assert.equal(await page.locator('[data-home-line-art="hero"] img').getAttribute('alt'),'');
     const background=await page.locator('[data-home-line-art=hero]').evaluate(n=>{const style=getComputedStyle(n), r=n.getBoundingClientRect(),hero=n.closest('.hs-goal-hero').getBoundingClientRect(),copy=n.closest('.hs-goal-hero').querySelector('.hs-goal-hero-copy').getBoundingClientRect(),img=n.querySelector('img'),im=img.getBoundingClientRect();return {position:style.position,opacity:Number(style.opacity),pointer:style.pointerEvents,mask:style.maskImage||style.webkitMaskImage,cover:getComputedStyle(img).objectFit,full:[r.left-hero.left,r.top-hero.top,r.width-hero.width,r.height-hero.height,im.width-r.width,im.height-r.height],copy:[copy.left-hero.left,hero.right-copy.right,copy.top-hero.top,hero.bottom-copy.bottom]};});assert.equal(background.position,'absolute');assert.ok(background.opacity>0&&background.opacity<=.43);assert.equal(background.pointer,'none');assert.equal(background.cover,'cover');assert.match(background.mask,/linear-gradient/);assert.ok(background.full.every(x=>Math.abs(x)<2),`Hero illustration must cover the entire block: ${route} @ ${width}`);assert.ok(background.copy.every(x=>x>=-1),`Readable copy must fit inside hero: ${route} @ ${width}`);
     assert.equal(await page.locator('main [data-service]').count(),6);
   }else{assert.equal(await page.locator('[data-home-line-art]').count(),0);assert.deepEqual(await page.locator('[data-service-pop-art]').evaluateAll(ns=>ns.map(n=>n.dataset.servicePopArt)),key?[key]:[]);const art=page.locator('main [data-hero-backdrop]');assert.equal(await art.count(),1,`Dedicated thematic hero backdrop: ${route}`);const geo=await art.evaluate(n=>{const r=n.getBoundingClientRect(),h=n.closest('.hs-hero').getBoundingClientRect(),s=getComputedStyle(n);return {key:n.dataset.heroBackdrop,position:s.position,pointer:s.pointerEvents,opacity:Number(s.opacity),mask:s.maskImage||s.webkitMaskImage,hidden:n.getAttribute('aria-hidden'),extents:[r.left-h.left,r.top-h.top,r.width-h.width,r.height-h.height]}});assert.ok(geo.key&&geo.extents.every(x=>Math.abs(x)<2));assert.equal(geo.hidden,'true');assert.equal(geo.position,'absolute');assert.equal(geo.pointer,'none');assert.ok(geo.opacity>0&&geo.opacity<=.26);assert.match(geo.mask,/linear-gradient/);if(key)assert.equal(geo.key,key);}
   assert.ok(geometry.categoryImages.every(i=>{const record=portfolioById.get(i.id);return record&&record.alt[lang]===i.alt&&record.variants.some(v=>new URL(i.url).pathname===prefix+(partnerIds.has(i.id)?'/assets/focus-partner-portfolio/':'/assets/focus-portfolio/')+v.file)}));
   assert.deepEqual(geometry.referencePreviews.map(i=>new URL(i).pathname),key==='stream'?[prefix+'/assets/focus-reference-previews/varos-hangja-award.jpg']:[]);
   assert.deepEqual(geometry.streamPhotos.map(i=>i.id),key==='stream'?[c.serviceHeroMedia.stream.id,...streamPhotos.filter(r=>r.id!==c.serviceHeroMedia.stream.id).map(r=>r.id)]:[]);
   assert.ok(geometry.streamPhotos.every(i=>{const r=streamPhotos.find(r=>r.id===i.id);return r&&r.alt[lang]===i.alt&&r.variants.some(v=>new URL(i.url).pathname===prefix+'/assets/focus-streaming-partner/'+v.file)}));
   const podcastImages=await page.locator('[data-podcast-still] img').evaluateAll(imgs=>imgs.map(i=>({url:i.currentSrc,alt:i.alt})));
   assert.equal(podcastImages.length,key==='podcast'?1:0);
   assert.ok(podcastImages.every(i=>i.alt===c.podcastEvidence.still.alt[lang]&&c.podcastEvidence.still.variants.some(v=>new URL(i.url).pathname===prefix+'/assets/focus-podcast-still/'+v.file)));
   const softLinks=await page.locator('main a.hs-text-link:is([href^="/"],[href^="#"]),main .hs-need-links a[href^="/"]').evaluateAll(nodes=>nodes.filter(n=>n.getClientRects().length).map(n=>({h:n.getBoundingClientRect().height,b:getComputedStyle(n).borderTopWidth})));
   assert.ok(softLinks.every(x=>x.h>=43&&x.b==='1px'),`Quiet internal link outlines and touch targets: ${route} @ ${width}`);
   const logoCount=await page.locator('[data-partner-logo]').count();
   assert.equal(logoCount,Object.values(c.routes.partners).includes(route)?logos.length:0);
   const portfolioInvalid=JSON.stringify(geometry.photoImages.map(i=>i.id))!==JSON.stringify(expected)||geometry.photoImages.some(i=>{const record=portfolioById.get(i.id);return !record||i.alt!==record.alt[lang]||!record.variants.some(v=>new URL(i.url).pathname===prefix+(partnerIds.has(i.id)?'/assets/focus-partner-portfolio/':'/assets/focus-portfolio/')+v.file);});
   if(response?.status()!==200||geometry.overflow||geometry.h1!==1||geometry.broken.length||geometry.nonwhiteGraphics.length||portfolioInvalid||geometry.robots!=='noindex,nofollow')failures.push({route,width,...geometry,status:response?.status()});
   if(width===390||width===1440){const axe=await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa','wcag22aa']).analyze();if(axe.violations.length)failures.push({route,width,violations:axe.violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)}))});}
   rendered++;
  }
 }
 for(const lang of ['hu','en','de']){
   await page.setViewportSize({width:390,height:844});await page.goto(origin+prefix+c.routes.home[lang],{waitUntil:'load'});
   const palette=await page.evaluate(()=>({header:getComputedStyle(document.querySelector('.hs-header')).backgroundColor,hero:getComputedStyle(document.querySelector('.hs-goal-hero')).backgroundColor,ink:getComputedStyle(document.querySelector('.hs-goal-hero')).color,footer:getComputedStyle(document.querySelector('.hs-footer')).backgroundColor}));
   assert.equal(palette.header,'rgb(17, 19, 21)');
   assert.equal(palette.hero,'rgb(255, 255, 255)');
   assert.equal(palette.ink,'rgb(38, 40, 42)');
   assert.equal(palette.footer,'rgb(255, 255, 255)');
   const toggle=page.locator('[data-hs-menu-open]');await toggle.click();
   assert.equal(await page.locator('#hs-menu').evaluate(n=>n.open),true);
   assert.deepEqual(await page.locator('#hs-menu nav').first().locator('[data-menu-destination]').evaluateAll(nodes=>nodes.map(n=>n.dataset.menuDestination)),c.homeNeeds.flatMap(n=>n.services).concat('contact'));
   assert.equal(await page.locator('#services [data-service]').count(),6);
   assert.equal(await page.locator('#services [data-client-need]').count(),6);
   assert.deepEqual(await page.locator('#services [data-service-card]').evaluateAll(nodes=>nodes.map(n=>n.dataset.serviceCard)),c.serviceGroups);
   for(const key of c.serviceGroups){
     const card=page.locator(`[data-service-card="${key}"]`);
     assert.equal(await card.getAttribute('data-media-kind'),'pop-art-illustration');
     assert.equal(await card.locator('svg').getAttribute('data-home-line-art'),key);
     assert.equal(await card.locator('[data-service]').getAttribute('href'),prefix+c.routes[key][lang]);
     assert.equal(await card.locator('h3').innerText(),homeJourney.goals[key].title[lang]+' →');
     assert.equal(await card.locator('img').count(),0);
   }
   await page.keyboard.press('Escape');
   await page.setViewportSize({width:1440,height:900});
   const cards=await page.locator('#services [data-client-need]').evaluateAll(nodes=>nodes.map(n=>{const r=n.getBoundingClientRect();return [Math.round(r.top),Math.round(r.width),Math.round(r.height)]}));
   assert.equal(cards.length,6);assert.ok(cards.every((x,i)=>Math.abs(x[0]-cards[Math.floor(i/2)*2][0])<2&&Math.abs(x[1]-cards[0][1])<2)&&cards[2][0]>cards[0][0],'three rows of two top-aligned desktop goal links with equal widths');
   await page.setViewportSize({width:390,height:844});await toggle.click();
   assert.equal(await toggle.getAttribute('aria-expanded'),'true');
   assert.deepEqual(await page.locator('#hs-menu').evaluate(n=>{const s=getComputedStyle(n);return [s.backgroundColor,s.backgroundImage.includes('linear-gradient')]}),['rgb(255, 255, 255)',true]);
   assert.ok(await page.locator('#hs-menu .hs-menu-panel').evaluateAll(nodes=>nodes.length===4&&nodes.every(n=>{const s=getComputedStyle(n);return s.borderTopWidth==='0px'&&s.borderRadius==='0px'&&s.backgroundColor==='rgba(0, 0, 0, 0)'})));
   const menuAxe=await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa','wcag22aa']).analyze();
   assert.deepEqual(menuAxe.violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)})),[]);

   await page.keyboard.press('Escape');
   assert.equal(await page.locator('#hs-menu').evaluate(n=>n.open),false);
   assert.equal(await toggle.evaluate(n=>document.activeElement===n),true);
   await page.locator('main [data-home-stage="attention"] a[href="#services"]').click();
   assert.equal(new URL(page.url()).hash,'#services');
   for(const key of c.serviceGroups){
     await page.goto(origin+prefix+c.routes.home[lang],{waitUntil:'load'});
     await page.locator(`main #services a[data-service="${key}"]`).click();
     await page.waitForLoadState('domcontentloaded');
     assert.equal(new URL(page.url()).pathname,prefix+c.routes[key][lang]);
     const nav=page.locator('.hs-section-nav').first();
     assert.equal(await nav.locator('a').count(),6);
     const folds=page.locator('[data-service-decision]');
     assert.deepEqual(await folds.evaluateAll(ns=>ns.map(n=>[n.dataset.serviceDecision,n.open])),[['fit',false],['scope',false],['evidence',false],['process',false],['questions',false]]);
     // Every decision is independently keyboard-operable and its expanded content fits.
     for(const fold of await folds.all()){
       const summary=fold.locator(':scope > summary');
       await summary.focus();await page.keyboard.press('Enter');
       assert.equal(await fold.evaluate(n=>n.open),true);
       assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
       await summary.focus();await page.keyboard.press('Enter');
       assert.equal(await fold.evaluate(n=>n.open),false);
     }
     await nav.locator('a[href="#process"]').click();
     assert.equal(new URL(page.url()).hash,'#process');
     await page.locator('[data-service-decision=process][open]').waitFor({state:'visible'});
     assert.equal(await page.locator('#process').isVisible(),true);
     await nav.locator('a[href="#questions"]').click();
     assert.equal(new URL(page.url()).hash,'#questions');
     await page.locator('[data-service-decision=questions][open]').waitFor({state:'visible'});
     assert.ok(await page.locator('#questions').isVisible());
     assert.deepEqual(await page.locator('main [data-service-stage]').evaluateAll(nodes=>nodes.map(n=>n.dataset.serviceStage)),['attention','understanding','trust','retention','action']);
     assert.ok(await page.locator('main a[href]').evaluateAll((anchors,ref)=>anchors.every(a=>a.getAttribute('href').startsWith('#')||a.pathname===ref||(a.target==='_blank'&&a.origin!==location.origin)),prefix+c.routes.references[lang]));
     assert.equal(await page.locator('main a[href="#request"],main a[href^="mailto:"],main a[href^="tel:"]').count(),0);
     assert.ok(await page.locator('#request h2').isVisible());

     const more=page.locator('.hs-more-portfolio');
     if((galleryIds[key]||[]).length>0){
       const expected=Math.min(15,galleryIds[key].length);
       const visible=page.locator('[data-portfolio-image] img:visible');
       // Wait for the page's expected visible gallery layout, then check exact count as before.
       await visible.nth(expected-1).waitFor({state:'visible',timeout:10000});
       assert.equal(await visible.count(),expected,`${lang}/${key}: initial gallery visible count`);
     }
     if((galleryIds[key]||[]).length>15){assert.equal(await more.count(),1); assert.ok(await more.evaluate(n=>n.querySelector('summary').getBoundingClientRect().top-n.getBoundingClientRect().top>=12), 'Gallery button must not touch the line');assert.equal(await more.evaluate(n=>n.open),false);await more.locator('summary').click();assert.equal(await more.evaluate(n=>n.open),true);}
     const details=page.locator('.hs-faq details');const expectedFAQ=c.services.find(s=>s.key===key).faq[lang];assert.equal(await details.count(),expectedFAQ.length);assert.deepEqual(await details.locator('summary').allTextContents(),expectedFAQ.map(pair=>pair[0]));assert.equal(await page.locator('.hs-faq details[open]').count(),0);
     await details.first().locator('summary').click();assert.equal(await details.first().evaluate(n=>n.open),true);assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
   }
   await page.goto(origin+prefix+c.routes.portrait[lang],{waitUntil:'load'});
   assert.equal(await page.locator('main a[href="'+prefix+c.routes.private[lang]+'"]').count(),0);
   await page.goto(origin+prefix+c.routes.private[lang],{waitUntil:'load'});
   assert.equal(await page.locator('main [data-private-gallery]').count(),1);assert.equal(await page.locator('[data-private-gallery]').evaluate(n=>n.open),false);assert.equal(await page.locator('[data-private-gallery] img').count(),5);assert.equal(await page.locator('[data-private-gallery] img:visible').count(),0);
   assert.equal(await page.locator('main a[href="#request"],main a[href^="mailto:"],main a[href^="tel:"]').count(),0);
   assert.ok(await page.locator('#request h2').isVisible());
   assert.equal(await page.locator('[data-art-handoff] a').getAttribute('href'),art.targets[lang]);
   // Explicit review contact route remains available via the global navigation.
   await page.goto(origin+prefix+c.routes.contact[lang]+'?service=portrait',{waitUntil:'domcontentloaded'});
   assert.equal(await page.locator('[name=service]').inputValue(),'portrait');
   await page.goto(origin+prefix+c.routes.portrait[lang],{waitUntil:'load'});
   const alternate=lang==='hu'?'en':'hu';
   await page.locator('.hs-header .hs-langs a[hreflang="'+alternate+'"]').click();
   assert.equal(new URL(page.url()).pathname,prefix+c.routes.portrait[alternate]);
   for(const width of [320,1440]){
     await page.setViewportSize({width,height:900});
     await page.goto(origin+prefix+c.routes.stream[lang],{waitUntil:'load'});
     const conference=page.locator('#historical-conference-streaming');
     const partner=page.locator('#deak-andras-partner');
     assert.equal(await conference.count(),1);assert.equal(await partner.count(),1);
     assert.equal(await conference.isVisible(),true);assert.equal(await partner.isVisible(),true);
     assert.equal(await conference.locator('a[href="'+prefix+history.paths[lang]+'#page-22"],a[href$="#page=22"]').count(),0);
     assert.equal(await partner.locator('a[href="https://www.deakandras.com/videos"],a[href="https://www.deakandras.com/"]').count(),0);
     assert.equal(await partner.locator('li').count(),3);
     assert.equal(await page.locator('#historical-conference-streaming img,#deak-andras-partner img,#historical-conference-streaming video,#deak-andras-partner video').count(),0);
     await page.locator('main a[href="#service-reference-reference-entry-4103943ff2278fe6e571"]').click();
     assert.equal(new URL(page.url()).pathname,prefix+c.routes.stream[lang]);
     assert.equal(new URL(page.url()).hash,'#service-reference-reference-entry-4103943ff2278fe6e571');
     assert.ok(await page.locator('#service-reference-reference-entry-4103943ff2278fe6e571').isVisible());
     // The complete archive remains available independently, not a detour.
     await page.goto(origin+prefix+c.routes.references[lang]+'#varos-hangja-miskolc-2012',{waitUntil:'domcontentloaded'});
     const streamingCard=page.locator('article[data-historical-service="stream"]');
     await page.waitForLoadState('domcontentloaded');
     await streamingCard.waitFor({state:'attached',timeout:15000});
     assert.equal(await streamingCard.count(),1);
     assert.equal(await streamingCard.isVisible(),true);
     assert.equal(await streamingCard.locator('#varos-hangja-miskolc-2012').count(),1);
     const archivedPath=prefix+history.paths[lang]+'#page-21';
     const archiveSource=streamingCard.locator('a[href="'+archivedPath+'"]');
     assert.equal(await archiveSource.count(),1);
     assert.equal(await archiveSource.getAttribute('data-source-provenance'),history.sourceUrl+'#page=21');
     assert.equal(await streamingCard.locator('a[href="'+history.sourceUrl+'#page=21"]').count(),0);
     assert.ok(await streamingCard.locator('.hs-evidence-links .hs-source-links a').count()>=6);
     assert.equal(await streamingCard.locator('a[href="https://www.youtube.com/watch?v=fnQivsllXbA"]').count(),1);
     assert.match(await streamingCard.locator('a[href="https://www.youtube.com/watch?v=fnQivsllXbA"]').textContent(),/BANHALMI X HIPStudio/);
     assert.match(await streamingCard.innerText(),/New Kids on the Block/);
     assert.equal(await streamingCard.locator('img').count(),1);
     assert.equal(await streamingCard.locator('video,audio,iframe').count(),0);
     assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
     await page.goto(origin+archivedPath,{waitUntil:'load'});
     assert.equal(await page.locator('h1').count(),1);assert.equal(await page.locator('#page-21').count(),1);
     assert.equal(await page.locator('meta[name=robots]').getAttribute('content'),'noindex,nofollow');
     assert.equal(await page.locator('a[href^="https://docs.wixstatic.com/"]').count(),0);
     assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
     await page.goto(origin+prefix+c.routes.references[lang],{waitUntil:'load'});
     assert.equal(await page.locator('[data-archive-search],input[type=search]').count(),0);assert.equal(await page.locator('[data-reference-year-select]').count(),1);
     const lastCard=page.locator('#public-reference-catalog article.hs-partner-card').last();const anchor='#'+await lastCard.getAttribute('id');
     await page.goto(origin+prefix+c.routes.references[lang]+anchor,{waitUntil:'domcontentloaded'});
     await page.locator(anchor).waitFor({state:'visible'});assert.equal(new URL(page.url()).hash,anchor);
     await page.goto(origin+prefix+c.routes.references[lang],{waitUntil:'load'});
     const year=page.locator('.hs-reference-year').first();
     assert.equal(await year.getAttribute('open')!==null,true);
     const secondYear=page.locator('.hs-reference-year').nth(1);
     await secondYear.locator(':scope > summary').click();
     assert.equal(await year.getAttribute('open'),null);
     await year.locator(':scope > summary').click();
     const card=year.locator('.hs-partner-card').first();
     assert.equal(await card.isVisible(),true);
     assert.equal(await card.getAttribute('id'),'reference-kovacs-balazs-linkedin-20261231');
     assert.equal(await card.locator('img').count(),1);
     assert.match(await card.innerText(),/Foto © Bánhalmi Norbert/);
     await card.locator('.hs-evidence-links > summary').first().click();
     assert.equal(await card.locator('.hs-source-links a').first().isVisible(),true);
     assert.equal(await page.locator('#public-reference-catalog article.hs-partner-card').count(),316);
     const illustrated=await page.locator('#partner-references img[src*="focus-reference-archive/"]').count();
     const sourceOnly=await page.locator('#partner-references [data-reference-image-withheld]').count();
     const archived=JSON.parse(gunzipSync(await fs.readFile(`content/full-reference-${lang}.json.gz`)).toString());
     const raw=archived.wiki+archived.years.map(y=>y.html).join('');
     const originalPaths=[...raw.matchAll(/<img\b[^>]*\bsrc="(\/assets\/focus-reference-archive\/[^"]+)"/g)].map(x=>x[1]);
     assert.equal(originalPaths.length,336);
     const expectedOwners=originalPaths.filter(x=>refOwners.has(x)).length;
     const expectedCaptures=originalPaths.filter(x=>refSourceCaptures.has(x)).length;
     assert.equal(illustrated,originalPaths.filter(x=>refSourceArchives.has(x)).length);assert.equal(sourceOnly,0);assert.equal(await page.locator('#partner-references img[data-same-project-original]').count(),2);
     assert.equal(await page.locator('#partner-references img[data-reference-source-capture]').count(),expectedCaptures);
     assert.equal(await page.locator('#partner-references img[data-owner-reference-photo]').count(),expectedOwners);
     for(const id of ['reference-entry-4eab2048814de4c0757b','reference-entry-00e97cb1ea8312999b35','reference-entry-f858aac2ecfc92645bc8']){
       const partnerCard=page.locator('#'+id);assert.equal(await partnerCard.count(),1);
       assert.equal(await partnerCard.getAttribute('data-team-origin'),'viko');
       assert.equal(await partnerCard.locator('img[src*="/focus-reference-archive/"]').count(),1);
       assert.equal(await partnerCard.locator('a[href*="banhalmiphotography.com"]').count(),1);
     }
     const fallbackPics=page.locator('#partner-references img[data-reference-illustration]');
     assert.equal(await fallbackPics.count(),10);
     assert.equal(illustrated+sourceOnly+2+expectedCaptures+expectedOwners+10,336);
     for(const r of refIllustrations.values()){
       const img=page.locator('#'+r.referenceId+' img[data-reference-illustration]');
       assert.equal(await img.count(),1);
       assert.equal(await img.getAttribute('alt'),r.alt[lang]);
       assert.equal(await img.getAttribute('width'),'960');
       assert.equal(await img.getAttribute('height'),'640');
       assert.equal(await page.locator('#'+r.referenceId+' .hs-reference-illustration-note').textContent(),r.label[lang]);
     }
     const actualOwners=await page.locator('#partner-references img[data-owner-reference-photo]').evaluateAll(imgs=>imgs.map(i=>new URL(i.getAttribute('src'),location.href).pathname));
     assert.deepEqual(actualOwners.sort(),originalPaths.filter(x=>refOwners.has(x)).map(x=>prefix+refOwners.get(x)).sort());
     assert.ok(await page.locator('#partner-references .reference-card-media img').evaluateAll(imgs=>imgs.length>0&&imgs.every(img=>getComputedStyle(img).borderRadius==='10px')));
     assert.ok(await page.locator('#public-reference-catalog article.hs-partner-card').evaluateAll(cards=>cards.every(card=>card.querySelector(':scope > [data-reference-slot=media] img, :scope > [data-reference-slot=media] [data-reference-image-withheld]'))));
     assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
   }
   await page.setViewportSize({width:390,height:844});
   await page.goto(origin+prefix+c.routes.contact[lang]+'?service=streaming');
   const form=page.locator('[data-hs-contact]');
   assert.equal(await form.locator('[name=service]').inputValue(),'streaming');
   for(const service of ['portrait','brand','event','production','podcast','streaming']){await page.goto(origin+prefix+c.routes.contact[lang]+'?service='+service);assert.equal(await form.locator('[name=service]').inputValue(),service);}
   await page.goto(origin+prefix+c.routes.production[lang]);
   assert.equal(await page.locator('main a[href="#request"],main a[href^="mailto:"],main a[href^="tel:"]').count(),0);
   await page.goto(origin+prefix+c.routes.contact[lang]+'?service=production',{waitUntil:'domcontentloaded'});
   assert.equal(await form.locator('[name=service]').inputValue(),'production');
   assert.equal(await form.locator('[type=submit]').isDisabled(),true);
   await form.locator('[name=name]').fill('QA only');
   await form.locator('[name=email]').fill('qa@example.com');
   await form.locator('[name=message]').fill('Review only, no sending.');
   await form.evaluate(f=>f.dispatchEvent(new SubmitEvent('submit',{bubbles:true,cancelable:true})));
   assert.equal(await form.locator('[name=name]').inputValue(),'QA only');
 }
 await fs.mkdir('audit/focus-screenshots',{recursive:true});
 for(const width of [320,768,1024,1440,1920]){
   await page.setViewportSize({width,height:900});
   await page.goto(origin+prefix+c.routes.production.hu,{waitUntil:'load'});
   await page.locator('[data-hs-menu-open]').click();
   if(width<=850){const active=page.locator('#hs-menu [aria-current=page]');await active.locator('xpath=ancestor::section[@data-menu-group]').locator('[data-hs-menu-disclosure]').click();assert.equal(await page.locator('#hs-menu [data-menu-destination]:visible').count(),3);}else assert.equal(await page.locator('#hs-menu [data-menu-destination]:visible').count(),12);
   assert.ok(await page.locator('#hs-menu [aria-current=page]').evaluate(n=>parseFloat(getComputedStyle(n).paddingRight)>=50&&parseFloat(getComputedStyle(n,'::after').right)>=18&&n.scrollWidth<=n.clientWidth+1),`Active nav arrow lane: ${width}`);
   await page.screenshot({path:`audit/focus-screenshots/menu-active-${width}.png`});
   await page.keyboard.press('Escape');
   await page.screenshot({path:`audit/focus-screenshots/production-hero-${width}.png`});
 }
 for(const width of [390,1440]){await page.setViewportSize({width,height:900});for(const key of ['home','references',...c.serviceGroups]){await page.goto(origin+prefix+c.routes[key].hu,{waitUntil:'load'});await page.screenshot({path:`audit/focus-screenshots/${key}-${width}.png`,fullPage:true});}}
 assert.deepEqual(posts,[]);assert.deepEqual(external,[]);assert.deepEqual(errors,[]);
 assert.equal((await context.cookies()).length,0);
 assert.deepEqual(await page.evaluate(()=>[localStorage.length,sessionStorage.length]),[0,0]);
 assert.deepEqual(failures,[]);
 console.log('HIPStudio focus browser PASS',rendered,'renders; six widths; menu, route-equivalent languages, no sends/storage/third-party before activation, axe AA mobile+desktop.');
}finally{await context.close();await browser.close();}

