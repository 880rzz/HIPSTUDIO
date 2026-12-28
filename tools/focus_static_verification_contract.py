"""Independent exact path and source-image digest contract for static Pages verification."""
from pathlib import Path
from urllib.parse import unquote
import json,re

FIXED_FILES={
    'robots.txt','sitemap.xml','llms.txt','ai.txt','migration-plan.json','platform-build.json',
    'image-rights.json','entity.json','entity-hu.json','entity-en.json','entity-de.json',
    'routes-hu.json','routes-en.json','routes-de.json','full-reference-hu.json',
    'full-reference-en.json','full-reference-de.json','404.html','assets/photography-focus.css',
    'assets/photography-focus.js','assets/focus-home-illustrations/hero.svg',
    'assets/focus-home-illustrations/social.jpg',
    'assets/focus-reference-source-captures/reference-entry-9a98231d01067d21d5d3.webp',
}
LEGAL_ROUTES={'/hu/impresszum/','/en/legal-notice/','/de/impressum/',
              '/hu/adatvedelem/','/en/privacy/','/de/datenschutz/'}

def expected_static_targets(root):
    """Derive independently from approved source catalogs, not the live manifest or output glob."""
    root=Path(root)
    read=lambda name: json.loads((root/'content'/name).read_text())
    catalog=read('photography-focus.json')
    keys=('home',*catalog['serviceGroups'],'private','references','partners','about','contact','trust')
    primary={route for key in keys for route in catalog['routes'][key].values()}|LEGAL_ROUTES
    assert len(primary)==45 and all(r.startswith('/') and r.endswith('/') for r in primary)
    migration=read('photography-focus-migrations.json')['routes']
    legacy={unquote(row['from']).rstrip('/')+'/' for row in migration if row['from']!='/' and row['relation']!='identity'}
    assert len(migration)==38 and len(legacy)==36 and primary.isdisjoint(legacy)
    owners=read('focus-reference-owner-replacements.json')['records']
    owner_paths={r['path']:r['sha256'] for r in owners}
    assert len(owner_paths)==len(owners) and all(path.startswith('/assets/focus-reference-owner-photos/') and path.endswith('.webp') for path in owner_paths)
    contact=read('focus-contact-profile.json')
    assert contact['path'].startswith('/assets/focus-team-portraits/') and contact['path'].endswith('.webp')
    source_digests={**owner_paths,contact['path']:contact['sha256']}
    paths=primary|legacy|{'/'}|{'/'+name for name in FIXED_FILES}|set(source_digests)
    assert len(paths)==106+len(owner_paths)
    assert all(re.fullmatch(r'[0-9a-f]{64}',digest) for digest in source_digests.values())
    return paths,source_digests

def verify_static_target_contract(targets,root):
    expected,source_digests=expected_static_targets(root)
    assert set(targets)==expected,('Missing/extra exact targets',sorted(expected-set(targets)),sorted(set(targets)-expected))
    assert all(re.fullmatch(r'[0-9a-f]{64}',digest) for digest in targets.values())
    assert all(targets[path]==digest for path,digest in source_digests.items()),'Source-reviewed image digest differs from publication manifest'
    return len(expected)
