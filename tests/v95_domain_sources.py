"""اختبارات V9.5: الدومين الأساسي وcanonical وsitemap، والمصادر في المقالات، ونطاق بحث الخريطة، وروابط الخط الزمني، وسياق الخريطة البديلة.
التشغيل: python3 tools/build_pages.py ثم python3 -m http.server 8080 --directory dist ثم python3 tests/v95_domain_sources.py
CHROME_PATH (اختياري): مسار Chrome إن لم يكن Chromium الخاص بـ Playwright مثبتًا."""
import os, re, glob, json, urllib.request
from urllib.parse import unquote
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
SITE = 'https://atlas.byyaan.com/'
OLD = 'w7by4nrcfd-cpu.github.io'
B = os.environ.get('ATLAS_URL', 'http://localhost:8080/')
EXE = os.environ.get('CHROME_PATH')
GL = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
NOGL = ['--no-sandbox', '--disable-webgl', '--disable-3d-apis', '--disable-gpu']
R = []
def ok(name, cond, extra=''):
    R.append(bool(cond)); print(('PASS' if cond else 'FAIL'), name, extra)
rd = lambda p: open(os.path.join(ROOT, p), encoding='utf-8').read()
tag = lambda h, pat: (re.search(pat, h) or [None, None])[1]
canon = lambda h: tag(h, r'<link rel="canonical" href="([^"]*)">')
ogurl = lambda h: tag(h, r'<meta property="og:url" content="([^"]*)">')

# ===== 1) HTML الخام وsitemap وrobots =====
home = rd('index.html')
ok('home: canonical is the domain root', canon(home) == SITE, canon(home))
ok('home: og:url is the domain root', ogurl(home) == SITE, ogurl(home))
ok('home: no old GitHub Pages address', OLD not in home)
for tid in ['baghdad', 'baghdad-found', 'saladin', 'abbasid']:
    h = rd(f't/{tid}/index.html')
    u = f'{SITE}t/{tid}/'
    ok(f'raw /t/{tid}/: canonical and og:url are its own permanent address', canon(h) == u and ogurl(h) == u, f'{canon(h)} | {ogurl(h)}')
    ok(f'raw /t/{tid}/: one canonical only', h.count('rel="canonical"') == 1)
    t = tag(h, r'<title>([^<]*)</title>') or ''; dsc = tag(h, r'<meta name="description" content="([^"]*)">') or ''
    ogt = tag(h, r'<meta property="og:title" content="([^"]*)">') or ''; ogi = tag(h, r'<meta property="og:image" content="([^"]*)">') or ''
    ok(f'raw /t/{tid}/: title, description and share data in the HTML', t and dsc and ogt == t and ogi.startswith('http') and 'og:description' in h and 'twitter:card' in h, t)
    ok(f'raw /t/{tid}/: sources section in the HTML', 'class="sources-box"' in h and 'المصادر والمراجع' in h)
stale = [p for p in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True) + [os.path.join(ROOT, 'sitemap.xml'), os.path.join(ROOT, 'robots.txt')] if OLD in open(p, encoding='utf-8').read()]
ok('no generated file mentions the old address', not stale, str(stale[:3]))
rb = rd('robots.txt')
ok('robots.txt points to the domain sitemap', f'Sitemap: {SITE}sitemap.xml' in rb and 'Disallow' not in rb, rb.replace('\n', ' | '))
locs = re.findall(r'<loc>([^<]*)</loc>', rd('sitemap.xml'))
ok('sitemap: every address is on the domain', locs and all(l.startswith(SITE) for l in locs), f'{len(locs)} urls')
bad_open, bad_canon = [], []
for l in locs:
    path = l[len(SITE):]
    try:
        r = urllib.request.urlopen(B + path, timeout=10); h = r.read().decode('utf-8'); code = r.status
    except Exception as e:
        bad_open.append(f'{path}:{e}'); continue
    if code != 200: bad_open.append(f'{path}:{code}')
    if canon(h) != l: bad_canon.append(f'{path}->{canon(h)}')
ok('sitemap: every address opens (200 on the local build)', not bad_open, str(bad_open[:3]))
ok('sitemap: every address matches its own canonical', not bad_canon, str(bad_canon[:3]))

def launch(p, args):
    kw = {'args': args}
    if EXE: kw['executable_path'] = EXE
    return p.chromium.launch(**kw)
hide_coach = lambda pg: pg.evaluate("()=>document.getElementById('ax-coach')?.setAttribute('hidden','')")
sel_title = lambda pg: pg.evaluate("()=>document.querySelector('#map-selection h3')?.textContent||''")

