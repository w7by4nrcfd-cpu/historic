# ATLAS V1 — أطلس التاريخ التفاعلي

مشروع مستقل عن HADARAH. تطبيق ويب عربي RTL يعمل بملفات ثابتة، مع MapLibre GL JS، قاعدة محتوى JSON، بحث عربي، موسوعة مترابطة، ثلاث رحلات، ومخطط بغداد التفاعلي. كل حفظ للتقدم والمحـفوظات محلي؛ لا حسابات أو API أو قاعدة بيانات للخادم في هذا الإصدار.

## التشغيل
استخدم خادم HTTP للملفات، ولا تفتح index.html مباشرة بصيغة file:// لأن المحتوى يُحمّل عبر fetch:

```sh
python3 -m http.server 8080 --directory dist
```

ثم افتح http://localhost:8080. لا يوجد تثبيت أو بناء إلزامي للتطبيق.

## الدومين
العنوان الأساسي https://atlas.byyaan.com/ مضبوط في `tools/build_pages.py` (`BASE_URL`، أو متغير البيئة `ATLAS_SITE_URL`). البناء يكتبه في canonical وog:url وsitemap.xml وrobots.txt.

## الملفات
- dist/index.html: هيكل الموقع وRTL
- dist/app.js: التنقل والتفاعلات والخريطة
- dist/core.mjs: البحث والتواريخ والحفظ والتحقق
- dist/content.json: المحتوى والمصادر المعتمدة للتطبيق
- dist/journeys.mjs: المحطات وأسئلة الفهم
- dist/visuals.mjs: رسوم أصلية رمزية ومخطط مدينة تعليمي
- reports/COMPETITOR_RESEARCH.md: الدراسة وأثرها على التنفيذ
- reports/QA.md: نطاق التحقق وحدوده
- dist/assets: خط وصورة افتتاحية وMapLibre وبيانات اليابسة محلية

## حدود الدقة
لا توجد حدود سياسية أو طرق تجارة. المدن نقاط تقريبية؛ اليابسة من Natural Earth تمثل جغرافيا عامة معاصرة. لقطات التاريخ محددة ومختارة من نطاقات المحتوى؛ لا بيانات سنوية شاملة. مخطط بغداد أصلي غير مقيَّس ولا يثبت تفاصيل أثرية. مشهد الصفحة الأولى فن مولد، لا صورة أثرية.

## الرخص
MapLibre BSD-3-Clause، IBM Plex Sans Arabic SIL OFL، Natural Earth ملك عام. رخصها وروابطها في dist/assets وصفحة المنهجية. صورة الافتتاح أصل مولد للمشروع؛ prompt: cinematic imagined panorama of ancient Egyptian temple, distant pyramids and Mediterranean classical ruins at dusk, navy/gold, no text. ملفها assets/hero.webp من مولد الصور المدمج.

## نطاق V1
58 موضوعًا: 8 حضارات، 8 مدن، 16 شخصية، 24 حدثًا، ومدخلان للعلوم والتقنيات. 3 رحلات×3 محطات، 4 معالم بغداد تفاعلية. 7 لقطات تاريخية. لا ادعاء بتغطية التاريخ كله أو مراجعة بشرية متخصصة شاملة.
