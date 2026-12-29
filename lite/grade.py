"""Единый вид фотографий сайта по образцу Александра (29.12.2026): глубокие тени, проработанное небо, холодные приглушённые цвета.
Меняются только свет, контраст и цвет. Исходники не трогаем: обработка идёт при сборке, снять её с кадра можно силой 0 в POWER.
Нужны numpy и opencv-python-headless."""
import cv2
import numpy as np
from PIL import Image

# Сила обработки. 0: кадр не меняется. Сам образец и снимки из той же съёмки уже такие, портретам хватает меньшей силы.
DEFAULT = 1.0
POWER = {'alakul': 0, 'cover_grand': 0, 'pavel': .25, 'alexandr': .8, 'eagle': .85, 'song_sunset': .8}
# Поправка яркости в единицах L (0-100) там, где общего правила мало.
LIGHT = {'jeti': -5, 'kok': -4, 'cover_own': -4, 'song_sunset': -5, 'reel-everywhere': -2, 'home-kelsuu': -7, 'aksai_b': -4}
MEDIAN = 43        # к этой средней яркости подтягиваются снимки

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

    # свет: общая яркость, плотные тени, приглушённые света, чёткая фактура
    base = base_layer(L, max(4, round(max(L.shape) * .02))); detail = L - base
    med = float(np.median(L)); shift = np.clip((MEDIAN - med) * .6, -11, 3) + LIGHT.get(key, 0)
    x = np.clip(base / 100, 0, 1)
    x = np.clip(x + shift / 100 * 4 * x * (1 - x), 0, 1)
    x = x - .055 * np.sin(2 * np.pi * x) * (x < .5) - .03 * np.sin(2 * np.pi * x) * (x >= .5)
    x = x - .06 * smooth(x, .6, .85) * (1 - smooth(x, .88, 1))
    blue, green = around(h, 262, 62) * smooth(C, 6, 18), around(h, 126, 38) * smooth(C, 8, 25)
    water = around(h, 184, 44) * smooth(C, 14, 26)       # бирюзовая вода: темнее и синее, как на образце
    skin = around(h, 52, 34) * smooth(C, 8, 16) * (1 - smooth(C, 32, 48))
    nl = x * 100 + detail * (1.45 - .45 * skin) - 7 * blue * smooth(L, 40, 75) - 10 * green * smooth(L, 45, 75) - 11 * water
    lo, hi = np.percentile(nl, .4), np.percentile(nl, 99.7)
    lo = min(lo, 8)
    stretch = np.clip(95 / max(hi - lo, 1), .9, 1.04)      # кадры без ярких мест (сумерки, закат) не высветляем
    nl = np.clip((nl - lo) * stretch + 1, 0, 98)

    # цвет: спокойнее в целом, трава и жёлтое сильнее, синее уходит в бирюзу, кожа почти не меняется
    yellow, warm = around(h, 88, 26) * smooth(C, 12, 30), around(h, 58, 46) * smooth(C, 26, 46)
    gain = .84 - .33 * green - .12 * yellow - .17 * warm - .10 * blue - .12 * water
    gain = gain * (1 - skin) + .93 * skin
    turn = -10 * around(h, 268, 50) + 6 * green + 22 * water
    na, nb = C * gain * np.cos(np.radians(h + turn)), C * gain * np.sin(np.radians(h + turn))
    calm = 1 - smooth(C, 10, 40)          # холодок только в нейтральных местах: камень, облака, тени
    na -= 1.2 * calm * (1 - skin); nb -= 3.2 * calm * (1 - skin)

    out = np.stack([L + (nl - L) * k, a + (na - a) * k, b + (nb - b) * k], -1).astype(np.float32)
    out = np.clip(cv2.cvtColor(out, cv2.COLOR_LAB2RGB), 0, 1)
    return Image.fromarray((out * 255 + .5).astype(np.uint8))
