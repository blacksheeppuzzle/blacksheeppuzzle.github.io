#!/usr/bin/env python3
"""Builds the static website into the repository root. Standard library only.

    python3 tools/build.py

Reads   tools/strings.py (EN + TR copy), tools/legal/{en,tr}/*.html (the legal texts, verbatim),
        assets/data/level-1.json (the playable level)
Writes  index.html, en/*.html, tr/*.html, get/index.html
Never touches app-ads.txt. Do not edit the generated HTML by hand: the next build overwrites it.
"""
import hashlib
import html
import json
import re
from pathlib import Path

from strings import LANGS

ROOT = Path(__file__).resolve().parent.parent
LEGAL = ROOT / 'tools' / 'legal'
SITE = 'https://blacksheeppuzzle.github.io'
EMAIL = 'blacksheeppuzzle@gmail.com'
APP_STORE = 'https://apps.apple.com/app/id6834761175'
LEVEL = json.loads((ROOT / 'assets' / 'data' / 'level-1.json').read_text(encoding='utf-8'))

# The order of the world rail: it starts as the Figma frame does, then the rest of the 60 regions, old and new worlds taking turns.
WORLDS = ['papatya', 'nilufer', 'elma', 'ucurtma', 'bal', 'balon', 'aycicegi', 'zeytin', 'oyuncak', 'kakao',
          'yildiz', 'firin', 'karli', 'peynir', 'cay', 'kelebek', 'masal', 'fosil', 'kutup', 'manyetik',
          'lavanta', 'sabun', 'sonbahar', 'semsiye', 'orman', 'kalem', 'dere', 'satranc', 'kiyi', 'maske',
          'atesbocegi', 'posta', 'col', 'dugme', 'kristal', 'renk', 'bulut', 'fotograf', 'bambu', 'tuz',
          'mercan', 'kaplica', 'seker', 'ruzgar', 'volkan', 'gokkusagi', 'mermer', 'deniz', 'mantar', 'kehribar',
          'saat', 'yagmur', 'porselen', 'kasif', 'dokuma', 'bonsai', 'melodi', 'cakil', 'kagit', 'gunes']


def esc(text):
    return html.escape(text, quote=True)


def version(path):
    return hashlib.sha1((ROOT / path).read_bytes()).hexdigest()[:8]


def stylesheet(base, name):
    """assets/css/<name> ready to inline: comments and indentation removed, url()s re-based on the page."""
    css = (ROOT / 'assets' / 'css' / name).read_text(encoding='utf-8')
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    css = re.sub(r'\n\s*', '\n', css).replace('url("../', f'url("{base}assets/')
    return re.sub(r'\n{2,}', '\n', css)


def img(base, name, w, h, alt='', cls='', lazy=True, extra=''):
    """A WebP picture with its @2x."""
    attrs = [f'src="{base}assets/img/{name}.webp"',
             f'srcset="{base}assets/img/{name}.webp 1x, {base}assets/img/{name}@2x.webp 2x"',
             f'width="{w}"', f'height="{h}"', f'alt="{esc(alt)}"']
    if cls:
        attrs.append(f'class="{cls}"')
    attrs.append('loading="lazy" decoding="async"' if lazy else 'decoding="async"')
    if extra:
        attrs.append(extra)
    return f'<img {" ".join(attrs)}>'


# ---------------------------------------------------------------------------------------------------------------
# Shared pieces
# ---------------------------------------------------------------------------------------------------------------

def head(base, t, title, desc, canonical=None, alternates=None, css=(), preload=(), robots=None):
    out = [f'<!doctype html>\n<html lang="{t["lang"]}">\n<head>',
           '  <meta charset="utf-8">',
           '  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
           f'  <title>{esc(title)}</title>',
           f'  <meta name="description" content="{esc(desc)}">',
           '  <meta name="theme-color" content="#bfe3f7">']
    if robots:
        out.append(f'  <meta name="robots" content="{robots}">')
    if canonical:
        out.append(f'  <link rel="canonical" href="{SITE}{canonical}">')
        out += [f'  <meta property="og:type" content="website">',
                f'  <meta property="og:title" content="{esc(title)}">',
                f'  <meta property="og:description" content="{esc(desc)}">',
                f'  <meta property="og:url" content="{SITE}{canonical}">',
                f'  <meta property="og:image" content="{SITE}/assets/img/og-{t["lang"]}.jpg">',
                f'  <meta property="og:locale" content="{t["locale"]}">',
                '  <meta name="twitter:card" content="summary_large_image">']
    for lang, url in (alternates or []):
        out.append(f'  <link rel="alternate" hreflang="{lang}" href="{SITE}{url}">')
    out += [f'  <link rel="icon" href="{base}assets/img/favicon-32.png" sizes="32x32">',
            f'  <link rel="apple-touch-icon" href="{base}assets/img/apple-touch-icon.png">',
            f'  <link rel="preload" href="{base}assets/fonts/baloo2.woff2" as="font" type="font/woff2" crossorigin>',
            f'  <link rel="preload" href="{base}assets/fonts/nunito.woff2" as="font" type="font/woff2" crossorigin>']
    out += [f'  {p}' for p in preload]
    if css:
        out.append('  <style>' + ''.join(stylesheet(base, name) for name in css) + '</style>')
    # Scroll-in animations only hide things when scripts run (no-JS visitors see everything).
    out.append('  <script>document.documentElement.className = "js";</script>')
    out.append('</head>')
    return '\n'.join(out)


def scripts(base, *names):
    return '\n'.join(f'<script src="{base}assets/js/{n}?v={version("assets/js/" + n)}" defer></script>' for n in names)


def apple_button(base, t, extra_class=''):
    return (f'<a class="store store-apple bouncy {extra_class}" data-store="apple" href="{APP_STORE}" '
            f'aria-label="{esc(t["apple_aria"])}">'
            f'<img src="{base}assets/img/mark-apple.svg" width="30" height="30" alt="">'
            f'<span class="store-text"><small>{t["apple_small"]}</small><strong>{t["apple_big"]}</strong></span></a>')


