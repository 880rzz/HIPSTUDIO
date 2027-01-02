# coding: utf-8
"""One localized evidence timeline from the verified BANHALMI reference snapshots.
The archive is an exact-source adaptation: project references retain source role,
claim boundaries and original links, not transferred client relationships.
"""
from pathlib import Path
from html import escape
import gzip, hashlib, json, shutil, re

R=Path(__file__).resolve().parents[1]
LANGS=('hu','en','de')
DOCS={l:json.loads(gzip.decompress((R/'content'/f'full-reference-{l}.json.gz').read_bytes())) for l in LANGS}
MANIFEST=json.loads((R/'content/full-reference-assets.json').read_text(encoding='utf-8'))
ASSETS={x['path']:x for x in MANIFEST['assets']}
# Supplemental editorial reuse is a source-specific link, never a new project
# or an additional asserted client relationship. The existing licensed image
# and compressed archive remain unchanged.
CIRCULATION=json.loads((R/'content/focus-reference-circulation.json').read_text(encoding='utf-8'))
CIRCULATION_BY_REFERENCE={}
for row in CIRCULATION['entries']:
    assert row['kind'] in ('independent-editorial-reuse-single-lineage','independent-editorial-reuse-single-source')
    assert all(row[k].startswith('https://') for k in ('source','photoSource','license'))
    if row['kind']=='independent-editorial-reuse-single-lineage':
        assert row['source']!=row['relatedSource'] and row['relatedSource'].startswith('https://') and row['relatedSourceName']
    else:
        assert 'relatedSource' not in row and 'relatedSourceName' not in row
    assert set(row['heading'])==set(LANGS) and set(row['description'])==set(LANGS)
    assert row['datePublished']<=row['verifiedOn']
    assert all(len([r for r in d['records'] if r['id']==row['referenceId'] and r['kind']=='norbert' and row['photoSource'] in r['links']])==1 for d in DOCS.values())
    CIRCULATION_BY_REFERENCE.setdefault(row['referenceId'],[]).append(row)
assert len({r['id'] for r in CIRCULATION['entries']})==len(CIRCULATION['entries'])
def circulation_links(r):
    return list(dict.fromkeys(r['links']+[v[k] for v in CIRCULATION_BY_REFERENCE.get(r['id'],[]) for k in ('source','relatedSource') if k in v]))
def circulation_record(r,lang):
    return [{**{k:v for k,v in entry.items() if k not in ('heading','description')},'heading':entry['heading'][lang],'description':entry['description'][lang]} for entry in CIRCULATION_BY_REFERENCE.get(r['id'],[])]
def render_circulation(markup,lang):
    for rid,entries in CIRCULATION_BY_REFERENCE.items():
        article=r'<article\b[^>]*\bid="'+re.escape(rid)+r'"[^>]*>.*?</article>'
        def inject(m):
            card=m.group(0)
            marker='<div class="event-reference-sources reference-portrait-biography-sources">'
            assert card.count(marker)==1,rid
            blocks=[]
            for row in entries:
                assert all(row[k] not in card for k in ('source','relatedSource') if k in row),row['id']
                pubs=' · '.join(f'<a href="{e(row[url])}" target="_blank" rel="noopener noreferrer" data-reference-source-name>{e(row[name])}</a>' for url,name in (('source','sourceName'),('relatedSource','relatedSourceName')) if url in row)
                blocks.append(f'<div class="event-reference-sources" data-editorial-reuse="{e(row["id"])}"><p><strong>{e(row["heading"][lang])}</strong> · <time datetime="{e(row["datePublished"])}">{e(row["datePublished"])}</time></p><p>{e(row["description"][lang])}</p><p>{pubs}</p></div>')
            return card.replace(marker,''.join(blocks)+marker,1)
        markup,n=re.subn(article,inject,markup,flags=re.S)
        assert n==1,rid
    return markup
