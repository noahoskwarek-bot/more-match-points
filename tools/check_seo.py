#!/usr/bin/env python3
"""Sanity checks for the built site: JSON-LD parses, required nodes exist, no reviews/ratings/phone/email in schema,
unique titles + descriptions, canonical = sitemap URL, one H1 per page, alt text on images, unique town copy word counts (150-500)."""
import glob, json, os, re, sys, html
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(os.path.join(ROOT, 'site.json')))
_TJ = json.load(open(os.path.join(ROOT, 'towns.json')))
TOWNS = _TJ['towns']
TOWNS_GUIDE = _TJ['court_guide']
base = S['base_url'].rstrip('/')
sitemap = re.findall(r'<loc>([^<]+)</loc>', open(os.path.join(ROOT, 'sitemap.xml')).read())
errors, titles, descs = [], {}, {}
def walk(n, f):
    if isinstance(n, dict):
        f(n); [walk(v, f) for v in n.values()]
    elif isinstance(n, list):
        [walk(v, f) for v in n]
for path in sorted(glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True)):
    rel = os.path.relpath(path, ROOT).replace('index.html', '')
    if rel.startswith('thanks'):
        continue
    if rel.startswith('clients'):
        h = open(path, encoding='utf-8').read()
        url = base + '/' + rel
        # unlisted client booking page: must be noindex,nofollow and out of the sitemap.
        # Linking it from the site nav/footer is allowed (intentional "Client Booking" link).
        if '<meta name="robots" content="noindex, nofollow">' not in h: errors.append(f'{rel}: missing noindex, nofollow')
        if url in sitemap: errors.append(f'{rel}: unlisted page is in sitemap')
        if h.count('<h1') != 1: errors.append(f'{rel}: {h.count("<h1")} h1')
        # referral perk lives in the unlocked view (#clients-book, hidden until the passcode is entered)
        book = h.split('id="clients-book"', 1)[-1]
        if 'Refer a Friend \u2014 Get $15 Off Your Next Lesson' not in book.split('id="cal-inline"')[0]: errors.append(f'{rel}: referral callout missing from unlocked view')
        if 'id="cal-inline"' not in h or 'morematchpoints/private-lesson' not in h: errors.append(f'{rel}: Cal.com embed missing')
        print(f'{rel:32} unlisted (noindex, nofollow; not in sitemap)')
        continue
    if rel.startswith('lucs-tennis-bag'):
        # Luc's Bag gear page: one switch, site.json lucs_bag.noindex.
        #   true  -> must be noindex, nofollow and NOT in the sitemap
        #   false -> must be index, follow and IN the sitemap
        h = open(path, encoding='utf-8').read()
        url = base + '/' + rel
        hidden = bool(S.get('lucs_bag', {}).get('noindex', True))
        if hidden:
            if '<meta name="robots" content="noindex, nofollow">' not in h: errors.append(f'{rel}: missing noindex, nofollow while lucs_bag.noindex is true')
            if url in sitemap: errors.append(f'{rel}: noindex page is in sitemap')
        else:
            if '<meta name="robots" content="index, follow">' not in h: errors.append(f'{rel}: missing index, follow while lucs_bag.noindex is false')
            if url not in sitemap: errors.append(f'{rel}: live page is not in sitemap')
        if h.count('<h1') != 1: errors.append(f'{rel}: {h.count("<h1")} h1')
        types = set()
        for ld_ in re.findall(r'<script type="application/ld\+json">(.*?)<\/script>', h, re.S):
            try:
                data = json.loads(ld_)
            except Exception as ex:
                errors.append(f'{rel}: JSON-LD parse error {ex}'); continue
            def _t(n):
                if isinstance(n.get('@type'), str): types.add(n['@type'])
                for b in ('review', 'aggregateRating'):
                    if b in n: errors.append(f'{rel}: schema has {b}')
                # Products must not carry invented prices/offers (the site-wide business Offer keeps its lesson price).
                if n.get('@type') == 'Product':
                    for b in ('offers', 'price'):
                        if b in n: errors.append(f'{rel}: Product schema has {b}')
            walk(data, _t)
        for t_ in ('ItemList', 'Product', 'FAQPage'):
            if t_ not in types: errors.append(f'{rel}: missing schema {t_}')
        markup = h.split('</style>', 1)[-1]
        if 'amazon' in markup.lower(): errors.append(f'{rel}: Amazon reference on page')
        shops = re.findall(r'<a class="btn optic" href="(https://www\.tennis-warehouse\.com/[^"]*)"([^>]*)>', markup)
        if len(shops) != len([i for i in S['lucs_bag']['items'] if not i.get('hidden')]): errors.append(f'{rel}: {len(shops)} Tennis Warehouse buttons for {len(S["lucs_bag"]["items"])} items')
        for href, attrs in shops:
            if 'rel="sponsored nofollow"' not in attrs or 'target="_blank"' not in attrs: errors.append(f'{rel}: shop button missing rel/target: {href}')
        if S['lucs_bag']['disclosure'] not in html.unescape(h): errors.append(f'{rel}: affiliate disclosure missing')
        if re.search(r'\bNoah\b', html.unescape(h)): errors.append(f'{rel}: personal name "Noah" on page')
        for src in ('index.html', 'faq/index.html'):
            if 'href="/lucs-tennis-bag/"' not in open(os.path.join(ROOT, src), encoding='utf-8').read(): errors.append(f'{src}: contextual link to /lucs-tennis-bag/ missing')
        nav = re.search(r'<nav class="nav".*?</nav>', h, re.S)
        if nav and 'lucs-tennis-bag' not in nav.group(0): errors.append(f'{rel}: missing from the About menu')
        print(f'{rel:32} {"noindex, nofollow; not in sitemap" if hidden else "index, follow; in sitemap"} (lucs_bag.noindex={str(hidden).lower()})')
        continue
    h = open(path, encoding='utf-8').read()
    url = base + '/' + rel
    t = html.unescape(re.search(r'<title>(.*?)</title>', h).group(1))
    d = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', h).group(1))
    c = re.search(r'<link rel="canonical" href="([^"]+)"', h).group(1)
    titles.setdefault(t, []).append(rel); descs.setdefault(d, []).append(rel)
    if c != url: errors.append(f'{rel}: canonical {c} != {url}')
    if url not in sitemap: errors.append(f'{rel}: not in sitemap')
    if h.count('<h1') != 1: errors.append(f'{rel}: {h.count("<h1")} h1')
    for img in re.findall(r'<img [^>]*>', h):
        if 'alt="' not in img: errors.append(f'{rel}: img without alt')
    if not (50 <= len(d) <= 170): errors.append(f'{rel}: description length {len(d)}')
    if len(t) > 75: errors.append(f'{rel}: title length {len(t)}')
    types = []
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
        try:
            data = json.loads(block)
        except Exception as ex:
            errors.append(f'{rel}: JSON-LD parse error {ex}'); continue
        def chk(n):
            ty = n.get('@type')
            if ty: types.extend(ty if isinstance(ty, list) else [ty])
            for bad in ('telephone', 'email', 'review', 'aggregateRating'):
                if bad in n: errors.append(f'{rel}: schema has {bad}')
            if ty in ('Review', 'AggregateRating'): errors.append(f'{rel}: schema {ty}')
        walk(data, chk)
    need = {'LocalBusiness', 'Person', 'Offer', 'UnitPriceSpecification'}
    if rel != '': need |= {'BreadcrumbList'}
    if rel == 'about/': need |= {'ProfilePage', 'EducationalOccupationalCredential'}
    prices = set(re.findall(r'"price": "([^"]+)"', h))
    # /charleston/ lists the SC visiting price ($55) on its Service offer; the site-wide business offer stays at the CT price.
    want = {str(S['price']), str(S['charleston']['price'])} if rel == 'charleston/' else {str(S['price'])}
    if prices != want: errors.append(f'{rel}: schema prices {prices} != {sorted(want)}')
    if not re.search(r'<a class="dd-link" href="/tennis-lessons/"', h) or not re.search(r'<a class="dd-link" href="/about/"', h):
        errors.append(f'{rel}: no-JS nav links to /tennis-lessons/ and /about/ missing')
    if rel in ('', 'about/'):
        usta = S['usta']['url']
        if f'href="{usta}" target="_blank" rel="noopener"' not in h or S['usta']['number'] not in h: errors.append(f'{rel}: USTA Safe Play badge missing')
    if rel == '':
        g = S['google_reviews']['url']
        if f'href="{g}" target="_blank" rel="noopener"' not in h or '5.0 ★ on Google' not in h: errors.append('home: Google Reviews strip missing')
        if 'id="on-the-court"' not in h or h.count('loading="lazy"') < 3: errors.append('home: coaching photo section missing')
        if 'id="winter"' not in h or 'href="/high-school-prep/"' not in h: errors.append('home: winter note or high school prep link missing')
        if re.search(r'(?i)aggregaterating|ratingValue', h): errors.append('home: rating schema present')
    if rel == 'faq/' and 'id="winter"' not in h: errors.append('faq/: winter/indoor note missing')
    if rel in ('high-school-prep/', 'ct-tennis-courts/'): need |= {'Service'} if rel == 'high-school-prep/' else {'ItemList'}
    if rel == 'ct-tennis-courts/':
        for t in TOWNS_GUIDE['towns']:
            for c in t['courts']:
                if not c.get('address') or not c.get('sources'): errors.append(f'{rel}: court {c.get("name")} missing address or source')
                if c['name'] not in h or c['address'] not in html.unescape(h): errors.append(f'{rel}: court {c["name"]} not rendered')
    if rel == 'faq/': need |= {'FAQPage', 'Question', 'Answer'}
    if rel == 'charleston/':
        need |= {'Service'}
        if '<meta name="robots" content="index, follow">' not in h: errors.append(f'{rel}: missing index, follow')
        if 'id="cal-inline"' not in h or 'calLink:"morematchpoints/charleston"' not in h or 'href="https://cal.com/morematchpoints/charleston"' not in h:
            errors.append(f'{rel}: Cal.com charleston embed or direct link missing')
        form = h.split('id="sc-waitlist-form"', 1)[-1].split('</form>', 1)[0]
        if f'<form class="form" id="sc-waitlist-form" action="{S["form_endpoint"]}"' not in h:
            errors.append(f'{rel}: waitlist form endpoint mismatch')
        for fld in ('name="_subject" value="Next SC Trip Waitlist — More Match Points"', 'name="_gotcha"', 'name="name"', 'name="email"', 'name="neighborhood_area"', 'name="note"'):
            if fld not in form: errors.append(f'{rel}: waitlist form missing {fld}')
        if S['usta']['url'] not in h: errors.append(f'{rel}: USTA coach profile link missing')
        lm = re.search(r'<loc>' + re.escape(url) + r'</loc><lastmod>([^<]+)</lastmod>', open(os.path.join(ROOT, 'sitemap.xml')).read())
        if not lm or lm.group(1) != '2026-12-21': errors.append(f'{rel}: sitemap lastmod {lm and lm.group(1)} != 2026-12-21')
        if 'href="/charleston/"' not in open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read(): errors.append('home: footer link to /charleston/ missing')
    if rel.startswith('tennis-lessons/') and rel != 'tennis-lessons/': need |= {'Service'}
    miss = need - set(types)
    if miss: errors.append(f'{rel}: missing schema {sorted(miss)}')
    if rel == '':
        cities = sorted(re.findall(r'"name": "([A-Za-z][A-Za-z ]*[A-Za-z]), CT"', h))
        if set(cities) != {x['name'] for x in TOWNS}: errors.append(f'home: areaServed has {len(set(cities))} towns, expected {len(TOWNS)}')
    print(f'{rel or "/":32} {len(t):3}c title  {len(d):3}c desc  schema: {",".join(sorted(set(types)))}')