def play_button(base, t, extra_class=''):
    # No href until config.js says Android is live; main.js then turns it into a link and drops the pill.
    return (f'<a class="store store-play bouncy {extra_class}" data-store="play" role="link" aria-disabled="true" '
            f'tabindex="0" aria-label="{esc(t["play_aria_soon"])}" data-live-label="{esc(t["play_aria_live"])}">'
            f'<img src="{base}assets/img/mark-google-play.svg" width="30" height="30" alt="">'
            f'<span class="store-text"><small>{t["play_small"]}</small><strong>{t["play_big"]}</strong></span>'
            f'<span class="soon">{t["play_soon"]}</span></a>')


def lang_pill(t, hrefs):
    """EN · TR switch. hrefs = {'en': url, 'tr': url}."""
    parts = []
    for code in ('en', 'tr'):
        current = ' aria-current="true"' if code == t['lang'] else ''
        label = {'en': 'English', 'tr': 'Türkçe'}[code]
        parts.append(f'<a href="{hrefs[code]}" lang="{code}" hreflang="{code}" aria-label="{label}" data-lang{current}>{code.upper()}</a>')
    return (f'<div class="lang-pill bouncy" role="group" aria-label="{esc(t["nav_lang"])}">'
            f'{parts[0]}<span aria-hidden="true">·</span>{parts[1]}</div>')


def sound_button(base, t, cls):
    """The game's round sound switch; audio.js sets aria-pressed (on = true) and CSS picks the picture."""
    pictures = ''.join(img(base, f'btn-sound-{state}', 56, 56, '', f's-{state}', lazy=False) for state in ('on', 'off'))
    return (f'<button class="sound-btn {cls} bouncy" type="button" data-sound-toggle aria-pressed="true" '
            f'aria-label="{esc(t["nav_sound"])}">{pictures}</button>')


def nav(base, t, hrefs, legal=False, sound=False):
    home = f'{base}{t["lang"]}/'
    anchor = '' if not legal else home
    links = [(f'{anchor}#how', t['nav_how']), (f'{anchor}#daily', t['nav_daily']),
             (f'{anchor}#worlds', t['nav_worlds']), (f'{home}support.html', t['nav_support'])]
    items = ''.join(f'<li><a class="bouncy" href="{href}">{text}</a></li>' for href, text in links)
    logo = img(base, f'logo-{t["lang"]}', 128, 82, t['logo_alt'], lazy=False)
    middle = '' if legal else f'<ul class="nav-links">{items}</ul>'
    back = f'<a class="back bouncy" href="{home}">{t["nav_back"]}</a>' if legal else ''
    switch = f'\n    {sound_button(base, t, "sound-nav")}' if sound else ''
    return f'''<nav class="nav{' nav-legal' if legal else ''}" aria-label="{esc(t['nav_main'])}">
  <a class="logo bouncy" href="{home}">{logo}</a>
  {middle}
  <div class="nav-actions">
    {back}
    {lang_pill(t, hrefs)}
    <a class="pill-orange nav-download bouncy" href="{base}get/" data-download>{t['nav_download']}</a>{switch}
    <button class="menu-btn bouncy" type="button" data-menu-open aria-haspopup="dialog" aria-label="{esc(t['nav_menu'])}">☰</button>
  </div>
</nav>'''


def menu_sheet(base, t, hrefs, legal=False):
    home = f'{base}{t["lang"]}/'
    anchor = home if legal else ''
    links = [(f'{anchor}#how', t['nav_how']), (f'{anchor}#daily', t['nav_daily']),
             (f'{anchor}#worlds', t['nav_worlds']), (f'{home}support.html', t['nav_support'])]
    items = ''.join(f'<li><a class="bouncy" href="{href}" data-menu-link>{text}</a></li>' for href, text in links)
    return f'''<dialog class="sheet" id="menu" aria-label="{esc(t['nav_menu'])}">
  <div class="sheet-body">
    <button class="sheet-close bouncy" type="button" data-close aria-label="{esc(t['nav_close'])}"><img src="{base}assets/img/btn-close.webp" srcset="{base}assets/img/btn-close@2x.webp 2x" width="48" height="48" alt="" loading="lazy"></button>
    <ul>{items}</ul>
    {lang_pill(t, hrefs)}
    <a class="pill-orange bouncy" href="{base}get/" data-download>{t['nav_download']}</a>
  </div>
</dialog>'''


def modal(base, t):
    return f'''<dialog class="modal" id="download" aria-labelledby="download-title">
  <div class="modal-card">
    {img(base, 'sheep-hero-white', 150, 137, t['modal_sheep'], 'modal-sheep')}
    <button class="modal-close bouncy" type="button" data-close aria-label="{esc(t['nav_close'])}">{img(base, 'btn-close', 56, 56)}</button>
    <h2 id="download-title" tabindex="-1">{t['modal_title']}</h2>
    <p class="modal-sub">{t['modal_sub']}</p>
    <div class="qr-box"><img src="{base}assets/img/qr-get.svg" width="220" height="220" alt="{esc(t['qr_alt'])}" loading="lazy"></div>
    <p class="modal-or"><span>{t['modal_or']}</span></p>
    <div class="stores stores-modal">{apple_button(base, t)}{play_button(base, t)}</div>
  </div>
</dialog>'''


