"""Whitelist local first-party Wix dossier renditions; remove direct Wix navigation."""
from pathlib import Path
from urllib.parse import urlsplit
from html import escape,unescape
import hashlib,json,re,shutil
R=Path(__file__).resolve().parents[1]
W=json.loads((R/'content/focus-wix-local-sources.json').read_text())
DOCS={x['sourceUrl']:x for x in W['documents']}
SOURCES={x['sourceUrl']:x for x in W['mappedSourceLinks']}
LEGACY={x['sourceUrl']:x for x in W['legacyRoutes']}
ROUTES=json.loads((R/'content/photography-focus.json').read_text())['routes']
assert len(DOCS)==2 and len(SOURCES)==10 and len(LEGACY)==2
def wix_url(url):
    h=urlsplit(url).hostname or ''
    return any(h==x or h.endswith('.'+x) for x in ('wixsite.com','wixstatic.com','wix.com','wixpress.com','wixapps.net'))
def map_source(url,lang):
    url=unescape(url)
    bare=url.split('#',1)[0]
    if bare in DOCS:
        frag=url[len(bare):]
        assert not frag or re.fullmatch(r'#page=\d+',frag) and 1<=int(frag.split('=')[1])<=DOCS[bare]['pages'],url
        return DOCS[bare]['paths'][lang]+('#page-'+frag.split('=')[1] if frag else '')
    if url in SOURCES:return SOURCES[url]['path']
    if url in LEGACY:
        v=LEGACY[url];return ROUTES[v['routeKey']][lang]+v['fragment']
    if wix_url(url):return None
    return url
def canonical(url,lang,base):
    value=map_source(url,lang)
    return base+value if value and value.startswith('/') else value
def publish_documents(destination):
    summary=json.loads((R/'content/focus-wix-archive-summaries.json').read_text())
    for key,record in zip(('history','profile'),DOCS.values()):
        data=summary[key]
        for lang,path in record['paths'].items():
            title=data['title'][lang]
            label={'hu':'Helyi történeti forrásösszefoglaló – nem az eredeti dokumentum és nem aktuális ajánlat.','en':'Local historical source summary – not the original document or a current offer.','de':'Lokale historische Quellenzusammenfassung – nicht das Originaldokument und kein aktuelles Angebot.'}[lang]
            sections=''.join(f'<section id="page-{number}"><h2>{escape({"hu":"Eredeti oldal","en":"Original page","de":"Originalseite"}[lang])} {number}</h2><p>{escape(body[lang])}</p></section>' for number,body in data['pages'].items())
            links=' · '.join(f'<a href="{ROUTES[k][lang]}">{escape({"about":{"hu":"Rólunk","en":"About","de":"Über uns"},"references":{"hu":"Referenciák","en":"References","de":"Referenzen"},"contact":{"hu":"Kapcsolat","en":"Contact","de":"Kontakt"},"stream":{"hu":"Közvetítés","en":"Streaming","de":"Livestreaming"}}[k][lang])}</a>' for k in ('about','references','contact','stream'))
            p=destination/path.lstrip('/');p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text(f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>{escape(title)}</title><link rel="stylesheet" href="/assets/photography-focus.css"></head><body class="hs-focus"><main class="hs-wrap hs-section"><h1>{escape(title)}</h1><p>{escape(label)}</p>{sections}<nav>{links}</nav></main></body></html>')
    (destination/'archive-documents.json').write_text(json.dumps({'scope':W['scope'],'documents':W['documents']},ensure_ascii=False,indent=2)+'\n')
def is_changed_source(v,lang):
    return isinstance(v,str) and v.startswith('https://') and map_source(v,lang)!=v
def rewrite_machine(value,lang,base,schema=False):
    if isinstance(value,list):return [rewrite_machine(v,lang,base,schema) for v in value]
    if not isinstance(value,dict):return value
    out={}; provenance=[]
    for k,v in value.items():
        if k in ('links','citation'):
            if isinstance(v,list):
                items=[]
                for x in v:
                    if is_changed_source(x,lang):
                        provenance.append(x);target=canonical(x,lang,base)
                        if target:items.append(target)
                    else:items.append(rewrite_machine(x,lang,base,schema))
                out[k]=items
            elif is_changed_source(v,lang):
                provenance.append(v);target=canonical(v,lang,base)
                if target:out[k]=target
            else:out[k]=rewrite_machine(v,lang,base,schema)
        elif k in ('original','url','@id') and is_changed_source(v,lang):
            provenance.append(v);target=canonical(v,lang,base)
            if target:out[k]=target
        else:out[k]=rewrite_machine(v,lang,base,schema)
    if provenance:
        if schema:
            # Schema.org isBasedOn records the historical source, not a clickable navigation link.
            existing=out.get('isBasedOn',[]);existing=existing if isinstance(existing,list) else [existing]
            out['isBasedOn']=list({json.dumps(x,sort_keys=True,ensure_ascii=False):x for x in existing+provenance}.values())
        else:out['originalSourceProvenance']=list(dict.fromkeys([*out.get('originalSourceProvenance',[]),*provenance]))
    return out
def localize_html(html,lang,base):
    local={'hu':'helyi archívum','en':'local archive','de':'lokales Archiv'}[lang]
    historical={'hu':'történeti forrásösszefoglaló','en':'historical source summary','de':'historische Quellenzusammenfassung'}[lang]
    def anchor(m):
        opening,href,tail,body=m.groups()
        if not is_changed_source(unescape(href),lang):return m.group(0)
        original=unescape(href);target=map_source(original,lang)
        if target is None:
            note={'hu':'forrásadat, nem külön letöltés','en':'source record, not a separate download','de':'Quellenangabe, kein separater Download'}[lang]
            return f'<span data-source-provenance="{escape(original,quote=True)}">{body} · {escape(note)}</span>'
        label=historical if original.split('#',1)[0] in DOCS else local
        return f'{opening}{escape(target,quote=True)}" data-source-provenance="{escape(original,quote=True)}"{tail}>{body}<span class="hs-source-archive-label"> · {escape(label)}</span></a>'
    html=re.sub(r'(<a\b[^>]*?\bhref=")([^"]+)"([^>]*?)>(.*?)</a>',anchor,html,flags=re.S|re.I)
    def ld(m):
        raw=json.loads(m[1]);return '<script type="application/ld+json">'+json.dumps(rewrite_machine(raw,lang,base,True),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+'</script>'
    html=re.sub(r'<script type="application/ld\+json">(.*?)</script>',ld,html,flags=re.S)
    return html
def localize_llms(text,base):
    def rep(m):
        u=m[0].rstrip(';,.)');tail=m[0][len(u):];target=canonical(u,'hu',base)
        return (target if target else '[original source URL retained in image-rights.json]')+tail
    return re.sub(r'https://[^\s<>"\]]+',lambda m:rep(m) if is_changed_source(m[0].rstrip(';,.)'),'hu') else m[0],text)
