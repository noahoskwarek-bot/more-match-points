#!/usr/bin/env python3
"""Static site generator for More Match Points (GitHub Pages, main branch root, custom domain from site.json base_url).

Edit site.json (or src/style.css, src/site.js, tools/art.py), then:
    python3 build.py            # write all generated files
    python3 build.py --check    # exit 1 if anything is out of date (run before committing)
Sitemap lastmod is per page: existing URLs stay 2026-10-24, and a town may set its own lastmod in towns.json. BUILD_DATE (default: today) is used for the footer year. See README.md.
"""
import datetime, html, json, os, sys
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import art  # noqa: E402

BUILD_DATE = os.environ.get('BUILD_DATE') or datetime.date.today().isoformat()
e = lambda t: html.escape(str(t), quote=True)


def read(p):
    with open(os.path.join(ROOT, p), encoding='utf-8') as f:
        return f.read()


S = json.loads(read('site.json'))
_TJ = json.loads(read('towns.json'))
TOWNS = _TJ['towns']
GUIDE = _TJ['court_guide']
TOWNS = sorted(TOWNS, key=lambda x: x['name'].casefold())
PRICE = f'${S["price"]}'
PROG, PLUS = S['program'], S['program_plus']
MMP_PRICE = f'${PROG["price"]}'
MMP_REG = f'${PROG["lessons"] * S["price"]}'   # "normally": lessons x the single lesson price
PLUS_PRICE = f'${PLUS["price"]}'
PLUS_REG = f'${PLUS["lessons"] * S["price"]}'
TOWN_LIST = ', '.join(x['name'] for x in TOWNS[:-1]) + ' and ' + TOWNS[-1]['name']


def fill(v):
    """{price} and {towns} in any site.json / towns.json text -> the single price setting / every town."""
    if isinstance(v, str):
        return v.replace('{price}', PRICE).replace('{towns}', TOWN_LIST).replace('{town_count}', str(len(TOWNS))).replace('{mmp_price}', MMP_PRICE)
    if isinstance(v, list):
        return [fill(x) for x in v]
    if isinstance(v, dict):
        return {k: fill(x) for k, x in v.items()}
    return v


S, TOWNS, GUIDE = fill(S), fill(TOWNS), fill(GUIDE)
PROG, PLUS = S['program'], S['program_plus']
BASE_URL = S['base_url'].rstrip('/')
HOST = urlparse(BASE_URL).hostname
BASE = urlparse(BASE_URL).path.rstrip('/')   # "" on the custom domain, "/<repo>" on a github.io project URL
AREAS = S['area_line']
COACH = {'@type': 'Person', 'name': S['coach'], 'jobTitle': 'PTR Certified Tennis Instructor'}
FONT_CSS = '''@font-face{font-family:"Anton";font-style:normal;font-weight:400;font-display:swap;src:url(%(b)s/fonts/anton-latin.woff2) format("woff2")}
@font-face{font-family:"Inter";font-style:normal;font-weight:400 800;font-display:swap;src:url(%(b)s/fonts/inter-latin-var.woff2) format("woff2")}
'''


def u(path=''):
    return f'{BASE}/{path}'


def css():
    return FONT_CSS % {'b': BASE} + read('src/style.css')


def mark(cls='mark'):
    return (f'<svg class="{cls}" viewBox="0 0 100 100" aria-hidden="true" focusable="false">'
            f'{art.ball(50, 50, 46, art.OPTIC, art.NAVY, 6)}</svg>')


ARROW = '<svg class="arr" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M5 12h13M13 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
TICK = '<svg class="tick" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M5 12.5l4.2 4.2L19 7" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'


BIZ_ID = BASE_URL + '/#business'
PERSON_ID = BASE_URL + '/about/#lucas'


def offer(area=None):
    o = {'@type': 'Offer', 'name': f'1-on-1 private tennis lesson ({S["lesson_length"]})',
         'price': str(S['price']), 'priceCurrency': 'USD', 'url': BASE_URL + '/#request',
         'priceSpecification': {'@type': 'UnitPriceSpecification', 'price': str(S['price']), 'priceCurrency': 'USD',
                                'unitCode': 'HUR', 'unitText': 'hour',
                                'referenceQuantity': {'@type': 'QuantitativeValue', 'value': 1, 'unitCode': 'HUR'}}}
    if area:
        o['areaServed'] = area
    return o


def city(name):
    return {'@type': 'City', 'name': f'{name}, {S["state"]}',
            'containedInPlace': {'@type': 'State', 'name': 'Connecticut'}}


def base_graph():
    biz = {
        '@type': ['LocalBusiness', 'SportsActivityLocation'],
        '@id': BIZ_ID,
        'name': S['name'],
        'description': S['description'],
        'url': BASE_URL + '/',
        'image': BASE_URL + '/images/og-image.png',
        'logo': BASE_URL + '/icon-512.png',
        'priceRange': f'{PRICE} per {S["lesson_length"]}',
        'areaServed': [city(c) for c in sorted(S['area_cities'], key=str.casefold)],
        'address': {'@type': 'PostalAddress', 'addressLocality': S['area_cities'][0], 'addressRegion': S['state'], 'addressCountry': 'US'},
        'founder': {'@type': 'Person', '@id': PERSON_ID, 'name': S['coach'], 'url': BASE_URL + '/about/'},
        'employee': {'@id': PERSON_ID},
        'slogan': S['tagline'],
        'knowsAbout': ['Tennis', 'Private tennis lessons', 'Tennis lessons for kids', 'Beginner tennis lessons'],
        'makesOffer': offer(),
    }
    return [biz]


def person_node():
    return {
        '@type': 'Person',
        '@id': PERSON_ID,
        'name': S['coach'],
        'url': BASE_URL + '/about/',
        'jobTitle': 'PTR Certified Tennis Instructor',
        'worksFor': {'@id': BIZ_ID},
        'knowsAbout': ['Tennis', 'Tennis instruction', 'Professional Tennis Registry (PTR) certification', 'USTA tournament tennis'],
        'hasCredential': {'@type': 'EducationalOccupationalCredential', 'name': 'PTR Certified Tennis Instructor',
                          'credentialCategory': 'certification',
                          'recognizedBy': {'@type': 'Organization', 'name': 'Professional Tennis Registry (PTR)'}},
        'alumniOf': {'@type': 'HighSchool', 'name': 'Pomperaug High School', 'address': {'@type': 'PostalAddress', 'addressLocality': 'Southbury', 'addressRegion': 'CT', 'addressCountry': 'US'}},
    }


def crumbs(items):
    """items: [(name, path)] from Home to the current page."""
    return {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': BASE_URL + '/' + p} for i, (n, p) in enumerate(items)]}


def jsonld(extra=()):
    data = {'@context': 'https://schema.org', '@graph': base_graph() + list(extra)}
    return json.dumps(data, ensure_ascii=False, indent=1).replace('</', '<\\/')


def head(title, desc, path, noindex=False, ld_extra=(), og=None, robots_content='noindex'):
    canon = BASE_URL + '/' + path
    robots = f'<meta name="robots" content="{robots_content}">\n' if noindex else ''
    ld = '' if noindex else f'<script type="application/ld+json">\n{jsonld(ld_extra)}\n</script>\n'
    og = og or 'images/og-image.png'
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canon)}">
{robots}<meta name="theme-color" content="{art.NAVY}">
<meta name="color-scheme" content="dark light">
<link rel="preload" href="{u('fonts/anton-latin.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{u('fonts/inter-latin-var.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="icon" href="{u('favicon.ico')}" sizes="any">
<link rel="icon" href="{u('favicon.svg')}" type="image/svg+xml">
<link rel="apple-touch-icon" href="{u('apple-touch-icon.png')}">
<link rel="manifest" href="{u('site.webmanifest')}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(S['name'])}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(canon)}">
<meta property="og:image" content="{BASE_URL}/{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(S['name'])}: private tennis lessons with {e(S['coach'])}, {e(PRICE)} per {e(S['lesson_length'])}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{BASE_URL}/{og}">
{ld}<style>{css()}</style>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top" id="top"><div class="wrap">
<a class="brand" href="{u()}">{mark()}<span class="word">{e(S['name'])}</span></a>
{nav(path)}
<a class="btn optic sm hdr-cta" href="{u()}#request">Request a lesson</a>
</div></header>
'''


CHEV = '<svg class="chev" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'


def dropdown(key, label, href, links):
    """Disclosure menu. Without JS the label is a plain link to href; site.js swaps in the button."""
    items = ''.join(f'<li><a href="{h}">{e(n)}</a></li>' for n, h in links)
    style = ''
    if key == 'loc':
        n = sum(1 for name, _ in links if name != 'All locations')
        style = f' style="--loc-rows-2:{(n + 1) // 2};--loc-rows-3:{(n + 2) // 3}"'
    return (f'<li class="dd" data-dd="{key}"><a class="dd-link" href="{href}">{e(label)}</a>'
            f'<button class="dd-btn" type="button" aria-expanded="false" aria-controls="dd-{key}" hidden>{e(label)}{CHEV}</button>'
            f'<ul class="dd-menu dd-{key}" id="dd-{key}"{style}>{items}</ul></li>')


def nav(path=''):
    locs = [(f'{x["name"]}, CT', town_url(x)) for x in TOWNS] + [('All locations', u('tennis-lessons/'))]
    about = [('About Lucas', u('about/')), ('Luc\u2019s Bag', u(LB_PATH)), ('FAQ', u('faq/'))]
    revs = [r for r in S.get('reviews', []) if r.get('text') and r.get('name')]
    tes = ''
    if revs:
        tes_href = '#testimonials' if path == '' else f'{u()}#testimonials'
        tes = f'<li><a href="{tes_href}">Testimonials</a></li>'
    return (f'<button class="burger" type="button" aria-expanded="false" aria-controls="site-nav" aria-label="Menu" hidden>'
            f'<span class="bars" aria-hidden="true"><i></i><i></i><i></i></span></button>'
            f'<nav class="nav" id="site-nav" aria-label="Main"><ul class="nav-list">'
            f'<li><a href="{u()}#how">How it works</a></li><li><a href="{u()}#pricing">Pricing</a></li>'
            f'{tes}'
            f'<li><a href="{u("mmp-program/")}">MMP Program</a></li>'
            f'{dropdown("loc", "Locations", u("tennis-lessons/"), locs)}{dropdown("about", "About", u("about/"), about)}'
            f'<li><a href="{u("clients/")}">🔒 Client Booking</a></li>'
            f'<li class="nav-cta"><a class="btn optic block" href="{u()}#request">Request a lesson {ARROW}</a></li>'
            f'</ul></nav>')


def foot(sticky=True, sticky_href=None, sticky_label='Request a lesson'):
    bar = f'<div class="sticky" id="sticky"><a class="btn optic block" href="{sticky_href or u() + '#request'}">{e(sticky_label)} {ARROW}</a></div>\n' if sticky else ''
    year = BUILD_DATE[:4]
    return f'''<footer class="foot"><div class="wrap">
