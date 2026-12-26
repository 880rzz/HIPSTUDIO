# HIPStudio external release runbook

This runbook covers the remaining checks that cannot be proven by repository CI alone.

## Final architecture

- Target: publish `hipstudio.hu` from `880rzz/HIPSTUDIO` through GitHub Pages and a verified redirect-capable integration. The live custom domain remains on Wix today; GitHub Pages serves review only.
- The repository is the single source of truth for the HIPStudio site.
- No HIPStudio Vercel project is part of the target architecture.
- `flugos.hu` will use a separate Vercel project at the final cutover as the specialist Flúgos entry-domain layer.
- DNS, redirects and indexing are activated only after their release gates are green.

## 1. GitHub Pages review publication

The current `HIPStudio GitHub Pages preview` workflow publishes the review build from verified main pushes (and supports manual dispatch). It does not publish to the custom domain.

The review workflow is intentionally fail-safe:

- review build only;
- `noindex,nofollow`;
- quote submission disabled;
- temporary `/HIPSTUDIO/` project-path asset and navigation rewrite;
- root entry point included;
- refuses deployment when a custom GitHub Pages domain is already active;
- may enable GitHub Pages when the repository has not been configured yet.

Verify on the published review URL:

1. `/HIPSTUDIO/` opens successfully and enters the Hungarian site.
2. HU/EN/DE navigation works.
3. CSS, JS and local images return successfully under the project path.
4. Quote pages open but cannot submit in review mode.
5. Privacy pages render correctly in HU/EN/DE.
6. Robots/meta remain `noindex,nofollow`.
7. Review canonical/hreflang point to `https://880rzz.github.io/HIPSTUDIO/...`, the actual preview origin. The private candidate uses the exact future production origin `https://www.hipstudio.hu/...` without the project-path prefix.
8. A non-existent path has acceptable GitHub Pages 404 behaviour and does not masquerade as a valid page.

Do not connect the custom domain from the review workflow itself.

## 2. Current focus contact backend

Source: `apps-script/HIPStudioContact.gs`, `workers/hipstudio-contact-gateway.mjs`, and `workers/README-HIPStudio-contact.md`. The current disabled focus form is designed to use a signed dedicated HIPStudio gateway; it must not expose the private Apps Script backend URL directly in browser HTML, copy BANHALMI credentials or use the historical quote workflow. The signed request has a short validity window, throttles and an idempotency ledger. The owner previously declined additional CAPTCHA. The gateway secret and ledger key remain in their private stores. The actual sender alias, recipients, deployment, processor arrangements and retention policy still require evidence. The backend fails closed if the configured sender alias is not verified; no silent change of From identity is accepted.

## 3. Private future-host release candidate (local/CI only)

Run `npm run build:focus:candidate` and `npm run test:focus:candidate`. The separate `dist-focus-candidate` output uses the exact 45 current localized routes, root-path assets and production canonical origin. It has no CNAME/publication marker, noindex on every HTML page, an empty sitemap, robots Disallow, disabled form, no real endpoint or active analytics, and no redirects. Its build refuses live endpoint or release configuration. It is not a Pages artifact and cannot be deployed by the current production preparer.

The browser harness runs without network: it intercepts the future host, injects only a fake endpoint in the in-memory response, tests the actual form and privacy acknowledgement across HU/EN/DE, handles sent/pending/manual/unavailable outcomes and same request id retries, and does not send actual email or analytics. This is not a real delivery test.

Before an externally authorized controlled delivery, verify the current gateway/Apps Script deployment from the approved account, `info@hipstudio.hu` Send-As and intended internal recipient, signing configuration, controller/processor and retention details; use non-customer test data. Verify same request id, success/notification status, owner notification and customer confirmation, verified From and Reply-To, no duplicate mail, no sensitive brief in the automatic confirmation, and failure cases. Only evidence of actual delivery may resolve that external gate. Do not trigger it from the candidate command or review workflow.

## 4. Flúgos URL inventory

Do not activate `flugos.hu` redirects or its separate Vercel project until the remaining legacy URL inventory is authoritative enough to classify every known path.

For each legacy URL choose exactly one behaviour:

- preserve as historical/archive content;
- permanent redirect to a genuinely equivalent HIPStudio destination;
- 410 only for content that is intentionally removed and has no useful replacement.

Do not blanket-redirect historical Flúgos material to a current sales page.

## 5. Rollback readiness

Rollback is a hard precondition for custom-domain cutover, not a post-launch note.

Ownership:

- repository/build rollback owner: repository maintainer;
- GitHub Pages/custom-domain rollback owner: infrastructure owner;
- DNS rollback owner: domain/DNS owner;
- Wix fallback owner: Wix site owner until the Wix site is intentionally retired.

Before production cutover, record and verify all of the following:

1. exact release-candidate commit SHA and exact last-known-good commit SHA;
2. a reproducible production build command for both SHAs;
3. the GitHub Pages deployment method for the last-known-good artifact;
4. the current pre-cutover DNS records/TTL values and the records required to restore the previous hosting state;
5. confirmation that the Wix site remains intact and publishable until the post-cutover acceptance window closes;
6. a rollback test in a non-destructive environment proving that the last-known-good SHA can be rebuilt and served successfully;
7. a named decision owner who can order rollback if HTTPS, canonical host, quote flow, privacy, core navigation or critical SEO checks fail.

