"""Independent exact path and source-image digest contract for static Pages verification."""
from pathlib import Path
from urllib.parse import unquote
import hashlib,json,re
import focus_analytics as analytics
from focus_social_preview import verify_asset

FIXED_FILES={
    'archive-documents.json','robots.txt','sitemap.xml','llms.txt','ai.txt','migration-plan.json','platform-build.json',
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
    assert len(migration)==39 and len(legacy)==37 and primary.isdisjoint(legacy)
    art=read('focus-art-handoff.json')
    aliases=set(art['localizedAliases'].values());assert len(aliases)==3 and aliases.isdisjoint(primary|legacy)
    assert {r['from'] for r in migration if r['relation']=='external_art_handoff'}==set(art['legacyRoutes'])
    legacy|=aliases
    owners=read('focus-reference-owner-replacements.json')['records']
    owner_paths={r['path']:r['sha256'] for r in owners}
    assert len(owner_paths)==len(owners) and all(path.startswith('/assets/focus-reference-owner-photos/') and path.endswith('.webp') for path in owner_paths)
    contact=read('focus-contact-profile.json')
    assert contact['path'].startswith('/assets/focus-team-portraits/') and contact['path'].endswith('.webp')
    contact_partners=read('focus-contact-partners.json')['records']
    contact_partner_paths={r['image']['path']:r['image']['sha256'] for r in contact_partners if 'image' in r}
    assert len(contact_partner_paths)==sum('image' in r for r in contact_partners) and all(path.startswith('/assets/focus-team-portraits/') and path.endswith('.webp') for path in contact_partner_paths) and contact['path'] not in contact_partner_paths
    partner=read('focus-partner-portfolio.json')
    assert partner['sourceCount']==len(partner['images']) and len({r['id'] for r in partner['images']})==partner['sourceCount']
    variants=[v for record in partner['images'] for v in record['variants']]
    partner_paths={'/'+v['sourcePath']:v['sha256'] for v in variants}
    assert len(partner_paths)==len(variants) and all(path.startswith('/assets/focus-partner-portfolio/') and path.endswith('.webp') for path in partner_paths)
    production_graphics={path:hashlib.sha256((root/path.lstrip('/')).read_bytes()).hexdigest() for path in ('/assets/focus-home-illustrations/production.svg','/assets/focus-home-illustrations/production-social.jpg')}
    illustrations=read('focus-reference-illustrations.json')['records']
    illustration_paths={r['path']:r['sha256'] for r in illustrations}
    assert len(illustration_paths)==len(illustrations)==10 and all(path.startswith('/assets/focus-reference-illustrations/') and path.endswith('.svg') for path in illustration_paths)
    videos=read('focus-service-videos.json')['records']
    poster_paths={'/assets/focus-service-videos/'+r['poster']['file']:r['poster']['sha256'] for r in videos if 'poster' in r}
    assert len(poster_paths)==1 and set(poster_paths)=={'/assets/focus-service-videos/hipstudio-showreel-poster.webp'}
    home=read('focus-home-hero-film.json');home_paths={home[k]['path']:home[k]['sha256'] for k in ('video','poster')}
    assert set(home_paths)=={'/assets/focus-home-hero-film/hipstudio-home-hero.mp4','/assets/focus-home-hero-film/hipstudio-home-hero-poster.webp'}
    media=read('focus-archive-media.json');media_paths={'/assets/focus-archive-media/'+r['file']:r['sha256'] for r in [media['audio']]+[v['poster'] for v in media['videos'] if 'poster' in v]}
    assert len(media_paths)==3 and set(media_paths)=={'/assets/focus-archive-media/hipstudio-archive-radio-spot-web.mp3','/assets/focus-archive-media/hipstudio-portrait-norbert-talk.webp','/assets/focus-archive-media/hipstudio-brand-norbert-talk.webp'}
    photo_use=json.loads((root/'audit/reference-visual-supplement-2026-12-31.json').read_text())['records']
    photo_use_paths={r['currentPath']:r['sha256'] for r in photo_use}
    assert len(photo_use_paths)==len(photo_use)==1 and all(p.startswith('/assets/focus-reference-archive/') and p.endswith('.webp') for p in photo_use_paths)
    source_digests={**media_paths,**home_paths,**poster_paths,**owner_paths,contact['path']:contact['sha256'],**contact_partner_paths,**partner_paths,**production_graphics,**illustration_paths,**photo_use_paths}
    assert len(source_digests)==len(media_paths)+len(owner_paths)+1+len(contact_partner_paths)+len(variants)+2+len(illustration_paths)+len(poster_paths)+len(home_paths)+len(photo_use_paths)
    for lang in ('hu','en','de'):
        name,digest=verify_asset(root,lang);source_digests['/'+name]=digest
    active=analytics.enabled(root)
    if active:source_digests['/assets/hipstudio-analytics.js']=hashlib.sha256((root/'assets/hipstudio-analytics.js').read_bytes()).hexdigest()
    archive=read('focus-wix-local-sources.json')['documents'];archive_paths={p for r in archive for p in r['paths'].values()}
    assert len(archive)==2 and len(archive_paths)==6 and all('/archive/' in p and p.endswith('.html') for p in archive_paths)
    paths=primary|legacy|archive_paths|{'/'}|{'/'+name for name in FIXED_FILES}|set(source_digests)
    assert len(paths)==120+int(active)+len(media_paths)+len(owner_paths)+len(contact_partner_paths)+len(partner_paths)+len(production_graphics)+len(illustration_paths)+len(poster_paths)+len(home_paths)+len(photo_use_paths)
    assert all(re.fullmatch(r'[0-9a-f]{64}',digest) for digest in source_digests.values())
    return paths,source_digests

def verify_static_target_contract(targets,root):
    expected,source_digests=expected_static_targets(root)
    assert set(targets)==expected,('Missing/extra exact targets',sorted(expected-set(targets)),sorted(set(targets)-expected))
    assert all(re.fullmatch(r'[0-9a-f]{64}',digest) for digest in targets.values())
    assert all(targets[path]==digest for path,digest in source_digests.items()),'Source-reviewed image digest differs from publication manifest'
    return len(expected)