<div class="foot-brand">{mark()}<div><p class="word">{e(S['name'])}</p><p>{e(S['footer_line'])}</p></div></div>
<p class="foot-area">Private tennis lessons · {e(AREAS)}</p>
<nav class="foot-towns" aria-label="Tennis lessons by town"><p class="foot-h"><a href="{u('tennis-lessons/')}">Locations</a></p><ul>{''.join(f'<li><a href="{u("tennis-lessons/" + x["slug"] + "/")}">{e(x["name"])}</a></li>' for x in TOWNS)}</ul></nav>
<p class="foot-links"><a href="{u('mmp-program/')}">MMP Program</a><a href="{u('about/')}">About Lucas</a><a href="{u(LB_PATH)}">Luc’s Bag</a><a href="{u('faq/')}">FAQ</a><a href="{u('tennis-lessons/')}">All locations</a><a href="{u('high-school-prep/')}">High School Prep</a><a href="{u('ct-tennis-courts/')}">Public Courts Guide</a><a href="{u('charleston/')}">Charleston, SC Visits</a><a href="{u('clients/')}">🔒 Client Booking</a></p>
<p><a class="foot-cta" href="{u()}#request">Request a lesson {ARROW}</a></p>
<p class="fine">© {year} {e(S['name'])}</p>
<p class="fine site-credit">Website designed by <a href="https://noahsarcmedia.com" target="_blank" rel="noopener">Noah's Arc Media</a></p>
</div></footer>
{bar}<script data-goatcounter="https://morematchpoints.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
<script>{read('src/site.js')}</script>
</body>
</html>
'''


def form():
    if not S.get('form_endpoint'):
        return ''
    skills = ''.join(f'<option>{e(x)}</option>' for x in S['skill_levels'])
    return f'''<form class="form" id="request-form" action="{e(S['form_endpoint'])}" method="POST" aria-labelledby="form-title">
<h3 id="form-title">Lesson request</h3>
<input type="hidden" name="_subject" value="{e(S['form_subject'])}">
<div class="honey" aria-hidden="true"><label for="f-gotcha">Leave this empty</label><input id="f-gotcha" type="text" name="_gotcha" tabindex="-1" autocomplete="off"></div>
<div class="grid2">
<div class="field"><label for="f-name">Name</label><input id="f-name" name="name" type="text" autocomplete="name" required></div>
<div class="field"><label for="f-contact">Phone or email</label><input id="f-contact" name="phone_or_email" type="text" autocomplete="email" required aria-describedby="f-contact-hint"><span id="f-contact-hint" class="hint">Only used to reply about lessons.</span></div>
<div class="field"><label for="f-skill">Skill level</label><select id="f-skill" name="skill_level" required><option value="">Choose one</option>{skills}</select></div>
<div class="field"><label for="f-town">Your City/Town</label><input id="f-town" name="town" type="text" autocomplete="address-level2" required aria-describedby="f-town-hint"><span id="f-town-hint" class="hint">{e(S["town_missing_note"])}</span></div>
</div>
<div class="field"><label for="f-times">Preferred times <span class="hint">e.g. weekday afternoons, Saturday mornings</span></label><input id="f-times" name="preferred_times" type="text"></div>
<fieldset class="field pkg"><legend>Lesson package <span class="hint">Optional</span></legend>
<label class="opt" for="f-pkg-single"><input id="f-pkg-single" name="mmp_program" type="radio" value="Single lessons" checked><span>Single lessons <span class="hint">{e(PRICE)} per {e(S['lesson_length'])}</span></span></label>
<label class="opt" for="f-mmp"><input id="f-mmp" name="mmp_program" type="radio" value="MMP Program ({PROG['lessons']} lessons, {MMP_PRICE})"><span>{e(PROG['name'])} <span class="hint">{e(PROG['lessons'])} lessons for {e(MMP_PRICE)}</span></span></label>
<label class="opt" for="f-mmp-plus"><input id="f-mmp-plus" name="mmp_program" type="radio" value="MMP+ ({PLUS['lessons']} lessons, {PLUS_PRICE})"><span>{e(PLUS['name'])} <span class="hint">{e(PLUS['lessons'])} lessons for {e(PLUS_PRICE)}</span></span></label>
<p class="hint"><a href="{u('mmp-program/')}">What’s included in the MMP Program and MMP+</a></p>
</fieldset>
<div class="field"><label for="f-msg">Message <span class="hint">Optional: goals, age of the player, anything else</span></label><textarea id="f-msg" name="message" rows="4"></textarea></div>
<p class="form-err" id="form-err" role="alert" tabindex="-1" hidden>Sorry, your request didn't go through. Please check your connection and try again in a moment.</p>
<button class="btn optic block" type="submit">Send lesson request {ARROW}</button>
</form>'''


def hero_art():
    if S.get('hero_photo'):
        alt = S.get('hero_photo_alt') or f'{S["coach"]} playing tennis'
        return (f'<figure class="hero-art photo"><img src="{u(S["hero_photo"])}" alt="{e(alt)}" width="1062" height="1480" '
                f'fetchpriority="high" decoding="async"></figure>')
    return (f'<figure class="hero-art">{art.court_svg("court")}'
            f'<figcaption class="art-tag"><span>1-on-1</span> Private lessons</figcaption></figure>')


def index():
    lines = S['hero_lines']
    hi = len(lines) - int(S.get('hero_highlight', 1))
    h1 = ''.join(f'<span class="ln{" hi" if i >= hi else ""}">{e(x)}</span>' for i, x in enumerate(lines))
    stats = stat_items()
    steps = ''.join(f'<li class="step reveal"><span class="num">0{i + 1}</span><h3>{e(s["title"])}</h3><p>{e(s["text"])}</p></li>'
                    for i, s in enumerate(S['steps']))
    ppts = ''.join(f'<li>{TICK}{e(p)}</li>' for p in S['price_points'])
    towns = town_chips()
    body = f'''<main id="main">
<section class="hero" aria-labelledby="hero-title"><div class="wrap hero-grid">
<div class="hero-copy">
<p class="eyebrow"><span class="dotb" aria-hidden="true"></span>{e(S['hero_eyebrow'])}</p>
<h1 id="hero-title">{h1}</h1>
<p class="lede">{e(S['hero_intro'])}</p>
<div class="ctas"><a class="btn optic" href="#request">Request a lesson {ARROW}</a><a class="btn line" href="#pricing">{e(PRICE)} / hour</a></div>
<p class="meta-row"><span class="m-price">{e(PRICE)} / {e(S['lesson_length'])}</span><span>{e(S['offer_notes'][0])}</span><span>{e(S['offer_notes'][1])}</span><span>{e(AREAS)}</span></p>
</div>
{hero_art()}
</div></section>
<section class="stats" id="credentials" aria-labelledby="cred-title"><div class="wrap">
<h2 id="cred-title" class="sr">Why train with Lucas</h2>
<ul class="stat-row">{stats}</ul>
<p class="stat-more"><a class="text-link" href="{u('about/')}">About Lucas and his experience {ARROW}</a></p>
{trust_row()}</div></section>
{meaning_section()}<section class="how" id="how" aria-labelledby="how-title"><div class="wrap">
<div class="sec-head reveal"><p class="kicker">How it works</p><h2 id="how-title">Request. Confirm. Play.</h2></div>
<ol class="steps">{steps}</ol>
</div></section>
{photos_section()}<section class="light price-sec" id="pricing" aria-labelledby="price-title"><div class="wrap price-grid">
<div class="sec-head reveal"><p class="kicker">Pricing</p><h2 id="price-title">Simple pricing.</h2>
<p class="body">{e(S['price_intro'])}</p></div>
<div class="price-card reveal">
<p class="pc-tag">Private lesson</p>
<p class="amount"><span class="cur">$</span>{e(S['price'])}</p>
<p class="per">per {e(S['lesson_length'])}</p>
<ul class="pc-list">{ppts}</ul>
<a class="btn optic block" href="#request">Request a lesson {ARROW}</a>
</div>
</div></section>
{program_teaser()}<section class="area" id="area" aria-labelledby="area-title"><div class="wrap area-grid">
<div class="sec-head reveal"><p class="kicker">Lesson area</p><h2 id="area-title">{e(S['area_title'])}</h2>
<p class="body">{e(S['area_intro'])}</p>{towns}
<p class="area-note">{e(S['town_missing_note'])}</p>
<p class="more"><a class="text-link" href="{u('tennis-lessons/')}">All locations {ARROW}</a></p></div>
<div class="area-box reveal">{art.area_svg(TOWNS)}</div>
</div></section>
{hs_teaser()}{reviews_section()}{winter_section()}{faq_block()}{lucs_bag_home()}<section class="book" id="request" aria-labelledby="book-title" tabindex="-1"><div class="wrap book-grid">
<div class="sec-head"><p class="kicker">Book</p><h2 id="book-title">{e(S['book_title'])}</h2>
<p class="body">{e(S['book_text'])}</p>
<p class="book-price"><strong>{e(PRICE)}</strong> per {e(S['lesson_length'])} · {e(' · '.join(S['offer_notes']))}</p></div>
{form()}
</div></section>
</main>
'''
    return head(S['title'], S.get('meta_description', S['description']), '') + body + foot()


def town_url(x):
    return u('tennis-lessons/' + x['slug'] + '/')


def town_chips(exclude=None):
    items = ''.join(f'<li><a href="{town_url(x)}">{e(x["name"])}<span class="sr">, CT tennis lessons</span></a></li>'
                    for x in TOWNS if x['name'] != exclude)
    return f'<ul class="towns links">{items}</ul>'


def faq_items(items):
    return ''.join(f'<details class="qa"><summary><span>{e(f["q"])}</span><span class="pm" aria-hidden="true"></span></summary>'
                   f'<div class="ans"><p>{e(f["a"])}</p></div></details>' for f in items)


def lucs_bag_home():
    """Homepage contextual link to /lucs-tennis-bag/, right after the home FAQ (which includes "What should I bring?")."""
    return f'''<section class="lb-home" id="lucs-bag" aria-label="Luc's Bag"><div class="wrap">
{lucs_bag_link('lb-home-line')}
</div></section>
'''


def faq_block():
    items = S['faq'][:int(S.get('home_faq_count', 4))]
    return f'''<section class="light faq-sec" id="faq" aria-labelledby="faq-title"><div class="wrap faq-grid">
