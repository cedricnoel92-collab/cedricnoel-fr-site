#!/usr/bin/env python3
"""Génère le site auteur statique de Cédric Noël depuis catalogue.json.
Chaque nouveau livre ajouté au JSON génère sa page, sa carte et le sitemap.
Version test : noindex. Passer INDEXABLE=True au lancement public."""
import json, html, os, datetime, re, xml.etree.ElementTree as ET

SOURCE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(SOURCE)
SITE = "https://cedricnoel.fr"
INDEXABLE = True
data = json.load(open(os.path.join(SOURCE, "catalogue.json"), encoding="utf-8"))
books, questions = data["livres"], data["questions"]
# Préserver les dates des pages sans modification éditoriale.
today = datetime.date.today().isoformat()
sitemap_path = os.path.join(BASE, "sitemap.xml")
previous_dates = {}
if os.path.exists(sitemap_path):
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    previous_dates = {u.findtext("s:loc", namespaces=ns): u.findtext("s:lastmod", namespaces=ns)
                      for u in ET.parse(sitemap_path).getroot().findall("s:url", ns)}
changed_pages = set()

robots_meta = "" if INDEXABLE else '<meta name="robots" content="noindex, nofollow">'

CSS = """
:root{--ink:#1c2430;--muted:#5a6577;--accent:#b8860b;--bg:#faf8f3;--card:#fff;--line:#e6e0d2}
*{box-sizing:border-box}body{margin:0;font-family:Georgia,'Times New Roman',serif;color:var(--ink);background:var(--bg);line-height:1.65}
header.site{position:sticky;top:0;background:rgba(250,248,243,.94);border-bottom:1px solid var(--line);z-index:10}
nav{max-width:1080px;margin:auto;display:flex;gap:1.2rem;align-items:center;padding:.8rem 1rem;flex-wrap:wrap}
nav .brand{font-weight:bold;font-size:1.15rem;margin-right:auto}nav a{color:var(--ink);text-decoration:none}
nav a:hover{color:var(--accent)}main{max-width:1080px;margin:auto;padding:1.5rem 1rem 3rem}
h1{font-size:2.2rem;line-height:1.2}h2{margin-top:2.2rem}.lead{font-size:1.15rem;color:var(--muted)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:1.2rem;margin-top:1.5rem}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:1rem;transition:transform .25s,box-shadow .25s}
.card:hover{transform:translateY(-5px);box-shadow:0 14px 30px rgba(28,36,48,.12)}
.card img,.cover{width:100%;height:auto;border-radius:8px;display:block}
.card h3{margin:.8rem 0 .3rem;font-size:1.05rem}.tag{display:inline-block;background:#f3ead2;color:#7a5c00;border-radius:999px;padding:.1rem .6rem;font-size:.8rem;margin:.15rem .2rem 0 0}
.btn{display:inline-block;background:var(--ink);color:#fff;padding:.6rem 1.1rem;border-radius:999px;text-decoration:none;margin:.3rem .4rem .3rem 0}
.btn:hover{background:var(--accent)}.btn.alt{background:#fff;color:var(--ink);border:1px solid var(--ink)}
.book{display:grid;grid-template-columns:280px 1fr;gap:2rem;align-items:start}
.book-actions{display:flex;flex-wrap:wrap;gap:.45rem;margin:1rem 0}.book-actions .btn{margin:0;text-align:center}
.book-video{margin:1rem 0;max-width:340px}.book-video video{width:100%;height:auto;aspect-ratio:9/16;border-radius:12px;background:#000;display:block}.book-video figcaption{color:var(--muted);font-size:.92rem;margin-top:.5rem}
.card .card-action{margin:.8rem 0 0}.card .card-action .btn{margin:0}
.btn:focus-visible,nav a:focus-visible{outline:2px solid var(--ink);outline-offset:3px}
@media(max-width:700px){.book{grid-template-columns:minmax(0,1fr);gap:1rem}.book-cover .cover{width:auto;max-width:100%;max-height:min(230px,30vh);margin:auto;object-fit:contain}.book h1{font-size:clamp(1.55rem,6vw,2rem);margin:.25rem 0 .4rem}.book .lead{margin:.4rem 0}.book-actions .btn{flex:1 1 11rem}.book table{width:100%;overflow-wrap:anywhere}}
table{border-collapse:collapse}td,th{border:1px solid var(--line);padding:.45rem .8rem;text-align:left}
footer.site{border-top:1px solid var(--line);padding:1.5rem 1rem;text-align:center;color:var(--muted);font-size:.92rem}
footer.site a{color:var(--muted);margin:0 .5rem}.reveal{opacity:0;transform:translateY(14px);transition:opacity .6s,transform .6s}
.reveal.in{opacity:1;transform:none}@media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}.reveal{opacity:1;transform:none}}
details{border:1px solid var(--line);border-radius:10px;padding:.7rem 1rem;margin:.6rem 0;background:#fff}summary{cursor:pointer;font-weight:bold}
"""
JS = """
document.querySelectorAll('.reveal').forEach(el=>{new IntersectionObserver((e,o)=>{e.forEach(x=>{if(x.isIntersecting){x.target.classList.add('in');o.disconnect()}})},{threshold:.12}).observe(el)});
const f=document.getElementById('filtre');if(f){f.addEventListener('change',()=>{document.querySelectorAll('[data-theme]').forEach(c=>{c.style.display=(f.value==='tous'||c.dataset.theme===f.value)?'':'none'})})}
"""

