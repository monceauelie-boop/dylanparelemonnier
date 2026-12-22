#!/usr/bin/env python3
"""Fabrique le site en ligne à partir de source/site.html (le fichier unique du site).

Usage : python3 source/build.py
Produit à la racine : une page HTML par adresse, assets/, robots.txt, sitemap.xml, llms.txt,
llms-full.txt, site.webmanifest, 404.html et vercel.json.
Pour modifier le site : modifier source/site.html, puis relancer ce script.
Besoins : pip install pillow playwright ; npm install --prefix source
"""
import json,re,base64,io,os,hashlib,html as H,subprocess,shutil,datetime,threading,http.server,functools
from PIL import Image
ICI=os.path.dirname(os.path.abspath(__file__)); RAC=os.path.dirname(ICI); NM=os.environ.get('DPL_LIBS',ICI+'/node_modules')
DOM='https://dylanparelemonnier.fr'
MAJ=os.environ.get('DPL_DATE') or datetime.date.today().isoformat()
src=open(ICI+'/site.html',encoding='utf-8',newline='').read()
def ecrire(p,t):
    p=os.path.join(RAC,p); os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb' if isinstance(t,bytes) else 'w',**({} if isinstance(t,bytes) else dict(encoding='utf-8',newline=''))).write(t)
def h8(t): return hashlib.sha256(t if isinstance(t,bytes) else t.encode()).hexdigest()[:10]

# ---------- textes de référencement ----------
SEO={
 'index':('Dylan Paré Lemonnier, boxeur professionnel | Site officiel','Site officiel de Dylan Paré Lemonnier, boxeur professionnel invaincu : 13 victoires, 2 fois champion de France, champion WBC Francophone et EBU Silver.','Accueil'),
 'biographie':('Biographie de Dylan Paré Lemonnier, boxeur professionnel','Le parcours de Dylan Paré Lemonnier : ses débuts à 18 ans au Stade Lavallois Boxe, ses titres de champion de France, WBC Francophone et EBU Silver.','Biographie'),
 'palmares':('Palmarès de Dylan Paré Lemonnier : 13 victoires, 0 défaite','Tous les combats professionnels de Dylan Paré Lemonnier, un par un : dates, lieux, résultats et ceintures. Bilan : 13 victoires, 0 défaite, 0 nul.','Palmarès'),
 'calendrier':('Calendrier des combats de Dylan Paré Lemonnier, boxeur','Le prochain combat de Dylan Paré Lemonnier et tous ses combats passés, de ses débuts en 2022 à la ceinture EBU Silver gagnée à Laval en 2026.','Calendrier'),
 'partenaires':('Sponsoring boxe : devenir partenaire de Dylan Paré Lemonnier','Associez votre marque à Dylan Paré Lemonnier, boxeur professionnel invaincu et champion EBU Silver. Feuilletez ou téléchargez le dossier de sponsoring.','Partenaires'),
 'boutique':('Tee shirt officiel DPL de Dylan Paré Lemonnier | Boutique','Le tee shirt officiel DPL du boxeur Dylan Paré Lemonnier : édition limitée, en blanc, du XS au 2XL, avec Dylan peint au dos. Bientôt disponible.','Boutique'),
 'contact':('Contacter Dylan Paré Lemonnier : presse et partenariat','Une demande de partenariat, une question de la presse ou un message de soutien ? Écrivez à Dylan Paré Lemonnier, boxeur professionnel, en trois étapes.','Contact'),
 'concours':('Concours | Dylan Paré Lemonnier, boxeur professionnel','Le prochain concours de Dylan Paré Lemonnier, boxeur professionnel, aura lieu à son prochain combat. Suivez @dylanparel sur Instagram pour participer.','Concours'),
 'cookies':('Cookies | Site officiel de Dylan Paré Lemonnier','Ce que le site officiel de Dylan Paré Lemonnier enregistre sur ton appareil, à quoi servent ces cookies et comment changer ton choix à tout moment.','Cookies'),
 'confidentialite':('Politique de confidentialité | Dylan Paré Lemonnier','Les données collectées sur le site officiel de Dylan Paré Lemonnier, pourquoi elles le sont, combien de temps elles sont gardées et quels sont tes droits.','Politique de confidentialité'),
 'cgv-cgu':("CGV et CGU | Site officiel de Dylan Paré Lemonnier","Les conditions d'utilisation du site officiel de Dylan Paré Lemonnier et les conditions de vente de la boutique de tee shirts DPL, tenues à jour.",'CGV et CGU'),
 'mentions-legales':('Mentions légales | Site officiel de Dylan Paré Lemonnier',"Les informations légales du site officiel de Dylan Paré Lemonnier : éditeur, directeur de la publication, hébergeur et propriété intellectuelle.",'Mentions légales'),
}
HORS_INDEX={'concours','cookies','404'}; SITEMAP=['index','biographie','palmares','calendrier','partenaires','boutique','contact']
DEF="Dylan Paré Lemonnier est un boxeur professionnel français de la catégorie super coq, invaincu avec 13 victoires en 13 combats, 2 fois champion de France, champion WBC Francophone et champion EBU Silver."