<div class="sec-head reveal"><p class="kicker">FAQ</p><h2 id="faq-title">Good to know.</h2>
<p class="body">Quick answers about private tennis lessons, from what to bring to tennis lessons for kids.</p>
<p class="more"><a class="text-link" href="{u('faq/')}">All questions {ARROW}</a></p></div>
<div class="faq-list reveal">{faq_items(items)}</div>
</div></section>
'''


def review_blockquote(text):
    """Wrap a review in a blockquote with curly quotes. Blank lines become separate <p> tags."""
    paras = [p.strip() for p in text.split('\n\n') if p.strip()]
    if not paras:
        return '<blockquote></blockquote>'
    if len(paras) == 1:
        return f'<blockquote><p>\u201c{e(paras[0])}\u201d</p></blockquote>'
    parts = []
    for i, para in enumerate(paras):
        if i == 0:
            parts.append(f'<p>\u201c{e(para)}</p>')
        elif i == len(paras) - 1:
            parts.append(f'<p>{e(para)}\u201d</p>')
        else:
            parts.append(f'<p>{e(para)}</p>')
    return f'<blockquote>{"".join(parts)}</blockquote>'


def reviews_section():
    revs = [r for r in S.get('reviews', []) if r.get('text') and r.get('name')]
    if not revs:
        # Nothing is rendered (no box, no heading) until a real review exists.
        return ('<!-- Testimonials: hidden until there is a real quote. To add one, put it in "reviews" in site.json '
                '({"name": "J.M.", "text": "Their words, unedited.", "date": "YYYY-MM-DD"}, shared with permission), '
                'then run python3 build.py. The section then appears here automatically. -->\n')
    cards = ''.join(
        f'<figure class="rev reveal">{review_blockquote(r["text"])}'
        f'<figcaption>{e(r["name"])}{(" · " + e(r["date"])) if r.get("date") else ""}</figcaption></figure>'
        for r in revs
    )
    return f'''<section class="reviews" id="testimonials" aria-labelledby="rev-title"><div class="wrap">
<div class="sec-head reveal"><p class="kicker">Reviews</p><h2 id="rev-title">From the court.</h2></div>
<div class="rev-grid">{cards}</div>
{google_strip()}</div></section>
'''


def winter_section():
    """Year-round & winter/indoor lessons note (home and /faq/). No indoor club partnerships or fees are claimed."""
    w = S['winter']
    pts = ''.join(f'<li>{TICK}{e(p)}</li>' for p in w['points'])
    return f'''<section class="winter" id="winter" aria-labelledby="winter-title"><div class="wrap winter-grid">
<div class="sec-head reveal"><p class="kicker">{e(w['kicker'])}</p><h2 id="winter-title">{e(w['title'])}</h2>
<p class="body">{e(w['intro'])}</p></div>
<div class="winter-copy reveal"><ul class="winter-points">{pts}</ul>
<p class="more"><a class="btn optic" href="{u()}#request">{e(w['cta'])} {ARROW}</a></p></div>
</div></section>
'''


SHIELD = ('<svg class="shield" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M12 3l7 3v5.2c0 4.3-2.9 7.6-7 9.8-4.1-2.2-7-5.5-7-9.8V6z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>'
          '<path d="M8.6 12.2l2.4 2.4 4.4-4.8" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def usta_badge():
    t = S['usta']
    return (f'<a class="usta-badge" href="{e(t["url"])}" target="_blank" rel="noopener">{SHIELD}'
            f'<span><span class="ub-t">{e(t["name"])}</span>'
            f'<span class="ub-s">USTA # {e(t["number"])} · Safe Play Approved through {e(t["approved_through"])}</span></span>'
            f'<span class="sr">(opens Lucas\u2019s USTA coach profile in a new tab)</span></a>')


def trust_row():
    return f'<div class="trust-row">{usta_badge()}</div>\n'


def photos_section():
    p = S['coach_photos']
    items = ''.join(
        f'<li class="photo reveal"><figure><img src="{u(i["src"])}" alt="{e(i["alt"])}" width="{i["width"]}" height="{i["height"]}" '
        f'loading="lazy" decoding="async" style="object-position:{e(i.get("position", "50% 50%"))}">'
        f'<figcaption>{e(i["caption"])}</figcaption></figure></li>' for i in p['items'])
    return f'''<section class="court-photos" id="on-the-court" aria-labelledby="court-title"><div class="wrap">
<div class="sec-head reveal"><p class="kicker">{e(p['kicker'])}</p><h2 id="court-title">{e(p['title'])}</h2><p class="body">{e(p['intro'])}</p></div>
<ul class="photo-grid">{items}</ul>
</div></section>
'''


def google_strip():
    g = S['google_reviews']
    return f'''<div class="g-strip reveal">
<div class="g-rate"><span class="g-score" aria-hidden="true">★★★★★</span>
<span class="g-txt"><strong>{e(g['rating'])} ★ on Google</strong><span class="sr">Rated {e(g['rating'])} out of 5 stars on Google. </span><span class="g-sub">{e(g['text'])}</span></span></div>
<a class="btn optic" href="{e(g['url'])}" target="_blank" rel="noopener">{e(g['button'])} {ARROW}<span class="sr"> (opens in a new tab)</span></a>
</div>
'''


def hs_teaser():
    h = S['hs_prep']
    return f'''<section class="light hs-teaser" id="hs-prep" aria-labelledby="hs-title"><div class="wrap">
<div class="sec-head reveal"><p class="kicker">{e(h['teaser_kicker'])}</p><h2 id="hs-title">{e(h['teaser_title'])}</h2>
<p class="body">{e(h['teaser_text'])}</p>
<p class="more"><a class="btn optic" href="{u('high-school-prep/')}">{e(h['teaser_cta'])} {ARROW}</a><a class="text-link" href="{u('ct-tennis-courts/')}">Public tennis courts guide {ARROW}</a></p></div>
</div></section>
'''


def crumb_nav(items):
    lis = []
    for i, (n, p) in enumerate(items):
        if i == len(items) - 1:
            lis.append(f'<li><span aria-current="page">{e(n)}</span></li>')
        else:
            lis.append(f'<li><a href="{u(p)}">{e(n)}</a></li>')
    return f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{"".join(lis)}</ol></nav>'


def mini_price():
    ppts = ''.join(f'<li>{TICK}{e(p)}</li>' for p in S['price_points'])
    return f'''<aside class="price-card mini" aria-label="Lesson price">