assert len(ASSETS)==len(MANIFEST['assets'])
assert all(a.get('reuseDecision',{}).get('status') in ('publish','hold') and a['reuseDecision'].get('source','').startswith('https://') and a['reuseDecision'].get('basis') for a in ASSETS.values())
PUBLISHABLE={p for p,a in ASSETS.items() if a['reuseDecision']['status']=='publish'}
# Source screenshot stays withheld; exact same photographer-owned shot appears in the original HIPStudio gallery.
REPLACEMENTS={'/assets/focus-reference-archive/9c2edb2bbf1b-wlb-limpar-2020-credit-screenshot.webp':{'id':'portrait-20','referenceId':'reference-entry-d5f36054a9da9c7f48a8','alt':{'hu':'Limpár Imre portréja, a HIPStudio eredeti fotógalériájából','en':'Portrait of Imre Limpár from the original HIPStudio photo gallery','de':'Porträt von Imre Limpár aus der originalen HIPStudio-Fotogalerie'},'basis':'Exact same photographic frame visually matched to original HIPStudio portrait-20; dated source article explicitly credits Speier Viktória, original photographer confirmed by existing portfolio metadata.'}}
REPLACEMENTS['/assets/focus-reference-archive/a1ef1f7c325c-horizont-far-away-owner-edition.webp']={'id':'commercial-09','referenceId':'reference-entry-50a52f2c176270bbe6f4','alt':{'hu':'Far away but still close to the goal – a HIPStudio eredeti New York-i fotója','en':'Far away but still close to the goal – original New York photograph from HIPStudio','de':'Far away but still close to the goal – Originalfoto aus New York von HIPStudio'},'basis':'Original HIPStudio commercial-09 is the exact same photographic frame as the signed BANHALMI 2015 New York owner edition used to document this publication, verified by side-by-side visual inspection.'}
FULL_PORTFOLIO={r['id']:r for r in json.loads((R/'content/focus-full-portfolio.json').read_text())['images']}
CAPTURES={r['withheldPath']:r for r in json.loads((R/'content/focus-reference-source-captures.json').read_text())['records']}
assert len(CAPTURES)==59 and len(REPLACEMENTS)==2 and set(CAPTURES).isdisjoint(REPLACEMENTS)
assert set(CAPTURES)|set(REPLACEMENTS)==set(ASSETS)-PUBLISHABLE
assert all(r['captureKind'] in ('original-archive-source-screenshot','partner-public-title-screenshot','original-archive-full-desktop-screenshot','partner-public-full-desktop-screenshot','original-credited-publication-photo','owner-authorized-project-photo') and r['sourceUrl'].startswith('https://') for r in CAPTURES.values())

assert all(path in ASSETS and path not in PUBLISHABLE and FULL_PORTFOLIO[r['id']]['creatorName'] in ('Speier Vikó','Bánhalmi Norbert') for path,r in REPLACEMENTS.items())
def replacement_image(path,lang):
    replacement=REPLACEMENTS[path];r=FULL_PORTFOLIO[replacement['id']];v=r['variants'][1]
    return {'path':'/assets/focus-portfolio/'+v['file'],'width':v['width'],'height':v['height'],'alt':replacement['alt'][lang],'credit':r['creditText'],'source':r['sourcePage'],'creator':r['creatorName'],'basis':replacement['basis']}

