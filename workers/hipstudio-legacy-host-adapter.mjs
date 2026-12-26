/* Host-neutral adapter, only for local integration tests until separately approved.
 * No Worker entrypoint, routes, DNS, binding, upstream or deployment configuration.
 * Unknown/held/disabled requests preserve the caller's existing origin handling.
 */
import {legacyRedirectResponse} from './hipstudio-legacy-redirects.mjs';

export function createLegacyHostHandler({plan,originHandler,activationApproved=false,originFallbackVerified=false,bookingVerified=false}) {
  if(typeof originHandler!=='function')throw new Error('An existing origin handler is required');
  if(typeof activationApproved!=='boolean'||typeof originFallbackVerified!=='boolean'||typeof bookingVerified!=='boolean')throw new Error('Explicit boolean release flags required');
  return async request=>{
    const redirect=legacyRedirectResponse(request,plan,{activationApproved:activationApproved&&originFallbackVerified,bookingVerified});
    return redirect ?? await originHandler(request);
  };
}
