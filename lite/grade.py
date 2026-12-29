"""Единый вид фотографий сайта по образцу Александра (29.12.2026): чистый контраст, настоящий чёрный, белые облака и снег, глубокие спокойные цвета.
Его слова: «должно быть дорого, богато, не должно дешевить», синевы немного меньше. Не подходит: дымка и затемнённые кадры, кислотная яркость.
Яркость кадра остаётся как в исходнике, лица не меняются. Исходники не трогаем: обработка идёт при сборке, снять её с кадра можно силой 0 в POWER.
Нужны numpy и opencv-python-headless."""
import cv2
import numpy as np
from PIL import Image

# Сила обработки. 0: кадр не меняется. Сам образец и снимки из той же съёмки уже такие, портретам хватает меньшей силы.
DEFAULT = 1.0
POWER = {'alakul': 0, 'cover_grand': 0, 'pavel': .3, 'alexandr': .8, 'eagle': .85, 'song_sunset': .7}

# Контраст руками там, где светлая дымка есть в самом снимке. Остальным он считается по разбросу яркости.
CONTRAST = {'home-kelsuu': 1.6, 'kalmak': 1.3, 'altyn': 1, 'altyn_horse': 1, 'song_yurts': 1, 'insta-1': 1, 'kelsuu': .8, 'yurt_build': 1}

# Насыщенность для кадров с заметным посторонним оттенком.
CALM = {'reel-mountain-gorge': .62, 'reel-mountain-panorama': .85, 'home-kelsuu': .9}

def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def around(h, center, width):
    """Насколько оттенок близок к center (градусы Lab), от 0 до 1."""
    d = np.abs((h - center + 180) % 360 - 180)
    return 1 - smooth(d, width * .5, width)

def base_layer(L, r):
    """Крупные пятна света без ореолов по контурам (guided filter)."""
    box = lambda x: cv2.blur(x, (2 * r + 1, 2 * r + 1), borderType=cv2.BORDER_REFLECT)
    m, eps = box(L), 60.
    a = (box(L * L) - m * m); a = a / (a + eps)
    return box(a) * L + box(m - a * m)

def grade(im, key):
    k = POWER.get(key, DEFAULT)
    if not k: return im
    rgb = np.asarray(im.convert('RGB'), np.float32) / 255
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    C, h = np.hypot(a, b), np.degrees(np.arctan2(b, a)) % 360

    # дымка: растягиваем кадр до настоящего чёрного и чистого белого, но не дальше, чем позволяет сам снимок
    lo, hi = np.percentile(L, .5), np.percentile(L, 99.5)
    lo, hi = min(lo, 14) * .8, max(hi, 90)
    x = np.clip((L - lo) / (hi - lo), 0, 1.02)

    # контраст вокруг середины кадра и чёткая фактура без ореолов
    base = base_layer(x * 100, max(4, round(max(L.shape) * .02))) / 100; detail = x - base
    mid = float(np.clip(np.median(base), .3, .65))
    c = CONTRAST.get(key) or float(np.clip((31 - L.std()) / 12, .3, 1))          # контрастным кадрам добавляем меньше, чтобы не терять тени и света
    curve = lambda v: np.where(v < mid, mid * (np.clip(v, 0, 1) / mid) ** (1 + .24 * c), 1 - (1 - mid) * (np.clip(1 - v, 0, 1) / (1 - mid)) ** (1 + .20 * c))
    water = around(h, 190, 50) * smooth(C, 12, 24)
    skin = around(h, 52, 34) * smooth(C, 8, 16) * (1 - smooth(C, 32, 48))
    y = curve(base) + detail * (1 + (.12 + .2 * c) * (1 - skin))
    for _ in range(4):                                       # средняя яркость как в исходнике
        gap = float(L.mean() / 100 - np.clip(y, 0, 1).mean())
        y = y + gap * 4 * np.clip(y, 0, 1) * (1 - np.clip(y, 0, 1))
    blue, green = around(h, 262, 62) * smooth(C, 6, 18), around(h, 122, 40) * smooth(C, 25, 55)
    nl = np.clip(y * 98 - 5 * water - 5 * green * smooth(L, 45, 75), 0, 98)

    # цвет: сочный, но без кислотной зелени и рыжины; синее чуть уходит в бирюзу, кожа не меняется
    warm = around(h, 62, 46) * smooth(C, 34, 58)
    gain = 1.04 - .16 * green - .14 * warm - .22 * blue - .03 * water   # синевы меньше: просьба Александра 29.12
    gain = gain * (1 - skin) + skin
    rich = C * gain                                          # дорогой вид: глубокие спокойные цвета, без кислотных пятен
    rich = np.where(rich > 30, 30 + (rich - 30) * (1 - .38 * (1 - skin)), rich)
    turn = -8 * blue + 6 * green + 10 * water
    rich = rich * (1 - (1 - CALM.get(key, 1)) * (1 - around(h, 70, 60)))
    na, nb = rich * np.cos(np.radians(h + turn)), rich * np.sin(np.radians(h + turn))
    calm = (1 - smooth(C, 8, 24)) * (1 - skin)               # камень, облака и тени без синего налёта
    nb = nb + calm * .4 * np.clip(-nb, 0, 12)

    out = np.stack([L + (nl - L) * k, a + (na - a) * k, b + (nb - b) * k], -1).astype(np.float32)
    out = np.clip(cv2.cvtColor(out, cv2.COLOR_LAB2RGB), 0, 1)
    return Image.fromarray((out * 255 + .5).astype(np.uint8))