# Owner-approved original photographs matched to the specific reference, never generic illustrations.
OWNER_REPLACEMENTS={r['withheldPath']:r for r in json.loads((R/'content/focus-reference-owner-replacements.json').read_text())['records']}
assert set(OWNER_REPLACEMENTS)<=set(ASSETS) and set(OWNER_REPLACEMENTS).isdisjoint(REPLACEMENTS)
assert len({r['path'] for r in OWNER_REPLACEMENTS.values()})==len(OWNER_REPLACEMENTS)
OWNER_VISUAL_KINDS={'owner-authorized-exact-project-image','owner-authorized-exact-video-frame','documentary-full-source-screenshot'}
assert all(r.get('assetKind','owner-authorized-exact-project-image') in OWNER_VISUAL_KINDS for r in OWNER_REPLACEMENTS.values())
assert all(r.get('assetKind')!='owner-authorized-exact-video-frame' or (r['creatorName'] is None and r['sourceUrl'].startswith('https://www.youtube.com/watch?v=') and r['sourceImageUrl'].startswith('https://i.ytimg.com/vi/') and r.get('originalCredit') and r.get('sourceImageSha256')) for r in OWNER_REPLACEMENTS.values())
assert all(r['sourceUrl'].startswith('https://') and r['sourceImageUrl'].startswith('https://') and r['basis'] and r['rightsScope'] and (r['creditText']==(r['creatorName']+' / HIPStudio' if r['creatorName'] else 'HIPStudio') if r.get('assetKind')!='documentary-full-source-screenshot' else r['creatorName'] is None and r['creditText'] and r['originalCredit'] and not r.get('license')) for r in OWNER_REPLACEMENTS.values())
assert all({r['id']:r['image'] for r in d['records']}[v['referenceId']]==k for d in DOCS.values() for k,v in OWNER_REPLACEMENTS.items())
# Ten reviewed but unresolved photos get original thematic art, not documentary evidence.
ILLUSTRATIONS={r['archivePath']:r for r in json.loads((R/'content/focus-reference-illustrations.json').read_text())['records']}
assert len(ILLUSTRATIONS)==10 and len({r['path'] for r in ILLUSTRATIONS.values()})==10
assert set(ILLUSTRATIONS)<=set(ASSETS) and set(ILLUSTRATIONS).isdisjoint(set(OWNER_REPLACEMENTS)|set(REPLACEMENTS))
assert all(r['assetKind']=='original-thematic-illustration' and r['path'].startswith('/assets/focus-reference-illustrations/') and r['path'].endswith('.svg') and r['creditText']=='HIPStudio' and r['sourceUrl'].startswith('https://') and r['basis'] and r['rightsScope'] and set(r['alt'])==set(LANGS) and set(r['label'])==set(LANGS) and not any(k in r for k in ('creatorName','sourceImageUrl','license','originalCredit')) for r in ILLUSTRATIONS.values())
assert all({r['id']:r['image'] for r in d['records']}[v['referenceId']]==k for d in DOCS.values() for k,v in ILLUSTRATIONS.items())
ACTIVE_PUBLISHABLE=PUBLISHABLE-set(OWNER_REPLACEMENTS)-set(ILLUSTRATIONS)
ACTIVE_CAPTURES={k:v for k,v in CAPTURES.items() if k not in OWNER_REPLACEMENTS and k not in ILLUSTRATIONS}
# Only explicit per-image source credits are eligible for a photographer name.
CREDIT_ALIASES={
    'Bánhalmi Norbert':('Bánhalmi Norbert','Norbert Bánhalmi','Norbert Banhalmi','Bánhalmi Norbert / Norbert Banhalmi / BANHALMI Photography','Bánhalmi Norbert / BANHALMI Photography','Bánhalmi Norbert / Bécsi Magyar Iskola','Bánhalmi Norbert / Embassy of Hungary in Vienna','Bánhalmi Norbert | BANHALMI Photography','Bánhalmi Norbert · VIPACH','Norbert Bánhalmi / BANHALMI Photography'),
    'Speier Vikó':('Speier Vikó','Speier Viktória','Viko Speier','Vikó Speier','Viktória Speier','Vikó Speier / BANHALMI Photography','Vikó Speier / BANHALMI Photography · U.S. Embassy in Austria'),
    'Tóth László Rudolf':('Tóth László Rudolf','Tóth László Rudolf · HIPStudio'),
    'Deák András':('Deák András','Deák András · Bors','Deák András · Flickr'),
    'Ádám Bernadett':('Ádám Bernadett',)
}
CREDIT_NAMES={alias:canonical for canonical,aliases in CREDIT_ALIASES.items() for alias in aliases}
def owner_image(r,lang):
    return f'<img src="{e(r["path"])}" width="{r["width"]}" height="{r["height"]}" alt="{e(r["alt"][lang])}" data-owner-reference-photo="true" data-reference-visual-kind="{e(r.get("assetKind","owner-authorized-exact-project-image"))}" loading="lazy" decoding="async">'

def illustration_image(r,lang):
    return f'<img src="{e(r["path"])}" width="{r["width"]}" height="{r["height"]}" alt="{e(r["alt"][lang])}" data-reference-illustration="true" data-reference-visual-kind="original-thematic-illustration" loading="lazy" decoding="async">'