OG_BRAND = "/og-image.jpg"  # image de marque sobre 1200x630, sans portrait ni prix
OG_BRAND_ALT = "Cédric Noël, professeur des écoles et auteur — IA, apprentissage, conscience et romans"

def jpeg_size(path):
    """Dimensions (largeur, hauteur) d'un JPEG, sans dépendance externe."""
    with open(path, "rb") as f:
        data = f.read()
    i = 2
    while i < len(data) - 9:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            h = int.from_bytes(data[i + 5:i + 7], "big")
            w = int.from_bytes(data[i + 7:i + 9], "big")
            return w, h
        i += 2 + int.from_bytes(data[i + 2:i + 4], "big")
    return None

def page(title, desc, canonical, body, jsonld=None, og_image=OG_BRAND, og_image_alt=OG_BRAND_ALT, og_type="website", extra_css=""):
    ld = f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ""
    size = jpeg_size(os.path.join(BASE, og_image.lstrip("/")))
    size_meta = f'<meta property="og:image:width" content="{size[0]}"><meta property="og:image:height" content="{size[1]}">' if size else ""
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{SITE}{canonical}">{robots_meta}
<meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}"><meta property="og:type" content="{og_type}"><meta property="og:url" content="{SITE}{canonical}"><meta property="og:image" content="{SITE}{og_image}">{size_meta}<meta property="og:image:alt" content="{html.escape(og_image_alt)}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{html.escape(title)}"><meta name="twitter:description" content="{html.escape(desc)}"><meta name="twitter:image" content="{SITE}{og_image}"><meta name="twitter:image:alt" content="{html.escape(og_image_alt)}">
<style>{CSS}{extra_css}</style>{ld}</head><body>
<header class="site"><nav aria-label="Navigation principale"><a class="brand" href="/">Cédric Noël</a>
<a href="/livres/">Livres</a><a href="/questions/">Questions</a><a href="/auteur/">L'auteur</a></nav></header>
<main>{body}</main>
<footer class="site"><p>© {datetime.date.today().year} Cédric Noël — Tous droits réservés. Les achats se concluent chez Amazon.fr selon ses conditions.</p>
<p><a href="/mentions-legales/">Mentions légales</a><a href="/confidentialite/">Confidentialité</a><a href="/accessibilite/">Accessibilité</a></p></footer>
<script>{JS}</script></body></html>"""

def write(path, content):
    full = os.path.join(BASE, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    if path.endswith("index.html"):
        # Une retouche du style commun ne change pas la date éditoriale.
        def editorial(text):
            return tuple(re.findall(r'<title>.*?</title>|<meta name="description"[^>]*>|<main>.*?</main>', text, flags=re.S))
        if not os.path.exists(full) or editorial(open(full, encoding="utf-8").read()) != editorial(content):
            changed_pages.add(SITE + "/" + path.removesuffix("index.html"))
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)

def card(b):
    return f"""<article class="card reveal" data-theme="{b['theme']}"><a href="/livres/{b['slug']}/">