# Phosphor Icons "globe", regular weight (MIT licence, phosphoricons.com).
GLOBE = ('<svg class="globe" viewBox="0 0 256 256" width="18" height="18" fill="currentColor" aria-hidden="true">'
         '<path d="M128,24h0A104,104,0,1,0,232,128,104.12,104.12,0,0,0,128,24Zm88,104a87.61,87.61,0,0,1-3.33,24H174.16a157.44,157.44,0,0,0,0-48h38.51A87.61,87.61,0,0,1,216,128ZM102,168H154a115.11,115.11,0,0,1-26,45A115.27,115.27,0,0,1,102,168Zm-3.9-16a140.84,140.84,0,0,1,0-48h59.88a140.84,140.84,0,0,1,0,48ZM40,128a87.61,87.61,0,0,1,3.33-24H81.84a157.44,157.44,0,0,0,0,48H43.33A87.61,87.61,0,0,1,40,128ZM154,88H102a115.11,115.11,0,0,1,26-45A115.27,115.27,0,0,1,154,88Zm52.33,0H170.71a135.28,135.28,0,0,0-22.3-45.6A88.29,88.29,0,0,1,206.37,88ZM107.59,42.4A135.28,135.28,0,0,0,85.29,88H49.63A88.29,88.29,0,0,1,107.59,42.4ZM49.63,168H85.29a135.28,135.28,0,0,0,22.3,45.6A88.29,88.29,0,0,1,49.63,168Zm98.78,45.6a135.28,135.28,0,0,0,22.3-45.6h35.66A88.29,88.29,0,0,1,148.41,213.6Z"/></svg>')


def footer(base, t, hrefs, on_home):
    home = f'{base}{t["lang"]}/'
    anchor = '' if on_home else home
    folder = f'{base}{t["lang"]}/'
    game = [(f'{anchor}#how', t['nav_how'], ''), (f'{anchor}#daily', t['nav_daily'], ''),
            (f'{anchor}#worlds', t['nav_worlds'], ''), (f'{base}get/', t['nav_download'], ' data-download')]

    def column(title, links):
        items = ''.join(f'<li><a class="bouncy" href="{href}"{attr}>{text}</a></li>' for href, text, attr in links)
        return f'<div class="foot-col"><h2>{title}</h2><ul>{items}</ul></div>'

    help_links = [(f'{folder}support.html', t['footer_support'], ''), (f'mailto:{EMAIL}', EMAIL, '')]
    legal_links = [(folder + href, text, '') for href, text in t['footer_links']]
    other = {'en': 'tr', 'tr': 'en'}
    switch = []
    for code, label in (('en', 'English'), ('tr', 'Türkçe')):
        current = ' aria-current="true"' if code == t['lang'] else ''
        switch.append(f'<a href="{hrefs[code]}" lang="{code}" hreflang="{code}" data-lang{current}>{label}</a>')
    return f'''<footer class="footer">
  <div class="footer-in">
    <div class="foot-top">
      <div class="foot-brand">
        {img(base, f'logo-{t["lang"]}', 170, 109, t['logo_alt'])}
        <p>{t['footer_tag'][0]}<br>{t['footer_tag'][1]}</p>
      </div>
      <div class="foot-cols">
        {column(t['footer_game'], game)}
        {column(t['footer_help'], help_links)}
        {column(t['footer_legal'], legal_links)}
      </div>
    </div>
    <div class="foot-bottom">
      <p>{t['copyright']}</p>
      <div class="foot-lang bouncy">{GLOBE} {switch[0]} <span aria-hidden="true">·</span> {switch[1]}</div>
    </div>
  </div>
</footer>'''


# ---------------------------------------------------------------------------------------------------------------
# Home page
# ---------------------------------------------------------------------------------------------------------------

def hero(base, t, hrefs):
    s = f'{base}assets/img/'

    def lines(items, cls):
        return f'<span class="{cls}">' + ' '.join(f'<span>{line}</span>' for line in items) + '</span>'

    def meadow_item(cls, desk, mob, inner, extra='', style=''):
        x, b, w, h = desk
        mx, mb, mw, mh = mob
        return (f'<div class="m-item {cls}" style="--x:{x};--b:{b};--w:{w};--h:{h};--mx:{mx};--mb:{mb};--mw:{mw};--mh:{mh}{style}"{extra}>'
                f'{inner}</div>')

    def sheep(key, name, desk, mob, drop, mdrop):
        # drop = how far down the sheep sits, in % of its height: hidden, idle peek, fully up.
        style = ''.join(f';--{prefix}{state}:{value}%' for prefix, values in (('', drop), ('m', mdrop))
                        for state, value in zip(('hide', 'peek', 'up'), values))
        inner = f'<span class="rise">{img(base, name, desk[2], desk[3], "", lazy=False)}</span>'
        return meadow_item('sheep', desk, mob, inner, f' data-sheep="{key}"', style)

    def bush(key, name, order, desk, mob, nw, nh):
        return meadow_item('bush', desk, mob, img(base, name, nw, nh, '', lazy=False), f' data-bush="{key}"', f';--i:{order}')

    def hit(key, label, desk, mob):
        return meadow_item('peek', desk, mob, f'<button type="button" data-peek="{key}" aria-label="{esc(label)}"></button>')

    cloud = img(base, 'cloud', 260, 161)
    clouds = ''.join(f'<span class="cloud c{i}">{cloud}</span>' for i in (1, 2, 3))
    return f'''<header class="hero" data-hero>
  <div class="hero-sky" aria-hidden="true"><picture>
    <source media="(max-width: 700px)" srcset="{s}sky-narrow.webp 1x, {s}sky-narrow@2x.webp 2x">
    <img src="{s}sky.webp" srcset="{s}sky.webp 1x, {s}sky@2x.webp 2x" width="1536" height="864" alt="" fetchpriority="high">
  </picture></div>
  <div class="clouds" aria-hidden="true">{clouds}</div>
  <div class="balloon" aria-hidden="true">{img(base, 'balloon', 120, 145)}</div>
  {nav(base, t, hrefs, sound=True)}
  <div class="hero-copy" id="main">
    <p class="chip"><img src="{s}icon-puzzle.svg" width="16" height="16" alt="">{t['hero_chip']}</p>
    <h1>{lines(t['hero_title'], 'wide')}{lines(t['hero_title_m'], 'narrow')}</h1>
    <p class="hero-sub">{t['hero_sub']}</p>
    <div class="stores">{apple_button(base, t)}{play_button(base, t)}</div>
    <p class="hero-note">{t['hero_note']}</p>
  </div>
  <div class="meadow" role="group" aria-label="{esc(t['hero_scene'])}">
    {sheep('white', 'sheep-peek-white', (17, 102, 170, 170), (-4, 60.4, 96, 96), (56, 24, -6), (50, 18, -10))}
    {bush('white', 'bush-round', 1, (17, -91, 260, 259), (-4, -31.6, 136, 136), 270, 269)}
    {sheep('wink', 'sheep-peek-wink', (-316, 119, 160, 160), (-120, 68, 88, 88), (48, 20, -8), (48, 16, -10))}
    {bush('wink', 'bush-wide', 0, (-284, 13, 400, 171), (-115, 35, 170, 73), 400, 171)}
    {sheep('black', 'sheep-peek-black', (336, 99, 180, 180), (109, 82, 96, 96), (56, 22, -6), (52, 16, -10))}
    {bush('black', 'bush-round', 2, (336, -101, 270, 269), (113, -14, 140, 140), 270, 269)}
    <div class="grass"><img src="{s}grass.webp" srcset="{s}grass-640.webp 640w, {s}grass.webp 960w, {s}grass@2x.webp 1920w" sizes="(max-width: 700px) 118vw, (max-width: 1520px) 1520px, 100vw" width="1520" height="212" alt="" decoding="async"></div>
    {hit('wink', t['peek_1'], (-300, 30, 300, 270), (-120, 20, 108, 138))}
    {hit('white', t['peek_2'], (17, 20, 240, 280), (-4, 10, 116, 154))}
    {hit('black', t['peek_3'], (336, 20, 250, 285), (112, 24, 112, 158))}
  </div>
  <div class="ground-fade" aria-hidden="true"></div>
  <div class="tree tree-l" aria-hidden="true">{img(base, 'tree', 303, 367)}</div>
  <div class="tree tree-r" aria-hidden="true">{img(base, 'tree', 278, 337)}</div>
</header>'''


