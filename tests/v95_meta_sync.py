"""V9.5: بعد تشغيل JavaScript تبقى بيانات الصفحة (canonical وog:url والعنوان والوصف) صحيحة: /method/ تحتفظ بعنوانها،
والمقالة تأخذ عنوانها الدائم، والرجوع إلى الرئيسية يعيد بياناتها كما في HTML الخام.
التشغيل: python3 tools/build_pages.py ثم python3 -m http.server 8080 --directory dist ثم python3 tests/v95_meta_sync.py"""
import os, re
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
SITE = 'https://atlas.byyaan.com/'
B = os.environ.get('ATLAS_URL', 'http://localhost:8080/')
EXE = os.environ.get('CHROME_PATH')
R = []
def ok(name, cond, extra=''):
    R.append(bool(cond)); print(('PASS' if cond else 'FAIL'), name, extra)

def raw(path):
    h = open(os.path.join(ROOT, path), encoding='utf-8').read()
    g = lambda pat: (re.search(pat, h) or [None, None])[1]
    import html as H
    u = lambda v: H.unescape(v) if v else v
    return {'canonical': g(r'<link rel="canonical" href="([^"]*)">'), 'og:url': g(r'<meta property="og:url" content="([^"]*)">'),
            'title': u(g(r'<title>([^<]*)</title>')), 'description': u(g(r'<meta name="description" content="([^"]*)">')),
            'og:title': u(g(r'<meta property="og:title" content="([^"]*)">')), 'og:description': u(g(r'<meta property="og:description" content="([^"]*)">'))}

LIVE = """()=>{const q=(s,a)=>{const e=document.head.querySelectorAll(s);return e.length===1?e[0].getAttribute(a):`${e.length} tags`};
return {'canonical':q('link[rel="canonical"]','href'),'og:url':q('meta[property="og:url"]','content'),'title':document.title,
'description':q('meta[name="description"]','content'),'og:title':q('meta[property="og:title"]','content'),
'og:description':q('meta[property="og:description"]','content'),'og:type':q('meta[property="og:type"]','content')}}"""

def same(pg, want, label, keys=('canonical', 'og:url', 'title', 'description', 'og:title', 'og:description')):
    got = pg.evaluate(LIVE)
    diff = {k: (got.get(k), want.get(k)) for k in keys if got.get(k) != want.get(k)}
    ok(label, not diff, str(diff)[:300])
    return got

def app_ready(pg, h1):
    pg.wait_for_function("(t)=>document.querySelector('main h1')?.textContent.trim()===t&&!document.querySelector('.initial-loader')", arg=h1, timeout=20000)
    pg.wait_for_timeout(800)

HOME, METHOD, BAG = raw('index.html'), raw('method/index.html'), raw('t/baghdad/index.html')
ok('raw home data uses the domain', HOME['canonical'] == SITE and HOME['og:url'] == SITE)
ok('raw method data uses its own address', METHOD['canonical'] == SITE + 'method/' and METHOD['og:url'] == SITE + 'method/')

with sync_playwright() as p:
    kw = {'args': ['--no-sandbox']}
    if EXE: kw['executable_path'] = EXE
    b = p.chromium.launch(**kw); pg = b.new_page(viewport={'width': 1280, 'height': 900}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))

    # 1) /method/ بعد تحميل التطبيق
    pg.goto(B + 'method/'); app_ready(pg, 'منهجنا')
    ok('/method/: the app rendered the method page', pg.evaluate('location.hash') == '#/method' and 'المصادر والمراجع' in pg.inner_text('main'))
    same(pg, METHOD, '/method/ keeps its canonical, og:url, title and description after JavaScript')
    # من المنهج إلى مقالة ثم رجوع
    pg.evaluate("location.hash='#/topic/baghdad'"); app_ready(pg, 'بغداد')
    g = pg.evaluate(LIVE)
    ok('article opened from /method/: permanent topic address and topic text', g['canonical'] == SITE + 't/baghdad/' and g['og:url'] == SITE + 't/baghdad/' and g['og:title'] == 'بغداد | أطلس' and g['description'].startswith('بغداد') and g['og:type'] == 'article', str(g)[:300])
    pg.go_back(); app_ready(pg, 'منهجنا')
    same(pg, METHOD, 'back to /method/ restores the method data')

    # 2) الرئيسية ← مقالة ← رجوع
    pg.goto(B); pg.wait_for_function("()=>document.querySelector('.hero h1')", timeout=20000); pg.wait_for_timeout(1000)
    same(pg, HOME, 'home after JavaScript matches the raw home HTML')
    pg.click('a[href="#/topic/baghdad"], a[href$="/baghdad"]') if pg.locator('a[href="#/topic/baghdad"]').count() else pg.evaluate("location.hash='#/topic/baghdad'")
    app_ready(pg, 'بغداد')
    g = pg.evaluate(LIVE)
    ok('article: topic canonical, og:url, title and description', g['canonical'] == SITE + 't/baghdad/' and g['og:url'] == SITE + 't/baghdad/' and g['title'] == 'بغداد | أطلس' and g['og:title'] == 'بغداد | أطلس' and g['description'] == g['og:description'] and g['description'].startswith('بغداد'), str(g)[:300])
    pg.go_back(); pg.wait_for_function("()=>document.querySelector('.hero h1')", timeout=20000); pg.wait_for_timeout(800)
    got = same(pg, HOME, 'back to home restores home title and description')
    ok('home og:type is website again', got['og:type'] == 'website', got['og:type'])
    pg.go_forward(); app_ready(pg, 'بغداد')
    ok('forward to the article sets the topic data again', pg.evaluate(LIVE)['canonical'] == SITE + 't/baghdad/')

    # 3) الصفحة الثابتة للموضوع بعد تشغيل التطبيق
    pg.goto(B + 't/baghdad/'); app_ready(pg, 'بغداد')
    same(pg, BAG, '/t/baghdad/ keeps its own data after JavaScript', keys=('canonical', 'og:url', 'og:description', 'description'))
    ok('no page errors', not errs, str(errs[:3]))
    b.close()

print(f'TOTAL {sum(R)} / {len(R)}'); raise SystemExit(0 if all(R) else 1)