def reference_metadata(path,lang):
    """Image display credit is not a license grant; retain original evidence and terms separately."""
    if path in ILLUSTRATIONS:
        v=ILLUSTRATIONS[path]
        return {**v,'kind':v['assetKind'],'alt':v['alt'][lang],'description':v['label'][lang],'metadata':{'encodingFormat':'image/svg+xml'}}
    if path in OWNER_REPLACEMENTS:
        v=OWNER_REPLACEMENTS[path]
        meta={k:v[k] for k in ('license','copyrightNotice','copyrightHolder','acquireLicensePage') if v.get(k)}
        if v['creatorName']:meta['creator']={'@type':'Person','name':v['creatorName']}
        return {**v,'kind':v.get('assetKind','owner-authorized-exact-project-image'),'alt':v['alt'][lang],'description':v['label'][lang],'metadata':meta}
    if path in REPLACEMENTS:
        v=replacement_image(path,lang);p=FULL_PORTFOLIO[REPLACEMENTS[path]['id']]
        return {**v,'kind':'exact-same-project-original','sourceUrl':v['source'],'sourceImageUrl':p['originalUrl'],'creditText':v['credit'],'originalCredit':v['credit'],'metadata':{'creator':{'@type':'Person','name':v['creator']}}}
    if path in CAPTURES:
        v=CAPTURES[path];name=v['creditText'].removesuffix(' / HIPStudio') if v['captureKind'] in ('original-credited-publication-photo','owner-authorized-project-photo') else None
        return {**v,'kind':v['captureKind'],'alt':capture_alt(v,lang),'description':capture_label(v,lang),'originalCredit':v.get('originalCredit') or v['creditText'],'metadata':{'creator':{'@type':'Person','name':name}} if name else {}}
    v=ASSETS[path];m=dict(v.get('sourceImageMetadata',{}));kind=v['reuseDecision']['kind']
    original=v.get('credit') or m.get('creditText')
    if kind=='owner-authorized-photo-use-documentation':
        assert original and not any(k in m for k in ('creator','copyrightHolder','license'))
        return {**v,'kind':kind,'sourceUrl':v['reuseDecision']['source'],'sourceImageUrl':v['originalSourceImageUrl'],'creditText':original,'originalCredit':original,'basis':v['reuseDecision']['basis'],'rightsScope':v['scope'],'metadata':m}
    creator=m.get('creator');name=CREDIT_NAMES.get(creator.get('name')) if isinstance(creator,dict) else None
    if not name:name=CREDIT_NAMES.get(original)
    if name and not creator:m['creator']={'@type':'Person','name':name}
    # Publication screenshots are documentary source extracts, not HIPStudio photographs.
    credit=(name+' / HIPStudio' if name else 'HIPStudio') if kind!='source-headline-excerpt' else original
    return {**v,'kind':kind,'sourceUrl':v['reuseDecision']['source'],'sourceImageUrl':v.get('originalSourceImageUrl',v['from']),'creditText':credit,'originalCredit':original,'basis':v['reuseDecision']['basis'],'metadata':m}

def reference_rights_manifest(base):
    result=[]
    for row in DOCS['hu']['records']:
        v=reference_metadata(row['image'],'hu')
        meta={k:v['metadata'][k] for k in ('creator','license','copyrightNotice','copyrightHolder','acquireLicensePage','encodingFormat') if k in v['metadata']}
        result.append({'@type':'ImageObject','referenceId':row['id'],'contentUrl':base+v['path'],'width':v['width'],'height':v['height'],'kind':v['kind'],'sourcePage':v['sourceUrl'],**({'sourcePhotoUrl':v['sourceImageUrl']} if v.get('sourceImageUrl') else {}),**({'creditText':v['creditText']} if v.get('creditText') else {}),**({'sourceOriginalCredit':v['originalCredit']} if v.get('originalCredit') else {}),**({'sha256':v['sha256']} if v.get('sha256') else {}),**({'sourceSha256':v['sourceImageSha256']} if v.get('sourceImageSha256') else {}),'rightsEvidence':v.get('basis'),'rightsScope':v.get('rightsScope','Documented source-specific reuse decision; no new public license grant.'),**meta})
    return result

def reference_image_allowed(path):return path in PUBLISHABLE or path in REPLACEMENTS or path in CAPTURES or path in ILLUSTRATIONS
def capture_alt(r,lang):
    if r['captureKind']=='owner-authorized-project-photo':return t(lang,'Az üres nosztalgiabusz belső tere és az ablak tükröződései, az eredeti archív fotó','Empty vintage bus interior and window reflections, original archive photograph','Innenraum des leeren Nostalgiebusses mit Fensterspiegelungen, originales Archivfoto')
    if r['captureKind']=='original-credited-publication-photo':return t(lang,'Bánhalmi Norbert interjú közben, a SHE eredeti HIPStudio-fotója','Norbert Bánhalmi being interviewed, original HIPStudio photo published by SHE','Norbert Bánhalmi im Interview, bei SHE veröffentlichtes Originalfoto von HIPStudio')
    if r['captureKind'] in ('original-archive-full-desktop-screenshot','partner-public-full-desktop-screenshot'):return t(lang,'Teljes asztali forrásképernyőkép: ','Full desktop source screenshot: ','Vollständiger Desktop-Quellbildschirm: ')+r['sourceTitle']
    return t(lang,'Forrásképernyőrészlet: ','Source screenshot excerpt: ','Ausschnitt der Originalquelle: ')+r['sourceTitle']