<p class="pc-tag">Private lesson</p>
<p class="amount"><span class="cur">$</span>{e(S['price'])}</p>
<p class="per">per {e(S['lesson_length'])}</p>
<ul class="pc-list">{ppts}</ul>
<a class="btn optic block" href="{u()}#request">Request a lesson {ARROW}</a>
</aside>'''


def page_hero(eyebrow, h1, lede, crumbs_items, buttons=None):
    buttons = buttons or (f'<a class="btn optic" href="{u()}#request">Request a lesson {ARROW}</a>'
                          f'<a class="btn line" href="{u()}#pricing">{e(PRICE)} / hour</a>')
    return f'''<section class="hero page-hero"><div class="wrap">
{crumb_nav(crumbs_items)}
<p class="eyebrow"><span class="dotb" aria-hidden="true"></span>{e(eyebrow)}</p>
<h1 id="page-title">{h1}</h1>
<p class="lede">{e(lede)}</p>
<div class="ctas">{buttons}</div>
</div><div class="bg-court" aria-hidden="true">{art.court_svg('court', ball_on=False)}</div></section>
'''


def town_page(x):
    name = x['name']
    path = f'tennis-lessons/{x["slug"]}/'
    title = f'Private Tennis Lessons in {name}, CT | {S["name"]}'
    desc = x['lede'] if len(x['lede']) > 140 else f'{x["lede"]} Request a lesson online.'
    items = [('Home', ''), ('Tennis lessons', 'tennis-lessons/'), (f'{name}, CT', path)]
    paras = ''.join(f'<p>{e(b)}</p>' for b in x['body'])
    if x.get('courts'):
        li = ''.join(f'<li>{e(c)}</li>' for c in x['courts'])
        courts = (f'<div class="note"><h3>Public courts in {e(name)}</h3><ul>{li}</ul>'
                  f'<p>Listed by the town\u2019s parks and recreation department. Your lesson court is arranged when you book.</p></div>')
    else:
        courts = ('<div class="note"><h3>Where lessons happen</h3>'
                  f'<p>{e(x.get("where_note") or "At a local public court in the area, arranged with you when you book.")}</p></div>')
    service = {'@type': 'Service', '@id': BASE_URL + '/' + path + '#service',
               'name': f'Private tennis lessons in {name}, CT', 'serviceType': 'Private tennis lessons',
               'provider': {'@id': BIZ_ID}, 'areaServed': city(name), 'offers': offer(city(name)),
               'url': BASE_URL + '/' + path}
    h1 = f'<span class="ln">Private tennis lessons in</span> <span class="ln hi">{e(name)}, CT</span>'
    body = f'''<main id="main">
{page_hero(f'Tennis lessons · {name}, CT', h1, x['lede'], items)}
<section class="light town-sec"><div class="wrap town-grid">
<div class="prose reveal"><h2 class="h2s">Tennis lessons in {e(name)}</h2>{paras}{courts}</div>
{mini_price()}
</div></section>
<section class="area near"><div class="wrap">
<div class="sec-head"><p class="kicker">Nearby</p><h2>Other towns I teach in</h2></div>
{town_chips(exclude=name)}
<p class="more"><a class="text-link" href="{u('tennis-lessons/')}">All locations {ARROW}</a> <a class="text-link" href="{u('about/')}">About Lucas {ARROW}</a> <a class="text-link" href="{u('faq/')}">Lesson FAQ {ARROW}</a></p>
</div></section>
</main>
'''
    og = f'images/og/{x["slug"]}.jpg'
    return head(title, desc, path, ld_extra=[crumbs(items), service], og=og) + body + foot()


def towns_index():
    path = 'tennis-lessons/'
    title = f'Tennis Lessons by Town in Connecticut | {S["name"]}'
    desc = (f'Private tennis lessons with a PTR Certified coach in {len(TOWNS)} Connecticut towns, from Cheshire and Wolcott '
            f'to Bethel, Brookfield and Danbury. {PRICE} per hour.')
    items = [('Home', ''), ('Tennis lessons', path)]
    cards = ''.join(f'<li class="tcard reveal"><a href="{town_url(x)}"><span class="tn">{e(x["name"])}, CT</span>'
                    f'<span class="ts">{e(x["lede"])}</span><span class="tg">Tennis lessons in {e(x["name"])} {ARROW}</span></a></li>'
                    for x in TOWNS)
    lst = {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': f'{x["name"]}, CT',
                                                     'url': BASE_URL + town_url(x)} for i, x in enumerate(TOWNS)]}
    h1 = '<span class="ln">Tennis lessons</span> <span class="ln hi">by town.</span>'
    lede = ('Private 1-on-1 tennis lessons from Cheshire and Wolcott through Greater Waterbury to Bethel, Brookfield '
            'and Danbury, Connecticut. Your lesson court is arranged with you when you book.')
    body = f'''<main id="main">
{page_hero('Where I teach', h1, lede, items)}
<section class="light"><div class="wrap">
<ul class="tgrid">{cards}</ul>
</div></section>
<section class="area"><div class="wrap area-grid">
<div class="sec-head"><p class="kicker">Lesson area</p><h2>{NUM_WORDS.get(len(TOWNS), len(TOWNS))} towns, one hourly rate.</h2>
<p class="body">Every lesson is {e(PRICE)} per {e(S['lesson_length'])}, 1-on-1, with flexible scheduling. Don\u2019t see your town? Type it in the request form.</p>
<p class="more"><a class="btn optic" href="{u()}#request">Request a lesson {ARROW}</a> <a class="text-link" href="{u('ct-tennis-courts/')}">Public tennis courts guide {ARROW}</a></p></div>
<div class="area-box">{art.area_svg(TOWNS)}</div>
</div></section>
</main>
'''
    return head(title, desc, path, ld_extra=[crumbs(items), lst]) + body + foot()


NUM_WORDS = {9: 'Nine', 10: 'Ten', 11: 'Eleven', 12: 'Twelve', 13: 'Thirteen', 14: 'Fourteen', 15: 'Fifteen', 16: 'Sixteen', 17: 'Seventeen', 18: 'Eighteen', 19: 'Nineteen'}


def stat_items(reveal=True):
    return ''.join(f'<li class="stat{" reveal" if reveal else ""}"><span class="big">{e(s["big"])}</span><span class="lbl">{e(s["label"])}</span>'
                   f'<span class="sub">{e(s["sub"])}</span></li>' for s in S['stats'])


def xp_cards():
    cards = ''
    for c in S['experience']:
        meta = ' · '.join(x for x in (c['where'], c.get('when')) if x)
        pts = ''.join(f'<li>{e(p)}</li>' for p in c['points'])
        cards += (f'<article class="xp reveal"><p class="tag">{e(c["tag"])}</p><h3>{e(c["title"])}</h3>'
                  f'<p class="meta">{e(meta)}</p><ul>{pts}</ul></article>')
    return cards


def about_page():
    path = 'about/'
    title = f'About Lucas Oskwarek, PTR Certified Tennis Coach | {S["name"]}'
    desc = ('Meet Lucas Oskwarek: PTR Certified tennis instructor, former Pomperaug #1 singles, SWC champion, top 30 USTA CT '
            'and Highfield CC kids camp coach.')
    items = [('Home', ''), ('About Lucas', path)]
    prof = {'@type': 'ProfilePage', '@id': BASE_URL + '/about/#page', 'url': BASE_URL + '/about/',
            'name': title, 'mainEntity': {'@id': PERSON_ID}}
    h1 = '<span class="ln">About</span> <span class="ln hi">Lucas.</span>'
    body = f'''<main id="main">
{page_hero('About Lucas', h1, S['about_intro'], items)}
<section class="stats about-stats" aria-labelledby="cred-title"><div class="wrap">
<h2 id="cred-title" class="sr">Credentials</h2>
<ul class="stat-row">{stat_items()}</ul>
{trust_row()}</div></section>
<section class="light xp-sec" aria-labelledby="xp-title"><div class="wrap">
<div class="sec-head reveal"><p class="kicker">{e(S['why_title'])}</p><h2 id="xp-title">Experience on court</h2><p class="body">{e(S['xp_intro'])}</p></div>
<div class="xp-grid">{xp_cards()}</div>
<p class="more lucs-bag-link">Curious what Lucas plays with on court? <a class="text-link" href="{u(LB_PATH)}">See Luc\u2019s tennis bag {ARROW}</a></p>
</div></section>
<section class="area near"><div class="wrap">
<div class="sec-head"><p class="kicker">Lessons</p><h2>Train with Lucas</h2>
<p class="body">{e(PRICE)} per {e(S['lesson_length'])}, 1-on-1, for kids, teens and adults. {e(AREAS)}.</p></div>
<p class="more"><a class="btn optic" href="{u()}#request">Request a lesson {ARROW}</a> <a class="text-link" href="{u('tennis-lessons/')}">Locations {ARROW}</a> <a class="text-link" href="{u('faq/')}">FAQ {ARROW}</a></p>
</div></section>
</main>
'''
    return head(title, desc, path, ld_extra=[crumbs(items), person_node(), prof]) + body + foot()


def faq_page():
    path = 'faq/'
    title = f'Tennis Lesson FAQ: Price, What to Bring, Kids & Booking | {S["name"]}'
    desc = (f'Tennis lesson questions answered: {PRICE} per 1-hour lesson, what to bring, skill levels, '
            'lessons for kids, where lessons happen, rain and booking.')
    items = [('Home', ''), ('FAQ', path)]
    faq = {'@type': 'FAQPage', '@id': BASE_URL + '/faq/#faq', 'mainEntity': [
        {'@type': 'Question', 'name': f['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': f['a']}} for f in S['faq']]}
    h1 = '<span class="ln">Lesson</span> <span class="ln hi">questions.</span>'
    body = f'''<main id="main">
{page_hero('FAQ', h1, 'Everything you need to know before your first private tennis lesson.', items)}
<section class="light faq-sec"><div class="wrap faq-grid">
<div class="sec-head"><p class="kicker">Still wondering?</p><h2>Ask in your request.</h2>
<p class="body">Anything not covered here can go in the message box on the lesson request form.</p>
<p class="more"><a class="btn optic" href="{u()}#request">Request a lesson {ARROW}</a></p></div>
<div><div class="faq-list">{faq_items(S['faq'])}</div>
{lucs_bag_link()}</div>
</div></section>
{winter_section()}<section class="area near"><div class="wrap">
<div class="sec-head"><p class="kicker">Where I teach</p><h2>Tennis lessons by town</h2></div>
{town_chips()}
</div></section>
</main>
'''
    return head(title, desc, path, ld_extra=[crumbs(items), faq]) + body + foot()


MMP_URL = 'mmp-program/'
MMP_REQ = '?program=mmp#request'   # site.js selects the package on the form for ?program=mmp / ?program=mmp-plus
PLUS_REQ = '?program=mmp-plus#request'


def meaning_section():
    paras = ''.join(f'<p class="body">{e(p)}</p>' for p in S['meaning_text'])
    pills = ''.join(f'<li>{TICK}{e(p)}</li>' for p in S['meaning_pillars'])
    return f"""<section class="meaning" id="meaning" aria-labelledby="meaning-title"><div class="wrap meaning-grid">
<div class="sec-head reveal"><p class="kicker">{e(S['meaning_title'])}</p><h2 id="meaning-title">{e(S['meaning_heading'])}</h2></div>
<div class="meaning-copy reveal">{paras}<ul class="pillars">{pills}</ul></div>
</div></section>
"""


def program_card(cta_href, cta_text, pk=None):
    pk = pk or PROG
    reg = f'${pk["lessons"] * S["price"]}'
    pts = pk.get('points') or [f'{w["when"]}: {w["title"]}' for w in pk['weeks']]
    fine = ' '.join(pk['fine_print'])
    return f"""<div class="price-card mmp-card{' plus' if pk is PLUS else ''} reveal">
<p class="pc-tag">{e(pk['name'])}</p>
<p class="amount"><span class="cur">$</span>{e(pk['price'])}</p>
<p class="per">for {e(pk['lessons'])} private lessons <s class="was">normally {e(reg)}</s></p>
<ul class="pc-list">{''.join(f'<li>{TICK}{e(p)}</li>' for p in pts)}</ul>
<a class="btn optic block" href="{cta_href}">{e(cta_text)} {ARROW}</a>
<p class="mmp-fine">{e(fine)} Single lessons stay {e(PRICE)} per {e(S['lesson_length'])}.</p>
</div>"""


def program_teaser():
    return f"""<section class="mmp-teaser" id="mmp" aria-labelledby="mmp-title"><div class="wrap price-grid">
<div class="sec-head reveal"><p class="kicker">New · {e(PROG['name'])}</p><h2 id="mmp-title">{e(PROG['headline'])}</h2>
<p class="body">{e(PROG['teaser'])}</p>
<p class="body promise"><strong>Our promise:</strong> {e(PROG['promise'])}</p>
<p class="more"><a class="text-link" href="{u(MMP_URL)}">See the MMP Program and MMP+ {ARROW}</a></p></div>
{program_card(u(MMP_REQ), 'Request the MMP Program')}
</div></section>
"""


def program_page():
    path = MMP_URL
    title = f'The MMP Program: 4 Private Tennis Lessons, {MMP_PRICE} | {S["name"]}'
    desc = (f'The MMP Program: 4 private tennis lessons with PTR Certified coach Lucas Oskwarek for {MMP_PRICE}, '
            f'or MMP+, 8 lessons for {PLUS_PRICE}. Baseline, training, retest.')
    items = [('Home', ''), (PROG['name'], path)]
    svc = {'@type': 'Service', '@id': BASE_URL + '/' + path + '#service', 'name': PROG['name'],
           'serviceType': 'Private tennis lesson series', 'description': PROG['intro'],
           'provider': {'@id': BIZ_ID}, 'areaServed': [city(x['name']) for x in TOWNS], 'url': BASE_URL + '/' + path}
    fine_plus = ''.join(f'<li>{e(x)}</li>' for x in PLUS['fine_print'])
    h1 = '<span class="ln">The MMP</span> <span class="ln hi">Program.</span>'
    weeks = ''.join(f'<li class="step reveal"><span class="num">{e(w["when"])}</span><h3>{e(w["title"])}</h3><p>{e(w["text"])}</p></li>'
                    for w in PROG['weeks'])
    fine = ''.join(f'<li>{e(x)}</li>' for x in PROG['fine_print'])
    buttons = (f'<a class="btn optic" href="{u(MMP_REQ)}">Request the MMP Program {ARROW}</a>'
               f'<a class="btn line" href="#packages">{e(MMP_PRICE)} for {e(PROG["lessons"])} · {e(PLUS_PRICE)} for {e(PLUS["lessons"])}</a>')
    body = f"""<main id="main">
{page_hero(PROG['headline'], h1, PROG['intro'], items, buttons)}
<section class="how" aria-labelledby="weeks-title"><div class="wrap">
<div class="sec-head reveal"><p class="kicker">How it works</p><h2 id="weeks-title">4 weeks. 4 lessons.</h2></div>
<ol class="steps weeks">{weeks}</ol>
</div></section>
<section class="light price-sec" id="mmp-price" aria-labelledby="promise-title"><div class="wrap price-grid">
<div class="sec-head reveal"><p class="kicker">Our promise</p><h2 id="promise-title">Measurable, or the next one\u2019s on us.</h2>
<p class="body">{e(PROG['promise'])}</p>
<div class="note fine-print"><h3>Fine print</h3><ul>{fine}</ul></div>
<p class="body">Prefer one lesson at a time? Single 1-on-1 lessons are still {e(PRICE)} per {e(S['lesson_length'])}.</p></div>
<div class="sec-head reveal plus-copy"><p class="kicker">Keep climbing</p><h2>{e(PLUS['name'])}</h2>
<p class="body">{e(PLUS['name'])}: {e(PLUS['intro'])}</p>
<p class="body promise"><strong>Same promise:</strong> {e(PLUS['promise'])}</p>
<div class="note fine-print"><h3>MMP+ fine print</h3><ul>{fine_plus}</ul></div></div>
</div><div class="wrap pkg-grid" id="packages">
{program_card(u(MMP_REQ), 'Request the MMP Program')}
{program_card(u(PLUS_REQ), 'Request MMP+', PLUS)}
</div></section>
{meaning_section()}<section class="area near" aria-labelledby="mmp-towns"><div class="wrap">
<div class="sec-head"><p class="kicker">Where I teach</p><h2 id="mmp-towns">Available in all {len(TOWNS)} towns</h2>
<p class="body">The MMP Program and MMP+ are offered across the whole lesson area: {e(TOWN_LIST)}, CT. Your court is arranged with you when you book.</p></div>
{town_chips()}
<p class="more"><a class="btn optic" href="{u(MMP_REQ)}">Request the MMP Program {ARROW}</a> <a class="text-link" href="{u('about/')}">About Lucas {ARROW}</a> <a class="text-link" href="{u('faq/')}">FAQ {ARROW}</a></p>
</div></section>
</main>
"""
    return head(title, desc, path, ld_extra=[crumbs(items), svc]) + body + foot()


def hs_prep_page():
    h = S['hs_prep']
    path = 'high-school-prep/'
    items = [('Home', ''), ('High school tryout prep', path)]
    svc = {'@type': 'Service', '@id': BASE_URL + '/' + path + '#service', 'name': 'High school & junior tennis tryout prep',
           'serviceType': 'Private tennis lessons', 'provider': {'@id': BIZ_ID},
           'areaServed': [city(n) for n in h['towns']], 'offers': offer(), 'url': BASE_URL + '/' + path}
    h1 = ' '.join(f'<span class="ln{" hi" if i == len(h["h1"]) - 1 else ""}">{e(x)}</span>' for i, x in enumerate(h['h1']))
    who = ''.join(f'<p>{e(p)}</p>' for p in h['who'])
    schools = ', '.join(h['towns'][:-1]) + ' and ' + h['towns'][-1]
    focus = ''.join(f'<li class="step reveal"><span class="num">0{i + 1}</span><h3>{e(f["title"])}</h3><p>{e(f["text"])}</p></li>'
                    for i, f in enumerate(h['focus']))
    block = ''.join(f'<article class="xp reveal"><p class="tag">{e(x["tag"])}</p><h3>{e(x["title"])}</h3>'
                    f'<ul>{"".join("<li>" + e(p) + "</li>" for p in x["points"])}</ul></article>' for x in h['block'])
    tn = {x['name']: x for x in TOWNS}
    chips = ''.join(f'<li><a href="{town_url(tn[n])}">{e(n)}<span class="sr">, CT tennis lessons</span></a></li>' for n in h['towns'])
    card = f'''<aside class="price-card mini" aria-label="Lesson prices">