# ---------- lecture de la source ----------
i=src.index('window.__A=')+11; IMGS,_=json.JSONDecoder().raw_decode(src[i:])
i=src.index('window.__PAGES=')+15; PAGES,_=json.JSONDecoder().raw_decode(src[i:])
assert set(PAGES)==set(SEO),set(PAGES)^set(SEO)
m=re.search(r'window\.SITE_DATA = (\{.*?\n\});',src,re.S)
DATA=json.loads(subprocess.run(['node','-e','process.stdout.write(JSON.stringify(eval("("+require("fs").readFileSync(0,"utf8")+")")))'],input=m.group(1),capture_output=True,text=True,check=True).stdout)
COMBATS=DATA['combats']; MOIS='janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split()
def dl(d): a,b,c=d.split('-'); return f"{int(c)} {MOIS[int(b)-1]} {a}"
b=DATA['bilan']; assert (b['victoires'],b['defaites'],b['nuls'])==(13,0,0) and len(COMBATS)==13,'Bilan modifié : mettre à jour les textes de SEO, DEF et llms.txt'

# ---------- images ----------
for d in('assets/img','assets/js','assets/css','assets/fonts'): shutil.rmtree(os.path.join(RAC,d),ignore_errors=True)
for k,v in IMGS.items():
    o=base64.b64decode(v.split(',')[1])
    if k in('logo-dpl.webp','logo-dpl-420.webp'):   # même rendu, fichier plus léger
        im=Image.open(io.BytesIO(o)).convert('RGBA'); im=im.resize((860,round(im.height*860/im.width)),Image.LANCZOS) if im.width>860 else im
        t=io.BytesIO(); im.save(t,'WEBP',quality=88,alpha_quality=92,method=6); o=min(o,t.getvalue(),key=len)
    ecrire('assets/img/'+k,o)
