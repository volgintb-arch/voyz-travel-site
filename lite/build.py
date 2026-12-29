"""Сайт tours.voyz.travel: одна страница на двух языках и политика.  python lite/build.py
Собирается в new/, оттуда попадает на сервер (server/Dockerfile). Видео и значки берёт из общей папки assets.
Прежний многостраничный сайт остался в корне репозитория (build_site.py), на сервер он не попадает.
Цены и даты берутся из data/season2027.json, русские тексты дней из lite/tours.json, английские из lite/en_days.py."""
import glob, copy, hashlib, html, json, os, re, shutil, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'new')
sys.path.insert(0, HERE)
from en_days import TOURS as EN_TOURS
from en_ui import UI
from grade import grade
SITE = 'https://tours.voyz.travel/'
H = html.escape
def load(p): return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))
TOURS, SEASON, COMPANY = load('lite/tours.json'), load('data/season2027.json'), load('data/company.json')
for t in TOURS: t['p'] = next(p for p in SEASON['programs'] if p.get('slug') == t['slug'])
os.makedirs(OUT + '/i', exist_ok=True); os.makedirs(OUT + '/f', exist_ok=True)
def photo(src, name, key, box=None):
    """Кадр сайта из исходника: уменьшаем и приводим к общему виду (lite/grade.py)."""
    im = Image.open(src).convert('RGB')
    if box: im.thumbnail(box, Image.LANCZOS)
    grade(im, key).save(f'{OUT}/i/{name}.webp', quality=90, method=4)
    return im.width
DONE = {}
def img(k, w=1100):
    n = f'{k}-{w}'
    if n not in DONE: DONE[n] = photo(f'{ROOT}/assets/img/{k}-l.webp', n, k, (w, w * 2))
    return f'i/{n}.webp'
def sharp(k, small, big, sizes):
    """Два размера: чётким экранам телефонов и маков нужен большой, иначе браузер растягивает маленький."""
    a, b = img(k, small), img(k, big)
    return f'src="{a}" srcset="{a} {DONE[f"{k}-{small}"]}w, {b} {DONE[f"{k}-{big}"]}w" sizes="{sizes}"'
for f in ('home-kelsuu-1920', 'home-kelsuu-3024'): photo(f'{ROOT}/assets/img/{f}.webp', f, 'home-kelsuu')
photo(f'{HERE}/hero-mobile.webp', 'home-kelsuu-mobile', 'home-kelsuu')
for f in os.listdir(HERE + '/fonts'): shutil.copy('%s/fonts/%s' % (HERE, f), OUT + '/f/')
for f in ('style.css', 'app.js'): shutil.copy('%s/%s' % (HERE, f), OUT)
for d in ('reel', 'insta'):
    for f in os.listdir(f'{HERE}/{"reels" if d == "reel" else d}'): photo(f'{HERE}/{"reels" if d == "reel" else d}/{f}', f'{d}-{f[:-5]}', f'{d}-{f[:-5]}')
for f in ('pavel', 'alexandr'): photo(f'{HERE}/{f}.webp', f, f)
photo(f'{ROOT}/assets/social/together.jpg', 'together', 'together')
shutil.copy(ROOT + '/assets/logo.svg', OUT)
PRIVACY, EN = load('data/privacy.json'), {**load('data/en.json'), **UI}
VER = hashlib.sha1(b''.join(open(f'{HERE}/{f}', 'rb').read() for f in ('style.css', 'app.js'))).hexdigest()[:8]
PHOTOS = hashlib.sha1(b''.join(open(f, 'rb').read() for f in (f'{HERE}/grade.py', __file__, *sorted(glob.glob(f'{HERE}/reels/*.webp'))))).hexdigest()[:8]
# природа и люди идут через один; обложки без надписей лежат в lite/reels
REELS = [('ala-kul', 'С высоты!'), ('song-kul', 'До слёз красиво'), ('mountain-gorge', 'К водопадам'), ('horse-river', 'Верхом через реку'), ('this-land', 'Свобода здесь!'), ('you-and-me', 'Ты, я, Кыргызстан?'), ('mountain-panorama', 'Вот это вид!'), ('everywhere', 'И так везде!'), ('issyk-kul', 'Прыгаем?')]