<p class="pc-tag">Tryout prep</p>
<p class="amount"><span class="cur">$</span>{e(S['price'])}</p>
<p class="per">per {e(S['lesson_length'])}</p>
<ul class="pc-list"><li>{TICK}1-on-1 private lessons</li><li>{TICK}{e(PROG['name'])}: {e(MMP_PRICE)}</li><li>{TICK}{e(PLUS['name'])}: {e(PLUS_PRICE)}</li></ul>
<a class="btn optic block" href="{u()}#request">Request a lesson {ARROW}</a>
</aside>'''
    body = f'''<main id="main">
{page_hero(h['eyebrow'], h1, h['lede'], items)}
<section class="light town-sec"><div class="wrap town-grid">
<div class="prose reveal"><h2 class="h2s">{e(h['who_title'])}</h2>{who}
<div class="note"><h3>Packages</h3><p>Single lessons are {e(PRICE)} per {e(S['lesson_length'])}. Want a plan before tryouts? {e(PROG['name'])} is {e(PROG['lessons'])} lessons for {e(MMP_PRICE)}, and {e(PLUS['name'])} is {e(PLUS['lessons'])} lessons for {e(PLUS_PRICE)}. <a href="{u(MMP_URL)}">See what\u2019s included</a>.</p></div></div>
{card}
</div></section>
<section class="how" aria-labelledby="focus-title"><div class="wrap">
<div class="sec-head reveal"><p class="kicker">Focus</p><h2 id="focus-title">{e(h['focus_title'])}</h2></div>
<ol class="steps">{focus}</ol>
</div></section>
<section class="light xp-sec" aria-labelledby="block-title"><div class="wrap">
<div class="sec-head reveal"><p class="kicker">The plan</p><h2 id="block-title">{e(h['block_title'])}</h2></div>
<div class="xp-grid">{block}</div>
</div></section>
<section class="area near"><div class="wrap">
<div class="sec-head"><p class="kicker">Where I teach</p><h2>Lessons near your school</h2>
<p class="body">Lessons are 1-on-1 at a local court arranged with you when you book, including {e(schools)}. {e(h['winter_note'])} <a class="text-link" href="{u('faq/')}#winter">Year-round lessons</a></p></div>
<ul class="towns links">{chips}</ul>
<p class="more"><a class="btn optic" href="{u()}#request">Request a lesson {ARROW}</a> <a class="text-link" href="{u('ct-tennis-courts/')}">Public tennis courts guide {ARROW}</a> <a class="text-link" href="{u('about/')}">About Lucas {ARROW}</a></p>
</div></section>
</main>
'''
    return head(h['title'], h['description'], path, ld_extra=[crumbs(items), svc]) + body + foot()


def court_card(c):
    facts = ''.join(f'<li>{e(x)}</li>' for x in c['facts'])
    src = ', '.join(f'<a href="{e(s["url"])}" target="_blank" rel="noopener">{e(s["label"])}</a>' for s in c['sources'])
    return (f'<article class="cg-card reveal"><h3>{e(c["name"])}</h3><p class="cg-addr">{e(c["address"])}</p>'
            f'<ul>{facts}</ul><p class="cg-src">Source: {src}</p></article>')


def courts_page():
    path = 'ct-tennis-courts/'
    title = f'Public Tennis Courts in Southbury, Newtown & Watertown | {S["name"]}'
    desc = ('Public tennis courts in Southbury, Woodbury, Newtown and Watertown, CT, plus what Middlebury publishes: '
            'addresses, details and official sources.')
    items = [('Home', ''), ('Public tennis courts', path)]
    when = datetime.date.fromisoformat(GUIDE['checked'])
    checked = f'{when.strftime("%B")} {when.day}, {when.year}'
    tn = {x['name']: x for x in TOWNS}
    chips = ''.join(f'<li><a href="#{t["anchor"]}">{e(t["name"])}</a></li>' for t in GUIDE['towns'])
    intro = ''.join(f'<p>{e(p)}</p>' for p in GUIDE['intro'])
    secs = ''
    places = []
    for t in GUIDE['towns']:
        cards = ''.join(court_card(c) for c in t['courts'])
        for c in t['courts']:
            places.append({'@type': 'Place', 'name': c['name'], 'address': {'@type': 'PostalAddress', 'streetAddress': c['address'].split(',')[0],
                           'addressLocality': t['name'], 'addressRegion': 'CT', 'addressCountry': 'US'}})
        note = ''
        if t.get('note'):
            srcs = ''.join(f' <a href="{e(s["url"])}" target="_blank" rel="noopener">{e(s["label"])}</a>' for s in t.get('sources', []))
            note = f'<div class="note{" warn" if t.get("warn") else ""}"><p>{e(t["note"])}{(" Source:" + srcs) if srcs else ""}</p></div>'
        grid = f'<div class="cg-courts">{cards}</div>' if cards else ''
        secs += (f'<div class="cg-town" id="{t["anchor"]}"><h2 class="h2s">{e(t["name"])}, CT</h2><p class="cg-sum">{e(t["summary"])}</p>'
                 f'{grid}{note}'
                 f'<p class="more"><a class="text-link" href="{town_url(tn[t["name"]])}">Tennis lessons in {e(t["name"])} {ARROW}</a></p></div>')
    lst = {'@type': 'ItemList', 'name': 'Public tennis courts in Southbury, Woodbury, Newtown and Watertown, CT',
           'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'item': p} for i, p in enumerate(places)]}
    h1 = '<span class="ln">Public tennis</span> <span class="ln hi">courts.</span>'
    lede = ('A local guide to public tennis courts in Southbury, Middlebury, Woodbury, Newtown and Watertown, CT, '
            f'using only what each town publishes. Details checked on {checked}.')
    body = f'''<main id="main">
{page_hero('CT public courts guide', h1, lede, items)}
<section class="light town-sec"><div class="wrap">
<div class="prose reveal">{intro}</div>
<ul class="towns links cg-jump" aria-label="Jump to a town">{chips}</ul>
<div class="cg-list">{secs}</div>
<p class="cg-checked">Details checked against official town pages on {checked}. Court rules and availability can change, so confirm with the town before you go.</p>
</div></section>
<section class="area near"><div class="wrap">
<div class="sec-head"><p class="kicker">Lessons</p><h2>Book a lesson near these courts</h2>
<p class="body">Lessons are {e(PRICE)} per {e(S['lesson_length'])}, 1-on-1, in Southbury, Middlebury, Woodbury, Newtown, Watertown and the rest of the lesson area. Your court is arranged with you when you book, because some town courts don\u2019t allow private lessons.</p></div>
<p class="more"><a class="btn optic" href="{u()}#request">Request a lesson {ARROW}</a> <a class="text-link" href="{u('tennis-lessons/')}">All locations {ARROW}</a> <a class="text-link" href="{u('high-school-prep/')}">High school tryout prep {ARROW}</a></p>
</div></section>
</main>
'''
    return head(title, desc, path, ld_extra=[crumbs(items), lst]) + body + foot()


def referral_callout():
    r = S['referral']
    return (f'<aside class="referral" aria-labelledby="ref-title"><p class="ref-tag">{e(r["tag"])}</p>'
            f'<h2 id="ref-title">{e(r["title"])}</h2><p>{e(r["text"])}</p>'
            f'<p class="ref-fine">{e(r["fine"])} Send them to <a href="{u()}#request">morematchpoints.com</a>.</p></aside>')


SITEMAP_DEFAULT_LASTMOD = '2026-10-24'
LASTMOD = {'': '2026-12-12', 'about/': '2026-12-15', 'faq/': '2026-12-12', 'tennis-lessons/': '2026-12-12',
           'high-school-prep/': '2026-12-12', 'ct-tennis-courts/': '2026-12-12', 'charleston/': '2026-12-21', 'lucs-tennis-bag/': '2026-12-15'}


def sitemap_paths():
    return [''] + ['tennis-lessons/'] + [f'tennis-lessons/{x["slug"]}/' for x in TOWNS] + ['mmp-program/', 'about/', 'faq/', 'high-school-prep/', 'ct-tennis-courts/', 'charleston/'] + ([] if lucs_bag_noindex() else [LB_PATH])


def lastmod_for(path):
    """Existing pages stay on 2026-10-24. New town pages may set lastmod in towns.json."""
    if path in LASTMOD:
        return LASTMOD[path]
    if path.startswith('tennis-lessons/') and path != 'tennis-lessons/':
        slug = path.split('/')[1]
        for x in TOWNS:
            if x['slug'] == slug:
                return x.get('lastmod') or SITEMAP_DEFAULT_LASTMOD
    return SITEMAP_DEFAULT_LASTMOD


def sitemap():
    urls = ''.join(
        f'<url><loc>{BASE_URL}/{p}</loc><lastmod>{lastmod_for(p)}</lastmod></url>\n' for p in sitemap_paths()
    )
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + urls + '</urlset>\n')


CLIENTS_JS = r"""(function(){
var KEY='mmp_clients_unlocked',CODE='mmp',started=false;
var gate=document.getElementById('clients-gate'),book=document.getElementById('clients-book');
var form=document.getElementById('clients-form'),inp=document.getElementById('clients-pass'),err=document.getElementById('clients-err');
function startCal(){
  if(started)return;started=true;
  (function(C,A,L){var p=function(a,ar){a.q.push(ar)};var d=C.document;C.Cal=C.Cal||function(){var cal=C.Cal;var ar=arguments;if(!cal.loaded){cal.ns={};cal.q=cal.q||[];d.head.appendChild(d.createElement("script")).src=A;cal.loaded=true}if(ar[0]===L){var api=function(){p(api,arguments)};var namespace=ar[1];api.q=api.q||[];if(typeof namespace==="string"){cal.ns[namespace]=cal.ns[namespace]||api;p(api,namespace)}p(cal,ar);return}p(cal,ar)}})(window,"https://app.cal.com/embed/embed.js","init");
  Cal("init","private-lesson",{origin:"https://app.cal.com"});
  Cal.ns["private-lesson"]("inline",{elementOrSelector:"#cal-inline",config:{layout:"month_view"},calLink:"morematchpoints/private-lesson"});
  Cal.ns["private-lesson"]("ui",{hideEventTypeDetails:false,layout:"month_view"});
}
function unlock(focus){
  gate.hidden=true;book.hidden=false;startCal();
  if(focus){var h=document.getElementById('clients-title');if(h)h.focus();}
}
var saved=false;try{saved=localStorage.getItem(KEY)==='1'}catch(_){}
if(saved)unlock(false);
form.addEventListener('submit',function(ev){
  ev.preventDefault();
  var v=(inp.value||'').trim().toLowerCase();
  if(v===CODE){
    try{localStorage.setItem(KEY,'1')}catch(_){}
    err.hidden=true;inp.removeAttribute('aria-invalid');
    unlock(true);
  }else{
    err.hidden=false;inp.setAttribute('aria-invalid','true');inp.focus();inp.select();
  }
});
inp.addEventListener('input',function(){if(!err.hidden){err.hidden=true;inp.removeAttribute('aria-invalid');}});
})();"""


def clients_page():
    """Private, unlisted client booking page at /clients/: passcode gate (client-side only) + Cal.com inline embed.
    noindex,nofollow, not in the sitemap, not linked from the nav or footer."""
    path = 'clients/'
    cal = 'https://cal.com/morematchpoints/private-lesson'
    intro = (f'60-minute Private Tennis Lessons ({PRICE} single; {PROG["lessons"]}-lesson {MMP_PRICE} and '
             f'{PLUS["lessons"]}-lesson {PLUS_PRICE} packages available).')
    body = f"""<main id="main"><section class="hero simple clients"><div class="wrap">
<p class="eyebrow"><span class="dotb" aria-hidden="true"></span>Client booking</p>
<h1 id="clients-title" tabindex="-1"><span class="ln">Book your</span> <span class="ln hi">next lesson.</span></h1>
<div class="clients-gate" id="clients-gate">
<p class="lede">This page is for More Match Points clients. Enter your client passcode to see the booking calendar.</p>
<form class="form clients-form" id="clients-form" novalidate>
<div class="field"><label for="clients-pass">Client passcode</label>
<input id="clients-pass" name="passcode" type="password" autocomplete="current-password" autocapitalize="none" autocorrect="off" spellcheck="false" required aria-describedby="clients-err"></div>
<p class="form-err" id="clients-err" role="alert" hidden>That passcode isn\u2019t right. Please check it and try again.</p>
<button class="btn optic block" type="submit">Unlock booking {ARROW}</button>
</form>
<p class="clients-new">For current clients — new to More Match Points? <a href="{u()}#request">Contact Luc to schedule your first lesson.</a></p>
<noscript><p class="clients-noscript">Please turn on JavaScript to enter the client passcode.</p></noscript>
</div>
<div class="clients-book" id="clients-book" hidden>
<p class="lede">{e(intro)}</p>
{referral_callout()}
<div class="cal-inline" id="cal-inline" aria-label="Booking calendar"></div>
<p class="clients-fallback">Having trouble with the calendar? <a href="{cal}" target="_blank" rel="noopener">Open directly on Cal.com</a></p>
</div>
</div></section></main>
"""
    page = head(f'Client booking | {S["name"]}', 'Private booking page for More Match Points clients.', path,
                noindex=True, robots_content='noindex, nofollow') + body + foot(sticky=False)
    return page.replace('</body>', f'<script>{CLIENTS_JS}</script>\n</body>')


CH = S['charleston']
CH_PRICE = f'${CH["price"]}'
CH_REG = f'${CH["regular_price"]}'
CH_CAL = 'https://cal.com/' + CH['cal_link']


def sc_city(name):
    return {'@type': 'City', 'name': f'{name}, SC', 'containedInPlace': {'@type': 'State', 'name': 'South Carolina'}}


CHARLESTON_CAL_JS = r"""(function(){
var started=false;
function startCal(){
  if(started)return;started=true;
  (function(C,A,L){var p=function(a,ar){a.q.push(ar)};var d=C.document;C.Cal=C.Cal||function(){var cal=C.Cal;var ar=arguments;if(!cal.loaded){cal.ns={};cal.q=cal.q||[];d.head.appendChild(d.createElement("script")).src=A;cal.loaded=true}if(ar[0]===L){var api=function(){p(api,arguments)};var namespace=ar[1];api.q=api.q||[];if(typeof namespace==="string"){cal.ns[namespace]=cal.ns[namespace]||api;p(api,namespace)}p(cal,ar);return}p(cal,ar)}})(window,"https://app.cal.com/embed/embed.js","init");
  Cal("init","charleston",{origin:"https://app.cal.com"});
  Cal.ns["charleston"]("inline",{elementOrSelector:"#cal-inline",config:{layout:"month_view"},calLink:"%(link)s"});
  Cal.ns["charleston"]("ui",{hideEventTypeDetails:false,layout:"month_view"});
}
startCal();
})();""" % {'link': CH['cal_link']}

CHARLESTON_FORM_JS = r"""(function(){
/* SC trip waitlist form: same Formspree JSON submit as the lesson request form, with an inline thank-you instead of /thanks/. */
var wf=document.getElementById('sc-waitlist-form');
if(!wf||!window.fetch||!window.FormData)return;
var we=document.getElementById('wl-err'),ok=document.getElementById('wl-ok'),wb=wf.querySelector('button[type=submit]');
wf.addEventListener('submit',function(ev){ev.preventDefault();if(we)we.hidden=true;if(wb){wb.disabled=true;wb.setAttribute('aria-busy','true');}
fetch(wf.action,{method:'POST',body:new FormData(wf),headers:{'Accept':'application/json'}}).then(function(r){
if(!r.ok)throw new Error(r.status);
wf.hidden=true;if(ok){ok.hidden=false;ok.focus();}
try{var g=window.goatcounter;if(g&&g.count)g.count({path:'sc-waitlist',title:'SC trip waitlist signup',event:true});}catch(_){}}).catch(function(){
if(wb){wb.disabled=false;wb.removeAttribute('aria-busy');}if(we){we.hidden=false;we.focus();}});});
})();"""


def charleston_waitlist_form():
    if not S.get('form_endpoint'):
        return ''
    return f'''<form class="form" id="sc-waitlist-form" action="{e(S['form_endpoint'])}" method="POST" aria-labelledby="wl-form-title">
