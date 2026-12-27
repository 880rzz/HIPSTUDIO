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

def reference_image_allowed(path):return path in PUBLISHABLE or path in REPLACEMENTS or path in CAPTURES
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
    # A missing cleared image is represented by a transparent source link,
    # never by an invented or unlicensed photograph. The rest of the card,
    # IDs, authorship, role, source references and chronology remain intact.
    def fix_figure(m):
        figure=m.group(0); found=re.search(r'<img\b[^>]*\bsrc="(/assets/focus-reference-archive/[^"]+)"[^>]*>',figure)
        if not found:return figure
        if found[1] in REPLACEMENTS:
            return re.sub(r'<figcaption\b[^>]*>.*?</figcaption>','',figure,flags=re.S)
        if found[1] not in CAPTURES:return figure
        r=CAPTURES[found[1]]
        figure=figure.replace(found.group(0),capture_image(r,lang),1)
        figure=re.sub(r'<figcaption\b[^>]*>.*?</figcaption>','',figure,flags=re.S)
        return figure.replace('</figure>',f'<figcaption class="hs-reference-capture-note">{e(capture_label(r,lang))}</figcaption>',1)
    markup=re.sub(r'<figure\b[^>]*>.*?</figure>',fix_figure,markup,flags=re.S)
    def replace(m):
        tag,path=m.group(0),m.group(1)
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
def public_reference_record(r,lang):
    if r['image'] in REPLACEMENTS:
        im=replacement_image(r['image'],lang)
        return {**r,'image':im['path'],'alt':im['alt'],'imageStatus':'documented-reference-visual','imageEvidence':{'kind':'exact-same-project-original','source':im['source'],'credit':im['credit'],'basis':im['basis']}}
    if r['image'] in CAPTURES:
        cap=CAPTURES[r['image']];return {**r,'image':cap['path'],'alt':capture_alt(cap,lang),'imageStatus':'documented-reference-visual','imageEvidence':{'kind':cap['captureKind'],'source':cap['sourceUrl'],'credit':cap['creditText'],'basis':cap['basis']}}
    if r['image'] in PUBLISHABLE:
        m=ASSETS[r['image']];decision=m['reuseDecision'];meta=m.get('sourceImageMetadata',{})
        evidence={'kind':decision['kind'],'source':decision['source'],**({'credit':m.get('credit') or meta.get('creditText')} if m.get('credit') or meta.get('creditText') else {}),**({'license':meta['license']} if meta.get('license') else {})}
        return {**r,'imageStatus':'documented-reference-visual','imageEvidence':evidence}
    return {**{k:v for k,v in r.items() if k not in ('image','alt')},'imageStatus':'source-link-only','imageSource':r['original']}

assert all(d['sourceRevision']==MANIFEST['sourceRevision'] and d['language']==l for l,d in DOCS.items())

def e(x):return escape(str(x),quote=True)
def t(lang,hu,en,de):return {'hu':hu,'en':en,'de':de}[lang]

def publish_assets(destination):
    out=destination/'assets/focus-reference-archive'
    shutil.rmtree(out,ignore_errors=True);out.mkdir(parents=True,exist_ok=True)
    for path,record in ASSETS.items():
        name=Path(path).name;src=R/'assets/focus-reference-archive'/name
        assert path=='/assets/focus-reference-archive/'+name
        if path not in PUBLISHABLE:continue
        assert src.is_file() and hashlib.sha256(src.read_bytes()).hexdigest()==record['sha256'],name
        shutil.copyfile(src,out/name)
    assert {p.name for p in out.iterdir()}=={Path(p).name for p in PUBLISHABLE}
    captures_out=destination/'assets/focus-reference-source-captures';shutil.rmtree(captures_out,ignore_errors=True);captures_out.mkdir(parents=True,exist_ok=True)
    for r in CAPTURES.values():
        name=Path(r['path']).name;src=R/'assets/focus-reference-source-captures'/name
        assert src.is_file() and hashlib.sha256(src.read_bytes()).hexdigest()==r['sha256']
        shutil.copyfile(src,captures_out/name)
    assert {p.name for p in captures_out.iterdir()}=={Path(r['path']).name for r in CAPTURES.values()}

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
    return reference_render_markup(f'<span id="studio-history"></span><span id="team-references"></span><div id="reference-menu" tabindex="-1"><p>{e(intro)}</p><nav class="hs-section-nav"><a href="#wikipedia-uses">{t(lang,"Portrék a Wikipédián","Portraits on Wikipedia","Porträts auf Wikipedia")}</a><a href="#public-reference-catalog">{t(lang,"Összes referencia","All references","Alle Referenzen")}</a></nav></div>'+d['wiki']+f'<section id="public-reference-catalog" aria-labelledby="public-reference-title"><h2 id="public-reference-title">{t(lang,"Összes referencia","All references","Alle Referenzen")}</h2><p>{e(t(lang,"Válassza ki a keresett évet.","Choose a year to explore.","Wählen Sie das gewünschte Jahr aus."))}</p>{nav}'+''.join(y['html'] for y in d['years'])+'</section>',lang)

def schema_list(lang,page_url,org_id,norbert_id,viko_id,partner_org_id,base):
    records=DOCS[lang]['records'];values=[]
    for r in records:
        project_id=page_url+'#'+r['id'];m=ASSETS[r['image']]
        im={'@type':'ImageObject','@id':base+r['image']+'#image','contentUrl':base+r['image'],'width':m['width'],'height':m['height'],'caption':r['alt'],'isBasedOn':list(dict.fromkeys([m['from'],m['reuseDecision']['source']]))}
        # Only exact source-image metadata whose published values agree is imported.
        im.update(m.get('sourceImageMetadata',{}))
        if m.get('credit'):im['creditText']=m['credit']
        if r['image'] in REPLACEMENTS:
            repl=replacement_image(r['image'],lang); m0=FULL_PORTFOLIO[REPLACEMENTS[r['image']]['id']]
            im={'@type':'ImageObject','@id':base+repl['path']+'#image','contentUrl':base+repl['path'],'width':repl['width'],'height':repl['height'],'caption':repl['alt'],'creditText':repl['credit'],'creator':{'@id':viko_id if repl['creator']=='Speier Vikó' else norbert_id},'isBasedOn':[repl['source'],m0['originalUrl']]}
        elif r['image'] in CAPTURES:
            cap=CAPTURES[r['image']];im={'@type':'ImageObject','@id':base+cap['path']+'#image','contentUrl':base+cap['path'],'width':cap['width'],'height':cap['height'],'caption':capture_alt(cap,lang),'creditText':cap['creditText'],'isBasedOn':cap['sourceUrl'],'description':capture_label(cap,lang)}
        item={'@type':'CreativeWork','@id':project_id,'name':r['title'],'url':project_id,'isBasedOn':r['original'],'description':r['label']+' · '+r['creditText'],'citation':list(dict.fromkeys(r['links'])),'inLanguage':lang,**({'image':im} if reference_image_allowed(r['image']) else {})}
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
    d=DOCS[lang];return {'sourceRevision':d['sourceRevision'],'source':d['source'],'inLanguage':lang,'count':d['count'],'recordCount':len(d['records']),'references':[public_reference_record(r,lang) for r in d['records']]}