TOP = ' style="object-position:50% 0"'
def day(t, i, d):
    name, route, a, small, text, note, *kind = d
    ph = ''.join(f'<div class="b"><img src="{img(k, 520)}" alt="" loading="lazy"{TOP if k == "song_riders" else ""}></div>' for k in small)
    return f'''<article class="day {' '.join(kind)}" id="{t['slug']}-{i}"><div><div class="ph n{len(small)}"><div class="a"><img {sharp(a, 1100, 1600, '(max-width:800px) 105vw, 645px')} alt="{H(route)}" loading="lazy"></div>{ph}<span class="s">{H(note)}</span></div>
<div><p class="k">День {i} &nbsp;/&nbsp; {H(route)}</p><h3>{H(name)}</h3>{''.join(f'<p class="t">{H(x)}</p>' for x in text.split(chr(10) * 2))}</div></div></article>'''
def tab(t, i): return f'<a href="#{t["slug"]}-{i}" aria-label="День {i}"><b><span>День </span>{i}</b></a>'
def car(color): return f'<svg class="car" viewBox="-24 -17 48 34" width="48" height="34" aria-hidden="true"><path d="M-15-12h8M7-12h8M-15 12h8M7 12h8" stroke="#101416" stroke-width="5" stroke-linecap="round"/><rect x="-21" y="-11" width="42" height="22" rx="7" fill="{color}" stroke="#101416" stroke-width="2.5"/><rect x="-10" y="-8" width="15" height="16" rx="3" fill="#101416"/></svg>'
# Рисунки от руки по бокам блока «Поедете с нами?»: та же салатовая линия, что у солнца и подписей.
def doodle(side, d, over):
    return f'<svg class="dd {side}" viewBox="0 0 330 280" fill="none" stroke="#d4ff00" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{d}"/><g fill="#101416">{over}</g></svg>'
HILLS = doodle('l',
    'M46 39c10-1 17 7 16 16s-8 17-17 16-16-8-15-17 7-14 16-15M46 16v10M74 27l-7 8M85 55l-10-1M74 82l-7-7M46 95l-1-11M17 81l8-7M7 54l10-1M18 27l8 7'                    # солнце
    'M14 206c40-44 72-88 98-128 6-8 11-7 16 1 11 18 21 33 32 48M144 110c18-24 35-50 52-76 6-8 12-7 17 2 30 58 62 114 100 168'                                        # две вершины
    'M91 109c9 9 13-3 21 6s14-8 25 1M176 66c9 11 14-2 23 8s15-10 27-1M8 208c26-5 48-4 70-2M214 207c36-4 74-4 108-1'                                                  # снег и земля
    'M152 207c-10 15 22 18 7 34-13 13-42 17-55 34M184 207c-3 15 32 17 21 36-9 15-33 18-40 32M171 215l4 7M183 235l-6 9M154 256l-10 8',                                # дорога
    '<path d="M62 214v-14M42 200c8-8 14-17 20-27 6 10 13 19 21 27-14 3-28 3-41 0M48 176c6-7 10-14 14-22 4 8 9 15 15 22"/><path d="M262 214v-12M245 202c7-7 12-14 17-23 5 9 11 16 18 23-12 3-24 3-35 0"/>')
