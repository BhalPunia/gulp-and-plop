"""Builds the Gulp & Plop site from src/ into docs/ (GitHub Pages serves docs/).
Fill in config.json first; anything missing is left out rather than shown as a placeholder.

Stories live in src/stories/<slug>.html: a JSON header in an <!--meta ... --> comment, then the body.
{{STORE:<page>:<campaign>}} becomes an App Store link that App Store Connect can count by campaign,
opening the custom product page for <page> (main, family, bottles, breast, health, nappies)."""
import json, html, os, re, shutil
from datetime import date

cfg = json.load(open('config.json'))
root = cfg.get('root', '/')
email = cfg.get('email', '').strip()
number = cfg.get('company_number', '').strip()
address = cfg.get('registered_address', '').strip()
style = open('src/style.css').read()
logo = open('src/logo.svg.html').read()
site = cfg.get('site', '').rstrip('/') + '/'
app_id = cfg.get('app_id', '').strip()
provider = cfg.get('provider_token', '').strip()

# Custom product pages in App Store Connect (each has its own screenshots and promotional text).
PRODUCT_PAGES = cfg.get('product_pages', {})


def store_link(page='main', campaign=''):
    q = []
    ppid = PRODUCT_PAGES.get(page)
    if page != 'main' and not ppid:
        raise SystemExit(f'No custom product page called {page!r} in config.json')
    if ppid:
        q.append(f'ppid={ppid}')
    if provider and campaign:
        q += [f'pt={provider}', f'ct={campaign}', 'mt=8']
    return f"https://apps.apple.com/app/apple-store/id{app_id}" + ('?' + '&amp;'.join(q) if q else '')


def email_link():
    if not email:
        raise SystemExit('config.json needs an email before the site can be built.')
    return f'<a href="mailto:{html.escape(email)}">{html.escape(email)}</a>'


details = ''
if address:
    details += f', {html.escape(address)}'
if number:
    details += f', company number {html.escape(number)}'

tokens = {
    '{{EMAIL_LINK}}': email_link(),
    '{{EFFECTIVE}}': html.escape(cfg.get('effective', '')),
    '{{COMPANY_DETAILS}}': details,
    '{{ADDRESS_SUFFIX}}': f', {html.escape(address)}' if address else '',
    '{{ROOT}}': root,
    '{{APP_STORE}}': f"https://apps.apple.com/app/id{app_id}",
}


def fill(body, where):
    body = re.sub(r'\{\{STORE:(\w+):([\w-]+)\}\}', lambda m: store_link(m.group(1), m.group(2)), body)
    for k, v in tokens.items():
        body = body.replace(k, v)
    assert '{{' not in body, (where, body[body.index('{{'):][:40])
    return body


def long_date(iso):
    d = date.fromisoformat(iso)
    return f'{d.day} {d.strftime("%B %Y")}'


# ---------- stories ----------

STORIES = []
for name in sorted(os.listdir('src/stories')):
    if not name.endswith('.html'):
        continue
    text = open(f'src/stories/{name}').read()
    m = re.match(r'\s*<!--meta\s*(\{.*?\})\s*-->\s*', text, re.S)
    assert m, f'{name} needs a <!--meta {{...}} --> header'
    meta = json.loads(m.group(1))
    meta['slug'] = name[:-5]
    meta['body'] = text[m.end():]
    STORIES.append(meta)
STORIES.sort(key=lambda s: s['order'])
BY_SLUG = {s['slug']: s for s in STORIES}


def story_card(s, featured=False):
    cls = 'story-card featured' if featured else 'story-card'
    return (f'<a class="{cls}" href="{root}stories/{s["slug"]}/">'
            f'<img src="{root}img/cards/{s["card"]}" alt="" width="1200" height="630" loading="lazy">'
            f'<span class="story-text"><b>{s["h1"]}</b><span>{s["teaser"]}</span></span></a>')


def story_body(s):
    nxt = ''.join(story_card(BY_SLUG[n]) for n in s['next'])
    get = (f'<aside class="get" aria-label="Get Gulp &amp; Plop">'
           f'<a class="store" href="{{{{STORE:{s["store"]}:{s["campaign"]}}}}}">'
           f'<img src="{root}app-store-badge.svg" alt="Download Gulp &amp; Plop on the App Store" width="150" height="50"></a>'
           f'<p>Free on iPhone. No account, no ads, no subscription.</p></aside>')
    return (f'<article class="post">\n<p class="crumb"><a href="{root}stories/">Stories and guides</a></p>\n'
            f'<h1>{s["h1"]}</h1>\n<p class="hero-copy">{s["lede"]}</p>\n'
            f'<p class="date"><time datetime="{s["date"]}">{long_date(s["date"])}</time>, by Bhal Punia</p>\n'
            f'{s["body"].strip()}\n{get}\n</article>\n'
            f'<nav class="next" aria-label="Read next"><h2>Read next</h2><div class="story-grid">{nxt}</div></nav>\n')


tokens['{{HOME_STORIES}}'] = ('<div class="story-grid">' + story_card(STORIES[0], featured=True)
                              + ''.join(story_card(BY_SLUG[n]) for n in ['time-each-side-of-a-breastfeed',
                                        'share-a-baby-log-with-your-family', 'night-feeds-at-3am']) + '</div>')


def stories_index():
    first, rest = STORIES[0], STORIES[1:]
    return ('<h1>Stories and guides</h1>\n'
            '<p class="hero-copy">Why Gulp &amp; Plop exists, how it works, and how to get the most from it at 3am.</p>\n'
            f'<div class="story-grid">{story_card(first, featured=True)}{"".join(story_card(s) for s in rest)}</div>\n')


# ---------- pages ----------