<h3 id="wl-form-title">Notify me before the next SC trip</h3>
<input type="hidden" name="_subject" value="{e(CH['form_subject'])}">
<input type="hidden" name="form_type" value="SC trip waitlist">
<div class="honey" aria-hidden="true"><label for="wl-gotcha">Leave this empty</label><input id="wl-gotcha" type="text" name="_gotcha" tabindex="-1" autocomplete="off"></div>
<div class="grid2">
<div class="field"><label for="wl-name">Name</label><input id="wl-name" name="name" type="text" autocomplete="name" required></div>
<div class="field"><label for="wl-email">Email</label><input id="wl-email" name="email" type="email" autocomplete="email" required aria-describedby="wl-email-hint"><span id="wl-email-hint" class="hint">Only used to tell you about Lucas\u2019s next SC trip.</span></div>
</div>
<div class="field"><label for="wl-area">Neighborhood / Area</label><input id="wl-area" name="neighborhood_area" type="text" placeholder="e.g. Mount Pleasant, Daniel Island, downtown Charleston"></div>
<div class="field"><label for="wl-note">Note <span class="hint">Optional: who\u2019s playing, skill level, or anything else</span></label><textarea id="wl-note" name="note" rows="4"></textarea></div>
<p class="form-err" id="wl-err" role="alert" tabindex="-1" hidden>Sorry, that didn\u2019t go through. Please check your connection and try again in a moment.</p>
<button class="btn optic block" type="submit">Notify me {ARROW}</button>
</form>
<div class="wl-ok" id="wl-ok" role="status" tabindex="-1" hidden><p class="wl-ok-t">You\u2019re on the list!</p><p>Thanks. Lucas will reach out before his next Mount Pleasant &amp; Charleston trip.</p></div>'''


def charleston_page():
    """Visiting private lessons in Mount Pleasant / Charleston, SC. Indexable, in the sitemap, footer link only."""
    path = 'charleston/'
    items = [('Home', ''), ('Mount Pleasant & Charleston, SC', path)]
    sc_offer = {'@type': 'Offer', 'name': '60-minute 4.0\u20134.5 hitting & drill session, Mount Pleasant & Charleston, SC',
                'description': f'Special holiday rate {CH_PRICE}/hr (regularly {CH_REG}/hr), Dec 27\u201331, 2026.',
                'price': str(CH['price']), 'priceCurrency': 'USD', 'url': BASE_URL + '/' + path + '#book',
                'priceSpecification': {'@type': 'UnitPriceSpecification', 'price': str(CH['price']), 'priceCurrency': 'USD',
                                       'unitCode': 'HUR', 'unitText': 'hour',
                                       'referenceQuantity': {'@type': 'QuantitativeValue', 'value': 1, 'unitCode': 'HUR'}}}
    svc = {'@type': 'Service', '@id': BASE_URL + '/' + path + '#service',
           'name': 'Tennis hitting & drill sessions in Mount Pleasant & Charleston, SC', 'serviceType': 'Tennis hitting and drill sessions',
           'provider': {'@id': BIZ_ID},
           'areaServed': [sc_city('Mount Pleasant'), sc_city('Daniel Island'), sc_city('Charleston')],
           'offers': sc_offer, 'url': BASE_URL + '/' + path}
    h1 = '<span class="ln">Private tennis lessons in</span> <span class="ln hi">Mount Pleasant &amp; Charleston, SC</span>'
    lede = (f'PTR-Certified Coach {S["coach"]} (USTA Safe Play Approved) is visiting from Connecticut for limited '
            f'holiday-break 4.0\u20134.5 hitting & drill sessions, Dec 27\u201331, 2026. Special holiday rate: {CH_PRICE}/hr (regularly {CH_REG}/hr).')
    buttons = (f'<a class="btn optic" href="#book">Book a session {ARROW}</a>'
               f'<a class="btn line" href="#waitlist">Notify me about the next trip</a>')
    details = ''.join(f'<li>{TICK}<span>{x}</span></li>' for x in [
        f'<strong>Special holiday rate: {e(CH_PRICE)}/hr</strong> (regularly {e(CH_REG)}/hr): 60-minute 4.0\u20134.5 hitting &amp; drill sessions',
        '<strong>Session focus:</strong> live-ball pace, consistency drills, point construction and match-intensity reps',
        'Happy to travel to your neighborhood or HOA court in Mount Pleasant, Daniel Island and Charleston',
        'Private lessons in Mount Pleasant, Daniel Island and Charleston, plus <strong>2\u20134 player small-group hitting sessions</strong> on request'])
    card = f'''<aside class="price-card mini" aria-label="Visiting lesson price">