def capture_label(r,lang):
    if r['captureKind']=='owner-authorized-project-photo':return t(lang,'A fotós eredeti archív felvétele az eseményről.','The photographer’s original archive photograph from the event.','Originale Archivaufnahme des Fotografen von der Veranstaltung.')
    if r['captureKind']=='original-credited-publication-photo':return t(lang,'A megjelent eredeti fotó.','The original published photograph.','Das veröffentlichte Originalfoto.')
    if r['captureKind'] in ('original-archive-full-desktop-screenshot','partner-public-full-desktop-screenshot'):return t(lang,'Teljes asztali forrásnézet, az eredeti képpel és forrásmegjelöléssel.','Full desktop source view, with the original image and source attribution.','Vollständige Desktop-Quellansicht mit Originalbild und Quellenangabe.')
    return t(lang,'Dokumentációs képernyőrészlet, nem eseményfotó.','Documentary screenshot excerpt, not an event photograph.','Dokumentarischer Bildschirm­ausschnitt, kein Veranstaltungsfoto.')
def capture_image(r,lang):
    return f'<img src="{e(r["path"])}" width="{r["width"]}" height="{r["height"]}" alt="{e(capture_alt(r,lang))}" data-reference-source-capture="true" loading="lazy" decoding="async">'

def reference_render_markup(markup,lang):
    # A missing cleared image may use a clearly marked original illustration,
    # never by an invented or unlicensed photograph. The rest of the card,
    # IDs, authorship, role, source references and chronology remain intact.
    def fix_figure(m):
        figure=m.group(0); found=re.search(r'<img\b[^>]*\bsrc="(/assets/focus-reference-archive/[^"]+)"[^>]*>',figure)
        if not found:return figure
        if found[1] in ILLUSTRATIONS:
            r=ILLUSTRATIONS[found[1]]
            figure=figure.replace(found.group(0),illustration_image(r,lang),1)
            figure=re.sub(r' data-source-text-excerpt(?=[ >])','',figure)
            figure=re.sub(r'<figcaption\b[^>]*>.*?</figcaption>','',figure,flags=re.S)
            return figure.replace('</figure>',f'<figcaption class="hs-reference-capture-note hs-reference-illustration-note">{e(r["label"][lang])}</figcaption>',1)
        if found[1] in OWNER_REPLACEMENTS:
            r=OWNER_REPLACEMENTS[found[1]]
            figure=figure.replace(found.group(0),owner_image(r,lang),1)
            figure=re.sub(r'<figcaption\b[^>]*>.*?</figcaption>','',figure,flags=re.S)
            attribution=''
            if r.get('visibleLicenseAttribution'):
                figure=figure.replace(' data-reference-announcement','')
                attribution=f' <span>{e(r["originalCredit"])}</span> · <a href="{e(r["acquireLicensePage"])}" rel="noopener noreferrer" target="_blank">Wikimedia Commons</a> · <a href="{e(r["license"])}" rel="noopener noreferrer" target="_blank">CC BY-SA 4.0</a>'
            return figure.replace('</figure>',f'<figcaption class="hs-reference-capture-note">{e(r["label"][lang])}{attribution}</figcaption>',1)
        if found[1] in REPLACEMENTS:
            return re.sub(r'<figcaption\b[^>]*>.*?</figcaption>','',figure,flags=re.S)
        if found[1] not in CAPTURES:return figure
        r=CAPTURES[found[1]]
        figure=figure.replace(found.group(0),capture_image(r,lang),1)
        figure=re.sub(r'<figcaption\b[^>]*>.*?</figcaption>','',figure,flags=re.S)
        return figure.replace('</figure>',f'<figcaption class="hs-reference-capture-note">{e(capture_label(r,lang))}</figcaption>',1)
    markup=re.sub(r'<figure\b[^>]*>.*?</figure>',fix_figure,markup,flags=re.S)
    # Remove obsolete displayed-thumbnail claims only within the ten affected
    # cards, not the original externally linked publication/source labels.
    for r in ILLUSTRATIONS.values():
        article=r'<article\b[^>]*\bid="'+re.escape(r['referenceId'])+r'"[^>]*>.*?</article>'
        def clean_illustrated_card(m):
            card=re.sub(r'<div class="reference-image-credit">.*?</div>','',m.group(0),flags=re.S)
            if r['referenceId']=='reference-entry-67ae65c45ee310cccc87':
                old,new=ORIGINAL_PHOTO_CREDIT[lang]
                card=card.replace(old,new)
            return card
        markup,n=re.subn(article,clean_illustrated_card,markup,flags=re.S)
        assert n==1,r['referenceId']

    # The lecture illustration is now the exact portrait discussed there, not the former AI-labelled event poster.
    # Its original CC BY-SA attribution stays visible; this does not assert an event photograph.
    one_shot_context={
      'hu':('A borító a beharangozóból készült kivágás, nem a helyszínen készült fotó.','Az előadásban bemutatott, megjelent portré szerepel itt, nem helyszíni fotó.','Az előadás eredeti Instagram-plakátja; a platform AI-tartalomként jelölte. Nem helyszíni fotó.'),
      'en':('The cover is an excerpt from the advance announcement, not a photograph of the lecture.','The published portrait discussed in the lecture is shown here, not a photograph of the lecture itself.','Original Instagram announcement, labelled AI content by the platform; not a photograph of the lecture.'),
      'de':('Das Titelbild ist ein Auszug aus der Ankündigung und kein Foto des Vortrags.','Hier ist das im Vortrag besprochene veröffentlichte Porträt zu sehen, kein Foto des Vortrags selbst.','Originale Instagram-Ankündigung mit KI-Kennzeichnung der Plattform; kein Veranstaltungsfoto.')}
    old,new,obsolete=one_shot_context[lang]
    assert markup.count(old)==1 and markup.count(obsolete)==1
    markup=markup.replace(old,new).replace('<p class="reference-image-context">'+obsolete+'</p>','')
    # Source text precisely describes the currently displayed image, not the previously excerpted programme headline.
    old,new,old_detail,new_detail=PEN_IMAGE_CONTEXT[lang]
    assert markup.count(old)==1 and markup.count(old_detail)==1
    markup=markup.replace(old,new).replace(old_detail,new_detail)
    def replace(m):
        tag,path=m.group(0),m.group(1)
        if path in ILLUSTRATIONS:return illustration_image(ILLUSTRATIONS[path],lang)
        if path in OWNER_REPLACEMENTS:return owner_image(OWNER_REPLACEMENTS[path],lang)
        if path in PUBLISHABLE:return tag
        if path in CAPTURES:return capture_image(CAPTURES[path],lang)
        if path in REPLACEMENTS:
            r=replacement_image(path,lang)
            return f'<img src="{e(r["path"])}" width="{r["width"]}" height="{r["height"]}" alt="{e(r["alt"])}" data-same-project-original="true" loading="lazy" decoding="async">'
        assert path in ASSETS,path
        r=next((x for x in DOCS[lang]['records'] if x['image']==path),None)
        assert r is not None,path
        copy=t(lang,'Az eredeti megjelenés megtekintése','View the original publication','Originalveröffentlichung ansehen')
        return '<a class="hs-reference-source-only" data-reference-image-withheld="true" href="'+e(r['original'])+'" rel="noopener noreferrer" target="_blank">'+e(copy)+'</a>'
    return re.sub(r'<img\b[^>]*\bsrc="(/assets/focus-reference-archive/[^"]+)"[^>]*>',replace,markup)
