"""Builds the Gulp & Plop site from src/ into docs/ (GitHub Pages serves docs/).
Fill in config.json first; anything missing is left out rather than shown as a placeholder."""
import json, html, os, shutil

cfg = json.load(open('config.json'))
root = cfg.get('root', '/')
email = cfg.get('email', '').strip()
number = cfg.get('company_number', '').strip()
address = cfg.get('registered_address', '').strip()
style = open('src/style.css').read()
logo = open('src/logo.svg.html').read()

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
}

PAGES = [
    ('index.html', 'index.body.html', 'Gulp &amp; Plop: feeds and nappies in one tap',
     'Gulp &amp; Plop is a feed and nappy log for new parents, shared with the whole family.'),
    ('privacy/index.html', 'privacy.body.html', 'Privacy policy · Gulp &amp; Plop',
     'Privacy policy for Gulp &amp; Plop, the feed and nappy log for new parents.'),
    ('support/index.html', 'support.body.html', 'Help · Gulp &amp; Plop',
     'Help with Gulp &amp; Plop: logging feeds and nappies, sharing with family, faces, Trends and your data.'),
]

out = 'docs'
shutil.rmtree(out, ignore_errors=True)
for path, body_file, title, desc in PAGES:
    body = open(f'src/{body_file}').read()
    for k, v in tokens.items():
        body = body.replace(k, v)
    assert '{{' not in body, (path, body[body.index('{{'):][:40])
    page = f'''<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="icon" href="{root}icon.png">
<style>
{style}
</style>
</head>
<body>
<header><div class="top"><a href="{root}" aria-label="Gulp and Plop home">{logo}</a><div class="brand">Gulp <span>&amp;</span> Plop</div>
<nav class="nav" aria-label="Site"><a href="{root}support/">Help</a><a href="{root}privacy/">Privacy</a></nav></div></header>
<main>
{body}
</main>
<footer>Gulp &amp; Plop is made by Bhalraj Punia. <a href="{root}privacy/">Privacy</a> · <a href="{root}support/">Help</a> · <a href="mailto:{html.escape(email)}">Email</a></footer>
</body>
</html>
'''
    os.makedirs(os.path.dirname(os.path.join(out, path)) or out, exist_ok=True)
    open(os.path.join(out, path), 'w').write(page)
shutil.copy('src/icon.png', os.path.join(out, 'icon.png'))
open(os.path.join(out, '.nojekyll'), 'w').write('')
if cfg.get('domain'):
    open(os.path.join(out, 'CNAME'), 'w').write(cfg['domain'] + '\n')
print('built', [p for p, *_ in PAGES])
