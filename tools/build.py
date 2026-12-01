import hashlib, html, json, pathlib, urllib.request, time
from html.parser import HTMLParser
BASE="https://mf078.github.io"
OUT=pathlib.Path("_site")
LEGACY={"20575219","18977805"}
APPROVED={"21613054","22691513","18814538","21966128","21670671","21670271","21648294","21612106","20575292","20575219","18977805","18846423","18846124","18758281"}
def get(url):
    if not url.startswith("https://zenodo.org/"): raise ValueError(url)
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"PRFF-publication-portal/1.0"}),timeout=90) as r: return r.read()
        except Exception:
            if i==2: raise
            time.sleep(3*(i+1))
class Plain(HTMLParser):
    def __init__(self): super().__init__(); self.parts=[]
    def handle_data(self,d): self.parts.append(d)
    def handle_starttag(self,t,a):
        if t in ("p","li","br","div"): self.parts.append("\n")
def plain(s):
    p=Plain(); p.feed(s); return p.parts
def esc(s): return html.escape(str(s),quote=True)
def write(path,s):
    p=OUT/path; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(s,encoding="utf-8")
def page(title,body,meta=""):
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+esc(title)+'</title>'+meta+'<link rel="stylesheet" href="/assets/style.css"></head><body><header><a href="/">PRFF · Research publications</a></header><main>'+body+'</main><footer><a href="https://zenodo.org/communities/prff/">Zenodo archive</a> · <a href="https://orcid.org/0009-0006-2468-0938">ORCID</a> · <a href="/privacy/">Privacy</a></footer><script src="/assets/stats.js" defer></script></body></html>'
def meta(k,v): return '<meta name="'+k+'" content="'+esc(v)+'">\n'
def main():
    records=json.loads(pathlib.Path("config/publications.json").read_text(encoding="utf-8"))["hits"]
    if records["total"]!=len(records["hits"]): raise RuntimeError("Pagination required")
    found={}; urls=[BASE+"/"]
    for r in records["hits"]:
        m=r["metadata"]; cid=str(r["conceptrecid"])
        if cid not in APPROVED: continue
        if cid in found: raise RuntimeError("Duplicate concept "+cid)
        if r["status"]!="published" or m["access_right"]!="open" or m["license"]["id"]!="cc-by-4.0" or m["resource_type"]["type"]!="publication": raise RuntimeError("Unexpected record "+cid)
        if not any(c.get("orcid")=="0009-0006-2468-0938" for c in m["creators"]): raise RuntimeError("Author mismatch")
        pdfs=[f for f in r["files"] if f["key"].lower().endswith(".pdf")]
        if cid=="18814538": pdfs=[f for f in pdfs if f["key"].endswith("v3.pdf")]
        if len(pdfs)!=1: raise RuntimeError("Ambiguous PDF "+cid)
        f=pdfs[0]; print("Downloading PDF",r["id"],f["key"],flush=True)
        try: data=get(f["links"]["self"])
        except Exception:
            from urllib.parse import quote
            data=get("https://zenodo.org/records/"+str(r["id"])+"/files/"+quote(f["key"],safe="")+"?download=1")
        alg,digest=f["checksum"].split(":")
        if not data.startswith(b"%PDF-") or len(data)!=f["size"] or hashlib.new(alg,data).hexdigest()!=digest: raise RuntimeError("PDF integrity failure "+cid)
        path="papers/"+cid+"/"; pdf=path+str(r["id"])+".pdf"; (OUT/path).mkdir(parents=True,exist_ok=True); (OUT/pdf).write_bytes(data)
        title=m["title"]; doi=r["doi"]; date=m["publication_date"]; authors=[c["name"] for c in m["creators"]]; author="; ".join(authors); version=m.get("version",""); category="Legacy" if cid in LEGACY else "Current"
        tags=meta("citation_title",title)+''.join(meta("citation_author",a) for a in authors)+meta("citation_publication_date",date.replace("-","/"))+meta("citation_doi",doi)+meta("citation_pdf_url",BASE+"/"+pdf)
        abstract=''.join(plain(m["description"])).strip()
        body='<p class="label">'+category+' · Preprint</p><h1>'+esc(title)+'</h1><p>'+esc(author)+' · '+esc(date)+(' · Version '+esc(version) if version else '')+'</p><p><a href="/'+pdf+'" data-goatcounter-click="pdf-'+cid+'" data-goatcounter-title="'+esc(title)+'" data-goatcounter-no-session="1">Full text (PDF)</a> · <a href="https://doi.org/'+esc(doi)+'">DOI: '+esc(doi)+'</a></p><h2>Abstract</h2><div class="abstract">'+esc(abstract)+'</div><p>License: <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. <a href="https://doi.org/'+esc(r["conceptdoi"])+'">Version history</a>.</p>'
        write(path+"index.html",page(title,body,tags)); urls.append(BASE+"/"+path)
        found[cid]=(title,date,path,doi,pdf)
    if set(found)!=APPROVED: raise RuntimeError("Missing approved records: "+str(APPROVED-set(found)))
    body='<h1>Phase Relational Field Framework (PRFF)</h1><p>Matthew Alexander Firtl — Independent Researcher</p><p>Independent foundational physics research on the constitutive and phase-relational description of fields, matter, gravitation, and spacetime.</p><p><a href="https://orcid.org/0009-0006-2468-0938">ORCID</a> · <a href="https://zenodo.org/communities/prff/">Zenodo Community</a></p>'
    for cat in ("Current","Legacy"):
        body+='<h2>'+cat+' research</h2>'
        if cat=="Legacy": body+='<p>Earlier research preserved for historical continuity; not a statement of the current framework.</p>'
        for cid,(title,date,path,doi,pdf) in sorted(found.items(),key=lambda x:x[1][1],reverse=True):
            if (cid in LEGACY)!=(cat=="Legacy"): continue
            body+='<article><a href="/'+path+'">'+esc(title)+'</a><small>'+esc(date)+' · <a href="/'+esc(pdf)+'" data-goatcounter-click="pdf-'+cid+'" data-goatcounter-title="'+esc(title)+'" data-goatcounter-no-session="1">Full text (PDF)</a> · <a href="https://doi.org/'+esc(doi)+'">DOI</a></small></article>'
    write("index.html",page("Phase Relational Field Framework",body))
    write("assets/style.css","body{max-width:850px;margin:auto;padding:36px 24px;font:18px/1.65 Georgia,serif;color:#202b36;background:white}a{color:#245681}header,footer{border-bottom:1px solid #ccd2d8;padding:14px 0;font:15px/1.5 system-ui}footer{border-top:1px solid #ccd2d8;border-bottom:0;margin-top:40px}h1{font-size:2rem;line-height:1.2;font-weight:normal}h2{font-weight:normal;margin-top:2em}article{padding:14px 0;border-bottom:1px solid #e1e5e9}small{display:block;color:#52606b}.abstract{white-space:pre-wrap}.label{font:14px system-ui;color:#52606b}")
    write("robots.txt","User-agent: *\nAllow: /\nSitemap: "+BASE+"/sitemap.xml\n")
    write("sitemap.xml",'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join("<url><loc>"+u+"</loc></url>" for u in urls)+"</urlset>")
    write("assets/stats.js","(() => {\n  try {\n    localStorage.removeItem(\"prff-analytics-consent\");\n    for (const entry of document.cookie.split(\";\")) {\n      const n = entry.split(\"=\")[0].trim();\n      if (/^_ga(?:_|$)/.test(n)) {\n        document.cookie=n+\"=; Max-Age=0; Path=/\";\n        document.cookie=n+\"=; Max-Age=0; Path=/; Domain=\"+location.hostname;\n      }\n    }\n  } catch {}\n  if (navigator.globalPrivacyControl === true || navigator.doNotTrack === \"1\" || window.doNotTrack === \"1\" || location.pathname.startsWith(\"/privacy/\")) return;\n  window.goatcounter = {path: location.pathname, referrer: function(r) { try { return new URL(r).origin; } catch { return \"\"; } }};\n  const s=document.createElement(\"script\");\n  s.dataset.goatcounter=\"https://mf078.goatcounter.com/count\";\n  s.async=true;\n  s.src=\"https://gc.zgo.at/count.js\";\n  document.head.appendChild(s);\n})();")
    write("privacy/index.html",page("Privacy information","<h1>Privacy information</h1><p>This independent research portal uses GoatCounter to collect aggregate statistics about page visits and PDF link clicks. The analytics integration does not use tracking cookies or advertising profiles. GoatCounter processes technical request information to produce statistics, including approximate country, browser and referral source. This site sends page paths without query strings and referral origins rather than full referral URLs. Analytics is not loaded when the browser signals Global Privacy Control or Do Not Track, or on this privacy page. You can also use a browser content blocker.</p><p>See <a href=\"https://www.goatcounter.com/privacy\">GoatCounter privacy information</a> and the <a href=\"https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement\">GitHub privacy statement</a> for hosting and service processing. Website operator: Matthew Alexander Firtl, independent researcher. <a href=\"https://orcid.org/0009-0006-2468-0938\">Researcher profile</a>.</p>"))

    write(".nojekyll","")
    write("googlefd5cd278d9b678ff.html","google-site-verification: googlefd5cd278d9b678ff.html")
    print("Generated",len(found),"publication pages with verified PDFs")
if __name__=="__main__": main()
