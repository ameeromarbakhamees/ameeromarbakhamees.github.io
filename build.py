#!/usr/bin/env python3
"""يولّد index.html من data/poems.json و data/site.json. شغّله: python3 build.py

لا يكتب في data/ إطلاقًا — نصوص أمير لا يمسّها هذا السكربت.
"""
import io, json, html, os, re

ROOT = os.path.dirname(os.path.abspath(__file__))
def load(name):
    return json.load(io.open(os.path.join(ROOT, 'data', name), encoding='utf-8'))

poems = load('poems.json')
site  = load('site.json')
e = html.escape

fasih  = sorted([p for p in poems if p['kind'] == 'fasih'],  key=lambda p: p['number'])
nabati = sorted([p for p in poems if p['kind'] == 'nabati'], key=lambda p: p['number'])
diwan  = site['diwans'][0]

# بيت الغلاف: من البطاقة f08 كما حدّده أمير
COVER_BAYT_RAW = next(p for p in fasih if p['number'] == 8)['bayts'][1]

HARAKAT = re.compile('[ً-ْـٰ]')
def norm(s):
    """تطبيع البحث: يتجاهل الحركات والتطويل، ويساوي أ/إ/آ/ا و ة/ه و ى/ي."""
    s = HARAKAT.sub('', s)
    s = re.sub('[أإآا]', 'ا', s)
    return s.replace('ة', 'ه').replace('ى', 'ي').replace('ؤ', 'و').replace('ئ', 'ي')

def bayt_count_label(n):
    return 'بيتان' if n == 2 else '%d أبيات' % n

# الحركات علامات متراكبة لا تأخذ عرضًا، فلا تُعدّ في قياس طول الشطر
MARKS = re.compile('[ً-ْٰـ]')
def visual_len(s):
    return len(MARKS.sub('', s))

# ── الكشيدة ──
# التطويل يُضاف عند العرض فقط. data/poems.json يبقى نظيفًا بلا تطويل،
# والبحث يتجاهله أصلًا، فالنسخ من الموقع ينسخ الكشيدة كما في البطاقة.
TATWEEL = 'ـ'
# حروف لا تتّصل بما بعدها، فلا كشيدة بعدها
NO_FORWARD = set('ااأإآٱدذرزوؤةىء')
DIACRITIC = set('ًٌٍَُِّْٰ')

def is_letter(ch):
    return '\u0621' <= ch <= '\u064A' or ch in 'ٱپچژگ'

def kashida_slots(h):
    """مواضع صالحة لإدخال التطويل: بعد حرف يتّصل بما بعده، وقبل حرف يتّصل بما قبله."""
    slots = []
    for i, ch in enumerate(h):
        if not is_letter(ch) or ch in NO_FORWARD:
            continue
        j = i + 1
        while j < len(h) and h[j] in DIACRITIC:
            j += 1
        if j < len(h) and is_letter(h[j]) and h[j] != 'ء':
            slots.append(j)          # يُدرج بعد الحرف وحركاته
    return slots

