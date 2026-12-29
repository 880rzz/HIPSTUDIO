import {chromium} from 'playwright';
import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';

const root=path.resolve('dist-focus-candidate');
const content=JSON.parse(await fs.readFile('content/photography-focus.json','utf8'));
const origin='https://www.hipstudio.hu';
const endpoint='https://hipstudio-contact-mock.qa.workers.dev/contact';
const challengeURL='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
const types={'.html':'text/html;charset=utf-8','.css':'text/css;charset=utf-8','.js':'application/javascript;charset=utf-8','.webp':'image/webp','.svg':'image/svg+xml','.woff2':'font/woff2'};
const browser=await chromium.launch({...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{}),headless:true});
const context=await browser.newContext();
const page=await context.newPage();
let mock=false, behavior='sent', challengeLoads=0;
const payloads=[],external=[],errors=[];
page.on('pageerror',e=>errors.push(e.message));
const states={
 sent:['továbbítottuk','has been sent','wurde an das HIPStudio-Team gesendet'],
 challenge:['ellenőrzés sikertelen','verification failed','Sicherheitsprüfung ist fehlgeschlagen'],
 rate:['Túl sok próbálkozás','Too many attempts','Zu viele Versuche'],
 unavailable:['nem küldtük el','was not sent','wurde nicht gesendet'],
 invalid:['adatok ellenőrzése sikertelen','Validation failed','Prüfung der Angaben ist fehlgeschlagen'],
 manual:['ne küldje el újra','Please do not resend','Bitte senden Sie die Anfrage nicht erneut']
};
// Every request is intercepted. No real API, mail, CAPTCHA or analytics.
await page.route('**/*',async r=>{
  const u=new URL(r.request().url());
  if(u.href===challengeURL){
    assert.equal(mock,true);challengeLoads++;
    const script="window.turnstile={render:(node,opts)=>{if(opts.action!=='hipstudio_contact'||opts.sitekey!=='MOCK_ONLY')throw Error('wrong challenge');window._hipMockOpts=opts;node.textContent='mock challenge';opts.callback('mock-token');return 'mock-widget';},reset:()=>window._hipMockOpts.callback('mock-retry-token')};";
    return r.fulfill({status:200,contentType:'application/javascript',body:script});
  }
  if(u.href===endpoint){
    assert.equal(mock,true);assert.equal(r.request().method(),'POST');
    const payload=r.request().postDataJSON();payloads.push(payload);
    if(behavior==='network')return r.abort();
    const response={
      unavailable:{status:503,body:{ok:false,error:'unavailable'}},
      challenge:{status:400,body:{ok:false,error:'challenge_failed'}},
      rate:{status:429,body:{ok:false,error:'rate_limited'}},
      invalid:{status:400,body:{ok:false,error:'submission_rejected'}},
      manual:{status:409,body:{ok:false,error:'pending_manual_check'}},
      pending:{status:200,body:{ok:true,requestId:payload.request_id,notification:'pending'}},
      wrong:{status:200,body:{ok:true,requestId:'wrong',notification:'sent'}},
      sent:{status:200,body:{ok:true,requestId:payload.request_id,notification:'sent'}}
    }[behavior];
    return r.fulfill({status:response.status,headers:{'Access-Control-Allow-Origin':origin,'Cache-Control':'no-store'},contentType:'application/json',body:JSON.stringify(response.body)});
  }
  if(u.origin!==origin){external.push(u.href);return r.abort();}
  assert.equal(r.request().method(),'GET');
  let file=path.resolve(root,'.'+u.pathname);
  assert.ok(file.startsWith(root+'/')||file===root);
  if(u.pathname.endsWith('/'))file=path.join(file,'index.html');
  try {
    let bytes=await fs.readFile(file);
    if(mock&&path.extname(file)==='.html'){
      const html=bytes.toString();
      if(html.includes('data-hs-contact')){
        // Fake endpoint/sitekey are intercepted in this browser test only; never in a public artifact.
        bytes=Buffer.from(html.replace('data-mode="candidate" data-endpoint=""','data-mode="production" data-endpoint="'+endpoint+'" data-sitekey="MOCK_ONLY"'));
      }
    }
    return r.fulfill({status:200,contentType:types[path.extname(file)]||'application/octet-stream',body:bytes});
  }catch{return r.fulfill({status:404,body:''});}
});
try{
  for(const [li,lang] of ['hu','en','de'].entries()){
    mock=false;const route=content.routes.contact[lang]+'?service=streaming&goal=goal-stream';
    await page.goto(origin+route,{waitUntil:'load'});
    const form=page.locator('[data-hs-contact]'),submit=form.locator('[type=submit]'),verify=form.locator('[data-hs-verify]'),status=form.locator('[data-status]');
    assert.equal(await submit.isDisabled(),true);
    assert.equal(await form.getAttribute('data-endpoint'),'');
    assert.equal(await form.locator('[name=service]').inputValue(),'streaming');assert.equal(await form.locator('[name=goal]').inputValue(),'goal-stream');
    assert.equal(await page.locator('[data-hs-analytics-consent]').isVisible(),false);
    assert.equal(await page.locator('[data-hs-analytics-open]').isVisible(),false);
    const before=payloads.length, beforeChallenge=challengeLoads;
    await form.evaluate(f=>f.dispatchEvent(new SubmitEvent('submit',{bubbles:true,cancelable:true})));
    assert.equal(payloads.length,before);assert.equal(challengeLoads,beforeChallenge);assert.equal(await verify.count(),0);
    mock=true;
    for(const outcome of ['sent','challenge','rate','unavailable','invalid','manual','pending','wrong','network']){
      behavior=outcome;
      const beforeLoad=challengeLoads;
      await page.goto(origin+route,{waitUntil:'load'});
      assert.equal(await submit.isDisabled(),true);assert.equal(challengeLoads,beforeLoad);
      assert.equal(await form.locator('[data-hs-manual-fallback]').getAttribute('href'),'mailto:info@hipstudio.hu,banhalmi.norbert@hipstudio.hu');
      await form.locator('[name=name]').fill('Mock only');
      await form.locator('[name=email]').fill('hipstudio-test@example.invalid');
      await form.locator('[name=message]').fill('No real submission.');
      await verify.click();await page.waitForFunction(()=>!document.querySelector('[data-hs-contact] [type=submit]').disabled);
      assert.equal(challengeLoads,beforeLoad+1);
      const count=payloads.length;
      await submit.click();assert.equal(payloads.length,count);
      await form.locator('[name=privacy_acknowledged]').check();
      await submit.click();await page.waitForFunction(()=>!document.querySelector('[data-hs-contact]').hasAttribute('aria-busy'));
      assert.equal(payloads.length,count+1);
      const data=payloads.at(-1);
      assert.equal(data.language,lang);assert.equal(data.payload_version,'hipstudio-contact-v1');
      assert.equal(data.service,'streaming');assert.equal(data.goal,'goal-stream');assert.equal(data.message,'No real submission.');assert.equal(data.privacy_acknowledged,true);
      assert.equal(data['cf-turnstile-response'],'mock-token');assert.match(data.request_id,/^[0-9a-f-]{36}$/);
      const state=states[outcome]||states.manual;assert((await status.textContent()).includes(state[li]),lang+' '+outcome);
      assert.equal(await submit.isDisabled(),true);
      if(['challenge','rate','unavailable','invalid'].includes(outcome)){
        assert.equal(await verify.isDisabled(),false);assert.equal(await form.locator('[name=message]').inputValue(),'No real submission.');
        await verify.click();await page.waitForFunction(()=>!document.querySelector('[data-hs-contact] [type=submit]').disabled);
        await submit.click();await page.waitForFunction(()=>!document.querySelector('[data-hs-contact]').hasAttribute('aria-busy'));
        assert.equal(payloads.at(-1).request_id,data.request_id);assert.equal(payloads.at(-1)['cf-turnstile-response'],'mock-retry-token');
      }else{
        assert.equal(await verify.isDisabled(),true);
        await form.evaluate(f=>f.dispatchEvent(new SubmitEvent('submit',{bubbles:true,cancelable:true})));
        assert.equal(payloads.length,count+1);
      }
    }
  }
  assert.deepEqual(external,[]);assert.deepEqual(errors,[]);
  assert.equal((await context.cookies()).length,0);
  assert.equal(await page.evaluate(()=>localStorage.length+sessionStorage.length),0);
  console.log('Candidate contact browser PASS: 3 locales, 27 mocked outcomes; explicit challenge, exact goal, privacy, retries/idempotency and fail-closed real artifact, zero real network/mail/GA.');
}finally{await context.close();await browser.close();}
