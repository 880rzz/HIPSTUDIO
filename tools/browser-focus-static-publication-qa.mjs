import assert from 'node:assert/strict';
import {chromium} from 'playwright';
import {AxeBuilder} from '@axe-core/playwright';
import {readFile} from 'node:fs/promises';
const cfg=JSON.parse(await readFile('content/photography-focus.json','utf8'));
const browser=await chromium.launch(process.env.CHROMIUM_EXECUTABLE?{executablePath:process.env.CHROMIUM_EXECUTABLE}:{});
const origin='http://127.0.0.1:8765';
const failures=[];let renders=0;
try{
  const context=await browser.newContext({viewport:{width:1440,height:900}});
  const page=await context.newPage();
  const externalRequests=[];
  await context.route('**/*',route=>{
    const u=new URL(route.request().url());
    if(u.origin!==origin){externalRequests.push(u.href);return route.abort();}
    return route.continue();
  });
  const targets=['home','about','portrait','brand','event','production','podcast','stream','references','contact','trust'];
  for(const lang of ['hu','en','de']){
    for(const width of [320,390,768,1024,1440,1920,2560,3840]){
      await page.setViewportSize({width,height:900});
      // Full page geometry across language/device classes. Large desktop checks
      // include the new long-form about and direct-contact layout on each language.
      for(const key of (width===390||width===1440?targets:['home','about','contact'])){
        const path=cfg.routes[key][lang];
        const response=await page.goto(origin+path,{waitUntil:'domcontentloaded'});
        const data=await page.evaluate(()=>({h1:document.querySelectorAll('h1').length,overflow:document.documentElement.scrollWidth>innerWidth+1,robots:document.querySelector('meta[name=robots]')?.content,mode:document.body.dataset.hsMode,forms:document.forms.length,review:document.querySelectorAll('.hs-review').length,story:document.querySelectorAll('[data-story-chapter]').length,analytics:document.querySelectorAll('[data-hs-analytics-consent],[data-hs-analytics-open],script[src*=hipstudio-analytics]').length}));
        if(response?.status()!==200||data.h1!==1||data.overflow||data.robots!=='index,follow,max-image-preview:large'||data.mode!=='static-publication'||data.forms||data.review||data.analytics||(key==='about'&&data.story!==7))failures.push({path,width,data,status:response?.status()});
        if(key==='about'&&(width===390||width===1440)){
          const axe=await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa','wcag22aa']).analyze();
          if(axe.violations.length)failures.push({path,width,violations:axe.violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)}))});
        }
        if(key==='contact'){
          assert.ok(await page.locator('a[href="mailto:info@hipstudio.hu"]').count());
          assert.ok(await page.locator('a[href="tel:+36302215506"]').count());
        }
        renders++;
      }
    }
  }
  await page.setViewportSize({width:390,height:844});
  await page.goto(origin+cfg.routes.home.hu);
  await page.locator('[data-hs-menu-open]').click();assert.equal(await page.locator('#hs-menu').evaluate(n=>n.open),true);
  await page.keyboard.press('Escape');
  await page.goto(origin+cfg.routes.portrait.hu);
  assert.equal(await page.locator('#portfolio > .hs-wrap > .hs-gallery [data-portfolio-image]').count(),15);
  await page.locator('.hs-more-portfolio > summary').click();assert.equal(await page.locator('.hs-more-portfolio').evaluate(n=>n.open),true);
  await page.goto(origin+cfg.routes.references.hu+'#reference-entry-9a98231d01067d21d5d3');
  assert.equal(await page.locator('#reference-entry-9a98231d01067d21d5d3').count(),1);
  assert.equal(await page.locator('#reference-entry-9a98231d01067d21d5d3').evaluate(n=>!!n.closest('details')?.open),true);
  await page.goto(origin+'/oneletrajz-cv-fotozas-budapest/');
  await page.waitForURL(origin+cfg.routes.portrait.hu,{timeout:10000});
  await page.goto(origin+'/catering/');
  assert.equal(await page.locator('meta[name=robots]').getAttribute('content'),'noindex,follow');
  assert.equal(await page.locator('meta[http-equiv=refresh]').count(),0);
  assert.equal(externalRequests.length,0,JSON.stringify(externalRequests.slice(0,5)));
  assert.deepEqual(failures,[]);
  console.log(`Static website browser PASS: ${renders} responsive renders, language/menu/gallery, story accessibility, direct contact, actual instant HTML navigation and related notice, zero external requests.`);
}finally{await browser.close();}