YURT = doodle('r',
    'M82 122c20-32 52-50 88-52 38 2 70 22 88 54M152 70c2-11 34-11 37 0M86 124c-2 24-2 48 2 74M255 124c4 26 3 50-1 74M76 123c62 8 128 8 190 0M80 199c62 6 122 6 184 0'    # юрта
    'M149 199c-2-18-1-34 1-51 13-3 28-3 41 0 2 17 2 34 0 51M171 150v46M97 152l10-11 10 11 10-11 10 11M203 152l10-11 10 11 10-11 10 11'                                 # дверь и узор
    'M171 54c-9-10 8-16 0-26s6-14 2-20M262 52c6-9 12-9 17 0 5-9 12-9 18-1M232 26c5-7 9-7 13 0 4-7 9-7 14-1M14 263c60 5 116-4 172 0s92 2 130-2M270 242c-2-9-6-15-12-19M278 242c-1-10 0-19 3-27M286 242c2-8 6-13 13-17',  # дым, птицы, дорога, трава
    '<path d="M22 247c-7-2-6-12-4-21 8-3 16-4 23-5 5-8 10-14 16-21 15-2 31-2 45 0 5 7 8 14 11 21 9 1 15 3 16 9 1 7 0 13-4 17zM42 221c24 2 48 2 71 0M80 201v20M56 192c16-2 30-2 44 0"/><path d="M45 238c7 0 11 5 11 11s-5 11-11 11-11-5-11-11 5-11 11-11M105 238c7 0 11 5 11 11s-5 11-11 11-11-5-11-11 5-11 11-11"/>')
SUN = '<svg class="sun" viewBox="0 0 100 100" fill="none" stroke="#d4ff00" stroke-width="5" stroke-linecap="round" aria-hidden="true"><path d="M50 31c12-1 20 8 19 19s-9 20-20 19-19-9-18-20 8-17 19-18M50 6v11M80 18l-7 9M95 48l-12 1M83 80l-8-8M52 95l-1-12M20 82l8-9M5 52l12-1M17 20l9 8"/></svg>'
def jeep(x, y, c, k):  # рисованный внедорожник, вид сбоку
    wheel = lambda cx: f'<circle cx="{cx}" cy="150" r="33" fill="#101416"/><circle cx="{cx}" cy="150" r="15" fill="#e9eeec"/><circle cx="{cx}" cy="150" r="5" fill="#101416"/>'
    return f'''<g transform="translate({x} {y}) scale({k})"><path d="M70 22h170l6-10H64z" fill="#101416"/><rect x="92" y="-14" width="58" height="26" rx="6" fill="#ff7a45"/><rect x="156" y="-8" width="66" height="20" rx="6" fill="#3aa6b9"/>
<path d="M14 92 36 78 66 30q5-8 15-8h148q12 0 19 9l33 45 61 9q17 3 17 19v32q0 12-12 12H22q-12 0-12-12v-32q0-9 4-12z" fill="{c}" stroke="#101416" stroke-width="6" stroke-linejoin="round"/><path d="M62 76 84 40h62v36zM160 40h62l27 36h-89z" fill="#101416"/><path d="M153 82v62M10 116h40M322 112h34" stroke="#101416" stroke-width="5" stroke-linecap="round"/><rect x="336" y="94" width="20" height="13" rx="5" fill="#fff" stroke="#101416" stroke-width="4"/><path d="M172 96h18" stroke="#101416" stroke-width="6" stroke-linecap="round"/>{wheel(82)}{wheel(284)}</g>'''
ART = f'''<svg viewBox="0 0 620 400" role="img" aria-label="Два внедорожника на горной дороге"><circle cx="452" cy="104" r="62" fill="#d4ff00"/><g stroke="#101416" stroke-width="5" stroke-linecap="round"><path d="M452 22V4M514 44l13-13M538 104h20M390 44l-13-13M366 104h-20"/></g><path d="M0 262 110 120l60 66 84-116 116 150 62-62 96 88 92 60v90H0z" fill="#3aa6b9"/><path d="m110 120 34 38-30 14-22-10-22 10zM254 70l38 49-32 20-22-14-30 12z" fill="#fff"/><path d="M0 300q160-70 330-26t290-10v136H0z" fill="#ff9a62"/><path d="M0 366q150-34 310-16t310-22v72H0z" fill="#f4d9b4"/><path d="M20 392q280-24 580-20" fill="none" stroke="#101416" stroke-width="4" stroke-dasharray="4 14" stroke-linecap="round"/>{jeep(18, 236, '#fff', .74)}{jeep(318, 218, '#d4ff00', .8)}</svg>'''
IN = ['Два внедорожника на группу', 'Сопровождение гида на протяжении тура, на всех трекингах и прогулках', 'Входные билеты на локациях по маршруту', 'Все ночёвки на маршруте', 'Ночь в Бишкеке перед стартом', 'Трансфер из аэропорта и обратно', 'Завтраки на протяжении тура']
NOT_IN = ['Авиабилеты до Бишкека и обратно', 'Обеды и ужины', 'Медицинская страховка', 'Личные расходы и покупки', 'Дополнительные активности, не предусмотренные программой']
REVIEWS = load('lite/reviews.json')
CYR = re.compile('[А-Яа-яЁё]')
def tr(s):
    m = re.fullmatch(r'День (\d+)(.*)', html.unescape(s).replace('\xa0', ' ').strip(), re.S)
    if m: return f'Day {m[1]}{H(m[2])}'
    k = html.unescape(s).replace('\xa0', ' ').strip()
    if not CYR.search(k): return s
    if k not in EN: raise SystemExit('Нет перевода: ' + k)
    return s[:len(s) - len(s.lstrip())] + H(EN[k]) + s[len(s.rstrip()):]