PEN_IMAGE_CONTEXT={
 'hu':('FOTOPLUS-képernyőrészlet: programadatok és fotókredit','A FOTOPLUS bemutatóhoz közölt eredeti mintafotó.','Az itt megjelenő kép a program képernyőrészlete.','Az itt megjelenő fotó az eredeti mintagalériából származik.'),
 'en':('Screenshot from FOTOPLUS: programme details and photo credit','Original image sample published for the FOTOPLUS presentation.','The image shown here is a screenshot from the programme.','The image shown here comes from the original sample gallery.'),
 'de':('Bildschirmausschnitt von FOTOPLUS: Programmdaten und Fotocredit','Originales Bildbeispiel zur FOTOPLUS-Präsentation.','Das hier gezeigte Bild ist ein Programmausschnitt.','Das hier gezeigte Foto stammt aus der Original-Beispielgalerie.')}
ORIGINAL_PHOTO_CREDIT={'hu':('Fotós kredit:','Az eredeti publikáció fotókreditje:'),'en':('Photo credit:','Photo credit in the original publication:'),'de':('Fotocredit:','Fotocredit der Originalveröffentlichung:')}
OBSOLETE_PREVIEW_CREDIT={'hu':('Eredeti YouTube-előkép','Instagram · Vienna Family Network, forráskivágás'),'en':('Original YouTube thumbnail','Instagram · Vienna Family Network, source excerpt'),'de':('Originales YouTube-Titelbild','Instagram · Vienna Family Network, Quellenausschnitt')}
def reference_project_credit(r,lang):
    text=r['creditText']
    if r['image'] in ILLUSTRATIONS:
        for old in OBSOLETE_PREVIEW_CREDIT[lang]:text=text.replace(old,'').strip()
        if r['id']=='reference-entry-67ae65c45ee310cccc87':
            old,new=ORIGINAL_PHOTO_CREDIT[lang];text=text.replace(old,new)
    if r['id']=='reference-entry-9b64cfccec73d6297fb1':
        old,new,*_=PEN_IMAGE_CONTEXT[lang]
        text=text.replace(old,new)
    return text

