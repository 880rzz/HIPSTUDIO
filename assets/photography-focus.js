/* HIPStudio photography review shell. No external runtime requests in review. */
(() => {
  const menu = document.querySelector('#hs-menu');
  const toggle = document.querySelector('[data-hs-menu-open]');
  if (menu && toggle) {
    const folds=[...menu.querySelectorAll('details[data-menu-fold]')];
    const resetFolds=()=>folds.forEach(fold=>{fold.open=false;});
    // Native named details already form an exclusive group; explicitly support
    // browsers without name grouping while keeping native keyboard operation.
    folds.forEach(fold=>fold.addEventListener('toggle',()=>{
      if(fold.open)folds.forEach(other=>{if(other!==fold)other.open=false;});
    }));
    toggle.addEventListener('click', () => {
      if (typeof menu.showModal !== 'function') { const home = toggle.closest('header')?.querySelector('.hs-brand'); if (home) location.href = home.href + '#services'; return; }
      resetFolds(); menu.showModal(); toggle.setAttribute('aria-expanded','true');
      menu.querySelector('[data-hs-menu-close]')?.focus();
    });
    menu.querySelector('[data-hs-menu-close]')?.addEventListener('click', () => menu.close());
    menu.addEventListener('click', event => { if (event.target === menu) menu.close(); });
    menu.addEventListener('close', () => { resetFolds(); toggle.setAttribute('aria-expanded','false'); toggle.focus({preventScroll:true}); });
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
    panel.querySelector('a[href="#request"]')?.addEventListener('click',()=>setContactOpen(false));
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
  const approvedVideoIds=new Set(['gnuMDSWR_tg','RVE_xd3w85k','KsIfME9_Euw','KeLVKz1jmgg','5dO3g7lculM','5aL6x-ghEpI']);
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
  const form=document.querySelector('[data-hs-contact]');
  if (!form) return;
  const status=form.querySelector('[data-status]');
  const submit=form.querySelector('[type=submit]');
  const endpoint=form.dataset.endpoint || '';
  const locale=form.dataset.language;
  const allowed=new Set(['portrait','brand','streaming','podcast','event','production','other']);
  const copy={
    hu:{review:'Az űrlap az előnézetben nem küld adatot. Kérjük, írjon közvetlenül e-mailt vagy hívjon bennünket.',sending:'Küldés…',sent:'Köszönjük. A megkeresést rögzítettük és a visszaigazolást továbbítottuk.',pending:'A megkeresést rögzítettük, de az e-mailes visszaigazolás még függőben van. Ne küldje el újra.',manual:'A kézbesítés eredménye nem ellenőrizhető. Kérjük, ne küldje el újra; írjon közvetlenül vagy hívjon bennünket.',error:'A küldést nem sikerült igazolni. Az adatai megmaradtak. Próbálkozzon újra, vagy írjon közvetlenül e-mailt.'},
    en:{review:'This preview does not send the form. Please email or call us directly.',sending:'Sending…',sent:'Thank you. Your enquiry has been recorded and the confirmation sent.',pending:'Your enquiry is recorded, but email confirmation is still pending. Please do not resend it.',manual:'Delivery could not be confirmed. Please do not submit again; email or call us directly.',error:'Delivery could not be verified. Your entries are retained. Try again or email us directly.'},
    de:{review:'In dieser Vorschau werden keine Formulardaten gesendet. Bitte kontaktieren Sie uns direkt per E-Mail oder telefonisch.',sending:'Wird gesendet…',sent:'Vielen Dank. Ihre Anfrage wurde erfasst und die Bestätigung versendet.',pending:'Ihre Anfrage wurde erfasst, die E-Mail-Bestätigung steht noch aus. Bitte senden Sie sie nicht erneut.',manual:'Die Zustellung konnte nicht bestätigt werden. Bitte senden Sie die Anfrage nicht erneut; schreiben Sie uns direkt oder rufen Sie an.',error:'Der Versand konnte nicht bestätigt werden. Ihre Eingaben bleiben erhalten. Versuchen Sie es erneut oder schreiben Sie uns direkt.'}
  }[locale];
  const qs=new URLSearchParams(location.search);
  const legacy={photo:'other',broadcast:'streaming',video:'production',business:'other'};
  const preset=legacy[qs.get('service')]||qs.get('service');
  if(allowed.has(preset))form.elements.service.value=preset;
  const goalPreset=qs.get('goal'); if(goalPreset&&[...form.elements.goal.options].some(o=>o.value===goalPreset))form.elements.goal.value=goalPreset;
  let requestId='',pending=false,accepted=false;
  const enabled=endpoint.startsWith('https://') && form.dataset.mode==='production';
  submit.disabled=!enabled;
  if(!enabled)status.textContent=copy.review;
  form.addEventListener('submit',async event=>{
    event.preventDefault();
    if(!enabled){status.textContent=copy.review;return;}
    if(pending||accepted||!form.reportValidity())return;
    const fd=new FormData(form);
    const service=String(fd.get('service')||'');
    if(service&&!allowed.has(service))return;
    if(fd.get('website'))return;
    if(!requestId){if(!globalThis.crypto?.randomUUID){status.textContent=copy.error;return;}requestId=crypto.randomUUID();}
    const goal=form.elements.goal.selectedOptions[0]; const goalText=goal?.value?goal.textContent.trim():''; const brief=String(fd.get('message')||'').trim();
    const payload={payload_version:'hipstudio-contact-v1',request_id:requestId,language:locale,name:String(fd.get('name')||'').trim(),email:String(fd.get('email')||'').trim(),company:String(fd.get('company')||'').trim(),phone:String(fd.get('phone')||'').trim(),service,message:goalText?goalText+'\n\n'+brief:brief,privacy_acknowledged:fd.get('privacy_acknowledged')==='on',website:''};
    pending=true;submit.disabled=true;form.setAttribute('aria-busy','true');status.textContent=copy.sending;
    try{
      const response=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'text/plain;charset=utf-8'},body:JSON.stringify(payload),credentials:'omit'});
      if(response.type==='opaque')throw Error('delivery');
      const result=await response.json();
      if(result.error==='pending_manual_check'){accepted=true;status.textContent=copy.manual;return;}
      if(!response.ok)throw Error('delivery');
      if(result.ok!==true||result.requestId!==requestId||!['sent','pending'].includes(result.notification))throw Error('unverified');
      accepted=true;status.textContent=result.notification==='sent'?copy.sent:copy.pending;
      form.reset();
    }catch{status.textContent=copy.error;}
    finally{pending=false;form.removeAttribute('aria-busy');submit.disabled=accepted;}
  });
})();
