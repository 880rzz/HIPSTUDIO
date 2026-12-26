# HIPStudio external release runbook

This runbook covers the remaining checks that cannot be proven by repository CI alone.

## Final architecture

- `hipstudio.hu` is published from `880rzz/HIPSTUDIO` through GitHub Pages.
- The repository is the single source of truth for the HIPStudio site.
- No HIPStudio Vercel project is part of the target architecture.
- `flugos.hu` will use a separate Vercel project at the final cutover as the specialist Flúgos entry-domain layer.
- DNS, redirects and indexing are activated only after their release gates are green.

## 1. GitHub Pages review publication

Use the manual workflow `Publish HIPStudio review to GitHub Pages` on `main` before connecting `hipstudio.hu`.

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
7. Canonical URLs still point to `https://www.hipstudio.hu/...` as the future production origin.
8. A non-existent path has acceptable GitHub Pages 404 behaviour and does not masquerade as a valid page.

Do not connect the custom domain from the review workflow itself.

## 2. Quote backend delivery: exact source-backed behaviour

Source: `apps-script/HIPStudioQuoteRequest.gs`.

The Apps Script is email-only. It validates and routes the request, sends a structured internal notification, and sends a localized confirmation to the requester. It does not create or update a Google Sheet and does not use Script Properties for storage. The `setup()` function runs the routing self-test and verifies whether `info@hipstudio.hu` is available as a Gmail sender alias.

## 3. Quote E2E acceptance

The public GitHub Pages **review** build cannot be used for submission E2E because review mode intentionally removes the endpoint and disables submit. Use a controlled, temporary **production-mode candidate** generated from the exact release-candidate SHA instead. The candidate must not be indexed and must not replace the live Wix site.

Before testing:

1. Open the Apps Script project that owns the deployed web app.
2. Run `setup()` once if necessary.
3. Confirm `info@hipstudio.hu` is available as a Gmail Send-As alias if production mail should use that From address. If the alias is unavailable, the code intentionally falls back to the executing account as From while keeping Reply-To as `info@hipstudio.hu`.
4. Build the exact release-candidate SHA with `BUILD_MODE=production`, the approved `SITE_URL=https://www.hipstudio.hu`, and the production quote endpoint configured. Serve that artifact only in a controlled browser harness or temporary non-indexed preview environment. Do not use the review Pages artifact for this test.

Run one clearly labelled internal E2E submission from that controlled production-mode candidate. Use non-customer test data and explicitly state that it is a test.

Verify all of the following from the same request ID:

- browser receives `{ok:true, requestId:...}`;
- the internal notification contains the request ID, `page_url`, submitted brief and routing fields;
- the internal notification reaches the configured internal recipients;
- customer confirmation reaches the test mailbox;
- Reply-To is `info@hipstudio.hu`;
- From is `info@hipstudio.hu` only when the verified alias is available;
- routing remains an operational suggestion with human review, not an automated acceptance/rejection or price decision;
- no duplicate mail set is generated from one submission.

Only after this succeeds may the `quote-e2e` release gate be changed from blocked to ready.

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

## 6. HIPStudio production publication and cutover

Only after GitHub Pages review verification, quote E2E, rollback readiness and the relevant migration checks are green:

1. freeze the exact release-candidate SHA;
2. update release gates only with evidence for gates that actually passed;
3. generate the **production** artifact from that exact SHA using production mode and the final `https://www.hipstudio.hu` origin;
4. verify the production artifact locally/CI before deployment: no review bar, no `/HIPSTUDIO/` project-path rewrite, quote endpoint present as approved, production canonical/hreflang values correct, intended indexability correct for the cutover stage;
5. publish that exact production artifact to GitHub Pages **before** switching `hipstudio.hu` DNS/custom-domain traffic to it; never connect the domain to the stale review artifact;
6. verify the Pages deployment serves the production artifact and record the deployed SHA/artifact identity;
7. connect `hipstudio.hu` to GitHub Pages and apply the required DNS records;
8. verify HTTPS and canonical host;
9. verify HU/EN/DE production routes, assets, 404 behaviour, privacy and quote flow on the custom domain;
10. verify the deployed production content corresponds to the frozen release SHA;
11. only after the custom-domain live checks pass, allow production indexing and publish/verify the production sitemap;
12. if any critical acceptance check fails, execute the documented rollback path rather than patching production ad hoc.

The review artifact is never the custom-domain production artifact. A production build prepared locally is not deployed until the explicit production publication step succeeds.

Merge is not deploy. Deploy is not DNS. DNS is not indexing.

## Focus-site redirect inventory (2026-12-26, not activated)

The current focus candidate uses the 38 exact **HIPStudio** paths in `content/photography-focus-migrations.json`, not the earlier master-platform targets in the historical 29-path matrix. The 34 observed Google Search Console web landing paths (2025-08-29 through 2026-12-24) plus four earlier Wix inventory paths cover the 18 indexed URLs in the December 21 report. The fresh December 26 inspection returned 19 PASS and 19 NEUTRAL in the union. The December 24 Google sitemap was error-free. A fresh direct request on December 26 returned HTTP 200 for the sitemap index and both child maps (8 booking-service and 21 page URLs), with all 29 exactly matching the previous Wix inventory. Refresh again before launch because search data can lag. The review build emits a non-active candidate plan, not HTML redirects. The `/hu/` canonical route remains identity. All other targets exist as final localized review pages; related targets clarify discontinued or changed scope rather than promise obsolete offers. Booking and consultation paths need real booking/quote verification and owner approval.

GitHub Pages alone cannot create arbitrary server HTTP 301 responses. At the final explicitly approved cutover, use a verified redirect-capable edge or hosting integration for both HTTPS apex and www. `workers/hipstudio-legacy-redirects.mjs` is a **non-deployed** reference responder tested with the exact path map: normalized Unicode/percent encoding, safe trailing slashes, incoming query preservation, no replacement fragments, host/method allowlist, no self-redirects and no blanket fallback. Actual edge configuration and deployment remain separate actions. Run the entire map against the production host after domain move, with a real HTTP client: each redirect must be one 301 with correct Location and final 200 canonical target. Test query parameters, browser fragment inheritance, HTTPS and both hostnames. Verify robots, unique canonical/hreflang, sitemap, Search Console, and real forms/consent. If any gate fails, roll back to verified Wix and previous DNS/edge state. Do not activate from review or attach the domain before all gates and approvals pass.