with sync_playwright() as p:
    # ===== المسار الكامل مع WebGL =====
    b = launch(p, GL); ctx = b.new_context(viewport={'width': 1280, 'height': 900}); pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(B + '#/encyclopedia'); pg.wait_for_timeout(1500)
    pg.fill('#search', 'بغداد'); pg.wait_for_timeout(500)
    ok('search: Baghdad first', (pg.locator('.result-card').first.get_attribute('href') or '').endswith('/baghdad'))
    pg.locator('.result-card').first.click(); pg.wait_for_timeout(2500)
    ok('article opens', pg.evaluate('location.hash') == '#/topic/baghdad')
    ok('article: canonical in the page follows the topic', pg.evaluate("document.querySelector('link[rel=canonical]').href") == SITE + 't/baghdad/' and pg.evaluate("document.querySelector('meta[property=\"og:url\"]').content") == SITE + 't/baghdad/')
    box = pg.locator('details.sources-box')
    ok('article: one sources section, closed at first', box.count() == 1 and not box.evaluate('e=>e.open'))
    pg.focus('details.sources-box summary'); pg.keyboard.press('Enter'); pg.wait_for_timeout(300)
    ok('sources open from the keyboard', box.evaluate('e=>e.open'))
    links = pg.eval_on_selector_all('.sources-box .source-list a', 'as=>as.map(a=>[a.textContent.trim(),a.href,a.target])')
    ok('Baghdad: registered references with names and links', len(links) == 2 and all(t and h.startswith('http') and tg == '_blank' for t, h, tg in links), str(links))
    ok('Baghdad: described as topic-level references', 'على مستوى الموضوع' in pg.inner_text('.sources-box .src-scope'))
    ok('Baghdad: no duplicate references', len({h for _, h, _ in links}) == len(links))
    pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
    ok('sources close again from the keyboard', not box.evaluate('e=>e.open'))
    pg.evaluate("()=>{window.__copied=null;Object.defineProperty(navigator,'share',{value:undefined,configurable:true});navigator.clipboard.writeText=t=>{window.__copied=t;return Promise.resolve()}}")
    pg.click('#share-topic'); pg.wait_for_timeout(300)
    ok('share uses the permanent topic address', pg.evaluate('window.__copied') == SITE + 't/baghdad/', str(pg.evaluate('window.__copied')))
    # موضوع بمراجع مختلفة للأقسام
    pg.goto(B + '#/topic/abbasid'); pg.wait_for_timeout(2500)
    pg.click('details.sources-box summary'); pg.wait_for_timeout(200)
    rows = pg.locator('.sources-box .src-map li').count(); n = pg.locator('.sources-box .source-list li').count()
    ok('Abbasid: per-section reference numbers shown', rows >= 2 and n >= 3 and 'تختلف مراجع' in pg.inner_text('.sources-box .src-scope'), f'{rows} sections / {n} refs')
    nums = pg.eval_on_selector_all('.sources-box .src-map a[data-ref]', 'as=>as.map(a=>+a.dataset.ref)')
    ok('Abbasid: every section number points to a listed reference', nums and all(1 <= k <= n for k in nums))
    pg.goto(B + '#/topic/baghdad'); pg.wait_for_timeout(2500)
    pg.click('a:has-text("على الخريطة")'); pg.wait_for_timeout(3500); hide_coach(pg)
    ok('article → map selects Baghdad', sel_title(pg) == 'بغداد' and 'topic=baghdad' in pg.evaluate('location.hash'))
    pg.click('.ax-dock [data-frame-move="1"]'); pg.wait_for_timeout(900)
    u = pg.evaluate('location.href')
    t2 = ctx.new_page(); t2.goto(u); t2.wait_for_timeout(4000)
    ok('changed year link opens the same year and card in a new tab', 'year=900' in u and t2.inner_text('#year-label').strip() == '900 م' and sel_title(t2) == 'بغداد', u)
    t2.close()
    # نطاق الخريطة وبحثها
    pg.goto(B + '#/atlas?year=900'); pg.wait_for_timeout(3000); hide_coach(pg)
    cnt = pg.inner_text('#map-count')
    ok('map count says the events are a selection', re.search(r'\d+ (مدن|مدينة) في 900 م · \d+ (أحداث مختارة|حدث مختار|حدثًا مختارًا) حتى 900 م', cnt), cnt)
    ok('side summary says selected events', 'مختار' in pg.inner_text('#map-selection'))
    ok('search field says it searches the current snapshot', '900 م' in pg.inner_text('#map-q-hint') and pg.get_attribute('#map-query', 'aria-describedby') == 'map-q-hint')
    pg.fill('#map-query', 'مكة'); pg.wait_for_timeout(400)
    a = pg.locator('#map-topic-list a[href^="#/search?q="]')
    ok('no map result for Mecca offers an encyclopedia search', a.count() == 1 and 'مكة' in pg.inner_text('#map-topic-list'))
    ok('encyclopedia link carries the encoded word', a.get_attribute('href') == '#/search?q=%D9%85%D9%83%D8%A9', a.get_attribute('href'))
    a.click(); pg.wait_for_timeout(1500)
    ok('search page opens with the word', pg.input_value('#search') == 'مكة' and pg.locator('.result-card').count() > 0)
    ok('Mecca city first in the encyclopedia search', (pg.locator('.result-card').first.get_attribute('href') or '').endswith('/mecca'))
    pg.reload(); pg.wait_for_timeout(2000)
    ok('search page keeps the word after reload', pg.input_value('#search') == 'مكة', pg.evaluate('location.hash'))
    pg.fill('#search', 'قرطبة'); pg.click('[data-type="city"]'); pg.wait_for_timeout(300); pg.reload(); pg.wait_for_timeout(2000)
    ok('edited word and filter survive reload', pg.input_value('#search') == 'قرطبة' and pg.locator('[data-type="city"].active').count() == 1, pg.evaluate('location.hash'))
    pg.goto(B + '#/atlas?year=900'); pg.wait_for_timeout(3000); hide_coach(pg)
    pg.evaluate("()=>['layer-city','layer-event'].forEach(i=>{const c=document.getElementById(i);c.checked=false;c.dispatchEvent(new Event('change'))})"); pg.wait_for_timeout(400)
    ok('layers off: message about the layers', pg.locator('#map-topic-list [data-layers-on]').count() == 1 and 'الطبقات' in pg.inner_text('#map-topic-list'))
    pg.click('#map-topic-list [data-layers-on]'); pg.wait_for_timeout(500)
    ok('turning the layers back on restores the list', pg.locator('#map-topic-list [data-point]').count() > 0 and pg.is_checked('#layer-city') and pg.is_checked('#layer-event'))
    # الخط الزمني
    pg.goto(B + '#/timeline'); pg.wait_for_timeout(1500)
    li = pg.locator('.tl-item', has_text='تأسيس بغداد').first
    read = li.locator('a', has_text='اقرأ الحدث'); onmap = li.locator('a', has_text='على الخريطة')
    ok('timeline: two separate links', read.count() == 1 and onmap.count() == 1)
    ok('timeline: no link inside another link', pg.evaluate("()=>!document.querySelector('.tl-item a a')"))
    ok('timeline: read link opens the article', read.get_attribute('href') == '#/topic/baghdad-found')
    ok('timeline: no "on the map" text on events without a place', pg.evaluate("()=>[...document.querySelectorAll('.tl-item')].every(li=>!li.querySelector('.tl-map')||/topic=/.test(li.querySelector('.tl-map').getAttribute('href')))"))
    onmap.click(); pg.wait_for_timeout(3500); hide_coach(pg)
    w = pg.evaluate("()=>document.querySelector('#map-selection .sel-when')?.innerText||''")
    ok('link is normalised to the snapshot year', 'year=850' in pg.evaluate('location.hash'), pg.evaluate('location.hash'))
    ok('timeline map link selects the founding of Baghdad', sel_title(pg) == 'تأسيس بغداد', sel_title(pg))
    ok('event date and snapshot year are both shown', '762' in w and '850' in w and 'year=850' in pg.evaluate('location.hash'), w.replace('\n', ' | '))
    pg.go_back(); pg.wait_for_timeout(1500)
    read = pg.locator('.tl-item', has_text='تأسيس بغداد').first.locator('a', has_text='اقرأ الحدث'); read.click(); pg.wait_for_timeout(2500)
    ok('timeline read link opens the article', pg.evaluate('location.hash') == '#/topic/baghdad-found' and 'تأسيس بغداد' in pg.inner_text('h1'))
    ok('no page errors (WebGL)', not errs, str(errs[:3]))
    b.close()

    # ===== دون WebGL: بغداد والدرعية على الحاسوب والجوال =====
    for label, ctxkw in [('desktop', {'viewport': {'width': 1280, 'height': 900}}), ('mobile', {k: v for k, v in p.devices['iPhone 13'].items() if k != 'default_browser_type'})]:
        b = launch(p, NOGL); ctx = b.new_context(**ctxkw); pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        for tid, name in [('baghdad', 'بغداد'), ('diriyah', 'الدرعية')]:
            pg.goto(B + '#/topic/' + tid); pg.wait_for_timeout(2000)
            href = pg.eval_on_selector_all('a', "as=>as.filter(a=>a.textContent.includes('على الخريطة')).map(a=>a.getAttribute('href'))")[0]
            pg.goto(B + href); pg.wait_for_timeout(3500); hide_coach(pg)
            ok(f'{label} no-WebGL {name}: card and symbol are synced', sel_title(pg) == name and pg.evaluate("(id)=>{const e=document.querySelector('.fallback-point.is-sel');return !!e&&(e.dataset.fallbackPoint===id||(e.dataset.stackIds||'').split(',').includes(id))}", tid), sel_title(pg))
            geo = pg.evaluate("""(id)=>{const w=document.querySelector('.map-fallback').getBoundingClientRect(),s=document.querySelector('.fallback-point.is-sel').getBoundingClientRect(),sh=document.querySelector('.ax-side.open'),shTop=sh&&innerWidth<=700?sh.getBoundingClientRect().top:1e9,dock=document.querySelector('.ax-dock')?.getBoundingClientRect(),labs=[...document.querySelectorAll('.fallback-geo .fg')].map(e=>e.getBoundingClientRect()),pts=[...document.querySelectorAll('.fallback-point')].map(e=>e.getBoundingClientRect()),hit=(a,b)=>!(a.right<=b.left||b.right<=a.left||a.bottom<=b.top||b.bottom<=a.top);let ov=0;labs.forEach((l,i)=>{pts.forEach(q=>{if(hit(l,q))ov++});labs.slice(i+1).forEach(m=>{if(hit(l,m))ov++})});return {inside:s.left>=w.left&&s.right<=w.right&&s.top>=w.top&&s.bottom<=Math.min(w.bottom,shTop,innerWidth>700&&dock?dock.top:1e9),labels:labs.length,overlap:ov,names:[...document.querySelectorAll('.fallback-geo .fg')].map(e=>e.textContent)}}""", tid)
            ok(f'{label} no-WebGL {name}: selected symbol visible (not under the sheet or the time bar)', geo['inside'], str(geo))
            ok(f'{label} no-WebGL {name}: a few reference landmarks without overlap', 2 <= geo['labels'] <= 6 and geo['overlap'] == 0, str(geo['names']))
            span = pg.evaluate("()=>{const s=document.querySelector('.map-fallback svg').getAttribute('viewBox');return s}")
            ok(f'{label} no-WebGL {name}: "all places" reset is offered', pg.locator('.fallback-reset:not([hidden])').count() == 1)
        # تغيير السنة وإعادة فتح الرابط ما زالا يعملان
        pg.goto(B + '#/atlas?topic=baghdad&year=850'); pg.wait_for_timeout(3500); hide_coach(pg)
        nxt = '.ax-mini-steps [data-frame-step="1"]' if label == 'mobile' else '.ax-dock [data-frame-move="1"]'
        pg.click(nxt); pg.wait_for_timeout(900)
        u = pg.evaluate('location.href')
        ok(f'{label} no-WebGL: year change keeps Baghdad selected and updates the link', 'year=900' in u and 'topic=baghdad' in u and sel_title(pg) == 'بغداد' and pg.locator('.fallback-point.is-sel').count() == 1, u)
        pg.goto('about:blank'); pg.goto(u); pg.wait_for_timeout(3500)
        ok(f'{label} no-WebGL: reopening the link restores year and card', pg.inner_text('#year-label').strip() == '900 م' and sel_title(pg) == 'بغداد')
        pg.click('.fallback-reset'); pg.wait_for_timeout(400)
        n_list = pg.locator('#map-topic-list [data-point]').count()
        shown = pg.evaluate("()=>[...document.querySelectorAll('.fallback-point')].reduce((n,e)=>n+(e.dataset.stackIds?e.dataset.stackIds.split(',').length:1),0)")
        ok(f'{label} no-WebGL: "all places" shows every listed place, grouping kept', shown == n_list, f'{shown}/{n_list}')
        if label == 'mobile':
            ok('mobile: no horizontal page scroll', pg.evaluate('document.documentElement.scrollWidth<=innerWidth+1'))
            pg.goto(B + '#/atlas?topic=diriyah&year=1750'); pg.wait_for_timeout(3500); hide_coach(pg)
            pg.screenshot(path=os.environ.get('SHOT_DIR', '/tmp') + '/v95-mobile-nogl-diriyah.png')
        else:
            pg.goto(B + '#/atlas?topic=baghdad&year=850'); pg.wait_for_timeout(3500); hide_coach(pg)
            pg.screenshot(path=os.environ.get('SHOT_DIR', '/tmp') + '/v95-desktop-nogl-baghdad.png')
        ok(f'no page errors ({label} no-WebGL)', not errs, str(errs[:3]))
        b.close()

print(f'TOTAL {sum(R)} / {len(R)}'); raise SystemExit(0 if all(R) else 1)
