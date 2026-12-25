#!/usr/bin/env python3
"""Builds www.chesstadum.com into _site/. Python 3.10+, standard library only.

    python3 build.py           build the site into _site/
    python3 build.py serve     build, then serve it on http://localhost:8000 like GitHub Pages does

Content lives in content/<lang>/: site.json holds the shared chrome and the home page, and each
other page is an HTML fragment that opens with a JSON comment holding its title and description.
Everything in static/ is copied as is.
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
CONFIG = json.loads((ROOT / "config.json").read_text())
SITE_URL = CONFIG["url"]
LANGS = CONFIG["languages"]
DEFAULT_LANG = LANGS[0]
PAGES = ["privacy", "terms", "support", "acknowledgements"]
ASSET_VERSION = None


def esc(text):
    return html.escape(text, quote=True)


def page_path(lang, page):
    """The public path of a page: / and /privacy in English, /fr/ and /fr/privacy in French."""
    prefix = "" if lang == DEFAULT_LANG else f"/{lang}"
    return f"{prefix}/" if page == "index" else f"{prefix}/{page}"


def output_file(lang, page):
    folder = OUT if lang == DEFAULT_LANG else OUT / lang
    return folder / ("index.html" if page == "index" else f"{page}.html")


def load_strings(lang):
    return json.loads(apply_flags((ROOT / "content" / lang / "site.json").read_text()))


def flag(name):
    return bool(CONFIG["flags"].get(name))


def apply_flags(text, marker=("<!--", "-->"), trailing=""):
    """Keeps <!--if:flag--> blocks when the flag is on in config.json, and <!--if:!flag--> ones when it's off.
    Blocks can nest, and stylesheets use /*if:flag*/ … /*endif*/ instead."""
    open_, close = map(re.escape, marker)
    innermost = re.compile(rf"{open_}if:(!?)(\w+){close}((?:(?!{open_}if:).)*?){open_}endif{close}{trailing}", re.S)
    def keep(match):
        negate, name, body = match.group(1) == "!", match.group(2), match.group(3)
        return body if flag(name) != negate else ""
    while (applied := innermost.sub(keep, text)) != text:
        text = applied
    return text


def load_fragment(lang, page):
    text = (ROOT / "content" / lang / f"{page}.html").read_text()
    match = re.match(r"\s*<!--(\{.*?\})-->\s*", text, re.S)
    meta = json.loads(match.group(1))
    return meta, apply_flags(text[match.end():])


def fill_links(lang, text):
    """Replaces {privacy}, {terms}, {support} and {acknowledgements} with the page's path in this
    language, and {email}, {app_store_url} and {play_store_url} with their values from config.json."""
    text = text.replace("{email}", CONFIG["support_email"]).replace("{app_store_url}", CONFIG["app_store_url"])
    text = text.replace("{play_store_url}", CONFIG["play_store_url"])
    for p in PAGES:
        text = text.replace("{" + p + "}", page_path(lang, p))
    return text


def screens(lang):
    """The screenshots in order, from static/img/screens/<lang>/ when that locale has its own set,
    else from the English set."""
    folder = ROOT / "static" / "img" / "screens"
    own = folder / lang
    source = own if own.is_dir() and any(own.glob("*-600.webp")) else folder / DEFAULT_LANG
    return {f.name.removesuffix("-600.webp"): f"/img/screens/{source.name}/{f.name.removesuffix('-600.webp')}"
            for f in sorted(source.glob("*-600.webp"))}


def screenshot(src, alt, eager=False, sizes="(min-width: 900px) 340px, 72vw"):
    loading = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return (f'<img class="shot" src="{src}-600.webp" srcset="{src}-600.webp 600w, {src}-1000.webp 1000w" '
            f'sizes="{sizes}" width="600" height="1304" alt="{esc(alt)}" {loading}>')


def badge(t, extra_class=""):
    lang = t["badge_locale"]
    return (f'<a class="badge {extra_class}" href="{CONFIG["app_store_url"]}">'
            f'<picture><source srcset="/img/badges/{lang}-white.svg" media="(prefers-color-scheme: dark)">'
            f'<img src="/img/badges/{lang}-black.svg" width="{t["badge_width"]}" height="54" alt="{esc(t["badge_alt"])}"></picture></a>')


def badges(t):
    """The App Store badge, followed by Google Play's when flags.play_store is on."""
    if not flag("play_store"):
        return badge(t)
    play = t["play_store"]
    return (badge(t) + f'<a class="badge" href="{CONFIG["play_store_url"]}">'
            f'<img src="/img/badges/{t["badge_locale"]}-google-play.png" width="{play["badge_width"]}" height="54" alt="{esc(play["badge_alt"])}"></a>')


