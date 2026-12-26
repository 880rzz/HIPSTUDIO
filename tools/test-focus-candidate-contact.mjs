import {chromium} from 'playwright';
import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';

const root=path.resolve('dist-focus-candidate');
const content=JSON.parse(await fs.readFile('content/photography-focus.json','utf8'));
const origin='https://www.hipstudio.hu';
const endpoint=origin+'/__candidate-contact-mock';
const types={'.html':'text/html;charset=utf-8','.css':'text/css;charset=utf-8','.js':'application/javascript;charset=utf-8','.webp':'image/webp','.svg':'image/svg+xml','.woff2':'font/woff2'};
const browser=await chromium.launch({...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{}),headless:true});
const context=await browser.newContext();
const page=await context.newPage();
let mock=false, behavior='sent';
const payloads=[],external=[],errors=[];
page.on('pageerror',e=>errors.push(e.message));
// Every network request is intercepted. No real API, mail or analytics may be reached.
await page.route('**/*',async r=>{
  const u=new URL(r.request().url());
  if(u.origin!==origin){external.push(u.href);return r.abort();}
  if(u.href===endpoint){
    assert.equal(mock,true);assert.equal(r.request().method(),'POST');
    const payload=r.request().postDataJSON();payloads.push(payload);
    const response=behavior==='unavailable'?{status:503,body:{ok:false,error:'unavailable'}}:
      behavior==='manual'?{status:409,body:{ok:false,error:'pending_manual_check'}}:
      {status:200,body:{ok:true,requestId:payload.request_id,notification:behavior}};
    return r.fulfill({status:response.status,contentType:'application/json',body:JSON.stringify(response.body)});
  }
  assert.equal(r.request().method(),'GET');
  let file=path.resolve(root,'.'+u.pathname);
  assert.ok(file.startsWith(root+'/')||file===root);
  if(u.pathname.endsWith('/'))file=path.join(file,'index.html');
  try {
    let bytes=await fs.readFile(file);
    if(mock&&path.extname(file)==='.html'){
      const html=bytes.toString();
      if(html.includes('data-hs-contact')){
        // Only the intercepted browser response gets this fake endpoint.
        // The on-disk candidate and all actual hosts remain disabled.
        bytes=Buffer.from(html.replace('data-mode="candidate" data-endpoint=""','data-mode="production" data-endpoint="'+endpoint+'"'));
      }
    }
    return r.fulfill({status:200,contentType:types[path.extname(file)]||'application/octet-stream',body:bytes});
  }catch{return r.fulfill({status:404,body:''});}
});
try{
  for(const lang of ['hu','en','de']){
    mock=false;const route=content.routes.contact[lang]+'?service=streaming';
    await page.goto(origin+route,{waitUntil:'load'});
    const form=page.locator('[data-hs-contact]'),submit=form.locator('[type=submit]');
    assert.equal(await submit.isDisabled(),true);
    assert.equal(await form.getAttribute('data-endpoint'),'');
    assert.equal(await form.locator('[name=service]').inputValue(),'streaming');
    assert.equal(await page.locator('[data-hs-analytics-consent]').isVisible(),false);
    assert.equal(await page.locator('[data-hs-analytics-open]').isVisible(),false);
    const before=payloads.length;
    await form.evaluate(f=>f.dispatchEvent(new SubmitEvent('submit',{bubbles:true,cancelable:true})));
    assert.equal(payloads.length,before);
    mock=true;
    for(const outcome of ['sent','pending','manual','unavailable']){
      behavior=outcome;
      await page.goto(origin+route,{waitUntil:'load'});
      assert.equal(await submit.isDisabled(),false);
      await form.locator('[name=name]').fill('Mock only');
      await form.locator('[name=email]').fill('hipstudio-test@example.invalid');
      await form.locator('[name=message]').fill('No real submission.');
      // The privacy acknowledgement must be required; before checking, no POST.
      const count=payloads.length;
      await submit.click();
      assert.equal(payloads.length,count);
      await form.locator('[name=privacy_acknowledged]').check();
      const response=page.waitForResponse(r=>r.url()===endpoint);
      await submit.click();await response;
      await page.waitForFunction(()=>!document.querySelector('[data-hs-contact]').hasAttribute('aria-busy'));
      assert.equal(payloads.length,count+1);
      const data=payloads.at(-1);
      assert.equal(data.language,lang);assert.equal(data.payload_version,'hipstudio-contact-v1');
      assert.equal(data.service,'streaming');assert.equal(data.privacy_acknowledged,true);
      assert.match(data.request_id,/^[0-9a-f-]{36}$/);
      if(outcome==='unavailable'){
        assert.equal(await submit.isDisabled(),false);
        assert.equal(await form.locator('[name=message]').inputValue(),'No real submission.');
        const retry=page.waitForResponse(r=>r.url()===endpoint);
        await submit.click();await retry;
        await page.waitForFunction(()=>!document.querySelector('[data-hs-contact]').hasAttribute('aria-busy'));
        assert.equal(payloads.at(-1).request_id,data.request_id);
      }else{
        assert.equal(await submit.isDisabled(),true);
        await form.evaluate(f=>f.dispatchEvent(new SubmitEvent('submit',{bubbles:true,cancelable:true})));
        assert.equal(payloads.length,count+1);
      }
    }
  }
  assert.deepEqual(external,[]);assert.deepEqual(errors,[]);
  assert.equal((await context.cookies()).length,0);
  assert.equal(await page.evaluate(()=>localStorage.length+sessionStorage.length),0);
  console.log('Candidate contact browser PASS: 3 locales, 12 mocked outcomes, privacy, retries/idempotency and fail-closed real artifact, zero real network/mail/GA.');
}finally{await context.close();await browser.close();}