def section_head(eyebrow, title, sub, cls=''):
    return f'''<div class="sec-head {cls}" data-pop>
      <p class="eyebrow">{eyebrow}</p>
      <h2>{title}</h2>
      <p class="sec-sub">{sub}</p>
    </div>'''


def mini_cell(base, color, cls=''):
    sheep = img(base, f'cell-{color}-normal', 42, 42, '', 'ms')
    return f'<span class="mcell {cls}">{img(base, "tile-normal", 46, 46, "", "mt")}{sheep}</span>'


def rule_cards(base, t):
    badge = lambda name: img(base, name, 30, 30, '', 'rbadge')
    pictures = [
        ''.join(mini_cell(base, c) for c in ('white', 'black', 'white', 'black')) + badge('badge-check'),
        ''.join(mini_cell(base, c) for c in ('black', 'black', 'black', 'white')) + badge('badge-error'),
        '<span class="pair">' + mini_cell(base, 'white') + mini_cell(base, 'white')
        + img(base, 'sign-equal', 26, 26, '', 'rsign') + '</span><span class="pair">'
        + mini_cell(base, 'black') + mini_cell(base, 'white') + img(base, 'sign-opposite', 26, 26, '', 'rsign') + '</span>',
    ]
    cards = []
    for i, ((title, body, alt), picture) in enumerate(zip(t['rules'], pictures)):
        cards.append(f'''<li data-pop style="--d:{i * 0.14:.2f}s"><article class="rule-card bouncy">
          <div class="rill" role="img" aria-label="{esc(alt)}">{picture}</div>
          <div class="rule-text"><h3><span class="num" aria-hidden="true">{i + 1}</span>{title}</h3><p>{body}</p></div>
        </article></li>''')
    return f'<ol class="rule-cards">{"".join(cards)}</ol>'


