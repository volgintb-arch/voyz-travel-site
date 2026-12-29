"""Единый вид фотографий сайта. Слова Александра от 29.12.2026: дорого, богато, без дымки, не темнить, синевы немного меньше,
и главное: контраст не должен портить качество. Поэтому обработка лёгкая: один плавный тон на весь кадр и спокойные цвета.
Усиления местного контраста и резкости нет нарочно: они дают шум, грубые грани и кромки у гор.
Меняются только свет и цвет. Исходники не трогаем: обработка идёт при сборке, снять её с кадра можно силой 0 в POWER.
Нужны numpy и opencv-python-headless."""
import cv2
import numpy as np
from PIL import Image

# Сила обработки, 0: кадр не меняется. Образец и снимки из той же съёмки уже такие.
DEFAULT = 1.0
POWER = {'alakul': 0, 'cover_grand': 0, 'pavel': 0, 'alexandr': .6, 'song_sunset': .5}
# Снимкам, где светлая дымка есть в самом кадре, контраста нужно больше остальных.
CONTRAST = {'home-kelsuu': 1.7, 'kalmak': 1.7, 'reel-ala-kul': 1.6, 'aksai_dusk': 1.4, 'kemin': 1.5, 'road': 1.5, 'reel-this-land': 1.4, 'kel_sit': 1.3}

def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def around(h, center, width):
    """Насколько оттенок близок к center (градусы Lab), от 0 до 1."""
    return 1 - smooth(np.abs((h - center + 180) % 360 - 180), width * .5, width)

def grade(im, key):
    k = POWER.get(key, DEFAULT)
    if not k: return im
    lab = cv2.cvtColor(np.asarray(im.convert('RGB'), np.float32) / 255, cv2.COLOR_RGB2LAB)
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    # оттенок определяем по сглаженному цвету: так зерно и следы сжатия не становятся заметнее
    r = max(L.shape) / 400
    sa, sb = cv2.GaussianBlur(a, (0, 0), r), cv2.GaussianBlur(b, (0, 0), r)
    C, h = np.hypot(sa, sb), np.degrees(np.arctan2(sb, sa)) % 360

    # свет: дымку снимаем наполовину, затем мягкая кривая; средняя яркость как в исходнике
    lo, hi = np.percentile(L, .3) * .6, max(np.percentile(L, 99.7), 92)
    x = np.clip((L - lo) / (hi - lo), 0, 1)
    c, mid = .13 * CONTRAST.get(key, 1), float(np.clip(np.median(x), .35, .6))
    curve = lambda v: np.where(v < mid, mid * (np.clip(v, 0, 1) / mid) ** (1 + c), 1 - (1 - mid) * (np.clip(1 - v, 0, 1) / (1 - mid)) ** (1 + c))
    y, want = curve(x), float(L.mean()) / 100
    for _ in range(4): y = y + (want - float(y.mean())) * 4 * y * (1 - y)
    nl = np.clip(y, 0, 1) * 99

    # цвет: спокойнее самые кричащие тона (трава, бирюза, рыжина) и немного меньше синевы
    blue, green = around(h, 262, 62) * smooth(C, 5, 18), around(h, 118, 42) * smooth(C, 20, 50)
    warm, skin = around(h, 60, 46) * smooth(C, 36, 60), around(h, 52, 34) * smooth(C, 8, 16) * (1 - smooth(C, 32, 48))
    gain = 1 - .16 * blue - .16 * green - .10 * warm - .12 * around(h, 190, 50) * smooth(C, 25, 50)
    gain = gain * (1 - skin) + skin
    turn = np.radians(-5 * blue + 5 * green)
    na, nb = gain * (a * np.cos(turn) - b * np.sin(turn)), gain * (a * np.sin(turn) + b * np.cos(turn))
    nb = nb - .3 * np.clip(sb, -10, 0) * (1 - smooth(C, 8, 24))  # камень, облака и тени без синего налёта

    out = np.stack([L + (nl - L) * k, a + (na - a) * k, b + (nb - b) * k], -1).astype(np.float32)
    out = np.clip(cv2.cvtColor(out, cv2.COLOR_LAB2RGB), 0, 1) * 255
    out += np.random.default_rng(1).uniform(-.5, .5, out.shape[:2] + (1,))  # без ступенек на небе
    return Image.fromarray(np.clip(out + .5, 0, 255).astype(np.uint8))
