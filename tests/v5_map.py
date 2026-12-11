"""اختبارات V5 للخريطة: التعليمات، لوحة الطبقات، شريط العصور، هرمية الوسوم، تحديد الدول.
التشغيل: python3 -m http.server 8080 --directory dist ثم python3 tests/v5_map.py"""
import os
from playwright.sync_api import sync_playwright

B = os.environ.get('ATLAS_URL', 'http://localhost:8080/')
R = []


def ok(name, cond, extra=''):
    R.append(bool(cond))
    print(('PASS' if cond else 'FAIL'), name, extra)


ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']

with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    for name, vp in [('mobile', {'width': 390, 'height': 844}), ('desktop', {'width': 1440, 'height': 900})]:
        ctx = b.new_context(viewport=vp)
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(B + '#/atlas?year=1300')
        pg.wait_for_timeout(4500)

        # التعليمات: تظهر في الزيارة الأولى وتختفي بعد «فهمت» ولا تعود بعد التحديث
        ok(f'{name}: coach shown on first visit', pg.locator('#ax-coach').is_visible())
        pg.click('.ax-coach-ok')
        ok(f'{name}: coach dismissed', not pg.locator('#ax-coach').is_visible())
        pg.reload()
        pg.wait_for_timeout(3500)
        ok(f'{name}: coach stays dismissed after reload', not pg.locator('#ax-coach').is_visible())
        pg.click('#ax-help-btn')
        ok(f'{name}: help button reopens coach', pg.locator('#ax-coach').is_visible())
        pg.keyboard.press('Escape')
        ok(f'{name}: Escape closes coach', not pg.locator('#ax-coach').is_visible())

        # لوحة الطبقات
        ok(f'{name}: layers panel closed by default', not pg.locator('#ax-panel').is_visible())
        pg.click('#ax-layers-btn')
        ok(f'{name}: layers panel opens', pg.locator('#ax-panel').is_visible() and pg.get_attribute('#ax-layers-btn', 'aria-expanded') == 'true')
        ok(f'{name}: legend lists civilizations of the frame', pg.locator('#map-legend a').count() >= 3, str(pg.locator('#map-legend a').count()))
        ok(f'{name}: symbol key present', pg.locator('.ax-key span').count() == 7)
        pg.keyboard.press('Escape')
        ok(f'{name}: Escape closes panel', not pg.locator('#ax-panel').is_visible())

        # ملخص اللقطة
        side = pg.inner_text('#map-selection')
        ok(f'{name}: side summary shows frame and counts', 'العالم في 1300' in side and 'دولة' in side, side[:40])

        # شريط العصور
        ok(f'{name}: active era segment highlighted', pg.locator('.era-seg.active').count() == 1)
        if name == 'desktop':  # على الجوال الشريط إشارة لونية فقط، والتنقل بالمنزلق
            pg.locator('.era-seg').first.click()
            pg.wait_for_timeout(1500)
            ok('desktop: era strip jumps to first era', pg.inner_text('#ax-era-name') == 'العالم القديم', pg.inner_text('#ax-era-name'))
        pg.goto(B + '#/')
        pg.wait_for_timeout(500)
        pg.goto(B + '#/atlas?year=1300')
        pg.wait_for_timeout(4000)

        # هرمية الوسوم
        ev_hidden = pg.evaluate("()=>[...document.querySelectorAll('.map-point.event span')].every(s=>getComputedStyle(s).display==='none')")
        ok(f'{name}: event titles hidden until hover/select', ev_hidden)
        pg.locator('.map-point.kind-battle:not(.stack-under)').first.click(force=True)
        pg.wait_for_timeout(900)
        ok(f'{name}: selected event shows its title', pg.evaluate("()=>{const s=document.querySelector('.map-point.is-sel span');return !!s&&getComputedStyle(s).display!=='none'}"))
        ok(f'{name}: event timing sentence', 'تاريخ الحدث' in pg.inner_text('#map-selection') and 'لقطة الخريطة' in pg.inner_text('#map-selection'))  # V9.4: تاريخ الحدث وسنة اللقطة في سطرين واضحين
        ls = pg.evaluate("()=>[...document.querySelectorAll('.border-label,.geo-label')].map(e=>getComputedStyle(e).letterSpacing)")
        ok(f'{name}: no letter-spacing on Arabic map labels', all(x in ('normal', '0px') for x in ls), str(set(ls)))
        ok(f'{name}: kashida on sea labels', pg.evaluate("()=>[...document.querySelectorAll('.geo-w')].some(e=>e.textContent.includes('ـ'))"))

        # تحديد دولة بالضغط
        pg.keyboard.press('Escape')
        box = pg.locator('#map').bounding_box()
        clicked = False
        if name == 'mobile':
            pg.click('.ax-handle')
            pg.wait_for_timeout(500)
        pg.wait_for_timeout(800)
        pts = pg.evaluate("""()=>{const top=document.querySelector('.ax-era').getBoundingClientRect().bottom+10,dock=document.querySelector('.ax-dock').getBoundingClientRect().top-10;return [...document.querySelectorAll('.border-label')].filter(e=>getComputedStyle(e).display!=='none'&&getComputedStyle(e).visibility!=='hidden').map(e=>{const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}).filter(p=>p[1]>top&&p[1]<dock&&document.elementFromPoint(p[0],p[1])?.tagName==='CANVAS')}""")
        if not pts:  # كل أسماء الدول مغطاة بعلامات في هذا العرض: نضغط نقاطًا داخل دول قائمة سنة 1300 لا تغطيها علامة
            pts = pg.evaluate("()=>{const m=window.__atlasMap,r=m.getContainer().getBoundingClientRect();return [[45,50],[5,32],[43.5,33.5],[30,45]].map(ll=>{const q=m.project(ll);return [r.left+q.x,r.top+q.y]}).filter(p=>document.elementFromPoint(p[0],p[1])?.tagName==='CANVAS')}")
        for x, y in pts[:4]:
            pg.mouse.click(x, y)
            pg.wait_for_timeout(700)
            if 'دولة على الخريطة' in pg.inner_text('#map-selection'):
                clicked = True
                break
        ok(f'{name}: clicking a state opens its info', clicked)
        if name == 'mobile':
            ok('mobile: zoom buttons hidden (pinch instead)', not pg.locator('.maplibregl-ctrl-zoom-in').is_visible())
        ok(f'{name}: no horizontal scroll', not pg.evaluate('document.documentElement.scrollWidth>innerWidth+1'))
        ok(f'{name}: no page errors', not errs, str(errs))
        ctx.close()


    # العلامات ثابتة على إحداثياتها الحقيقية عند التكبير والتصغير
    DRIFT = """async()=>{const m=window.__atlasMap,box=document.getElementById('map').getBoundingClientRect();const d=await (await fetch('content.json')).json();const P={};for(const c of d.civilizations)P[c.cityId]=P[c.cityId]||c.coordinates;for(const e of d.entries)if(e.type==='event'&&e.coordinates)P[e.id]=e.coordinates;const bl=await (await fetch('assets/borders/1300.json')).json(),L={};for(const l of bl.labels)L[l.n]=l.p;const c=(r)=>[r.left+r.width/2-box.left,r.top+r.height/2-box.top];let worst=0;for(const el of document.querySelectorAll('.map-point')){const q=P[el.dataset.id];if(!q)continue;const p=m.project(q),[x,y]=c(el.getBoundingClientRect());worst=Math.max(worst,Math.hypot(p.x-x,p.y-y))}let wl=0;for(const el of document.querySelectorAll('.border-label')){const q=L[el.textContent];if(!q||getComputedStyle(el).display==='none')continue;const p=m.project(q),[x,y]=c(el.getBoundingClientRect());wl=Math.max(wl,Math.hypot(p.x-x,p.y-y))}return [Math.round(worst),Math.round(wl)]}"""
    for vp in [{'width': 390, 'height': 844}, {'width': 1440, 'height': 900}]:
        ctx = b.new_context(viewport=vp)
        pg = ctx.new_page()
        pg.goto(B + '#/atlas?year=1300')
        pg.wait_for_timeout(4500)
        res = []
        for z in [1.3, 2.4, 3.6, 5]:
            pg.evaluate(f"()=>window.__atlasMap.jumpTo({{zoom:{z},center:[35,35]}})")
            pg.wait_for_timeout(1200)
            res.append(pg.evaluate(DRIFT))
        ok(f"{vp['width']}px: markers stay on their coordinates at every zoom", all(r[0] <= 2 for r in res), str(res))
        ok(f"{vp['width']}px: state names stay on their coordinates at every zoom", all(r[1] <= 2 for r in res), str(res))
        stk = pg.evaluate("()=>{window.__atlasMap.jumpTo({zoom:1.6,center:[35,35]});return 1}")
        pg.wait_for_timeout(1200)
        ok(f"{vp['width']}px: co-located items show a count badge", pg.locator('.map-point[data-stack] .stk').count() >= 1)
        ctx.close()

    # الثبات لا يعتمد على ترتيب ملفات التنسيق (في المعاينة يأتي style.css بعد maplibre-gl.css فيغلب position:relative)
    ctx = b.new_context(viewport={'width': 393, 'height': 852})
    pg = ctx.new_page()
    pg.goto(B + '#/atlas?year=850')
    pg.wait_for_timeout(4500)
    pg.evaluate("()=>{const l=[...document.querySelectorAll('link[rel=stylesheet]')].find(x=>x.href.endsWith('style.css'));document.body.appendChild(l)}")
    pg.wait_for_timeout(1200)
    res = []
    for z in [1.5, 3, 4.5]:
        pg.evaluate(f"()=>window.__atlasMap.jumpTo({{zoom:{z},center:[35,35]}})")
        pg.wait_for_timeout(1000)
        res.append(pg.evaluate(DRIFT)[0])
    ok('markers stay put even when style.css loads after maplibre-gl.css', all(r <= 2 for r in res), str(res))
    ok('map rotation is locked (two-finger twist cannot rotate)', pg.evaluate("()=>!window.__atlasMap.dragRotate.isEnabled()&&window.__atlasMap.getMaxPitch()===0"))
    ctx.close()

    # النمط الورقي يغيّر ألوان اللوحات العائمة
    ctx = b.new_context(viewport={'width': 1440, 'height': 900})
    pg = ctx.new_page()
    pg.goto(B + '#/atlas?year=850')
    pg.wait_for_timeout(4000)
    pg.click('.ax-coach-ok')
    dark_bg = pg.evaluate("()=>getComputedStyle(document.querySelector('.ax-era')).backgroundColor")
    pg.click('#ax-layers-btn')
    pg.click('[data-theme="parch"]')
    pg.wait_for_timeout(800)
    parch_bg = pg.evaluate("()=>getComputedStyle(document.querySelector('.ax-era')).backgroundColor")
    ok('parchment theme switches panel colors', dark_bg != parch_bg, f'{dark_bg} -> {parch_bg}')
    pg.click('[data-theme="dark"]')
    ctx.close()
    b.close()

print(f'TOTAL {sum(R)} / {len(R)}')
raise SystemExit(0 if all(R) else 1)