def game_phone(base, t):
    g = t['game']
    s = f'{base}assets/img/'
    rows, cols = LEVEL['rows'], LEVEL['cols']
    fixed = {(r, c): v for r, c, v in LEVEL['fixed']}
    names = {'W': 'white', 'B': 'black'}
    grid = []
    for r in range(rows):
        cells = []
        for c in range(cols):
            color = fixed.get((r, c))
            state = f'{g[names[color]]}, {g["fixed"]}' if color else g['empty']
            label = g['cell'].format(row=r + 1, col=c + 1, state=state)
            tile = 'tile-normal' if (r + c) % 2 == 0 else 'tile-normal-b'
            inner = img(base, tile, 57, 57, '', 'tile')
            if color:
                inner += img(base, 'tile-fence', 60, 60, '', 'fence')
            inner += '<span class="sheep-slot">'
            if color:
                inner += img(base, f'cell-{names[color]}-normal', 52, 52, '', 'sheep')
            inner += '</span>'
            attrs = ' data-fixed aria-disabled="true"' if color else ''
            tab = '0' if (r, c) == (0, 0) else '-1'
            cells.append(f'<button type="button" role="gridcell" class="cell" style="--r:{r};--c:{c}" data-r="{r}" data-c="{c}" '
                         f'tabindex="{tab}" aria-label="{esc(label)}"{attrs}><span class="cell-in">{inner}</span></button>')
        grid.append(f'<div role="row" class="row">{"".join(cells)}</div>')
    signs = []
    for key, name in (('eq', 'sign-equal'), ('x', 'sign-opposite')):
        for r, c, d in LEVEL[key]:
            alt = g['sign_eq'] if key == 'eq' else g['sign_x']
            signs.append(f'<span class="sign" data-sign="{key}-{r}-{c}-{d}" style="--r:{r + (0.5 if d == "D" else 0)};--c:{c + (0.5 if d == "R" else 0)}">'
                         f'{img(base, name, 26, 26, alt)}</span>')
    chips = []
    if LEVEL['eq']:
        chips.append(f'<span class="rchip">{img(base, "sign-equal", 20, 20)}<span><b>{g["chip_sibling"][0]}</b> {g["chip_sibling"][1]}</span></span>')
    if LEVEL['x']:
        chips.append(f'<span class="rchip">{img(base, "sign-opposite", 20, 20)}<span><b>{g["chip_sulking"][0]}</b> {g["chip_sulking"][1]}</span></span>')
    if not chips:
        chips.append(f'<span class="rchip">{img(base, "cell-white-normal", 20, 20)}<span><b>{g["chip_help"]}</b></span></span>')

    mini = lambda color: img(base, f'cell-{color}-normal', 22, 22, '', 'rs')
    pictures = {
        'balance': mini('white') + mini('black') + mini('white') + mini('black'),
        'no_fighting': mini('white') * 3,
        'sibling': mini('white') + img(base, 'sign-equal', 18, 18) + mini('white'),
        'sulking': mini('white') + img(base, 'sign-opposite', 18, 18) + mini('black'),
    }
    rule_rows = ''.join(
        f'<li><span class="rpic {"bad" if key == "no_fighting" else ""}" aria-hidden="true">{pictures[key]}</span>'
        f'<span><b>{title}</b><span>{body}</span></span></li>' for key, title, body in g['rule_list'])
    controls = ''.join(f'<li>{c}</li>' for c in g['controls'])

    def action(key, icon, label):
        return (f'<button type="button" class="g-action bouncy" data-action="{key}">'
                f'{img(base, icon, 32, 32)}<span>{label}</span></button>')

    data = {'level': {k: LEVEL[k] for k in ('id', 'rows', 'cols', 'fixed', 'eq', 'x', 'sol')},
            'assets': s, 'text': g}
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    title = g['level'].format(n=LEVEL['id'])
    return f'''<div class="phone phone-game" data-rise>
  <div class="screen"><div class="game" data-game role="region" aria-label="{esc(g['phone_label'])}">
    <div class="g-play" data-play-area inert>
      <img class="g-bg" src="{s}game-bg.webp" srcset="{s}game-bg.webp 1x, {s}game-bg@2x.webp 2x" width="390" height="555" alt="" loading="lazy">
      <div class="g-top">{img(base, 'title-board', 139, 46, '', 'g-board-sign')}<p class="g-title">{title}</p></div>
      <div class="g-chips">{"".join(chips)}</div>
      <div class="g-board">
        <div class="g-backing"></div>
        <div class="g-grid" role="grid" aria-label="{esc(g['board'])}">{"".join(grid)}</div>
        {img(base, 'board-frame', 301, 301, '', 'g-frame')}
        {"".join(signs)}
      </div>
      <div class="g-msg" data-msg role="status" aria-live="polite"></div>
      <div class="g-actions">{action('rules', 'btn-rules', g['rules'])}{action('hint', 'btn-hint', g['hint'])}{action('restart', 'btn-restart', g['restart'])}</div>
    </div>
    <span class="g-homebar" aria-hidden="true"></span>
    <div class="g-start" data-start>
      <button type="button" class="game-btn play-now" data-play><span>{g['play_now']}</span></button>
    </div>
    <div class="g-rules" data-rules hidden role="dialog" aria-modal="true" aria-label="{esc(g['rules_title'])}">
      <div class="g-rules-card">
        <button type="button" class="g-rules-close bouncy" data-rules-close aria-label="{esc(t['nav_close'])}">{img(base, 'btn-close', 34, 34)}</button>
        <h3>{g['rules_title']}</h3>
        <ul class="g-rule-list">{rule_rows}</ul>
        <div class="g-controls"><b>{g['controls_title']}</b><ul>{controls}</ul><p>{g['keys']}</p></div>
        <button type="button" class="game-btn" data-rules-close><span>{g['got_it']}</span></button>
      </div>
    </div>
    <div class="g-win" data-win hidden role="dialog" aria-modal="true" aria-labelledby="win-title">
      <div class="confetti" data-confetti aria-hidden="true"></div>
      <div class="g-win-stage">
        <div class="g-win-card">
          <img class="g-panel" data-src="{s}panel-card@2x.webp" width="330" height="412" alt="">
          <div class="g-ribbon"><img data-src="{s}ribbon@2x.webp" width="340" height="95" alt=""><h3 id="win-title" tabindex="-1">{g['win_title']}</h3></div>
          <img class="g-win-sheep" data-src="{s}win-sheep.webp" data-still="{s}win-sheep-still.webp" width="181" height="181" alt="{esc(g['win_sheep'])}">
          <img class="g-win-confetti" data-src="{s}confetti@2x.webp" width="300" height="175" alt="">
          <p class="g-win-chips"><span data-mistakes></span><span data-hints></span></p>
          <div class="g-win-buttons">
            <a class="game-btn bouncy" data-win-apple href="{APP_STORE}"><span>{g['win_apple']}</span></a>
            <a class="game-btn" data-store-game="play" role="link" aria-disabled="true" data-live-label="{esc(g['win_play_live'])}"><span>{g['win_play_soon']}</span></a>
          </div>
        </div>
        <button type="button" class="game-btn game-btn-cream bouncy" data-again><span>{g['win_again']}</span></button>
      </div>
    </div>
  </div></div>
</div>
<script type="application/json" id="game-data">{payload}</script>'''


def how_section(base, t):
    return f'''<section class="how" id="how" aria-labelledby="how-title">
  {section_head(t['how_eyebrow'], t['how_title'], t['how_sub']).replace('<h2>', '<h2 id="how-title">')}
  <div class="how-content">
    <div class="phone-col">
      <div class="glow" aria-hidden="true"></div>
      {game_phone(base, t)}
    </div>
    {rule_cards(base, t)}
  </div>
</section>'''