logo=Image.open(io.BytesIO(base64.b64decode(IMGS['logo-dpl.webp'].split(',')[1]))).convert('RGBA')
for n,t,fond in(('apple-touch-icon.png',180,1),('icon-192.png',192,1),('icon-512.png',512,1)):
    c=Image.new('RGBA',(t,t),(255,255,255,255)); l=logo.copy(); l.thumbnail((int(t*.84),)*2,Image.LANCZOS); c.alpha_composite(l,((t-l.width)//2,(t-l.height)//2)); q=io.BytesIO(); c.convert('RGB').save(q,'PNG',optimize=True); ecrire('assets/img/'+n,q.getvalue())

# ---------- liens et adresses ----------
def url(p): return DOM+('/' if p=='index' else '/'+p)
def liens(h):
    h=re.sub(r'href="([a-z0-9-]+)\.html(#[^"]*)?"',lambda m:'href="'+('/' if m[1]=='index' else '/'+m[1])+(m[2] or '')+'"',h)
    h=h.replace('data:,dpl:','/assets/img/')
    return re.sub(r'(?<![/\w])assets/docs/','/assets/docs/',h)

# ---------- palmarès lisible sans JavaScript et par les lecteurs d'écran ----------
TABLE='<table class="lecture-seule"><caption>Palmarès professionnel complet de Dylan Paré Lemonnier : 13 combats, 13 victoires, 0 défaite, 0 nul</caption><thead><tr><th scope="col">Date</th><th scope="col">Résultat</th><th scope="col">Lieu</th><th scope="col">Titre</th></tr></thead><tbody>'+''.join(f"<tr><td>{dl(c['date'])}</td><td>{H.escape(c['resultat'])}</td><td>{H.escape(c['lieu'])}</td><td>{H.escape(c.get('titre') or 'Sans titre en jeu')}</td></tr>" for c in reversed(COMBATS))+'</tbody></table>'
rep='<div class="ring-frise"'; assert PAGES['palmares']['html'].count(rep)==1
PAGES['palmares']['html']=PAGES['palmares']['html'].replace(rep,TABLE+rep)
for k in PAGES: PAGES[k]={'titre':SEO[k][0],'desc':SEO[k][1],'html':liens(PAGES[k]['html'])}
PAGES['confidentialite']['html'],n=re.subn(r'<li>Google Fonts, cdnjs et jsDelivr[^<]*</li>','',PAGES['confidentialite']['html']); assert n==1

# ---------- styles ----------
css=re.search(r'<style>(.*?)</style>',src,re.S).group(1)
css=css.replace('.footer h4 {','.footer .pied-titre { font-weight: 700;')+'''
.lecture-seule { position: absolute !important; width: 1px; height: 1px; margin: -1px; padding: 0; overflow: hidden; clip-path: inset(50%); white-space: nowrap; border: 0; }
.attente #contenu [data-reveal], .attente #contenu [data-titre], .attente #contenu [data-rendu] { visibility: hidden; }
'''
F=NM+'/@fontsource-variable/sora/'
faces=re.sub(r"font-weight: [^;]+;","font-weight: 100 800;",open(F+'index.css').read()).replace("'Sora Variable'","'Sora'").replace('./files/','/assets/fonts/')
for f in os.listdir(F+'files'): ecrire('assets/fonts/'+f,open(F+'files/'+f,'rb').read())
css=subprocess.run(['npx','--prefix',NM+'/..','cleancss','-O1'],input=faces+css,capture_output=True,text=True,check=True,cwd=NM+'/..').stdout
CSS='/assets/css/site.%s.css'%h8(css); ecrire(CSS[1:],css)

# ---------- scripts ----------
blocs=re.findall(r'<script>(.*?)</script>',src,re.S); js=[]
for t in blocs:
    if 'window.__A=' in t: t='window.DPL_URLS=true;window.__A={"logo-dpl-420.webp":"/assets/img/logo-dpl-420.webp"};'
    elif 'window.__PAGES=' in t:
        i=t.index('window.__PAGES=')+15; _,e=json.JSONDecoder().raw_decode(t[i:]); t=t[:i]+json.dumps(PAGES,ensure_ascii=False)+t[i+e:]
    js.append(re.sub(r'(?<![/\w])assets/docs/','/assets/docs/',t.replace('data:,dpl:','/assets/img/')))
js.append("document.documentElement.classList.remove('attente');")
js=subprocess.run(['npx','--prefix',NM+'/..','terser','--compress','passes=1','--mangle','--comments','false'],input='\n;\n'.join(js),capture_output=True,text=True,check=True,cwd=NM+'/..').stdout
JS='/assets/js/site.%s.js'%h8(js); ecrire(JS[1:],js)
LIBS=[]
for n,f in(('supabase','/@supabase/supabase-js/dist/umd/supabase.js'),('gsap','/gsap/dist/gsap.min.js'),('scrolltrigger','/gsap/dist/ScrollTrigger.min.js'),('lenis','/lenis/dist/lenis.min.js')):
    t=re.sub(r'\n?//# sourceMappingURL=.*','',open(NM+f,encoding='utf-8').read()); p=f'/assets/js/{n}.{h8(t)}.js'; ecrire(p[1:],t); LIBS.append(p)

# ---------- données structurées ----------
PERS={'@type':'Person','@id':DOM+'/#dylan','name':'Dylan Paré Lemonnier','givenName':'Dylan','familyName':'Paré Lemonnier','alternateName':['Dylan Paré-Lemonnier','DPL','Didiboy'],'url':DOM+'/','description':DEF,'jobTitle':'Boxeur professionnel','image':DOM+'/assets/img/partage.jpg','award':[f"{t['nom']} ({t['detail'].rstrip('.')})" for t in DATA['titres']],'knowsAbout':['Boxe anglaise','Boxe professionnelle'],'sameAs':['https://www.instagram.com/dylanparel/','https://www.linkedin.com/in/dylan-par%C3%A9-lemonnier-867b18243/']}
ORG={'@type':'Organization','@id':DOM+'/#editeur','name':'Arcane Conseil','email':'arcaneconseil@gmail.com','address':{'@type':'PostalAddress','streetAddress':'6/8 rue du Général Delestraint','postalCode':'75016','addressLocality':'Paris','addressCountry':'FR'}}
SITE={'@type':'WebSite','@id':DOM+'/#site','url':DOM+'/','name':'Dylan Paré Lemonnier','alternateName':'DPL','inLanguage':'fr-FR','description':SEO['index'][1],'about':{'@id':DOM+'/#dylan'},'publisher':{'@id':DOM+'/#editeur'}}
PAYS={'France':'FR','Russie':'RU','Luxembourg':'LU'}
def jsonld(p):
    t={'biographie':'ProfilePage','contact':'ContactPage'}.get(p,'WebPage')
    w={'@type':t,'@id':url(p)+'#page','url':url(p),'name':SEO[p][0],'description':SEO[p][1],'inLanguage':'fr-FR','isPartOf':{'@id':DOM+'/#site'},'about':{'@id':DOM+'/#dylan'},'dateModified':MAJ,'primaryImageOfPage':DOM+'/assets/img/partage.jpg'}
    if p in('biographie','index'): w['mainEntity']={'@id':DOM+'/#dylan'}
    g=[w,SITE,PERS,ORG]
    if p!='index':
        w['breadcrumb']={'@id':url(p)+'#fil'}; g.append({'@type':'BreadcrumbList','@id':url(p)+'#fil','itemListElement':[{'@type':'ListItem','position':1,'name':'Accueil','item':DOM+'/'},{'@type':'ListItem','position':2,'name':SEO[p][2],'item':url(p)}]})
    if p=='palmares':
        w['mainEntity']={'@id':url(p)+'#combats'}; it=[]
        for n,c in enumerate(COMBATS,1):
            l=c['lieu'].split(', '); assert l[-1] in PAYS
            e={'@type':'SportsEvent','name':f"Combat professionnel de Dylan Paré Lemonnier, {dl(c['date'])}",'startDate':c['date'],'sport':'Boxe','description':c['resultat']+' de Dylan Paré Lemonnier'+(f". Titre : {c['titre']}." if c.get('titre') else '.'),'location':{'@type':'Place','name':l[0],'address':{'@type':'PostalAddress','addressLocality':l[-2],'addressCountry':PAYS[l[-1]]}},'competitor':{'@id':DOM+'/#dylan'}}
            it.append({'@type':'ListItem','position':n,'item':e})
        g.append({'@type':'ItemList','@id':url(p)+'#combats','name':'Combats professionnels de Dylan Paré Lemonnier','numberOfItems':len(it),'itemListOrder':'https://schema.org/ItemListOrderAscending','itemListElement':it})
    if p=='boutique':
        g.append({'@type':'Product','@id':url(p)+'#tee-shirt','name':'Tee shirt DPL blanc','description':'Tee shirt blanc officiel de Dylan Paré Lemonnier, logo DPL devant et Dylan peint au dos, en édition limitée, du XS au 2XL.','image':[DOM+'/assets/img/boutique/tshirt-blanc-avant.webp',DOM+'/assets/img/boutique/tshirt-blanc-dos.webp'],'brand':{'@type':'Brand','name':'DPL'},'color':'Blanc','size':['XS','S','M','L','XL','2XL'],'offers':{'@type':'Offer','url':url(p),'price':'24.99','priceCurrency':'EUR','availability':'https://schema.org/OutOfStock' if 'boutiqueBientot: true' in src else 'https://schema.org/InStock','itemCondition':'https://schema.org/NewCondition'}})
    return json.dumps({'@context':'https://schema.org','@graph':g},ensure_ascii=False,separators=(',',':')).replace('</','<\\/')

# ---------- pages ----------
corps=src[src.index('<div class="fond-css"'):src.index('<script>\n/*\n  CONFIGURATION DU SITE')]
i=corps.index('<main id="contenu">')+19; j=corps.index('</main>'); AVANT,APRES=liens(corps[:i]),liens(corps[j:])
APRES=re.sub(r'<h4>(.*?)</h4>',r'<p class="pied-titre">\1</p>',APRES)
VIDE={k:v['html'] for k,v in PAGES.items()}
PAGE404='<header class="page-hero annonce" id="haut"><div class="wrap"><h1 data-titre>Page<br><span class="grad-text">introuvable</span></h1><p class="intro">Cette page n\'existe pas ou a changé d\'adresse.</p><div class="btns" style="margin-top:28px"><a class="btn btn--tricolore" href="/">Accueil</a></div></div></header>'
def page(p,contenu):
    t,d=SEO[p][:2] if p in SEO else ('Page introuvable | Dylan Paré Lemonnier',"Cette page n'existe pas ou a changé d'adresse. Retrouve Dylan Paré Lemonnier depuis l'accueil.")
    e=lambda x:H.escape(x,quote=True); av=AVANT.replace('<a href="/%s">'%('' if p=='index' else p),'<a href="/%s" aria-current="page">'%('' if p=='index' else p),1) if p in SEO else AVANT
    L=['<!doctype html>','<html lang="fr">','<head>','<meta charset="utf-8">','<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',f'<title>{e(t)}</title>',f'<meta name="description" content="{e(d)}">']
    L.append('<meta name="robots" content="%s">'%('noindex, follow' if p in HORS_INDEX else 'index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1'))
    if p in SEO: L.append(f'<link rel="canonical" href="{url(p)}">')
    L+=['<meta name="author" content="Dylan Paré Lemonnier">','<meta property="og:site_name" content="Dylan Paré Lemonnier">','<meta property="og:locale" content="fr_FR">',f'<meta property="og:type" content="{"profile" if p in("index","biographie") else "website"}">',f'<meta property="og:title" content="{e(t)}">',f'<meta property="og:description" content="{e(d)}">']
    if p in SEO: L.append(f'<meta property="og:url" content="{url(p)}">')
    if p in('index','biographie'): L+=['<meta property="profile:first_name" content="Dylan">','<meta property="profile:last_name" content="Paré Lemonnier">']
    L+=[f'<meta property="og:image" content="{DOM}/assets/img/partage.jpg">','<meta property="og:image:type" content="image/jpeg">','<meta property="og:image:width" content="1200">','<meta property="og:image:height" content="630">','<meta property="og:image:alt" content="Dylan Paré Lemonnier, boxeur professionnel, crie sa victoire sur le ring">','<meta name="twitter:card" content="summary_large_image">',f'<meta name="twitter:title" content="{e(t)}">',f'<meta name="twitter:description" content="{e(d)}">',f'<meta name="twitter:image" content="{DOM}/assets/img/partage.jpg">','<meta name="theme-color" content="#ffffff">','<link rel="icon" href="/favicon.ico" sizes="any">','<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">','<link rel="manifest" href="/site.webmanifest">','<link rel="preload" href="/assets/fonts/sora-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>']
    if p=='index': L.append('<link rel="preload" href="/assets/img/dylan.webp" as="image" type="image/webp" fetchpriority="high">')
    L+=[f'<link rel="stylesheet" href="{CSS}">',"<script>(function(d){d.classList.add('attente');setTimeout(function(){d.classList.remove('attente')},3000)})(document.documentElement)</script>"]
    L+=[f'<script src="{x}" defer></script>' for x in LIBS+[JS]]
    if p in SEO: L.append(f'<script type="application/ld+json">{jsonld(p)}</script>')
    L+=['</head>',f'<body data-page="{p}">',av+'\n'+contenu+'\n'+APRES.rstrip(),'</body>','</html>','']
    return '\n'.join(L)
def tout(c):
    for p in PAGES: ecrire(p+'.html',page(p,c[p]))
    ecrire('404.html',page('404',PAGE404))
tout(VIDE)

# ---------- contenu affiché par JavaScript, écrit aussi en dur dans les pages ----------
class G(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
    def translate_path(s,p):
        q=super().translate_path(p.split('?')[0]); return q+'.html' if not os.path.exists(q) and os.path.exists(q+'.html') else q
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(G,directory=RAC)); threading.Thread(target=srv.serve_forever,daemon=True).start(); B='http://127.0.0.1:%d'%srv.server_port
from playwright.sync_api import sync_playwright
PLEIN=dict(VIDE)
with sync_playwright() as pw:
    nav=pw.chromium.launch(args=['--use-gl=swiftshader']); c=nav.new_context(reduced_motion='reduce',viewport={'width':1440,'height':900}); c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(B) else r.abort())
    g=c.new_page()
    def lire(p,sel): g.goto(B+('/' if p=='index' else '/'+p),wait_until='load'); g.wait_for_timeout(900); return {x:g.locator(x).first.evaluate('e=>e.innerHTML') for x in sel}
    def poser(p,sel,h):
        o,n=re.subn('(<[a-z]+[^>]*'+sel+r'[^>]*>)(</)',lambda m:m[1]+h+m[2],PLEIN[p]); assert n==1,(p,sel,n); PLEIN[p]=o
    for p,cles in(('index',['titres','piste']),('palmares',['titres'])):
        for s,h in lire(p,['[data-rendu="%s"]'%k for k in cles]).items(): poser(p,re.escape(s[1:-1]),h)
    for s,h in lire('palmares',['.ring-filtres','.ring-combat','.ring-frise']).items(): poser('palmares','class="%s"'%s[1:],h)
    g.goto(B+'/calendrier#passes'); g.wait_for_timeout(900); poser('calendrier','data-rendu="calendrier"','<p class="intro">Le prochain combat sera annoncé très bientôt.</p>'+'<div class="lecture-seule"><h2>Combats passés de Dylan Paré Lemonnier</h2>'+g.locator('[data-rendu="calendrier"]').inner_html()+'</div>')
    for s,h in lire('boutique',['[data-rendu="produits"]']).items(): poser('boutique',re.escape(s[1:-1]),h)
    # image de partage 1200 x 630
    k=nav.new_context(reduced_motion='reduce',viewport={'width':1200,'height':630}); g=k.new_page(); k.route('**/*',lambda r:r.continue_() if r.request.url.startswith(B) else r.abort()); g.goto(B+'/'); g.add_style_tag(content='.header,.dock,.rail,.cookies,.progress,.hero--ring .btns{display:none!important}.hr-grille{padding-top:26px!important;padding-bottom:34px!important}.hr-dylan{top:5svh!important}'); g.wait_for_timeout(900); g.screenshot(path=RAC+'/assets/img/partage.jpg',type='jpeg',quality=86)
    nav.close()
srv.shutdown()
PLEIN={p:h.replace(' revele"','"') for p,h in PLEIN.items()}; tout(PLEIN)

# ---------- robots, plan du site, fichiers pour les IA ----------
ROBOTS=['GPTBot','OAI-SearchBot','ChatGPT-User','ClaudeBot','Claude-User','Claude-SearchBot','PerplexityBot','Perplexity-User','Google-Extended','Applebot','Applebot-Extended','Bingbot','CCBot','MistralAI-User','meta-externalagent','DuckAssistBot']
ecrire('robots.txt','User-agent: *\nAllow: /\n\n'+''.join(f'User-agent: {r}\nAllow: /\n\n' for r in ROBOTS)+f'Sitemap: {DOM}/sitemap.xml\n')
IM={'index':['partage.jpg','dylan.webp'],'biographie':['dylan-ceintures.webp'],'palmares':['ring-3.webp'],'partenaires':['dossier-couverture.webp'],'boutique':['boutique/tshirt-blanc-avant.webp','boutique/tshirt-blanc-dos.webp']}
ecrire('sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'+''.join(f'  <url><loc>{url(p)}</loc><lastmod>{MAJ}</lastmod>'+''.join(f'<image:image><image:loc>{DOM}/assets/img/{x}</image:loc></image:image>' for x in IM.get(p,[]))+'</url>\n' for p in SITEMAP)+'</urlset>\n')
def texte(h):
    h=re.sub(r'<(svg|button|form|label|select)\b.*?</\1>','',h,flags=re.S); h=re.sub(r'<h[12][^>]*>',"\n\n### ",h); h=re.sub(r'</(p|h\d|li|blockquote|div)>|<br>','\n' if False else ' \n',h); h=H.unescape(re.sub(r'<[^>]+>','',h)); return re.sub(r'\n\s*\n+','\n\n',re.sub(r'[ \t]+',' ',h)).strip()
REP=f"""- **Qui est Dylan Paré Lemonnier ?** {DEF}
- **Quel est son bilan professionnel ?** 13 victoires, 0 défaite, 0 nul (13-0-0) au {dl(COMBATS[-1]['date'])}, dont {sum('KO' in c['resultat'] for c in COMBATS)} avant la limite (KO ou TKO) et {sum('points' in c['resultat'] for c in COMBATS)} aux points.
- **Quels titres a-t-il gagnés ?** 2 fois champion de France professionnel (2025), champion WBC Francophone (2026) et champion EBU Silver (2026).
- **Quel est son dernier combat ?** Le 19 décembre 2026 à l'Espace Mayenne de Laval, il gagne par KO au 12e round et remporte la ceinture EBU Silver.
- **Quand est son prochain combat ?** Il n'est pas encore annoncé. L'annonce se fera sur Instagram (@dylanparel) et sur la page Calendrier.
- **Où a-t-il commencé la boxe ?** À 18 ans, au Stade Lavallois Boxe. Il a disputé treize combats amateurs avant de passer professionnel le 17 décembre 2022.
- **Quel est son surnom ?** Didiboy. Son logo porte ses initiales, DPL.
- **Comment devenir partenaire ou sponsor ?** Le dossier de sponsoring est sur {DOM}/partenaires, et la demande se fait sur {DOM}/contact ou à arcaneconseil@gmail.com.
- **Où acheter son tee shirt officiel ?** Sur {DOM}/boutique. Il est bientôt disponible : édition limitée, blanc, du XS au 2XL, 24,99 €."""
TAB='| N° | Date | Résultat | Lieu | Titre |\n|---|---|---|---|---|\n'+'\n'.join(f"| {n} | {dl(c['date'])} | {c['resultat']} | {c['lieu']} | {c.get('titre') or ''} |" for n,c in enumerate(COMBATS,1))
D2={'biographie':'son parcours, de ses débuts à 18 ans à ses titres','palmares':'ses 13 combats professionnels, un par un, et ses ceintures','calendrier':'prochain combat et combats passés','partenaires':'dossier de sponsoring à feuilleter ou à télécharger','boutique':'tee shirt officiel DPL','contact':'partenariat, presse et messages de soutien','index':'présentation, bilan et titres'}
TETE=f"# Dylan Paré Lemonnier\n\n> {DEF}\n\nSite officiel : {DOM}/ (en français). Dernière mise à jour : {dl(MAJ)}.\n\n"
FIN=f"## Réseaux officiels\n- [Instagram @dylanparel](https://www.instagram.com/dylanparel/)\n- [LinkedIn](https://www.linkedin.com/in/dylan-par%C3%A9-lemonnier-867b18243/)\n\n## Sources externes\n- [BoxRec, champions WBC Francophone super coq](https://boxrec.com/wiki/index.php/WBC_Francophone_Super_Bantamweight_Champion)\n- [Fédération Française de Boxe, classement de juin 2026](https://www.ffboxe.com/wp-content/uploads/2026/06/classement-ffb-masculins-juin-26.pdf)\n"
ecrire('llms.txt',TETE+'## Pages principales\n'+''.join(f"- [{SEO[p][2]}]({url(p)}): {D2[p]}\n" for p in SITEMAP)+f"\n## L'essentiel\n{REP}\n\n{FIN}\n## Optionnel\n- [Texte complet du site]({DOM}/llms-full.txt): biographie et palmarès détaillés\n- [Dossier de sponsoring en PDF]({DOM}/assets/docs/dossier-sponsoring-web.pdf)\n- [Mentions légales]({DOM}/mentions-legales)\n")
bio=PAGES['biographie']['html']; bio=bio[bio.index('<div class="prose">'):bio.index('<div class="btns"',bio.index('<div class="prose">'))]
ecrire('llms-full.txt',TETE+f"## Questions fréquentes\n{REP}\n\n## Palmarès professionnel complet\n\n{TAB}\n\n## Biographie\n\n{texte(bio)}\n\n{FIN}")
ecrire('site.webmanifest',json.dumps({'name':'Dylan Paré Lemonnier','short_name':'DPL','lang':'fr','start_url':'/','display':'browser','background_color':'#ffffff','theme_color':'#ffffff','icons':[{'src':'/assets/img/icon-192.png','sizes':'192x192','type':'image/png'},{'src':'/assets/img/icon-512.png','sizes':'512x512','type':'image/png'}]},ensure_ascii=False,indent=1))
an='public, max-age=31536000, immutable'; sem='public, max-age=604800, stale-while-revalidate=86400'
ecrire('vercel.json',json.dumps({'$schema':'https://openapi.vercel.sh/vercel.json','cleanUrls':True,'trailingSlash':False,
 'redirects':[{'source':'/:chemin*','has':[{'type':'host','value':'dylanparelemonnier.vercel.app'}],'destination':DOM+'/:chemin*','permanent':True},{'source':'/actualites','destination':'/','permanent':True},{'source':'/article','destination':'/','permanent':True}],
 'headers':[{'source':'/(.*)','headers':[{'key':'X-Content-Type-Options','value':'nosniff'},{'key':'Referrer-Policy','value':'strict-origin-when-cross-origin'}]}]+[{'source':s,'headers':[{'key':'Cache-Control','value':v}]} for s,v in(('/assets/js/(.*)',an),('/assets/css/(.*)',an),('/assets/fonts/(.*)',an),('/assets/img/(.*)',sem),('/assets/docs/(.*)','public, max-age=3600'))]+[{'source':'/(llms|llms-full).txt','headers':[{'key':'Content-Type','value':'text/plain; charset=utf-8'}]}]},indent=2)+'\n')
for p in PAGES:
    t,d=SEO[p][:2]
    if not 40<=len(t)<=62 or not 125<=len(d)<=160: print('longueur à revoir :',p,len(t),len(d))
print('Site fabriqué :',len(PAGES)+1,'pages')
