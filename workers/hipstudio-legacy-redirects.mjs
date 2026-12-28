/* Review-only reference implementation of a server-side redirect responder.
 * No deployed Worker, route binding or DNS change. Call only after explicit cutover approval.
 * Supply the reviewed mapping and verified production origin in the eventual host integration.
 */
export function normalizedLegacyPath(pathname) {
  try {
    if (/%(?:2f|5c)/i.test(pathname)||pathname.includes('\\')) return null;
    const value=decodeURIComponent(pathname).normalize('NFC');
    if (!value.startsWith('/')||value.startsWith('//')||value.includes('\\')||/[?#\u0000-\u001f]/u.test(value)||/(?:^|\/)\.\.?(?:\/|$)/u.test(value))return null;
    return value==='/'?'/':value.replace(/\/$/,'');
  } catch { return null; }
}
export function legacyRedirectResponse(request,plan,{activationApproved=false,bookingVerified=false}={}) {
  if(!activationApproved||!['GET','HEAD'].includes(request.method))return null;
  const url=new URL(request.url);
  if(!['www.hipstudio.hu','hipstudio.hu'].includes(url.hostname))return null;
  if(plan.status!=='REVIEW_NOT_ACTIVE'||plan.canonicalOrigin!=='https://www.hipstudio.hu')throw Error('Unexpected redirect plan');
  const key=normalizedLegacyPath(url.pathname);
  const row=plan.routes.find(r=>normalizedLegacyPath(r.from)===key&&key!==null);
  if(!row||row.relation==='external_art_handoff'||row.activationHold==="VERIFY_BOOKING_FLOW"&&!bookingVerified)return null;
  const target=new URL(row.to,plan.canonicalOrigin);
  if(target.origin!==plan.canonicalOrigin||target.hash||target.search||!target.pathname.startsWith('/hu/'))throw Error('Invalid target');
  if(url.origin===target.origin&&url.pathname===target.pathname)return null;
  // Do not add a fragment: HTTP has no incoming fragment; user agents inherit it
  // when the Location header has none. Preserve incoming query parameters verbatim.
  return new Response(null,{status:301,headers:{Location:target.href+url.search,'Cache-Control':'no-store'}});
}