def home_phone(base, t):
    s = f'{base}assets/img/'

    def side(cls, icon, label, dot=False):
        dot_html = '<i class="dot"></i>' if dot else ''
        return f'<div class="hp-side {cls}"><span class="hp-disc">{dot_html}{img(base, icon, 32, 32)}</span><span class="hp-label">{label}</span></div>'

    tabs = ''.join(
        f'<span class="hp-tab t-{key}">{img(base, "tab-" + key, 37, 37)}<span>{label}</span></span>'
        for key, label in zip(('home', 'map', 'shop'), t['phone_tabs']))
    return f'''<div class="phone phone-home" data-rise role="img" aria-label="{esc(t['phone_home_alt'])}">
  <div class="screen" aria-hidden="true"><div class="hp">
    {img(base, 'daily-bg', 366, 650, '', 'hp-bg')}
    <span class="hp-avatar">{img(base, 'daily-avatar', 40, 40)}</span>
    <span class="hp-wool">{img(base, 'icon-wool', 23, 23)}<b>324</b>{img(base, 'btn-plus', 23, 23)}</span>
    {side('left', 'icon-streak', t['phone_streak'], dot=True)}
    {side('right', 'icon-leaderboard', t['phone_leaderboard'])}
    {img(base, 'sheep-hero-black', 214, 196, '', 'hp-hero')}
    <div class="hp-daily">{img(base, 'icon-daily', 43, 43)}<span class="hp-daily-text"><b>{t['phone_daily']}</b><span>{t['phone_daily_sub']}</span></span><span class="hp-daily-play">{t['phone_play']}</span></div>
    <div class="hp-play">{img(base, 'daily-play', 244, 78)}<span>{t['phone_play_level']}</span></div>
    <div class="hp-tabs">{tabs}</div>
    <span class="g-homebar"></span>
  </div></div>
</div>'''


def daily_section(base, t):
    states = ['done', 'done', 'done', 'missed', 'done', 'done', 'today']
    days = ''.join(
        f'<span class="streak-day" style="--i:{i}"><span class="day bouncy">{img(base, "day-" + state, 52, 52)}</span><span>{label}</span></span>'
        for i, (state, label) in enumerate(zip(states, t['daily_days'])))
    icons = ['icon-streak', 'icon-leaderboard', 'icon-yonca']
    rows = ''.join(
        f'<li data-pop style="--d:{i * 0.12:.2f}s"><div class="feature bouncy">{img(base, icon, 48, 48)}<div><h3>{title}</h3><p>{body}</p></div></div></li>'
        for i, (icon, (title, body)) in enumerate(zip(icons, t['features'])))
    title = ' '.join(f'<span>{line}</span>' for line in t['daily_title'])
    return f'''<section class="daily" id="daily" aria-labelledby="daily-title">
  <div class="daily-cloud" aria-hidden="true">{img(base, 'cloud', 260, 161)}</div>
  <div class="daily-content">
    <div class="daily-copy">
      {section_head(t['daily_eyebrow'], title, t['daily_sub'], 'left').replace('<h2>', '<h2 id="daily-title">')}
      <div class="streak" data-streak role="img" aria-label="{esc(t['daily_calendar'])}">{days}</div>
      <ul class="features">{rows}</ul>
    </div>
    <div class="island-stage" data-island>
      <div class="island-float">
        <div class="island">{img(base, 'island', 620, 397)}</div>
        <div class="isle-sheep isle-white"><span class="hop">{img(base, 'sheep-love', 176, 176)}</span></div>
        {home_phone(base, t)}
        <div class="isle-sheep isle-black"><span class="hop">{img(base, 'sheep-jump', 168, 168)}</span></div>
      </div>
    </div>
  </div>
</section>'''


def worlds_section(base, t):
    def cards(hidden):
        out = []
        for i, key in enumerate(WORLDS):
            name = t['worlds'][key]
            alt = '' if hidden else t['world_alt'].format(name=name)
            out.append(f'<li class="world {"odd" if i % 2 else "even"}"><div class="world-card">'
                       f'{img(base, "worlds/" + key, 214, 464, alt)}'
                       f'<span class="world-name" aria-hidden="true">{name}</span></div></li>')
        return ''.join(out)

    stats = []
    for i, (value, label, short) in enumerate(t['stats']):
        label_html = f'<span class="wide">{label}</span><span class="narrow">{short}</span>' if short else label
        stats.append(f'<li data-pop style="--d:{i * 0.1:.2f}s"><div class="stat bouncy"><b>{value}</b><span>{label_html}</span></div></li>')
    return f'''<section class="worlds" id="worlds" aria-labelledby="worlds-title">
  {section_head(t['worlds_eyebrow'], t['worlds_title'], t['worlds_sub'], 'w780').replace('<h2>', '<h2 id="worlds-title">')}
  <div class="rail" data-rail data-pop tabindex="0" role="region" aria-label="{esc(t['worlds_rail'])}">
    <div class="rail-track">
      <ul>{cards(False)}</ul>
      <ul aria-hidden="true">{cards(True)}</ul>
    </div>
  </div>
  <ul class="stats">{"".join(stats)}</ul>
</section>'''


def cozy_section(base, t):
    sheep = [('green', 'cozy-sleepy'), ('peach', 'cozy-thinking'), ('lilac', 'cozy-tongue'), ('sky', 'cozy-jump')]
    cards = []
    for i, ((color, name), (title, body, alt)) in enumerate(zip(sheep, t['cozy'])):
        cards.append(f'''<li data-pop style="--d:{i * 0.12:.2f}s"><article class="cozy-card tint-{color} bouncy">
        <span class="cozy-sheep">{img(base, name, 160, 160, alt)}</span>
        <h3>{title}</h3><p>{body}</p>
      </article></li>''')
    return f'''<section class="cozy" aria-labelledby="cozy-title">
  {section_head(t['cozy_eyebrow'], t['cozy_title'], t['cozy_sub']).replace('<h2>', '<h2 id="cozy-title">')}
  <ul class="cozy-cards">{"".join(cards)}</ul>
</section>'''


def cta_section(base, t):
    def sub(variant):
        return (f'<span class="wide">{t["cta_sub_" + variant]}</span><span class="narrow">{t["cta_sub_" + variant + "_m"]}</span>')

    return f'''<section class="cta" aria-labelledby="cta-title">
  <div class="cta-panel" data-pop>
    <div class="cta-sky" aria-hidden="true">{img(base, 'sky', 768, 432)}</div>
    <div class="qr-card bouncy"><img src="{base}assets/img/qr-get.svg" width="180" height="180" alt="{esc(t['qr_alt'])}" loading="lazy"><p>{t['cta_scan']}</p></div>
    <div class="cta-copy">
      <h2 id="cta-title">{t['cta_title']}</h2>
      <p class="when-soon">{sub('soon')}</p>
      <p class="when-live">{sub('live')}</p>
      <div class="stores">{apple_button(base, t)}{play_button(base, t)}</div>
    </div>
    <div class="cta-sheep" role="img" aria-label="{esc(t['cta_sheep'])}">
      <span class="peeker peeker-black">{img(base, 'sheep-hero-black', 214, 196)}</span>
      <span class="peeker peeker-white">{img(base, 'sheep-hero-white', 220, 201)}</span>
    </div>
  </div>
</section>'''