def english(doc):
    """Переводит надписи готовой страницы. Тексты дней уже английские, переключатель языка не трогаем."""
    doc = re.sub(r'(>)([^<>]+)(?=<)', lambda m: m[1] + tr(m[2]), doc)
    doc = re.sub(r'(aria-label=")(Смотреть видео|День)(:? )([^"]+)', lambda m: m[1] + tr(m[2]) + m[3] + tr(m[4]), doc)
    doc = re.sub(r'((?:alt|aria-label|content)=")([^"]+)', lambda m: m[1] + tr(m[2]), doc)
    assert not CYR.search(doc), CYR.search(doc)
    return doc
def head(title, about, path, lang):
    pre = '' if lang == 'ru' else 'en/'
    alt = ''.join(f'<link rel="alternate" hreflang="{l}" href="{SITE}{u}{path}">' for l, u in (('ru', ''), ('en', 'en/'), ('x-default', 'en/')))
    return f'''<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8"><title>{title}</title><meta name="description" content="{about}">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><link rel="canonical" href="{SITE}{pre}{path}">{alt}
<meta property="og:type" content="website"><meta property="og:title" content="{title}"><meta property="og:description" content="{about}"><meta property="og:url" content="{SITE}{pre}{path}"><meta property="og:image" content="{SITE}assets/og/home-{lang}.jpg"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#101416"><link rel="icon" href="../favicon.ico" sizes="48x48"><link rel="icon" href="../favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="../assets/icons/apple-touch-icon.png"><link rel="stylesheet" href="style.css?v={VER}"></head>'''
def switch(lang, path=''):  # адреса от корня сайта, глубину страницы поправит save
    on = ' aria-current="true"'
    return f'<span class="lang"><a href="./{path}" lang="ru" hreflang="ru"{on if lang == "ru" else ""}>RU</a><a href="en/{path}" lang="en" hreflang="en"{on if lang == "en" else ""}>EN</a></span>'
def save(path, doc, lang):
    if lang == 'en': doc = english(doc)
    path = ('en/' if lang == 'en' else '') + path
    up = '../' * path.count('/')
    doc = re.sub(r'((?:src|srcset|href|data-video)=")(?!#|https?:|mailto:)', lambda m: m[1] + up, doc)
    doc = doc.replace('w, i/', f'w, {up}i/')  # второй адрес в srcset
    doc = re.sub(r'(i/[\w-]+\.webp)(?=[" ])', rf'\1?v={PHOTOS}', doc)  # новая обработка: новые адреса, иначе браузер покажет старые кадры
    os.makedirs(os.path.join(OUT, path), exist_ok=True)
    open(os.path.join(OUT, path, 'index.html'), 'w', encoding='utf-8').write(doc); print('готово', '/' + path, len(doc))