DEFAULT_IMAGE = ('og-image.png', 'Baby mood stickers: milk drunk, peckish, very hungry and sleepy')

PAGES = [
    dict(path='index.html', body=open('src/index.body.html').read(), title='Gulp &amp; Plop: feeds and nappies in one tap',
         desc='A one-tap feed and nappy log for new parents, shared with the whole family. No account, no ads, no subscription. Free on the App Store.'),
    dict(path='stories/index.html', body=stories_index(), title='Stories and guides · Gulp &amp; Plop',
         desc='Why a Southampton dad built Gulp &amp; Plop, how the one-tap baby log works, and guides to feeds, nappies, sharing and night feeds.',
         image=(f'img/cards/{STORIES[0]["card"]}', STORIES[0]['card_alt'])),
    dict(path='press/index.html', body=open('src/press.body.html').read(), title='Press · Gulp &amp; Plop',
         desc='The story, fast facts, images and contact for Gulp &amp; Plop, the one-tap feed and nappy log built by a Southampton dad.'),
    dict(path='privacy/index.html', body=open('src/privacy.body.html').read(), title='Privacy policy · Gulp &amp; Plop',
         desc='Privacy policy for Gulp &amp; Plop, the feed and nappy log for new parents.'),
    dict(path='support/index.html', body=open('src/support.body.html').read(), title='Help · Gulp &amp; Plop',
         desc='Help with Gulp &amp; Plop: logging feeds and nappies, sharing with family, faces, Trends and your data.'),
]
for s in STORIES:
    PAGES.append(dict(path=f'stories/{s["slug"]}/index.html', body=story_body(s), title=f'{s["title"]} · Gulp &amp; Plop',
                      desc=s['description'], image=(f'img/cards/{s["card"]}', s['card_alt']), story=s))


def head_social(p, url):
    if site == '/' or not app_id:
        return ''
    img, alt = p.get('image', DEFAULT_IMAGE)
    s = p.get('story')
    out = f'''<link rel="canonical" href="{url}">
<meta name="apple-itunes-app" content="app-id={app_id}">
<meta property="og:type" content="{'article' if s else 'website'}">
<meta property="og:site_name" content="Gulp &amp; Plop">
<meta property="og:title" content="{s['title'] if s else p['title']}">
<meta property="og:description" content="{p['desc']}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{site}{img}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{alt}">
<meta name="twitter:card" content="summary_large_image">'''
    if s:
        out += f'''
<meta property="article:published_time" content="{s['date']}">
<meta name="author" content="Bhal Punia">
<script type="application/ld+json">{json.dumps({
            "@context": "https://schema.org", "@type": "BlogPosting", "headline": html.unescape(s['title']),
            "description": html.unescape(p['desc']), "image": site + img, "datePublished": s['date'],
            "dateModified": s.get('updated', s['date']), "author": {"@type": "Person", "name": "Bhal Punia"},
            "mainEntityOfPage": url, "about": {"@type": "MobileApplication", "name": "Gulp & Plop",
            "operatingSystem": "iOS 17 or later", "applicationCategory": "HealthApplication",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "GBP"},
            "url": f"https://apps.apple.com/app/id{app_id}"}})}</script>'''
    return out


out = 'docs'
shutil.rmtree(out, ignore_errors=True)
urls = []
for p in PAGES:
    path = p['path']
    body = fill(p['body'], path)
    url = site + (path[:-len('index.html')] if path.endswith('index.html') else path)
    urls.append((url, p.get('story', {}).get('updated') or p.get('story', {}).get('date')))
    page = f'''<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{p['title']}</title>
<meta name="description" content="{p['desc']}">
<link rel="icon" href="{root}icon.png">
<link rel="apple-touch-icon" href="{root}icon.png">
{head_social(p, url)}
<style>
{style}
</style>
</head>
<body>
<header><div class="top"><a href="{root}" aria-label="Gulp and Plop home">{logo}</a><div class="brand">Gulp <span>&amp;</span> Plop</div>
<nav class="nav" aria-label="Site"><a href="{root}stories/">Stories</a><a href="{root}support/">Help</a><a href="{root}press/">Press</a></nav></div></header>
<main>
{body}
</main>
<footer>Gulp &amp; Plop is made by Bhalraj Punia. <a href="{root}stories/">Stories</a> · <a href="{root}support/">Help</a> · <a href="{root}privacy/">Privacy</a> · <a href="{root}press/">Press</a> · <a href="mailto:{html.escape(email)}">Email</a><br><span class="legal">Apple, the Apple logo, iPhone and App Store are trademarks of Apple Inc., registered in the U.S. and other countries.</span></footer>
</body>
</html>
'''
    os.makedirs(os.path.dirname(os.path.join(out, path)) or out, exist_ok=True)
    open(os.path.join(out, path), 'w').write(page)

shutil.copy('src/icon.png', os.path.join(out, 'icon.png'))
for f in ['app-store-badge.svg', 'og-image.png']:
    shutil.copy(f'src/{f}', os.path.join(out, f))
shutil.copytree('src/img', os.path.join(out, 'img'))
shutil.copy('src/press/gulp-and-plop-press-kit.zip', os.path.join(out, 'press', 'gulp-and-plop-press-kit.zip'))
open(os.path.join(out, '.nojekyll'), 'w').write('')
open(os.path.join(out, 'sitemap.xml'), 'w').write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + ''.join(f'<url><loc>{u}</loc>' + (f'<lastmod>{d}</lastmod>' if d else '') + '</url>\n' for u, d in urls)
    + '</urlset>\n')
if cfg.get('domain'):
    open(os.path.join(out, 'CNAME'), 'w').write(cfg['domain'] + '\n')
print('built', [p['path'] for p in PAGES])