def wordmark(tag="span", extra=""):
    return f'<{tag} class="wordmark"{extra}><span class="wm-chess">Chess</span><span class="wm-tadum">tadum</span></{tag}>'


def layout(lang, page, t, title, description, body, page_class=""):
    path = page_path(lang, page)
    alternates = "\n".join(
        f'<link rel="alternate" hreflang="{l}" href="{SITE_URL}{page_path(l, page)}">' for l in LANGS)
    alternates += f'\n<link rel="alternate" hreflang="x-default" href="{SITE_URL}{page_path(DEFAULT_LANG, page)}">'
    switcher = "".join(
        f'<a href="{page_path(l, page)}" hreflang="{l}" lang="{l}"'
        + (' aria-current="true"' if l == lang else "")
        + f'>{esc(load_strings(l)["language_name"])}</a>' for l in LANGS)
    nav = t["nav"]
    home = page_path(lang, "index")
    header_links = "".join(
        f'<a href="{home}#{anchor}">{esc(nav[anchor])}</a>' for anchor in ("how", "faq"))
    footer_links = "".join(
        f'<a href="{page_path(lang, p)}">{esc(t["footer"][p])}</a>' for p in PAGES)
    full_title = title if page == "index" else f'{title} · Chesstadum'
    og_image = f'{SITE_URL}/img/og/og-{lang}.png'
    v = ASSET_VERSION
    return f"""<!doctype html>
<html lang="{t['html_lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{SITE_URL}{path}">
{alternates}
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#FFFFFF" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#262421" media="(prefers-color-scheme: dark)">
<meta name="apple-itunes-app" content="app-id={CONFIG['app_store_id']}">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="stylesheet" href="/css/site.css?v={v}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Chesstadum">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{SITE_URL}{path}">
<meta property="og:image" content="{og_image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(t['og_alt'])}">
<meta property="og:locale" content="{t['og_locale']}">
{"".join(f'<meta property="og:locale:alternate" content="{load_strings(l)["og_locale"]}">' for l in LANGS if l != lang)}
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(full_title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{og_image}">
</head>
<body class="{page_class}">
<a class="skip" href="#main">{esc(t['skip'])}</a>
<header class="site-header">
  <div class="wrap header-row">
    <a class="logo" href="{home}" aria-label="{esc(t['home_label'])}">
      <span class="tile" aria-hidden="true"><img src="/img/knight-mark.svg" width="28" height="28" alt=""></span>
      {wordmark()}
    </a>
    <nav class="header-nav" aria-label="{esc(t['nav_label'])}">{header_links}</nav>
    <nav class="lang" aria-label="{esc(t['language_label'])}">{switcher}</nav>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="site-footer">
  <div class="wrap footer-row">
    <div class="footer-brand">
      <a class="logo" href="{home}"><span class="tile" aria-hidden="true"><img src="/img/knight-mark.svg" width="28" height="28" alt=""></span>{wordmark()}</a>
      <p>{esc(t['footer']['tagline'])}</p>
    </div>
    <nav class="footer-nav" aria-label="{esc(t['footer']['label'])}">{footer_links}<a href="mailto:{CONFIG['support_email']}">{esc(CONFIG['support_email'])}</a></nav>
  </div>
  <div class="wrap fineprint">
    <p>{t['footer']['legal']}{' ' + t['play_store']['legal'] if flag('play_store') else ''}</p>
    <p>© {CONFIG['copyright_year']} {esc(CONFIG['copyright_holder'])}</p>
  </div>
</footer>
</body>
</html>
"""


