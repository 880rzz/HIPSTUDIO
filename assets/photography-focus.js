/* HIPStudio photography review shell. No external runtime requests in review. */
(() => {
  // The owner film can start automatically only as muted inline playback.
  // Keep the native play/pause and sound controls, and respect reduced motion
  // and explicit data-saving preferences. No external media or automatic sound.
  const homeFilm = document.querySelector('#hs-home-film[data-hs-start-muted]');
  if (homeFilm && !matchMedia('(prefers-reduced-motion: reduce)').matches &&
      navigator.connection?.saveData !== true && !document.hidden) {
    homeFilm.muted = true;
    const pending = homeFilm.play();
    if (pending && typeof pending.catch === 'function') pending.catch(() => {});
  }
  const menu = document.querySelector('#hs-menu');
  const toggle = document.querySelector('[data-hs-menu-open]');
  if (menu && toggle) {
    const panes=[...menu.querySelectorAll('[data-hs-menu-pane]')];
    const disclosures=[...menu.querySelectorAll('[data-hs-menu-disclosure]')];
    const mobileMenu=matchMedia('(max-width: 850px)');
    const navigation=menu.querySelector('.hs-menu-navigation');
    let openGroup=null;
    const setPane=pane=>{
      menu.dataset.pane=pane;
      panes.forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.hsMenuPane===pane)));
    };
    panes.forEach(button=>button.addEventListener('click',()=>setPane(button.dataset.hsMenuPane)));
    function setAccordion(group){
      openGroup=group;
      for(const button of disclosures){
        const selected=button.dataset.hsMenuDisclosure===group;
        button.setAttribute('aria-expanded',String(selected));
        const links=document.getElementById(button.getAttribute('aria-controls'));
        if(links)links.hidden=!selected;
      }
    }
    function expandDesktop(){
      for(const button of disclosures){
        button.setAttribute('aria-expanded','true');
        const links=document.getElementById(button.getAttribute('aria-controls'));
        if(links)links.hidden=false;
      }
    }
    disclosures.forEach(button=>button.addEventListener('click',()=>{
      if(menu.dataset.layout!=='accordion')return;
      setAccordion(openGroup===button.dataset.hsMenuDisclosure?null:button.dataset.hsMenuDisclosure);
      if(openGroup)button.scrollIntoView({block:'nearest'});
      else if(navigation)navigation.scrollTop=0;
    }));
    // On a phone the four main rows form a centered accordion. Desktop keeps
    // the expanded directory and its existing compact-height safety fallback.
    let fitFrame=0;
    function fitMenu(){
      if(!menu.open)return;
      const focused=document.activeElement;
      const focusedGroup=focused?.closest('[data-menu-group]')?.dataset.menuGroup||null;
      const previousLayout=menu.dataset.layout;
      if(mobileMenu.matches){
        menu.dataset.layout='accordion';
        menu.dataset.compact='false';
        delete menu.dataset.density;
        if(previousLayout!=='accordion'){
          const retain=focused?.matches('[data-menu-destination]')?focusedGroup:null;
          setAccordion(retain);
          if(retain)focused?.focus({preventScroll:true});
        }
        return;
      }
      menu.dataset.layout='expanded';
      expandDesktop();
      const focusedPane=focused?.closest('#hs-menu-other')?'other':focused?.closest('#hs-menu-services')?'services':null;
      const previousPane=menu.dataset.pane||'services';
      menu.dataset.compact='false';
      delete menu.dataset.density;
      const overflows=()=>menu.scrollHeight>menu.clientHeight+1||menu.scrollWidth>menu.clientWidth+1;
      // Preserve every desktop destination, including the dedicated contact
      // row. First reduce nonessential descriptive text and spacing, retaining
      // the 44px targets, before using the extremely short-height fallback.
      if(overflows())menu.dataset.density='compact';
      const compact=overflows();
      menu.dataset.compact=String(compact);
      if(compact)setPane(focusedPane||previousPane);
      else if(focused?.matches('[data-hs-menu-pane]'))menu.querySelector((previousPane==='other'?'#hs-menu-other':'#hs-menu-services')+' a[data-menu-destination]')?.focus({preventScroll:true});
      if(previousLayout==='accordion'&&focused?.matches('[data-hs-menu-disclosure]')){
        focused.closest('[data-menu-group]')?.querySelector('[data-menu-destination]')?.focus({preventScroll:true});
      }
      menu.scrollTop=0;
    }
    function scheduleFit(){
      if(!menu.open||fitFrame)return;
      fitFrame=requestAnimationFrame(()=>{fitFrame=0;fitMenu();});
    }
    window.addEventListener('resize',scheduleFit,{passive:true});
    mobileMenu.addEventListener?.('change',scheduleFit);
    document.fonts?.ready.then(scheduleFit);
    toggle.addEventListener('click', () => {
      if (typeof menu.showModal !== 'function') { const home = toggle.closest('header')?.querySelector('.hs-brand'); if (home) location.href = home.href + '#services'; return; }
      setPane("services"); delete menu.dataset.layout; openGroup=null; expandDesktop(); menu.showModal(); fitMenu(); if(navigation)navigation.scrollTop=0; toggle.setAttribute('aria-expanded','true');
      menu.querySelector('[data-hs-menu-close]')?.focus();
    });
    menu.querySelector('[data-hs-menu-close]')?.addEventListener('click', () => menu.close());
    menu.addEventListener('click', event => { if (event.target === menu) menu.close(); });
    menu.addEventListener('close', () => { setPane("services"); toggle.setAttribute('aria-expanded','false'); toggle.focus({preventScroll:true}); });
  }
  // Direct contact is a local disclosure only. No tracking or network requests.
  const dock=document.querySelector('[data-hs-direct-contact]');
  if(dock){
    const button=dock.querySelector('.hs-direct-trigger');
    const panel=dock.querySelector('.hs-direct-panel');
    const close=dock.querySelector('.hs-direct-close');
    function setContactOpen(open,restore=false){
      panel.hidden=!open;
      button.setAttribute('aria-expanded',String(open));
      if(open)close.focus({preventScroll:true});
      else if(restore)button.focus({preventScroll:true});
    }
    dock.hidden=false;
    button.addEventListener('click',()=>setContactOpen(panel.hidden,true));
    close.addEventListener('click',()=>setContactOpen(false,true));
    panel.querySelector('.hs-direct-form-link')?.addEventListener('click',()=>setContactOpen(false));
    document.addEventListener('keydown',event=>{
      if(event.key==='Escape'&&!panel.hidden){event.preventDefault();setContactOpen(false,true);}
    });
    document.addEventListener('pointerdown',event=>{
      if(!panel.hidden&&!dock.contains(event.target))setContactOpen(false);
    });
    document.addEventListener('focusin',event=>{
      if(!panel.hidden&&!dock.contains(event.target))setContactOpen(false);
    });
    toggle?.addEventListener('click',()=>setContactOpen(false));
  }
  // Reveal the correct service decision when using an old or direct anchor.
  // Only service decisions are affected; the explicit 18+ disclosure stays closed.
  const decisions=document.querySelector('main:has(.hs-service-decisions)');
  if(decisions){
    const revealDecision=()=>{
      let id;try{id=decodeURIComponent(location.hash.slice(1));}catch{return;}
      if(!id)return;
      const target=document.getElementById(id);
      if(!target||!decisions.contains(target))return;
      const fold=target.closest('[data-service-decision]');
      if(!fold)return;
      fold.open=true;
      requestAnimationFrame(()=>target.scrollIntoView({block:'start'}));
    };
    addEventListener('hashchange',revealDecision);
    decisions.addEventListener('click',event=>{
      const a=event.target.closest('a[href^="#"]');
      if(a&&a.hash===location.hash)revealDecision();
    });
    revealDecision();
  }
  // Keep the 15-image initial selection. Opening more extends the same masonry
  // columns, rather than starting a disconnected second image grid.
  document.querySelectorAll('.hs-more-portfolio').forEach(details=>{
    const first=details.previousElementSibling;
    const second=details.querySelector('[data-portfolio-gallery]');
    const summary=details.querySelector('summary');
    if(!first?.matches('[data-portfolio-gallery]')||!second||!summary)return;
    const nodes=[...second.children];const original=summary.textContent;
    const labels={hu:'Kevesebb kép',en:'Fewer images',de:'Weniger Bilder'};
    const sync=()=>{
      if(details.open){first.append(...nodes);details.classList.add('hs-expanded-inline');summary.textContent=labels[document.documentElement.lang]||labels.en;}
      else{second.append(...nodes);details.classList.remove('hs-expanded-inline');summary.textContent=original;}
    };
    details.addEventListener('toggle',sync);
    sync();
  });
  // Year groups and deep links remain available without a search UI.
  const archive=document.querySelector('#public-reference-catalog');
  if (archive) {
    const reveal=()=>{
      let id;try{id=decodeURIComponent(location.hash.slice(1));}catch{return;}
      if(!id)return;
      const target=document.getElementById(id);
      if(!target||!target.closest('#partner-references')&&!target.closest('#studio-history'))return;
      if(target.matches('details'))target.open=true;
      for(let node=target.parentElement;node;node=node.parentElement){if(node.matches('details'))node.open=true;}
      const year=target.closest('details[name=reference-year]');
      if(year){for(const node of document.querySelectorAll('details[name=reference-year]'))node.open=node===year;const select=document.querySelector('[data-reference-year-select]');if(select)select.value='#'+year.id;}
      const destination=target.matches('[data-reference-legacy]')?(target.closest('article')||target):target;
      requestAnimationFrame(()=>destination.scrollIntoView({block:'start'}));
    };
    const yearSelect=document.querySelector('[data-reference-year-select]');
    if(yearSelect)yearSelect.addEventListener('change',()=>{if(yearSelect.value&&location.hash!==yearSelect.value)location.hash=yearSelect.value;else reveal();});
    addEventListener('hashchange',reveal);
    document.addEventListener('click',e=>{
      const a=e.target.closest('a[href^="#"]');
      if(a&&a.hash===location.hash)reveal();
    });
    reveal();
  }
  // Explicit, local opt-in to a verified first-party external video player.
  // No remote thumbnail, preconnect, autoplay or iframe on page load.
  const approvedVideoIds=new Set(['nyKyRWrtn7Q','Fv3J_l8Mp_I','nuH93Lys9vo','gnuMDSWR_tg','RVE_xd3w85k','KsIfME9_Euw','KeLVKz1jmgg','5dO3g7lculM','5aL6x-ghEpI','GooCO3eKhGY','wsXrV4Qk3Gg','KctuwhkvE38','v_ZXeTURNFc','oIPHuW3RRTk','JYCrX-lnQ0Y']);
  document.querySelectorAll('[data-hs-video]').forEach(box=>{
    const id=box.dataset.hsVideo,open=box.querySelector('[data-hs-video-open]'),player=box.querySelector('[data-hs-video-player]'),close=box.querySelector('[data-hs-video-close]'),status=box.querySelector('[data-hs-video-status]');
    if(!approvedVideoIds.has(id)||!open||!player||!close||!status)return;
    open.addEventListener('click',()=>{
      if(document.body.dataset.hsMode!=='static-publication'){status.textContent=box.dataset.videoPreview;return;}
      if(player.querySelector('iframe'))return;
      const frame=document.createElement('iframe');frame.src='https://www.youtube-nocookie.com/embed/'+id+'?rel=0';frame.title=box.dataset.videoTitle;
      frame.referrerPolicy='strict-origin-when-cross-origin';frame.allow='encrypted-media; picture-in-picture; fullscreen';frame.allowFullscreen=true;
      player.append(frame);player.hidden=false;open.hidden=true;close.hidden=false;status.textContent='';close.focus({preventScroll:true});
    });
    close.addEventListener('click',()=>{player.replaceChildren();player.hidden=true;open.hidden=false;close.hidden=true;open.focus({preventScroll:true});});
  });
  // The homepage film uses the browser's own playback, sound and fullscreen
  // controls. Native preload=none avoids eager media transfer; the document
  // never starts playback or unmutes a visitor's video on its own.
  const heroFilm=document.querySelector('[data-hs-home-film] video');
  if(heroFilm){
    document.addEventListener('visibilitychange',()=>{if(document.hidden){heroFilm.pause();heroFilm.muted=true;}});
  }
  const form=document.querySelector('[data-hs-contact]');
  if (!form) return;
  const status=form.querySelector('[data-status]');
  const submit=form.querySelector('[type=submit]');
  const endpoint=form.dataset.endpoint || '';
  const locale=form.dataset.language;
  const allowed=new Set(['','portrait','brand','streaming','podcast','event','production','other']);
  const allowedGoals=new Set(['','goal-portrait','goal-brand','goal-event','goal-production','goal-podcast','goal-stream','goal-other']);
  const copy={
    hu:{review:'Az űrlap az előnézetben nem küld adatot. Kérjük, írjon közvetlenül e-mailt vagy hívjon bennünket.',verify:'Biztonsági ellenőrzés indítása',checking:'A biztonsági ellenőrzés folyamatban van.',ready:'Az ellenőrzés sikerült. Elküldheti a megkeresést.',sending:'Küldés…',sent:'Köszönjük. Megkeresését továbbítottuk a HIPStudio csapatának.',manual:'A küldés eredményét nem tudtuk megerősíteni. Kérjük, ne küldje el újra; érdeklődjön e-mailben vagy telefonon.',unavailable:'A megkeresést nem küldtük el. Az adatai megmaradtak; próbálja később, vagy írjon közvetlenül.',challenge:'A biztonsági ellenőrzés sikertelen. Kérjük, próbálja újra az ellenőrzést.',rate:'Túl sok próbálkozás. Kérjük, várjon, vagy lépjen kapcsolatba közvetlenül.',invalid:'Az adatok ellenőrzése sikertelen. Kérjük, ellenőrizze a mezőket.',fallback:'E-mailben lépek kapcsolatba',notice:'Az ellenőrzés elindításakor a Cloudflare biztonsági szolgáltatása töltődik be. Beküldéskor a Google Apps Script a megkeresést a HIPStudio két üzleti postafiókjába továbbítja; nem készül külön ügyfél-adatbázis vagy automatikus visszaigazolás.'},
    en:{review:'This preview does not send the form. Please email or call us directly.',verify:'Start security verification',checking:'Security verification is in progress.',ready:'Verification completed. You can send your enquiry.',sending:'Sending…',sent:'Thank you. Your enquiry has been sent to the HIPStudio team.',manual:'We could not confirm submission. Please do not resend; contact us by email or phone.',unavailable:'Your enquiry was not sent. Your entries are retained; try again later or contact us directly.',challenge:'Security verification failed. Please retry the verification.',rate:'Too many attempts. Please wait or contact us directly.',invalid:'Validation failed. Please check the fields.',fallback:'Contact us by email',notice:'Starting verification loads the Cloudflare security service. When you submit, Google Apps Script forwards the enquiry to two HIPStudio business inboxes; no separate customer database or automatic acknowledgement is created.'},
    de:{review:'In dieser Vorschau werden keine Formulardaten gesendet. Bitte kontaktieren Sie uns direkt per E-Mail oder telefonisch.',verify:'Sicherheitsprüfung starten',checking:'Die Sicherheitsprüfung läuft.',ready:'Die Prüfung war erfolgreich. Sie können Ihre Anfrage senden.',sending:'Wird gesendet…',sent:'Vielen Dank. Ihre Anfrage wurde an das HIPStudio-Team gesendet.',manual:'Wir konnten den Versand nicht bestätigen. Bitte senden Sie die Anfrage nicht erneut; kontaktieren Sie uns per E-Mail oder Telefon.',unavailable:'Ihre Anfrage wurde nicht gesendet. Ihre Angaben bleiben erhalten; versuchen Sie es später oder kontaktieren Sie uns direkt.',challenge:'Die Sicherheitsprüfung ist fehlgeschlagen. Bitte wiederholen Sie die Prüfung.',rate:'Zu viele Versuche. Bitte warten Sie oder kontaktieren Sie uns direkt.',invalid:'Die Prüfung der Angaben ist fehlgeschlagen. Bitte überprüfen Sie die Felder.',fallback:'Per E-Mail Kontakt aufnehmen',notice:'Beim Start der Sicherheitsprüfung wird der Sicherheitsdienst von Cloudflare geladen. Beim Absenden leitet Google Apps Script die Anfrage an zwei geschäftliche HIPStudio-Postfächer weiter; es gibt keine separate Kundendatenbank oder automatische Bestätigung.'}
  }[locale];
  const qs=new URLSearchParams(location.search);
  const legacy={photo:'other',broadcast:'streaming',video:'production',business:'other'};
  const preset=legacy[qs.get('service')]||qs.get('service');
  if(allowed.has(preset))form.elements.service.value=preset;
  const goalPreset=qs.get('goal'); if(goalPreset&&allowedGoals.has(goalPreset))form.elements.goal.value=goalPreset;
  let validEndpoint=false;
  try{const u=new URL(endpoint);validEndpoint=u.protocol==='https:'&&u.hostname.endsWith('.workers.dev')&&u.pathname==='/contact'&&!u.username&&!u.password&&!u.search&&!u.hash&&!u.port;}catch{}
  const sitekey=form.dataset.sitekey||'';
  const enabled=validEndpoint&&!!sitekey&&form.dataset.mode==='production';
  submit.disabled=true;
  if(!enabled){status.textContent=copy.review;form.addEventListener('submit',e=>e.preventDefault());return;}
  let requestId='',pending=false,terminal=false,token='',widget=null,loading=null;
  const verification=document.createElement('div'), challenge=document.createElement('div');
  const notice=document.createElement('p');notice.textContent=copy.notice;
  const verify=document.createElement('button');verify.type='button';verify.className='hs-button';verify.textContent=copy.verify;verify.setAttribute('data-hs-verify','');
  challenge.setAttribute('data-hs-turnstile','');
  const fallback=document.createElement('a');fallback.href='mailto:info@hipstudio.hu,banhalmi.norbert@hipstudio.hu';fallback.className='hs-button';fallback.textContent=copy.fallback;fallback.setAttribute('data-hs-manual-fallback','');
  verification.append(notice,verify,challenge,fallback);submit.before(verification);
  status.textContent=copy.verify;
  const clearChallenge=()=>{token='';submit.disabled=true;verify.disabled=terminal||pending;};
  function loadTurnstile(){
    if(window.turnstile?.render)return Promise.resolve(window.turnstile);
    if(loading)return loading;
    loading=new Promise((resolve,reject)=>{
      const script=document.createElement('script');script.src='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';script.async=true;script.defer=true;
      script.onload=()=>window.turnstile?.render?resolve(window.turnstile):(script.remove(),reject(Error('challenge')));
      script.onerror=()=>{script.remove();reject(Error('challenge'));};
      document.head.append(script);
    }).catch(e=>{loading=null;throw e;});
    return loading;
  }
  verify.addEventListener('click',async()=>{
    if(terminal||pending||verify.disabled)return;
    verify.disabled=true;clearChallenge();verify.disabled=true;status.textContent=copy.checking;
    try{
      const api=await loadTurnstile();
      const completed=value=>{if(terminal||pending)return;token=typeof value==='string'?value:'';submit.disabled=!token;verify.disabled=false;status.textContent=token?copy.ready:copy.challenge;};
      const failed=()=>{if(terminal||pending)return;clearChallenge();status.textContent=copy.challenge;};
      if(widget!=null){api.reset(widget);return;}
      widget=api.render(challenge,{sitekey,size:window.matchMedia('(max-width: 380px)').matches?'compact':'flexible',action:'hipstudio_contact',callback:completed,'expired-callback':failed,'error-callback':failed,'timeout-callback':failed});
    }catch{clearChallenge();status.textContent=copy.challenge;}
  });
  form.addEventListener('input',()=>{if(!pending&&!terminal)requestId='';});
  form.addEventListener('change',()=>{if(!pending&&!terminal)requestId='';});
  form.addEventListener('submit',async event=>{
    event.preventDefault();
    if(pending||terminal||!token||!form.reportValidity())return;
    const fd=new FormData(form),service=String(fd.get('service')||''),goal=String(fd.get('goal')||'');
    if(!allowed.has(service)||!allowedGoals.has(goal)||fd.get('website')){status.textContent=copy.invalid;return;}
    if(!requestId){if(!globalThis.crypto?.randomUUID){status.textContent=copy.unavailable;return;}requestId=crypto.randomUUID();}
    const payload={payload_version:'hipstudio-contact-v1',request_id:requestId,language:locale,name:String(fd.get('name')||'').trim(),email:String(fd.get('email')||'').trim(),company:String(fd.get('company')||'').trim(),phone:String(fd.get('phone')||'').trim(),service,goal,message:String(fd.get('message')||'').trim(),privacy_acknowledged:fd.get('privacy_acknowledged')==='on',website:'','cf-turnstile-response':token};
    pending=true;token='';submit.disabled=true;verify.disabled=true;form.setAttribute('aria-busy','true');status.textContent=copy.sending;
    const frozen=[...form.querySelectorAll('input,select,textarea')].filter(n=>!n.disabled);frozen.forEach(n=>n.disabled=true);
    try{
      const response=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'text/plain;charset=utf-8'},body:JSON.stringify(payload),credentials:'omit',cache:'no-store',redirect:'error',signal:AbortSignal.timeout(45000)});
      if(response.type==='opaque')throw Error('delivery');
      const result=await response.json();
      if(response.ok&&result.ok===true&&result.requestId===requestId.toLowerCase()&&result.notification==='sent'){terminal=true;status.textContent=copy.sent;form.reset();return;}
      if(result.ok===false&&response.status===400&&result.error==='challenge_failed'){status.textContent=copy.challenge;return;}
      if(result.ok===false&&response.status===429&&result.error==='rate_limited'){status.textContent=copy.rate;return;}
      if(result.ok===false&&response.status===503&&result.error==='unavailable'){status.textContent=copy.unavailable;return;}
      if(result.ok===false&&[400,413,415].includes(response.status)&&['submission_rejected','invalid_payload'].includes(result.error)){status.textContent=copy.invalid;return;}
      terminal=true;status.textContent=copy.manual;
    }catch{terminal=true;status.textContent=copy.manual;}
    finally{frozen.forEach(n=>n.disabled=false);pending=false;form.removeAttribute('aria-busy');clearChallenge();}
  });
})();