def home(TOURS, lang):
    cards = ''.join(f'''<button class="pc" type="button" data-pick="{t['slug']}" aria-pressed="false"><img {sharp(t['img'], 780, 1100, '(max-width:800px) 92vw, 390px')} alt=""><i>{t['p']['days']}</i><b>{H(t['name'])}</b><span>{H(t['card'])}</span><em>{H(t['p']['price'])} за человека</em></button>''' for t in TOURS)
    bars = ''.join(f'''<div class="bar" data-t="{t['slug']}"><h2>{H(t['name'])}</h2><p class="k">{t['p']['days']} из Бишкека</p></div><nav class="tabs" data-t="{t['slug']}" aria-label="Дни тура">{''.join(tab(t, i) for i in range(1, len(t['days']) + 1))}</nav>
<div class="days" data-t="{t['slug']}"><svg aria-hidden="true"><path class="r"/></svg>{car("#d4ff00")}{car("#fff")}{''.join(day(t, i + 1, d) for i, d in enumerate(t['days']))}</div>''' for t in TOURS)
    reels = ''.join(f'<button class="reel" type="button" data-video="../assets/social/{r}.mp4" aria-label="Смотреть видео: {H(n)}"><img src="i/reel-{r}.webp" alt="" loading="lazy"><span class="s">{H(n)}</span></button>' for r, n in REELS)
    n = 0 if lang == 'ru' else 1
    revs = ''.join(f'<article class="rev"><h3>{H(r["name"][n])}</h3><div class="tx">{"".join("<p>" + H(p).replace(chr(10), "<br>") + "</p>" for p in r[lang])}</div><button class="more" type="button" data-more hidden>Читать полностью</button></article>' for r in REVIEWS)
    sw = '<div class="sw" role="group" aria-label="Тур">' + ''.join(f'<button type="button" data-pick="{t["slug"]}" aria-pressed="false">{H(t["name"])}</button>' for t in TOURS) + '</div>'
    tick = ''.join(f'''<div class="tk" data-t="{t['slug']}"><div class="n"><div><p class="k">{H(t['name'])}</p><strong>{H(t['p']['price'])}</strong><p>за человека · {t['p']['days']} · группа 6–8 человек</p></div><span class="s">{H(t['script'])}</span></div>
<div class="i"><div><h4>Что входит</h4><ul>{''.join(f'<li>{x}</li>' for x in IN)}</ul></div><div><h4>Что не входит</h4><ul class="no">{''.join(f'<li>{x}</li>' for x in NOT_IN)}</ul></div>
<div class="all"><h4>Когда едем в 2027</h4><div class="dt">{''.join(f'<button type="button" data-form data-date="{H(w)}">{H(w)}</button>' for w in t['p']['when'])}</div></div></div></div>''' for t in TOURS)
    data = json.dumps({'less': EN['Свернуть'] if lang == 'en' else 'Свернуть', 'more': EN['Читать полностью'] if lang == 'en' else 'Читать полностью', 'any': EN['Пока не знаю'] if lang == 'en' else 'Пока не знаю', 'tours': [{'slug': t['slug'], 'name': t['name'], 'when': t['p']['when']} for t in TOURS]}, ensure_ascii=False)
    doc = head('Туры на внедорожниках по Кыргызстану — VOYZ Travel', 'Три тура по Кыргызстану на внедорожниках: каньоны, Иссык-Куль, высокогорные озёра и юрты. 7 или 8 дней, группа 6–8 человек, даты и цены на 2027 год.', '', lang) + f'''<body>
<header class="hero"><picture><source media="(max-width:700px)" srcset="i/home-kelsuu-mobile.webp"><img src="i/home-kelsuu-1920.webp" srcset="i/home-kelsuu-1920.webp 1920w, i/home-kelsuu-3024.webp 3024w" sizes="100vw" alt="Озеро Кель-Суу между скалами" fetchpriority="high"></picture>
<div class="w top"><img src="logo.svg" alt="VOYZ" width="130" height="17"><nav aria-label="Меню"><a href="#tours">Туры</a><a href="#program">Программа</a><a href="#video">Видео</a><a href="#price">Стоимость</a></nav>{switch(lang)}</div>
<div class="w mid"><p class="k">Туры май–октябрь 2027</p><h1>Кыргызстан</h1><span class="s">Едем в горы!</span>{SUN}</div>
<div class="w bot"><span>Старт и финиш: Бишкек</span><a href="#tours">Листай вниз ↓</a><span>На внедорожниках, 6–8 человек</span></div></header>
<main><section class="w intro"><div><h2>Туда, куда не&nbsp;доезжает автобус</h2><p>Мы сами любим Кыргызстан за то, что он всё время меняется. Утром ты стоишь среди красных скал, днём едешь верхом к водопаду, а вечером сидишь у озера, и над головой столько звёзд, что все замолкают.</p><p>Поэтому собираем небольшую компанию, 6–8 человек, садимся в два внедорожника и едем туда, где красиво. Без гида с флажком и остановок по секундомеру.</p></div>
<div class="pols"><div class="pol"><img src="{img('road', 800)}" alt="Дорога в горах"></div><div class="pol"><img src="{img('group', 800)}" alt="Наша группа в горах" style="object-position:50% 0"></div><button class="pol" type="button" data-video="../assets/social/together.mp4" data-wide aria-label="Смотреть видео: А давайте вместе?"><img src="i/together.webp" alt=""><span class="s">А давайте вместе?</span></button></div></section>
<section class="w" id="tours"><h2>Выбирайте тур</h2><div class="pick">{cards}</div><p class="tip">Нажмите на интересующий вас тур — его программа откроется ниже.</p></section>
<section class="prog" id="program">{bars}</section>
<section class="autos"><div><p class="k">Два внедорожника на всю компанию</p><h2>Кто сегодня штурман?</h2><p>Рюкзаки в багажник, воду под руку, музыку погромче. Едем на двух внедорожниках: они заберутся туда, куда большой автобус не пустят.</p><p>За окном то красные каньоны, то снежные вершины, то табун прямо на дороге. Увидели красивое место и остановились. А на привалах меняемся местами, чтобы успеть поболтать со всеми.</p><span class="s">Чур, я у окна!</span></div>{ART}</section>
<section class="dark" id="video"><h2 class="c">Как это было</h2><div class="ars"><button class="ar" type="button" data-go="-1" aria-label="Предыдущие видео" disabled></button><button class="ar" type="button" data-go="1" aria-label="Следующие видео"></button></div><div class="reels">{reels}</div>
<div class="w"><a class="ig" href="https://www.instagram.com/voyz_travel/" target="_blank" rel="noopener"><span class="fan" aria-hidden="true"><img src="i/insta-1.webp" alt="" loading="lazy"><img src="i/insta-2.webp" alt="" loading="lazy"><img src="i/insta-3.webp" alt="" loading="lazy"></span><span><b>Больше видео с&nbsp;наших туров в&nbsp;инстаграме</b><span class="s">Загляни, там красиво!</span></span><span class="btn">@voyz_travel</span></a></div>
<div id="reviews"><h2 class="c with">Отзывы</h2><div class="ars"><button class="ar" type="button" data-go="-1" aria-label="Предыдущие отзывы" disabled></button><button class="ar" type="button" data-go="1" aria-label="Следующие отзывы"></button></div><div class="reels revs">{revs}</div></div>
<h2 class="c with">С вами в дороге</h2><div class="w team"><div class="guide"><div class="g"><img src="i/pavel.webp" alt="Павел Локтионов" loading="lazy"></div><div><h3>Павел Локтионов</h3><p>Сооснователь VOYZ Travel, опытный путешественник, организатор и гид. За плечами — годы организации авторских путешествий, десятки маршрутов и большой опыт работы с группами на Алтае и в Кыргызстане. Сам водит джип-туры и знает, где находятся самые впечатляющие виды.</p></div></div>
<div class="guide two"><div class="g"><img src="i/alexandr.webp" alt="Александр Волгин" loading="lazy"></div><div><h3>Александр Волгин</h3><p>Сооснователь VOYZ Travel, опытный путешественник и гид. Организовал и провёл множество путешествий по Алтаю и Кыргызстану, не раз сопровождая группы по горным маршрутам. Родился в Кыргызстане и знает его не по картам: от горных троп до мест, скрытых от большинства туристов.</p></div></div></div></section>
<section class="price" id="price"><div class="w"><h2 class="c">Сколько стоит</h2>{sw}{tick}<div class="go c">{HILLS}{YURT}<h2>Поедете с нами?</h2><button class="btn" type="button" data-form>Хочу в тур</button><p>Оставьте контакт, и мы свяжемся с вами.</p></div></div></section></main>
<footer><div class="w"><img src="logo.svg" alt="VOYZ" width="110" height="15"><span>{' · '.join(H(x) for x in COMPANY[lang][:2])}</span><a href="{'' if lang == 'ru' else 'en/'}privacy/">Политика конфиденциальности</a></div></footer>
<dialog id="form" aria-label="Заявка"><form><button class="x" type="button" aria-label="Закрыть">×</button><h2>Хочу в тур</h2><label>Тур<select name="tour" id="ft">{''.join(f'<option>{H(t["name"])}</option>' for t in TOURS)}</select></label><div class="two"><label>Когда<select name="month" id="fm"></select></label><label>Сколько вас<select name="people" id="fp">{''.join(f'<option>{i}</option>' for i in range(1, 9))}</select></label></div>
<label>Имя<input name="name" id="fn" maxlength="100" autocomplete="name" required></label><label>Telegram или телефон<input name="contact" id="fc" maxlength="200" required></label><label class="ck"><input type="checkbox" name="consent" id="fk" required><span>Согласен на обработку персональных данных и с <a href="{'' if lang == 'ru' else 'en/'}privacy/" target="_blank">политикой конфиденциальности</a></span></label><button class="btn" type="submit">Отправить заявку</button><p class="ok" role="status" hidden>Заявка отправлена! Скоро свяжемся с вами.</p><p class="bad" role="alert" hidden>Не получилось отправить. Попробуйте ещё раз или напишите нам в <a href="https://www.instagram.com/voyz_travel/" target="_blank" rel="noopener">Instagram</a></p></form></dialog>
<dialog id="vid" aria-label="Видео"><button class="x" type="button" aria-label="Закрыть">×</button><video controls playsinline loop></video></dialog>
<script type="application/json" id="data">{data}</script><script src="app.js?v={VER}"></script></body></html>'''
    save('', doc, lang)

