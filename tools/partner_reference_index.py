# coding: utf-8
"""Render independently attributed partner evidence without transferring client relationships."""
from collections import defaultdict
import gzip,json
from pathlib import Path
from html import escape
R=Path(__file__).resolve().parents[1]
P=json.loads(gzip.decompress((R/'content/partner-reference-index.json.gz').read_bytes()))
ITEMS=P['items']; URLS=P['urls']; BY_HIP=defaultdict(list)
for item in ITEMS:
    if 'existingHipIndex' in item: BY_HIP[item['existingHipIndex']].append(item)
KINDS={
'hip_archive':('HIPStudio korábbi dokumentált munkája','HIPStudio documented previous work','Dokumentierte frühere HIPStudio-Arbeit'),
'norbert':('Bánhalmi Norbert · eredeti szakmai kredit','Norbert Bánhalmi · original professional credit','Norbert Bánhalmi · ursprünglicher Fachcredit'),
'viko':('Speier Vikó · eredeti szakmai kredit','Vikó Speier · original professional credit','Vikó Speier · ursprünglicher Fachcredit'),
'joint':('Bánhalmi Norbert és Speier Vikó · eredeti kreditek','Norbert Bánhalmi and Vikó Speier · original credits','Norbert Bánhalmi und Vikó Speier · ursprüngliche Credits'),
'norbert_appearance':('Bánhalmi Norbert · személyes megjelenés','Norbert Bánhalmi · personal appearance','Norbert Bánhalmi · persönliche Veröffentlichung'),
'viko_appearance':('Speier Vikó · személyes megjelenés','Vikó Speier · personal appearance','Vikó Speier · persönliche Veröffentlichung'),
'network':('BANHALMI Photography · partneri referenciák','BANHALMI Photography · partner references','BANHALMI Photography · Partnerreferenzen')}
L={'hu':0,'en':1,'de':2}
def t(lang,a,b,c):return (a,b,c)[L[lang]]
def e(x):return escape(str(x),quote=True)
def source(item,lang):return P['source']+P['sourceRoutes'][lang]+'#'+item['id']
def label(item,lang):return KINDS[item['kind']][L[lang]]
def link(url,title):return f'<a href="{e(url)}" rel="noopener noreferrer">{e(title)} <span aria-hidden="true">↗</span></a>'
def row(item,lang,exclude_urls=()):
    name,meta,pub=item['fields'][lang]
    summary=item.get('summary',{}).get(lang,'')
    story_label=t(lang,'A projekt története:','Project story:','Projektgeschichte:') if item['kind']=='hip_archive' else t(lang,'Partnerünk beszámolója:','From our partner’s project account:','Aus dem Projektbericht unseres Partners:')
    summary_html=(f'<p data-attributed-story="{e(item["kind"])}"><strong>{e(story_label)}</strong> {e(summary)}</p>' if summary else '')
    links=''.join(link(URLS[i],text) for i,text in item['sources'][lang] if URLS[i] not in exclude_urls)
    origin=link(source(item,lang),t(lang,'Eredeti referencia, képek és részletes leírás','Original reference, images and full details','Originalreferenz, Bilder und ausführliche Beschreibung'))
    return f'<article class="hs-partner-card" id="partner-{e(item["id"])}" data-archive-year="{e(item["year"])}"><p class="hs-partner-role">{e(label(item,lang))}</p><h3>{e(name)}</h3><p>{e(meta)}</p><p>{e(pub)}</p>{summary_html}<details class="hs-evidence-links"><summary>{t(lang,"További eredeti források","Additional original sources","Weitere Originalquellen")}</summary><div class="hs-source-links">{origin}{links}</div></details></article>'
def extra_sources(i,lang,exclude_urls=()):
    records=BY_HIP.get(i,[])
    if not records:return ''
    return f'<details class="hs-evidence-links"><summary>{t(lang,"Kapcsolódó referenciák","Related references","Verwandte Referenzen")} ({len(records)})</summary>'+''.join(row(x,lang,exclude_urls) for x in records)+'</details>'
