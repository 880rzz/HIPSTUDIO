/* HIPStudio-only GA4, basic consent mode. No tag or analytics network request before opt-in. */
(() => {
 'use strict';
 const id='G-S8Y4R4RXVM';
 const root=document.body;
 const production=root?.dataset.hsMode==='static-publication' &&
   location.protocol==='https:' && location.hostname==='www.hipstudio.hu';
 const panel=document.querySelector('[data-hs-analytics-consent]');
 const open=document.querySelector('[data-hs-analytics-open]');
 if(!panel||!open)return;
 if(!production){open.hidden=true;panel.hidden=true;return;}
 const key='hipstudio.analytics.choice.v2';
 const SERVICES=new Map([["/hu/portrefotozas/","portrait"],["/en/portrait-photography/","portrait"],["/de/portraetfotografie/","portrait"],["/hu/brandfotozas/","brand"],["/en/brand-photography/","brand"],["/de/brandfotografie/","brand"],["/hu/rendezvenyfotozas/","event"],["/en/event-photography/","event"],["/de/eventfotografie/","event"],["/hu/fotoprodukcio/","production"],["/en/photo-production/","production"],["/de/fotoproduktion/","production"],["/hu/podcast-keszites/","podcast"],["/en/podcast-production/","podcast"],["/de/podcast-produktion/","podcast"],["/hu/streaming/","stream"],["/en/live-streaming/","stream"],["/de/livestreaming/","stream"]]);
 const CONTACTS=new Set(["/hu/kapcsolat/","/en/contact/","/de/kontakt/"]);
 const GALLERIES=new Set(['portrait','brand','event']);
 const VIDEOS=new Set(["nyKyRWrtn7Q","Fv3J_l8Mp_I","nuH93Lys9vo","gnuMDSWR_tg","RVE_xd3w85k","KsIfME9_Euw","KeLVKz1jmgg","5dO3g7lculM","5aL6x-ghEpI","GooCO3eKhGY","wsXrV4Qk3Gg","KctuwhkvE38","v_ZXeTURNFc","oIPHuW3RRTk","JYCrX-lnQ0Y"]);
 const disable='ga-disable-'+id;
 const denied={analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'};
 const granted={...denied,analytics_storage:'granted'};
 const setChoice=value=>{try{localStorage.setItem(key,value);return true;}catch{return false;}};
 const getChoice=()=>{try{return localStorage.getItem(key);}catch{return null;}};
 const cleanPage=location.origin+location.pathname;
 // URL query strings are never sent to Analytics. Do not initialize the tag on any
 // query-bearing URL or unknown fragment, even if a stored grant exists.
 const safeHash=!location.hash||(/^#[A-Za-z0-9_-]+$/.test(location.hash)&&!!document.getElementById(location.hash.slice(1)));
 const safePage=!location.search&&safeHash;
 let loaded=false,reopened=false;
 window[disable]=true;
 function gtag(){(window.dataLayer=window.dataLayer||[]).push(arguments);}
 function closePanel(){
   panel.hidden=true;open.setAttribute('aria-expanded','false');
   if(reopened)open.focus();reopened=false;
 }
 function showPanel(fromPreference=false){
   reopened=fromPreference;panel.hidden=false;open.setAttribute('aria-expanded','true');
   if(fromPreference)panel.querySelector('[data-hs-analytics-reject]')?.focus();
 }
 function referrerOrigin(){
   try{
     if(!document.referrer)return '';
     const ref=new URL(document.referrer);
     return ['http:','https:'].includes(ref.protocol)&&ref.origin!==location.origin?ref.origin+'/':'';
   }catch{return '';}
 }
 function eraseAnalyticsCookies(){
   for(const name of document.cookie.split(';').map(x=>x.trim().split('=')[0]).filter(n=>n==='_ga'||n.startsWith('_ga_')||n==='_gid'||n==='_gat'||n.startsWith('_gat_'))){
     document.cookie=name+'=; Max-Age=0; Path=/; SameSite=Lax; Secure';
     document.cookie=name+'=; Max-Age=0; Path=/; Domain=.hipstudio.hu; SameSite=Lax; Secure';
   }
 }
 function loadOnce(){
   if(loaded||!safePage)return;
   loaded=true;window[disable]=false;
   // The original HIPStudio stream was independently verified; enhanced measurement
   // is disabled at the source. Explicit, enumerated clicks below do not collect raw URLs or text.
   const safeRef=referrerOrigin();
   const config={send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false,cookie_domain:'www.hipstudio.hu',cookie_flags:'SameSite=Lax;Secure',cookie_expires:15552000,cookie_update:false,page_location:cleanPage,page_referrer:safeRef,page_title:document.title};
   gtag('consent','default',denied);
   gtag('consent','update',granted);
   gtag('set',{page_location:cleanPage,page_referrer:safeRef,page_title:document.title,allow_google_signals:false,allow_ad_personalization_signals:false});
   gtag('js',new Date());
   gtag('config',id,config);
   gtag('event','page_view',{send_to:id,page_location:cleanPage,page_referrer:safeRef,page_title:document.title});
   const script=document.createElement('script');script.async=true;script.referrerPolicy='no-referrer';
   script.src='https://www.googletagmanager.com/gtag/js?id='+id;script.dataset.hsAnalyticsTag='true';document.head.appendChild(script);
 }
 function accept(){
   setChoice('accept');loadOnce();closePanel();
 }
 function reject(){
   setChoice('reject');
   // The ga-disable flag is checked before a Google tag attempts cookie or data
   // transmission. Reload only an already activated document to remove all
   // third-party runtime listeners; never send a consent-denial ping.
   window[disable]=true;eraseAnalyticsCookies();closePanel();
   if(loaded)location.reload();
 }
 // Approved first-party interactions only, with a closed vocabulary of values.
 function emit(name,params){
   if(!loaded||window[disable]||!safePage)return;
   gtag('event',name,{send_to:id,page_location:cleanPage,...params});
 }
 document.addEventListener('click',event=>{
   if(!event.isTrusted||!loaded||window[disable])return;
   const node=event.target instanceof Element?event.target:null;if(!node)return;
   const videoButton=node.closest('[data-hs-video-open]');
   if(videoButton){
     const video=videoButton.closest('[data-hs-video]')?.dataset.hsVideo;
     if(VIDEOS.has(video))emit('video_activation',{video_code:video});
     return;
   }
   const gallerySummary=node.closest('[data-reference-gallery]>summary');
   if(gallerySummary){
     const gallery=gallerySummary.parentElement;
     const code=gallery.dataset.referenceGallery;
     if(!gallery.open&&GALLERIES.has(code))emit('gallery_open',{gallery_type:code});
     return;
   }
   const anchor=node.closest('a[href]');
   if(!anchor)return;
   let url;try{url=new URL(anchor.getAttribute('href'),location.origin);}catch{return;}
   if(url.origin!==location.origin)return;
   if(CONTACTS.has(url.pathname)&&url.hash==='#request'){
     const placement=anchor.matches('#decision a.hs-button')?'home_action':anchor.matches('.hs-direct-form-link')?'floating_contact':null;
     if(placement)emit('quote_cta_click',{placement});
     return;
   }
   const service=SERVICES.get(url.pathname);
   if(service)emit('service_navigation',{destination:service});
 },true);
 open.hidden=false;open.setAttribute('aria-expanded','false');
 open.addEventListener('click',()=>showPanel(true));
 panel.querySelector('[data-hs-analytics-accept]')?.addEventListener('click',accept);
 panel.querySelector('[data-hs-analytics-reject]')?.addEventListener('click',reject);
 window.addEventListener('storage',event=>{
   if(event.key===key&&(event.newValue!=='accept')){
     window[disable]=true;eraseAnalyticsCookies();
     if(loaded)location.reload();
     else if(event.newValue==='reject')closePanel();else showPanel();
   }
 });
 const choice=getChoice();
 if(choice==='accept'){loadOnce();closePanel();}
 else if(choice==='reject'){eraseAnalyticsCookies();closePanel();}
 else showPanel();
})();