def home(lang, t):
    h = t["home"]
    shots = screens(lang)
    alts = h["screens"]

    def shot(name, eager=False):
        return screenshot(shots[name], alts[name], eager)

    def feature_art(f):
        if "screens" in f:
            pair = "".join(screenshot(shots[n], alts[n], sizes="(min-width: 900px) 230px, 42vw") for n in f["screens"])
            return f'<div class="feature-art pair">{pair}</div>'
        return f'<div class="feature-art">{shot(f["screen"])}</div>'

    steps = "".join(
        f'<li class="step"><span class="step-num" aria-hidden="true">{i}</span><h3>{esc(s["title"])}</h3><p>{s["text"]}</p></li>'
        for i, s in enumerate(h["how"]["steps"], 1))
    features = "".join(
        f'<article class="feature">{feature_art(f)}'
        f'<div class="feature-text"><p class="eyebrow">{esc(f["eyebrow"])}</p><h3>{esc(f["title"])}</h3><p>{f["text"]}</p>'
        + ("<ul class=\"ticks\">" + "".join(f"<li>{esc(x)}</li>" for x in f.get("points", [])) + "</ul>" if f.get("points") else "")
        + ("<dl class=\"modes\">" + "".join(f"<div><dt>{esc(m['name'])}</dt><dd>{m['text']}</dd></div>" for m in f["modes"]) + "</dl>" if f.get("modes") else "")
        + "</div></article>"
        for f in h["features"]["items"])
    mentors = "".join(
        f'<li class="mentor"><img src="/img/mentors/{m["id"]}.svg" width="160" height="150" alt="" loading="lazy">'
        f'<h3>{esc(m["name"])}</h3><p class="mentor-tagline">{esc(m["tagline"])}</p><p>{esc(m["text"])}</p></li>'
        for m in h["mentors"]["items"])
    privacy_points = "".join(f"<li>{esc(p)}</li>" for p in h["privacy"]["points"])
    note = h["hero"]["note"]
    answers = {}
    if flag("play_store"):
        note = t["play_store"]["hero_note"]
        answers = t["play_store"]["faq"]
    faq = "".join(
        f'<details><summary>{esc(q["q"])}</summary><div class="answer"><p>{answers.get(q["q"], q["a"])}</p></div></details>'
        for q in h["faq"]["items"])
    body = f"""
<section class="hero">
  <div class="wrap hero-row">
    <div class="hero-copy">
      <img class="app-icon" src="/img/app-icon-256.webp" width="112" height="112" alt="">
      <h1>{wordmark()}<span class="visually-hidden"> · </span><span class="tagline">{esc(t['tagline'])}</span></h1>
      <p class="lede">{esc(t['line'])}</p>
      <p class="hero-sub">{esc(h['hero']['sub'])}</p>
      <div class="cta-row">{badges(t)}<p class="cta-note">{esc(note)}</p></div>
    </div>
    <div class="hero-art">{shot('01-today', eager=True)}</div>
  </div>
</section>

<section class="band" id="how" aria-labelledby="how-title">
  <div class="wrap">
    <h2 id="how-title">{esc(h['how']['heading'])}</h2>
    <p class="section-intro">{esc(h['how']['intro'])}</p>
    <ol class="steps">{steps}</ol>
  </div>
</section>

<section class="features" id="features" aria-labelledby="features-title">
  <div class="wrap">
    <h2 id="features-title">{esc(h['features']['heading'])}</h2>
    {features}
  </div>
</section>

<section class="band" id="mentors" aria-labelledby="mentors-title">
  <div class="wrap">
    <h2 id="mentors-title">{esc(h['mentors']['heading'])}</h2>
    <p class="section-intro">{esc(h['mentors']['intro'])}</p>
    <ul class="mentors">{mentors}</ul>
  </div>
</section>

<section class="privacy-band" id="privacy" aria-labelledby="privacy-title">
  <div class="wrap privacy-row">
    <img class="privacy-art" src="/img/mentors/knight-celebrating.svg" width="200" height="200" alt="" loading="lazy">
    <div>
      <h2 id="privacy-title">{esc(h['privacy']['heading'])}</h2>
      <p>{esc(h['privacy']['text'])}</p>
      <ul class="ticks">{privacy_points}</ul>
      <p><a class="text-link" href="{page_path(lang, 'privacy')}">{esc(h['privacy']['link'])}</a></p>
    </div>
  </div>
</section>

<section class="faq-section" id="faq" aria-labelledby="faq-title">
  <div class="wrap narrow">
    <h2 id="faq-title">{esc(h['faq']['heading'])}</h2>
    <div class="faq">{faq}</div>
    <p class="faq-more">{h['faq']['more']}</p>
  </div>
</section>

<section class="closing">
  <div class="wrap closing-row">
    <img src="/img/app-icon-256.webp" width="96" height="96" alt="" loading="lazy">
    <h2>{esc(h['closing']['heading'])}</h2>
    <p>{esc(t['line'])}</p>
    {f'<div class="badges">{badges(t)}</div>' if flag("play_store") else badge(t)}
  </div>
</section>
"""
    return layout(lang, "index", t, f"Chesstadum: {t['tagline']}", h["description"], fill_links(lang, body), "home")