<p class="pc-tag">Special holiday rate</p>
<p class="amount"><span class="cur">$</span>{e(CH['price'])}</p>
<p class="per">per 60-minute session</p>
<p class="per">Regularly {e(CH_REG)}/hr</p>
<ul class="pc-list"><li>{TICK}4.0\u20134.5 hitting &amp; drill sessions</li><li>{TICK}Holiday break: Dec 27\u201331, 2026</li><li>{TICK}Small-group hitting sessions on request</li></ul>
<a class="btn optic block" href="#book">Book a session {ARROW}</a>
</aside>'''
    body = f'''<main id="main">
{page_hero('Visiting from Connecticut · Holiday break 2026', h1, lede, items, buttons)}
<section class="light town-sec" id="details" aria-labelledby="details-title"><div class="wrap town-grid">
<div class="prose reveal"><h2 class="h2s" id="details-title">Holiday-break hitting &amp; drills in the Lowcountry.</h2>
<p>{e(S['coach'])}, a PTR-Certified tennis coach based in Connecticut, is in the Mount Pleasant and Charleston area from Dec 26, 2026 to Jan 1, 2027, with session slots open Dec 27\u201331, 2026. This holiday break, Lucas is running 60-minute <strong>4.0\u20134.5 hitting &amp; drill sessions</strong>: live-ball pace, consistency drills, point construction and match-intensity reps. Private lessons in Mount Pleasant, Daniel Island and Charleston are still available. <strong>Special holiday rate: {e(CH_PRICE)}/hr</strong> (regularly {e(CH_REG)}/hr).</p>
<ul class="sc-details">{details}</ul>
<div class="sc-trust">{usta_badge()}</div>
<div class="note"><h3>Trip dates</h3><ul><li>In town: Dec 26, 2026 \u2013 Jan 1, 2027</li><li>Booking slots open: Dec 27\u201331, 2026</li></ul><p>Pick a time on the booking calendar below. Missed this window? Join the waitlist to hear first about the next SC trip.</p></div></div>
{card}
</div></section>
<section class="book sc-book" id="book" aria-labelledby="sc-book-title"><div class="wrap">
<div class="sec-head"><p class="kicker">Book</p><h2 id="sc-book-title">Book your SC session.</h2>
<p class="body">Choose an open time between Dec 27 and Dec 31, 2026. Special holiday rate: {e(CH_PRICE)}/hr (regularly {e(CH_REG)}/hr) for 60-minute 4.0\u20134.5 hitting &amp; drill sessions. Mention your neighborhood or HOA court, whether you want a private lesson, or ask about a 2\u20134 player small-group hitting session, in the booking notes.</p></div>
<div class="cal-inline" id="cal-inline" aria-label="Charleston booking calendar"></div>
<p class="clients-fallback">Prefer a full page, or having trouble with the calendar? <a href="{CH_CAL}" target="_blank" rel="noopener">Open the Charleston booking page on Cal.com</a></p>
<p class="more"><a class="btn optic" href="{CH_CAL}" target="_blank" rel="noopener">Book on Cal.com {ARROW}<span class="sr"> (opens in a new tab)</span></a></p>
<noscript><p class="clients-noscript">The booking calendar needs JavaScript. <a href="{CH_CAL}">Book directly on Cal.com</a>.</p></noscript>
</div></section>
<section class="book sc-wait" id="waitlist" aria-labelledby="wl-title"><div class="wrap book-grid">
<div class="sec-head"><p class="kicker">Next SC trip</p><h2 id="wl-title">Notify me before the next SC trip.</h2>
<p class="body">Missed the Dec 27\u201331 window, or planning ahead? Leave your details and you\u2019ll get first dibs on Lucas\u2019s next Mount Pleasant &amp; Charleston visit.</p></div>
<div>{charleston_waitlist_form()}</div>
</div></section>
<section class="area near"><div class="wrap">
<div class="sec-head"><p class="kicker">More Match Points</p><h2>Based in Connecticut</h2>
<p class="body">Outside the SC trip dates, Lucas teaches private lessons across Connecticut. {e(AREAS)}.</p></div>
<p class="more"><a class="btn optic" href="{u()}#request">Connecticut lessons {ARROW}</a> <a class="text-link" href="{u('about/')}">About Lucas {ARROW}</a> <a class="text-link" href="{u('high-school-prep/')}">High school tryout prep {ARROW}</a></p>
</div></section>
</main>
'''
    page = head(CH['title'], CH['description'], path, ld_extra=[crumbs(items), svc]) + body + foot(
        sticky_href='#book', sticky_label='Book a session')
    page = page.replace('<link rel="canonical"', '<meta name="robots" content="index, follow">\n<link rel="canonical"', 1)
    return page.replace('</body>', f'<script>{CHARLESTON_CAL_JS}</script>\n<script>{CHARLESTON_FORM_JS}</script>\n</body>')


def simple(title, desc, path, h, text, buttons):
    body = f'''<main id="main"><section class="hero simple"><div class="wrap">