def public_reference_record(r,lang):
    if r['id'] in CIRCULATION_BY_REFERENCE:
        r={**r,'links':circulation_links(r),'editorialReuse':circulation_record(r,lang)}
    if reference_image_allowed(r['image']):
        v=reference_metadata(r['image'],lang)
        evidence={'kind':v['kind'],'source':v['sourceUrl'],'basis':v.get('basis'),**({'credit':v['creditText']} if v.get('creditText') else {}),**({'sourceCredit':v['originalCredit']} if v.get('originalCredit') else {}),**({'license':v['metadata']['license']} if v['metadata'].get('license') else {})}
        return {**r,'creditText':reference_project_credit(r,lang),'image':v['path'],'alt':v.get('alt') if isinstance(v.get('alt'),str) else r['alt'],'imageStatus':'illustrative-reference-visual' if r['image'] in ILLUSTRATIONS else 'documented-reference-visual','imageEvidence':evidence}
    return {**{k:v for k,v in r.items() if k not in ('image','alt')},'imageStatus':'source-link-only','imageSource':r['original']}

assert all(d['sourceRevision']==MANIFEST['sourceRevision'] and d['language']==l for l,d in DOCS.items())
assert all(d.get('supplementRevision')==MANIFEST.get('supplementRevision') for d in DOCS.values())

def e(x):return escape(str(x),quote=True)
def t(lang,hu,en,de):return {'hu':hu,'en':en,'de':de}[lang]

def publish_assets(destination):
    out=destination/'assets/focus-reference-archive'
    shutil.rmtree(out,ignore_errors=True);out.mkdir(parents=True,exist_ok=True)
    for path,record in ASSETS.items():
        name=Path(path).name;src=R/'assets/focus-reference-archive'/name
        assert path=='/assets/focus-reference-archive/'+name
        if path not in ACTIVE_PUBLISHABLE:continue
        assert src.is_file() and hashlib.sha256(src.read_bytes()).hexdigest()==record['sha256'],name
        shutil.copyfile(src,out/name)
    assert {p.name for p in out.iterdir()}=={Path(p).name for p in ACTIVE_PUBLISHABLE}
    captures_out=destination/'assets/focus-reference-source-captures';shutil.rmtree(captures_out,ignore_errors=True);captures_out.mkdir(parents=True,exist_ok=True)
    for r in ACTIVE_CAPTURES.values():
        name=Path(r['path']).name;src=R/'assets/focus-reference-source-captures'/name
        assert src.is_file() and hashlib.sha256(src.read_bytes()).hexdigest()==r['sha256']
        shutil.copyfile(src,captures_out/name)
    assert {p.name for p in captures_out.iterdir()}=={Path(r['path']).name for r in ACTIVE_CAPTURES.values()}

    owner_out=destination/'assets/focus-reference-owner-photos';shutil.rmtree(owner_out,ignore_errors=True);owner_out.mkdir(parents=True,exist_ok=True)
    for r in OWNER_REPLACEMENTS.values():
        src=R/r['path'].lstrip('/')
        assert src.is_file() and hashlib.sha256(src.read_bytes()).hexdigest()==r['sha256']
        shutil.copyfile(src,owner_out/src.name)
    illustration_out=destination/'assets/focus-reference-illustrations';shutil.rmtree(illustration_out,ignore_errors=True);illustration_out.mkdir(parents=True,exist_ok=True)
    for r in ILLUSTRATIONS.values():
        src=R/r['path'].lstrip('/')
        assert src.is_file() and hashlib.sha256(src.read_bytes()).hexdigest()==r['sha256']
        shutil.copyfile(src,illustration_out/src.name)
    assert {p.name for p in illustration_out.iterdir()}=={Path(r['path']).name for r in ILLUSTRATIONS.values()}