def article(lang, page, t):
    meta, content = load_fragment(lang, page)
    notice = ""
    if meta.get("legal") and lang != DEFAULT_LANG:
        notice = f'<p class="notice">{t["english_prevails"].replace("{url}", page_path(DEFAULT_LANG, page))}</p>'
    updated = f'<p class="updated">{esc(t["updated"])} {esc(meta["updated"])}</p>' if meta.get("updated") else ""
    content = fill_links(lang, content)
    body = f"""
<article class="doc">
  <div class="wrap narrow">
    <h1>{esc(meta['heading'])}</h1>
    {updated}{notice}
    {content}
  </div>
</article>
"""
    return layout(lang, page, t, meta["title"], meta["description"], body, f"page-{page}")


def not_found(t_all):
    """One 404 page for every language, since GitHub Pages serves /404.html for any missing path."""
    t = t_all[DEFAULT_LANG]
    blocks = "".join(
        f'<div lang="{t_all[l]["html_lang"]}" class="nf-block"><h1>{esc(t_all[l]["not_found"]["heading"])}</h1>'
        f'<p>{esc(t_all[l]["not_found"]["text"])}</p><p><a class="button" href="{page_path(l, "index")}">{esc(t_all[l]["not_found"]["home"])}</a></p></div>'
        for l in LANGS)
    body = f"""
<section class="not-found">
  <div class="wrap narrow">
    <img src="/img/mentors/knight-thinking.svg" width="180" height="180" alt="">
    {blocks}
  </div>
</section>
"""
    page = layout(DEFAULT_LANG, "index", t, t["not_found"]["title"], t["not_found"]["text"], body, "page-404")
    page = re.sub(r'<link rel="(canonical|alternate)"[^>]*>\n?', "", page)
    return page.replace('<meta name="color-scheme"', '<meta name="robots" content="noindex">\n<meta name="color-scheme"')


def french_spacing(page):
    """Puts the narrow no-break space French typography wants before ? ! ; : and inside « », in text only."""
    def fix(match):
        text = match.group(0)
        text = re.sub(r" ([?!;:»])", "\u202f\\1", text)
        return re.sub(r"« ", "«\u202f", text)
    head, body = page.split("<body", 1)
    return head + "<body" + re.sub(r">[^<]+<", fix, body)


def sitemap():
    urls = []
    for page in ["index"] + PAGES:
        links = "".join(
            f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{SITE_URL}{page_path(l, page)}"/>' for l in LANGS)
        links += f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{SITE_URL}{page_path(DEFAULT_LANG, page)}"/>'
        for lang in LANGS:
            urls.append(f"  <url>\n    <loc>{SITE_URL}{page_path(lang, page)}</loc>{links}\n  </url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
            + "\n".join(urls) + "\n</urlset>\n")


def build():
    global ASSET_VERSION
    import hashlib
    css = apply_flags((ROOT / "static" / "css" / "site.css").read_text(), ("/*", "*/"), trailing=r"\n?")
    ASSET_VERSION = hashlib.sha256(css.encode()).hexdigest()[:10]
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "static", OUT)
    (OUT / "css" / "site.css").write_text(css)
    strings = {lang: load_strings(lang) for lang in LANGS}
    for lang in LANGS:
        t = strings[lang]
        files = {"index": home(lang, t)} | {p: article(lang, p, t) for p in PAGES}
        for page, text in files.items():
            if lang == "fr":
                text = french_spacing(text)
            target = output_file(lang, page)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
    (OUT / "404.html").write_text(not_found(strings))
    (OUT / "sitemap.xml").write_text(sitemap())
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")
    print(f"Built {len(list(OUT.rglob('*.html')))} pages into {OUT.relative_to(ROOT)}/")


def serve(port=8000):
    """Serves _site/ the way GitHub Pages does: /privacy finds privacy.html and misses get 404.html."""
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    class Handler(SimpleHTTPRequestHandler):
        def send_head(self):
            path = self.path.split("?")[0].split("#")[0]
            target = OUT / path.lstrip("/")
            if not target.exists() and Path(str(target) + ".html").is_file():
                self.path = path + ".html"
            elif not target.exists():
                body = (OUT / "404.html").read_bytes()
                self.send_response(404)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return None
            return super().send_head()

    print(f"Serving on http://localhost:{port}")
    ThreadingHTTPServer(("", port), partial(Handler, directory=str(OUT))).serve_forever()


if __name__ == "__main__":
    build()
    if len(sys.argv) > 1 and sys.argv[1] == "serve":
        serve(int(sys.argv[2]) if len(sys.argv) > 2 else 8000)