<p class="eyebrow"><span class="dotb" aria-hidden="true"></span>{e(S['name'])}</p>
<h1><span class="ln hi">{e(h)}</span></h1>
<p class="lede">{e(text)}</p>
<div class="ctas">{buttons}</div>
</div></section></main>
'''
    return head(title, desc, path, noindex=True) + body + foot(sticky=False)


LB_PATH = 'lucs-tennis-bag/'
TW_SEARCH = 'https://www.tennis-warehouse.com/search-tennis.html?searchtext='


def lucs_bag_noindex():
    '''One switch for /lucs-tennis-bag/: site.json lucs_bag.noindex (default true).
    true  -> <meta name="robots" content="noindex, nofollow"> and the page stays out of sitemap.xml.
    false -> index, follow, and the page is added to sitemap.xml.'''
    return bool(S.get('lucs_bag', {}).get('noindex', True))


def tw_url(item):
    '''Tennis Warehouse link: direct product page if item.tw_url is set, else the TW site search
    (form on tennis-warehouse.com: GET /search-tennis.html?searchtext=...). Appends the affiliate ID when configured.'''
    from urllib.parse import quote, quote_plus
    url = item.get('tw_url') or (TW_SEARCH + quote_plus(item['tw_search']))
    aff = str(S.get('tw_affiliate_id') or '').strip()
    if aff:
        url += ('&' if '?' in url else '?') + 'aff=' + quote(aff, safe='')
    return url


def lucs_bag_link(cls='more'):
    lb = S['lucs_bag']
    return (f'<p class="{cls} lucs-bag-link">Curious about the gear a tennis coach uses? '
            f'<a class="text-link" href="{u(LB_PATH)}">{e(lb["link_text"])} {ARROW}</a></p>')


def webp_size(path):
    """(width, height) of a WebP file, read from its header (no Pillow needed at build time)."""
    import struct
    b = open(path, 'rb').read(40)
    if b[:4] != b'RIFF' or b[8:12] != b'WEBP':
        raise ValueError(f'{path}: not a WebP file')
    chunk = b[12:16]
    if chunk == b'VP8X':
        w = int.from_bytes(b[24:27], 'little') + 1
        h = int.from_bytes(b[27:30], 'little') + 1
    elif chunk == b'VP8 ':
        w, h = struct.unpack('<HH', b[26:30])
        w &= 0x3FFF; h &= 0x3FFF
    elif chunk == b'VP8L':
        bits = int.from_bytes(b[21:25], 'little')
        w = (bits & 0x3FFF) + 1
        h = ((bits >> 14) & 0x3FFF) + 1
    else:
        raise ValueError(f'{path}: unknown WebP chunk {chunk!r}')
    return w, h


def lb_image(it, href):
    """Product image for a Luc's Bag item, linked to its Tennis Warehouse page.
    Items without an `image` (e.g. hidden placeholders) keep the styled placeholder."""
    if not it.get('image'):
        return f'<div class="lb-img" role="img" aria-label="{e(it['name'])}">{mark('lb-mark')}<span>Product image coming soon</span></div>'
    w, h = webp_size(os.path.join(ROOT, it['image']))
    alt = it.get('image_alt') or it['name']
    return (f'<a class="lb-img lb-img-photo" href="{e(href)}" rel="sponsored nofollow" target="_blank">'
            f'<img src="{u(it['image'])}" alt="{e(alt)}" width="{w}" height="{h}" loading="lazy" decoding="async"></a>')


def lucs_bag_page():
    """Luc's Bag gear page at /lucs-tennis-bag/. Tennis Warehouse links only (rel sponsored nofollow).
    noindex,nofollow and out of the sitemap while lucs_bag.noindex is true; never in the nav."""
    lb = S['lucs_bag']
    path = LB_PATH
    items = [('Home', ''), ("Luc's Bag", path)]
    cards, li = [], []
    items_shown = [it for it in lb['items'] if not it.get('hidden')]  # hidden: true keeps an unconfirmed item in site.json but off the page
    faqs_shown = [f for f in lb['faq'] if not f.get('hidden')]
    for i, it in enumerate(items_shown):
        href = tw_url(it)
        why = it.get('why') or ''
        cards.append(f'''<article class="lb-card reveal" id="{e(it['id'])}" aria-labelledby="{e(it['id'])}-title">
{lb_image(it, href)}
<div class="lb-copy"><p class="lb-num">{i + 1:0>2}</p><h2 id="{e(it['id'])}-title">{e(it['heading'])}</h2>
<p class="lb-why"><strong>Why Luc uses it:</strong> {e(why)}</p>
<p class="lb-shop"><a class="btn optic" href="{e(href)}" rel="sponsored nofollow" target="_blank">{e(lb['shop_label'])} {ARROW}<span class="sr"> for {e(it['name'])} (opens in a new tab)</span></a></p></div>
</article>''')
        prod = {'@type': 'Product', 'name': it['name'], 'url': href}
        if it.get('image'):
            prod['image'] = BASE_URL + '/' + it['image'].lstrip('/')
        if it.get('brand'):
            prod['brand'] = {'@type': 'Brand', 'name': it['brand']}
        li.append({'@type': 'ListItem', 'position': i + 1, 'item': prod})
    item_list = {'@type': 'ItemList', '@id': BASE_URL + '/' + path + '#bag', 'name': "Luc Oskwarek's tennis bag",
                 'numberOfItems': len(li), 'itemListElement': li}
    faq = {'@type': 'FAQPage', '@id': BASE_URL + '/' + path + '#faq', 'mainEntity': [
        {'@type': 'Question', 'name': f['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': f['a']}} for f in faqs_shown]}
    h1 = '<span class="ln">Luc Oskwarek\u2019s tennis bag:</span> <span class="ln hi">what a tennis coach uses</span>'
    buttons = f'<a class="btn optic" href="#bag">See the gear {ARROW}</a><a class="btn line" href="#bag-faq">Gear questions</a>'
    hidden = lucs_bag_noindex()
    body = f'''<main id="main">
{page_hero(lb['eyebrow'], h1, lb['lede'], items, buttons)}
<section class="lb-disc" aria-label="Affiliate disclosure"><div class="wrap">
<p class="lb-disclosure"><strong>Disclosure:</strong> {e(lb['disclosure'])}</p>
{('<p class="lb-credit">' + e(lb['image_credit']) + '</p>') if lb.get('image_credit') else ''}
</div></section>
<section class="light lb-sec" id="bag" aria-labelledby="bag-title"><div class="wrap">
<div class="sec-head reveal"><p class="kicker">In the bag</p><h2 id="bag-title">What\u2019s in Luc\u2019s bag.</h2>
<p class="body">One section per item, each with a link to its Tennis Warehouse page.</p></div>
<div class="lb-grid">{"".join(cards)}</div>
</div></section>
<section class="light faq-sec lb-faq" id="bag-faq" aria-labelledby="bag-faq-title"><div class="wrap faq-grid">
<div class="sec-head reveal"><p class="kicker">Gear FAQ</p><h2 id="bag-faq-title">Luc\u2019s gear questions.</h2>
<p class="body">Quick answers about the gear Luc uses. Model details will be updated once confirmed.</p>
<p class="more"><a class="text-link" href="{u('faq/')}">Lesson FAQ {ARROW}</a></p></div>
<div class="faq-list reveal">{faq_items(faqs_shown)}</div>
</div></section>
<section class="area near"><div class="wrap">
<div class="sec-head"><p class="kicker">More Match Points</p><h2>Train with Luc</h2>
<p class="body">Private 1-on-1 tennis lessons, {e(PRICE)} per {e(S['lesson_length'])}. {e(AREAS)}.</p></div>
<p class="more"><a class="btn optic" href="{u()}#request">Request a lesson {ARROW}</a> <a class="text-link" href="{u('about/')}">About Lucas {ARROW}</a></p>
</div></section>
</main>
'''
    page = head(lb['title'], lb['description'], path, ld_extra=[crumbs(items), item_list, faq]) + body + foot()
    robots = 'noindex, nofollow' if hidden else 'index, follow'
    return page.replace('<link rel="canonical"', f'<meta name="robots" content="{robots}">\n<link rel="canonical"', 1)


def outputs():
    out = {
        'index.html': index(),
        'thanks/index.html': simple(f'Thanks for your lesson request | {S["name"]}', 'Your lesson request was sent.', 'thanks/',
                                    'Thanks!', 'Your lesson request was sent. Lucas will get back to you soon to set up a time.',
                                    f'<a class="btn optic" href="{u()}">Back to the home page {ARROW}</a>'),
        'clients/index.html': clients_page(),
        '404.html': simple(f'Page not found | {S["name"]}', S['description'], '404.html', 'Out of bounds.',
                           'That page doesn’t exist. Lessons, pricing and the request form are on the home page.',
                           f'<a class="btn optic" href="{u()}">Go to the home page {ARROW}</a><a class="btn line" href="{u()}#request">Request a lesson</a>'),
        'robots.txt': f'User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}/sitemap.xml\n',
        'sitemap.xml': sitemap(),
        'tennis-lessons/index.html': towns_index(),
        'faq/index.html': faq_page(),
        'about/index.html': about_page(),
        'mmp-program/index.html': program_page(),
        'high-school-prep/index.html': hs_prep_page(),
        'ct-tennis-courts/index.html': courts_page(),
        'charleston/index.html': charleston_page(),
        'lucs-tennis-bag/index.html': lucs_bag_page(),
        'site.webmanifest': json.dumps({'name': S['name'], 'short_name': S['short_name'], 'start_url': u(), 'scope': u(),
                                        'display': 'browser', 'background_color': art.NAVY, 'theme_color': art.NAVY,
                                        'icons': [{'src': u('icon-192.png'), 'sizes': '192x192', 'type': 'image/png'},
                                                  {'src': u('icon-512.png'), 'sizes': '512x512', 'type': 'image/png'}]}, indent=1) + '\n',
        '.nojekyll': '',
    }
    for x in TOWNS:
        out[f'tennis-lessons/{x["slug"]}/index.html'] = town_page(x)
    if HOST and not HOST.endswith('github.io'):
        out['CNAME'] = HOST + '\n'
    return out


def main():
    check = '--check' in sys.argv
    stale = []
    for path, text in outputs().items():
        full = os.path.join(ROOT, path)
        old = open(full, encoding='utf-8').read() if os.path.exists(full) else None
        if old == text:
            continue
        if check:
            stale.append(path)
        else:
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, 'w', encoding='utf-8') as f:
                f.write(text)
            print('wrote', path)
    if check:
        if stale:
            sys.exit('out of date (run python3 build.py): ' + ', '.join(stale))
        print('build is up to date')


if __name__ == '__main__':
    main()
