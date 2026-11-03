# HIPStudio – Wix replacement and creative offer implementation brief
Date: 2026-11-03 | Status: implementation specification, not production approval

## Source hierarchy
1. Németh Tímea email "hipstudió szolgáltatások" (2026-02-14): confidently deliverable photography (CV/portrait, advertising, glamour/nude, real estate, events), event video, corporate PR films, short social videos, Prisma Pro-shot, podcast, marketing/PR and corporate marketing events/team-building.
2. Németh Tímea email "Hipstudió weboldalra" (2026-11-02), following discussion with András: multicamera live streaming, podcast recording, product video, concert audio recording, concert video, Hasselblad medium-format premium product photography.
3. Németh Tímea email "András flickr" (2026-11-02): https://www.flickr.com/photos/deakandras/; check which items are already on his website, avoid duplicate showcase.
4. Existing repository provenance and approved source inventories. Emails describe capabilities, NOT confirmed current public prices, client permissions, or individual delivery commitments.

## Product decision
Preserve HIPStudio as master brand, hipstudio.hu as canonical, and the three verified navigation pillars: Business / Creative / Experiences. Avoid rebuilding the static generator or discarding working multilingual, privacy, quote, schema and migration safeguards. Keep specialist service pages discoverable without exposing a 55-item navigation menu.

## Customer journey
Home: immediately answer who HIPStudio helps, what the three pillars solve, one primary brief CTA; short evidence strip and selected projects with verified rights. Navigation: Solutions, Creative, Business, Experiences, Work, About, Contact. Mobile navigation must be minimal.
Creative hub: clear six entry paths (Photography, Video, Live streaming, Podcast, Audio/Concert production, Marketing/PR); corporate event production may cross-link to Experiences. Show concrete deliverables, process, prerequisites and enquiry CTA.
Each service: customer need -> outcome/deliverables -> verifiable portfolio -> process -> CTA. No unsupported statistics or implied staff roles.

## Creative service mapping (source-backed)
- Multicamera live streaming: dedicated landing or clearly identified service entry.
- Podcast recording: studio/service offer, with location, format and production workflow only when verified.
- Product video: dedicated offer.
- Concert sound recording: distinguish multitrack capture/mix from concert video; verify precise scope.
- Concert video: separate landing or closely related video subpage, cross-linked to live streaming.
- Premium Hasselblad medium-format product photography: premium product-photo page, brand/model claim subject to equipment and production verification.
- Preserve previously supported CV/portrait, commercial, glamour/artistic nude, property, event photography; event/corporate/short-form/Prisma video; marketing/PR; corporate event and team-building capabilities. Treat adult imagery carefully, with age/consent and appropriate context.

## Reference governance
Inventory Flickr photos, existing Wix/media inventory and local repository gallery assets; detect exact and perceptual duplicates, classify by service and creator, collect asset-level license, model/property release, commercial use and attribution. Do not automatically hotlink Flickr, scrape or publish external images without verified permission. Curate 3-8 strong examples per offer instead of bulk galleries. Keep BANHALMI, HIPStudio and individual photographer credit/contracting relationships factually distinct.

## Technical implementation checklist
1. Inspect main HEAD, open PRs, content source, generator entrypoints, CSS and templates; create source-of-truth map before editing.
2. Audit existing Creative service records for exact matches/aliases; edit canonical records, not generated HTML or CSS overrides.
3. Produce HU/EN/DE copy and routes, unique intent, natural translations, canonical/hreflang/x-default, breadcrumb, accurate Service/Organization/Person/ImageObject JSON-LD and internal links.
4. Preserve review noindex. Do not set production gates or claim deployment readiness without explicit approval.
5. Verify quote workflow: HTTPS backend, spam controls, delivery to approved recipients, privacy notices, error/success states, no leakage, E2E tests.
6. Wix migration: enumerate every indexed URL, map to canonical equivalent with HTTP 301 (or approved 410), preserve query-independent routes, test loops and chains; migrate media off Wix before retiring subscription.
7. Run build:all, test:all, HTML, browser, Lighthouse, responsive screenshot review (320/390/768/1024/1440/1920), WCAG 2.2 AA checks, security headers, cache and 404 behavior.
8. Stage on isolated noindex URL; get content/media/legal approval; only then approve production deployment and DNS, verify live SHA, redirects, sitemap and GSC indexing.
9. Report verified vs blocked with source paths, commit SHA, tests and screenshots; never infer launch from merge.

## Release blockers and approvals
Legal controller, processor/hosting/retention facts; Business/Flúgos contracting boundaries; rights for new references; quote endpoint; current media dependencies; DNS/TLS/edge redirects; production signoff. Existing audit documents may be stale: re-verify actual current state rather than blindly trusting their dates.

## Acceptance criteria
A visitor can identify the relevant offer and submit a brief in <=3 purposeful steps; all six November additions are correctly represented in HU/EN/DE; no unsupported claims or duplicate showcased images; existing routes and business logic remain functional; staging passes visual, technical, search and privacy QA; no production or Wix change without explicit signoff.
