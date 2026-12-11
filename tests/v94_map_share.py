"""اختبارات V9.4: ربط الموضوع بموضعه على الخريطة، ترتيب البحث، الخريطة البديلة دون WebGL، ورابط السنة والموقع.
التشغيل: python3 tools/build_pages.py ثم python3 -m http.server 8080 --directory dist ثم python3 tests/v94_map_share.py
CHROME_PATH (اختياري): مسار متصفح Chrome إن لم يكن Chromium الخاص بـ Playwright مثبتًا."""
import os, re, sys
from urllib.parse import unquote
from playwright.sync_api import sync_playwright

B = os.environ.get('ATLAS_URL', 'http://localhost:8080/')
EXE = os.environ.get('CHROME_PATH')
GL = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
NOGL = ['--no-sandbox', '--disable-webgl', '--disable-3d-apis', '--disable-gpu']
R = []
def ok(name, cond, extra=''):
    R.append(bool(cond)); print(('PASS' if cond else 'FAIL'), name, extra)

def launch(p, args):
    kw = {'args': args}
    if EXE: kw['executable_path'] = EXE
    return p.chromium.launch(**kw)

def hide_coach(pg):
    pg.evaluate("()=>{try{const s=JSON.parse(localStorage.getItem('atlas-coach')||'null')}catch{};document.getElementById('ax-coach')?.setAttribute('hidden','')}")

def sel_title(pg):
    return pg.evaluate("()=>document.querySelector('#map-selection h3')?.textContent||''")

def hist_len(pg):
    return pg.evaluate('history.length')

