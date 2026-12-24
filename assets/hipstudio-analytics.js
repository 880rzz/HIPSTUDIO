/* HIPStudio-only GA4. Review and noncanonical hosts never request analytics. */
(() => {
 const id='G-S8Y4R4RXVM';
 const root=document.body;
 const production=root?.dataset.hsMode==='production' &&
   (location.hostname==='www.hipstudio.hu'||location.hostname==='hipstudio.hu');
 const panel=document.querySelector('[data-hs-analytics-consent]');
 const open=document.querySelector('[data-hs-analytics-open]');
 if(!panel||!open)return;
 if(!production){open.hidden=true;panel.hidden=true;return;}
 const key='hipstudio.analytics.choice.v1';
 let loaded=false;
 const setChoice=value=>{try{localStorage.setItem(key,value);}catch{}};
 const getChoice=()=>{try{return localStorage.getItem(key);}catch{return null;}};
 const state={analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'};
 function gtag(){(window.dataLayer=window.dataLayer||[]).push(arguments);}
 function accept(){
   setChoice('accept');window['ga-disable-'+id]=false;
   if(!loaded){
     loaded=true;gtag('consent','default',state);gtag('consent','update',{...state,analytics_storage:'granted'});
     gtag('js',new Date());
     gtag('config',id,{send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false,anonymize_ip:true,page_location:location.origin+location.pathname,page_referrer:'',page_title:document.title});
     const script=document.createElement('script');script.async=true;script.src='https://www.googletagmanager.com/gtag/js?id='+id;document.head.appendChild(script);
     gtag('event','page_view',{page_location:location.origin+location.pathname,page_referrer:'',page_title:document.title});
   }else gtag('consent','update',{...state,analytics_storage:'granted'});
   panel.hidden=true;
 }
 function reject(){
   setChoice('reject');window['ga-disable-'+id]=true;
   if(loaded)gtag('consent','update',state);
   for(const name of document.cookie.split(';').map(x=>x.trim().split('=')[0]).filter(n=>n==='_ga'||n.startsWith('_ga_'))){
     document.cookie=name+'=; Max-Age=0; Path=/; SameSite=Lax';
     document.cookie=name+'=; Max-Age=0; Path=/; Domain=.hipstudio.hu; SameSite=Lax';
   }
   panel.hidden=true;
 }
 open.hidden=false;open.addEventListener('click',()=>{panel.hidden=false;panel.querySelector('[data-hs-analytics-reject]')?.focus();});
 panel.querySelector('[data-hs-analytics-accept]')?.addEventListener('click',accept);
 panel.querySelector('[data-hs-analytics-reject]')?.addEventListener('click',reject);
 if(getChoice()==='accept')accept();else if(getChoice()==='reject')reject();else panel.hidden=false;
})();
