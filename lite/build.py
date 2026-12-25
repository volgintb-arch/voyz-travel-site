"""Пробный короткий вариант сайта: одна страница, три тура.  python lite/build.py new
Страница открывается по адресу /new/ рядом с основным сайтом, видео берёт из assets/social.
Цены и даты берутся из data/season2027.json, тексты дней из lite/tours.json."""
import html, json, os, shutil, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); OUT = sys.argv[1]
H = html.escape
def load(p): return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))
TOURS, SEASON, COMPANY = load('lite/tours.json'), load('data/season2027.json'), load('data/company.json')['ru']
for t in TOURS: t['p'] = next(p for p in SEASON['programs'] if p.get('slug') == t['slug'])
os.makedirs(OUT + '/i', exist_ok=True); os.makedirs(OUT + '/f', exist_ok=True)
def img(k, w=1100):
    n = 'i/%s-%d.webp' % (k, w)
    if not os.path.exists(OUT + '/' + n):
        im = Image.open('%s/assets/img/%s-l.webp' % (ROOT, k)).convert('RGB'); im.thumbnail((w, w * 2)); im.save(OUT + '/' + n, quality=80)
    return n
for f in ('home-kelsuu-1920', 'home-kelsuu-mobile'): shutil.copy('%s/assets/img/%s.webp' % (ROOT, f), OUT + '/i/')
for f in os.listdir(HERE + '/fonts'): shutil.copy('%s/fonts/%s' % (HERE, f), OUT + '/f/')
for f in ('style.css', 'app.js'): shutil.copy('%s/%s' % (HERE, f), OUT)
shutil.copy(HERE + '/pavel.webp', OUT + '/i/'); shutil.copy(ROOT + '/assets/logo.svg', OUT)
REELS = [('aerial-canyons', 'С высоты!'), ('mountain-gorge', 'К водопадам'), ('issyk-kul', 'Прыгаем?'), ('horse-river', 'Верхом через реку'), ('mountain-panorama', 'Вот это вид!')]