with sync_playwright() as p:
    # ===== المسار الكامل مع WebGL على الحاسوب =====
    b = launch(p, GL); ctx = b.new_context(viewport={'width': 1280, 'height': 900}); pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(B); pg.wait_for_timeout(1500)
    cta = pg.locator('.hero .actions a.primary')
    ok('home: primary action is the map', cta.get_attribute('href') == '#/atlas', cta.get_attribute('href'))
    ok('home: encyclopedia stays a clear secondary action', pg.locator('.hero .actions a.secondary[href="#/encyclopedia"]').count() == 1)
    cta.click(); pg.wait_for_timeout(3000); hide_coach(pg)
    ok('map opens from home', pg.evaluate('location.hash').startswith('#/atlas') and pg.locator('.maplibregl-canvas').count() == 1)
    pg.click('#map-topic-list [data-point="baghdad"]'); pg.wait_for_timeout(1200)
    ok('choose Baghdad from the list selects it', sel_title(pg) == 'بغداد', sel_title(pg))
    ok('list and map marker are synced', pg.locator('#map-topic-list [data-point="baghdad"].is-sel').count() == 1 and pg.locator('.map-point.is-sel[data-id="baghdad"]').count() == 1)
    ok('selection is written to the link', 'topic=baghdad' in pg.evaluate('location.hash'), pg.evaluate('location.hash'))
    pg.click('#map-selection a.primary'); pg.wait_for_timeout(2500)
    ok('open the Baghdad article', pg.evaluate('location.hash') == '#/topic/baghdad' and 'بغداد' in pg.inner_text('h1'))
    href = pg.eval_on_selector_all('a', "as=>as.filter(a=>a.textContent.includes('على الخريطة')).map(a=>a.getAttribute('href'))")
    ok('article map link targets the city itself', href and 'topic=baghdad' in href[0] and 'abbasid' not in href[0], str(href))
    pg.go_back(); pg.wait_for_timeout(3500)
    ok('back returns to the map with Baghdad still selected', pg.evaluate('location.hash').startswith('#/atlas') and sel_title(pg) == 'بغداد', pg.evaluate('location.hash') + ' / ' + sel_title(pg))
    pg.click('.ax-dock [data-frame-move="1"]'); pg.wait_for_timeout(900)
    url_900 = pg.evaluate('location.href')
    ok('next frame updates the link year', 'year=900' in url_900, url_900)
    ok('selection is kept across the year change while it still exists', sel_title(pg) == 'بغداد' and 'topic=baghdad' in url_900)
    pg.go_back(); pg.wait_for_timeout(1200)
    ok('Back restores 850 in place', 'year=850' in pg.evaluate('location.hash') and pg.inner_text('#year-label').strip() == '850 م', pg.evaluate('location.hash'))
    ok('Back keeps the same map instance (no reload)', pg.locator('.maplibregl-canvas').count() == 1)
    pg.go_forward(); pg.wait_for_timeout(1200)
    ok('Forward restores 900', 'year=900' in pg.evaluate('location.hash') and pg.inner_text('#year-label').strip() == '900 م')
    # الرابط المنسوخ في تبويب جديد
    t2 = ctx.new_page(); t2.goto(url_900); t2.wait_for_timeout(4000)
    ok('copied link opens the same year in a new tab', t2.inner_text('#year-label').strip() == '900 م', t2.inner_text('#year-label'))
    ok('copied link opens the same place card in a new tab', sel_title(t2) == 'بغداد', sel_title(t2))
    ok('new tab zooms the map to the place', (t2.evaluate('window.__atlasMap.getZoom()') or 0) >= 4.5, str(t2.evaluate('window.__atlasMap.getZoom()')))
    t2.close()
    # التشغيل التلقائي
    pg.goto(B + '#/atlas?year=1500'); pg.wait_for_timeout(3000); hide_coach(pg)
    h1 = hist_len(pg); y0 = pg.inner_text('#year-label')
    pg.click('#map-play'); pg.wait_for_timeout(6000)
    ok('play advances time', pg.inner_text('#year-label') != y0, y0 + ' -> ' + pg.inner_text('#year-label'))
    pg.click('#map-play'); pg.wait_for_timeout(400); y1 = pg.inner_text('#year-label').strip(); pg.wait_for_timeout(3000)
    ok('pause stops time', pg.inner_text('#year-label').strip() == y1)
    ok('play adds at most one history entry', hist_len(pg) <= h1 + 1, f'{h1}->{hist_len(pg)}')
    ok('link follows the played year', 'year=' + y1.replace(' م', '').replace(' ق.م', '') in pg.evaluate('location.hash'), pg.evaluate('location.hash') + ' ' + y1)
    pg.go_back(); pg.wait_for_timeout(1000)
    ok('Back after play returns to the year before playing', pg.inner_text('#year-label').strip() == y0.strip(), pg.inner_text('#year-label'))
    # روابط الخريطة من صفحات أخرى: حدث سنته ليست لقطة، ومدينة ليست عاصمة حضارة
    pg.goto(B + '#/topic/amorium-838'); pg.wait_for_timeout(2000)
    ev = pg.eval_on_selector_all('a', "as=>as.filter(a=>a.textContent.includes('على الخريطة')).map(a=>a.getAttribute('href'))")
    if ev:
        pg.goto(B + ev[0]); pg.wait_for_timeout(3500)
        w = pg.evaluate("()=>document.querySelector('#map-selection .sel-when')?.innerText||''")
        ok('event link selects the event', 'عمورية' in sel_title(pg), sel_title(pg))
        ok('event card shows the event date and the snapshot year', '838' in w and '850' in w, w.replace('\n', ' | '))
    else:
        ok('event page has a map link', False, 'amorium-838 not found')
    pg.goto(B + '#/city'); pg.wait_for_timeout(1500)
    nc = pg.evaluate("()=>{const a=[...document.querySelectorAll('.city-onmap')].map(a=>a.getAttribute('href'));return a}")
    ok('every city card links to its own topic', all(re.search(r'topic=[^&]+&year=', h) for h in nc) and len(nc) > 20, str(len(nc)))
    miss = []
    for h in nc[::9]:
        pg.goto(B + h); pg.wait_for_timeout(2200)
        tid = unquote(re.search(r'topic=([^&]+)', h).group(1))
        if pg.evaluate("()=>document.querySelector('.map-point.is-sel')?.dataset.id||''") != tid: miss.append(tid)
    ok('city links select the city (sample of every 9th)', not miss, str(miss))
    # البحث
    pg.goto(B + '#/encyclopedia'); pg.wait_for_timeout(1200)
    pg.fill('#search', 'بغداد'); pg.wait_for_timeout(400)
    first = pg.locator('.result-card').first.get_attribute('href') or ''
    allh = pg.eval_on_selector_all('.result-card', 'es=>es.map(e=>e.getAttribute("href")||"")')
    ok('search: Baghdad city ranks first', 'baghdad' in first and 'found' not in first and 'fall' not in first, first)
    ok('search: founding and fall of Baghdad stay in the results', any('baghdad-found' in h for h in allh[:10]) and any('baghdad-fall' in h for h in allh[:10]))
    n1 = pg.inner_text('#result-count'); pg.fill('#search', 'بَغْدَاد'); pg.wait_for_timeout(300)
    ok('search ignores diacritics', pg.inner_text('#result-count') == n1, n1 + ' / ' + pg.inner_text('#result-count'))
    pg.fill('#search', 'الاندلس'); pg.wait_for_timeout(300); a1 = pg.inner_text('#result-count')
    pg.fill('#search', 'الأندلس'); pg.wait_for_timeout(300)
    ok('search ignores hamza spelling', pg.inner_text('#result-count') == a1)
    pg.fill('#search', 'بغداد'); pg.click('[data-type="event"]'); pg.wait_for_timeout(300)
    types_ = pg.eval_on_selector_all('.result-card', 'es=>es.map(e=>e.getAttribute("href")||"")')
    ok('type filter still applies with ranking', len(types_) > 0 and 'baghdad-found' in (types_[0] + types_[1]), str(types_[:3]))
    pg.click('[data-type="city"]'); pg.wait_for_timeout(300)
    ok('city filter ranks Baghdad first', 'baghdad' in (pg.locator('.result-card').first.get_attribute('href') or ''))
    ok('no page errors (WebGL run)', not errs, str(errs[:3]))
    b.close()

    # ===== دون WebGL =====
    b = launch(p, NOGL); pg = b.new_page(viewport={'width': 1280, 'height': 900}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(B + '#/atlas?year=850'); pg.wait_for_timeout(3500); hide_coach(pg)
    ok('fallback map is used without WebGL', pg.locator('.map-fallback').count() == 1 and pg.locator('.maplibregl-canvas').count() == 0)
    def overlaps():
        r = pg.eval_on_selector_all('.fallback-point', "es=>es.map(e=>{const b=e.getBoundingClientRect();return [b.left,b.top,b.right,b.bottom]})")
        return sum(1 for i in range(len(r)) for j in range(i + 1, len(r)) if not (r[i][2] <= r[j][0] or r[j][2] <= r[i][0] or r[i][3] <= r[j][1] or r[j][3] <= r[i][1]))
    ok('fallback symbols do not overlap at 850', overlaps() == 0, str(overlaps()))
    nlist = pg.locator('#map-topic-list [data-point]').count()
    shown = pg.evaluate("()=>[...document.querySelectorAll('.fallback-point')].reduce((n,e)=>n+(e.dataset.stackIds?e.dataset.stackIds.split(',').length:1),0)")
    ok('every listed place is on the fallback map (single or grouped)', shown == nlist, f'{shown}/{nlist}')
    ok('names are hidden until hover/focus/selection', pg.evaluate("()=>[...document.querySelectorAll('.fallback-point span')].every(s=>getComputedStyle(s).display==='none')"))
    zoomed = False
    for yr in [850, 1000, 1200, 1750, 1850]:
      if zoomed: break
      if yr != 850: pg.goto(B + f'#/atlas?year={yr}'); pg.wait_for_timeout(1500)
      for i in range(pg.locator('.fp-cluster').count()):
        pg.locator('.fp-cluster').nth(i).click(); pg.wait_for_timeout(500)
        if pg.locator('.fallback-reset:not([hidden])').count():
            zoomed = True; break
        ok(f'{yr}: a same-spot group selects a place and lists the others', pg.locator('#map-selection .same-spot button').count() >= 1)
    ok('a spread-out group zooms in and shows a reset button', zoomed)
    ok('no overlap after zooming in', overlaps() == 0, str(overlaps()))
    if zoomed: pg.click('.fallback-reset'); pg.wait_for_timeout(300)
    ok('reset shows every place again', pg.evaluate("()=>[...document.querySelectorAll('.fallback-point')].reduce((n,e)=>n+(e.dataset.stackIds?e.dataset.stackIds.split(',').length:1),0)") == pg.locator('#map-topic-list [data-point]').count())
    pg.goto(B + '#/atlas?year=850'); pg.wait_for_timeout(1500)
    pg.click('#map-topic-list [data-point="cordoba"]'); pg.wait_for_timeout(500)
    ok('list → fallback map selection sync', pg.locator('.fallback-point.is-sel').count() == 1 and sel_title(pg) == 'قرطبة')
    ok('selected fallback symbol shows its name', 'قرطبة' in pg.evaluate("()=>{const s=document.querySelector('.fallback-point.is-sel span');return s&&getComputedStyle(s).display!=='none'?s.textContent:''}"))
    if pg.locator('.fallback-reset:not([hidden])').count(): pg.click('.fallback-reset'); pg.wait_for_timeout(300)
    single = pg.locator('.fallback-point[data-fallback-point]:not(.is-sel)').first
    pid = single.get_attribute('data-fallback-point'); single.click(); pg.wait_for_timeout(400)
    ok('fallback map → list selection sync', pg.locator(f'#map-topic-list [data-point="{pid}"].is-sel').count() == 1, pid)
    pg.focus('.fallback-point[data-fallback-point]')
    ok('keyboard focus reveals the name', pg.evaluate("()=>{const s=document.activeElement?.querySelector('span');return !!s&&getComputedStyle(s).display!=='none'}"))
    pg.goto(B + '#/atlas?topic=baghdad&year=850'); pg.wait_for_timeout(3500)
    ok('fallback: topic link selects and zooms to Baghdad', sel_title(pg) == 'بغداد' and pg.locator('.fallback-point.is-sel').count() == 1)
    ok('no page errors (no-WebGL run)', not errs, str(errs[:3]))
    b.close()

    # ===== عرض iPhone (محاكاة Chrome، وليس Safari) =====
    b = launch(p, GL); dev = p.devices['iPhone 13']
    ctx = b.new_context(**{k: v for k, v in dev.items() if k != 'default_browser_type'}); pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(B + '#/atlas?topic=baghdad&year=850'); pg.wait_for_timeout(4500); hide_coach(pg)
    ok('iPhone: Baghdad card opens', sel_title(pg) == 'بغداد')
    vis = pg.evaluate("""()=>{const vh=innerHeight,vis=s=>{const e=document.querySelector(s);if(!e)return false;const r=e.getBoundingClientRect();return r.bottom>0&&r.top<vh&&r.height>0&&getComputedStyle(e).visibility!=='hidden'};return {year:vis('#year-label'),next:vis('.ax-mini-steps [data-frame-step="1"]'),prev:vis('.ax-mini-steps [data-frame-step="-1"]'),card:vis('#map-selection h3')}}""")
    ok('iPhone: year and time buttons stay visible while reading the card', all(vis.values()), str(vis))
    top = pg.evaluate("()=>{const e=document.querySelector('.ax-mini-steps [data-frame-step=\"1\"]'),r=e.getBoundingClientRect(),h=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return e===h||e.contains(h)}")
    ok('iPhone: the time buttons are not covered by the details sheet', top)
    pg.locator('.ax-mini-steps [data-frame-step="1"]').tap(); pg.wait_for_timeout(900)
    ok('iPhone: next frame works with the card open', 'year=900' in pg.evaluate('location.hash') and sel_title(pg) == 'بغداد', pg.evaluate('location.hash'))
    ok('iPhone: no horizontal page scroll', pg.evaluate('document.documentElement.scrollWidth<=innerWidth+1'))
    pg.screenshot(path=os.environ.get('SHOT_DIR', '/tmp') + '/v94-iphone-baghdad.png')
    ok('no page errors (iPhone run)', not errs, str(errs[:3]))
    b.close()

print(f'TOTAL {sum(R)} / {len(R)}'); raise SystemExit(0 if all(R) else 1)
