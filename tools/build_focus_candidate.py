# coding: utf-8
"""Build a non-deployable, non-indexable HIPStudio candidate at the future host.

The approved focus generator remains review-only. This command builds that exact
source at the final root-path origin, verifies its unchanged review gates, then
copies and explicitly marks a separate local candidate. It never uses live
secrets, deploys, changes DNS or enables production indexing.
"""
from pathlib import Path
import json
import os
import shutil
import subprocess
import tempfile

R = Path(__file__).resolve().parents[1]
D = R / 'dist-platform'
DST = R / 'dist-focus-candidate'
ORIGIN = 'https://www.hipstudio.hu'
BLOCKED_ENV = (
    'QUOTE_FORM_ENDPOINT', 'HIP_CONTACT_ENDPOINT', 'HIP_CONTACT_BACKEND',
    'HIP_CONTACT_SIGNING_KEY', 'HIP_CONTACT_ENABLED', 'PLATFORM_PUBLICATION_APPROVED',
    'PRODUCTION_CUTOVER_APPROVED', 'HIPSTUDIO_INDEXING_APPROVED',
    'HIPSTUDIO_LEGACY_REDIRECT_ENABLED',
)
if os.environ.get('BUILD_MODE', 'candidate') != 'candidate':
    raise SystemExit('Candidate build requires BUILD_MODE=candidate (or unset).')
if os.environ.get('PLATFORM_URL', ORIGIN).rstrip('/') != ORIGIN:
    raise SystemExit('Candidate requires the exact future canonical origin.')
if any(os.environ.get(key) for key in BLOCKED_ENV):
    raise SystemExit('Candidate refuses live configuration or publication approvals.')

env = dict(os.environ, BUILD_MODE='review', PLATFORM_URL=ORIGIN, QUOTE_REQUEST_BASE_URL=ORIGIN)
with tempfile.TemporaryDirectory(prefix='.focus-candidate-', dir=R) as tmp_name:
    tmp = Path(tmp_name)
    previous = tmp / 'previous-platform'
    staged = tmp / 'candidate'
    # Preserve the caller's previous preview artifact, even if a build fails.
    if D.exists():
        D.rename(previous)
    try:
        subprocess.run(['npm', 'run', 'build:focus'], cwd=R, env=env, check=True)
        subprocess.run(['npm', 'run', 'test:focus'], cwd=R, env=env, check=True)
        shutil.copytree(D, staged)
    finally:
        if D.exists():
            shutil.rmtree(D)
        if previous.exists():
            previous.rename(D)
    manifest_path = staged / 'platform-build.json'
    m = json.loads(manifest_path.read_text(encoding='utf-8'))
    f = m['photographyFocus']
    if (m['mode'], f['mode'], m['base']) != ('review', 'review', ORIGIN) or any(
        f[k] for k in ('publicationApproved', 'contactEndpointConfigured', 'analyticsConfigured')
    ):
        raise SystemExit('Candidate refuses non-review source or active integration.')
    if len(f['primaryRoutes']) != 45:
        raise SystemExit('Candidate route inventory changed; audit before build.')
    for route in f['primaryRoutes']:
        p = staged / route.strip('/') / 'index.html'
        html = p.read_text(encoding='utf-8')
        if ('content="noindex,nofollow"' not in html or
            f'href="{ORIGIN}{route}"' not in html or
            'data-hs-mode="review"' not in html or '/HIPSTUDIO/' in html):
            raise SystemExit('Candidate primary route failed review boundary: ' + route)
        html = html.replace('data-hs-mode="review"', 'data-hs-mode="candidate"')
        html = html.replace('data-mode="review" data-endpoint=""', 'data-mode="candidate" data-endpoint=""')
        p.write_text(html, encoding='utf-8')
    # No redirect is activated here: a future edge must return real HTTP 301.
    (staged / 'index.html').write_text(
        '<!doctype html><html lang="hu"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="robots" content="noindex,nofollow"><link rel="canonical" '
        'href="https://www.hipstudio.hu/hu/"><title>HIPStudio — private release candidate</title>'
        '</head><body><main><h1>HIPStudio — ellenőrzési változat</h1>'
        '<p><a href="/hu/">Magyar</a> · <a href="/en/">English</a> · <a href="/de/">Deutsch</a></p>'
        '</main></body></html>', encoding='utf-8')
    for p in staged.rglob('*.html'):
        if 'content="noindex,nofollow"' not in p.read_text(encoding='utf-8'):
            raise SystemExit('Candidate contains indexable HTML: ' + str(p.relative_to(staged)))
    if (staged / 'CNAME').exists() or (staged / '.nojekyll').exists():
        raise SystemExit('Candidate cannot contain a Pages publication marker.')
    if (staged / 'robots.txt').read_text() != 'User-agent: *\nDisallow: /\n' or '<loc>' in (staged / 'sitemap.xml').read_text():
        raise SystemExit('Candidate indexing boundary broken.')
    m['mode'] = f['mode'] = 'candidate'
    f['candidateOnly'] = True
    manifest_path.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding='utf-8')
    for lang in ('hu', 'en', 'de'):
        p = staged / f'routes-{lang}.json'
        data = json.loads(p.read_text(encoding='utf-8'))
        data['status'] = 'candidate_only_noindex'
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    marker = {
        'status': 'PRIVATE_CANDIDATE_NOT_DEPLOYABLE',
        'sourceCommit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=R, text=True).strip(),
        'sourceTreeClean': not bool(subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=normal', '--', '.', ':!audit/focus-screenshots'], cwd=R, text=True).strip()),
        'canonicalOrigin': ORIGIN, 'primaryRoutes': len(f['primaryRoutes']),
        'publicationApproved': False, 'indexingApproved': False,
        'contactEndpointConfigured': False, 'analyticsConfigured': False,
        'redirectsActivated': False,
        'remainingExternalGates': ['actual controller/legal details and processor contracts',
            'dedicated signed gateway, verified mail DNS/sender alias and authorized real delivery',
            'approved hosting/edge architecture, private full zone inventory, verified fallback and all 10 booking replacements, rollback and domain cutover',
            'separately approved indexing after exact custom-domain live checks'],
    }
    (staged / 'candidate-gates.json').write_text(json.dumps(marker, ensure_ascii=False, indent=2), encoding='utf-8')
    if DST.exists():
        shutil.rmtree(DST)
    staged.rename(DST)
print('HIPStudio private focus candidate: 45 root-path pages, no live contact, analytics, redirects, indexing or deployment.')