<img src="/covers/{b['cover']}" alt="Couverture du livre {html.escape(b['titre'])} de Cédric Noël" loading="lazy"></a>
<h3><a href="/livres/{b['slug']}/">{html.escape(b['titre'])}</a></h3>
<p>{html.escape(b['accroche'])}</p><span class="tag">{html.escape(b['theme_label'])}</span>
<p class="card-action"><a class="btn alt" href="/livres/{b['slug']}/" aria-label="Découvrir {html.escape(b['titre'])}">Découvrir le livre</a></p></article>"""

person = {"@context":"https://schema.org","@type":"Person","@id":f"{SITE}/auteur/#cedric-noel",
 "name":"Cédric Noël","url":f"{SITE}/auteur/","jobTitle":"Professeur des écoles et auteur",
 "description":"Professeur des écoles et auteur de romans, essais et guides pratiques. Ses ouvrages abordent la réflexion, l'apprentissage, les histoires et le discernement.",
 "sameAs":["https://dealbooks.fr/auteur/cedric-noel","https://www.amazon.fr/stores/author/B0HW6X1PPK"]}
author_ref = {"@type":"Person","@id":person["@id"],"name":"Cédric Noël","url":person["url"]}
website_ref = {"@type":"WebSite","@id":f"{SITE}/#site","name":"Cédric Noël — Auteur","url":f"{SITE}/","inLanguage":"fr","author":author_ref}

def collection_ld(name, description, path, items):
    return {"@context":"https://schema.org","@type":"CollectionPage","name":name,
            "description":description,"url":f"{SITE}{path}","inLanguage":"fr",
            "author":author_ref,"isPartOf":website_ref,
            "mainEntity":{"@type":"ItemList","numberOfItems":len(items),
                          "itemListElement":[{"@type":"ListItem","position":i + 1,
                                              "name":item_name,"url":f"{SITE}{item_path}"}
                                             for i, (item_name, item_path) in enumerate(items)]}}

# Accueil
themes = sorted({(b["theme"], b["theme_label"]) for b in books})
body = f"""<h1>Des livres pour comprendre, apprendre et explorer.</h1>
<p class="lead">Intelligence artificielle, conscience, philosophie, développement personnel, romans : des univers différents, une même curiosité. Par Cédric Noël, professeur des écoles et auteur.</p>
<h2>Explorer par thème</h2><p>{''.join(f'<a class="tag" href="/livres/?theme={t}">{html.escape(l)}</a>' for t,l in themes)}</p>
<h2>Les livres</h2><div class="grid">{''.join(card(b) for b in books)}</div>
<h2>Questions fréquentes des lecteurs</h2><ul>{''.join(f'<li><a href="/questions/{q["slug"]}/">{html.escape(q["question"])}</a></li>' for q in questions)}</ul>"""
write("index.html", page("Cédric Noël – Auteur de romans et d'essais",
 "Découvrez les univers de Cédric Noël : romans et thrillers, essais et réflexion, pédagogie et développement personnel.", "/", body, person))

# Catalogue
opts = '<option value="tous">Tous les thèmes</option>' + ''.join(f'<option value="{t}">{html.escape(l)}</option>' for t,l in themes)
body = f"""<h1>Les livres de Cédric Noël</h1><p class="lead">{len(books)} ouvrages, {len(themes)} thèmes, des publics variés : enseignants, professionnels, lecteurs de philosophie et de thrillers.</p>
<label for="filtre">Filtrer par thème</label> <select id="filtre">{opts}</select>
<div class="grid">{''.join(card(b) for b in books)}</div>"""
write("livres/index.html", page("Livres de Cédric Noël – Essais, romans et guides",
 "Découvrez les livres de Cédric Noël : essais sur l’IA, apprentissage, conscience, organisation, thrillers psychologiques.", "/livres/", body,
 collection_ld("Les livres de Cédric Noël",
               "Découvrez les livres de Cédric Noël : essais sur l’IA, apprentissage, conscience, organisation, thrillers psychologiques.",
               "/livres/", [(b["titre"], f"/livres/{b['slug']}/") for b in books])))

# Fiches livres
for b in books:
    formats = []
    if b.get("broche"): formats.append(("Voir le broché sur Amazon", b["broche"]))
    if b.get("kindle"): formats.append(("Voir l'édition Kindle sur Amazon", b["kindle"]))
    boutons = "".join(f'<a class="btn" href="{u}" rel="noopener">{n}</a>' for n,u in formats)
    related = [q for q in questions if q["livre"] == b["slug"]]
    resources = ('<section aria-label="Ressources complémentaires"><h2>Pour aller plus loin</h2><ul>' +
                 ''.join(f'<li><a href="/questions/{q["slug"]}/">{html.escape(q["question"])}</a></li>' for q in related) +
                 '</ul></section>') if related else ""
    note = f"<p><em>{html.escape(b['broche_note'])}</em></p>" if b.get("broche_note") else ""
    by_slug = {x["slug"]: x for x in books}
    lectures = ('<section aria-label="Lectures complémentaires"><h2>Pour prolonger la lecture</h2><ul>' +
                ''.join(f'<li><a href="/livres/{l["slug"]}/">{html.escape(by_slug[l["slug"]]["titre"])}</a> — {html.escape(l["texte"])}</li>'
                        for l in b.get("lectures", []) if l["slug"] in by_slug) +
                '</ul></section>') if b.get("lectures") else ""
    rows = f"<tr><th>Public</th><td>{html.escape(b['public'])}</td></tr><tr><th>Thème</th><td>{html.escape(b['theme_label'])}</td></tr>"
    if b.get("pages"): rows += f"<tr><th>Pages (broché)</th><td>{b['pages']}</td></tr>"
    if b.get("isbn"): rows += f"<tr><th>ISBN (broché)</th><td>{b['isbn']}</td></tr>"
    rows += f"<tr><th>Parution</th><td>{b['date_fr']}</td></tr>"
    work = []
    if b.get("broche"):
        w = {"@type":"Book","bookFormat":"https://schema.org/Paperback","url":b["broche"]}
        if b.get("isbn"): w["isbn"] = b["isbn"]
        if b.get("pages"): w["numberOfPages"] = b["pages"]
        work.append(w)
    if b.get("kindle"): work.append({"@type":"Book","bookFormat":"https://schema.org/EBook","url":b["kindle"]})
    ld = {"@context":"https://schema.org","@type":"Book","@id":f"{SITE}/livres/{b['slug']}/#book","name":b["titre"],
          "author":author_ref,"inLanguage":"fr",
          "datePublished":b["date"],"description":b["resume"],"image":f"{SITE}/covers/{b['cover']}","workExample":work}
    video_html = ""
    if b.get("video"):
        ld["subjectOf"] = {"@type":"VideoObject","name":f"{b['titre']} — vidéo de présentation",
                           "description":b.get("video_legende") or b["accroche"],"thumbnailUrl":f"{SITE}/covers/{b['cover']}",
                           "uploadDate":"2026-12-29","duration":b.get("video_duree","PT32S"),"contentUrl":f"{SITE}{b['video']}"}
        legende = f'<figcaption>{html.escape(b["video_legende"])}</figcaption>' if b.get("video_legende") else ""
        video_html = (f'<h2>Le livre en vidéo</h2><figure class="book-video">'
                      f'<video controls playsinline preload="metadata" poster="/covers/{b["cover"]}" '
                      f'aria-label="Vidéo de présentation du livre {html.escape(b["titre"])} de Cédric Noël">'
                      f'<source src="{b["video"]}" type="video/mp4">'
                      f'Votre navigateur ne peut pas lire cette vidéo. '
                      f'<a href="{b["video"]}">Télécharger la vidéo de présentation</a>.</video>'
                      f'{legende}</figure>')
    body = f"""<article class="book"><div class="book-cover"><img class="cover" src="/covers/{b['cover']}" alt="Couverture du livre {html.escape(b['titre'])} de Cédric Noël"></div>
