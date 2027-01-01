import assert from 'node:assert/strict';
import {chromium} from 'playwright';
import {AxeBuilder} from '@axe-core/playwright';
import {readFile} from 'node:fs/promises';
const cfg=JSON.parse(await readFile('content/photography-focus.json','utf8'));
const art=JSON.parse(await readFile('content/focus-art-handoff.json','utf8'));
const contactPartners=JSON.parse(await readFile('content/focus-contact-partners.json','utf8')).records;
const browser=await chromium.launch(process.env.CHROMIUM_EXECUTABLE?{executablePath:process.env.CHROMIUM_EXECUTABLE}:{});
const origin='http://127.0.0.1:8765';
const failures=[];let renders=0;
try{
  const context=await browser.newContext({viewport:{width:1440,height:900}});
  const page=await context.newPage();
  const externalRequests=[];const approvedArtNavigations=[];const approvedVideoNavigations=[];const approvedChannelNavigations=[];let allowVideoActivation=false;let allowChannelActivation=false;const approvedGoogleNavigations=[];const googleCfg=JSON.parse(await readFile('content/focus-contact-google-link.json','utf8'));
  let failGoogleEmbed=false;
  const contactTarget=(lang,key)=>{const service=key==='stream'?'streaming':key==='private'?'portrait':key;const valid=['portrait','brand','event','production','podcast','streaming'].includes(service);return cfg.routes.contact[lang]+(valid?'?service='+service+'&goal=goal-'+(service==='streaming'?'stream':service):'')+'#request';};
  const filmChannel='https://www.youtube.com/@wearehipstudio';
  const filmVideos=JSON.parse(await readFile('content/focus-service-videos.json','utf8')).records;
  const archiveMedia=JSON.parse(await readFile('content/focus-archive-media.json','utf8'));
  const mapURL=JSON.parse(await readFile('content/focus-home-journey.json','utf8')).trust.reviewSnapshot.sourceUrl;let allowMapActivation=false;const approvedMapNavigations=[];
  const approvedPlayerPaths=new Set([...filmVideos,...archiveMedia.videos].map(record=>'/embed/'+record.id));
  assert.equal(approvedPlayerPaths.size,15);
  await context.route('**/*',route=>{
    const u=new URL(route.request().url());
    if(u.origin!==origin){
      if(route.request().isNavigationRequest()&&u.origin+u.pathname===googleCfg.endpoint){
        const parent=route.request().frame().parentFrame(),top=parent&&new URL(parent.url()),lang=u.searchParams.get('lang');
        if(!top||top.origin!==origin||top.pathname!==cfg.routes.contact[lang]||!/^[a-f0-9]{32}$/.test(u.searchParams.get('embed')||'')||[...u.searchParams.keys()].some(k=>!['lang','service','goal','embed'].includes(k))){externalRequests.push(u.href);return route.abort();}
        approvedGoogleNavigations.push({url:u.href,referrer:route.request().headers().referer});const channel=u.searchParams.get('embed');if(failGoogleEmbed)return route.fulfill({contentType:'text/html',body:'<!doctype html><title>Local unavailable form fixture</title>'});
        const fixture=`<!doctype html><title>Local mock embedded Google contact</title><main hidden inert><label>Mock name<input name="name"></label></main><script>const channel=${JSON.stringify(channel)};const origin=${JSON.stringify(origin)};let active=false;addEventListener('message',e=>{if(active||e.source!==top||e.origin!==origin||e.data?.hipstudioEmbed!=='accept'||e.data.channel!==channel)return;active=true;document.querySelector('main').hidden=false;document.querySelector('main').inert=false;top.postMessage({hipstudioEmbed:'height',channel,height:640},origin)});top.postMessage({hipstudioEmbed:'hello',channel:'wrong'},origin);top.postMessage({hipstudioEmbed:'hello',channel},origin);</script>`;return route.fulfill({contentType:'text/html',body:fixture});}


      if(allowVideoActivation&&route.request().isNavigationRequest()&&u.origin==='https://www.youtube-nocookie.com'&&approvedPlayerPaths.has(u.pathname)&&u.search==='?rel=0'){approvedVideoNavigations.push(u.href);return route.fulfill({contentType:'text/html',body:'<!doctype html><title>Local mock of explicitly activated video player</title>'});}
      if(allowMapActivation&&route.request().isNavigationRequest()&&u.href===new URL(mapURL).href){approvedMapNavigations.push(u.href);return route.fulfill({contentType:'text/html',body:'<!doctype html><title>Verified HIPStudio Google Maps target fixture</title>'});}
      if(allowChannelActivation&&route.request().isNavigationRequest()&&u.href===filmChannel){approvedChannelNavigations.push(u.href);return route.fulfill({contentType:'text/html',body:'<!doctype html><title>Official channel target fixture</title><h1>HIPStudio</h1>'});}
      if(route.request().isNavigationRequest()&&Object.values(art.targets).includes(u.href)){approvedArtNavigations.push(u.href);return route.fulfill({contentType:'text/html',body:'<!doctype html><title>Verified target fixture</title><h1>BANHALMI ART</h1>'});}
      externalRequests.push(u.href);return route.abort();}
    return route.continue();
  });
  // The actual root remains a single crawlable, immediate HU alias for every browser locale.
  const rootResponse=await context.request.get(origin+'/');assert.equal(rootResponse.status(),200);
  const rootHTML=await rootResponse.text();assert.ok(!rootHTML.includes('Az oldal új címe')&&!rootHTML.includes('<script')&&rootHTML.includes('content="0;url=/hu/"')&&rootHTML.includes('href="/hu/" aria-label="HIPStudio – kezdőlap"'));
  for(const lang of ['hu-HU,hu;q=0.9','de-AT,de;q=0.9','en-US,en;q=0.9']){
    await page.setExtraHTTPHeaders({'Accept-Language':lang});
    await page.goto(origin+'/',{waitUntil:'domcontentloaded'});await page.waitForURL(origin+cfg.routes.home.hu);
    assert.equal(new URL(page.url()).pathname,cfg.routes.home.hu);
  }
  await page.setExtraHTTPHeaders({});
  const noJs=await browser.newContext({javaScriptEnabled:false,viewport:{width:390,height:844}});
  await noJs.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const noJsPage=await noJs.newPage();await noJsPage.goto(origin+'/',{waitUntil:'domcontentloaded'});await noJsPage.waitForURL(origin+cfg.routes.home.hu);await noJs.close();
  async function checkWordmark(root){
    if(await root.locator('.hs-wordmark').count()===0){
      assert.equal(await root.locator('.hs-menu-brandline').count(),1);
      return;
    }
    assert.deepEqual(await root.locator('.hs-wordmark').evaluate(mark=>{
      const hip=mark.querySelector('.hs-wordmark-hip');
      const studio=hip.nextElementSibling;
      const normalize=color=>{const sample=document.createElement('span');sample.style.color=color;mark.appendChild(sample);const rgb=getComputedStyle(sample).color;sample.remove();return rgb;};
      const style=getComputedStyle(hip),header=!!mark.closest('.hs-header');
      const gradient=header?style.backgroundImage==='linear-gradient(110deg, rgb(184, 155, 99) 0%, rgb(232, 214, 165) 50%, rgb(195, 168, 114) 100%)'&&style.backgroundClip==='text'&&style.webkitTextFillColor==='rgba(0, 0, 0, 0)':style.backgroundImage==='none';
      const luminance=rgb=>rgb.map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;}).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
      const contrast=header?[[184,155,99],[232,214,165],[195,168,114],[198,171,119]].every(c=>(luminance(c)+.05)/(luminance([25,26,29])+.05)>=4.5):true;
      return {text:mark.textContent,hip:hip.textContent,studio:studio.textContent,gold:style.color===normalize('var(--hs-gold-wordmark)'),ink:getComputedStyle(studio).color===normalize(mark.closest('.hs-header,.hs-menu-top')?'#fff':'var(--hs-ink)'),gradient,contrast};
    }),{text:'HIPStudio',hip:'HIP',studio:'Studio',gold:true,ink:true,gradient:true,contrast:true});
  }
  const targets=['home','about','portrait','brand','event','production','podcast','stream','references','contact','trust','private','partners','legal','privacy'];
  for(const lang of ['hu','en','de']){
    const routeIndex=JSON.parse(await readFile(`dist-focus-static-publication/routes-${lang}.json`,'utf8'));const paths=Object.fromEntries(routeIndex.routes.map(r=>[r.key,new URL(r.canonical).pathname]));
    for(const width of [320,390,768,1024,1440,1920,2560,3840]){
      await page.setViewportSize({width,height:width===1024?712:900});
      // Full page geometry across language/device classes. Large desktop checks
      // include the new long-form about and direct-contact layout on each language.
      for(const key of ([320,390,768,1440].includes(width)?targets:['home','about','contact',...cfg.serviceGroups])){
        const path=paths[key];
        const response=await page.goto(origin+path,{waitUntil:'domcontentloaded'});
        const data=await page.evaluate(()=>({h1:document.querySelectorAll('h1').length,overflow:document.documentElement.scrollWidth>innerWidth+1,overflowNodes:document.documentElement.scrollWidth>innerWidth+1?[...document.querySelectorAll('main *, header *, footer *')].filter(n=>{const r=n.getBoundingClientRect();return r.width>0&&r.right>innerWidth+1}).slice(0,20).map(n=>({tag:n.tagName,className:typeof n.className==='string'?n.className:'',right:Math.round(n.getBoundingClientRect().right)})):[],robots:document.querySelector('meta[name=robots]')?.content,mode:document.body.dataset.hsMode,forms:document.forms.length,review:document.querySelectorAll('.hs-review').length,story:document.querySelectorAll('[data-story-chapter]').length,analytics:document.querySelectorAll('[data-hs-analytics-consent],[data-hs-analytics-open],script[src*=hipstudio-analytics]').length}));
        if(response?.status()!==200||data.h1!==1||data.overflow||data.robots!=='index,follow,max-image-preview:large'||data.mode!=='static-publication'||data.forms||data.review||data.analytics!==3||(key==='about'&&data.story!==12))failures.push({path,width,data,status:response?.status()});
        await checkWordmark(page.locator('.hs-header'));assert.equal(await page.locator('.hs-header .hs-header-wordmark').getAttribute('href'),cfg.routes.home[lang]);assert.equal(await page.locator('.hs-header .hs-header-details').count(),0);assert.equal(await page.locator('.hs-header .hs-brand-category').count(),0);
        const heritage=await page.locator('.hs-header .hs-header-est').evaluate(n=>{const r=n.getBoundingClientRect(),brand=n.closest('.hs-header-wordmark'),logo=brand.querySelector('.hs-wordmark').getBoundingClientRect(),actions=brand.parentElement.querySelector('.hs-head-actions').getBoundingClientRect(),s=getComputedStyle(n);return {text:n.textContent,title:n.title,small:parseFloat(s.fontSize)<parseFloat(getComputedStyle(brand).fontSize),gold:s.color==='rgb(198, 171, 119)',fit:r.width>0&&r.left>=logo.right+3&&r.right<=actions.left-1&&r.right<=innerWidth&&Math.abs((r.top+r.bottom-logo.top-logo.bottom)/2)<2};});assert.equal(heritage.text,'est. 2006');assert.equal(heritage.title,({hu:'A civil HIPStudio márka 2006-ban indult.',en:'The civilian HIPStudio brand launched in 2006.',de:'Die zivile Marke HIPStudio startete 2006.'})[lang]);assert.ok(heritage.small&&heritage.gold&&heritage.fit,JSON.stringify({path,width,heritage}));
        const inverse=await page.locator('.hs-header').evaluate(n=>{const wrap=n.querySelector('.hs-wrap'),studio=n.querySelector('.hs-wordmark-studio'),language=n.querySelector('.hs-langs a'),button=n.querySelector('.hs-menu-open');if(!wrap||!studio||!language||!button)return {missing:{wrap:!wrap,studio:!studio,language:!language,button:!button}};return {outer:getComputedStyle(n).backgroundColor,gradient:getComputedStyle(n).backgroundImage.startsWith('linear-gradient(118deg,'),inner:getComputedStyle(wrap).backgroundColor,copy:getComputedStyle(studio).color,language:getComputedStyle(language).color,button:getComputedStyle(button).backgroundColor,buttonText:getComputedStyle(button).color}});assert.deepEqual(inverse,{outer:'rgb(17, 19, 21)',gradient:true,inner:'rgba(0, 0, 0, 0)',copy:'rgb(255, 255, 255)',language:'rgb(255, 255, 255)',button:'rgb(17, 19, 21)',buttonText:'rgb(255, 255, 255)'},`Header inverse contract: ${path} @ ${width} ${JSON.stringify(inverse)}`);
        const headerType=await page.locator('.hs-header').evaluate(n=>({details:n.querySelector('.hs-header-details'),category:n.querySelector('.hs-brand-category'),logo:parseFloat(getComputedStyle(n.querySelector('.hs-header-wordmark')).fontSize)}));assert.equal(headerType.details,null);assert.equal(headerType.category,null);
        const typography=await page.evaluate(()=>{const b=getComputedStyle(document.body),h=getComputedStyle(document.querySelector('main h1')),logo=getComputedStyle(document.querySelector('.hs-header .hs-wordmark')),root=getComputedStyle(document.documentElement);return {body:b.fontFamily,heading:h.fontFamily,logo:logo.fontFamily,weight:Number(h.fontWeight),bodySize:parseFloat(b.fontSize),bodyLine:parseFloat(b.lineHeight),accent:root.getPropertyValue('--hs-accent').trim(),sectionCount:document.querySelectorAll('main>section').length};});assert.ok(typography.body.includes('-apple-system')&&typography.body.includes('system-ui')&&typography.heading.includes('-apple-system')&&typography.logo.includes('-apple-system')&&typography.weight===500&&typography.bodySize>=15.9&&typography.bodySize<=17&&typography.bodyLine/typography.bodySize>=1.69&&typography.accent==='#a28652'&&typography.sectionCount>=1,JSON.stringify({path,width,typography}));
        const headingAudit=await page.evaluate(()=>[...document.querySelectorAll('main h1,main h2')].filter(n=>n.getBoundingClientRect().height>0&&n.checkVisibility({checkVisibilityCSS:true,contentVisibilityAuto:true})).map(n=>{const style=getComputedStyle(n),r=n.getBoundingClientRect(),size=parseFloat(style.fontSize),line=parseFloat(style.lineHeight),range=document.createRange();range.selectNodeContents(n);const words=[...range.getClientRects()].filter(x=>x.width>0);return {tag:n.tagName,text:n.textContent.slice(0,100),size,line,contained:r.left>=0&&r.right<=innerWidth+1&&words.every(w=>w.left>=r.left-2&&w.right<=r.right+2)};}));assert.ok(headingAudit.length>0&&headingAudit.every(h=>h.contained&&h.size<=(h.tag==='H1'?59:45)&&h.line>=h.size*1.04),JSON.stringify({path,width,headingAudit:headingAudit.filter(h=>!h.contained||h.size>(h.tag==='H1'?59:45)||h.line<h.size*1.04)}));
        if(key==='home'){const retention=await page.locator('.hs-goal-retention').evaluate(n=>({gradient:getComputedStyle(n).backgroundImage.startsWith('linear-gradient(118deg,'),heading:getComputedStyle(n.querySelector('h2')).color,body:getComputedStyle(n.querySelector('p')).color,fine:getComputedStyle(n.querySelector('.hs-goal-fineprint')).color}));assert.deepEqual(retention,{gradient:true,heading:'rgb(245, 245, 247)',body:'rgb(236, 236, 240)',fine:'rgb(195, 196, 201)'},JSON.stringify({path,width,retention}));}
        if(width<=850){assert.equal(await page.locator('.hs-header .hs-header-details').count(),0);assert.equal(await page.locator('.hs-header .hs-brand-category').count(),0);}
        else{assert.ok(await page.locator('.hs-header .hs-header-wordmark').evaluate(n=>{const r=n.getBoundingClientRect(),a=n.parentElement.querySelector('.hs-head-actions').getBoundingClientRect();return r.right<=a.left+1&&r.left>=0&&r.right<=innerWidth+1;}));}
        if(key==='home')assert.equal(await page.locator('main .hs-goal-category').innerText(),cfg.brandCategory[lang]);
        const backdrop=await page.locator(key==='home'?'main [data-home-line-art=hero]':'main [data-hero-backdrop]').evaluate(n=>{
          const box=n.getBoundingClientRect(),hero=n.closest('.hs-hero').getBoundingClientRect(),style=getComputedStyle(n),copy=n.closest('.hs-hero').querySelector('.hs-goal-hero-copy,.hs-hero-copy').getBoundingClientRect();return {key:n.dataset.heroBackdrop||n.dataset.homeLineArt,full:[box.left-hero.left,box.top-hero.top,box.width-hero.width,box.height-hero.height],copy:[copy.left-hero.left,hero.right-copy.right,copy.top-hero.top,hero.bottom-copy.bottom],pointer:style.pointerEvents,position:style.position,opacity:Number(style.opacity),mask:style.maskImage||style.webkitMaskImage};});
        assert.equal(backdrop.key,key==='home'?'hero':key);assert.equal(backdrop.position,'absolute');assert.equal(backdrop.pointer,'none');assert.ok(backdrop.opacity>0&&backdrop.opacity<=.43);assert.match(backdrop.mask,/linear-gradient/);assert.ok(backdrop.full.every(x=>Math.abs(x)<2)&&backdrop.copy.every(x=>x>=-1),JSON.stringify({path,width,backdrop}));
        if(key!=='home'){const art=page.locator('main [data-hero-backdrop]');assert.equal(await art.locator('g').first().getAttribute('stroke-width'),'2.35');assert.equal(await art.locator('rect').count(),0,'No enclosing background frames');}
        if(key==='home'){assert.equal(await page.locator('main [data-home-line-art=hero] img').getAttribute('src'),'/assets/focus-home-illustrations/hero.svg');}
        if(key==='home'){const alignment=await page.locator('.hs-goal-hero-copy').evaluate(n=>{const r=n.getBoundingClientRect(),g=n.parentElement.getBoundingClientRect(),gs=getComputedStyle(n.parentElement),h=n.querySelector('h1').getBoundingClientRect(),p=n.querySelector('.hs-goal-lead').getBoundingClientRect(),a=n.querySelector('.hs-actions');return {right:Math.abs(r.right-(g.right-parseFloat(gs.paddingRight)))<2,heading:Math.abs(h.right-r.right)<2,lead:Math.abs(p.right-r.right)<2,style:getComputedStyle(n).textAlign,actions:getComputedStyle(a).justifyContent,contained:r.left>=g.left-1&&r.right<=g.right+1};});assert.deepEqual(alignment,{right:true,heading:true,lead:true,style:'right',actions:'flex-end',contained:true},JSON.stringify({path,width,alignment}));}
        // The annotated home and service actions share the same control family.
        const controls=await page.evaluate(()=>{
          const selected=[...document.querySelectorAll('main .hs-button,main a.hs-text-link[href^="/"],main a.hs-text-link[href^="#"],.hs-header .hs-menu-open,[data-hs-direct-contact] .hs-direct-trigger,main .hs-more-portfolio>summary')].filter(n=>n.getBoundingClientRect().height>0);
          return selected.map(n=>{const style=getComputedStyle(n),r=n.getBoundingClientRect();return {text:n.textContent.trim(),header:n.classList.contains('hs-menu-open'),graphic:style.backgroundImage.includes('radial-gradient'),radius:style.borderRadius,contained:r.left>=-1&&r.right<=innerWidth+1,height:r.height};});
        });
        assert.ok(controls.length>=2&&controls.every(n=>n.graphic&&n.radius===(n.header?'10px':'26px')&&n.contained&&n.height>=43.5),JSON.stringify({path,width,controls}));

        const textInsets=await page.evaluate(()=>[...document.querySelectorAll('main .hs-goal-link,main .hs-editorial-card>div,main .hs-partner-card,main .hs-story-chapter,main .hs-legal-item,main .hs-historical-logo,main .hs-service-decision>summary,main .hs-reference-year>summary,main .hs-contact-partner,main .hs-contact-manual,main .hs-team-timeline li')].filter(n=>n.getBoundingClientRect().height>0&&n.checkVisibility({checkVisibilityCSS:true,contentVisibilityAuto:true})).map(n=>{const s=getComputedStyle(n),r=n.getBoundingClientRect();return {className:n.className||n.tagName,left:parseFloat(s.paddingLeft),right:parseFloat(s.paddingRight),contained:r.left>=-1&&r.right<=innerWidth+1};}));
        assert.ok(textInsets.every(n=>n.left>=11.5&&n.right>=11.5&&n.contained),JSON.stringify({path,width,textInsets:textInsets.filter(n=>n.left<11.5||n.right<11.5||!n.contained)}));
        const footer=page.locator('.hs-footer');
        await checkWordmark(footer);
        assert.equal(await footer.locator('.hs-footer-main nav').count(),2);
        assert.equal(await footer.locator('.hs-footer-main nav').first().locator('a').count(),6);
        assert.equal(await footer.locator('.hs-footer-main nav').last().locator('a').count(),4);
        assert.equal(await footer.locator('.hs-footer-legal nav a').count(),3);
        assert.equal(await footer.locator('.hs-footer-contact a[href="mailto:info@hipstudio.hu"]').count(),0);
        assert.equal(await footer.locator('.hs-footer-contact a[href="tel:+36302215506"]').count(),1);
        const map=footer.locator('.hs-studio-map');assert.equal(await map.count(),1);assert.equal(await map.getAttribute('href'),mapURL);assert.equal(await map.getAttribute('target'),'_blank');assert.equal(await map.getAttribute('rel'),'noopener noreferrer');assert.ok(await map.isVisible());
        const mainMap=page.locator('main .hs-studio-map');assert.equal(await mainMap.count(),key==='contact'||key==='legal'?1:0);if(await mainMap.count())assert.equal(await mainMap.getAttribute('href'),mapURL);
        assert.equal(await footer.locator('.hs-footer-list[role=list]').count(),4);
        assert.equal(await footer.locator('.hs-footer-dot[aria-hidden=true]').count(),16);
        assert.equal(await page.locator('[data-hs-direct-contact]').count(),key==='contact'?0:1);
        if(key!=='contact')assert.equal(await page.locator('.hs-direct-form-link').getAttribute('href'),contactTarget(lang,key));
        if(key!=='privacy')assert.equal(await page.locator('main a[href^="mailto:"]:visible').count(),0);
        assert.equal(await page.locator('main .hs-button[href^="'+cfg.routes.contact[lang]+'"],main .hs-text-link[href^="'+cfg.routes.contact[lang]+'"],main a[href="#request"]').count(),key==='home'?1:0);
        if(key==='home'){const quote=page.locator('#decision a.hs-button');assert.equal(await quote.count(),1);assert.equal(await quote.getAttribute('href'),cfg.routes.contact[lang]+'#request');assert.equal(await quote.getAttribute('target'),null);assert.ok(await quote.isVisible());assert.equal(await page.locator('#decision .hs-studio-map').count(),0);assert.ok(!(await page.locator('#decision').innerText()).includes(cfg.operator.studio));}
        assert.equal((await footer.innerText()).match(/2006/g)?.length,1);
        if(key==='home'){
          assert.equal(await page.locator('.hs-goal-year').count(),0);
          const review=page.locator('[data-google-review-snapshot]');assert.equal(await review.count(),1);
          assert.match(await review.innerText(),/241/);assert.match(await review.innerText(),/2026/);
          assert.match(await review.locator('a').getAttribute('href'),/query_place_id=ChIJe5JNQ63dQUcRPIyjTm4OTPs$/);
          assert.equal(await review.locator('iframe,script').count(),0);
          assert.ok(await review.evaluate(n=>{const r=n.getBoundingClientRect();return r.width>0&&r.left>=0&&r.right<=innerWidth+1;}));
          const proofArt=await page.locator('.hs-goal-reference-art').evaluate(n=>{const r=n.getBoundingClientRect(),a=n.querySelector('.hs-pop-art').getBoundingClientRect();return {w:r.width,h:r.height,artW:a.width,artH:a.height,contained:a.right<=r.right+1&&a.left>=r.left-1};});
          assert.ok(proofArt.artW>0&&proofArt.artH>0&&proofArt.contained&&(width>600||(Math.abs(proofArt.artW-proofArt.w)<2&&Math.abs(proofArt.artW/proofArt.artH-1.25)<.02)),JSON.stringify({path,width,proofArt}));
        }
        const shell=await page.evaluate(()=>{
          const head=document.querySelector('.hs-header .hs-wrap'), f=document.querySelector('.hs-footer');
          const links=[...f.querySelectorAll('a')], rect=head.getBoundingClientRect();
          const header=head.closest('.hs-header'),brand=head.querySelector('.hs-header-details'),logo=head.querySelector('.hs-header-wordmark'),actions=head.querySelector('.hs-head-actions'),controls=[...head.querySelectorAll('.hs-langs a,.hs-menu-open')],r=header.getBoundingClientRect(),b=brand?brand.getBoundingClientRect():{width:0,height:0,left:r.left,right:r.left,top:r.top,bottom:r.top,toJSON(){return {width:this.width,height:this.height,left:this.left,right:this.right,top:this.top,bottom:this.bottom}}},a=actions.getBoundingClientRect(),mark=logo.getBoundingClientRect();const labels=brand?[...brand.querySelectorAll('small')].map(n=>n.getBoundingClientRect()):[];const headerGeometry={height:r.height,wordmark:mark.toJSON(),metadata:b.toJSON(),actions:a.toJSON(),wrap:rect.toJSON(),labels:labels.map(x=>x.toJSON()),controls:controls.map(n=>({label:n.textContent,rect:n.getBoundingClientRect().toJSON()}))};return {headerGeometry,header:rect.left>=0&&rect.right<=innerWidth+1&&getComputedStyle(head).borderWidth==='0px'&&getComputedStyle(head).borderRadius==='0px'&&getComputedStyle(header).borderBottomWidth==='1px',headerFit:r.height<=(innerWidth<=850?65:85)&&a.right<=rect.right+1&&mark.width>=43.5&&mark.height>=43.5&&mark.left>=rect.left&&mark.right<=rect.right+1&&(innerWidth<=850?((!brand||getComputedStyle(brand).display==='none')&&b.width===0&&b.height===0&&mark.right<=a.left+1&&Math.abs((mark.top+mark.bottom-a.top-a.bottom)/2)<2):(!brand||(getComputedStyle(brand).display!=='none'&&b.left>=rect.left&&(mark.right<=a.left+1||mark.bottom<=a.top+1)&&labels.every(x=>x.left>=b.left-1&&x.right<=b.right+1))))&&controls.every(n=>{const x=n.getBoundingClientRect();return x.width>=43.5&&x.height>=43.5&&x.left>=0&&x.right<=innerWidth+1}),footer:getComputedStyle(f).backgroundColor,targets:links.every(a=>a.getBoundingClientRect().height>=43.5),contained:links.every(a=>{const r=a.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth+1;})};
        });
        const {headerGeometry,...shellChecks}=shell;assert.deepEqual(shellChecks,{header:true,headerFit:true,footer:'rgb(255, 255, 255)',targets:true,contained:true},JSON.stringify({path,width,shell,headerGeometry}));
        if(key==='contact'){const years=page.locator('main [data-team-since]');assert.deepEqual(await years.evaluateAll(ns=>ns.map(n=>Number(n.dataset.teamSince))),[2008,2017,2018,2002,2006,2020]);assert.ok(await years.evaluateAll(ns=>ns.every(n=>{const r=n.getBoundingClientRect(),p=n.parentElement.getBoundingClientRect();return r.width>0&&r.height>0&&r.left>=p.left&&r.right<=p.right+1&&r.left>=0&&r.right<=innerWidth+1;})));const roster=page.locator('[data-contact-partner]');assert.deepEqual(await roster.evaluateAll(ns=>ns.map(n=>n.dataset.contactPartner)),contactPartners.map(r=>r.id));assert.equal(await roster.locator('img').count(),contactPartners.filter(r=>r.image).length);assert.ok(await roster.evaluateAll(ns=>ns.every(n=>{const r=n.getBoundingClientRect(),copy=n.querySelector('.hs-contact-partner-copy').getBoundingClientRect(),img=n.querySelector('img');return r.left>=0&&r.right<=innerWidth+1&&copy.left-r.left>=11&&r.right-copy.right>=11&&(!img||getComputedStyle(img).borderRadius==='50%'&&Math.abs(img.getBoundingClientRect().width-img.getBoundingClientRect().height)<2&&getComputedStyle(img).objectFit==='cover'&&getComputedStyle(img).filter==='grayscale(1)'&&Math.abs((img.getBoundingClientRect().left+img.getBoundingClientRect().right)/2-(r.left+r.right)/2)<2&&img.getBoundingClientRect().bottom<=copy.top+1)})));if(width>850){const balance=await roster.evaluateAll(ns=>{const r=ns.map(n=>n.getBoundingClientRect());const g=ns[0].parentElement.getBoundingClientRect();return {center:Math.abs((r[3].left+r[4].right)/2-(g.left+g.right)/2)<2,rows:[Math.abs(r[0].height-r[1].height)<2&&Math.abs(r[1].height-r[2].height)<2,Math.abs(r[3].height-r[4].height)<2]}});assert.ok(balance.center&&balance.rows.every(Boolean),JSON.stringify({path,width,balance}));}const portrait=await page.locator('.hs-contact-person img').evaluate(n=>{const r=n.getBoundingClientRect(),t=n.nextElementSibling.getBoundingClientRect(),p=n.parentElement.getBoundingClientRect();return {w:r.width,h:r.height,source:n.getAttribute('src'),contained:r.left>=p.left-1&&r.right<=p.right+1,nonoverlap:r.right<=t.left+1||r.bottom<=t.top+1,center:Math.abs((r.left+r.right)/2-(p.left+p.right)/2)<2,monochrome:getComputedStyle(n).filter==='grayscale(1)',radius:getComputedStyle(n).borderRadius};});assert.ok(portrait.source.endsWith('/nemeth-timea.webp')&&portrait.w>=168&&Math.abs(portrait.h-portrait.w)<2&&portrait.contained&&portrait.nonoverlap&&portrait.center&&portrait.monochrome&&portrait.radius==='50%',JSON.stringify({path,width,portrait}));const diameters=await roster.locator('img').evaluateAll(ns=>ns.map(n=>n.getBoundingClientRect().width));assert.ok(diameters.every(d=>Math.abs(d-portrait.w)<2),JSON.stringify({path,width,portrait:portrait.w,diameters}));}

        if(key==='about'){const chronology=page.locator('[data-team-year]');assert.deepEqual(await chronology.evaluateAll(ns=>ns.map(n=>Number(n.dataset.teamYear))),[2002,2006,2007,2008,2012,2017,2018,2020]);assert.ok(await chronology.evaluateAll(ns=>ns.every(n=>{const r=n.getBoundingClientRect(),y=n.querySelector('time').getBoundingClientRect(),t=n.querySelector('div').getBoundingClientRect();return r.left>=0&&r.right<=innerWidth+1&&y.right<=t.left+1&&t.right<=r.right-11;})));}
        if(key==='about'&&(width===390||width===1440)){
          const axe=await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa','wcag22aa']).analyze();
          if(axe.violations.length)failures.push({path,width,violations:axe.violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)}))});
        }
        if(cfg.serviceGroups.includes(key)){
          const photoFrame=page.locator('.hs-hero-layout figure.hs-hero-visual').first();
          assert.equal(await photoFrame.evaluate(n=>getComputedStyle(n).borderTopWidth),'0px',`Frameless hero: ${path} @ ${width}`);
          if(key==='event'||key==='production'){
            const cards=page.locator('[data-hs-video]');assert.equal(await cards.count(),key==='event'?4:9);
            assert.equal(await page.locator('[data-hs-video] iframe').count(),0);
            const meta=await page.locator('.hs-video-meta').allTextContents();
            assert.equal(meta.length,key==='event'?4:9);
            assert.ok(meta.every(m=>!(/\b\d{4}-\d{2}-\d{2}\b/.test(m))));
          }
          const archiveRecord=archiveMedia.videos.find(r=>r.service===key);
          if(archiveRecord){
            const card=page.locator('[data-archive-video][data-hs-video="'+archiveRecord.id+'"]');
            assert.equal(await card.count(),1);assert.equal(await card.locator('iframe').count(),0);
            assert.equal(await card.locator('a[href="'+archiveRecord.watchUrl+'"]').count(),1);
            if(await card.isVisible()){
              const box=await card.locator('[data-hs-video-open]').boundingBox();
              assert.ok(box.width>0&&Math.abs(box.width/box.height-16/9)<.02&&box.x>=0&&box.x+box.width<=width+1,JSON.stringify({path,width,box}));
            }
            assert.equal(await card.locator('img').count(),archiveRecord.poster?1:0);
          }
          if(key==='portrait'){
            const audio=page.locator('[data-archive-audio] audio');
            assert.equal(await audio.count(),1);assert.equal(await audio.getAttribute('preload'),'none');assert.equal(await audio.getAttribute('autoplay'),null);
            assert.equal(await audio.getAttribute('src'),'/assets/focus-archive-media/'+archiveMedia.audio.file);
            const ar=await audio.boundingBox(),im=await photoFrame.boundingBox();
            assert.ok(ar.width>0&&ar.x>=0&&ar.x+ar.width<=width+1&&ar.y>=im.y+im.height,JSON.stringify({path,width,ar,im}));
          }
          if(key==='event'){
            const video=page.locator('[data-hs-video=gnuMDSWR_tg]');assert.equal(await video.count(),1);
            assert.equal(await video.locator('iframe').count(),0,'No iframe before explicit click');
            const poster=await video.locator('img').evaluate(n=>{const r=n.getBoundingClientRect();return {w:r.width,h:r.height};});
            assert.ok(poster.w>0&&Math.abs(poster.w-poster.h)<2,JSON.stringify({path,width,poster}));
          }

          const layout=await page.locator('[data-service-decision]').evaluateAll(folds=>{
            const order=folds.map(n=>[n.dataset.serviceDecision,n.open]);
            const expanded=[];
            for(const fold of folds){
              fold.open=true;
              expanded.push({type:fold.dataset.serviceDecision,overflow:document.documentElement.scrollWidth>innerWidth+1,visible:fold.querySelector('.hs-service-decision-body').getBoundingClientRect().height>0});
              fold.open=false;
            }
            return {order,expanded};
          });
          assert.deepEqual(layout.order,[['fit',false],['scope',false],['evidence',false],['process',false],['questions',false]]);
          assert.ok(layout.expanded.every(n=>n.visible&&!n.overflow),JSON.stringify({path,width,layout}));
          assert.deepEqual(await page.locator('main [data-service-stage]').evaluateAll(nodes=>nodes.map(n=>n.dataset.serviceStage)),['attention','understanding','trust','retention','action']);
          const contactHref=contactTarget(lang,key);
          assert.equal(await page.locator('main a[data-hs-google-contact],main a[href="#request"],main a[href^="mailto:"],main a[href^="tel:"]').count(),0);
          assert.equal(await page.locator('.hs-direct-form-link').getAttribute('href'),contactHref);
          assert.equal(await page.locator('.hs-direct-form-link').getAttribute('target'),null);
          const disallowed=await page.locator('main a[href]').evaluateAll((anchors,ref)=>anchors.filter(a=>!(a.getAttribute('href').startsWith('#')||a.pathname===ref||(a.target==='_blank'&&a.origin!==location.origin))).map(a=>a.getAttribute('href')),cfg.routes.references[lang]);
          assert.deepEqual(disallowed,[],`Unexpected service navigation: ${path} @ ${width}`);
          const referenceTarget=key==='production'?filmChannel:cfg.routes.references[lang];
          for(const selector of ['.hs-hero-copy','.hs-section-nav']){
            const link=page.locator(selector+' a[href="'+referenceTarget+'"]');assert.equal(await link.count(),1);
            if(key==='production'){assert.equal(await link.getAttribute('target'),'_blank');assert.deepEqual((await link.getAttribute('rel')).split(' ').sort(),['noopener','noreferrer']);assert.ok((await link.textContent()).includes('YouTube'));assert.equal(await page.locator(selector+' a[href="'+cfg.routes.references[lang]+'"]').count(),0);}
          }
          assert.equal(await page.locator('.hs-service-contact-info').count(),0);
          const hero=await page.locator('[data-service-stage=attention] figure.hs-hero-visual img').evaluate(i=>{const r=i.getBoundingClientRect();return {w:r.width,h:r.height,fit:getComputedStyle(i).objectFit}});
          assert.ok(Math.abs(hero.w-hero.h)<2&&hero.fit==='cover',JSON.stringify({path,width,hero}));
          const gaps=await page.evaluate(()=>{const a=document.querySelector('[data-service-decision=scope]'),b=document.querySelector('[data-service-decision=evidence]');return b.getBoundingClientRect().top-a.getBoundingClientRect().bottom;});
          assert.ok(gaps>=-1&&gaps<4,JSON.stringify({path,width,gaps}));
          const gallery=page.locator('.hs-gallery[data-portfolio-gallery]').first();
          if(await gallery.count())assert.equal(await gallery.evaluate(el=>Number(getComputedStyle(el).columnCount)),width>1100?3:width>700?2:1);
          if(width<=600){const artFit=await page.locator('.hs-service-approach').evaluate(n=>{const r=n.getBoundingClientRect(),a=n.querySelector('.hs-pop-art').getBoundingClientRect();return {width:r.width,artWidth:a.width,artHeight:a.height,contained:a.left>=r.left-1&&a.right<=r.right+1};});assert.ok(artFit.contained&&Math.abs(artFit.width-artFit.artWidth)<2&&Math.abs(artFit.artWidth/artFit.artHeight-1.25)<.02,JSON.stringify({path,width,artFit}));}
          const heroId=cfg.serviceHeroMedia[key].id;
          assert.equal(await page.locator('[data-portfolio-image="'+heroId+'"]').count(),0);
          assert.ok(await page.locator('#request h2').isVisible());
          assert.equal(await page.locator('#request a[href]').count(),0);

        }
        if(key==='about'&&width===390){
          const ref=page.locator('.hs-story-reference').first();
          assert.ok(await page.locator('.hs-story-reference').count()>=8);
          const href=await ref.getAttribute('href');
          assert.ok(href.startsWith(cfg.routes.references[lang]+'#'));
          await ref.click();
          await page.waitForURL('**'+href);
          assert.ok(await page.locator('[id="'+href.split('#')[1]+'"]').isVisible());
          await page.goto(origin+path,{waitUntil:'domcontentloaded'});
        }
        if(key==='contact'){
          const composer=page.locator('[data-hs-mailto]');
          assert.equal(await composer.count(),1);
          const panel=page.locator('[data-google-contact-embed-panel]');
          const manual=page.locator('[data-hs-manual-fallback]');
          if(await panel.count()){
            assert.equal(await panel.count(),1);
            assert.ok(await panel.isVisible());
            await page.waitForFunction(()=>document.querySelector('[data-google-contact-embed-panel] iframe')?.style.height==='640px');
            const frame=panel.locator('iframe');assert.equal(await frame.count(),1);
            const u=new URL(await frame.getAttribute('src'));assert.equal(u.origin+u.pathname,googleCfg.endpoint);assert.equal(u.searchParams.get('lang'),lang);
            assert.match(u.searchParams.get('embed'),/^[a-f0-9]{32}$/);
            assert.equal(await frame.getAttribute('referrerpolicy'),'no-referrer');
            assert.equal(await page.locator('[data-google-contact-embed-open],[data-google-contact-primary],a[href^="https://script.google.com/"]').count(),0);
            assert.equal(await manual.getAttribute('open'),null);assert.equal(await manual.isVisible(),false);assert.equal(await composer.isVisible(),false);
          }
          if(width===390){
            if(await panel.count()){
              failGoogleEmbed=true;await page.goto(origin+path,{waitUntil:'domcontentloaded'});
              await manual.waitFor({state:'visible',timeout:20000});failGoogleEmbed=false;
              assert.ok(await panel.locator('[data-google-contact-embed-status]').isVisible());
              assert.equal(await panel.locator('iframe').count(),0);
              await manual.locator('summary').click();assert.ok(await composer.isVisible());
            }
            await composer.locator('[name=service]').selectOption('portrait');
            await composer.locator('[name=goal]').selectOption('goal-portrait');
            assert.equal(await composer.locator('[name=service]').inputValue(),'portrait');
            assert.equal(await composer.locator('[name=goal]').inputValue(),'goal-portrait');
            await composer.locator('[name=name]').fill('Local QA');
            await composer.locator('[name=email]').fill('local-test@example.invalid');
            await composer.locator('[name=message]').fill('Local draft test only. No sending.');
            await composer.locator('[name=privacy_acknowledged]').check();
            await composer.locator('[data-hs-prepare-mail]').click();
            const mail=await composer.locator('[data-hs-mail-draft]').getAttribute('href');
            assert.deepEqual(mail.split('?')[0].replace('mailto:','').split(','),['info@hipstudio.hu','banhalmi.norbert@hipstudio.hu']);
            const params=new URLSearchParams(mail.split('?')[1]);
            assert.ok(params.get('subject')&&params.get('body').includes('Local draft test only. No sending.'));
            for(const field of ['service','goal'])assert.ok(params.get('body').includes(await composer.locator('[name='+field+'] option:checked').textContent()));
            const mailBody=decodeURIComponent(mail);
            assert.ok(mailBody.includes('Local draft test only. No sending.')&&mailBody.includes('local-test@example.invalid'));
          }
          assert.equal(await page.locator('a[href="mailto:info@hipstudio.hu"]:visible').count(),0);
          assert.ok(await page.locator('a[href="tel:+36302215506"]').count());
        }
        renders++;
      }
    }
  }
  // Inspect the actual open dialog at each language and device size.
  for(const lang of ['hu','en','de']){
    const routeIndex=JSON.parse(await readFile(`dist-focus-static-publication/routes-${lang}.json`,'utf8'));const paths=Object.fromEntries(routeIndex.routes.map(r=>[r.key,new URL(r.canonical).pathname]));
    for(const width of [320,390,768,1024,1440,1920,2560,3840]){
      await page.setViewportSize({width,height:width===1024?712:900});
      await page.goto(origin+cfg.routes.home[lang],{waitUntil:'domcontentloaded'});
      const dock=page.locator('[data-hs-direct-contact]');
      const direct=dock.locator('.hs-direct-trigger');
      assert.ok(await direct.isVisible());
      await direct.click();
      const panel=dock.locator('.hs-direct-panel');
      assert.ok(await panel.isVisible());
      assert.equal(await panel.locator('[href^="mailto:"]').count(),0);
      assert.equal(await panel.locator('[href="tel:+36302215506"]').count(),1);
      assert.equal(await panel.locator('a').count(),2);
      assert.equal(await panel.locator('.hs-direct-form-link').getAttribute('href'),contactTarget(lang,'home'));
      assert.ok(await panel.evaluate(n=>{const r=n.getBoundingClientRect();return r.left>=0&&r.top>=0&&r.right<=innerWidth+1&&r.bottom<=innerHeight+1&&n.scrollWidth<=n.clientWidth+1;}));
      if(width===390||width===1440){
        const axe=await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa','wcag22aa']).analyze();
        if(axe.violations.length)failures.push({contactDock:lang,width,violations:axe.violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)}))});
      }
      await page.keyboard.press('Escape');
      assert.equal(await direct.getAttribute('aria-expanded'),'false');
      assert.ok(await direct.evaluate(n=>document.activeElement===n));
      const toggle=page.locator('[data-hs-menu-open]');
      await toggle.click();
      const menu=page.locator('#hs-menu');
      assert.equal(await menu.evaluate(n=>n.open),true);
      await checkWordmark(menu);
      const menuHead=await menu.locator('.hs-menu-top').evaluate((n,lang)=>{const s=getComputedStyle(n),r=n.getBoundingClientRect(),dialog=n.closest('dialog').getBoundingClientRect(),close=n.querySelector('.hs-menu-close'),c=getComputedStyle(close),k=close.getBoundingClientRect();return {gradient:s.backgroundImage.includes('linear-gradient'),light:s.color==='rgb(29, 29, 31)',fullBleed:Math.abs(r.left-dialog.left)<1.5&&Math.abs(r.right-dialog.right)<1.5&&Math.abs(r.top-dialog.top)<1.5,category:getComputedStyle(n.querySelector('.hs-brand-category')).color,brandline:n.querySelector('.hs-menu-brandline')?.textContent.includes(lang==='hu'?'TÖBB MINT 20 ÉVE':lang==='en'?'OVER 20 YEARS':'ÜBER 20 JAHRE'),close:k.width>=43.5&&k.height>=43.5&&['rgb(255, 255, 255)','rgb(17, 19, 21)','rgb(29, 29, 31)'].includes(c.color)};},lang);assert.deepEqual(menuHead,{gradient:true,light:true,fullBleed:true,category:'rgb(29, 29, 31)',brandline:true,close:true},JSON.stringify({lang,width,menuHead}));
      assert.equal(await menu.locator('.hs-brand-category').innerText(),cfg.brandCategory[lang]);
      assert.ok(await menu.locator('.hs-brand-category').evaluate(n=>{const s=getComputedStyle(n),r=n.getBoundingClientRect(),p=n.closest('.hs-menu-top').getBoundingClientRect();return parseFloat(s.fontSize)<=18&&parseFloat(s.lineHeight)>=parseFloat(s.fontSize)*1.25&&r.left>=p.left&&r.right<=p.right+1&&r.top>=p.top&&r.bottom<=p.bottom+1;}),lang+'/'+width+' proportional menu category');
      assert.equal(await direct.isVisible(),false);
      assert.equal(await menu.locator('[data-menu-destination]').count(),12);
      assert.equal(await menu.locator('.hs-need-menu').count(),3);
      assert.equal(await menu.locator('.hs-menu-secondary > .hs-menu-heading').count(),1);
      assert.ok([3,4].includes(await menu.locator('[data-menu-group]>.hs-menu-heading:visible').count()));
      const mobileNavigation=width<=850;
      if(mobileNavigation)await page.waitForFunction(()=>{const n=document.querySelector('#hs-menu .hs-menu-navigation');return getComputedStyle(n).display==='flex'&&n.clientHeight>0;});
      assert.equal(await menu.getAttribute('data-layout'),mobileNavigation?'accordion':'expanded');
      assert.ok(await menu.locator('[data-menu-destination]').count()>=12);
      assert.equal(await menu.locator('[data-hs-menu-disclosure]:visible').count(),mobileNavigation?4:0);
      assert.ok(await menu.locator('.hs-menu-pane-switch').count()===1);
      if(mobileNavigation){
        const centered=await menu.locator('.hs-menu-navigation').evaluate(n=>{const r=n.getBoundingClientRect(),groups=[...n.querySelectorAll('[data-hs-menu-disclosure]')].map(b=>b.getBoundingClientRect());return {center:Math.abs((groups[0].top-r.top)-(r.bottom-groups.at(-1).bottom))<4,rows:groups.every((g,i)=>g.height>=43.5&&g.left>=r.left&&g.right<=r.right+1&&(!i||g.top>=groups[i-1].bottom))};});assert.ok(centered.center&&centered.rows,JSON.stringify({lang,width,centered}));
      }
      const geometry=await menu.evaluate(n=>({
        overflow:n.scrollWidth>n.clientWidth+1||n.scrollHeight>n.clientHeight+1,
        linkOverflow:[...n.querySelectorAll('.hs-menu-link')].some(a=>a.scrollWidth>a.clientWidth+1),
        unframed:[...n.querySelectorAll('.hs-menu-panel')].every(p=>getComputedStyle(p).borderTopWidth==='0px'&&getComputedStyle(p).borderRadius==='0px'&&getComputedStyle(p).backgroundColor==='rgba(0, 0, 0, 0)'),
        lightGradient:getComputedStyle(n).backgroundColor==='rgb(255, 255, 255)'&&getComputedStyle(n).backgroundImage.includes('linear-gradient'),
        hierarchy:[...n.querySelectorAll('.hs-menu-panel')].every(p=>Number(getComputedStyle(p.querySelector('.hs-menu-heading')).fontWeight)>=Number(getComputedStyle(p.querySelector('.hs-menu-link strong')).fontWeight)),
        focus:document.activeElement?.matches('[data-hs-menu-close]')
      }));
      assert.deepEqual(geometry,{overflow:false,linkOverflow:false,unframed:true,lightGradient:true,hierarchy:true,focus:true},lang+'/'+width);
      if(width===390||width===1440){
        const axe=await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa','wcag22aa']).analyze();
        if(axe.violations.length)failures.push({menu:lang,width,violations:axe.violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)}))});
      }
      if(mobileNavigation){
        const groups=menu.locator('[data-hs-menu-disclosure]');
        for(let i=0;i<4;i++){const control=groups.nth(i);await control.focus();await page.keyboard.press('Enter');assert.equal(await control.getAttribute('aria-expanded'),'true');assert.equal(await menu.locator('[data-hs-menu-disclosure][aria-expanded=true]').count(),1);const links=menu.locator('[data-menu-destination]:visible');assert.equal(await links.count(),i===3?6:3);assert.ok(await links.evaluateAll(ns=>ns.every((a,j)=>{const r=a.getBoundingClientRect();return r.height>=43.5&&r.left>=0&&r.right<=innerWidth+1&&(!j||r.top>=ns[j-1].getBoundingClientRect().bottom-1);}))); }
        const production=menu.locator('[data-menu-destination="production"]');await production.locator('xpath=ancestor::section[@data-menu-group]').locator('[data-hs-menu-disclosure]').click();
      }else{
        assert.ok(await menu.locator('[data-menu-destination]').evaluateAll(ns=>ns.every(a=>{const r=a.getBoundingClientRect();return r.height>=43.5&&r.left>=0&&r.right<=innerWidth+1&&r.top>=0&&r.bottom<=innerHeight+1;})),`Every desktop destination initially visible and touch-sized: ${lang}/${width}`);
        // The desktop menu is a directory, not a continuous stack of text.
        // Verify actual rendered whitespace in both full and label-only modes.
        const rhythm=await menu.evaluate(n=>{
          const rect=e=>e.getBoundingClientRect();
          const panels=[...n.querySelectorAll('.hs-need-menu')];
          const contact=rect(n.querySelector('.hs-menu-contact-group .hs-menu-link'));
          const secondary=rect(n.querySelector('.hs-menu-secondary .hs-menu-heading'));
          const groups=[...panels,n.querySelector('.hs-menu-secondary')];
          return {
            contact:contact.top-Math.max(...panels.map(p=>rect(p.querySelector('.hs-menu-panel-links')).bottom)),
            secondary:secondary.top-contact.bottom,
            heading:Math.min(...groups.map(p=>rect(p.querySelector('.hs-menu-link')).top-rect(p.querySelector('.hs-menu-heading')).bottom)),
            row:Math.min(...panels.map(p=>{const links=p.querySelectorAll('.hs-menu-link');return rect(links[1]).top-rect(links[0]).bottom})),
            minTarget:Math.min(...[...n.querySelectorAll('.hs-menu-link')].map(e=>rect(e).height))
          };
        });
        assert.ok(rhythm.contact>=33&&rhythm.secondary>=29&&rhythm.heading>=11&&rhythm.row>=7&&rhythm.minTarget>=51,JSON.stringify({lang,width,rhythm}));

      }
      await menu.locator('[data-menu-destination="production"]').focus();assert.ok(await menu.locator('[data-menu-destination="production"]').evaluate(n=>document.activeElement===n));
      await page.keyboard.press('Escape');
      assert.equal(await menu.evaluate(n=>n.open),false);
      assert.equal(await toggle.evaluate(n=>document.activeElement===n),true);
    }
    await page.setViewportSize({width:390,height:844});
    if(googleCfg.ownerPublicationApproved){
      const params='?service=brand&goal=goal-brand&name=LOCAL_PRIVATE&email=LOCAL_PRIVATE&message=LOCAL_PRIVATE';
      const before=approvedGoogleNavigations.length,tabsBefore=context.pages().length;
      await page.goto(origin+cfg.routes.contact[lang]+params);
      const frame=page.locator('[data-google-contact-embed-panel] iframe');
      await page.waitForFunction(()=>document.querySelector('[data-google-contact-embed-panel] iframe')?.style.height==='640px');
      assert.equal(await frame.count(),1);
      const embedded=new URL(await frame.getAttribute('src'));const channel=embedded.searchParams.get('embed');
      assert.match(channel,/^[a-f0-9]{32}$/);
      embedded.searchParams.delete('embed');
      assert.equal(embedded.origin+embedded.pathname,googleCfg.endpoint);
      assert.deepEqual(Object.fromEntries(embedded.searchParams),{lang,service:'brand',goal:'goal-brand'});
      assert.equal(await frame.getAttribute('referrerpolicy'),'no-referrer');
      assert.equal(await frame.getAttribute('sandbox'),'allow-scripts allow-same-origin allow-forms allow-popups allow-popups-to-escape-sandbox');
      assert.equal(approvedGoogleNavigations.length,before+1);
      assert.equal(approvedGoogleNavigations.at(-1).referrer,undefined);
      assert.ok(await frame.isVisible());
      assert.equal(await page.locator('.hs-direct-contact').isVisible(),false);
      assert.ok(await page.frameLocator('[data-google-contact-embed-panel] iframe').locator('input[name=name]').isVisible());
      assert.equal(await page.locator('[data-google-contact-embed-open],[data-google-contact-primary],a[href^="https://script.google.com/"]').count(),0);
      assert.equal(context.pages().length,tabsBefore);
      assert.equal(new URL(page.url()).pathname,cfg.routes.contact[lang]);
      // Service links now open the same local contact page with safe preselection, never a new tab.
      await page.goto(origin+cfg.routes.brand[lang]);
      await page.locator('.hs-direct-trigger').click();
      const link=page.locator('.hs-direct-form-link');assert.equal(await link.count(),1);
      assert.equal(await link.getAttribute('target'),null);
      const expected=contactTarget(lang,'brand');
      assert.equal(await link.getAttribute('href'),expected);
      const beforeService=approvedGoogleNavigations.length;
      await link.click();await page.waitForURL(origin+expected);
      await page.waitForFunction(()=>document.querySelector('[data-google-contact-embed-panel] iframe')?.style.height==='640px');
      assert.equal(approvedGoogleNavigations.length,beforeService+1);assert.equal(context.pages().length,tabsBefore);

    }
    await page.goto(origin+cfg.routes.home[lang]);
    const quote=page.locator('#decision a.hs-button');const beforeQuoteTabs=context.pages().length;
    await quote.click();await page.waitForURL(origin+cfg.routes.contact[lang]+'#request');
    assert.equal(context.pages().length,beforeQuoteTabs);assert.ok(await page.locator('#request').isVisible());
    if(googleCfg.ownerPublicationApproved)await page.waitForFunction(()=>document.querySelector('[data-google-contact-embed-panel] iframe')?.style.height==='640px');
    allowMapActivation=true;const preMap=approvedMapNavigations.length;
    const [mapPopup]=await Promise.all([page.waitForEvent('popup'),page.locator('main .hs-studio-map').click()]);
    await mapPopup.waitForLoadState('domcontentloaded');assert.equal(mapPopup.url(),new URL(mapURL).href);assert.equal(await mapPopup.title(),'Verified HIPStudio Google Maps target fixture');assert.equal(approvedMapNavigations.length,preMap+1);await mapPopup.close();allowMapActivation=false;
    await page.goto(origin+cfg.routes.home[lang]);
    await page.locator('.hs-direct-trigger').click();
    const dockLink=page.locator('.hs-direct-form-link');
    assert.equal(await dockLink.getAttribute('href'),cfg.routes.contact[lang]+'#request');
    const beforeDockTabs=context.pages().length;
    await dockLink.click();
    assert.equal(new URL(page.url()).pathname,cfg.routes.contact[lang]);
    assert.equal(new URL(page.url()).hash,'#request');
    assert.equal(context.pages().length,beforeDockTabs);
    assert.ok(await page.locator('#request').isVisible());
    if(googleCfg.ownerPublicationApproved){
      const dockFrame=page.locator('#request [data-google-contact-embed-panel] iframe');
      await dockFrame.waitFor({state:'visible'});
      const dockTarget=new URL(await dockFrame.getAttribute('src'));
      assert.equal(dockTarget.origin+dockTarget.pathname,googleCfg.endpoint);
      assert.equal(dockTarget.searchParams.get('lang'),lang);
      assert.match(dockTarget.searchParams.get('embed'),/^[a-f0-9]{32}$/);
    }
    await page.goto(origin+cfg.routes.home[lang]);
    await page.locator('[data-hs-menu-open]').click();
    const refs=page.locator('#hs-menu [data-menu-destination="references"]');
    if(!(await refs.isVisible()))await page.locator('#hs-menu [data-hs-menu-disclosure="other"]').click();
    await refs.click();
    assert.equal(new URL(page.url()).pathname,cfg.routes.references[lang]);
  }
  // Phone portrait and landscape use the centered single-column accordion.
  // Very short displays scroll only the navigation pane; every link remains
  // reachable and touch-sized, while the top bar and all main rows are available.
  // Desktop retains its established expanded layout/fit-based compact fallback.
  // Only short narrow windows use the explicit two-pane, keyboard-operable
  // choice so 44px targets remain reachable without a scrolling overlay.
  for(const lang of ['hu','en','de']){
    const viewports=[{width:320,height:568,compact:false},{width:667,height:375,compact:false},{width:844,height:390,compact:false},{width:1366,height:812,compact:false},{width:1024,height:400,compact:false},{width:1440,height:430,compact:false},{width:568,height:320,compact:true},{width:320,height:320,compact:true},{width:580,height:320,compact:true},{width:579,height:401,compact:true},{width:600,height:320,compact:true},{width:580,height:400,compact:false},{width:640,height:360,compact:false}];
    for(const {compact:expectedCompact,...viewport} of viewports){
      await page.setViewportSize(viewport);await page.goto(origin+cfg.routes.home[lang]);
      const toggle=page.locator('[data-hs-menu-open]');await toggle.click();const menu=page.locator('#hs-menu');
      const tiny=await menu.evaluate(n=>n.dataset.compact==='true'),links=menu.locator('[data-menu-destination]:visible');
      if(viewport.width<=850){
        await page.waitForFunction(()=>{const n=document.querySelector('#hs-menu .hs-menu-navigation');return getComputedStyle(n).display==='flex'&&n.clientHeight>0;});
        assert.equal(await menu.getAttribute('data-layout'),'accordion');assert.equal(tiny,false);assert.equal(await links.count(),1);
        const controls=menu.locator('[data-hs-menu-disclosure]:visible');assert.equal(await controls.count(),4);
        const nav=menu.locator('.hs-menu-navigation');assert.ok(await menu.evaluate(n=>n.scrollWidth<=n.clientWidth+1&&n.scrollHeight<=n.clientHeight+1));
        assert.ok(await controls.evaluateAll(ns=>ns.every((a,j)=>{const r=a.getBoundingClientRect();return r.height>=43.5&&r.left>=0&&r.right<=innerWidth+1&&(!j||r.top>=ns[j-1].getBoundingClientRect().bottom-1);})));
        for(let i=0;i<4;i++){
          const control=controls.nth(i);await control.scrollIntoViewIfNeeded();await control.focus();await page.keyboard.press('Enter');
          assert.equal(await control.getAttribute('aria-expanded'),'true');assert.equal(await menu.locator('[data-hs-menu-disclosure][aria-expanded=true]').count(),1);assert.equal(await links.count(),i===3?6:3);
          assert.ok(await nav.evaluate(n=>n.scrollWidth<=n.clientWidth+1));
          for(let j=0;j<await links.count();j++){const link=links.nth(j);await link.scrollIntoViewIfNeeded();assert.ok(await link.evaluate(a=>{const r=a.getBoundingClientRect(),s=a.closest('.hs-menu-navigation').getBoundingClientRect();return r.height>=43.5&&r.left>=0&&r.right<=innerWidth+1&&r.top>=s.top-1&&r.bottom<=s.bottom+1;}));}
        }
        await controls.last().scrollIntoViewIfNeeded();await controls.last().click();assert.equal(await links.count(),1);
        await page.keyboard.press('Escape');assert.equal(await menu.evaluate(n=>n.open),false);assert.equal(await toggle.evaluate(n=>document.activeElement===n),true);continue;
      }
      const fits=()=>menu.evaluate(n=>n.scrollHeight<=n.clientHeight+1&&n.scrollWidth<=n.clientWidth+1);
      const touchFits=()=>links.evaluateAll(ns=>ns.every(a=>{const r=a.getBoundingClientRect();return r.height>=43.5&&r.left>=0&&r.right<=innerWidth+1&&r.top>=0&&r.bottom<=innerHeight+1;}));
      const wouldOverflow=await menu.evaluate(n=>{const mode=n.dataset.compact;n.dataset.compact='false';const overflow=n.scrollHeight>n.clientHeight+1||n.scrollWidth>n.clientWidth+1;n.dataset.compact=mode;return overflow;});
      assert.equal(tiny,wouldOverflow,`Fit-based menu mode: ${lang}/${JSON.stringify(viewport)}; nominal compact=${expectedCompact}`);
      if(viewport.width===320&&viewport.height===568||viewport.width===667&&viewport.height===375)assert.equal(tiny,false,`Normal compact mobile and landscape retain all links: ${lang}/${JSON.stringify(viewport)}`);
      assert.equal(await menu.locator('.hs-menu-pane-switch').isVisible(),tiny);
      assert.equal(await links.count(),tiny?7:12);
      assert.ok(await fits(),`Initial menu: ${lang}/${JSON.stringify(viewport)}`);assert.ok(await touchFits());
      if(tiny){
        const other=menu.locator('[data-hs-menu-pane=other]');await other.focus();await page.keyboard.press('Enter');
        assert.equal(await other.getAttribute('aria-pressed'),'true');assert.equal(await links.count(),5);assert.ok(await menu.locator('[data-menu-destination="references"]').isVisible());assert.ok(await fits());assert.ok(await touchFits());
        const services=menu.locator('[data-hs-menu-pane=services]');await services.focus();await page.keyboard.press('Enter');assert.equal(await services.getAttribute('aria-pressed'),'true');assert.equal(await links.count(),7);assert.ok(await menu.locator('[data-menu-destination="production"]').isVisible());assert.ok(await fits());assert.ok(await touchFits());
      }
      await page.keyboard.press('Escape');assert.equal(await menu.evaluate(n=>n.open),false);assert.equal(await toggle.evaluate(n=>document.activeElement===n),true);assert.equal(await page.evaluate(()=>getComputedStyle(document.body).overflowY),'visible');
    }
    // The active, potentially three-line trust label must not force equal-height
    // siblings or a vertical scrollbar at the smallest supported touch viewport.
    await page.setViewportSize({width:320,height:320});await page.goto(origin+cfg.routes.trust[lang]);
    await page.locator('[data-hs-menu-open]').click();const trustMenu=page.locator('#hs-menu');
    await trustMenu.locator('[data-hs-menu-disclosure=other]').click();
    assert.ok(await trustMenu.evaluate(n=>n.scrollHeight<=n.clientHeight+1&&n.scrollWidth<=n.clientWidth+1));
    assert.equal(await trustMenu.locator('[data-menu-destination=trust]').getAttribute('aria-current'),'page');
    assert.ok(await trustMenu.locator('[data-menu-destination]:visible').evaluateAll(ns=>ns.length===6&&ns.every(a=>a.getBoundingClientRect().height>=43.5)));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width:1024,height:900});await page.goto(origin+cfg.routes.home[lang]);
    const toggle=page.locator('[data-hs-menu-open]');await toggle.click();const menu=page.locator('#hs-menu'),reference=menu.locator('[data-menu-destination="references"]');await reference.focus();
    await page.setViewportSize({width:320,height:568});await page.waitForFunction(()=>document.querySelector('#hs-menu').dataset.layout==='accordion');
    assert.equal(await menu.locator('[data-hs-menu-disclosure=other]').getAttribute('aria-expanded'),'true');assert.ok(await reference.evaluate(n=>document.activeElement===n&&n.getBoundingClientRect().height>=44));
    await page.setViewportSize({width:1024,height:900});await page.waitForFunction(()=>document.querySelector('#hs-menu').dataset.layout==='expanded');
    assert.equal(await menu.locator('[data-menu-destination]:visible').count(),12);assert.ok(await reference.evaluate(n=>document.activeElement===n));
    await page.keyboard.press('Escape');assert.equal(await menu.evaluate(n=>n.open),false);assert.equal(await toggle.evaluate(n=>document.activeElement===n),true);
  }
  for(const lang of ['hu','en','de']){
    await page.setViewportSize({width:390,height:844});
    const hits=[];const observe=req=>hits.push(new URL(req.url()).pathname);page.on('request',observe);await page.goto(origin+cfg.routes.references[lang],{waitUntil:'load'});
    const galleries=page.locator('[data-reference-gallery]');assert.equal(await galleries.count(),3);assert.equal(await page.locator('[data-reference-gallery][open]').count(),0);
    assert.deepEqual(await galleries.evaluateAll(ns=>ns.map(n=>[n.dataset.referenceGallery,n.querySelectorAll('[data-portfolio-image]').length])),[['portrait',36],['brand',80],['event',28]]);
    assert.equal(await page.locator('main .hs-hero img').count(),0,'Reference hero uses decorative line art only');
    assert.equal(await page.locator('[data-reference-gallery=event] [data-portfolio-image=commercial-11]').count(),1,'Former hero photograph is retained in the event accordion');
    assert.equal(await page.locator('[data-reference-gallery] img:visible').count(),0);assert.ok(await galleries.locator('img').evaluateAll(ns=>ns.every(n=>n.loading==='lazy')));
    await page.waitForLoadState('networkidle');
    const galleryOnlyPaths=await page.evaluate(()=>{const paths=n=>[n.getAttribute('src'),...(n.getAttribute('srcset')||'').split(',').map(s=>s.trim().split(' ')[0])].filter(Boolean);const all=[...document.images],inside=new Set(all.filter(n=>n.closest('[data-reference-gallery]')).flatMap(paths)),outside=new Set(all.filter(n=>!n.closest('[data-reference-gallery]')).flatMap(paths));return [...inside].filter(p=>!outside.has(p));});
    assert.ok(galleryOnlyPaths.length>144);assert.deepEqual(hits.filter(p=>galleryOnlyPaths.includes(p)),[],`No gallery-exclusive image is requested while collapsed: ${lang}`);
    const sample=galleries.first().locator('img').first();
    await galleries.first().locator(':scope > summary').click();
    await page.waitForFunction(()=>{const n=document.querySelector('[data-reference-gallery=portrait]');return n.open&&[...n.querySelectorAll('.hs-reference-gallery-content>.hs-gallery>figure')].every(f=>{const r=f.getBoundingClientRect();return r.width>0&&r.height>0;});});
    assert.equal(await galleries.first().locator('[data-portfolio-image]:visible').count(),15);
    const slots=await galleries.first().locator('.hs-reference-gallery-content>.hs-gallery>figure').evaluateAll(ns=>ns.map(f=>{const r=f.getBoundingClientRect(),i=f.querySelector('img');return {w:r.width,h:r.height,sourceRatio:Number(i.getAttribute('width'))/Number(i.getAttribute('height'))};}));assert.equal(slots.length,15);assert.ok(slots.every(r=>Math.abs(r.h-r.w/r.sourceRatio)<2),'Reserved photo dimensions preserve their exact original aspect ratios before decoding');
    await sample.scrollIntoViewIfNeeded();await sample.evaluate(n=>n.decode());assert.ok(await sample.evaluate(n=>n.naturalWidth>0));
    await galleries.first().locator('.hs-more-portfolio>summary').click();
    await page.waitForFunction(()=>{const fold=document.querySelector('[data-reference-gallery=portrait]'),more=fold.querySelector('.hs-more-portfolio'),first=fold.querySelector('.hs-reference-gallery-content>.hs-gallery');return more.open&&more.classList.contains('hs-expanded-inline')&&first.querySelectorAll('[data-portfolio-image]').length===36;});
    assert.equal(await galleries.first().locator('[data-portfolio-image]:visible').count(),36);
    await galleries.nth(1).locator(':scope > summary').click();assert.equal(await page.locator('[data-reference-gallery][open]').count(),1);assert.equal(await galleries.nth(1).locator('[data-portfolio-image]:visible').count(),15);
    await galleries.nth(2).locator(':scope > summary').click();assert.equal(await page.locator('[data-reference-gallery][open]').count(),1);assert.equal(await galleries.nth(2).locator('[data-portfolio-image]:visible').count(),15);
    assert.ok(await galleries.nth(2).locator('a[href="'+cfg.routes.event[lang]+'#portfolio"]').isVisible());
    assert.equal(await page.locator('#wix-photo-galleries .hs-reference-other-links').count(),0);
    for(const [key,fragment] of [['production','portfolio'],['stream','stream-partner-project'],['private','artistic-portfolio']])assert.equal(await page.locator('#wix-photo-galleries a[href="'+cfg.routes[key][lang]+'#'+fragment+'"]').count(),0);
    assert.equal(await page.locator('[data-reference-gallery] [data-private-gallery]').count(),0);page.off('request',observe);
  }
  await page.setViewportSize({width:390,height:844});
  await page.goto(origin+cfg.routes.home.hu);
  await page.locator('[data-hs-menu-open]').click();assert.equal(await page.locator('#hs-menu').evaluate(n=>n.open),true);
  await page.keyboard.press('Escape');
  await page.goto(origin+cfg.routes.portrait.hu);
  await page.locator('.hs-hero-copy a[href="'+cfg.routes.references.hu+'"]').click();
  assert.equal(new URL(page.url()).pathname,cfg.routes.references.hu);
  await page.goto(origin+cfg.routes.portrait.hu);
  assert.equal(await page.locator('main a[href="#request"],main a[href^="mailto:"],main a[href^="tel:"]').count(),0);
  await page.locator('.hs-direct-trigger').click();
  const portraitDock=page.locator('.hs-direct-form-link');
  assert.equal(await portraitDock.getAttribute('href'),contactTarget('hu','portrait'));
  const beforePortraitTabs=context.pages().length;
  await portraitDock.click();
  await page.waitForURL(origin+contactTarget('hu','portrait'));
  const portraitUrl=new URL(page.url());
  assert.equal(portraitUrl.pathname,cfg.routes.contact.hu);assert.equal(portraitUrl.hash,'#request');
  assert.equal(portraitUrl.searchParams.get('service'),'portrait');
  assert.equal(portraitUrl.searchParams.get('goal'),'goal-portrait');
  assert.equal(context.pages().length,beforePortraitTabs);
  assert.equal(await page.locator('html').getAttribute('lang'),'hu');
  assert.ok(await page.locator('#request').isVisible());
  if(googleCfg.ownerPublicationApproved){
    const frame=page.locator('#request [data-google-contact-embed-panel] iframe');
    await frame.waitFor({state:'visible'});
    const embedded=new URL(await frame.getAttribute('src'));
    assert.equal(embedded.origin+embedded.pathname,googleCfg.endpoint);
    assert.equal(embedded.searchParams.get('lang'),'hu');
    assert.equal(embedded.searchParams.get('service'),'portrait');
    assert.equal(embedded.searchParams.get('goal'),'goal-portrait');
    assert.match(embedded.searchParams.get('embed'),/^[a-f0-9]{32}$/);
  }else assert.ok(await page.locator('#request [data-hs-mailto]').isVisible());
  await page.goBack();
  assert.equal(new URL(page.url()).pathname,cfg.routes.portrait.hu);
  assert.equal(new URL(page.url()).hash,'');

  assert.equal(await page.locator('#portfolio > .hs-wrap > .hs-gallery [data-portfolio-image]').count(),15);
  await page.locator('.hs-more-portfolio > summary').click();assert.equal(await page.locator('.hs-more-portfolio').evaluate(n=>n.open),true);
  await page.goto(origin+cfg.routes.references.hu+'#reference-entry-9a98231d01067d21d5d3');
  assert.equal(await page.locator('#reference-entry-9a98231d01067d21d5d3').count(),1);
  assert.equal(await page.locator('#reference-entry-9a98231d01067d21d5d3').evaluate(n=>!!n.closest('details')?.open),true);
  await page.goto(origin+'/oneletrajz-cv-fotozas-budapest/');
  await page.waitForURL(origin+cfg.routes.portrait.hu,{timeout:10000});
  const handoffs=[...art.legacyRoutes.map(path=>[path,art.targets.hu]),...Object.entries(art.localizedAliases).map(([lang,path])=>[path,art.targets[lang]])];
  for(const width of [320,390,1440]){
    await page.setViewportSize({width,height:844});
    for(const [path,target] of handoffs){
      await page.goto(origin+encodeURI(path.replace(/\/$/,'')+'/'));
      await page.waitForURL(target,{timeout:10000});
      assert.equal(page.url(),target);
    }
    for(const lang of ['hu','en','de']){
      await page.goto(origin+cfg.routes.private[lang]);
      assert.equal(await page.locator('[data-art-handoff] a').getAttribute('href'),art.targets[lang]);
      const gallery=page.locator('[data-private-gallery]');
      assert.equal(await gallery.evaluate(n=>n.open),false);
      assert.equal(await gallery.locator('img').count(),5);
      assert.equal(await gallery.locator('img:visible').count(),0);
      assert.equal(await gallery.locator(':scope > summary').isVisible(),true);
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
    }
  }
  assert.equal(approvedArtNavigations.length,21);
  await page.goto(origin+'/catering/');
  assert.equal(await page.locator('meta[name=robots]').getAttribute('content'),'noindex,follow');
  assert.equal(await page.locator('meta[http-equiv=refresh]').count(),0);
  assert.equal(externalRequests.length,0,JSON.stringify(externalRequests.slice(0,5)));
  for(const {service:key,id} of [...filmVideos,...archiveMedia.videos.filter(r=>!r.existing)]){
    await page.goto(origin+cfg.routes[key].hu);const block=page.locator('[data-hs-video="'+id+'"]');assert.equal(await block.count(),1);assert.equal(await block.locator('iframe').count(),0);assert.deepEqual(externalRequests,[]);
    allowVideoActivation=true;const pre=approvedVideoNavigations.length;const playerUrl='https://www.youtube-nocookie.com/embed/'+id+'?rel=0';
    await Promise.all([page.waitForRequest(r=>r.url()===playerUrl),block.locator('[data-hs-video-open]').click()]);const iframe=block.locator('iframe');assert.equal(await iframe.count(),1);
    assert.equal(await iframe.getAttribute('src'),playerUrl);assert.ok(!(await iframe.getAttribute('allow')).includes('autoplay'));
    await block.frameLocator('iframe').locator('title').textContent();assert.equal(approvedVideoNavigations.length,pre+1);
    await block.locator('[data-hs-video-close]').click();assert.equal(await block.locator('iframe').count(),0);allowVideoActivation=false;
  }
  // Repeat the five explicit owner-requested video activations in the other two locales.
  for(const lang of ['en','de']){
    for(const {service:key,id} of archiveMedia.videos){
      await page.goto(origin+cfg.routes[key][lang]);
      const block=page.locator('[data-hs-video="'+id+'"]');assert.equal(await block.count(),1);assert.equal(await block.locator('iframe').count(),0);
      assert.equal(await block.locator('a[href="https://www.youtube.com/watch?v='+id+'"]').count(),1);assert.deepEqual(externalRequests,[]);
      allowVideoActivation=true;const pre=approvedVideoNavigations.length;const playerUrl='https://www.youtube-nocookie.com/embed/'+id+'?rel=0';
      await Promise.all([page.waitForRequest(r=>r.url()===playerUrl),block.locator('[data-hs-video-open]').click()]);
      const iframe=block.locator('iframe');assert.equal(await iframe.count(),1);assert.equal(await iframe.getAttribute('src'),playerUrl);assert.ok(!(await iframe.getAttribute('allow')).includes('autoplay'));
      await block.frameLocator('iframe').locator('title').textContent();assert.equal(approvedVideoNavigations.length,pre+1);
      await block.locator('[data-hs-video-close]').click();assert.equal(await block.locator('iframe').count(),0);allowVideoActivation=false;
    }
  }
  assert.equal(approvedVideoNavigations.length,26);assert.deepEqual(externalRequests,[]);
  for(const lang of ['hu','en','de']){
    await page.goto(origin+cfg.routes.production[lang]);allowChannelActivation=true;
    for(const selector of ['.hs-hero-copy','.hs-section-nav']){
      const link=page.locator(selector+' a[href="'+filmChannel+'"]');const count=approvedChannelNavigations.length;
      const [popup]=await Promise.all([page.waitForEvent('popup'),link.click()]);
      await popup.waitForLoadState('domcontentloaded');assert.equal(popup.url(),filmChannel);assert.equal(await popup.title(),'Official channel target fixture');
      assert.equal(approvedChannelNavigations.length,count+1);await popup.close();
    }
    allowChannelActivation=false;assert.equal(new URL(page.url()).pathname,cfg.routes.production[lang]);assert.deepEqual(externalRequests,[]);
  }
  // Verify genuine browser-owned controls, including narrow-screen overflow
  // controls. Native pointer pause/unmute remain the only visitor controls.
  const heroFilmAsset=JSON.parse(await readFile('content/focus-home-hero-film.json','utf8'));
  const mediaCDP=await context.newCDPSession(page);
  async function nativeControlNodes(){
    const {root}=await mediaCDP.send('DOM.getDocument',{depth:-1,pierce:true});const candidates=[];
    function walk(node){const a=Object.fromEntries(Array.from({length:(node.attributes||[]).length/2},(_,i)=>[node.attributes[2*i],node.attributes[2*i+1]]));if(a.pseudo&&/play-button|mute-button|overflow-button|overflow-menu-list-item/.test(a.pseudo))candidates.push({nodeId:node.nodeId,a});for(const child of [...(node.children||[]),...(node.shadowRoots||[])])walk(child);}
    walk(root);const boxes=[];for(const n of candidates){try{const {model}=await mediaCDP.send('DOM.getBoxModel',{nodeId:n.nodeId});if(model.width>0&&model.height>0)boxes.push({...n,x:model.border[0]+model.width/2,y:model.border[1]+model.height/2,w:model.width,h:model.height});}catch{}}return boxes;
  }
  async function clickNativeControl(film,kind){
    await film.scrollIntoViewIfNeeded();const box=await film.boundingBox();await page.mouse.move(box.x+box.width/2,box.y+box.height-25);
    let nodes=await nativeControlNodes();let target=nodes.find(n=>n.a.pseudo===`-webkit-media-controls-${kind}-button`&&n.a.disabled===undefined);
    if(!target&&kind==='mute'){const more=nodes.find(n=>n.a.pseudo==='-internal-media-controls-overflow-button'&&n.a.disabled===undefined);assert.ok(more,'Native overflow controls must remain reachable');await page.mouse.click(more.x,more.y);nodes=await nativeControlNodes();target=nodes.find(n=>n.a.pseudo==='-internal-media-controls-overflow-menu-list-item'&&/mute|sound/i.test(n.a['aria-label']||''));}
    assert.ok(target,`Native ${kind} control has a visible hit box`);await page.mouse.click(target.x,target.y);
  }
  for(const lang of ['hu','en','de']){
    for(const viewport of [{width:1440,height:900},{width:390,height:844},{width:320,height:568}]){
      await page.setViewportSize(viewport);await page.emulateMedia({reducedMotion:'no-preference'});
      await page.goto(origin+cfg.routes.home[lang],{waitUntil:'domcontentloaded'});
      const autoFilm=page.locator('#hs-home-film');
      await page.waitForFunction(()=>{const v=document.querySelector('#hs-home-film');return v.readyState>=2&&!v.paused&&v.currentTime>0;},{},{timeout:20000});
      assert.equal(await autoFilm.evaluate(v=>v.controls&&v.muted&&v.playsInline),true,'Normal-motion film must start silently with native controls');
      await clickNativeControl(autoFilm,'play');await page.waitForFunction(()=>document.querySelector('#hs-home-film').paused);
      await page.emulateMedia({reducedMotion:'reduce'});
      const requests=[];const track=r=>{if(new URL(r.url()).pathname===heroFilmAsset.video.path)requests.push(r.url());};
      page.on('request',track);
      try{
        await page.goto(origin+cfg.routes.home[lang],{waitUntil:'load'});const film=page.locator('#hs-home-film');
        assert.equal(await film.count(),1);assert.equal(await film.getAttribute('src'),heroFilmAsset.video.path);assert.equal(await film.getAttribute('preload'),'none');assert.equal(await film.getAttribute('autoplay'),null);assert.equal(await film.evaluate(v=>v.controls&&v.muted&&v.paused),true);assert.deepEqual(requests,[]);
        assert.equal(await film.getAttribute('poster'),heroFilmAsset.poster.path);assert.equal(await page.locator('[data-hs-home-film-play],[data-hs-home-film-sound]').count(),0);
        const layout=await film.evaluate(v=>{const r=v.getBoundingClientRect(),hero=v.closest('.hs-goal-hero').getBoundingClientRect(),c=v.closest('.hs-goal-hero').querySelector('.hs-goal-hero-copy').getBoundingClientRect();return {ratio:r.width/r.height,fit:getComputedStyle(v).objectFit,fullWidth:Math.abs(r.left-hero.left)<1.5&&Math.abs(r.right-hero.right)<1.5,fullHeight:Math.abs(r.top-hero.top)<1.5&&Math.abs(r.bottom-hero.bottom)<1.5,above:r.bottom<=c.top+1,copyClear:c.top>=r.top&&c.bottom<=r.bottom-78&&c.right<=r.right+1,contained:r.left>=0&&r.right<=innerWidth+1}});assert.ok(layout.fit==='cover'&&layout.contained&&layout.fullWidth&&(viewport.width>850?layout.fullHeight&&layout.copyClear:layout.above&&Math.abs(layout.ratio-16/9)<.03),JSON.stringify({lang,viewport,layout}));
        const response=await Promise.all([page.waitForRequest(r=>new URL(r.url()).pathname===heroFilmAsset.video.path),clickNativeControl(film,'play')]);assert.equal(response[0].url(),origin+heroFilmAsset.video.path);
        await page.waitForFunction(()=>{const v=document.querySelector('#hs-home-film');return v.readyState>=2&&!v.paused&&v.currentTime>0;},{},{timeout:20000});
        assert.equal(await film.evaluate(v=>v.muted),true);await clickNativeControl(film,'mute');await page.waitForFunction(()=>!document.querySelector('#hs-home-film').muted);await clickNativeControl(film,'mute');await page.waitForFunction(()=>document.querySelector('#hs-home-film').muted);
        await clickNativeControl(film,'play');await page.waitForFunction(()=>document.querySelector('#hs-home-film').paused);assert.ok(requests.length>0);
      }finally{page.off('request',track);}
    }
  }
  for(const lang of ['hu','en','de']){
    await page.setViewportSize({width:390,height:844});const audioPath='/assets/focus-archive-media/'+archiveMedia.audio.file;
    const requests=[];const track=r=>{if(new URL(r.url()).pathname===audioPath)requests.push(r.url());};page.on('request',track);
    try{
      await page.goto(origin+cfg.routes.portrait[lang],{waitUntil:'load'});
      const audio=page.locator('[data-archive-audio] audio');
      assert.equal(await audio.evaluate(a=>a.controls&&a.paused&&!a.autoplay),true);assert.deepEqual(requests,[]);
      await Promise.all([page.waitForRequest(r=>new URL(r.url()).pathname===audioPath),clickNativeControl(audio,'play')]);
      await page.waitForFunction(()=>{const a=document.querySelector('[data-archive-audio] audio');return a.readyState>=2&&!a.paused&&a.currentTime>0;},{},{timeout:20000});
      assert.ok(Math.abs((await audio.evaluate(a=>a.duration))-24.268)<.2);await clickNativeControl(audio,'play');await page.waitForFunction(()=>document.querySelector('[data-archive-audio] audio').paused);
    }finally{page.off('request',track);}
  }
  await mediaCDP.detach();await page.emulateMedia({reducedMotion:'no-preference'});assert.deepEqual(externalRequests,[]);
  assert.equal(approvedChannelNavigations.length,6);assert.equal(approvedMapNavigations.length,3);
  assert.deepEqual(failures,[]);

  // Isolated canonical-origin fixture; Google requests never leave the test browser.
  const gaContext=await browser.newContext({viewport:{width:390,height:844}});
  const canonical='https://www.hipstudio.hu';
  const remote=[];
  await gaContext.route('**/*',async route=>{
    const u=new URL(route.request().url());
    if(u.origin===canonical){
      const path=u.pathname.endsWith('/')?u.pathname+'index.html':u.pathname;
      if(path.includes('..'))return route.abort();
      const type=path.endsWith('.html')?'text/html':path.endsWith('.js')?'application/javascript':path.endsWith('.css')?'text/css':null;
      if(!type)return route.fulfill({status:200,body:''});
      try{return route.fulfill({contentType:type,body:await readFile('dist-focus-static-publication'+path)});}
      catch{return route.abort();}
    }
    if(u.origin==='https://www.googletagmanager.com'){remote.push(u.href);return route.fulfill({contentType:'application/javascript',body:'/* local test: no Google runtime or telemetry */'});}
    return route.fulfill({body:''});
  });
  const ga=await gaContext.newPage();
  const layer=()=>ga.evaluate(()=>Array.from(window.dataLayer||[],x=>Array.from(x)));
  for(const lang of ['hu','en','de']){
    await ga.goto(canonical+cfg.routes.home[lang]);await ga.locator('[data-hs-analytics-consent]').waitFor({state:'visible'});
    assert.deepEqual(await layer(),[]);assert.equal(remote.length,0);
    await ga.locator('[data-hs-analytics-reject]').click();assert.equal(await ga.locator('[data-hs-analytics-consent]').isVisible(),false);
    await ga.reload();assert.equal(await ga.locator('[data-hs-analytics-consent]').isVisible(),false);assert.equal(remote.length,0);
    await ga.evaluate(()=>localStorage.removeItem('hipstudio.analytics.choice.v2'));
  }
  await ga.goto(canonical+cfg.routes.home.hu);
  await Promise.all([ga.waitForRequest(r=>r.url().startsWith('https://www.googletagmanager.com/gtag/js')),ga.locator('[data-hs-analytics-accept]').click()]);await ga.waitForFunction(()=>document.querySelector('[data-hs-analytics-tag]'));
  assert.equal(remote.length,1);
  let rows=await layer();
  assert.deepEqual(rows[0],['consent','default',{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'}]);
  assert.deepEqual(rows[1],['consent','update',{analytics_storage:'granted',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'}]);
  assert.equal(rows.find(x=>x[0]==='config')[2].send_page_view,false);
  assert.equal(rows.filter(x=>x[0]==='event'&&x[1]==='page_view').length,1);
  await ga.evaluate(()=>document.addEventListener('click',e=>{if(e.target.closest('a'))e.preventDefault()}));
  await ga.locator('main a[href="'+cfg.routes.portrait.hu+'"]').first().click();
  assert.ok((await layer()).some(x=>x[1]==='service_navigation'&&x[2].destination==='portrait'));
  await ga.locator('#decision a.hs-button').first().click();
  assert.ok((await layer()).some(x=>x[1]==='quote_cta_click'&&x[2].placement==='home_action'));
  await ga.goto(canonical+cfg.routes.references.hu);
  await ga.locator('[data-reference-gallery=portrait]>summary').click();
  assert.ok((await layer()).some(x=>x[1]==='gallery_open'&&x[2].gallery_type==='portrait'));
  await ga.goto(canonical+cfg.routes.portrait.hu);
  await ga.locator('[data-hs-video="nyKyRWrtn7Q"] [data-hs-video-open]').click();
  assert.ok((await layer()).some(x=>x[1]==='video_activation'&&x[2].video_code==='nyKyRWrtn7Q'));
  let previous=remote.length;
  await ga.goto(canonical+cfg.routes.home.hu+'?email=synthetic%40example.invalid#private');assert.equal(remote.length,previous);assert.deepEqual(await layer(),[]);
  await ga.goto(canonical+cfg.routes.home.hu+'#unknown-private-value');assert.equal(remote.length,previous);assert.deepEqual(await layer(),[]);
  await ga.goto(canonical+cfg.routes.brand.hu);await ga.waitForFunction(()=>document.querySelector('[data-hs-analytics-tag]'));previous=remote.length;
  await ga.evaluate(()=>{document.cookie='_ga=qa-cookie; Path=/; Secure';});
  await ga.locator('[data-hs-analytics-open]').click();
  await Promise.all([ga.waitForLoadState('load'),ga.locator('[data-hs-analytics-reject]').click()]);
  await ga.waitForFunction(()=>localStorage.getItem('hipstudio.analytics.choice.v2')==='reject'&&!document.querySelector('[data-hs-analytics-tag]'));
  assert.equal(remote.length,previous);assert.ok(!(await gaContext.cookies()).some(c=>c.name==='_ga'));
  await gaContext.close();
  console.log('HIPStudio analytics browser PASS: three locales, explicit grant/reject/reopen/withdraw, exact fixed events, query/fragment exclusion, no real Google traffic.');
  console.log(`Static website browser PASS: ${renders} responsive renders, language/menu/gallery, story accessibility, direct contact, actual instant HTML navigation and related notice, zero external requests.`);
}finally{await browser.close();}