The `hosting-headers` and `dns-cutover` gates must remain blocked until this checklist is documented and the last-known-good recovery path is verified.

Authoritative DNS is currently managed through Wix. No HIPStudio zone has been established in the connected edge account. Before an approved move, choose and verify the dedicated redirect-capable hostname/edge architecture and its cost/plan requirements; do not activate a paid plan or change nameservers as part of this candidate. Privately inventory the complete authoritative zone and rollback records (including TTLs, verification records, mail MX, SPF, DKIM and DMARC). Preserve mail independently from the website, re-evaluate SPF authorization semantics if A/MX-based directives are affected by the new web host, and verify inbound/outbound delivery and the approved sender alias after DNS changes. Do not copy actual DNS record values, tokens or secrets into this public repository.

## 6. HIPStudio production publication and cutover — still blocked

The current focus generator deliberately rejects production. The historical manual `Publish HIPStudio production to GitHub Pages` workflow and validator still expect the old quote backend; they are not the approved final publication path. The current production preparer rejects both review and candidate builds and requires explicit production and indexing evidence. Do not dispatch that workflow or attach a custom domain to try to bypass the block.

The next separate external release step must first verify the private candidate, actual signed form gateway and legal/processor information, all relevant legacy and booking replacement routes, existing origin fallback, rollback, and hosting headers. Establish an approved mechanism to stage and test the exact root-path artifact without exposing an indexable site or attaching the domain to review content. A subsequent explicitly approved production implementation must keep endpoint and analytics separately gated, and keep indexing off until the exact custom-domain live checks pass. GitHub Pages custom domain configuration and production artifact ordering must be reconciled in that implementation; the old workflow's requirement to have a custom domain attached before deployment is not authority to change DNS early.

For the approved cutover, freeze the exact SHA/artifact, capture the existing Wix/DNS/edge configuration and rollback path, verify the staged site and redirect integration, then switch only after explicit approval. Test HTTPS/apex and www, actual HTTP 301 and final 200, canonical/hreflang, local assets, form delivery and consent. Only then authorize indexing, publish a valid production sitemap and verify Search Console. On any critical failure, restore the reviewed Wix/DNS state. No production authorization is inferred from successful candidate tests or merging code.

Merge is not deploy. Deploy is not DNS. DNS is not indexing.

## Focus-site redirect inventory (2026-12-26, not activated)

The current focus candidate uses the 38 exact **HIPStudio** paths in `content/photography-focus-migrations.json`, not the earlier master-platform targets in the historical 29-path matrix. The 34 observed Google Search Console web landing paths (2025-08-29 through 2026-12-24) plus four earlier Wix inventory paths cover the 18 indexed URLs in the December 21 report. The fresh December 26 inspection returned 19 PASS and 19 NEUTRAL in the union. The December 24 Google sitemap was error-free. A fresh direct request on December 26 returned HTTP 200 for the sitemap index and both child maps (8 booking-service and 21 page URLs), with all 29 exactly matching the previous Wix inventory. Refresh again before launch because search data can lag. The review build emits a non-active candidate plan, not HTML redirects. The `/hu/` canonical route remains identity. All other targets exist as final localized review pages; related targets clarify discontinued or changed scope rather than promise obsolete offers. All eight Wix service-booking paths, the old price/booking hub, and its historical package subpath (10 paths) remain held until the actual booking/inquiry replacement is verified and the owner explicitly approves it. A related service page is not proof of an equivalent booking flow. Former catering/webdesign and the unknown gyerekiatora path are related, reviewed intent only, with no current service promise or SEO equivalence claim.

GitHub Pages alone cannot create arbitrary server HTTP 301 responses. At the final explicitly approved cutover, use a verified redirect-capable edge or hosting integration for both HTTPS apex and www. `workers/hipstudio-legacy-redirects.mjs` is a **non-deployed** reference responder tested with the exact path map: normalized Unicode/percent encoding, safe trailing slashes, incoming query preservation, no replacement fragments, host/method allowlist, no self-redirects and no blanket fallback. The host-neutral `workers/hipstudio-legacy-host-adapter.mjs` adapter additionally requires explicit existing-origin fallback verification before any redirect and delegates held/unknown/disabled requests to that origin. The test uses a mock origin only; an installed adapter and actual Wix fallback are not verified. A no-redirect response is not proof of preserved old-origin service after a DNS move. The entire cutover is blocked unless the old-origin fallback is proven and all booking replacement and approval requirements are met. Actual edge configuration and deployment remain separate actions. Run the entire map against the production host after domain move, with a real HTTP client: each redirect must be one 301 with correct Location and final 200 canonical target. Test query parameters, browser fragment inheritance, HTTPS and both hostnames. Verify robots, unique canonical/hreflang, sitemap, Search Console, and real forms/consent. If any gate fails, roll back to verified Wix and previous DNS/edge state. Do not activate from review or attach the domain before all gates and approvals pass.