for k, v in list(titles.items()) + list(descs.items()):
    if len(v) > 1: errors.append(f'duplicate title/description on {v}: {k[:60]}')
words = {}
for x in TOWNS:
    words[x['name']] = len(re.findall(r"[\w'#$-]+", ' '.join([x['lede']] + x['body'])))
    if not 150 <= words[x['name']] <= 500: errors.append(f'{x["name"]}: {words[x["name"]]} words')
for it in S['coach_photos']['items']:
    fp = os.path.join(ROOT, it['src'])
    if not os.path.exists(fp): errors.append(f'missing image {it["src"]}')
    elif os.path.getsize(fp) > 200 * 1024: errors.append(f'{it["src"]} over 200 KB')
print('unique town copy words:', words)
# rough uniqueness: share of 5-word shingles a town page shares with any other town
def sh(x):
    w = re.findall(r"[a-z0-9']+", ' '.join([x['lede']] + x['body']).lower())
    return {' '.join(w[i:i + 5]) for i in range(len(w) - 4)}
for x in TOWNS:
    a = sh(x); other = set().union(*[sh(y) for y in TOWNS if y is not x])
    print(f'  {x["name"]:11} shared 5-word phrases with other towns: {100 * len(a & other) / len(a):.0f}%')
print('sitemap:', len(sitemap), 'urls')
if errors:
    print('\n'.join('ERROR ' + e for e in errors)); sys.exit(1)
print('OK')