def stretch(h, target, cap=3):
    """يمدّ الشطر إلى طول الهدف بالكشيدة، موزّعة على عرض الشطر كلّه."""
    need = target - visual_len(h)
    if need <= 0:
        return h
    slots = kashida_slots(h)
    if not slots:
        return h
    per = [0] * len(slots)
    if need <= len(slots):
        # مواضع متباعدة على طول الشطر لا متجاورة في أوّله
        for k in range(need):
            per[int(round((k + 0.5) * len(slots) / need)) - 1 if need > 1 else len(slots) // 2] += 1
    else:
        base, extra = divmod(need, len(slots))
        for i in range(len(slots)):
            per[i] = min(cap, base + (1 if i < extra else 0))
    out = h
    for idx in range(len(slots) - 1, -1, -1):
        if per[idx]:
            out = out[:slots[idx]] + TATWEEL * per[idx] + out[slots[idx]:]
    return out

def justified(p):
    """كل أشطر البطاقة بطول واحد: عمودان متساويان في الفصيح، وعمود مرصوص في النبطي."""
    target = max(visual_len(h) for b in p['bayts'] for h in b)
    return [[stretch(b[0], target), stretch(b[1], target)] for b in p['bayts']]

# بيت الغلاف وحده: لا شطر فوقه يُحاذى إليه، فلا كشيدة
COVER_BAYT = COVER_BAYT_RAW

def longest(p):
    return max(visual_len(h) for b in p['bayts'] for h in b)

def scale_for(p, fits):
    """معامل تصغير لقصيدة طويلة الشطر، حتى لا ينكسر شطر على 360px."""
    n = longest(p)
    return 1.0 if n <= fits else max(0.72, round(fits / float(n), 3))

def poem_html(p, cls='', fits=None):
    rows = ''.join(
        '<div class="bayt"><span class="sadr">%s</span><span class="ajz">%s</span></div>' % (e(s), e(a))
        for s, a in justified(p))
    style = ''
    if fits:
        sc = scale_for(p, fits)
        if sc < 1.0:
            style = ' style="--fs:%s"' % sc
    return '<div class="poem %s"%s>%s</div>' % (cls, style, rows)

# ───────────────────────── CSS ─────────────────────────
CSS = """
:root{
  --night:#0D0909; --paper:#F1E9D6; --ink:#3A2C28; --soft:#5E4636;
  --oud:#8E1E2C; --oud-deep:#6E1420; --ajz-night:#F2705F; --cream:#F6EEDC;
  --nab-paper:#FFFAEB; --nab:#7D5A35; --nab-deep:#5B3F22;
  --song:#241915; --gold:#D8B869;
  --ui:Tajawal,system-ui,sans-serif; --disp:Amiri,Georgia,serif; --kufi:'Reem Kufi',Amiri,serif;
  color-scheme:light;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--ui);
     font-size:16px;line-height:1.7;direction:rtl;-webkit-text-size-adjust:100%}
img{max-width:100%;height:auto;display:block}
a{color:var(--oud-deep)}
:focus-visible{outline:3px solid var(--oud);outline-offset:3px}
.wrap{max-width:1180px;margin:0 auto;
      padding-inline:max(18px,env(safe-area-inset-right,0px)) max(18px,env(safe-area-inset-left,0px))}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:9px;
     min-height:46px;padding:13px 24px 7px;border-radius:6px;border:1px solid transparent;
     font-family:var(--ui);font-weight:700;font-size:16px;text-decoration:none;cursor:pointer;
     transition:background-color .15s ease,color .15s ease,border-color .15s ease}
.btn-fill{background:var(--cream);color:var(--night);border-color:var(--cream)}
.btn-fill:hover{background:#fff}
.btn-line{background:transparent;color:var(--cream);border-color:rgba(246,238,220,.5)}
.btn-line:hover{border-color:var(--cream)}
.btn-oud{background:var(--oud);color:var(--cream);border-color:var(--oud)}
.btn-oud:hover{background:var(--oud-deep)}

/* الترويسة */
.topbar{position:sticky;top:0;z-index:40;background:var(--night);color:var(--cream)}
.topbar .wrap{display:flex;align-items:center;justify-content:space-between;gap:16px;
              padding-block:12px;min-height:60px}
.brand{display:inline-flex;align-items:center;min-height:44px;font-family:var(--disp);
       font-weight:700;font-size:19px;color:var(--cream);text-decoration:none;white-space:nowrap}
.nav{display:flex;gap:4px;flex-wrap:nowrap}
.nav a{display:inline-flex;align-items:center;min-height:44px;padding:4px 13px 0;border-radius:6px;
       color:var(--cream);opacity:.74;text-decoration:none;font-weight:500;font-size:15.5px;white-space:nowrap}
.nav a:hover{opacity:1}
.nav a[aria-current="true"]{opacity:1;background:rgba(246,238,220,.13);font-weight:700}
@media(max-width:700px){
  .topbar .wrap{flex-direction:column;align-items:stretch;gap:2px;padding-block:9px}
  .brand{text-align:center;font-size:18px}
  .nav{justify-content:center;gap:2px}
  .nav a{padding-inline:10px;font-size:15px}
}

/* الغلاف */
.cover{background:var(--night);color:var(--cream)}
.cover .wrap{display:grid;grid-template-columns:1fr minmax(300px,46%);gap:clamp(24px,4vw,56px);
             align-items:center;padding-block:clamp(36px,6vw,78px)}
.cover h1{margin:clamp(20px,2.6vw,30px) 0 0;text-align:center;font-family:var(--ui);
          font-weight:500;font-size:clamp(20px,1.7vw,26px);line-height:1.5;
          color:var(--cream);opacity:.85}
.cover .acts{justify-content:center}
.cover .poem{font-family:var(--disp);font-size:max(15px,calc(clamp(27px,3.7vw,50px) * var(--fs,1)));line-height:1.68;
             display:grid;gap:clamp(8px,1.2vw,16px)}
.cover .sadr{align-self:flex-start}
.cover .ajz{align-self:flex-end;color:var(--ajz-night)}
.cover .acts{display:flex;flex-wrap:wrap;gap:12px;margin-top:clamp(24px,3vw,38px)}
.cover picture{display:block}
.eyes{width:100%;aspect-ratio:1126/912;object-fit:cover;object-position:top center;
      -webkit-mask-image:radial-gradient(118% 108% at 50% 42%,#000 48%,transparent 82%);
      mask-image:radial-gradient(118% 108% at 50% 42%,#000 48%,transparent 82%)}
@media(max-width:860px){
  .cover .wrap{grid-template-columns:1fr;gap:4px;padding-block:0 clamp(30px,7vw,44px)}
  .cover .eyes-col{order:-1;
    margin-inline:calc(-1 * max(18px,env(safe-area-inset-right,0px)))
                  calc(-1 * max(18px,env(safe-area-inset-left,0px)))}
  .eyes{-webkit-mask-image:linear-gradient(#000 62%,transparent 99%);
        mask-image:linear-gradient(#000 62%,transparent 99%)}
}

/* عناوين الأقسام */
.sec{padding-block:clamp(40px,6vw,76px)}
.sec h2{margin:0 0 clamp(22px,3vw,34px);font-family:var(--kufi);font-weight:700;
        font-size:clamp(26px,3vw,40px);line-height:1.3}
.sec h2+.sub{margin:calc(-1 * clamp(16px,2.2vw,26px)) 0 clamp(22px,3vw,34px);
             font-size:17px;font-weight:500;color:var(--soft)}

/* البيت */
.poem{font-family:var(--disp)}
.bayt{display:flex;flex-direction:column}
.fasih .poem{font-size:max(15px,calc(clamp(22px,2.9vw,37px) * var(--fs,1)));line-height:1.75;max-width:660px;
             display:grid;gap:clamp(16px,2.6vw,34px)}
.fasih .sadr{align-self:flex-start}
.fasih .ajz{align-self:flex-end;color:var(--oud)}
.nabati .poem{font-size:max(15px,calc(clamp(21px,2.1vw,27px) * var(--fs,1)));line-height:1.8;text-align:center;display:grid;gap:18px}
.nabati .bayt{gap:2px}
.nabati .sadr,.nabati .ajz{align-self:center}

/* فصيح */
.fasih{background:var(--paper)}
.fasih h2{color:var(--oud)}
.fasih .cols{display:grid;grid-template-columns:1fr 320px;gap:clamp(28px,4vw,60px);align-items:start}
.fasih .cols>*{min-width:0}
.read-col{min-width:0}
.track{display:flex;width:100%;min-width:0;overflow-x:auto;scroll-snap-type:x mandatory;gap:clamp(28px,4vw,60px);
       scrollbar-width:none;-ms-overflow-style:none}
.track::-webkit-scrollbar{display:none}
.slide{flex:0 0 100%;scroll-snap-align:center}
.slide .poem{background:var(--nab-paper);border:1px solid rgba(58,44,40,.16);border-radius:6px;
             padding:clamp(22px,3.2vw,40px);max-width:none}
.pager{display:flex;align-items:center;gap:14px;margin-top:clamp(22px,3vw,32px)}
.pager button{width:46px;height:46px;border-radius:6px;background:transparent;cursor:pointer;
              border:1px solid rgba(58,44,40,.28);color:var(--ink);font-size:21px;line-height:1;
              display:grid;place-items:center;font-family:var(--ui)}
.pager button:hover{border-color:var(--oud);color:var(--oud)}
.pager .count{font-size:15px;color:var(--soft);font-weight:500}
.tools{display:flex;flex-wrap:wrap;gap:6px;margin-top:14px}
.tool{background:transparent;border:0;padding:12px 10px 6px;cursor:pointer;color:var(--oud-deep);
      font-family:var(--ui);font-weight:700;font-size:15px;text-decoration:underline;
      text-underline-offset:4px;min-height:44px;border-radius:6px;display:inline-flex;align-items:center}
.tool:hover{color:var(--oud)}
.buybox{position:sticky;top:84px}
.buybox picture{display:block}
.buybox .coverimg{box-shadow:0 18px 44px rgba(58,44,40,.3);border-radius:2px;width:100%}
.buybox .btn{width:100%;margin-top:18px}
.stores{margin-top:22px}
.stores h3{margin:18px 0 8px;font-size:15px;font-weight:700;color:var(--soft)}
.stores a{display:flex;align-items:center;min-height:46px;padding:11px 14px 7px;
          border:1px solid rgba(58,44,40,.2);border-radius:6px;margin-bottom:8px;
          text-decoration:none;color:var(--ink);font-weight:500;font-size:16px;background:transparent}
.stores a:hover{border-color:var(--oud);color:var(--oud)}
.ytlink{display:inline-flex;align-items:center;min-height:44px;margin-top:18px;
        font-size:15px;font-weight:700;color:var(--oud-deep)}
@media(max-width:860px){
  .fasih .cols{grid-template-columns:1fr}
  .buybox{position:static;max-width:320px;margin-inline:auto}
}

/* نبطيّ */
.nabati{background:var(--nab-paper)}
.nabati h2{color:var(--nab-deep)}
.search{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:18px}
.search input{flex:1 1 260px;min-height:48px;padding:13px 16px 9px;border-radius:6px;
              border:1px solid rgba(91,63,34,.35);background:#fff;color:var(--ink);
              font-family:var(--ui);font-size:16px}
.search input::placeholder{color:var(--nab)}
.filters{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:22px}
.filters button{min-height:44px;padding:11px 16px 5px;border-radius:6px;cursor:pointer;
                border:1px solid rgba(91,63,34,.35);background:transparent;color:var(--nab-deep);
                font-family:var(--ui);font-weight:500;font-size:15px}
.filters button[aria-pressed="true"]{background:var(--nab-deep);border-color:var(--nab-deep);
                                     color:var(--nab-paper);font-weight:700}
.nabati .cols{display:grid;grid-template-columns:1fr minmax(320px,42%);gap:clamp(24px,3vw,44px);align-items:start}
.nabati .cols>*{min-width:0}
.idx{list-style:none;margin:0;padding:0;border-top:1px solid rgba(91,63,34,.2)}
.idx li{border-bottom:1px solid rgba(91,63,34,.2)}
.idx details{width:100%}
.idx summary{display:flex;align-items:baseline;gap:14px;padding:15px 2px 13px;cursor:pointer;
             list-style:none;min-height:44px}
.idx summary::-webkit-details-marker{display:none}
.idx .num{font-size:15px;font-weight:700;color:var(--nab);min-width:28px;font-variant-numeric:tabular-nums}
.idx .matla{flex:1;font-family:var(--disp);font-weight:400;
            font-size:clamp(17px,1.45vw,21px);line-height:1.6;color:var(--ink)}
.idx .cnt{font-size:15px;color:var(--nab);white-space:nowrap}
.idx summary:hover .matla{color:var(--nab-deep)}
.idx details[open] .matla{color:var(--nab-deep)}
.idx li.sel .matla{color:var(--nab-deep)}
.idx .body{padding:4px 2px 22px}
.idx .body .ajz{color:var(--nab-deep)}
.more-btn{margin-top:20px}
.pane{position:sticky;top:84px;background:var(--nab-deep);color:var(--nab-paper);
      border-radius:6px;padding:clamp(22px,3vw,34px)}
.pane .poem{color:var(--nab-paper)}
.pane .ajz{color:var(--gold)}
.pane .meta{font-size:15px;color:rgba(255,250,235,.78);margin:0 0 16px}
.empty{padding:26px 2px;font-size:16px;color:var(--nab-deep)}
@media(max-width:900px){.nabati .cols{grid-template-columns:1fr}.pane{display:none}}

/* غنائيّ */
.ghinai{background:var(--song);color:var(--cream)}
.ghinai h2{color:var(--gold)}
.songs{list-style:none;margin:0;padding:0}
.songs li{border-top:1px solid rgba(246,238,220,.16)}
.songs li:last-child{border-bottom:1px solid rgba(246,238,220,.16)}
.songrow{display:flex;align-items:center;gap:16px;width:100%;padding:16px 2px;background:transparent;
         border:0;cursor:pointer;color:var(--cream);text-align:start;text-decoration:none;min-height:60px}
.play{flex:none;width:48px;height:48px;border-radius:50%;background:var(--gold);color:var(--song);
      display:grid;place-items:center}
.play svg{width:19px;height:19px;fill:currentColor;margin-inline-start:3px}
.snames{display:flex;flex-direction:column;gap:2px}
.songrow .stitle{font-family:var(--disp);font-weight:700;font-size:clamp(21px,2.2vw,28px)}
.songrow .singer{font-size:15px;font-weight:500;color:var(--gold)}
.player:empty{display:none}
.player{padding:0 0 18px}
.player .frame{position:relative;width:100%;aspect-ratio:16/9;border-radius:6px;overflow:hidden;background:#000}
.player iframe{position:absolute;inset:0;width:100%;height:100%;border:0}

/* الشاعر — خلفية أفتح من الفصيح وإلا التصق القسمان بلا فاصل */
.poet{background:var(--nab-paper)}
.poet h2{color:var(--oud)}
.poet .cols{display:grid;grid-template-columns:300px 1fr;gap:clamp(24px,4vw,52px);align-items:start}
.poet .cols>*{min-width:0}
.poet .photo{width:100%;aspect-ratio:4/5;object-fit:cover;border-radius:2px}
.poet .name{font-family:var(--disp);font-weight:700;font-size:clamp(25px,2.6vw,34px);margin:0 0 12px}
.poet .bio{font-size:17px;line-height:1.95;max-width:62ch;margin:0}
.accounts{display:flex;flex-wrap:wrap;gap:8px;margin-top:24px;padding:0;list-style:none}
.accounts a{display:inline-flex;align-items:center;gap:9px;min-height:44px;padding:11px 16px 5px;
            border:1px solid rgba(58,44,40,.2);border-radius:6px;text-decoration:none;
            color:var(--ink);font-weight:500;font-size:15.5px}
.accounts svg{width:18px;height:18px;fill:currentColor;flex:none;margin-top:-5px}
.accounts a:hover svg{fill:var(--oud)}
.accounts a:hover{border-color:var(--oud);color:var(--oud)}
@media(max-width:760px){.poet .cols{grid-template-columns:1fr}.poet .photo{max-width:260px}}

/* التذييل */
.foot{background:var(--night);color:var(--cream)}
.foot .wrap{padding-block:30px 38px;text-align:center}
.foot a{color:var(--cream);opacity:.82;text-decoration:none;font-size:15.5px;
        display:inline-flex;align-items:center;min-height:44px}
.foot a:hover{opacity:1}

[hidden]{display:none!important}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
@media(prefers-reduced-motion:reduce){
  html{scroll-behavior:auto}
  *{transition:none!important;animation:none!important}
  .track{scroll-behavior:auto}
}
"""

AR_RANGE = ('U+0600-06FF,U+0750-077F,U+08A0-08FF,U+200C-200E,U+2010-2011,'
            'U+FB50-FDFF,U+FE70-FEFF')
# المسافة U+0020 مستثناة عمدًا: لولا ذلك لحُمِّل كل ملف لاتيني لأن المسافة في كل سطر
LAT_RANGE = 'U+0021-00FF,U+2000-206F,U+2212'

FACES = [
        ('Amiri', '400', 'amiri-400-arabic.woff2', AR_RANGE),
        ('Amiri', '400', 'amiri-400-latin.woff2', LAT_RANGE),
        ('Amiri', '700', 'amiri-700-arabic.woff2', AR_RANGE),
        ('Amiri', '700', 'amiri-700-latin.woff2', LAT_RANGE),
        ('Tajawal', '400', 'tajawal-400-arabic.woff2', AR_RANGE),
        ('Tajawal', '400', 'tajawal-400-latin.woff2', LAT_RANGE),
        ('Tajawal', '500', 'tajawal-500-arabic.woff2', AR_RANGE),
        ('Tajawal', '500', 'tajawal-500-latin.woff2', LAT_RANGE),
        ('Tajawal', '700', 'tajawal-700-arabic.woff2', AR_RANGE),
        ('Tajawal', '700', 'tajawal-700-latin.woff2', LAT_RANGE),
        ('Reem Kufi', '700', 'reemkufi-700-arabic.woff2', AR_RANGE),
]

def fonts_css(base=''):
    """base يجب أن يكون '../../' في صفحات المقاطع، وإلا طُلب الخطّ من /f/8/fonts/."""
    return ''.join(
        "@font-face{font-family:'%s';font-style:normal;font-weight:%s;font-display:swap;"
        "src:url(%sfonts/%s) format('woff2');unicode-range:%s}" % (fam, w, base, f, rng)
        for fam, w, f, rng in FACES)

FONTS = fonts_css()

ICONS = {
    'إنستغرام': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zm0-2.163C8.74 0 8.333.015 7.053.072 2.695.272.273 2.69.073 7.052.014 8.333 0 8.741 0 12c0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98C8.333 23.986 8.74 24 12 24c3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98C15.668.015 15.259 0 12 0zm0 5.838a6.162 6.162 0 100 12.324 6.162 6.162 0 000-12.324zM12 16a4 4 0 110-8 4 4 0 010 8zm6.406-11.845a1.44 1.44 0 100 2.881 1.44 1.44 0 000-2.881z"/></svg>',
    'إكس': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>',
    'تيك توك': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12.525.02c1.31-.02 2.61-.01 3.91-.02.08 1.53.63 3.09 1.75 4.17 1.12 1.11 2.7 1.62 4.24 1.79v4.03c-1.44-.05-2.89-.35-4.2-.97-.57-.26-1.1-.59-1.62-.93-.01 2.92.01 5.84-.02 8.75-.08 1.4-.54 2.79-1.35 3.94-1.31 1.92-3.58 3.17-5.91 3.21-1.43.08-2.86-.31-4.08-1.03-2.02-1.19-3.44-3.37-3.65-5.71-.02-.5-.03-1-.01-1.49.18-1.9 1.12-3.72 2.58-4.96 1.66-1.44 3.98-2.13 6.15-1.72.02 1.48-.04 2.96-.04 4.44-.99-.32-2.15-.23-3.02.37-.63.41-1.11 1.04-1.36 1.75-.21.51-.15 1.07-.14 1.61.24 1.64 1.82 3.02 3.5 2.87 1.12-.01 2.19-.66 2.77-1.61.19-.33.4-.67.41-1.06.1-1.79.06-3.57.07-5.36.01-4.03-.01-8.05.02-12.07z"/></svg>',
    'يوتيوب': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M23 7.5a3 3 0 0 0-2.1-2.1C19 4.8 12 4.8 12 4.8s-7 0-8.9.6A3 3 0 0 0 1 7.5 31 31 0 0 0 .5 12 31 31 0 0 0 1 16.5a3 3 0 0 0 2.1 2.1c1.9.6 8.9.6 8.9.6s7 0 8.9-.6A3 3 0 0 0 23 16.5 31 31 0 0 0 23.5 12 31 31 0 0 0 23 7.5zM9.8 15.3V8.7l5.7 3.3z"/></svg>',
    'سناب شات': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12.206.793c.99 0 4.347.276 5.93 3.821.529 1.193.403 3.219.299 4.847l-.003.06c-.012.18-.022.345-.03.51.075.045.203.09.401.09.3-.016.659-.12 1.033-.301.165-.088.344-.104.464-.104.182 0 .359.029.509.09.45.149.734.479.734.838.015.449-.39.839-1.213 1.168-.089.029-.209.075-.344.119-.45.135-1.139.36-1.333.81-.09.224-.061.524.12.868l.015.015c.06.136 1.526 3.475 4.791 4.014.255.044.435.27.42.509 0 .075-.015.149-.045.225-.24.569-1.273.988-3.146 1.271-.059.091-.12.375-.164.57-.029.179-.074.36-.134.553-.076.271-.27.405-.555.405h-.03c-.135 0-.329-.031-.57-.075-.36-.075-.81-.149-1.38-.149-.329 0-.659.03-1.004.09-.645.104-1.189.464-1.728.839-.779.539-1.574 1.08-2.797 1.08l-.24-.004c-1.223 0-2.023-.54-2.798-1.08-.539-.374-1.083-.73-1.728-.834-.345-.061-.675-.09-1.004-.09-.569 0-1.02.089-1.38.149-.24.044-.434.075-.57.075-.284 0-.479-.134-.555-.405-.059-.193-.104-.374-.134-.553-.044-.195-.105-.479-.164-.57-1.873-.283-2.906-.702-3.146-1.271-.03-.076-.045-.15-.045-.225-.015-.239.165-.465.42-.509 3.265-.539 4.731-3.878 4.791-4.014l.015-.015c.181-.344.21-.644.12-.868-.194-.45-.883-.675-1.333-.81-.135-.044-.255-.09-.344-.119-.823-.329-1.228-.719-1.213-1.168 0-.359.284-.689.734-.838.15-.061.327-.09.509-.09.12 0 .299.016.464.104.374.181.733.285 1.033.301.198 0 .326-.045.401-.09-.008-.165-.018-.33-.03-.51l-.003-.06c-.104-1.628-.23-3.654.299-4.847C7.859 1.069 11.216.793 12.206.793z"/></svg>',
    'فيسبوك': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z"/></svg>',
}

import subprocess

def make_cards():
    """يحوّل بطاقات الشعر إلى JPG لتسهل مشاركتها في التطبيقات."""
    os.makedirs(os.path.join(ROOT, 'cards'), exist_ok=True)
    made = 0
    for p in poems:
        src = os.path.join(ROOT, ('img%d.webp' % p['number']) if p['kind'] == 'fasih' else p['image'])
        dst = os.path.join(ROOT, 'cards', '%s.jpg' % p['id'])
        if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
            continue
        r = subprocess.run(['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', '80',
                            src, '--out', dst], capture_output=True)
        if r.returncode != 0:
            raise SystemExit('تعذّر تحويل ' + src)
        made += 1
    return made

def url_of(p):
    return '%s/%d/' % ('f' if p['kind'] == 'fasih' else 'n', p['number'])

ICONS_BY_NAME = ICONS

ICON_PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>'
ICON_WA = ('<svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true">'
           '<path d="M12.05 21.785h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374'
           'a9.86 9.86 0 01-1.51-5.26C2.167 6.443 6.602 2.01 12.054 2.01c2.64 0 5.122 1.03 6.988 2.898'
           'a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884zm5.422-7.403c-.297-.149-1.758-.867-2.03-.967'
           '-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475'
           '-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497'
           '.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01'
           '-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487'
           '.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413'
           '-.074-.124-.272-.198-.57-.347z"/></svg>')

JS = r"""
(function(){
  var INDEX_URL=location.pathname+location.search;
  var $=function(s,r){return (r||document).querySelector(s)};
  var $$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};


  /* ── الكشيدة بالعرض الحقيقي ──
     البناء يوزّع تطويلًا تقريبيًّا بعدد الحروف (وهو ما يراه من يعطّل JS)،
     وهنا نُعيد حسابه بقياس العرض الفعلي: الألف ليست بعرض الميم. */
  var TAT='ـ',
      NOFWD='اأإآٱدذرزوؤةىء',
      DIA='ًٌٍَُِّْٰ';
  function isL(c){return (c>='ء'&&c<='ي')||'ٱپچژگ'.indexOf(c)>-1}
  function slotsOf(t){
    var out=[],i,j;
    for(i=0;i<t.length;i++){
      if(!isL(t[i])||NOFWD.indexOf(t[i])>-1) continue;
      j=i+1; while(j<t.length&&DIA.indexOf(t[j])>-1) j++;
      if(j<t.length&&isL(t[j])&&t[j]!=='ء') out.push(j);
    }
    return out;
  }
  function spread(n,need,cap){
    var per=[],c,idx,t; for(c=0;c<n;c++) per.push(0);
    if(!n||need<=0) return per;
    for(c=0;c<need;c++){
      idx=Math.min(n-1,Math.floor(((c+0.5)/need)*n)); t=0;
      while(per[idx]>=cap&&t<n){idx=(idx+1)%n;t++}
      if(t>=n) break;
      per[idx]++;
    }
    return per;
  }
  function withTat(raw,sl,per){
    var out=raw,k;
    for(k=sl.length-1;k>=0;k--) if(per[k]) out=out.slice(0,sl[k])+new Array(per[k]+1).join(TAT)+out.slice(sl[k]);
    return out;
  }
  function fit(el,target){
    /* عرض الكشيدة ليس ثابتًا ولا مطّردًا مع عددها: الموضع يغيّر الوصل.
       فلا نتوقّف عند أول تراجع، بل نصعد ما دمنا دون الهدف ثم ننزل. */
    var raw=el.dataset.raw, sl=slotsOf(raw), cap=8;
    if(!sl.length) return;
    var maxN=sl.length*cap, guard=0;
    var set=function(n){
      el.textContent = n>0 ? withTat(raw,sl,spread(sl.length,n,cap)) : raw;
      return el.getBoundingClientRect().width;
    };
    var w0=set(0);
    if(target-w0<0.5) return;
    var unit=set(1)-w0;
    var n = unit>0.1 ? Math.min(maxN,Math.max(1,Math.round((target-w0)/unit))) : 1;
    var w = set(n);
    while(w < target-0.5 && n < maxN && guard++ < 150){ n++; w=set(n); }
    while(w > target+0.5 && n > 0   && guard++ < 300){ n--; w=set(n); }
    if(n < maxN){                       /* قارن الطرفين وخذ الأقرب */
      var wHi=set(n+1);
      if(Math.abs(wHi-target) < Math.abs(w-target)){ n++; w=wHi; } else { w=set(n); }
    }
    var rest=target-w, spaces=(raw.match(/ /g)||[]).length;
    /* ٣ بكسل لكل مسافة حدٌّ لا يُرى؛ وما زاد يبقى على الكشيدة وحدها */
    el.style.wordSpacing = (spaces && Math.abs(rest) < spaces*3) ? (rest/spaces).toFixed(3)+'px' : '';
  }

  function kashida(poem){
    if(!poem||poem.dataset.k==='1') return;
    if(poem.getBoundingClientRect().width<120) return;   /* مطويّ أو لم يستقرّ */
    /* كل أشطر البطاقة مجموعة واحدة بهدف واحد */
    var g=$$('.sadr,.ajz',poem);
    if(g.length<2) return;
    /* قِس قبل أن تجرّد: إن كان القياس فاسدًا لا نلمس النصّ،
       فيبقى تطويل البناء ظاهرًا بدل أن يُمحى بلا بديل */
    var cur=g.map(function(el){return el.getBoundingClientRect().width});
    if(Math.max.apply(null,cur)<60) return;
    g.forEach(function(el){
      if(!el.dataset.raw) el.dataset.raw=el.textContent.split(TAT).join('');
      el.textContent=el.dataset.raw;
      el.style.wordSpacing='';
    });
    var ws=g.map(function(el){return el.getBoundingClientRect().width}),
        target=Math.max.apply(null,ws);
    g.forEach(function(el,i){ if(target-ws[i]>0.5) fit(el,target) });
    poem.dataset.k='1';
  }

  var rt;
  /* قصيدة واحدة في كل مهمة: عشرٌ دفعةً واحدة تحجز المعالج ربع ثانية،
     وهو ما يرصده Lighthouse مهمةً طويلة. */
  var idle = window.requestIdleCallback || function(fn){ return setTimeout(fn,0) };
  function kashidaAll(){
    var queue = $$('#fasih .poem').concat($$('#idx details[open] .poem'));
    queue.forEach(function(p){ p.dataset.k='' });
    var i = 0;
    (function step(){
      if(i >= queue.length){
        var done = $$('#fasih .poem[data-k="1"]').length;
        if(done < $$('#fasih .poem').length) setTimeout(kashidaAll,700);
        return;
      }
      kashida(queue[i++]);
      idle(step);
    })();
  }
  /* بعد استقرار التخطيط فعلًا: الخطوط ثم إطارا رسم، وإلا قيس عرضٌ لم يستقرّ */
  /* كاشيداAll عملية عديمة الأثر عند التكرار: تمسح data-k وتعيد الحساب من data-raw،
     فنستدعيها من كل مسار. requestAnimationFrame وحده لا يكفي: لا يعمل في لسان مخفيّ. */
  function settle(fn){
    if(document.fonts&&document.fonts.ready){
      document.fonts.ready.then(function(){
        requestAnimationFrame(function(){ requestAnimationFrame(fn) });
        setTimeout(fn,120);
      });
    }
    setTimeout(fn,500);
  }
  /* الفصيح تحت الطيّة: تأجيل حسابه حتى يقترب يوفّر على المعالج
     مئات القياسات أثناء التحميل، ولا يراه الزائر قبل ذلك. */
  var started=false, fs=$('#fasih');
  function begin(){
    if(started) return; started=true;
    settle(kashidaAll);
    if(window.ResizeObserver){
      var last=0, ro=new ResizeObserver(function(){
        var w=fs.getBoundingClientRect().width;
        if(Math.abs(w-last)<4) return;
        last=w; clearTimeout(rt); rt=setTimeout(kashidaAll,150);
      });
      ro.observe(fs);
    }
  }
  if(fs && 'IntersectionObserver' in window){
    var io2=new IntersectionObserver(function(es){
      if(es[0].isIntersecting){ io2.disconnect(); begin() }
    },{rootMargin:'120px'});
    io2.observe(fs);
    setTimeout(begin, 2500);          /* احتياط إن لم يمرّر الزائر أو تعطّل المراقب */
    ['pointerdown','keydown','wheel'].forEach(function(ev){
      addEventListener(ev, begin, {once:true, passive:true}) });
  }else{
    addEventListener('load', begin);
  }
  addEventListener('resize',function(){ clearTimeout(rt); rt=setTimeout(kashidaAll,220) });
  document.addEventListener('toggle',function(ev){
    if(ev.target.tagName!=='DETAILS') return;
    var row=ev.target.closest('.row');
    if(!ev.target.open){
      /* أُغلق بالضغط: أعد الرابط إلى الفهرس وإلا بقي يشير إلى مقطع لا يظهر */
      if(row && row.dataset.u && history.replaceState &&
         location.pathname.indexOf(row.dataset.u) > -1)
        history.replaceState(null,'',INDEX_URL);
      return;
    }
    kashida($('.poem',ev.target));
    /* الجوال يفتح المقطع في مكانه: ندفع حالة ليعيده زر الرجوع
       بدل أن يُخرج الزائر من الموقع */
    if(row && row.dataset.u && !matchMedia('(min-width:901px)').matches && history.pushState)
      history.pushState({n:row.dataset.n},'',row.dataset.u);
  },true);

  /* فصيح: مقتطف واحد في كل مرة */
  var track=$('#track');
  if(track){
    var slides=$$('.slide',track), count=$('#count'), cur=0;
    var smooth=function(){return matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'};
    var label=function(){count.textContent=(cur+1)+' من '+slides.length};
    var sync=function(){
      var w=track.clientWidth||1;
      cur=Math.min(slides.length-1,Math.max(0,Math.round(Math.abs(track.scrollLeft)/w)));
      label();
    };
    var go=function(d){
      cur=Math.min(slides.length-1,Math.max(0,cur+d));
      slides[cur].scrollIntoView({block:'nearest',inline:'center',behavior:smooth()});
      label();
    };
    $('#prev').addEventListener('click',function(){go(-1)});
    $('#next').addEventListener('click',function(){go(1)});
    track.addEventListener('scroll',function(){clearTimeout(track._t);track._t=setTimeout(sync,90)});
    track.addEventListener('keydown',function(ev){
      if(ev.key==='ArrowLeft'){ev.preventDefault();go(1)}
      if(ev.key==='ArrowRight'){ev.preventDefault();go(-1)}
    });
    sync();

    var textOf=function(i){
      return $$('.bayt',slides[i]).map(function(b){
        return b.children[0].textContent+'\n'+b.children[1].textContent}).join('\n\n');
    };
    var flash=function(btn,msg){
      var old=btn.textContent;btn.textContent=msg;
      setTimeout(function(){btn.textContent=old},2000);
    };
    $$('[data-copy]').forEach(function(b){
      b.addEventListener('click',function(){
        var payload=textOf(+b.dataset.copy)+'\n\n'+POET+'\n'+location.href;
        (navigator.clipboard?navigator.clipboard.writeText(payload):Promise.reject())
          .then(function(){flash(b,'نُسخت')},function(){flash(b,'تعذّر النسخ')});
      });
    });
    $$('[data-share]').forEach(function(b){
      b.addEventListener('click',function(){
        var i=+b.dataset.share, url=location.href;
        if(navigator.share){navigator.share({title:document.title,text:textOf(i),url:url}).catch(function(){})}
        else if(navigator.clipboard){navigator.clipboard.writeText(url).then(function(){flash(b,'نُسخ الرابط')})}
      });
    });
  }

  /* نبطيّ: بحث وتصفية ولوح جانبي */
  var idx=$('#idx');
  if(idx){
    var rows=$$('.row',idx), q=$('#q'), empty=$('#empty'), showall=$('#showall'),
        pane=$('#pane'), filter='all', expanded=false;
    var HARAKAT=/[ً-ْـٰ]/g;
    var norm=function(s){
      return s.replace(HARAKAT,'').replace(/[أإآا]/g,'ا')
              .replace(/ة/g,'ه').replace(/ى/g,'ي')
              .replace(/ؤ/g,'و').replace(/ئ/g,'ي');
    };
    var apply=function(){
      var term=norm((q.value||'').trim()), shown=0, searching=term.length>0;
      rows.forEach(function(r){
        var ok=(filter==='all'||r.dataset.c===filter) && (!searching||r.dataset.t.indexOf(term)>-1);
        var limited=!expanded && !searching && filter==='all' && r.classList.contains('more');
        r.hidden=!ok||limited;
        if(ok) shown++;
      });
      empty.hidden=shown>0;
      showall.hidden=expanded||searching||filter!=='all';
    };
    q.addEventListener('input',apply);
    showall.addEventListener('click',function(){expanded=true;apply()});
    $$('.filters button').forEach(function(b){
      b.addEventListener('click',function(){
        filter=b.dataset.f;
        $$('.filters button').forEach(function(o){o.setAttribute('aria-pressed',String(o===b))});
        apply();
      });
    });

    /* على الشاشات العريضة: القصيدة في اللوح الجانبي بدل فتحها في مكانها */
    var wide=matchMedia('(min-width:901px)');
    idx.addEventListener('click',function(ev){
      var s=ev.target.closest('summary'); if(!s||!wide.matches) return;
      ev.preventDefault();
      var li=s.closest('.row'), det=$('details',li), was=det.open;
      /* المطويّ بلا تخطيط فلا يُقاس: افتحه للقياس ثم أعده، في نفس الدفعة
         فلا يقع بينهما رسم */
      if(!was) det.open=true;
      kashida($('.poem',li));
      if(!was) det.open=false;
      $$('details',idx).forEach(function(d){d.open=false});
      rows.forEach(function(r){r.classList.remove('sel')});
      li.classList.add('sel');
      pane.innerHTML='<p class="meta">مقطع شعري '+li.dataset.n+' · '+$('.cnt',li).textContent+'</p>'
                     +$('.body',li).innerHTML;
      pane.hidden=false;
      /* الرابط يتبع المقطع المعروض، وزر الرجوع يعيد الفهرس بدل مغادرة الموقع */
      if(history.pushState) history.pushState({n:li.dataset.n},'',li.dataset.u);
    });
    wide.addEventListener('change',function(){if(!wide.matches){pane.hidden=true}});
    addEventListener('popstate',function(){
      pane.hidden=true;
      rows.forEach(function(r){r.classList.remove('sel')});
      $$('details',idx).forEach(function(d){d.open=false});
    });
    apply();
  }

  /* غنائيّ: لا طلب إلى يوتيوب قبل الضغط */
  $$('.songrow').forEach(function(a){
    a.addEventListener('click',function(ev){
      ev.preventDefault();
      var box=$('.player',a.parentNode), wasOpen=!!box.firstChild;
      $$('.player').forEach(function(p){p.innerHTML=''});
      if(wasOpen) return;
      box.innerHTML='<div class="frame"><iframe src="https://www.youtube-nocookie.com/embed/'
        +a.dataset.yt+'?autoplay=1&rel=0" title="'+$('.stitle',a).textContent
        +'" allow="accelerometer;autoplay;encrypted-media;picture-in-picture" allowfullscreen></iframe></div>';
    });
  });

  /* تمييز رابط القسم الحالي */
  var links=$$('.nav a'),
      secs=links.map(function(l){return document.getElementById(l.hash.slice(1))}).filter(Boolean);
  if('IntersectionObserver' in window && secs.length){
    var io=new IntersectionObserver(function(es){
      es.forEach(function(en){
        if(!en.isIntersecting) return;
        links.forEach(function(l){l.setAttribute('aria-current',String(l.hash==='#'+en.target.id))});
      });
    },{rootMargin:'-45% 0px -50% 0px',threshold:0});
    secs.forEach(function(s){io.observe(s)});
  }
})();
"""


# ───────────────── صفحة المقطع الواحد ─────────────────
PAGE_CSS = """
.pwrap{max-width:760px;margin:0 auto;padding-inline:max(18px,env(safe-area-inset-right,0px))
       max(18px,env(safe-area-inset-left,0px))}
.pmain{min-height:62vh;display:grid;align-content:center;padding-block:clamp(34px,7vw,74px)}
.pmain .poem{margin:0 auto}
.pnav{display:flex;align-items:center;justify-content:space-between;gap:14px;
      padding-block:clamp(26px,4vw,40px)}
.pnav a{display:inline-flex;align-items:center;min-height:44px;padding:11px 16px 5px;
        border:1px solid rgba(58,44,40,.22);border-radius:6px;text-decoration:none;
        color:var(--ink);font-weight:500;font-size:15.5px}
.pnav a:hover{border-color:var(--oud);color:var(--oud)}
.pnav .gap{flex:1}
.buybar{background:var(--night);color:var(--cream)}
.buybar .pwrap{display:flex;align-items:center;gap:18px;padding-block:22px 26px}
.buybar img{width:72px;flex:none;border-radius:2px;box-shadow:0 10px 26px rgba(0,0,0,.45)}
.buybar .t{flex:1;font-family:var(--disp);font-weight:700;font-size:clamp(18px,2vw,23px);line-height:1.5}
@media(max-width:520px){.buybar .pwrap{flex-wrap:wrap}.buybar .btn{width:100%}}
"""

def poem_page(p, prev_p, next_p):
    first = justified(p)[0]
    raw   = p['bayts'][0]
    title = '%s — %s' % (raw[0], site['poet']['name'])
    desc  = '%s %s' % (raw[0], raw[1])
    url   = site['site']['url'] + url_of(p)
    kind  = 'fasih' if p['kind'] == 'fasih' else 'nabati'

    nav = '<div class="pnav">'
    nav += ('<a href="../../%s">المقطع السابق</a>' % url_of(prev_p)) if prev_p else '<span></span>'
    nav += '<span class="gap"></span>'
    nav += ('<a href="../../%s">المقطع التالي</a>' % url_of(next_p)) if next_p else '<span></span>'
    nav += '</div>'

    buybar = ''
    if p['kind'] == 'fasih':
        buybar = (
          '<div class="buybar"><div class="pwrap">'
          '<picture><source type="image/webp" srcset="../../diwan-cover-300.webp">'
          '<img src="../../diwan-cover-300.jpg" width="300" height="426" loading="lazy" alt="غلاف ديوان %s"></picture>'
          '<span class="t">%s</span>'
          '<a class="btn btn-fill" href="%s" target="_blank" rel="noopener">اقتنِه</a>'
          '</div></div>') % (e(diwan['title']), e(diwan['title']), e(diwan['stores'][0]['url']))

    return (
      '<!doctype html>\n<html lang="ar" dir="rtl" class="no-js">\n<head>\n'
      '<meta charset="utf-8">\n'
      '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
      '<title>%s</title>\n<meta name="description" content="%s">\n'
      '<link rel="canonical" href="%s">\n'
      '%s%s'
      '<link rel="preload" href="../../fonts/amiri-400-arabic.woff2" as="font" type="font/woff2" crossorigin>\n'
      '<style>%s%s%s</style>\n'
      '<script>document.documentElement.className="js"</script>\n'
      '</head>\n<body class="%s">\n'
      '<header class="topbar"><div class="pwrap" style="display:flex;align-items:center;'
      'justify-content:space-between;gap:16px;padding-block:12px;min-height:60px">'
      '<a class="brand" href="../../">%s</a>'
      '<nav class="nav"><a href="../../#%s">كل المقاطع الشعرية</a></nav>'
      '</div></header>\n'
      '<main class="pmain %s"><div class="pwrap">%s'
      '<div class="tools" style="justify-content:center;margin-top:clamp(20px,3vw,30px)">'
      '<button class="tool" type="button" id="cp">نسخ الأبيات</button>'
      '<button class="tool" type="button" id="sh">مشاركة</button>'
      '<a class="tool" href="../../cards/%s.jpg" download>حفظ البطاقة</a>'
      '</div>%s</div></main>\n%s'
      '<footer class="foot"><div class="pwrap" style="padding-block:28px 34px;text-align:center">'
      '<a href="%s" target="_blank" rel="noopener" dir="ltr">%s</a></div></footer>\n'
      '<script>%s</script>\n</body>\n</html>\n'
    ) % (e(title), e(desc), e(url),
         social_meta(title, desc, url, site['site']['url'] + 'og/%s.jpg' % p['id'], 'article'),
         icons('../../'), fonts_css('../../'), CSS, PAGE_CSS,
         kind, e(site['poet']['name']), kind, kind,
         '<div class="poem">%s</div>' % ''.join(
             '<div class="bayt"><span class="sadr">%s</span><span class="ajz">%s</span></div>'
             % (e(a), e(b)) for a, b in justified(p)),
         p['id'], nav, buybar,
         e(site['accounts'][0]['url']), e(site['poet']['handle']), PAGE_JS)


PAGE_JS = r"""
(function(){
  var $=function(s,r){return (r||document).querySelector(s)};
  var $$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
  KASHIDA_HERE
  var poem=$('.poem');
  function run(){ if(poem){ poem.dataset.k=''; kashida(poem); } }
  if(document.fonts&&document.fonts.ready) document.fonts.ready.then(function(){setTimeout(run,60)});
  setTimeout(run,400); addEventListener('load',function(){setTimeout(run,80)});
  var rt2; addEventListener('resize',function(){clearTimeout(rt2);rt2=setTimeout(run,220)});

  var text=function(){
    return $$('.bayt',poem).map(function(b){
      return b.children[0].textContent+'\n'+b.children[1].textContent }).join('\n\n');
  };
  var flash=function(b,m){var o=b.textContent;b.textContent=m;setTimeout(function(){b.textContent=o},2000)};
  $('#cp').addEventListener('click',function(){
    var b=this, payload=text()+'\n\n'+POET+'\n'+location.href;
    (navigator.clipboard?navigator.clipboard.writeText(payload):Promise.reject())
      .then(function(){flash(b,'نُسخت')},function(){flash(b,'تعذّر النسخ')});
  });
  $('#sh').addEventListener('click',function(){
    var b=this;
    if(navigator.share){navigator.share({title:document.title,text:text(),url:location.href}).catch(function(){})}
    else if(navigator.clipboard){navigator.clipboard.writeText(location.href).then(function(){flash(b,'نُسخ الرابط')})}
  });
})();
"""

# ───────────────── وسوم المشاركة والبيانات المنظمة ─────────────────
def social_meta(title, desc, url, image, kind='website'):
    return (
      '<meta property="og:type" content="%s">\n'
      '<meta property="og:title" content="%s">\n'
      '<meta property="og:description" content="%s">\n'
      '<meta property="og:url" content="%s">\n'
      '<meta property="og:image" content="%s">\n'
      '<meta property="og:image:width" content="1200">\n'
      '<meta property="og:image:height" content="630">\n'
      '<meta property="og:site_name" content="%s">\n'
      '<meta property="og:locale" content="ar_SA">\n'
      '<meta name="twitter:card" content="summary_large_image">\n'
      '<meta name="twitter:title" content="%s">\n'
      '<meta name="twitter:description" content="%s">\n'
      '<meta name="twitter:image" content="%s">\n'
    ) % (kind, e(title), e(desc), e(url), e(image),
         e(site['site']['title']), e(title), e(desc), e(image))

def icons(base=''):
    return ('<link rel="icon" href="%sicon.svg" type="image/svg+xml">\n'
            '<link rel="apple-touch-icon" href="%sicon-180.png">\n') % (base, base)

def jsonld():
    person = {
      "@context": "https://schema.org", "@type": "Person",
      "name": site['poet']['name'], "url": site['site']['url'],
      "image": site['site']['url'] + 'me.webp',
      "jobTitle": "شاعر",
      "sameAs": [a['url'] for a in site['accounts']],
    }
    book = {
      "@context": "https://schema.org", "@type": "Book",
      "name": diwan['title'], "author": {"@type": "Person", "name": site['poet']['name']},
      "publisher": {"@type": "Organization", "name": diwan['publisher']},
      "numberOfPages": diwan['pages'], "datePublished": str(diwan['year']),
      "isbn": diwan['isbn'], "inLanguage": "ar",
      "image": site['site']['url'] + 'diwan-cover.jpg',
      "offers": [{"@type": "Offer", "url": st['url'], "availability":
                  "https://schema.org/InStock"} for st in diwan['stores']],
    }
    return ''.join('<script type="application/ld+json">%s</script>\n'
                   % json.dumps(x, ensure_ascii=False) for x in (person, book))

def sitemap():
    urls = [site['site']['url']] + [site['site']['url'] + url_of(p) for p in fasih + nabati]
    body = ''.join('  <url><loc>%s</loc></url>\n' % e(u) for u in urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n' % body)

def robots():
    return 'User-agent: *\nAllow: /\n\nSitemap: %ssitemap.xml\n' % site['site']['url']


def page_404():
    """صفحة بأسلوب الموقع، بنصّ من أمير وحده."""
    return (
      '<!doctype html>\n<html lang="ar" dir="rtl">\n<head>\n'
      '<meta charset="utf-8">\n'
      '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
      '<title>%s</title>\n'
      '<meta name="robots" content="noindex">\n'
      '%s'
      '<style>%s%s'
      'body{min-height:100vh;display:grid;align-content:center;justify-items:center;gap:26px;'
      'background:var(--night);color:var(--cream);text-align:center;padding:30px}'
      '.n{font-family:var(--disp);font-weight:700;font-size:clamp(60px,12vw,120px);line-height:1;'
      'color:var(--ajz-night)}</style>\n'
      '</head>\n<body>\n'
      '<p class="n">404</p>\n'
      '<a class="btn btn-fill" href="/">%s</a>\n'
      '</body>\n</html>\n'
    ) % (e(site['site']['title']), icons(), FONTS, CSS, e(site['site']['title']))


def build():
    cover = (
      '<section id="cover" class="cover"><div class="wrap">'
      '<div class="text-col">'
      '<div class="poem"%s><div class="bayt"><span class="sadr">%s</span>'
      '<span class="ajz">%s</span></div></div>'
      '<h1>%s</h1>'
      '<div class="acts">'
      '<a class="btn btn-line" href="%s" target="_blank" rel="noopener">%s%s</a>'
      '</div></div>'
      '<div class="eyes-col">'
      '<picture>'
      '<source type="image/webp" srcset="hero-eyes-480.webp 480w, hero-eyes.webp 820w" '
      'sizes="(max-width:860px) 100vw, 46vw">'
      '<img class="eyes" src="hero-eyes.jpg" srcset="hero-eyes-480.jpg 480w, hero-eyes.jpg 820w" '
      'sizes="(max-width:860px) 100vw, 46vw" width="1126" height="912" alt="" fetchpriority="high">'
      '</picture>'
      '</div></div></section>'
    ) % ((' style="--fs:%s"' % round(26.0 / max(visual_len(h) for h in COVER_BAYT_RAW), 3))
           if max(visual_len(h) for h in COVER_BAYT_RAW) > 26 else '',
         e(COVER_BAYT[0]), e(COVER_BAYT[1]),
         e(site['poet']['name']),
         e(site['whatsapp']['url']), ICON_WA, e(site['whatsapp']['label']))

    slides = ''
    for i, p in enumerate(fasih):
        slides += ('<article class="slide" aria-label="مقتطف %d من %d">%s'
                   '<div class="tools">'
                   '<button class="tool" type="button" data-copy="%d">نسخ الأبيات</button>'
                   '<button class="tool" type="button" data-share="%d">مشاركة</button>'
                   '<a class="tool" href="cards/%s.jpg" download>حفظ البطاقة</a>'
                   '</div></article>') % (i + 1, len(fasih), poem_html(p, fits=34), i, i, p['id'])

    groups = {}
    for s in diwan['stores']:
        groups.setdefault(s['edition'], []).append(s)
    stores = ''
    for edition, items in groups.items():
        stores += '<h3>%s</h3>' % e(edition)
        for s in items:
            stores += '<a href="%s" target="_blank" rel="noopener">%s</a>' % (e(s['url']), e(s['name']))

    pl_fasih = next(x for x in site['playlists'] if x['kind'] == 'fasih')
    fasih_sec = (
      '<section id="fasih" class="sec fasih"><div class="wrap">'
      '<h2>فصيح</h2>'
      '<p class="sub">مقتطفات الديوان الأول</p>'
      '<div class="cols">'
      '<div class="read-col">'
      '<div class="track" id="track" tabindex="0" role="group" aria-label="مقتطفات الديوان">%s</div>'
      '<div class="pager">'
      '<button type="button" id="prev" aria-label="المقتطف السابق">&#8250;</button>'
      '<button type="button" id="next" aria-label="المقتطف التالي">&#8249;</button>'
      '<span class="count" id="count" aria-live="polite">1 من %d</span>'
      '</div></div>'
      '<aside class="buybox" id="buy">'
      '<picture>'
      '<source type="image/webp" srcset="diwan-cover-300.webp 300w, diwan-cover.webp 492w" sizes="320px">'
      '<img class="coverimg" src="diwan-cover.jpg" '
      'srcset="diwan-cover-300.jpg 300w, diwan-cover.jpg 492w" sizes="320px" '
      'width="492" height="700" loading="lazy" alt="غلاف ديوان %s">'
      '</picture>'
      '<a class="btn btn-oud" href="%s" target="_blank" rel="noopener">اقتنِ الديوان</a>'
      '<div class="stores">%s</div>'
      '<a class="ytlink" href="%s" target="_blank" rel="noopener">%s</a>'
      '</aside></div></div></section>'
    ) % (slides, len(fasih), e(diwan['title']), e(diwan['stores'][0]['url']), stores, e(pl_fasih['url']), e(pl_fasih['label']))

    rows = ''
    for i, p in enumerate(nabati):
        blob = norm(' '.join(h for b in p['bayts'] for h in b))
        rows += ('<li class="row%s" data-n="%d" data-c="%d" data-u="%s" data-t="%s"><details>'
                 '<summary><span class="num">%d</span>'
                 '<span class="matla">%s</span>'
                 '<span class="cnt">%s</span></summary>'
                 '<div class="body">%s</div></details></li>') % (
            '' if i < 12 else ' more', p['number'], len(p['bayts']), e(url_of(p)), e(blob),
            p['number'], e(p['bayts'][0][0]), e(bayt_count_label(len(p['bayts']))), poem_html(p, fits=36))

    counts = sorted({len(p['bayts']) for p in nabati})
    filters = '<button type="button" data-f="all" aria-pressed="true">الكل</button>' + ''.join(
        '<button type="button" data-f="%d" aria-pressed="false">%s</button>' % (c, e(bayt_count_label(c)))
        for c in counts)

    pl_nab = next(x for x in site['playlists'] if x['kind'] == 'nabati')
    nabati_sec = (
      '<section id="nabati" class="sec nabati"><div class="wrap">'
      '<h2>نبطيّ</h2>'
      '<div class="search">'
      '<label class="sr" for="q">ابحث في نصّ القصائد</label>'
      '<input id="q" type="search" placeholder="ابحث في نصّ القصائد" autocomplete="off">'
      '</div>'
      '<div class="filters" role="group" aria-label="تصفية بعدد الأبيات">%s</div>'
      '<div class="cols">'
      '<div><ul class="idx" id="idx">%s</ul>'
      '<p class="empty" id="empty" hidden>لا يوجد مقطع شعري بهذه الكلمة. جرّب كلمة أخرى.</p>'
      '<button class="btn btn-oud more-btn" type="button" id="showall">اعرض المقاطع الشعرية كلها (%d)</button>'
      '<div><a class="ytlink" href="%s" target="_blank" rel="noopener">%s</a></div>'
      '</div>'
      '<aside class="pane" id="pane" hidden></aside>'
      '</div></div></section>'
    ) % (filters, rows, len(nabati), e(pl_nab['url']), e(pl_nab['label']))

    songs = ''
    for s in site['songs']:
        songs += ('<li><a class="songrow" href="https://www.youtube.com/watch?v=%s" '
                  'target="_blank" rel="noopener" data-yt="%s">'
                  '<span class="play">%s</span>'
                  '<span class="snames"><span class="stitle">%s</span>'
                  '<span class="singer">%s</span></span></a>'
                  '<div class="player"></div></li>') % (
            e(s['youtube']), e(s['youtube']), ICON_PLAY, e(s['title']), e(s['singer']))
    ghinai_sec = ('<section id="ghinai" class="sec ghinai"><div class="wrap">'
                  '<h2>غنائيّ</h2><ul class="songs">%s</ul></div></section>') % songs

    accounts = ''.join('<li><a href="%s" target="_blank" rel="noopener">%s<span>%s</span></a></li>'
                       % (e(a['url']), ICONS_BY_NAME.get(a['name'], ''), e(a['name']))
                       for a in site['accounts'])
    poet_sec = (
      '<section id="poet" class="sec poet"><div class="wrap">'
      '<h2>الشاعر</h2>'
      '<div class="cols">'
      '<img class="photo" src="me.webp" width="640" height="640" loading="lazy" alt="%s">'
      '<div><p class="name">%s</p><p class="bio">%s</p>'
      '<ul class="accounts">%s</ul>'
      '<a class="btn btn-oud" style="margin-top:18px" href="%s" target="_blank" rel="noopener">%s%s</a>'
      '</div></div></div></section>'
    ) % (e(site['poet']['name']), e(site['poet']['name']), e(site['poet']['bio']), accounts,
         e(site['whatsapp']['url']), ICON_WA, e(site['whatsapp']['label']))

    head = (
      '<!doctype html>\n<html lang="ar" dir="rtl" class="no-js">\n<head>\n'
      '<meta charset="utf-8">\n'
      '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
      '<title>%s</title>\n'
      '<meta name="description" content="%s">\n'
      '<link rel="canonical" href="%s">\n'
      '%s%s%s'
      '<link rel="preload" href="fonts/amiri-400-arabic.woff2" as="font" type="font/woff2" crossorigin>\n'
      '<style>%s%s</style>\n'
      '<script>document.documentElement.className="js"</script>\n'
      '</head>\n<body>\n'
    ) % (e(site['site']['title']), e(site['site']['description']), e(site['site']['url']),
         social_meta(site['site']['title'], site['site']['description'],
                     site['site']['url'], site['site']['url'] + 'og.jpg'),
         icons(), jsonld(), FONTS, CSS)

    topbar = ('<header class="topbar"><div class="wrap">'
              '<a class="brand" href="#cover">%s</a>'
              '<nav class="nav" aria-label="أقسام الموقع">'
              '<a href="#poet">الشاعر</a><a href="#fasih">فصيح</a>'
              '<a href="#nabati">نبطيّ</a><a href="#ghinai">غنائيّ</a>'
              '</nav></div></header>') % e(site['poet']['name'])

    # dir="ltr" وإلا وضعت قواعد الاتجاه علامة @ في آخر المعرّف
    foot = ('<footer class="foot"><div class="wrap">'
            '<a href="%s" target="_blank" rel="noopener" dir="ltr">%s</a>'
            '</div></footer>') % (e(site['accounts'][0]['url']), e(site['poet']['handle']))

    js = 'var POET=' + json.dumps(site['poet']['name'], ensure_ascii=False) + ';' + JS
    doc = (head + topbar + '<main>' + cover + poet_sec + fasih_sec + nabati_sec + ghinai_sec
           + '</main>' + foot + '<script>' + js + '</script>\n</body>\n</html>\n')
    io.open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(doc)

    # ── صفحة مستقلة لكل مقطع: /f/8/ و /n/20/ ──
    kash = JS[JS.index('var TAT='):JS.index('  var rt;')]
    page_js = ('var POET=' + json.dumps(site['poet']['name'], ensure_ascii=False) + ';'
               + PAGE_JS.replace('KASHIDA_HERE', kash))
    order = {'fasih': fasih, 'nabati': nabati}
    n_pages = 0
    for kind, group in order.items():
        for i, p in enumerate(group):
            prev_p = group[i - 1] if i else None
            next_p = group[i + 1] if i + 1 < len(group) else None
            html_doc = poem_page(p, prev_p, next_p).replace('<script>' + PAGE_JS + '</script>',
                                                            '<script>' + page_js + '</script>')
            d = os.path.join(ROOT, 'f' if kind == 'fasih' else 'n', str(p['number']))
            os.makedirs(d, exist_ok=True)
            io.open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(html_doc)
            n_pages += 1

    io.open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write(sitemap())
    io.open(os.path.join(ROOT, 'robots.txt'), 'w', encoding='utf-8').write(robots())
    io.open(os.path.join(ROOT, '404.html'), 'w', encoding='utf-8').write(page_404())
    return doc, n_pages


if __name__ == '__main__':
    cards = make_cards()
    out, n_pages = build()
    # فحص ذاتي: ما يجب أن يكون في الصفحة
    # التطويل يُفحص في نصّ الشِّعر وحده: تعبير البحث في JS يحوي ـ عمدًا
    verse = ' '.join(re.findall(r'<span class="(?:sadr|ajz)">(.*?)</span>', out))
    checks = [
        (out.count('<h1') == 1, 'h1 واحد فقط'),
        (out.count('<h2') == 4, 'h2 لكل قسم من الأربعة'),
        (out.count('class="bayt"') == sum(len(p['bayts']) for p in poems) + 1,
         'كل بيت مرسوم مرة، وبيت الغلاف مكرّر'),
        (out.count('<li class="row') == len(nabati), 'كل قصائد النبطي في HTML'),
        (out.count(' more"') == len(nabati) - 12, '12 ظاهرة والباقي مخفيّ فقط'),
        ('ـ' not in json.dumps(poems, ensure_ascii=False), 'البيانات بلا تطويل'),
        ('ـ' in verse, 'الكشيدة مرسومة في الصفحة'),
        (all(len(set(len(re.sub('[ً-ْٰ]', '', h)) for b in justified(p) for h in b)) == 1
             for p in poems), 'كل أشطر البطاقة بطول واحد'),
        (verse.count('&amp;') == 0 and '<' not in verse, 'لا وسم مكسور داخل بيت'),
        ('youtube-nocookie' in out, 'المشغّل عبر youtube-nocookie'),
        ('youtube.com/embed' not in out, 'لا تضمين من يوتيوب قبل الضغط'),
        ('fonts.googleapis' not in out and 'gstatic' not in out, 'لا رابط خطوط خارجي'),
    ]
    bad = [why for ok, why in checks if not ok]
    print('index.html: %.0f KB · %d مقطعًا · %d بيتًا'
          % (len(out.encode('utf-8')) / 1024, len(poems), sum(len(p['bayts']) for p in poems)))
    print('صفحات مستقلة: %d · بطاقات JPG جديدة: %d' % (n_pages, cards))
    print('الفحص الذاتي:', '✅ نظيف' if not bad else '❌ ' + ' | '.join(bad))
