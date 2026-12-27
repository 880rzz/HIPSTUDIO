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
def reference_image_allowed(path):return path in PUBLISHABLE
def reference_render_markup(markup,lang):
    # A missing cleared image is represented by a transparent source link,
    # never by an invented or unlicensed photograph. The rest of the card,
    # IDs, authorship, role, source references and chronology remain intact.
    def replace(m):
        tag,path=m.group(0),m.group(1)
        if path in PUBLISHABLE:return tag
        assert path in ASSETS,path
        r=next((x for x in DOCS[lang]['records'] if x['image']==path),None)
        assert r is not None,path
        copy=t(lang,'Az eredeti megjelenés megtekintése','View the original publication','Originalveröffentlichung ansehen')
        return '<a class="hs-reference-source-only" data-reference-image-withheld="true" href="'+e(r['original'])+'" rel="noopener noreferrer" target="_blank">'+e(copy)+'</a>'
    return re.sub(r'<img\b[^>]*\bsrc="(/assets/focus-reference-archive/[^"]+)"[^>]*>',replace,markup)
def public_reference_record(r):
    if reference_image_allowed(r['image']):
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

def render(lang):
    d=DOCS[lang];count=d['count'];
    intro=t(lang,'A csapatunk munkái egyetlen időrendben: a HIPStudio korabeli produkciói, alapítónk Bánhalmi Norbert, Speier Vikó, a VIPACH és szakmai partnereink önálló projektjei. Minden történethez megnevezzük az eredeti forrást és az alkotót, ha az igazolható.',
        'Our team’s work in a single chronology: historical HIPStudio productions, independent projects by founder Norbert Bánhalmi, Vikó Speier, VIPACH and our professional partners. Each story names its original source and creator where verified.',
        'Die Arbeiten unseres Teams in einer Chronologie: frühere HIPStudio-Produktionen, eigenständige Projekte unseres Gründers Norbert Bánhalmi, von Vikó Speier, VIPACH und unseren Fachpartnern. Zu jeder Geschichte nennen wir die Originalquelle und den Urheber, sofern belegt.')
    guide=t(lang,f'Keresés {count} referenciában',f'Search {count} references',f'{count} Referenzen durchsuchen')
    hint=t(lang,'Írjon be legalább két karaktert: nevet, projektet vagy évet.','Enter at least two characters: a name, project or year.','Geben Sie mindestens zwei Zeichen ein: Name, Projekt oder Jahr.')
    matching=t(lang,'találat','matches','Treffer');more=t(lang,'Az első 25 találat látható. Pontosítsa keresését.','The first 25 matches are shown. Refine your search.','Die ersten 25 Treffer werden angezeigt. Präzisieren Sie die Suche.')
    search=f'<div class="hs-archive-search" data-archive-search hidden data-count-label="{e(matching)}" data-more-label="{e(more)}"><label for="hs-archive-query">{e(guide)}</label><input id="hs-archive-query" type="search" autocomplete="off" aria-controls="hs-archive-results" aria-describedby="hs-archive-hint"><p id="hs-archive-hint">{e(hint)}</p><p data-archive-count role="status" aria-live="polite"></p><ul id="hs-archive-results" data-archive-results></ul></div>'
    jumps=[]
    for y in d['years']:
        name=y['year'] if y['year'].isdigit() else t(lang,'Pontos dátum nélkül','Date not verified','Datum nicht bestätigt')
        jumps.append(f'<a href="#public-reference-{e(y["year"])}" class="hs-text-link">{e(name)} ({y["rows"]})</a>')
    nav=f'<nav aria-label="{e(t(lang,"Referenciák évei","Reference years","Referenzjahre"))}" class="hs-section-nav hs-year-nav">{"".join(jumps)}</nav>'
    # The Wikimedia index is part of the original evidence presentation. The chronology remains the sole archive.
    return reference_render_markup(f'<span id="studio-history"></span><span id="team-references"></span><div id="reference-menu" tabindex="-1"><p>{e(intro)}</p><nav class="hs-section-nav"><a href="#wikipedia-uses">{t(lang,"Portrék a Wikipédián","Portraits on Wikipedia","Porträts auf Wikipedia")}</a><a href="#public-reference-catalog">{t(lang,"Összes referencia","All references","Alle Referenzen")}</a></nav></div>'+d['wiki']+f'<section id="public-reference-catalog" aria-labelledby="public-reference-title"><h2 id="public-reference-title">{t(lang,"Összes referencia","All references","Alle Referenzen")}</h2><p>{e(t(lang,"Válassza ki a keresett évet.","Choose a year to explore.","Wählen Sie das gewünschte Jahr aus."))}</p>{search}{nav}'+''.join(y['html'] for y in d['years'])+'</section>',lang)

def schema_list(lang,page_url,org_id,norbert_id,viko_id,partner_org_id,base):
    records=DOCS[lang]['records'];values=[]
    for r in records:
        project_id=page_url+'#'+r['id'];m=ASSETS[r['image']]
        im={'@type':'ImageObject','@id':base+r['image']+'#image','contentUrl':base+r['image'],'width':m['width'],'height':m['height'],'caption':r['alt'],'isBasedOn':list(dict.fromkeys([m['from'],m['reuseDecision']['source']]))}
        # Only exact source-image metadata whose published values agree is imported.
        im.update(m.get('sourceImageMetadata',{}))
        if m.get('credit'):im['creditText']=m['credit']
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
    d=DOCS[lang];return {'sourceRevision':d['sourceRevision'],'source':d['source'],'inLanguage':lang,'count':d['count'],'recordCount':len(d['records']),'references':[public_reference_record(r) for r in d['records']]}
