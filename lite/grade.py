"""Единый вид фотографий сайта по образцу Александра (29.12.2026): сильный чистый контраст, настоящий чёрный, яркие облака и снег,
сочная бирюзовая вода и синее небо, живая зелень. Гамма общая: посторонний оттенок снимка убирается, небо, вода и трава сводятся к одним тонам.
Не темнить и не приглушать: такой вариант он отклонил («дымка, слишком затемнённые»), потом попросил ещё ярче и контрастнее.
Меняются только свет, контраст и цвет. Исходники не трогаем: обработка идёт при сборке, снять её с кадра можно силой 0 в POWER.
Нужны numpy и opencv-python-headless."""
import cv2
import numpy as np
from PIL import Image

# Сила обработки, 0: кадр не меняется. Сам образец и снимки из той же съёмки уже контрастные, портретам хватает меньшей силы.
DEFAULT = 1.0
POWER = {'reel-you-and-me': .7, 'alakul': .35, 'cover_grand': .35, 'pavel': .4, 'alexandr': .75, 'eagle': .85, 'song_sunset': .8}
# Множитель контраста для отдельных кадров.
CONTRAST = {'home-kelsuu': 1.5, 'cover_own': .7, 'reel-you-and-me': .8}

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

def neutral(L, a, b, C):
    """Посторонний оттенок кадра: средний цвет почти серых светлых мест (облака, снег, камень)."""
    m = (C < 16) & (L > np.percentile(L, 55)) & (L < 97)
    return (float(a[m].mean()), float(b[m].mean())) if m.mean() > .04 else (0., 0.)

def grade(im, key):
    k = POWER.get(key, DEFAULT)
    if not k: return im
    rgb = np.asarray(im.convert('RGB'), np.float32) / 255
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)
    L, a0, b0 = lab[..., 0], lab[..., 1], lab[..., 2]

    # единая гамма: облака и снег должны быть белыми во всех кадрах
    da, db = neutral(L, a0, b0, np.hypot(a0, b0))
    part = .65 * smooth(L, 15, 60)
    part = part * (1 - .8 * around(np.degrees(np.arctan2(b0, a0)) % 360, 118, 50) * smooth(np.hypot(a0, b0), 14, 30))   # траву не бледним
    a, b = a0 - np.clip(da, -4, 6) * part, b0 - np.clip(db + 1.5, -9, 9) * part
    C, h = np.hypot(a, b), np.degrees(np.arctan2(b, a)) % 360
    sky, water = around(h, 262, 56) * smooth(C, 7, 20), around(h, 196, 48) * smooth(C, 12, 24)
    green, warm = around(h, 118, 40) * smooth(C, 14, 34), around(h, 60, 44) * smooth(C, 30, 52)
    skin = around(h, 52, 34) * smooth(C, 8, 16) * (1 - smooth(C, 32, 48))

    # дымка: растягиваем кадр до настоящего чёрного и чистого белого
    lo, hi = np.percentile(L, .5), np.percentile(L, 99.6)
    lo, hi = min(lo, 16) * .9, max(hi, 86)
    x = np.clip((L - lo) / (hi - lo), 0, 1.02)

    # контраст вокруг середины кадра и фактура в двух масштабах, без ореолов
    size = max(L.shape)
    base = base_layer(x * 100, max(4, round(size * .025))) / 100; detail = x - base
    mid = float(np.clip(np.median(base), .32, .62))
    # контрастным кадрам добавляем меньше, чтобы не терять тени и света
    c = float(np.clip((36 - L.std()) / 13, .45, 1.1)) * CONTRAST.get(key, 1)
    curve = lambda v: np.where(v < mid, mid * (np.clip(v, 0, 1) / mid) ** (1 + .40 * c), 1 - (1 - mid) * (np.clip(1 - v, 0, 1) / (1 - mid)) ** (1 + .38 * c))
    y = curve(base) + detail * (1 + (.2 + .3 * c) * (1 - .85 * skin))
    want = float(L.mean()) / 100 + .018       # чуть светлее исходника
    for _ in range(5):
        v = np.clip(y, 0, 1); y = y + (want - float(v.mean())) * 4 * v * (1 - v)
    y = np.where(y > .9, .9 + .1 * np.tanh((y - .9) / .1), y)            # облака и снег не выгорают в ровное пятно
    y = np.where(y < .05, .05 * np.exp((y - .05) / .05), y)              # в чёрном остаются складки одежды
    nl = np.clip(y * 100 - 5 * sky * smooth(L, 35, 70) - 4 * water - 3 * green * smooth(L, 50, 75), 0, 99.5)

    # цвет: сочнее там, где он бледный, без кислотной зелени; кожа почти не меняется
    vivid = 1 + .30 * (1 - smooth(C, 18, 60))
    gain = vivid + .10 * sky + .14 * water - .10 * green * smooth(C, 45, 70) - .10 * warm
    gain = gain * (1 - skin) + 1.05 * skin
    aim = lambda t, w, f: f * w * ((t - h + 180) % 360 - 180)             # подтягиваем оттенок к общему
    turn = np.clip(aim(250, sky, .45) + aim(205, water, .35) + aim(122, green, .3), -18, 18)
    na, nb = C * gain * np.cos(np.radians(h + turn)), C * gain * np.sin(np.radians(h + turn))

    out = np.stack([L + (nl - L) * k, a0 + (na - a0) * k, b0 + (nb - b0) * k], -1).astype(np.float32)
    out = np.clip(cv2.cvtColor(out, cv2.COLOR_LAB2RGB), 0, 1)
    soft = cv2.GaussianBlur(out, (0, 0), .8)                              # лёгкая резкость под размер на сайте
    out = np.clip(out + (out - soft) * .35 * k, 0, 1)
    return Image.fromarray((out * 255 + .5).astype(np.uint8))