def render(lang):
    d=DOCS[lang];count=d['count'];
    intro=t(lang,'A csapatunk munkái egyetlen időrendben: a HIPStudio korabeli produkciói, alapítónk Bánhalmi Norbert, Speier Vikó, a VIPACH és szakmai partnereink önálló projektjei. Minden történethez megnevezzük az eredeti forrást és az alkotót, ha az igazolható.',
        'Our team’s work in a single chronology: historical HIPStudio productions, independent projects by founder Norbert Bánhalmi, Vikó Speier, VIPACH and our professional partners. Each story names its original source and creator where verified.',
        'Die Arbeiten unseres Teams in einer Chronologie: frühere HIPStudio-Produktionen, eigenständige Projekte unseres Gründers Norbert Bánhalmi, von Vikó Speier, VIPACH und unseren Fachpartnern. Zu jeder Geschichte nennen wir die Originalquelle und den Urheber, sofern belegt.')
    options=[]
    for y in d['years']:
        name=y['year'] if y['year'].isdigit() else t(lang,'Pontos dátum nélkül','Date not verified','Datum nicht bestätigt')
        options.append(f'<option value="#public-reference-{e(y["year"])}">{e(name)} ({y["rows"]})</option>')
    jump=t(lang,'Ugrás egy évhez','Jump to a year','Zu einem Jahr springen')
    nav=f'<div class="hs-year-jump"><label for="hs-reference-year-select">{e(jump)}</label><select id="hs-reference-year-select" data-reference-year-select>{"".join(options)}</select></div>'
    # The Wikimedia index is part of the original evidence presentation. The chronology remains the sole archive.
    return render_circulation(reference_render_markup(f'<span id="studio-history"></span><span id="team-references"></span><div id="reference-menu" tabindex="-1"><p>{e(intro)}</p><nav class="hs-section-nav"><a href="#wikipedia-uses">{t(lang,"Portrék a Wikipédián","Portraits on Wikipedia","Porträts auf Wikipedia")}</a><a href="#public-reference-catalog">{t(lang,"Összes referencia","All references","Alle Referenzen")}</a></nav></div>'+d['wiki']+f'<section id="public-reference-catalog" aria-labelledby="public-reference-title"><h2 id="public-reference-title">{t(lang,"Összes referencia","All references","Alle Referenzen")}</h2><p>{e(t(lang,"Válassza ki a keresett évet.","Choose a year to explore.","Wählen Sie das gewünschte Jahr aus."))}</p>{nav}'+''.join(y['html'] for y in d['years'])+'</section>',lang),lang)

def schema_list(lang,page_url,org_id,norbert_id,viko_id,partner_org_id,base):
    records=DOCS[lang]['records'];values=[]
    for r in records:
        project_id=page_url+'#'+r['id'];v=reference_metadata(r['image'],lang)
        im={'@type':'ImageObject','@id':base+v['path']+'#image','contentUrl':base+v['path'],'width':v['width'],'height':v['height'],'caption':v.get('alt') if isinstance(v.get('alt'),str) else r['alt'],'isBasedOn':list(dict.fromkeys(x for x in (v['sourceUrl'],v.get('sourceImageUrl')) if x))}
        im.update(v['metadata'])
        if r['image'] in ILLUSTRATIONS:
            # The project source belongs to the project, not to the unrelated
            # original vector file. Explicitly identify the illustrative asset.
            im.pop('isBasedOn',None)
            im['name']=v['description']

        if v.get('creditText'):im['creditText']=v['creditText']
        if v.get('description'):im['description']=v['description']
        item={'@type':'CreativeWork','@id':project_id,'name':r['title'],'url':project_id,'isBasedOn':r['original'],'description':r['label']+' · '+reference_project_credit(r,lang),'citation':circulation_links(r),'inLanguage':lang,**({'image':im} if reference_image_allowed(r['image']) else {})}
        kind=r['kind']
        if kind in ('norbert','norbert_appearance'):item['about']={'@id':norbert_id}
        elif kind in ('viko','viko_appearance'):item['about']={'@id':viko_id}
        elif kind=='joint':item['about']=[{'@id':norbert_id},{'@id':viko_id}]
        elif kind=='hip_archive':item['about']={'@id':org_id}
        elif kind=='vipach':item['about']={'@type':'Organization','name':'VIPACH','url':'https://vipach.at/'}
        elif kind=='network':item['about']={'@id':partner_org_id}
        # Historical project context is not a present job offer, commission, employment or endorsement.
        if r['year'].isdigit():item['temporalCoverage']=r['year']
        values.append({'@type':'ListItem','position':len(values)+1,'item':item})
    return {'@type':'ItemList','@id':page_url+'#partner-evidence','name':t(lang,'Csapatunk referenciái','Our team’s references','Referenzen unseres Teams'),'numberOfItems':len(values),'itemListElement':values}

def machine_archive(lang):
    d=DOCS[lang];return {'sourceRevision':d['sourceRevision'],**({'supplementRevision':d['supplementRevision']} if d.get('supplementRevision') else {}),'source':d['source'],'inLanguage':lang,'count':d['count'],'recordCount':len(d['records']),'references':[public_reference_record(r,lang) for r in d['records']]}