<div><h1>{html.escape(b['titre'])}</h1><p class="lead">{html.escape(b['accroche'])}</p><div class="book-actions" aria-label="Formats disponibles">{boutons}</div>{note}
<ul>{''.join(f'<li>{html.escape(x)}</li>' for x in b.get('benefices',[]))}</ul><p>{html.escape(b['resume'])}</p>
<h2>Un exemple de ce que vous découvrirez</h2><p>{html.escape(b.get('exemple',''))}</p>{''.join(f'<img class="cover" src="{a[chr(115)+chr(114)+chr(99)]}" alt="{html.escape(a[chr(97)+chr(108)+chr(116)])}" loading="lazy">' for a in b.get('apercus',[]))}{video_html}{resources}{lectures}<table>{rows}</table><p>{boutons}</p>
<p>Les prix et la disponibilité sont vérifiés sur Amazon.fr, où l'achat se conclut selon ses conditions.</p></div></article>"""
    write(f"livres/{b['slug']}/index.html", page(f"{b['titre']} — Cédric Noël", b["accroche"], f"/livres/{b['slug']}/", body, ld,
          og_image=f"/covers/{b['cover']}", og_image_alt=f"Couverture du livre {b['titre']} de Cédric Noël", og_type="book"))

# Auteur : quatre univers, nourris par le catalogue réel.
author_universes = [
    ("Romans et thrillers", "Mystères, secrets et tension psychologique : des histoires qui invitent à tourner la page.",
     {"thriller", "roman", "fiction", "policier"}),
    ("Essais et réflexion", "Explorer les questions de société, la technologie, la conscience et le discernement.",
     {"conscience", "discernement", "prospective", "essai", "philosophie"}),
    ("Pédagogie et développement personnel", "Des outils pour apprendre, transmettre et mieux s'organiser au quotidien.",
     {"pedagogie", "organisation", "developpement-personnel", "guide"}),
    ("Jeunesse et famille", "Des livres illustrés pour éveiller la curiosité, créer et partager des moments ensemble.",
     {"jeunesse", "famille", "humour", "coloriage"}),
]