def privacy(lang):
    text = lambda x: H(x).replace('info@voyz.travel', '<a href="mailto:info@voyz.travel">info@voyz.travel</a>')
    # шрифты этой страницы лежат на нашем сервере, Google Fonts она не загружает
    part = lambda x: '<ul>' + ''.join(f'<li>{text(i)}</li>' for i in x if 'Google Fonts' not in i) + '</ul>' if isinstance(x, list) else f'<p>{text(x)}</p>'
    body = ''.join(f'<h2>{H(s[lang][0])}</h2>' + ''.join(part(x) for x in s[lang][1]) for s in PRIVACY['sections'])
    root = './' if lang == 'ru' else 'en/'
    save('privacy/', head('Политика конфиденциальности — VOYZ Travel', 'Какие данные мы получаем, зачем они нужны, сколько хранятся и как их удалить.', 'privacy/', lang) + f'''<body><header class="ph0"><div class="w top"><a href="{root}"><img src="logo.svg" alt="VOYZ" width="130" height="17"></a>{switch(lang, 'privacy/')}</div></header>
<main class="w doc"><h1>Политика конфиденциальности</h1><p class="k">{PRIVACY['updated'][lang]}</p>{body}<a class="btn" href="{root}">На главную</a></main></body></html>''', lang)

EN_LIST = copy.deepcopy(TOURS)
for t in EN_LIST:
    e = EN_TOURS[t['slug']]; assert len(e['days']) == len(t['days'])
    t.update(name=e['name'], script=e['script'], card=e['card'])
    t['p'].update(when=[EN[w] for w in t['p']['when']], price=EN[t['p']['price']])
    t['days'] = [[n, route, d[2], d[3], text, note, *d[6:]] for d, (n, route, text, note) in zip(t['days'], e['days'])]
home(TOURS, 'ru'); home(EN_LIST, 'en'); privacy('ru'); privacy('en')
links = ''.join(f'<url><loc>{SITE}{u}</loc></url>' for u in ('', 'en/', 'privacy/', 'en/privacy/'))
open(OUT + '/sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + links + '</urlset>\n')