def home_page(lang):
    t = LANGS[lang]
    base = '../'
    hrefs = {'en': '../en/', 'tr': '../tr/'}
    s = f'{base}assets/img/'
    preload = [
        f'<link rel="preload" as="image" href="{s}sky.webp" imagesrcset="{s}sky.webp 1x, {s}sky@2x.webp 2x" media="(min-width: 701px)" fetchpriority="high">',
        f'<link rel="preload" as="image" href="{s}sky-narrow.webp" imagesrcset="{s}sky-narrow.webp 1x, {s}sky-narrow@2x.webp 2x" media="(max-width: 700px)" fetchpriority="high">',
    ]
    return '\n'.join([
        head(base, t, t['home_title'], t['home_desc'], f'/{lang}/',
             [('en', '/en/'), ('tr', '/tr/'), ('x-default', '/')], css=('base.css', 'home.css', 'game.css'), preload=preload),
        '<body class="home">',
        f'<a class="skip" href="#main">{t["skip"]}</a>',
        hero(base, t, hrefs),
        '<main>',
        how_section(base, t),
        daily_section(base, t),
        worlds_section(base, t),
        cozy_section(base, t),
        cta_section(base, t),
        '</main>',
        footer(base, t, hrefs, on_home=True),
        menu_sheet(base, t, hrefs),
        modal(base, t),
        sound_button(base, t, 'sound-fab'),
        scripts(base, 'config.js', 'main.js', 'audio.js', 'game.js'),
        '</body>\n</html>\n',
    ])


# ---------------------------------------------------------------------------------------------------------------
# Legal and support pages: the v2 frame around the legal text, which is copied unchanged from tools/legal/
# ---------------------------------------------------------------------------------------------------------------

def slug(text):
    table = str.maketrans('çğıöşüÇĞİÖŞÜ', 'cgiosuCGIOSU')
    return re.sub(r'[^a-z0-9]+', '-', text.translate(table).lower()).strip('-')


def parse_legal(source):
    title = re.search(r'<h1>(.*?)</h1>', source, re.S).group(1)
    updated = re.search(r'<p class="updated">(.*?)</p>', source, re.S).group(1)
    footer_block = re.search(r'<footer>(.*?)</footer>', source, re.S).group(1)
    meta = footer_block.split('<br>', 1)[1].strip()
    body = source[re.search(r'<p class="updated">.*?</p>', source, re.S).end():source.index('<footer>')].strip()
    return title, updated, meta, body


def style_tables(body):
    """Small two-column "detail / value" tables get the Figma key-value look; the rest stay left-aligned."""
    def mark(match):
        table = match.group(0)
        rows = re.findall(r'<tr>(.*?)</tr>', table, re.S)
        cells = [re.findall(r'<t[dh]>(.*?)</t[dh]>', row, re.S) for row in rows]
        plain = [[re.sub(r'<[^>]+>', '', c) for c in row] for row in cells]
        two = all(len(row) == 2 for row in plain)
        short = two and all(len(row[0]) <= 40 and len(row[1]) <= 70 for row in plain) and all(row[1] for row in plain)
        cls = 'kv' if short else ('two' if two else 'multi')
        return table.replace('<div class="table-wrap">', f'<div class="table-wrap {cls}" tabindex="0">', 1)

    return re.sub(r'<div class="table-wrap">.*?</table></div>', mark, body, flags=re.S)