def author_book(b):
    title = html.escape(b["titre"])
    slug = html.escape(b["slug"], quote=True)
    cover = html.escape(b["cover"], quote=True)
    return (f'<li><a href="/livres/{slug}/"><img src="/covers/{cover}" alt="" loading="lazy">'
            f'<span>{title}</span></a></li>')

def author_universe(title, description, selected):
    if not selected:
        return ""
    return (f'<article class="card author-universe"><h3>{html.escape(title)}</h3>'
            f'<p>{html.escape(description)}</p><ul class="author-covers">'
            + "".join(author_book(b) for b in selected) + '</ul></article>')

universes = []
assigned = set()
for title, description, group in author_universes:
    selected = [b for b in books if b["theme"] in group and b["slug"] not in assigned]
    universes.append(author_universe(title, description, selected))
    assigned.update(b["slug"] for b in selected)
remaining = [b for b in books if b["slug"] not in assigned]
if remaining:
    universes.append(author_universe("D’autres découvertes", "De nouveaux horizons de lecture.", remaining))

AUTHOR_CSS = """
.author-intro{max-width:760px;margin:0 auto 2.5rem;text-align:center;padding:1.75rem 0 0}
.author-kicker{font-size:.87rem;font-weight:bold;letter-spacing:.11em;text-transform:uppercase;color:#7a5c00;margin:0 0 .65rem}
.author-intro h1{font-size:clamp(1.9rem,5vw,2.7rem);margin:.35rem 0 .9rem}
.author-intro .lead{margin:0 auto 1.15rem;max-width:680px}
.author-intro .btn{margin:.5rem 0}
.author-universes{margin:2rem 0}
.author-universes h2{margin-bottom:.2rem}
.author-universes>p{margin-top:0;color:var(--muted)}
.author-universe-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1.2rem;margin-top:1.1rem}
.author-universe{display:flex;flex-direction:column;padding:1.4rem;min-width:0}
.author-universe h3{margin:0 0 .35rem;font-size:1.25rem}
.author-universe p{color:var(--muted);margin:0 0 1.05rem}
.author-covers{display:flex;flex-wrap:wrap;gap:.8rem;list-style:none;padding:0;margin:auto 0 0}
.author-covers li{width:calc((100% - 1.6rem)/3);min-width:0;max-width:140px}
.author-covers a{display:block;color:var(--ink);font-size:.88rem;line-height:1.35;text-decoration:none}
.author-covers a:hover span{text-decoration:underline}
.author-covers a:focus-visible{outline:2px solid var(--ink);outline-offset:3px}
.author-covers img{width:100%;height:auto;aspect-ratio:2/3;object-fit:contain;object-position:center bottom;background:var(--bg);margin-bottom:.5rem;border-radius:5px}
.author-links{border-top:1px solid var(--line);margin-top:2.5rem;padding-top:1.4rem;text-align:center}
.author-links h2{margin-top:0}
.author-links .btn:hover{color:var(--ink)}
@media(max-width:700px){.author-intro{padding:.75rem 0 0;margin-bottom:1.75rem;text-align:left}.author-universe-grid{grid-template-columns:minmax(0,1fr)}.author-universe{padding:1.1rem}.author-covers li{max-width:130px}.author-links .btn{margin:.25rem}}
"""
body = f"""<section class="author-intro" aria-labelledby="titre-auteur">
<p class="author-kicker">Professeur des écoles · Auteur</p>
<h1 id="titre-auteur">Cédric Noël, auteur aux multiples univers</h1>
<p class="lead">Professeur des écoles et auteur, j’explore à travers mes livres les questions qui nous font réfléchir, les histoires qui nous captivent et les moments qui nous rapprochent. Du thriller psychologique aux essais, en passant par les guides pratiques, chaque ouvrage invite à découvrir un univers différent.</p>
<a class="btn" href="/livres/">Découvrir tous mes livres</a>
</section>
<section class="author-video" aria-labelledby="video-auteur">
<h2 id="video-auteur">Présentation en vidéo</h2>
<figure class="book-video"><video controls playsinline preload="metadata" poster="/videos/presentation-auteur-poster.jpg" aria-label="Vidéo de présentation de Cédric Noël et de ses livres"><source src="/videos/presentation-auteur.mp4" type="video/mp4">Votre navigateur ne peut pas lire cette vidéo. <a href="/videos/presentation-auteur.mp4">Télécharger la vidéo de présentation</a>.</video></figure>
</section>
<section class="author-universes" aria-labelledby="univers-titre">
<h2 id="univers-titre">Mes univers d’écriture</h2>
<p>À chaque envie de lecture, un univers à explorer.</p>
<div class="author-universe-grid">{''.join(universes)}</div>
</section>
<section class="author-links" aria-labelledby="retrouver-auteur">
<h2 id="retrouver-auteur">Retrouver mes livres</h2>
<p>Découvrez l’ensemble de mes ouvrages et leurs éditions disponibles.</p>
<p><a class="btn alt" href="https://dealbooks.fr/auteur/cedric-noel" rel="noopener">Page auteur Dealbooks</a>
<a class="btn alt" href="https://www.amazon.fr/stores/author/B0HW6X1PPK" rel="noopener">Page auteur Amazon</a></p>
</section>"""
author_ld = {"@context":"https://schema.org","@graph":[
    {k: v for k, v in person.items() if k != "@context"},
    {"@type":"VideoObject","name":"Présentation de Cédric Noël et de ses livres",
     "description":"Vidéo de présentation de Cédric Noël, professeur des écoles et auteur, et de ses univers d'écriture.",
     "thumbnailUrl":f"{SITE}/videos/presentation-auteur-poster.jpg",
     "uploadDate":"2026-12-29","duration":"PT46S","contentUrl":f"{SITE}/videos/presentation-auteur.mp4",
     "about":author_ref}]}
