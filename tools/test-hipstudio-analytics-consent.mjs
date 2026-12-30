import { chromium } from 'playwright';
import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';
const root=path.resolve('dist-platform');
const browser=await chromium.launch({...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{}),headless:true});
const context=await browser.newContext();const page=await context.newPage();const third=[];
const types={'.html':'text/html;charset=utf-8','.css':'text/css;charset=utf-8','.js':'application/javascript;charset=utf-8','.webp':'image/webp','.svg':'image/svg+xml'};
await page.route('**/*',async r=>{
 const u=new URL(r.request().url());
 if(u.hostname!=='www.hipstudio.hu'){
   third.push(u.href);
   if(u.hostname==='www.googletagmanager.com'&&u.pathname==='/gtag/js')return r.fulfill({status:200,contentType:'application/javascript',body:'/* mocked GA library; no collection */'});
   return r.abort();
 }
 let p=path.join(root,u.pathname);
 if(u.pathname.endsWith('/'))p=path.join(p,'index.html');
 try{
   let bytes=await fs.readFile(p);
   if(path.extname(p)==='.html')bytes=Buffer.from(bytes.toString().replace('data-hs-mode="review"','data-hs-mode="static-publication"'));
   return r.fulfill({status:200,contentType:types[path.extname(p)]||'application/octet-stream',body:bytes});
 }catch{return r.fulfill({status:404,body:''});}
});
try{
 await page.goto('https://www.hipstudio.hu/hu/?qa=private-test@example.invalid#private-test',{waitUntil:'load'});
 assert.equal(await page.locator('[data-hs-analytics-consent]').isVisible(),true);
 assert.equal(third.length,0);
 await page.locator('[data-hs-analytics-reject]').click();assert.equal(third.length,0);
 await page.locator('[data-hs-analytics-open]').click();assert.equal(await page.locator('[data-hs-analytics-consent]').isVisible(),true);
 await page.locator('[data-hs-analytics-accept]').click();assert.equal(third.length,0);assert.deepEqual(await page.evaluate(()=>window.dataLayer||[]),[]);
 const gaRequest=page.waitForRequest(r=>r.url().includes('googletagmanager.com/gtag/js'));
 await page.goto('https://www.hipstudio.hu/hu/',{waitUntil:'load'});await gaRequest;
 assert.equal(third.filter(u=>u.includes('G-S8Y4R4RXVM')).length,1);
 const layer=await page.evaluate(()=>JSON.stringify((window.dataLayer||[]).map(x=>Array.from(x))));
 assert.ok(layer.includes('https://www.hipstudio.hu/hu/'));
 assert.ok(!layer.includes('private-test')&&!layer.includes('example.invalid'));
 assert.ok(layer.includes('"ad_storage":"denied"')&&layer.includes('"allow_google_signals":false'));
 await page.locator('[data-hs-analytics-open]').click();
 await page.locator('[data-hs-analytics-reject]').click();
 await page.waitForFunction(()=>window['ga-disable-G-S8Y4R4RXVM']===true&&!document.querySelector('[data-hs-analytics-tag]'));
 assert.equal(third.length,1);
 console.log('HIPStudio mocked production consent: deny, explicit accept, sanitized page path, withdrawal PASS. No real GA request.');
}finally{await context.close();await browser.close();}