def legal_page(lang, name):
    t = LANGS[lang]
    base = '../'
    title, updated, meta, body = parse_legal((LEGAL / lang / f'{name}.html').read_text(encoding='utf-8'))
    other = 'tr' if lang == 'en' else 'en'
    if name == 'privacy-request':
        counterpart = '../tr/kvkk.html#s13'
    else:
        counterpart = f'../{other}/{name}.html'
    hrefs = {lang: f'{name}.html', other: counterpart}
    toc = []
    extra_after = ''
    subtitle = t['legal_intro'].get(name, '')
    eyebrow = t['help_eyebrow'] if name == 'support' else t['legal_eyebrow']
    if lang == 'tr' and name == 'kvkk':
        eyebrow += ' · TR'

    if name == 'support':
        # The opening paragraph is the page's lead; each question becomes a card. The words are untouched.
        lead = re.search(r'^<p>(.*?)</p>', body, re.S)
        subtitle = ''
        intro = lead.group(0)
        body = body[lead.end():].strip()
        questions = []

        def card(match):
            index = len(questions)
            questions.append(match.group(1))
            return (f'<details class="faq" id="q{index + 1}" open><summary><h3><strong>{match.group(1)}</strong></h3></summary>'
                    f'<p>{match.group(2).strip()}</p></details>')

        items = re.search(r'<ul>(.*?)</ul>', body, re.S)
        faq = re.sub(r'<li><strong>(.*?)</strong>(.*?)</li>', card, items.group(1), flags=re.S)
        body = body[:items.start()] + f'<div class="faq-list">{faq}</div>' + body[items.end():]
        body = f'<div class="contact-card" id="contact">{intro}</div>\n\n' + body
        labels = t['support_toc']
        toc = [('contact', labels[0])]
        toc += [(f'q{i + 1}', labels[i + 1] if i + 1 < len(labels) else q) for i, q in enumerate(questions)]
        extra_after = f'''<div class="help-card" data-pop>
        <div><h2>{t['help_title']}</h2><p>{t['help_body']}</p></div>
        <a class="pill-orange bouncy" href="mailto:{EMAIL}">{t['help_button']}</a>
      </div>'''
    else:
        used = set()

        def anchor(match):
            attrs, text = match.group(1), match.group(2)
            found = re.search(r'id="([^"]+)"', attrs)
            if found:
                ident = found.group(1)
            else:
                ident = slug(re.sub(r'<[^>]+>', '', text))
                while ident in used:
                    ident += '-2'
                attrs += f' id="{ident}"'
            used.add(ident)
            toc.append((ident, re.sub(r'^\d+\.\s*', '', re.sub(r'<[^>]+>', '', text))))
            return f'<h2{attrs}>{text}</h2>'

        body = re.sub(r'<h2([^>]*)>(.*?)</h2>', anchor, body, flags=re.S)
    body = style_tables(body)

    toc_items = ''.join(f'<li><a href="#{ident}">{label}</a></li>' for ident, label in toc)
    toc_html = f'''<aside class="toc">
        <details open data-toc><summary>{t['toc']}</summary><ol>{toc_items}</ol></details>
        <script>if (matchMedia('(max-width: 900px)').matches) document.querySelector('[data-toc]').open = false;</script>
      </aside>''' if toc else ''
    page_title = f'{re.sub(r"<[^>]+>", "", title)} · Black Sheep'
    description = subtitle or re.sub(r'<[^>]+>', '', title) + ' · Black Sheep'
    alternates = []
    if name != 'privacy-request':
        alternates = [('en', f'/en/{name}.html'), ('tr', f'/tr/{name}.html')]
    subtitle_html = f'<p class="lead">{subtitle}</p>' if subtitle else ''
    return '\n'.join([
        head(base, t, html.unescape(page_title), html.unescape(description), f'/{lang}/{name}.html', alternates,
             css=('base.css', 'legal.css')),
        '<body class="legal">',
        f'<a class="skip" href="#main">{t["skip"]}</a>',
        '<header class="legal-hero">',
        f'<div class="legal-cloud" aria-hidden="true">{img(base, "cloud", 220, 136, lazy=False)}</div>',
        nav(base, t, hrefs, legal=True),
        f'''<div class="title-row">
    <div class="title-block">
      <p class="eyebrow">{eyebrow}</p>
      <h1>{title}</h1>
      {subtitle_html}
      <p class="updated">{updated}</p>
    </div>
    <div class="mascot" aria-hidden="true">{img(base, 'sheep-thinking', 200, 200, lazy=False)}</div>
  </div>''',
        '</header>',
        f'''<main class="legal-body{'' if toc else ' no-toc'}" id="main">
  <div class="legal-grid">
      {toc_html}
      <article class="content">
{body}

      {extra_after}
      <p class="page-meta">{meta}</p>
      </article>
  </div>
</main>''',
        footer(base, t, hrefs, on_home=False),
        menu_sheet(base, t, hrefs, legal=True),
        modal(base, t),
        scripts(base, 'config.js', 'main.js'),
        '</body>\n</html>\n',
    ])


# ---------------------------------------------------------------------------------------------------------------
# /get and /
# ---------------------------------------------------------------------------------------------------------------

def get_page():
    base = '../'
    en, tr = LANGS['en'], LANGS['tr']
    keys = ('get_title', 'get_redirect', 'get_android_title', 'get_android_body', 'get_android_live_title',
            'get_android_live_body', 'get_home', 'apple_small', 'apple_big', 'apple_aria', 'play_small', 'play_big',
            'play_soon', 'play_aria_soon', 'play_aria_live', 'modal_sheep')
    words = json.dumps({'tr': {k: tr[k] for k in keys}, 'en': {k: en[k] for k in keys}}, ensure_ascii=False).replace('<', '\\u003c')
    config = f'<script src="{base}assets/js/config.js?v={version("assets/js/config.js")}"></script>'
    redirect = f'<script src="{base}assets/js/get.js?v={version("assets/js/get.js")}"></script>'
    page_head = head(base, en, 'Get Black Sheep', en['home_desc'], '/get/', css=('base.css', 'get.css'),
                     preload=[f'<script type="application/json" id="get-words">{words}</script>', config, redirect], robots='noindex')
    return f'''{page_head}
<body class="get">
<main class="get-card" data-view="redirect">
  {img(base, 'sheep-hero-white', 150, 137, en['modal_sheep'], 'modal-sheep', lazy=False, extra='data-alt="modal_sheep"')}
  <h1 data-t="get_title">{en['get_title']}</h1>
  <p data-t="get_redirect" class="get-note">{en['get_redirect']}</p>
  <div class="stores">{apple_button(base, en)}{play_button(base, en)}</div>
  <a class="get-home bouncy" href="../en/" data-t="get_home">{en['get_home']}</a>
</main>
{scripts(base, 'main.js')}
</body>
</html>
'''


def root_page():
    en = LANGS['en']
    page_head = head('', en, en['home_title'], en['home_desc'], '/',
                     [('en', '/en/'), ('tr', '/tr/'), ('x-default', '/')], css=('base.css', 'get.css'),
                     preload=['<script>location.replace((/^tr\\b/i.test((navigator.languages && navigator.languages[0]) || navigator.language || "") ? "tr/" : "en/") + location.search + location.hash);</script>',
                              '<noscript><meta http-equiv="refresh" content="0; url=en/"></noscript>'])
    return f'''{page_head}
<body class="get">
<main class="get-card">
  <h1>Black Sheep · Kara Koyun</h1>
  <p class="root-links"><a class="pill-orange bouncy" href="en/">English</a> <a class="pill-orange bouncy" href="tr/" lang="tr">Türkçe</a></p>
</main>
</body>
</html>
'''


def write(path, content):
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding='utf-8')
    print(f'wrote {path} ({len(content.encode()) // 1024} KB)')


def main():
    for lang in LANGS:
        write(f'{lang}/index.html', home_page(lang))
        for source in sorted((LEGAL / lang).glob('*.html')):
            write(f'{lang}/{source.name}', legal_page(lang, source.stem))
    write('get/index.html', get_page())
    write('index.html', root_page())


if __name__ == '__main__':
    main()