write("auteur/index.html", page("Cédric Noël – Auteur aux multiples univers",
 "Cédric Noël, professeur des écoles et auteur : découvrez ses romans, thrillers, essais et guides pratiques.", "/auteur/", body, author_ld, extra_css=AUTHOR_CSS + "\n.author-video .book-video{margin:0 auto}\n.author-video h2{text-align:center}"))

# Questions
body = f"""<h1>Questions des lecteurs</h1><p class="lead">Des réponses directes aux questions que se posent parents, enseignants, professionnels et lecteurs curieux.</p>
<ul>{''.join(f'<li><a href="/questions/{q["slug"]}/">{html.escape(q["question"])}</a></li>' for q in questions)}</ul>"""
write("questions/index.html", page("Questions — Cédric Noël", "Réponses de Cédric Noël aux questions des parents, enseignants et professionnels sur l'IA, l'apprentissage et l'organisation.", "/questions/", body,
 collection_ld("Questions des lecteurs",
               "Réponses de Cédric Noël aux questions des parents, enseignants et professionnels sur l'IA, l'apprentissage et l'organisation.",
               "/questions/", [(q["question"], f"/questions/{q['slug']}/") for q in questions])))
for q in questions:
    livre = next(b for b in books if b["slug"] == q["livre"])
    faq = {"@context":"https://schema.org","@type":"FAQPage","mainEntity":[
        {"@type":"Question","name":q["question"],"acceptedAnswer":{"@type":"Answer","text":q["reponse_courte"]}}]}
    body = f"""<article><h1>{html.escape(q['question'])}</h1><p class="lead">{html.escape(q['reponse_courte'])}</p>
{''.join(f'<p>{html.escape(p)}</p>' for p in q['developpement'])}
<h2>Le livre lié</h2><div class="grid">{card(livre)}</div></article>"""
    write(f"questions/{q['slug']}/index.html", page(q["question"], q["reponse_courte"][:155], f"/questions/{q['slug']}/", body, faq,
          og_image=f"/covers/{livre['cover']}", og_image_alt=f"Couverture du livre {livre['titre']} de Cédric Noël"))