def render_partner(lang):
    groups=defaultdict(list)
    for x in ITEMS:
        if 'existingHipIndex' not in x:groups[x['year']].append(x)
    years=sorted(groups,key=lambda y:int(y) if y.isdigit() else -1,reverse=True)
    sections=[];jumps=[]
    for y in years:
        name=y if y.isdigit() else t(lang,'Pontos dátum nélkül','Date not verified','Datum nicht bestätigt')
        year_id='archive-year-'+(y if y.isdigit() else 'undated')
        jumps.append(f'<a href="#{year_id}" class="hs-text-link">{e(name)} ({len(groups[y])})</a>')
        sections.append(f'<details class="hs-reference-year" id="{year_id}" name="hs-archive-years"><summary>{e(name)} <span>({len(groups[y])})</span></summary><div class="hs-partner-grid">'+''.join(row(x,lang) for x in groups[y])+'</div></details>')
    guide=t(lang,'Keresés 293 referenciabejegyzés között','Search 293 reference entries','293 Referenzeinträge durchsuchen')
    hint=t(lang,'Írjon be legalább két karaktert: nevet, projektet vagy évet.','Enter at least two characters: a name, project or year.','Geben Sie mindestens zwei Zeichen ein: Name, Projekt oder Jahr.')
    count=t(lang,'találat','matches','Treffer')
    more=t(lang,'Az első 25 találat látható. Pontosítsa a keresést.','The first 25 matches are shown. Refine your search.','Die ersten 25 Treffer werden angezeigt. Präzisieren Sie die Suche.')
    search=f'<div class="hs-archive-search" data-archive-search hidden data-count-label="{e(count)}" data-more-label="{e(more)}"><label for="hs-archive-query">{e(guide)}</label><input id="hs-archive-query" type="search" autocomplete="off" aria-controls="hs-archive-results" aria-describedby="hs-archive-hint"><p id="hs-archive-hint">{e(hint)}</p><p data-archive-count role="status" aria-live="polite"></p><ul id="hs-archive-results" data-archive-results></ul></div>'
    nav=f'<nav aria-label="{e(t(lang,"Referenciák évei","Reference years","Referenzjahre"))}" class="hs-section-nav hs-year-nav">{"".join(jumps)}</nav>'
    return f'<p>{t(lang,"Ismerje meg alapítónk, Bánhalmi Norbert, valamint Speier Vikó és a BANHALMI Photography szakmai munkáit is. Önálló vállalkozásokként működünk együtt, ezért az egyes történeteknél a tényleges alkotókat és közreműködőket nevezzük meg. Ezeket a tapasztalatokat hozzuk a közös produkciókba.","Explore the work of our founder Norbert Bánhalmi, Vikó Speier and BANHALMI Photography. We collaborate as independent businesses, so each story names the actual creators and contributors. This is the experience we bring to joint productions.","Entdecken Sie auch die Arbeiten unseres Gründers Norbert Bánhalmi, von Vikó Speier und BANHALMI Photography. Wir arbeiten als eigenständige Unternehmen zusammen; deshalb nennen wir bei jeder Geschichte die tatsächlichen Urheber und Mitwirkenden. Diese Erfahrung bringen wir in gemeinsame Produktionen ein.")}</p>'+search+nav+''.join(sections)

def schema_list(lang,page_url,org_id,norbert_id,viko_id,partner_org_id):
    values=[]
    for x in ITEMS:
        if 'existingHipIndex' in x:continue
        name,meta,pub=x['fields'][lang]
        item={'@type':'CreativeWork','@id':source(x,lang),'name':name,'url':source(x,lang),'isBasedOn':source(x,lang),'creditText':meta,'citation':[URLS[i] for i,_ in x['sources'][lang]],'description':label(x,lang)+' · '+x.get('summary',{}).get(lang,'')}
        if x['kind'] in ('norbert','norbert_appearance'):item['about']={'@id':norbert_id}
        elif x['kind'] in ('viko','viko_appearance'):item['about']={'@id':viko_id}
        elif x['kind']=='joint':item['about']=[{'@id':norbert_id},{'@id':viko_id}]
        elif x['kind']=='hip_archive':item['about']={'@id':org_id}
        else:item['about']={'@id':partner_org_id}
        if x['year'].isdigit():item['temporalCoverage']=x['year']
        values.append({'@type':'ListItem','position':len(values)+1,'item':item})
    return {'@type':'ItemList','@id':page_url+'#partner-evidence','name':t(lang,'Alapítói és partneri referenciák','Founder and partner references','Gründer- und Partnerreferenzen'),'numberOfItems':len(values),'itemListElement':values}