TOP = ' style="object-position:50% 0"'
def day(t, i, d):
    name, route, a, small, text, note, *kind = d
    ph = ''.join(f'<div class="b"><img src="{img(k, 520)}" alt="" loading="lazy"{TOP if k == "song_riders" else ""}></div>' for k in small)
    return f'''<article class="day {' '.join(kind)}" id="{t['slug']}-{i}"><div><div class="ph n{len(small)}"><div class="a"><img src="{img(a)}" alt="{H(route)}" loading="lazy"></div>{ph}<span class="s">{H(note)}</span></div>
<div><p class="k">День {i} &nbsp;/&nbsp; {H(route)}</p><h3>{H(name)}</h3>{''.join(f'<p class="t">{H(x)}</p>' for x in text.split(chr(10) * 2))}</div></div></article>'''
def tab(t, i): return f'<a href="#{t["slug"]}-{i}" aria-label="День {i}"><b><span>День </span>{i}</b></a>'
def car(color): return f'<svg class="car" viewBox="-24 -17 48 34" width="48" height="34" aria-hidden="true"><path d="M-15-12h8M7-12h8M-15 12h8M7 12h8" stroke="#101416" stroke-width="5" stroke-linecap="round"/><rect x="-21" y="-11" width="42" height="22" rx="7" fill="{color}" stroke="#101416" stroke-width="2.5"/><rect x="-10" y="-8" width="15" height="16" rx="3" fill="#101416"/></svg>'
SUN = '<svg class="sun" viewBox="0 0 100 100" fill="none" stroke="#d4ff00" stroke-width="5" stroke-linecap="round" aria-hidden="true"><path d="M50 31c12-1 20 8 19 19s-9 20-20 19-19-9-18-20 8-17 19-18M50 6v11M80 18l-7 9M95 48l-12 1M83 80l-8-8M52 95l-1-12M20 82l8-9M5 52l12-1M17 20l9 8"/></svg>'
def jeep(x, y, c, k):  # рисованный внедорожник, вид сбоку
    wheel = lambda cx: f'<circle cx="{cx}" cy="150" r="33" fill="#101416"/><circle cx="{cx}" cy="150" r="15" fill="#e9eeec"/><circle cx="{cx}" cy="150" r="5" fill="#101416"/>'
    return f'''<g transform="translate({x} {y}) scale({k})"><path d="M70 22h170l6-10H64z" fill="#101416"/><rect x="92" y="-14" width="58" height="26" rx="6" fill="#ff7a45"/><rect x="156" y="-8" width="66" height="20" rx="6" fill="#3aa6b9"/>
<path d="M14 92 36 78 66 30q5-8 15-8h148q12 0 19 9l33 45 61 9q17 3 17 19v32q0 12-12 12H22q-12 0-12-12v-32q0-9 4-12z" fill="{c}" stroke="#101416" stroke-width="6" stroke-linejoin="round"/><path d="M62 76 84 40h62v36zM160 40h62l27 36h-89z" fill="#101416"/><path d="M153 82v62M10 116h40M322 112h34" stroke="#101416" stroke-width="5" stroke-linecap="round"/><rect x="336" y="94" width="20" height="13" rx="5" fill="#fff" stroke="#101416" stroke-width="4"/><path d="M172 96h18" stroke="#101416" stroke-width="6" stroke-linecap="round"/>{wheel(82)}{wheel(284)}</g>'''
ART = f'''<svg viewBox="0 0 620 400" role="img" aria-label="Два внедорожника на горной дороге"><circle cx="452" cy="104" r="62" fill="#d4ff00"/><g stroke="#101416" stroke-width="5" stroke-linecap="round"><path d="M452 22V4M514 44l13-13M538 104h20M390 44l-13-13M366 104h-20"/></g><path d="M0 262 110 120l60 66 84-116 116 150 62-62 96 88 92 60v90H0z" fill="#3aa6b9"/><path d="m110 120 34 38-30 14-22-10-22 10zM254 70l38 49-32 20-22-14-30 12z" fill="#fff"/><path d="M0 300q160-70 330-26t290-10v136H0z" fill="#ff9a62"/><path d="M0 366q150-34 310-16t310-22v72H0z" fill="#f4d9b4"/><path d="M20 392q280-24 580-20" fill="none" stroke="#101416" stroke-width="4" stroke-dasharray="4 14" stroke-linecap="round"/>{jeep(18, 236, '#fff', .74)}{jeep(318, 218, '#d4ff00', .8)}</svg>'''
cards = ''.join(f'''<button class="pc" type="button" data-pick="{t['slug']}" aria-pressed="false"><img src="{img(t['img'])}" alt=""><i>{t['p']['days']}</i><b>{H(t['name'])}</b><span>{H(t['card'])}</span><em>{H(t['p']['price'])} за человека</em></button>''' for t in TOURS)
bars = ''.join(f'''<div class="bar" data-t="{t['slug']}"><h2>{H(t['name'])}</h2><p class="k">{t['p']['days']} из Бишкека</p></div><nav class="tabs" data-t="{t['slug']}" aria-label="Дни тура">{''.join(tab(t, i) for i in range(1, len(t['days']) + 1))}</nav>
<div class="days" data-t="{t['slug']}"><svg aria-hidden="true"><path class="r"/></svg>{car("#d4ff00")}{car("#fff")}{''.join(day(t, i + 1, d) for i, d in enumerate(t['days']))}</div>''' for t in TOURS)
reels = ''.join(f'<button class="reel" type="button" data-video="../assets/social/{r}.mp4" aria-label="Смотреть видео: {H(n)}"><img src="../assets/social/{r}.jpg" alt="" loading="lazy"><span class="s">{H(n)}</span></button>' for r, n in REELS)
sw = '<div class="sw" role="group" aria-label="Тур">' + ''.join(f'<button type="button" data-pick="{t["slug"]}" aria-pressed="false">{H(t["name"])}</button>' for t in TOURS) + '</div>'
tick = ''.join(f'''<div class="tk" data-t="{t['slug']}"><div class="n"><div><p class="k">{H(t['name'])}</p><strong>{H(t['p']['price'])}</strong><p>за человека · {t['p']['days']} · группа 6–8 человек</p></div><span class="s">{H(t['script'])}</span></div>
<div class="i"><div><h4>Что входит</h4><ul><li>Два внедорожника на группу</li><li>Все ночёвки на маршруте</li><li>Ночь в Бишкеке перед стартом</li><li>Завтраки</li></ul><p style="margin-top:16px;font-size:15px">Обеды и ужины оплачиваются на месте.</p></div>
<div><h4>Когда едем в 2027</h4><div class="dt">{''.join(f'<button type="button" data-form data-date="{H(w)}">{H(w)}</button>' for w in t['p']['when'])}</div></div></div></div>''' for t in TOURS)
data = json.dumps([{'slug': t['slug'], 'name': t['name'], 'when': t['p']['when']} for t in TOURS], ensure_ascii=False)
doc = f'''<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><title>Кыргызстан: пробный вариант сайта</title>
<meta name="claude:search" content="Пробный вариант сайта туров на внедорожниках по Кыргызстану: одна страница, выбор из трёх туров, программа по дням с фотографиями, цена и даты. Крупные заголовки, рукописные подписи, лаймовый цвет.">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><link rel="stylesheet" href="style.css"></head><body>
<header class="hero"><picture><source media="(max-width:700px)" srcset="i/home-kelsuu-mobile.webp"><img src="i/home-kelsuu-1920.webp" alt="Озеро Кель-Суу между скалами" fetchpriority="high"></picture>
<div class="w top"><img src="logo.svg" alt="VOYZ" width="130" height="17"><nav aria-label="Меню"><a href="#tours">Туры</a><a href="#program">Программа</a><a href="#video">Видео</a><a href="#price">Стоимость</a></nav></div>
<div class="w mid"><p class="k">Май — октябрь 2027<span class="dot"></span>7 или 8 дней</p><h1>Кыргызстан</h1><span class="s">Едем в горы!</span>{SUN}</div>
<div class="w bot"><span>Старт и финиш: Бишкек</span><a href="#tours">Листай вниз ↓</a><span>На внедорожниках, 6–8 человек</span></div></header>
<main><section class="w intro"><div><h2>Туда, куда не&nbsp;доезжает автобус</h2><p>Мы сами любим Кыргызстан за то, что он всё время меняется. Утром ты стоишь среди красных скал, днём едешь верхом к водопаду, а вечером сидишь у озера, и над головой столько звёзд, что все замолкают.</p><p>Поэтому собираем небольшую компанию, 6–8 человек, садимся в два внедорожника и едем туда, где красиво. Без гида с флажком и остановок по секундомеру.</p></div>
<div class="pols"><div class="pol"><img src="{img('road', 800)}" alt="Дорога в горах"></div><div class="pol"><img src="{img('group', 800)}" alt="Наша группа в горах" style="object-position:50% 0"><span class="s">А давайте вместе?</span></div></div></section>
<section class="w" id="tours"><h2>Выбирайте тур</h2><div class="pick">{cards}</div></section>
<section class="prog" id="program">{bars}</section>
<section class="autos"><div><p class="k">Два внедорожника на всю компанию</p><h2>Кто сегодня штурман?</h2><p>Рюкзаки в багажник, воду под руку, музыку погромче. Едем на двух внедорожниках: они заберутся туда, куда большой автобус не пустят.</p><p>За окном то красные каньоны, то снежные вершины, то табун прямо на дороге. Увидели красивое место и остановились. А на привалах меняемся местами, чтобы успеть поболтать со всеми.</p><span class="s">Чур, я у окна!</span></div>{ART}</section>
<section class="dark" id="video"><h2 class="c">Как это было</h2><div class="reels">{reels}</div>
<div class="w guide"><div class="g"><img src="i/pavel.webp" alt="Павел Локтионов" loading="lazy"></div><div><p class="k">С вами в дороге</p><h2>Павел Локтионов</h2><p>Основатель VOYZ Travel. Сам водит джип-туры по Кыргызстану и любит, когда за поворотом открывается такой вид, что вся машина хором просит остановиться.</p><a href="https://www.instagram.com/voyz_travel/" target="_blank" rel="noopener">@voyz_travel</a></div></div></section>
<section class="price" id="price"><div class="w"><h2 class="c">Сколько стоит</h2>{sw}{tick}<div class="go c"><h2>Поедете с нами?</h2><button class="btn" type="button" data-form>Хочу в тур</button><p>Оставьте контакт, и мы свяжемся с вами.</p></div></div></section></main>
<footer><div class="w"><img src="logo.svg" alt="VOYZ" width="110" height="15"><span>{' · '.join(H(x) for x in COMPANY)}</span><a href="../privacy/">Политика конфиденциальности</a></div></footer>
<dialog id="form" aria-label="Заявка"><form><button class="x" type="button" aria-label="Закрыть">×</button><h2>Хочу в тур</h2><label>Тур<select name="tour" id="ft">{''.join(f'<option>{H(t["name"])}</option>' for t in TOURS)}</select></label><div class="two"><label>Когда<select name="month" id="fm"></select></label><label>Сколько вас<select name="people" id="fp">{''.join(f'<option>{i}</option>' for i in range(1, 9))}</select></label></div>
<label>Имя<input name="name" id="fn" autocomplete="name" required></label><label>Telegram или телефон<input name="contact" id="fc" required></label><label class="ck"><input type="checkbox" id="fk" required><span>Согласен на обработку персональных данных</span></label><button class="btn" type="submit">Отправить</button><p class="ok" hidden>Это пробный вариант, заявка не отправлена. На рабочем сайте она придёт в Telegram.</p></form></dialog>
<dialog id="vid" aria-label="Видео"><button class="x" type="button" aria-label="Закрыть">×</button><video controls playsinline loop></video></dialog>
<script type="application/json" id="data">{data}</script><script src="app.js"></script></body></html>'''
open(OUT + '/index.html', 'w', encoding='utf-8').write(doc); print('готово', len(doc))