# Pages légales
legales = {
 "mentions-legales": ("Mentions légales", """<h1>Mentions légales</h1>
<h2>Éditeur du site</h2><p>Cédric Noël, auteur. Directeur de la publication : Cédric Noël.</p>
<p>Contact : contact@cedricnoel.fr.</p><h2>Hébergeur</h2><p>OVH SAS, 2 rue Kellermann, 59100 Roubaix, France. Téléphone : 1007.</p>
<h2>Propriété intellectuelle</h2><p>Les textes, couvertures et contenus de ce site sont protégés par le droit d'auteur. Les couvertures des livres sont reproduites avec l'autorisation de l'auteur, titulaire des droits. Toute reproduction sans autorisation est interdite.</p>
<h2>Liens externes et vente</h2><p>Ce site est une vitrine : il ne vend rien directement. Les boutons « Voir sur Amazon » mènent à Amazon.fr, où les achats se concluent selon les conditions d'Amazon. Les prix et disponibilités y sont vérifiés. Si des liens d'affiliation sont utilisés, ils seront signalés comme tels.</p>"""),
 "confidentialite": ("Confidentialité", """<h1>Confidentialité</h1>
<p>Ce site ne collecte aucune donnée personnelle : pas de compte visiteur, pas de formulaire actif, pas d'inscription e-mail active à ce stade.</p>
<h2>Cookies et traceurs</h2><p>Aucun cookie de mesure ou publicitaire n'est déposé, aucun traceur tiers n'est chargé ; aucun bandeau de consentement n'est donc nécessaire en l'état. Si des statistiques ou contenus tiers sont ajoutés, un bandeau conforme aux recommandations de la CNIL sera mis en place avant tout dépôt.</p>
<h2>Vos droits</h2><p>Conformément au RGPD, vous disposez de droits d'accès, de rectification, d'effacement et d'opposition sur vos données. L'autorité de contrôle est la CNIL. L'hébergeur OVH peut conserver des journaux techniques de connexion (adresse IP, date, page consultée) à des fins de sécurité et de fonctionnement, selon sa propre politique de confidentialité.</p>"""),
 "accessibilite": ("Accessibilité", """<h1>Accessibilité</h1>
<p>Ce site vise une accessibilité raisonnable : navigation au clavier, contrastes lisibles, textes alternatifs sur les images, respect du réglage « réduire les animations ». Il ne revendique pas de conformité RGAA certifiée. Signalez tout obstacle rencontré via le contact des mentions légales.</p>"""),
}
for slug, (titre, corps) in legales.items():
    legal_ld = {"@context":"https://schema.org","@type":"WebPage","name":titre,
                "description":f"{titre} du site auteur de Cédric Noël.",
                "url":f"{SITE}/{slug}/","inLanguage":"fr",
                "author":author_ref,"publisher":author_ref,"isPartOf":website_ref}
    write(f"{slug}/index.html", page(f"{titre} — Cédric Noël", f"{titre} du site auteur de Cédric Noël.", f"/{slug}/", corps, legal_ld))

# Sitemap, robots, llms
urls = ["/", "/livres/", "/auteur/", "/questions/"] + [f"/livres/{b['slug']}/" for b in books] + \
       [f"/questions/{q['slug']}/" for q in questions] + [f"/{s}/" for s in legales]
# lastmod : conserver la date précédente des pages inchangées.
book_dates = {f"/livres/{b['slug']}/": b["date"] for b in books}
for q in questions:
    book_dates[f"/questions/{q['slug']}/"] = next(b["date"] for b in books if b["slug"] == q["livre"])
write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
      "".join(f"<url><loc>{SITE}{u}</loc><lastmod>{today if SITE+u in changed_pages else previous_dates.get(SITE+u) or book_dates.get(u, today)}</lastmod></url>\n" for u in urls) + "</urlset>")
bots = ["Googlebot","Bingbot","DuckDuckBot","YandexBot","OAI-SearchBot","ChatGPT-User","PerplexityBot","Perplexity-User","ClaudeBot","Claude-User","Google-Extended","Applebot","Applebot-Extended","meta-externalagent","cohere-ai","YouBot","Amazonbot"]
write("robots.txt", "".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots) + "User-agent: *\nAllow: /\n\n" + f"Sitemap: {SITE}/sitemap.xml\n")
llms = f"# Cédric Noël — Auteur\n\n> Professeur des écoles et auteur de {len(books)} livres : romans et thrillers, essais et réflexion, pédagogie et développement personnel.\n\n## Site\n" + \
       f"- [Accueil]({SITE}/) : présentation des livres et des thèmes de Cédric Noël.\n" + \
       f"- [Livres]({SITE}/livres/) : catalogue complet des livres de Cédric Noël.\n" + \
       f"- [L'auteur]({SITE}/auteur/) : biographie de Cédric Noël, professeur des écoles et auteur.\n" + \
       f"- [Questions]({SITE}/questions/) : réponses aux questions des lecteurs.\n" + \
       "\n## Livres\n" + \
       "".join(f"- [{b['titre']}]({SITE}/livres/{b['slug']}/) : {b['accroche']}\n" for b in books) + \
       "\n## Questions\n" + "".join(f"- [{q['question']}]({SITE}/questions/{q['slug']}/)\n" for q in questions) + \
       "\n## Informations\n" + "".join(f"- [{titre}]({SITE}/{slug}/)\n" for slug, (titre, _) in legales.items())
write("llms.txt", llms)
print(f"{len(urls)} pages générées, indexable={INDEXABLE}")
