#!/usr/bin/env python3
# Park Empire content generator: deterministic (seeded), injects into template placeholders,
# fits the file to exactly 1,048,576 bytes with extra decor variants + newline tail.
import json, random, sys

SEED = 20250421
TARGET = 1048576
TAIL_MAX = 500

def hx(c): return c.lstrip('#')

def shade(c, f):
    c = c.lstrip('#')
    r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    if f >= 0:
        r = int(r + (255 - r) * f); g = int(g + (255 - g) * f); b = int(b + (255 - b) * f)
    else:
        r = int(r * (1 + f)); g = int(g * (1 + f)); b = int(b * (1 + f))
    return '%02x%02x%02x' % (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))

CHARS = '123456789ABCDEF'
OUTL = '#241505'

class Spr:
    def __init__(self, w, h):
        self.w = w; self.h = h
        self.px = [[0] * w for _ in range(h)]
        self.pal = []; self.pmap = {}
    def c(self, col):
        if not col.startswith('#'): col = '#' + col
        if col in self.pmap: return self.pmap[col]
        if len(self.pal) >= 15:
            best, bd = 1, 10 ** 9
            for i, p in enumerate(self.pal):
                pr, pg, pb = int(p[1:3], 16), int(p[3:5], 16), int(p[5:7], 16)
                nr, ng, nb = int(col[1:3], 16), int(col[3:5], 16), int(col[5:7], 16)
                d = (pr - nr) ** 2 + (pg - ng) ** 2 + (pb - nb) ** 2
                if d < bd: bd, best = d, i + 1
            self.pmap[col] = best
            return best
        self.pal.append(col); self.pmap[col] = len(self.pal)
        return len(self.pal)
    def set(self, x, y, ci):
        if isinstance(ci, str): ci = self.c(ci)
        if 0 <= x < self.w and 0 <= y < self.h: self.px[y][x] = ci
    def get(self, x, y):
        return self.px[y][x] if 0 <= x < self.w and 0 <= y < self.h else 0
    def rect(self, x, y, w, h, ci):
        for j in range(y, y + h):
            for i in range(x, x + w): self.set(i, j, ci)
    def ell(self, cx, cy, rx, ry, ci, fill=True):
        for j in range(cy - ry, cy + ry + 1):
            for i in range(cx - rx, cx + rx + 1):
                d = ((i - cx) / max(0.001, rx)) ** 2 + ((j - cy) / max(0.001, ry)) ** 2
                if d <= 1.0 or (not fill and d <= 1.25): self.set(i, j, ci)
    def line(self, x0, y0, x1, y1, ci, w=1):
        n = max(abs(x1 - x0), abs(y1 - y0)) * 2 + 1
        for k in range(n + 1):
            t = k / n
            x = int(round(x0 + (x1 - x0) * t)); y = int(round(y0 + (y1 - y0) * t))
            for dw in range(w):
                self.set(x + dw, y, ci)
    def outline(self, col=OUTL):
        if col in self.pmap: ci = self.pmap[col]
        elif len(self.pal) < 15: ci = self.c(col)
        else: ci = 1
        snap = []
        for j in range(self.h):
            for i in range(self.w):
                if self.px[j][i]: continue
                if self.get(i - 1, j) or self.get(i + 1, j) or self.get(i, j - 1) or self.get(i, j + 1):
                    snap.append((i, j))
        for i, j in snap: self.px[j][i] = ci
    def to_obj(self):
        rows = []
        for j in range(self.h):
            rows.append(''.join('.' if v == 0 else CHARS[v - 1] for v in self.px[j]))
        return {'p': ','.join(p[1:] if p.startswith('#') else p for p in self.pal), 'r': rows}

def base_plate(s, cx, cy, rx, ry, col):
    sd = s.c(shade(col, -0.55))
    s.ell(cx, cy + 2, rx, ry, sd)
    s.ell(cx, cy, rx, ry, s.c(col))
    s.ell(cx, cy - 1, int(rx * 0.7), int(ry * 0.6), s.c(shade(col, 0.25)))

def top_light(s, x0, y0, w, h, ci):
    for i in range(x0, x0 + w):
        s.set(i, y0, ci)
        s.set(i, y0 + 1, ci)

def cyl25(s, x, y, w, h, col):
    ci = s.c(col); lt = s.c(shade(col, 0.28)); dk = s.c(shade(col, -0.35))
    s.rect(x, y, w, h, ci)
    s.ell(x + w // 2, y, w // 2, max(1, w // 6), lt)
    s.ell(x + w // 2, y + h, w // 2, max(1, w // 6), dk)
    s.rect(x + w - max(1, w // 5), y, max(1, w // 5), h, dk)
    s.rect(x, y, max(1, w // 6), h, lt)

def rect25(s, x, y, w, h, d, col):
    dk = s.c(shade(col, -0.45)); ci = s.c(col)
    s.rect(x + d, y + d, w, h, dk)
    s.rect(x, y, w, h, ci)
    top_light(s, x, y, w, 2, s.c(shade(col, 0.3)))
    for i in range(x, x + w): s.set(i, y + h - 1, dk)
    for j in range(y, y + h): s.set(x + w - 1, j, dk)

def diamond25(s, cx, cy, w, h, col):
    ci = s.c(col); dk = s.c(shade(col, -0.4)); lt = s.c(shade(col, 0.3))
    for j in range(h):
        t = abs(j - h / 2.0) / (h / 2.0)
        ww = int(w / 2 * (1 - t)) 
        if j < h / 2:
            for i in range(cx - ww, cx + ww + 1):
                s.set(i, cy - h // 2 + j, ci if i < cx else dk)
                if j < 2: s.set(i, cy - h // 2 + j, lt)
        else:
            for i in range(cx - ww, cx + ww + 1):
                s.set(i, cy - h // 2 + j, ci)

RIDE_DEFS = [
 ('Карусель', 'klassicheskaya karusel, lyubimaya detmi', 1, 0, 400, 15, 14, 8, .02, 1, 'kid', 'carousel', '#d9503f', '#f2c53d'),
 ('Качели', 'obshchie kacheli na dvoikh', 1, 0, 350, 12, 10, 6, .015, 1, 'kid', 'swing', '#4a90c4', '#f2c53d'),
 ('Горка', 'detskaya gorka s lestnitsej', 2, 1, 500, 18, 20, 10, .03, 2, 'kid', 'slide', '#3f9d4f', '#e8862e'),
 ('Колесо обозрения', 'vid na ves park s vysoty', 2, 0, 900, 30, 24, 4, .025, 2, 'fam', 'ferris', '#4a90c4', '#d9503f'),
 ('Поезд', 'malyj parkovyj poezd', 1, 0, 800, 25, 30, 6, .02, 2, 'fam', 'train', '#3a7d44', '#d9503f'),
 ('Bumpernye mashinki', 'bakepernye mashinki s stolknoveniyami', 3, 1, 700, 22, 12, 8, .04, 2, 'fam', 'bumper', '#c46a2e', '#4a90c4'),
 ('Vagonetka', 'gornaya vagonetka po relsam', 3, 2, 750, 20, 8, 5, .04, 2, 'thr', 'cart', '#8a5a2a', '#f2c53d'),
 ('Bashnya padeniya', 'svobodnoe padenie s vysoty', 4, 3, 1200, 35, 16, 6, .05, 3, 'thr', 'tower', '#6a6f7a', '#d9503f'),
 ('Petlevaya gorka', 'amerikanskie gorki s petlej', 6, 4, 1600, 45, 12, 7, .06, 3, 'thr', 'coaster', '#c43b3b', '#f2c53d'),
 ('Korablik', 'kachayushchijsya korabl', 3, 3, 850, 24, 20, 5, .04, 2, 'thr', 'ship', '#3a6ea5', '#e8e0d0'),
 ('Topor', 'gigantskij mayatnik-topor', 5, 4, 1400, 40, 16, 5, .055, 3, 'thr', 'axe', '#8a8f99', '#d9503f'),
 ('Tir', 'strelba po mishenyam', 1, 0, 300, 10, 6, 4, .02, 1, 'fam', 'shooter', '#7a5230', '#d9503f'),
 ('Dom s privideniyami', 'temnyj dom so strashilkami', 3, 2, 1000, 28, 20, 5, .03, 2, 'scary', 'haunted', '#4a3a5a', '#8fe08f'),
 ('Labirint', 'zelenyj labirint iz kustov', 2, 0, 600, 15, 30, 4, .01, 1, 'fam', 'maze', '#3f8f4f', '#d9c27a'),
 ('Zorb', 'prokat zorb-sharov', 4, 4, 900, 26, 4, 3, .05, 3, 'thr', 'zorb', '#6ac4e0', '#f2f2f2'),
 ('Simulyator', 'dinamicheskij simulyator poletov', 3, 1, 1100, 30, 8, 6, .035, 2, 'fam', 'sim', '#3a4a6a', '#4ad0e0'),
 ('Dropper', 'kapelnitsa s kabinami', 5, 3, 1500, 42, 10, 6, .05, 3, 'thr', 'tower', '#d97a2e', '#4a90c4'),
 ('Kanatka', 'kanatnaya doroga nad parkom', 2, 1, 1300, 32, 24, 3, .03, 2, 'fam', 'ropeway', '#7a6a5a', '#d9503f'),
 ('Gonochnyj trek', 'karting na gonke', 3, 2, 1000, 28, 10, 5, .04, 2, 'thr', 'track', '#b0563a', '#f2c53d'),
 ('Vodnaya gorka', 'gorka s bryzgami i bassejnom', 4, 3, 1250, 30, 24, 8, .045, 3, 'water', 'waterslide', '#2e9dc4', '#f2f2f2'),
 ('Retro-karusel', 'dvuhetazhnaya starinnaya karusel', 2, 1, 700, 18, 16, 6, .025, 1, 'kid', 'retro', '#c49a3a', '#8a3a5a'),
 ('Kosmo-bashnya', 'raketa vyzyvaet vostorg', 5, 2, 1800, 48, 14, 5, .055, 3, 'thr', 'tower', '#c4c9d4', '#d9503f'),
 ('Batut', 'batut dlya pryzhkov', 2, 1, 450, 14, 12, 6, .03, 1, 'kid', 'tramp', '#2e7dc4', '#f2c53d'),
 ('Tir-duel', 'duelnyj tir na dvoikh', 2, 0, 500, 16, 8, 5, .025, 1, 'fam', 'shooter', '#5a4a7a', '#f2c53d'),
 ('Svobodnoe padenie XL', 'sverkhvysokaya bashnya dlya smelchakov', 6, 4, 2200, 55, 20, 7, .06, 4, 'thr', 'tower', '#4a5a7a', '#f2c53d'),
]
RIDE_NAMES_RU = ['Карусель','Качели','Горка','Колесо обозрения','Поезд','Бамперные машинки','Вагонетка','Башня падения','Петлевая горка','Кораблик','Топор','Тир','Дом с привидениями','Лабиринт','Зорб','Симулятор','Дроппер','Канатка','Гоночный трек','Водная горка','Ретро-карусель','Космо-башня','Батут','Тир-дуэль','Свободное падение XL']

def add_queue_fence(s, x, y, w, col='#8a6a3a'):
    ci = s.c(col)
    for i in range(x, x + w, 2):
        s.set(i, y, ci); s.set(i, y - 1, ci)
    for i in range(x, x + w): s.set(i, y + 1, ci)

def draw_ride(arch, tier, main, acc, rnd):
    s = Spr(48, 48)
    gnd = '#7a8a5a'
    base_plate(s, 24, 41, 18, 7, gnd)
    T = tier + 1
    dk = shade(main, -0.35); lt = shade(main, 0.3)
    if arch == 'carousel':
        roof = s.c(main); roofd = s.c(dk)
        cyl25(s, 21, 14, 6, 24, '#b09a7a')
        for k in range(3):
            cyl25(s, 10 + k * 12, 26, 4, 12, '#c4b090')
        s.ell(24, 12, 20 - 2 * (3 - T), 5, roof)
        for i in range(6, 42, 3):
            s.set(i, 12 - int((i - 24) ** 2 / 90), roofd)
        s.rect(4, 10, 40, 2, roofd)
        for k in range(4):
            hx_, hy = 10 + k * 10, 24
            s.rect(hx_, hy, 6, 4, s.c(acc)); s.rect(hx_ + 2, hy - 3, 2, 3, s.c(acc)); s.set(hx_ + 4, hy - 4, s.c('#241505'))
    elif arch == 'swing':
        fr = s.c('#8a6a3a')
        s.line(10, 40, 20, 12, fr, 2); s.line(38, 40, 28, 12, fr, 2); s.line(18, 12, 30, 12, fr, 2)
        for k in range(2):
            x0 = 17 + k * 12
            s.line(x0, 13, x0 - 1 + k * 2, 24 + T, s.c('#5a4a3a'), 1)
            s.rect(x0 - 4 + k * 4, 24 + T, 8, 3, s.c(acc))
    elif arch == 'slide':
        cyl25(s, 12, 16, 6, 22, '#c4b090')
        ch = s.c(main); chd = s.c(dk)
        for k in range(22):
            xx = 16 + k; yy = 40 - k
            s.rect(xx, yy, 4, 3, ch)
            s.rect(xx, yy + 3, 4, 1, chd)
        base_plate(s, 32, 42, 10, 4, shade(gnd, -0.2))
        s.rect(30, 38, 8, 3, s.c(acc))
    elif arch == 'ferris':
        wh = s.c(main); whd = s.c(dk); cb = s.c(acc)
        R = 13 + T
        s.line(20, 41, 24, 24, s.c('#6a6f7a'), 3); s.line(28, 41, 24, 24, s.c('#6a6f7a'), 3)
        s.ell(24, 22, R, R, wh, fill=False)
        for a in range(8):
            x2 = 24 + int(R * (0 if a % 2 else 0.7) * (1 if a < 4 else -1))
            y2 = 22 + int(R * (0.7 if a % 2 else 1.0) * (-1 if a > 3 else 1))
            s.line(24, 22, 24 + int(R * 0.7 * ((a % 4) - 1.5) / 1.5), 22 + int(R * 0.7 * (((a + 2) % 4) - 1.5) / 1.5), whd, 1)
        for k in range(6):
            ang = k * 6.28 / 6
            cx2 = 24 + int(R * 0.95 * (1 if k == 0 else 0.8)); cy2 = 22 + int(R * 0.95 * (0 if k == 3 else 0.6) * (1 if k < 3 else -1))
            cx2 = 24 + int(round(R * 0.9 * (1 if k in (0, 1, 5) else (-1 if k in (2, 3, 4) else 0)) * (0.2 if k in (1, 4) else 1)))
            cy2 = 22 + int(round(R * 0.9 * (1 if k in (1, 2) else (-1 if k in (4, 5) else 0)) * (0.35 if k in (0, 3) else 1)))
            s.rect(cx2 - 3, cy2 - 2, 6, 5, cb)
            s.set(cx2 - 3, cy2 - 2, shade(acc, 0.3))
    elif arch == 'train':
        tr = s.c('#6a5a4a')
        s.rect(4, 38, 40, 3, tr)
        eng = s.c(main); engd = s.c(dk)
        rect25(s, 8, 24, 16, 13, 2, main)
        rect25(s, 26, 28, 12, 9, 2, shade(main, -0.15))
        s.rect(10, 18, 5, 7, s.c(shade(main, 0.2)))
        s.ell(12, 18, 3, 3, s.c('#3a2a14'))
        for k in range(3):
            s.ell(11 + k * 5, 38, 2, 2, s.c('#241505'))
            s.ell(29 + k * 4, 38, 2, 2, s.c('#241505'))
        s.rect(34, 24, 4, 4, s.c(acc))
    elif arch == 'bumper':
        fl = s.c(shade(main, -0.2))
        s.ell(24, 34, 19, 7, s.c('#5a4a3a'))
        s.ell(24, 33, 18, 6, fl)
        for k in range(3):
            cx2 = 12 + k * 12
            rect25(s, cx2, 26, 9, 7, 2, acc if k != 1 else main)
            s.ell(cx2 + 4, 34, 2, 1, s.c('#241505'))
        add_queue_fence(s, 6, 20, 36)
    elif arch == 'cart':
        trh = '#5a4a3a'
        tr = s.c(trh)
        s.line(4, 38, 20, 20, tr, 3); s.line(20, 20, 44, 30, tr, 3)
        s.line(6, 41, 22, 24, s.c(shade(trh, -0.3)), 2)
        rect25(s, 16, 14, 9, 8, 2, main)
        s.rect(18, 12, 5, 3, s.c(acc))
        s.ell(20, 23, 3, 2, s.c('#241505'))
    elif arch == 'tower':
        hh = 22 + T * 5
        tw = s.c('#9aa0ab'); twd = s.c('#5a606a')
        s.rect(22, 42 - hh, 5, hh, tw)
        s.rect(26, 42 - hh, 2, hh, twd)
        for j in range(42 - hh, 40, 5): s.set(24, j, twd)
        gon = s.c(acc)
        s.rect(16, 44 - hh, 17, 6, gon)
        s.rect(16, 44 - hh, 17, 2, s.c(shade(acc, 0.3)))
        if tier >= 1: s.rect(15, 38, 19, 3, s.c(shade(acc, -0.2)))
        s.ell(24, 42, 14, 4, s.c(shade(gnd, -0.3)))
    elif arch == 'coaster':
        tr = s.c(main); trd = s.c(dk)
        s.line(6, 38, 18, 20, tr, 2); s.line(18, 20, 30, 24, tr, 2); s.line(30, 24, 42, 14, tr, 2)
        s.ell(24, 12, 6, 6, tr, fill=False)
        for xx in (10, 16, 26, 36):
            s.line(xx, 40, xx + 2, 28, s.c('#8a8f99'), 2)
        add_queue_fence(s, 6, 42, 36, '#6a6f7a')
    elif arch == 'ship':
        s.line(8, 42, 24, 8, s.c('#8a8f99'), 3); s.line(40, 42, 24, 8, s.c('#8a8f99'), 3)
        s.line(10, 30, 38, 30, s.c('#6a6f7a'), 2)
        bt = s.c(main)
        for k in range(9):
            xx = 12 + k * 3
            yy = 24 + int(4 * (1 - abs(k - 4) / 4.0))
            s.rect(xx, yy, 3, 2, bt)
        s.rect(20, 18, 9, 4, s.c(acc))
    elif arch == 'axe':
        s.line(24, 6, 24, 44, s.c('#6a6f7a'), 3)
        s.line(6, 42, 24, 6, s.c('#8a8f99'), 2); s.line(42, 42, 24, 6, s.c('#8a8f99'), 2)
        sw = s.c(shade(main, -0.2))
        s.line(24, 8, 24, 26, sw, 3)
        s.rect(18, 26, 13, 10, s.c(main))
        s.rect(20, 28, 4, 3, s.c(acc))
    elif arch == 'shooter':
        rect25(s, 10, 18, 28, 20, 3, main)
        s.rect(8, 14, 32, 6, s.c(acc))
        s.rect(8, 12, 32, 2, s.c(shade(acc, -0.3)))
        for k in range(3):
            s.ell(16 + k * 8, 26, 3, 3, s.c('#f2f2f2'))
            s.ell(16 + k * 8, 26, 1, 1, s.c('#d9503f'))
        s.rect(14, 38, 20, 3, s.c(shade(main, -0.3)))
    elif arch == 'haunted':
        rect25(s, 10, 16, 28, 24, 3, main)
        s.rect(8, 10, 32, 8, s.c(shade(main, -0.35)))
        for j in range(4):
            for i in range(6):
                s.set(8 + i * 5 + j, 10 - j, s.c(shade(main, -0.2)))
        for k in range(3):
            s.rect(14 + k * 9, 24, 5, 6, s.c(acc))
            s.line(14 + k * 9, 24, 19 + k * 9, 30, s.c(shade(acc, -0.4)), 1)
        s.rect(21, 32, 7, 8, s.c(shade(main, -0.5)))
    elif arch == 'maze':
        hg = s.c(main); hgd = s.c(dk)
        add_queue_fence(s, 6, 42, 36)
        for (x0, y0, w0, h0) in [(8, 20, 14, 3), (26, 20, 14, 3), (8, 28, 20, 3), (32, 28, 8, 3), (8, 34, 32, 3)]:
            s.rect(x0, y0, w0, h0, hg)
            for i in range(x0, x0 + w0, 2): s.set(i, y0 - 1, s.c(shade(main, 0.2)))
        s.rect(20, 24, 4, 4, s.c(acc))
    elif arch == 'zorb':
        s.ell(24, 30, 12 + T, 12 + T, s.c(main), fill=False)
        s.ell(24, 30, 9 + T, 9 + T, s.c(acc, ) if False else s.c(shade(main, 0.25)), fill=False)
        s.line(16, 24, 32, 36, s.c(shade(main, -0.2)), 1)
        s.line(32, 24, 16, 36, s.c(shade(main, -0.2)), 1)
    elif arch == 'sim':
        rect25(s, 12, 24, 24, 12, 3, main)
        s.ell(24, 20, 10, 7, s.c(acc))
        s.ell(24, 19, 7, 4, s.c(shade(acc, -0.3)))
        s.rect(10, 36, 28, 3, s.c(shade(main, -0.4)))
    elif arch == 'ropeway':
        s.line(6, 8, 6, 42, s.c('#8a8f99'), 3); s.line(42, 8, 42, 42, s.c('#8a8f99'), 3)
        s.line(6, 12, 42, 12, s.c('#5a4a3a'), 1)
        s.line(6, 20, 42, 20, s.c('#5a4a3a'), 1)
        for k in range(2):
            cx2 = 14 + k * 20
            s.line(cx2, 12, cx2, 18, s.c('#3a2a14'), 1)
            rect25(s, cx2 - 5, 18, 10, 7, 2, main if k == 0 else shade(main, -0.2))
    elif arch == 'track':
        s.ell(24, 30, 19, 9, s.c('#6a5a4a'), fill=False)
        s.ell(24, 30, 13, 5, s.c('#6a5a4a'), fill=False)
        rect25(s, 20, 22, 10, 7, 2, main)
        s.rect(22, 20, 6, 3, s.c(acc))
    elif arch == 'waterslide':
        s.ell(24, 40, 17, 6, s.c('#4aa0d0'))
        s.ell(24, 39, 14, 4, s.c('#7ac0e8'))
        ch = s.c(main)
        for k in range(14):
            xx = 8 + k; yy = 38 - k * 2
            s.rect(xx, yy, 4, 3, ch)
        s.rect(20, 10, 14, 3, ch)
        for k in range(6):
            s.rect(30 + k, 12 + k * 4, 4, 3, ch)
    elif arch == 'retro':
        for lvl in range(2):
            y0 = 20 + lvl * 12
            s.ell(24, y0, 20 - lvl * 5, 5, s.c(main))
            for k in range(4):
                cyl25(s, 8 + k * 9 + lvl * 3, y0 + 2, 4, 9, '#c4b090')
                s.rect(8 + k * 9 + lvl * 3, y0 + 3, 4, 3, s.c(acc))
        cyl25(s, 21, 6, 6, 14, '#b09a7a')
        s.ell(24, 6, 16, 4, s.c(shade(main, 0.2)))
    elif arch == 'tramp':
        s.ell(24, 34, 15, 6, s.c(main))
        s.ell(24, 33, 13, 5, s.c(shade(main, 0.3)))
        for (px_, py_) in [(11, 36), (37, 36), (24, 40)]: s.rect(px_ - 1, py_, 3, 4, s.c('#5a4a3a'))
        rect25(s, 20, 18, 8, 8, 2, acc)
        s.rect(22, 14, 4, 5, s.c(shade(acc, 0.2)))
    else:
        rect25(s, 12, 20, 24, 20, 3, main)
    add_queue_fence(s, 6, 44, 4)
    s.outline()
    return s.to_obj()

SHOP_DEFS = [
 ('Хот-доги', 'food', 30, 12, 500), ('Бургерная', 'food', 45, 18, 700), ('Мороженое', 'food', 25, 8, 400),
 ('Пиццерия', 'food', 60, 22, 800), ('Кофейня', 'drink', 35, 10, 550), ('Газировка', 'drink', 20, 6, 350),
 ('Сладкая вата', 'food', 20, 5, 300), ('Попкорн', 'food', 25, 8, 380), ('Сувениры', 'lux', 80, 30, 900),
 ('Шляпы', 'lux', 60, 20, 700), ('Туалет', 'toilet', 15, 4, 450), ('Фотостенд', 'lux', 50, 12, 600),
 ('Фруктовый киоск', 'food', 35, 14, 520), ('Лимонад', 'drink', 22, 7, 330), ('Игрушки', 'lux', 90, 35, 950),
]
SHOP_NAMES_D = ['киоски быстрого питания и напитков','приносят доход с каждого гостя','следите за складом и закупками','туалет обязателен для рейтинга','сувениры поднимают веселье']

def draw_shop(tier, main, acc, kind):
    s = Spr(48, 48)
    base_plate(s, 24, 42, 18, 6, '#7a8a5a')
    rect25(s, 10, 16, 28, 22 - tier * 2 + 4, 3, main)
    aw = s.c(acc)
    s.rect(7, 11 - tier, 34, 5 + tier, aw)
    for i in range(7, 41, 4):
        for j in range(11 - tier, 11 - tier + 5 + tier):
            if (i // 4) % 2 == 0: s.set(i, j, s.c(shade(acc, -0.3)))
    s.rect(16, 24, 16, 12, s.c('#3a2a14'))
    s.rect(18, 26, 12, 8, s.c(shade('#ffe9a0', -0.05)))
    s.rect(20, 28, 8, 4, s.c(shade(main, -0.2)))
    if kind == 'toilet':
        s.rect(20, 28, 8, 8, s.c('#8ad0f0'))
        s.rect(22, 36, 4, 4, s.c('#3a2a14'))
    if kind == 'lux':
        s.rect(19, 27, 4, 6, s.c(shade(acc, 0.2)))
        s.rect(26, 27, 4, 6, s.c(shade(acc, -0.2)))
    s.rect(22, 36, 5, 6, s.c('#3a2a14'))
    s.outline()
    return s.to_obj()

THEMES = [
 ('meadow', {'g': ['#7fae5a', '#74a452', '#8ab863'], 'fl': ['#f2d54a', '#e86a8a', '#f2f2f2'], 'p': ['#c4b090', '#a58a5a', '#b8a478'], 'w': '#4a90c4', 'r': '#8a8f7a'}),
 ('beach', {'g': ['#e8d29a', '#e0c88e', '#f0daa8'], 'fl': ['#4aa0d0', '#e8862e', '#8a5a3a'], 'p': ['#c49a6a', '#a5885a', '#b89a74'], 'w': '#3a9ad0', 'r': '#c4a87a'}),
 ('forest', {'g': ['#4f8a42', '#467e3a', '#589549'], 'fl': ['#e0d04a', '#d05a6a', '#f2f2f2'], 'p': ['#8a7a5a', '#6a5a42', '#7d6e50'], 'w': '#2e7da0', 'r': '#6a6f5a'}),
 ('winter', {'g': ['#e8ecf2', '#dfe4ec', '#f2f5fa'], 'fl': ['#8ab0d8', '#c45a6a', '#7a8a9a'], 'p': ['#9aa4b0', '#7a8490', '#8d97a2'], 'w': '#5a8ac4', 'r': '#a8b0bc'}),
]

def draw_ground(theme, variant, rnd):
    th = THEMES[theme][1]
    s = Spr(32, 32)
    g = th['g'][variant % 3]
    ci = s.c(g)
    s.rect(0, 0, 32, 32, ci)
    dk = s.c(shade(g, -0.12)); lt = s.c(shade(g, 0.1))
    for _ in range(26):
        x = rnd.randrange(32); y = rnd.randrange(32)
        s.set(x, y, rnd.choice([dk, lt, dk]))
    if rnd.random() < 0.55:
        fx = rnd.randrange(3, 29); fy = rnd.randrange(3, 29)
        fc = s.c(rnd.choice(th['fl']))
        s.set(fx, fy, fc); s.set(fx, fy - 1, s.c(shade(g, -0.2)))
        if rnd.random() < 0.5: s.set(fx + 2, fy + 1, fc)
    if theme == 1 and rnd.random() < 0.4:
        s.ell(rnd.randrange(6, 26), rnd.randrange(6, 26), 2, 1, s.c(shade(g, 0.18)))
    return s.to_obj()

def draw_path(theme, variant, rnd):
    th = THEMES[theme][1]
    s = Spr(32, 32)
    p = th['p'][variant % 3]
    ci = s.c(p)
    s.rect(0, 0, 32, 32, ci)
    dk = s.c(shade(p, -0.25)); lt = s.c(shade(p, 0.15))
    if variant == 0:
        for (x, y, w, h) in [(0, 0, 16, 16), (16, 16, 16, 16)]:
            s.rect(x, y, w, h, ci)
        s.line(0, 0, 32, 0, dk); s.line(0, 16, 32, 16, dk); s.line(0, 31, 32, 31, dk)
        s.line(0, 0, 0, 32, dk); s.line(16, 0, 16, 32, dk); s.line(31, 0, 31, 32, dk)
        for _ in range(10): s.set(rnd.randrange(32), rnd.randrange(32), lt)
    elif variant == 1:
        for j in range(0, 32, 8):
            off = (j // 8) % 2 * 4
            for i in range(0, 32, 8):
                s.rect(i + off, j, 7, 7, ci)
                s.line(i + off, j, i + off + 7, j, dk)
                s.line(i + off, j, i + off, j + 7, dk)
    else:
        s.rect(0, 0, 32, 32, ci)
        for j in range(0, 32, 4): s.line(0, j, 32, j, dk)
        for _ in range(12): s.set(rnd.randrange(32), rnd.randrange(32), lt)
    s.rect(0, 0, 32, 1, dk); s.rect(0, 31, 32, 1, dk)
    return s.to_obj()

def draw_relief(theme, kind, rnd):
    th = THEMES[theme][1]
    s = Spr(32, 32)
    if kind == 0:
        w = th['w']
        s.ell(16, 16, 15, 14, s.c(shade(w, -0.2)))
        s.ell(16, 16, 13, 12, s.c(w))
        s.ell(12, 13, 5, 3, s.c(shade(w, 0.3)))
        for _ in range(6):
            x = rnd.randrange(6, 26); y = rnd.randrange(6, 26)
            s.line(x, y, x + 2, y, s.c(shade(w, 0.4)))
    else:
        r = th['r']
        base_plate(s, 16, 20, 13, 7, r)
        rect25(s, 8, 10, 12, 9, 2, r)
        rect25(s, 17, 14, 9, 7, 2, shade(r, -0.12))
        s.rect(10, 8, 5, 3, shade(r, 0.25))
    return s.to_obj()

GUEST_COLS = ['#d9503f','#4a90c4','#3f9d4f','#e8862e','#8a5aa5','#c43b6a','#2e9dc4','#b8862e',
              '#5a8a3a','#c46a2e','#6a4ac4','#3a8a7a','#a54a3a','#4a6a9a','#8a8a3a','#7a4a5a']
SKIN = ['#f2c8a0','#e8b088','#c4885a','#8a5a3a']
HAIR = ['#3a2a14','#8a5a2a','#e0c060','#5a3a2a','#2a2a2a','#b0b0b0']

def draw_person(body, skin, hair, kind='guest', rnd=None, prop=None):
    s = Spr(40, 40)
    sh = s.c('#3a2a1455'.replace('55',''))
    s.ell(20, 36, 9, 3, s.c(shade('#5a4a2a', -0.2)))
    bd = s.c(body); bdd = s.c(shade(body, -0.3)); bdl = s.c(shade(body, 0.25))
    sk = s.c(skin); hr = s.c(hair)
    s.rect(15, 22, 10, 9, bd)
    s.rect(15, 22, 10, 2, bdl)
    s.rect(15, 30, 10, 2, bdd)
    s.rect(16, 31, 3, 5, s.c('#3a3a4a')); s.rect(22, 31, 3, 5, s.c('#3a3a4a'))
    s.rect(13, 23, 2, 7, bd); s.rect(26, 23, 2, 7, bd)
    s.ell(20, 15, 6, 6, sk)
    s.rect(14, 10, 12, 4, hr)
    s.rect(14, 10, 2, 6, hr); s.rect(25, 10, 2, 6, hr)
    s.set(18, 15, s.c('#241505')); s.set(23, 15, s.c('#241505'))
    if kind == 'guest':
        if rnd and rnd.random() < 0.5:
            s.rect(14, 8, 13, 3, s.c(rnd.choice(['#d9503f','#4a90c4','#f2c53d','#3f9d4f'])))
            if rnd.random() < 0.4: s.rect(19, 4, 3, 5, s.c('#f2c53d'))
    if kind == 'jan':
        s.rect(15, 22, 10, 9, s.c('#3a7ac4')); s.rect(28, 18, 2, 18, s.c('#8a6a3a')); s.rect(26, 14, 7, 5, s.c('#c4b090'))
    elif kind == 'mec':
        s.rect(15, 22, 10, 9, s.c('#c46a2e'))
        s.rect(27, 24, 6, 3, s.c('#8a8f99')); s.rect(29, 21, 2, 9, s.c('#5a4a3a'))
    elif kind == 'ent':
        s.rect(15, 22, 10, 9, s.c('#e8c83a'))
        s.ell(20, 7, 6, 3, s.c('#d9503f')); s.rect(19, 2, 2, 5, s.c('#d9503f')); s.ell(20, 2, 2, 2, s.c('#f2c53d'))
    elif kind == 'sec':
        s.rect(15, 22, 10, 9, s.c('#3a4a5a')); s.rect(14, 8, 13, 4, s.c('#2a3a4a'))
    elif kind == 'ven':
        s.rect(15, 22, 10, 9, s.c('#3f9d4f')); s.rect(17, 22, 6, 8, s.c('#f2f2f2'))
    if prop == 'balloon':
        s.line(28, 22, 31, 10, s.c('#3a2a14'), 1)
        s.ell(31, 7, 4, 5, s.c('#d9503f'))
    if prop == 'drink':
        s.rect(27, 24, 3, 5, s.c('#4ad0e0'))
    if prop == 'food':
        s.rect(26, 25, 5, 3, s.c('#e8b06a'))
    s.outline()
    return s.to_obj()

DECOR_DEFS = [
 ('Мусор', 'decal', 0), ('Рвота', 'decal', 0), ('Вход парка', 'gate', 0),
 ('Дерево', 'tree', 80), ('Ель', 'tree', 90), ('Куст', 'bush', 40), ('Клумба', 'flower', 60),
 ('Фонтан', 'fount', 300), ('Скамейка', 'bench', 70), ('Фонарь', 'lamp', 90), ('Урна', 'bin', 30),
 ('Статуя', 'statue', 400), ('Флагшток', 'flag', 60), ('Зонт', 'umb', 50), ('Топиарий', 'topi', 120),
 ('Камни', 'rock', 40), ('Пальма', 'palm', 150), ('Пень', 'stump', 25), ('Грибок', 'mush', 35),
 ('Фонарь-шар', 'lamp2', 110), ('Роза', 'rose', 55), ('Сосулька', 'ice', 45), ('Сугроб', 'snow', 30),
 ('Песочный замок', 'sand', 40), ('Ракушка', 'shell', 25), ('Кактус', 'cact', 60), ('Хвойная изгородь', 'hedge', 85),
 ('Качели-декор', 'swingd', 65), ('Арка цветов', 'arch', 140), ('Колодец', 'well', 180),
 ('Клумба-звезда', 'starfl', 95), ('Дирижабль-макет', 'zepp', 250), ('Клетка с птицами', 'birds', 160),
 ('Чучело', 'scare', 45), ('Керпичная дорожка', 'brick', 35), ('Мостик', 'bridge', 120),
 ('Свеча-фонарь', 'candle', 40), ('Тотем', 'totem', 130), ('Волшебный шар', 'crystal', 210),
 ('Зимняя ёлка с шариками', 'xmas', 170),
]

def draw_decor(kind, rnd, variant=0):
    s = Spr(32, 32)
    greens = ['#3f8f4f', '#357a44', '#4a9d55', '#2e6a3a', '#57a04a']
    g = greens[(variant + rnd.randrange(4)) % len(greens)]
    if kind == 'decal':
        t = rnd.random()
        col = '#6a5a3a' if variant == 0 else '#c4d05a'
        for _ in range(9):
            x = rnd.randrange(8, 24); y = rnd.randrange(8, 24)
            s.ell(x, y, rnd.randrange(2, 4), rnd.randrange(1, 3), s.c(col))
        s.ell(16, 17, 7, 4, s.c(shade(col, -0.15)))
    elif kind == 'gate':
        rect25(s, 4, 6, 24, 22, 3, '#c49a5a')
        s.rect(2, 2, 28, 6, '#d9503f')
        s.rect(2, 2, 28, 2, '#f2c53d')
        s.rect(12, 14, 8, 14, s.c('#3a2a14'))
        s.ell(24, 2, 4, 4, s.c('#f2f2f2'))
        s.set(24, 1, s.c('#d9503f'))
    elif kind == 'tree':
        base_plate(s, 16, 27, 8, 3, '#6a5a3a')
        s.rect(14, 18, 4, 10, s.c('#6a4a2a'))
        s.ell(16, 12, 9 + variant % 3, 8 + variant % 3, s.c(g))
        s.ell(12, 9, 4, 3, s.c(shade(g, 0.25)))
    elif kind == 'palm':
        base_plate(s, 16, 28, 7, 3, '#c4a87a')
        s.line(16, 27, 14, 10, s.c('#8a6a3a'), 3)
        for a in range(5):
            x1 = 14 + int(9 * (a - 2) / 2.0); y1 = 9 - abs(a - 2) * 2
            s.line(14, 10, x1 + 4, y1, s.c(g), 2)
    elif kind == 'bush':
        base_plate(s, 16, 27, 9, 3, '#6a5a3a')
        s.ell(16, 22, 10, 7, s.c(g))
        s.ell(11, 19, 5, 4, s.c(shade(g, 0.2)))
        s.ell(21, 20, 5, 4, s.c(shade(g, -0.1)))
    elif kind == 'flower':
        s.rect(4, 24, 24, 5, s.c('#8a6a4a'))
        for k in range(4):
            x = 7 + k * 6
            s.line(x, 24, x, 19, s.c('#3f7a3a'), 1)
            s.ell(x, 17, 2, 2, s.c(rnd.choice(['#f2d54a', '#e86a8a', '#f2f2f2', '#c46a8a'])))
    elif kind == 'fount':
        base_plate(s, 16, 26, 12, 5, '#9aa0ab')
        s.ell(16, 24, 10, 4, s.c('#4aa0d0'))
        s.ell(16, 24, 7, 3, s.c('#7ac0e8'))
        cyl25(s, 14, 12, 4, 12, '#b8c0c8')
        s.ell(16, 11, 4, 2, s.c('#7ac0e8'))
        s.ell(16, 8, 2, 3, s.c('#a8d8f0'))
    elif kind == 'bench':
        s.rect(5, 20, 22, 4, s.c('#a5824a'))
        s.rect(5, 14, 22, 3, s.c('#b8905a'))
        for x in (6, 24): s.rect(x, 24, 3, 4, s.c('#5a4a3a'))
    elif kind in ('lamp', 'lamp2'):
        s.rect(15, 12, 3, 16, s.c('#4a4a52'))
        if kind == 'lamp':
            s.rect(13, 6, 7, 7, s.c('#f2d54a'))
            s.rect(13, 6, 7, 2, s.c('#5a5a62'))
        else:
            s.ell(16, 9, 5, 5, s.c('#fff0b0'))
        s.rect(13, 27, 7, 2, s.c('#3a3a42'))
    elif kind == 'bin':
        cyl25(s, 12, 16, 9, 12, '#4a7a4a')
        s.rect(11, 14, 11, 3, s.c('#3a5a3a'))
    elif kind == 'statue':
        base_plate(s, 16, 27, 8, 3, '#8a8f7a')
        s.rect(12, 12, 8, 14, s.c('#b8bca4'))
        s.ell(16, 9, 4, 4, s.c('#c8cca8'))
        s.rect(10, 24, 12, 3, s.c('#9a9a80'))
    elif kind == 'flag':
        s.rect(15, 4, 2, 24, s.c('#8a6a3a'))
        s.rect(17, 5, 10, 6, s.c(rnd.choice(['#d9503f', '#4a90c4', '#f2c53d'])))
    elif kind == 'umb':
        for k in range(5):
            s.line(16, 12, 6 + k * 5, 20, s.c(rnd.choice(['#d9503f', '#f2f2f2'])), 2)
        s.rect(15, 12, 2, 14, s.c('#8a6a3a'))
    elif kind == 'topi':
        cyl25(s, 14, 20, 5, 8, '#8a6a3a')
        s.ell(16, 12, 7, 7, s.c(g))
        s.ell(16, 12, 4, 4, s.c(shade(g, 0.2)))
    elif kind == 'rock':
        base_plate(s, 16, 25, 10, 4, '#7a7a6a')
        rect25(s, 9, 12, 10, 8, 2, '#9a9a8a')
        rect25(s, 17, 16, 7, 6, 2, '#8a8a7a')
    elif kind == 'stump':
        base_plate(s, 16, 26, 7, 3, '#6a5a3a')
        s.ell(16, 18, 6, 3, s.c('#a5824a'))
        s.rect(11, 18, 10, 7, s.c('#8a6a3a'))
        s.ell(16, 18, 4, 2, s.c('#c4a074'))
    elif kind == 'mush':
        s.rect(14, 18, 4, 8, s.c('#e8e0d0'))
        s.ell(16, 15, 8, 5, s.c('#d9503f'))
        s.set(12, 15, s.c('#f2f2f2')); s.set(19, 14, s.c('#f2f2f2'))
    elif kind == 'rose':
        s.ell(16, 22, 8, 5, s.c(g))
        for k in range(3):
            s.ell(11 + k * 5, 15, 3, 3, s.c('#c43b4a'))
            s.ell(11 + k * 5, 15, 1, 1, s.c('#e86a7a'))
    elif kind in ('ice', 'snow'):
        s.ell(16, 24, 11, 5, s.c('#eef2f8'))
        s.ell(16, 23, 8, 4, s.c('#f8fafc'))
        if kind == 'ice':
            for k in range(4): s.line(8 + k * 5, 8, 9 + k * 5, 18, s.c('#a8c8e8'), 2)
    elif kind == 'sand':
        s.ell(16, 25, 9, 4, s.c('#e8d29a'))
        rect25(s, 10, 16, 12, 8, 2, '#d0b878')
        s.rect(13, 12, 6, 5, s.c('#c0a860'))
    elif kind == 'shell':
        s.ell(16, 24, 7, 4, s.c('#f0c8b0'))
        for k in range(4): s.line(16, 26, 10 + k * 4, 19, s.c('#d0a088'), 1)
    elif kind == 'cact':
        s.rect(14, 10, 5, 16, s.c('#4a9d55'))
        s.rect(9, 14, 5, 8, s.c('#4a9d55')); s.rect(19, 16, 5, 8, s.c('#3f8f4f'))
        s.set(16, 8, s.c('#e86a8a'))
    elif kind == 'hedge':
        for k in range(3):
            s.ell(7 + k * 9, 20, 6, 8, s.c(g if k % 2 else shade(g, -0.1)))
        s.rect(2, 26, 28, 2, s.c('#5a4a3a'))
    elif kind == 'swingd':
        s.line(8, 26, 12, 8, s.c('#8a6a3a'), 2); s.line(24, 26, 20, 8, s.c('#8a6a3a'), 2)
        s.line(11, 8, 21, 8, s.c('#6a5a3a'), 2)
        s.rect(13, 16, 7, 3, s.c('#d9503f'))
    elif kind == 'arch':
        s.line(6, 27, 6, 8, s.c('#8a6a3a'), 3); s.line(26, 27, 26, 8, s.c('#8a6a3a'), 3)
        s.line(6, 8, 26, 8, s.c('#8a6a3a'), 2)
        for k in range(7):
            s.ell(6 + (k % 4) * 7, 7 + (k // 4) * 10, 2, 2, s.c(rnd.choice(['#e86a8a', '#f2d54a', '#f2f2f2'])))
    elif kind == 'well':
        base_plate(s, 16, 26, 9, 4, '#8a8f7a')
        cyl25(s, 10, 14, 12, 10, '#9a9a8a')
        s.line(8, 14, 8, 4, s.c('#6a4a2a'), 2); s.line(24, 14, 24, 4, s.c('#6a4a2a'), 2)
        s.rect(6, 2, 20, 4, s.c('#a54a3a'))
    elif kind == 'starfl':
        s.ell(16, 24, 10, 5, s.c(g))
        for a in range(5):
            x = 16 + int(7 * (1 if a == 0 else 0.7) * (1 if a < 3 else -1))
            y = 20 + int(5 * (0.6 if a % 2 else 1.0) * (1 if a < 3 else -1)) - 8
            s.ell(16 + int(6 * (1 if a in (0, 4) else (0 if a in (1, 3) else 0.4)) * (1 if a < 3 else -1)),
                  16 + int(6 * (0 if a in (0, 2) else (1 if a == 1 else -1))),
                  2, 2, s.c(rnd.choice(['#f2d54a', '#e86a8a'])))
    elif kind == 'zepp':
        s.ell(16, 14, 12, 6, s.c('#c4c9d4'))
        s.rect(12, 20, 8, 4, s.c('#8a5a2a'))
        s.rect(8, 12, 4, 2, s.c('#d9503f'))
    elif kind == 'birds':
        cyl25(s, 10, 16, 12, 12, '#b8905a')
        s.rect(11, 13, 10, 4, s.c('#8a6a4a'))
        for k in range(3): s.set(13 + k * 3, 20, s.c(rnd.choice(['#4a90c4', '#f2c53d'])))
    elif kind == 'scare':
        s.line(16, 8, 16, 26, s.c('#8a6a3a'), 2)
        s.line(9, 13, 23, 13, s.c('#8a6a3a'), 2)
        s.ell(16, 7, 4, 4, s.c('#e8c06a'))
        s.rect(10, 13, 13, 5, s.c('#a5824a'))
    elif kind == 'brick':
        for j in range(3):
            for i in range(4):
                s.rect(4 + i * 7, 20 + j * 4, 6, 3, s.c('#b0563a' if (i + j) % 2 else '#9a4a32'))
    elif kind == 'bridge':
        s.rect(2, 18, 28, 5, s.c('#a5824a'))
        for i in range(2, 30, 4): s.set(i, 18, s.c('#8a6a3a'))
        s.line(4, 18, 2, 10, s.c('#8a6a3a'), 2); s.line(28, 18, 30, 10, s.c('#8a6a3a'), 2)
        s.line(2, 10, 30, 10, s.c('#8a6a3a'), 1)
    elif kind == 'candle':
        s.rect(13, 12, 6, 14, s.c('#f2ead8'))
        s.ell(16, 9, 2, 4, s.c('#f2c53d'))
        s.ell(16, 8, 1, 2, s.c('#f2f2f2'))
    elif kind == 'totem':
        s.rect(11, 6, 10, 20, s.c('#a5824a'))
        s.ell(16, 10, 4, 3, s.c('#5a4a3a')); s.ell(16, 18, 4, 3, s.c('#5a4a3a'))
        s.rect(11, 4, 10, 3, s.c('#c49a5a'))
    elif kind == 'crystal':
        s.ell(16, 24, 7, 3, s.c('#6a5a8a'))
        diamond25(s, 16, 14, 12, 18, '#8a6ad0')
        s.set(13, 10, s.c('#d0c0f0')); s.set(14, 11, s.c('#d0c0f0'))
    elif kind == 'xmas':
        base_plate(s, 16, 27, 8, 3, '#6a5a3a')
        for j in range(3):
            wdt = 12 - j * 3
            s.rect(16 - wdt // 2, 8 + j * 6, wdt, 7, s.c('#2e6a3a'))
        for k in range(6):
            s.set(rnd.randrange(10, 22), rnd.randrange(9, 26), s.c(rnd.choice(['#f2c53d', '#d9503f', '#4a90c4'])))
        s.set(16, 4, s.c('#f2c53d')); s.set(16, 5, s.c('#f2c53d'))
    s.outline()
    return s.to_obj()

def draw_icon(idx):
    s = Spr(20, 20)
    o = s.c('#241505')
    g = s.c('#f2c53d'); gr = s.c('#2f6b3a'); rd = s.c('#d9503f'); bl = s.c('#4a90c4')
    wt = s.c('#f2f2f2'); orr = s.c('#e8862e'); gy = s.c('#8a8f99'); pk = s.c('#e86a8a')
    if idx == 0:
        s.ell(10, 10, 8, 8, g); s.ell(10, 10, 6, 6, s.c('#e0b02e'))
        s.line(8, 6, 8, 14, o, 1); s.line(12, 6, 12, 14, o, 1)
    elif idx == 1:
        s.ell(7, 7, 3, 3, bl); s.rect(4, 11, 6, 6, bl)
        s.ell(14, 7, 3, 3, gr); s.rect(11, 11, 6, 6, gr)
    elif idx == 2:
        s.ell(10, 10, 8, 8, orr)
        s.ell(10, 10, 5, 5, wt)
        s.line(10, 5, 11, 10, rd, 2); s.line(11, 10, 14, 12, rd, 1)
    elif idx == 3:
        s.rect(3, 4, 14, 13, wt); s.rect(3, 4, 14, 3, rd)
        s.line(6, 10, 14, 10, gy, 1); s.line(6, 13, 12, 13, gy, 1)
    elif idx == 4:
        s.ell(10, 10, 5, 5, g)
        for a in range(8):
            x0 = 10 + int(7 * (1 if a in (0, 4) else (0.7 if a % 2 else 1.0)) * (1 if a < 3 or a == 7 else (-1 if a in (3, 4, 5) else 1)))
            y0 = 10 + int(7 * (1 if a in (2, 6) else (0.7 if a % 2 else 1.0)) * (1 if a in (1, 2, 3) else -1))
            s.set(10 + int(8 * (1 if a in (0, 4) else 0.7) * (1 if a < 5 else -1) * (0.4 if a in (1, 3, 5, 7) else 1)),
                  10 + int(8 * (1 if a in (2, 6) else 0.7) * (1 if 2 <= a < 7 else -1) * (0.4 if a in (1, 3, 5, 7) else 1)), g)
    elif idx == 5:
        s.ell(8, 10, 5, 4, wt); s.ell(12, 12, 5, 3, wt); s.ell(14, 9, 4, 3, wt)
    elif idx == 6:
        s.line(6, 4, 6, 14, bl, 2); s.line(11, 4, 11, 16, bl, 2); s.line(15, 6, 15, 12, bl, 2)
        s.line(6, 14, 5, 17, bl, 1); s.line(11, 16, 10, 19, bl, 1); s.line(15, 12, 14, 15, bl, 1)
    elif idx == 7:
        s.rect(4, 4, 4, 12, rd); s.rect(12, 4, 4, 12, rd)
    elif idx == 8:
        s.line(5, 3, 16, 10, gr, 3); s.line(16, 10, 5, 17, gr, 3)
    elif idx == 9:
        s.line(4, 3, 10, 10, gr, 3); s.line(10, 10, 4, 17, gr, 3)
        s.line(10, 3, 16, 10, gr, 3); s.line(16, 10, 10, 17, gr, 3)
    elif idx == 10:
        for k in range(3):
            x0 = 2 + k * 6
            s.line(x0, 3, x0 + 5, 10, gr, 3); s.line(x0 + 5, 10, x0, 17, gr, 3)
    elif idx == 11:
        s.rect(3, 4, 14, 3, gr); s.rect(3, 9, 14, 3, gr); s.rect(3, 14, 14, 3, gr)
    elif idx == 12:
        s.ell(10, 10, 8, 8, bl); s.line(10, 8, 10, 12, wt, 2); s.set(10, 14, wt)
    elif idx == 13:
        s.ell(10, 12, 7, 4, rd); s.line(10, 8, 10, 3, orr, 2); s.ell(10, 3, 3, 2, orr)
    elif idx == 14:
        s.rect(4, 6, 12, 10, orr); s.rect(6, 3, 8, 4, rd)
    elif idx == 15:
        s.rect(3, 8, 14, 5, gy); s.line(5, 8, 5, 5, gy, 2); s.line(15, 8, 15, 5, gy, 2)
        s.ell(10, 10, 2, 2, rd)
    elif idx == 16:
        s.ell(10, 10, 6, 5, pk); s.ell(10, 9, 3, 3, s.c('#f2c0d0'))
    elif idx == 17:
        s.rect(6, 4, 8, 12, gr); s.rect(4, 6, 12, 8, s.c('#3f8f4f')); s.ell(10, 10, 3, 3, wt)
    elif idx == 18:
        s.rect(5, 9, 10, 8, gy); s.line(7, 9, 7, 6, gy, 2); s.line(7, 6, 13, 6, gy, 2); s.line(13, 6, 13, 9, gy, 2)
    elif idx == 19:
        s.line(10, 2, 12, 8, g, 2); s.line(12, 8, 18, 8, g, 2); s.line(18, 8, 13, 12, g, 2)
        s.line(13, 12, 15, 18, g, 2); s.line(15, 18, 10, 14, g, 2); s.line(10, 14, 5, 18, g, 2)
        s.line(5, 18, 7, 12, g, 2); s.line(7, 12, 2, 8, g, 2); s.line(2, 8, 8, 8, g, 2); s.line(8, 8, 10, 2, g, 2)
    elif idx in (20, 21, 22, 23, 24):
        cols = {20: pk, 21: orr, 22: bl, 23: s.c('#4ac4b0'), 24: g}
        ci = cols[idx]
        if idx == 20: s.ell(10, 10, 3, 5, ci); s.line(10, 15, 10, 17, ci, 2); s.ell(7, 9, 3, 2, ci); s.ell(13, 9, 3, 2, ci)
        elif idx == 21:
            s.ell(10, 13, 6, 4, s.c('#e8b06a')); s.line(4, 10, 16, 10, ci, 2); s.ell(10, 6, 4, 3, ci)
        elif idx == 22:
            s.rect(7, 4, 6, 12, ci); s.rect(9, 3, 2, 2, gy)
        elif idx == 23:
            s.ell(10, 12, 6, 5, wt); s.ell(10, 12, 4, 3, s.c('#8ad0f0'))
        else:
            s.ell(10, 13, 6, 3, ci); s.ell(7, 8, 3, 3, ci); s.ell(13, 8, 3, 3, ci)
    elif idx in (25, 26, 27):
        s.ell(10, 10, 8, 8, {25: gr, 26: s.c('#c47a2e'), 27: bl}[idx])
        if idx == 25: s.line(6, 10, 9, 13, wt, 2); s.line(9, 13, 14, 7, wt, 2)
        elif idx == 26: s.line(10, 5, 10, 12, wt, 2); s.set(10, 15, wt)
        else: s.line(10, 5, 10, 12, wt, 2); s.set(10, 15, wt); s.set(10, 5, wt); s.set(10, 12, wt)
    elif idx == 28:
        s.ell(10, 13, 5, 4, gy); s.rect(8, 5, 5, 4, rd)
    elif idx == 29:
        s.line(6, 16, 15, 7, orr, 3); s.rect(12, 4, 6, 5, gy)
    elif idx == 30:
        s.rect(4, 8, 12, 5, gy); s.rect(8, 4, 5, 13, gy)
    elif idx == 31:
        s.ell(7, 8, 4, 4, rd); s.ell(13, 8, 4, 4, rd)
        s.line(3, 10, 10, 17, rd, 2); s.line(10, 17, 17, 10, rd, 2)
    elif idx == 32:
        s.ell(10, 7, 5, 6, rd); s.line(10, 13, 10, 17, o, 1); s.line(9, 17, 12, 17, o, 1)
    elif idx == 33:
        s.ell(10, 8, 4, 5, s.c('#4ac4b0')); s.line(10, 13, 10, 17, s.c('#4ac4b0'), 1)
    elif idx == 34:
        s.ell(10, 10, 6, 6, g); s.line(10, 6, 10, 14, s.c('#a5822a'), 1); s.line(7, 10, 13, 10, s.c('#a5822a'), 1)
    elif idx == 35:
        s.rect(3, 5, 14, 11, s.c('#8a6a4a')); s.rect(6, 8, 8, 5, g)
    elif idx == 36:
        s.rect(4, 4, 12, 10, g); s.rect(6, 14, 8, 3, s.c('#a5822a'))
        s.line(7, 7, 13, 7, orr, 2); s.line(10, 4, 10, 10, orr, 2)
    elif idx == 37:
        s.line(4, 10, 8, 14, gr, 3); s.line(8, 14, 16, 5, gr, 3)
    elif idx == 38:
        s.line(5, 5, 15, 15, rd, 3); s.line(15, 5, 5, 15, rd, 3)
    elif idx == 39:
        s.line(10, 16, 10, 5, gr, 3); s.line(10, 5, 5, 10, gr, 3); s.line(10, 5, 15, 10, gr, 3)
    elif idx == 40:
        s.line(10, 4, 10, 15, rd, 3); s.line(10, 15, 5, 10, rd, 3); s.line(10, 15, 15, 10, rd, 3)
    elif idx == 41:
        s.ell(10, 10, 7, 7, s.c('#8a6ad0')); s.ell(10, 10, 4, 4, wt)
    elif idx == 42:
        s.rect(7, 4, 6, 12, bl); s.rect(12, 8, 4, 6, s.c('#c4b090'))
    elif idx == 43:
        s.rect(7, 4, 6, 12, orr); s.rect(13, 6, 3, 8, gy)
    elif idx == 44:
        s.ell(10, 10, 8, 8, bl); s.line(10, 8, 10, 12, wt, 2); s.set(10, 14, wt)
    s.outline()
    return s.to_obj()

def draw_logo():
    s = Spr(128, 80)
    s.ell(64, 70, 58, 8, s.c('#4a3a24'))
    s.ell(64, 68, 56, 7, s.c('#7a8a5a'))
    rect25(s, 10, 22, 20, 44, 4, '#c49a5a')
    rect25(s, 98, 22, 20, 44, 4, '#c49a5a')
    s.rect(6, 10, 116, 12, '#d9503f')
    s.rect(6, 10, 116, 3, '#f2c53d')
    for i in range(6, 122, 8): s.set(i, 14, '#f2c53d' if (i // 8) % 2 else '#8a3020')
    s.rect(50, 30, 28, 36, s.c('#3a2a14'))
    s.rect(52, 34, 24, 30, s.c(shade('#ffe9a0', -0.1)))
    cyl25(s, 96, 44, 14, 16, '#8a6a4a')
    s.ell(103, 40, 10, 9, s.c('#f2f2f2'))
    s.ell(100, 37, 3, 2, s.c('#c4c9d4'))
    s.set(103, 31, s.c('#d9503f'))
    for k in range(5):
        s.line(24 + k * 4, 24, 24 + k * 4, 30, s.c('#8a6a3a'), 1)
    s.outline()
    return s.to_obj()

def mk_events():
    E = []
    def ev(n, txt, opts): E.append({'n': n, 'txt': txt, 'opts': opts})
    ev('Шествие', 'По парку идёт праздничное шествие. Барабанщики требуют гонорар.',
       [{'t': 'Оплатить шествие', 'd': 'Цена: 500. Риск: нет. Эффект: +3 к настроению всех гостей.', 'cost': 500, 'op': 'joy', 'v': 15, 'risk': 0},
        {'t': 'Отменить', 'd': 'Цена: 0. Риск: нет. Эффект: гости немного расстроятся.', 'cost': 0, 'op': 'joy', 'v': -6, 'risk': 0}])
    ev('Твит знаменитости', 'Звезда похвалила ваш парк в соцсетях!',
       [{'t': 'Запустить рекламу', 'd': 'Цена: 400. Риск: 20%. Эффект: +8 гостей сейчас или скандал.', 'cost': 400, 'op': 'guests', 'v': 8, 'risk': .2},
        {'t': 'Ничего не делать', 'd': 'Цена: 0. Эффект: небольшой рост рейтинга.', 'cost': 0, 'op': 'rating', 'v': 0.3, 'risk': 0}])
    ev('Проверка пожарных', 'Инспектор требует привести аттракционы в порядок.',
       [{'t': 'Оплатить экспертизу', 'd': 'Цена: 600. Риск: нет. Эффект: все аттракционы чинятся.', 'cost': 600, 'op': 'cash', 'v': 0, 'risk': 0},
        {'t': 'Отмахнуться', 'd': 'Цена: 0. Риск: 50%. Эффект: поломка случайного аттракциона.', 'cost': 0, 'op': 'break', 'v': 0, 'risk': .5}])
    ev('Конкурент открылся', 'Рядом открылся парк конкурента и переманивает гостей.',
       [{'t': 'Снизить цены', 'd': 'Цена: 0. Эффект: −0.4 рейтинга, но гости остаются.', 'cost': 0, 'op': 'rating', 'v': -0.4, 'risk': 0},
        {'t': 'Бить качеством', 'd': 'Цена: 800. Риск: 30%. Эффект: +0.6 рейтинга или потеря гостей.', 'cost': 800, 'op': 'rating', 'v': 0.6, 'risk': .3}])
    ev('Ураган', 'Надвигается ураган!',
       [{'t': 'Эвакуация и крепления', 'd': 'Цена: 700. Риск: 10%. Эффект: парк защищён или небольшой ущерб.', 'cost': 700, 'op': 'cash', 'v': 0, 'risk': .1},
        {'t': 'Переждать', 'd': 'Цена: 0. Риск: 60%. Эффект: сильный ущерб или всё обойдётся.', 'cost': 0, 'op': 'break', 'v': 0, 'risk': .6}])
    ev('Ярмарка мастеров', 'К вам просятся ремесленники с лавками.',
       [{'t': 'Пустить за плату', 'd': 'Цена: 0. Эффект: +900 к кассе.', 'cost': 0, 'op': 'cash', 'v': 900, 'risk': 0},
        {'t': 'Отказать', 'd': 'Цена: 0. Эффект: ничего не меняется.', 'cost': 0, 'op': 'rating', 'v': 0, 'risk': 0}])
    ev('Дождливый сезон', 'Метеорологи обещают неделю дождей.',
       [{'t': 'Купить навесы', 'd': 'Цена: 500. Риск: нет. Эффект: гости всё равно идут.', 'cost': 500, 'op': 'guests', 'v': 6, 'risk': 0},
        {'t': 'Смириться', 'd': 'Цена: 0. Эффект: часть гостей уйдёт.', 'cost': 0, 'op': 'guests', 'v': -5, 'risk': 0}])
    ev('Фильм на натуре', 'Режиссёр хочет снимать фильм в вашем парке.',
       [{'t': 'Согласиться', 'd': 'Цена: 0. Риск: 25%. Эффект: +1200 и слава или поломка декораций.', 'cost': 0, 'op': 'cash', 'v': 1200, 'risk': .25},
        {'t': 'Отказать', 'd': 'Цена: 0. Эффект: ничего.', 'cost': 0, 'op': 'rating', 'v': 0, 'risk': 0}])
    ev('Кассовый сбой', 'Кассиры потеряли часть выручки за смену.',
       [{'t': 'Найти виновного', 'd': 'Цена: 200. Риск: 40%. Эффект: вернуть деньги или потерять больше.', 'cost': 200, 'op': 'cash', 'v': 600, 'risk': .4},
        {'t': 'Забыть', 'd': 'Цена: 0. Эффект: −400 к кассе.', 'cost': 0, 'op': 'cash', 'v': -400, 'risk': 0}])
    ev('Школьная экскурсия', 'Учительница просит пустить класс школьников за полцены.',
       [{'t': 'Пустить', 'd': 'Цена: 0. Эффект: +10 гостей, чуть меньше выручки.', 'cost': 0, 'op': 'guests', 'v': 10, 'risk': 0},
        {'t': 'Отказать', 'd': 'Цена: 0. Риск: 20%. Эффект: −0.3 рейтинга.', 'cost': 0, 'op': 'rating', 'v': -0.3, 'risk': .2}])
    ev('Световое шоу', 'Пиротехник предлагает вечернее шоу фейерверков.',
       [{'t': 'Заказать шоу', 'd': 'Цена: 900. Риск: 15%. Эффект: восторг гостей или маленький пожар.', 'cost': 900, 'op': 'joy', 'v': 25, 'risk': .15},
        {'t': 'Отказаться', 'd': 'Цена: 0. Эффект: ничего.', 'cost': 0, 'op': 'rating', 'v': 0, 'risk': 0}])
    ev('Бродячий цирк', 'Цирк просит площадку в обмен на представление.',
       [{'t': 'Дать площадку', 'd': 'Цена: 0. Эффект: +0.5 рейтинга.', 'cost': 0, 'op': 'rating', 'v': 0.5, 'risk': 0},
        {'t': 'Взять плату', 'd': 'Цена: 0. Эффект: +500, цирк уезжает обиженным.', 'cost': 0, 'op': 'cash', 'v': 500, 'risk': 0}])
    ev('Проверка санстанции', 'Инспектор смотрит чистоту дорожек.',
       [{'t': 'Внеочередная уборка', 'd': 'Цена: 300. Риск: нет. Эффект: парк чист, проверка пройдена.', 'cost': 300, 'op': 'rating', 'v': 0.4, 'risk': 0},
        {'t': 'Рискнуть', 'd': 'Цена: 0. Риск: 50%. Эффект: штраф или ничего.', 'cost': 0, 'op': 'cash', 'v': -800, 'risk': .5}])
    ev('Уникальный рекорд', 'Гость хочет установить рекорд: 15 аттракционов подряд.',
       [{'t': 'Помочь', 'd': 'Цена: 100. Риск: 30%. Эффект: слава (+0.5 рейтинга) или гость падает в обморок.', 'cost': 100, 'op': 'rating', 'v': 0.5, 'risk': .3},
        {'t': 'Не мешать', 'd': 'Цена: 0. Эффект: ничего.', 'cost': 0, 'op': 'rating', 'v': 0, 'risk': 0}])
    ev('Поломка поставщика', 'Поставщик товаров поднял цены.',
       [{'t': 'Найти нового', 'd': 'Цена: 400. Риск: нет. Эффект: склады пополняются.', 'cost': 400, 'op': 'pts', 'v': 5, 'risk': 0},
        {'t': 'Платить больше', 'd': 'Цена: 600. Эффект: склады пополняются, но дороже.', 'cost': 600, 'op': 'pts', 'v': 3, 'risk': 0}])
    ev('Тур фирма', 'Турфирма предлагает автобусные туры в ваш парк.',
       [{'t': 'Купить пакет', 'd': 'Цена: 500. Риск: нет. Эффект: +12 гостей.', 'cost': 500, 'op': 'guests', 'v': 12, 'risk': 0},
        {'t': 'Отказаться', 'd': 'Цена: 0. Эффект: ничего.', 'cost': 0, 'op': 'rating', 'v': 0, 'risk': 0}])
    ev('Утечка в кассе', 'Обнаружена дыра в бухгалтерии.',
       [{'t': 'Аудит', 'd': 'Цена: 350. Риск: нет. Эффект: вернуть 700 из лишних трат.', 'cost': 350, 'op': 'cash', 'v': 700, 'risk': 0},
        {'t': 'Закрыть глаза', 'd': 'Цена: 0. Эффект: −300.', 'cost': 0, 'op': 'cash', 'v': -300, 'risk': 0}])
    ev('Свадьба в парке', 'Пара просит провести фотосессию.',
       [{'t': 'Разрешить бесплатно', 'd': 'Цена: 0. Эффект: +0.3 рейтинга (красивые фото).', 'cost': 0, 'op': 'rating', 'v': 0.3, 'risk': 0},
        {'t': 'Взять плату', 'd': 'Цена: 0. Эффект: +250.', 'cost': 0, 'op': 'cash', 'v': 250, 'risk': 0}])
    ev('Грызуны на складе', 'Мыши испортили часть товаров.',
       [{'t': 'Вызвать службу', 'd': 'Цена: 250. Риск: нет. Эффект: склад спасён.', 'cost': 250, 'op': 'pts', 'v': 4, 'risk': 0},
        {'t': 'Потерять товар', 'd': 'Цена: 0. Эффект: −500 к кассе.', 'cost': 0, 'op': 'cash', 'v': -500, 'risk': 0}])
    ev('Звезда кино', 'В парк пришёл известный актёр инкогнито.',
       [{'t': 'Устроить встречу', 'd': 'Цена: 300. Риск: 25%. Эффект: +15 гостей или звезда уходит.', 'cost': 300, 'op': 'guests', 'v': 15, 'risk': .25},
        {'t': 'Не замечать', 'd': 'Цена: 0. Эффект: ничего.', 'cost': 0, 'op': 'rating', 'v': 0, 'risk': 0}])
    ev('Ремонт дороги', 'Город чинит дорогу к парку: подъезд перекрыт.',
       [{'t': 'Оплатить объезд', 'd': 'Цена: 450. Риск: нет. Эффект: гости приезжают.', 'cost': 450, 'op': 'guests', 'v': 4, 'risk': 0},
        {'t': 'Ждать', 'd': 'Цена: 0. Эффект: −8 гостей.', 'cost': 0, 'op': 'guests', 'v': -8, 'risk': 0}])
    ev('Фестиваль красок', 'Студенты просят провести фестиваль красок.',
       [{'t': 'Разрешить', 'd': 'Цена: 0. Риск: 40%. Эффект: +0.4 рейтинга или грязь повсюду.', 'cost': 0, 'op': 'rating', 'v': 0.4, 'risk': .4},
        {'t': 'Запретить', 'd': 'Цена: 0. Эффект: ничего.', 'cost': 0, 'op': 'rating', 'v': 0, 'risk': 0}])
    ev('Скауты', 'Отряд скаутов предлагает помочь с уборкой.',
       [{'t': 'Принять помощь', 'd': 'Цена: 100. Эффект: парк чистится, +0.2 рейтинга.', 'cost': 100, 'op': 'rating', 'v': 0.2, 'risk': 0},
        {'t': 'Отказаться', 'd': 'Цена: 0. Эффект: ничего.', 'cost': 0, 'op': 'rating', 'v': 0, 'risk': 0}])
    ev('Птичий базар', 'Голуби облюбовали аттракционы.',
       [{'t': 'Купить отпугиватель', 'd': 'Цена: 300. Риск: нет. Эффект: +0.2 рейтинга.', 'cost': 300, 'op': 'rating', 'v': 0.2, 'risk': 0},
        {'t': 'Ничего', 'd': 'Цена: 0. Эффект: грязь, −0.2 рейтинга.', 'cost': 0, 'op': 'rating', 'v': -0.2, 'risk': 0}])
    ev('Киностудия-2', 'Продюсер предлагает разместить рекламу на аттракционах.',
       [{'t': 'Продать рекламу', 'd': 'Цена: 0. Эффект: +800, но −0.2 рейтинга.', 'cost': 0, 'op': 'cash', 'v': 800, 'risk': 0},
        {'t': 'Отказаться', 'd': 'Цена: 0. Эффект: ничего.', 'cost': 0, 'op': 'rating', 'v': 0, 'risk': 0}])
    ev('Ночь страха', 'Операторы хотят провести вечерний «ночь страха».',
       [{'t': 'Провести', 'd': 'Цена: 400. Риск: 20%. Эффект: +18 гостей или жалобы.', 'cost': 400, 'op': 'guests', 'v': 18, 'risk': .2},
        {'t': 'Отказать', 'd': 'Цена: 0. Эффект: ничего.', 'cost': 0, 'op': 'rating', 'v': 0, 'risk': 0}])
    ev('Дар нового аттракциона', 'Спонсор дарит очки исследований за открытость парка.',
       [{'t': 'Принять', 'd': 'Цена: 0. Эффект: +8 очков исследований.', 'cost': 0, 'op': 'pts', 'v': 8, 'risk': 0},
        {'t': 'Отказаться', 'd': 'Цена: 0. Эффект: ничего.', 'cost': 0, 'op': 'rating', 'v': 0, 'risk': 0}])
    ev('Вода в кассе', 'Прорвало трубу рядом с кассой.',
       [{'t': 'Срочный ремонт', 'd': 'Цена: 500. Риск: нет. Эффект: всё сухо.', 'cost': 500, 'op': 'cash', 'v': 0, 'risk': 0},
        {'t': 'Ждать мастера', 'd': 'Цена: 0. Эффект: −600 ущерба.', 'cost': 0, 'op': 'cash', 'v': -600, 'risk': 0}])
    ev('Турнир по тиру', 'Мастера просят провести турнир в вашем тире.',
       [{'t': 'Провести', 'd': 'Цена: 200. Эффект: +0.3 рейтинга.', 'cost': 200, 'op': 'rating', 'v': 0.3, 'risk': 0},
        {'t': 'Отказать', 'd': 'Цена: 0. Эффект: ничего.', 'cost': 0, 'op': 'rating', 'v': 0, 'risk': 0}])
    ev('Юбилей парка', 'Ваш парк отмечает юбилей!',
       [{'t': 'Большой праздник', 'd': 'Цена: 1000. Риск: 10%. Эффект: +25 гостей и восторг.', 'cost': 1000, 'op': 'guests', 'v': 25, 'risk': .1},
        {'t': 'Скромно', 'd': 'Цена: 200. Эффект: +8 гостей.', 'cost': 200, 'op': 'guests', 'v': 8, 'risk': 0}])
    return E

def mk_thoughts():
    good = ['Какой классный парк!','Это лучшее место на свете!','Обожаю этот аттракцион!','Приеду сюда снова!','Веселья полный рот!','Как красиво тут всё!','Восторг!','Хочу остаться навсегда!','Какая атмосфера!','Вот это каникулы!','Парк мечты!','Фотки будут супер!']
    bad = ['Парк мне не нравится...','Ужасно грязно!','Ничего интересного...','Дорого и скучно','Не приеду больше','Зря потратил деньги','Здесь совсем нет уюта','Какая теснота!','Всё сломано?','Я устал от этого парка','Обслуживание на тройку','Советовать никому не буду']
    queue = ['Опять очередь...','Я стою вечность!','Сколько можно ждать?','Двигайтесь быстрее!','Очередь длиннее самой горки','Уже ноги затекли','Кто-то лезет без очереди!','Может, уйти?','Пока простоим — всё сломается','Кассир, где скорость?!','Я потерял всю семью в этой очереди','Ещё пять минут и я ухожу']
    poor = ['У меня кончились деньги','Кошелёк почти пуст','Это мне не по карману','Слишком дорого для меня','Осталось совсем немного','Придётся экономить','Взял слишком мало наличных','Всё потратил на мороженое','Такие цены не по мне','Билет дороже моего обеда','Хотел ещё, но кошелёк пуст','Пойду домой, всё потратил']
    needFood = ['Проголодался...','Хочу хот-дог!','Где здесь поесть?','Живот урчит','Нужен перекур... то есть перекус!','Пахнет бургерами...','Голодный как волк','Не помешала бы пицца','Найду-ка киоск с едой','Есть хочется страшно','Еда! Мне нужна еда!','Тут вообще кормят?']
    needDrink = ['Хочу пить...','Жажда!','Нужна газировка','Летом без воды никак','Так хочется лимонада','Пересохло в горле','Где кофе?','Мороженое бы...','Пить! Пить! Пить!','Стакан воды спасёт мир','Жарко, нужен напиток','Кофеин нужен срочно']
    needWc = ['Мне нужно в туалет!','Ой-ой, где туалет?','Терпеть больше нет сил','Срочно найду туалет','Эти очереди... и туалет тоже','Плохая примета','Нужно было меньше газировки','Где тут уборная?!','Ах, вот неудобно...','Туалет! Быстро!','Не рассчитал с напитками','Скоро не смогу ждать']
    tired = ['Я устал...','Ноги гудят','Нужен отдых','Присел бы на скамейку','Столько ходьбы!','Энергия на нуле','Может, хватит на сегодня?','Устал, но весело','Немного передохну','Не молодею...','Нужно беречь силы','Так и до дома не дойду']
    broke = ['Аттракцион сломался!','Опять поломка!','Да когда же починят?','Меня чуть не застряло!','Верните билет!','Это не смешно, это опасно!','Ремонтируйте свои горки!','Ужасное обслуживание','Опасный парк','Всё разваливается','Скажу об этом всем!','Какой бардак']
    sick = ['Меня укачало...','Ой, плохо мне','Кружится голова','Не ехал бы на эту башню','Скорая... шутка. Но плохо','Мне бы воды','Такое чувство, что я на корабле','Уф, вот это тряска','Больше не сяду на это','Пока не упаду...','Голова идёт кругом','Мне нужен воздух']
    lost = ['Я потерялся!','Где выход?','Мама! Где ты?','Как попасть к воротам?','Я не понял план парка','Заблудился в лабиринте','Это вообще карта?','Нужен указатель','Никак не найду дорогу','Кажется, я хожу по кругу','Кто-нибудь поможет?','Я не нарочно']
    return {'good': good, 'bad': bad, 'queue': queue, 'poor': poor, 'needFood': needFood, 'needDrink': needDrink, 'needWc': needWc, 'tired': tired, 'broke': broke, 'sick': sick, 'lost': lost}

RIDE_DESC_RU = [
 'Классическая карусель с лошадками — любимая детьми',
 'Простые качели на двоих для самых маленьких',
 'Детская горка с лесенкой и пластиковым жёлобом',
 'Обзорное колесо: весь парк как на ладони',
 'Малый парковый поезд объезжает детские зоны',
 'Машинки со столкновениями — визг и смех',
 'Горная вагонетка мчит по рельсам с ветерком',
 'Свободное падение с высоты — только для храбрых',
 'Американские горки с мёртвой петлёй',
 'Качающийся корабль на гигантском маятнике',
 'Гигантский маятник-топор с раскруткой',
 'Стрелковый тир: сбейте все мишени и получите приз',
 'Тёмный дом со страшилками и спецэффектами',
 'Зелёный лабиринт из кустов — найдите выход',
 'Прокат зорб-шаров: кувыркание в прозрачной сфере',
 'Динамический симулятор полётов и гонок',
 'Капельница с кабинками: медленный подъём и рывок вниз',
 'Канатная дорога протянута над всем парком',
 'Картинг: обгоняйте соперников на кольцевом треке',
 'Горка с брызгами и splash-бассейном внизу',
 'Двухэтажная старинная карусель с латунью и балконом',
 'Ракета-башня: вертикальный взлёт с перегрузкой',
 'Батут для прыжков и сальто под присмотром тренера',
 'Дуэльный тир на двоих: кто быстрее и точнее',
 'Сверхвысокая башня свободного падения для смельчаков',
]

DECOR_KIND_NAMES = {d[1]: d[0] for d in DECOR_DEFS if d[1] not in ('decal', 'gate')}
PROP_KINDS = ['flower', 'bush', 'tree', 'lamp', 'bin', 'rock', 'rose', 'topi', 'mush', 'umb']
EXTRA_KINDS = ['flower', 'bush', 'tree', 'lamp', 'bin', 'rock', 'rose', 'topi', 'mush', 'umb', 'fount', 'bench', 'flag', 'statue', 'stump', 'hedge', 'well', 'bridge', 'totem', 'sand', 'shell', 'cact', 'ice', 'snow']
FRAGS = ['акцентная окраска хвои', 'карликовая форма кроны', 'махровые цветки', 'пёстрые листья', 'осенняя расцветка', 'альпийская разновидность', 'плакучая форма', 'шаровидная стрижка', 'зимостойкий сорт', 'медленный рост', 'яркая окраска плодов', 'декоративная кора', 'повышенная устойчивость к вытаптыванию', 'ароматные листья', 'компактный габитус']

def draw_prop(size, r2):
    s = Spr(size, size)
    cx = size // 2
    kind = r2.randrange(4)
    if kind == 0:
        base_plate(s, cx, size - 3, max(2, size // 5), max(1, size // 8), '#6a5a3a')
        s.rect(cx - 1, max(2, size // 3), 2, max(1, size - size // 3 - 4), s.c('#6a4a2a'))
        s.ell(cx, max(2, size // 4), max(1, size // 3), max(1, size // 5), s.c(r2.choice(['#3f8f4f', '#357a44', '#57a04a'])))
    elif kind == 1:
        s.ell(cx, size - 4, max(1, size // 3), max(1, size // 6), s.c('#8a8f7a'))
        s.ell(cx, size // 2, max(1, size // 3), max(1, size // 4), s.c(r2.choice(['#d9503f', '#e8862e', '#8a5aa5'])))
        if size >= 8: s.ell(cx - 1, size // 2 - 1, max(1, size // 8), max(1, size // 10), s.c('#f2f2f2'))
    elif kind == 2:
        base_plate(s, cx, size - 3, max(2, size // 5), max(1, size // 8), '#7a8a5a')
        s.rect(max(1, cx - size // 4), max(1, size - 3 - size // 3), max(2, size // 2), max(1, size // 8), s.c('#8a6a3a'))
        s.ell(cx, max(1, size - 3 - size // 3), max(1, size // 3), max(1, size // 8), s.c('#c4b090'))
    else:
        s.ell(cx, size - 4, max(1, size // 3), max(1, size // 6), s.c('#c4b090'))
        for k in range(3): s.set(cx - 1 + k, size - 5, s.c('#3a2a14'))
        s.ell(cx, size // 2 + 1, max(1, size // 6), max(1, size // 8), s.c('#4a90c4'))
    s.outline()
    return s.to_obj()

def mk_research():
    R = []
    R.append({'id': 't2', 'n': 'Модернизация II', 'd': 'Позволяет улучшать аттракционы до тира II: больше мест и пропускная способность', 'c': 20, 'req': []})
    R.append({'id': 't3', 'n': 'Модернизация III', 'd': 'Позволяет улучшать аттракционы до тира III: максимум эффективности', 'c': 60, 'req': ['t2']})
    for i in range(8, 25):
        R.append({'id': 'u%d' % i, 'n': 'Чертежи: ' + RIDE_NAMES_RU[i], 'd': 'Открывает постройку: ' + RIDE_DESC_RU[i], 'c': 8 + (i - 8) * 2, 'req': ['t2'] if i <= 17 else ['t3']})
    perks = [
        ('sm1', 'Смазка механизмов', 'Регулярная смазка снижает вероятность поломок на 15%', 10, [], {'brk': 0.85}),
        ('sm2', 'Станции техобслуживания', 'Обслуживание на месте: поломок ещё на 20% меньше', 25, ['sm1'], {'brk': 0.8}),
        ('cap1', 'Широкие платформы', 'Посадка с двух сторон: вместимость +12%', 15, ['t2'], {'cap': 1.12}),
        ('cap2', 'Двойные платформы', 'Два состава на маршруте: вместимость +15%', 35, ['cap1'], {'cap': 1.15}),
        ('joy1', 'Декорации и музыка', 'Аттракционы приносят больше веселья (+10%)', 12, [], {'joy': 1.1}),
        ('joy2', 'Тематические зоны', 'Оформление зон: веселье +15%', 30, ['joy1'], {'joy': 1.15}),
        ('flow1', 'Быстрые очереди', 'Система возврата гостей в очередь: приток гостей +15%', 18, [], {'flow': 1.15}),
        ('flow2', 'Единый билет', 'Безбилетное посещение: приток гостей +20%', 40, ['flow1'], {'flow': 1.2}),
        ('vip', 'VIP-ложа', 'Премиум-обслуживание: веселье гостей +5%', 22, ['joy2'], {'joy': 1.05}),
        ('sec', 'Видеонаблюдение', 'Камеры по всему парку: поломки −10%', 14, [], {'brk': 0.9}),
        ('insp', 'Плановые инспекции', 'Ежедневный осмотр: поломки −8%', 20, ['sm1'], {'brk': 0.92}),
    ]
    for pid, pn, pd, pc, preq, pfx in perks:
        R.append({'id': pid, 'n': pn, 'd': pd, 'c': pc, 'req': preq, 'fx': pfx})
    return R

def draw_map(theme, rnd):
    Wm, Hm = 30, 20
    g = [['g'] * Wm for _ in range(Hm)]
    sx = 15
    for y in range(Hm - 1, 2, -1): g[y][sx] = 'p'
    py = rnd.randrange(4, 7)
    for i in range(3, 27): g[py][i] = 'p'
    for b in range(6):
        by = rnd.randrange(py + 3, Hm - 1)
        bx = rnd.choice([rnd.randrange(3, 10), rnd.randrange(20, 27)])
        ln = rnd.randrange(4, 10)
        step = 1 if bx < sx else -1
        x0, x1 = bx, bx + step * (ln - 1)
        for xx in range(min(x0, x1), max(x0, x1) + 1):
            if 1 <= xx < Wm - 1: g[by][xx] = 'p'
        cx = x0 if abs(x0 - sx) < abs(x1 - sx) else x1
        for yy in range(py, by + 1): g[yy][cx] = 'p'
    for blob in range(rnd.randrange(3, 5)):
        bcx, bcy = rnd.randrange(4, 26), rnd.randrange(3, 17)
        rad = rnd.randrange(1, 3)
        for yy in range(bcy - rad, bcy + rad + 1):
            for xx in range(bcx - rad, bcx + rad + 1):
                if 0 <= yy < Hm and 0 <= xx < Wm and g[yy][xx] == 'g' and (xx - bcx) ** 2 + (yy - bcy) ** 2 <= rad * rad + 1:
                    g[yy][xx] = 'w' if blob % 2 == 0 else 'r'
    for d in ((1, 0), (-1, 0), (0, -1)):
        xx, yy = sx + d[0], (Hm - 1) + d[1]
        if 0 <= xx < Wm and 0 <= yy < Hm and g[yy][xx] in 'wr': g[yy][xx] = 'g'
    g[Hm - 1][sx] = 'E'
    return ''.join(''.join(row) for row in g)

def draw_preview(mapstr, theme):
    th = THEMES[theme][1]
    s = Spr(96, 64)
    s.rect(0, 0, 96, 64, s.c(shade(th['g'][0], -0.35)))
    for y in range(20):
        for x in range(30):
            ch = mapstr[y * 30 + x]
            if ch == 'g': col = th['g'][(x + y) % 3]
            elif ch == 'p': col = th['p'][(x + y) % 3]
            elif ch == 'w': col = th['w']
            elif ch == 'r': col = th['r']
            else: col = '#d9503f'
            s.rect(3 + x * 3, 2 + y * 3, 3, 3, s.c(col))
    for k in range(14):
        pass
    s.outline()
    return s.to_obj()

SCEN_TABLE = [
 ('Пустырь у шоссе', 'Заброшенный участок у оживлённого шоссе. Постройте первые аттракционы и привлеките первых гостей.', 0, 3000, 5, 6, [('rides', 3)], [3, 4, 6]),
 ('Первая карусель', 'Парк начинает работать. Окупите вложения и расширьте коллекцию.', 0, 3500, 5, 8, [('cash', 6000), ('rides', 4)], [6000, 8000, 12000]),
 ('Лужайка у озера', 'Рядом озеро привлекает прогулочников. Соберите 30 гостей одновременно.', 0, 4000, 5, 10, [('guests', 30), ('rides', 5)], [30, 45, 60]),
 ('Сезон открытий', 'Гости ждут качество. Поднимите рейтинг парка до 6.', 0, 4500, 6, 12, [('rating', 6), ('rides', 6)], [6, 7, 8]),
 ('Пляжный клочок', 'Кусок берега и толпа курортников. Заработайте капитал.', 1, 5000, 6, 12, [('cash', 15000), ('guests', 50)], [15000, 20000, 30000]),
 ('Курортный сезон', 'Пик лета: жажда растёт, гости требуют напитков и тени.', 1, 5500, 7, 14, [('guests', 70), ('rating', 6.5)], [70, 90, 120]),
 ('Лесной кордон', 'Старый лесной кордон переоборудуют под парк. Девять аттракционов!', 2, 6000, 6, 14, [('rides', 9), ('rating', 7)], [9, 11, 13]),
 ('Тропы в чаще', 'Грибники сбиваются с пути — направьте их в парк.', 2, 6000, 7, 16, [('guests', 100), ('cash', 30000)], [100, 140, 180]),
 ('Зимняя опушка', 'Первый зимний парк. Утеплите аттракционы и поднимите рейтинг.', 3, 7000, 6, 16, [('rating', 7.5), ('rides', 10)], [7.5, 8.2, 9]),
 ('Городок снеговиков', 'Праздничная ярмарка: гости едут за атмосферой.', 3, 8000, 7, 18, [('cash', 60000), ('guests', 130)], [60000, 80000, 110000]),
 ('Набережная', 'Золотая набережная: высокие цены, высокие требования.', 1, 8000, 8, 18, [('guests', 160), ('rating', 8)], [160, 200, 250]),
 ('Глубина чащи', 'В центре леса строят крупный парк. Тринадцать аттракционов.', 2, 9000, 8, 20, [('rides', 13), ('cash', 90000)], [13, 15, 18]),
 ('Ледяное плато', 'Экстрим на морозе: рейтинг 8.5 и толпы гостей.', 3, 10000, 8, 20, [('rating', 8.5), ('guests', 200)], [8.5, 9, 9.4]),
 ('Большой пляж', 'Главный пляж региона: 260 гостей и большая касса.', 1, 12000, 9, 22, [('guests', 260), ('cash', 150000)], [260, 320, 400]),
 ('Каньон аттракционов', 'Скальный каньон идеально подходит для башен падения.', 0, 12000, 9, 22, [('rides', 15), ('rating', 8.5)], [15, 17, 20]),
 ('Снежная долина', 'Крупный горнолыжный курорт решил добавить парк развлечений.', 3, 15000, 9, 24, [('cash', 250000), ('guests', 350)], [250000, 320000, 420000]),
 ('Изумрудный бор', 'Элитный лесной парк: рейтинг 9 и семнадцать аттракционов.', 2, 16000, 10, 24, [('rating', 9), ('rides', 17)], [9, 9.2, 9.5]),
 ('Ривьера', 'Международный курорт: сотни гостей и большая касса.', 1, 20000, 10, 26, [('guests', 450), ('cash', 400000)], [450, 550, 700]),
 ('Панорама', 'Холм с лучшим видом в округе: почти идеальный рейтинг.', 0, 22000, 10, 28, [('rating', 9.3), ('guests', 600), ('rides', 19)], [9.3, 9.4, 9.5]),
 ('Мега-Парк', 'Финальный вызов: легендарный парк с рейтингом 9.5, 800 гостей и 20 аттракционами.', 3, 30000, 12, 36, [('rating', 9.5), ('guests', 800), ('rides', 20)], [9.5, 9.7, 9.9]),
]
SCEN_MON = {0: 3, 1: 6, 2: 8, 3: 11}

def build_scenarios():
    out = []
    rnd = random.Random(SEED + 555)
    for i, (nm, d, theme, cash, entry, months, goals, stars) in enumerate(SCEN_TABLE):
        m = draw_map(theme, rnd)
        prev = draw_preview(m, theme)
        out.append({'n': nm, 'd': d, 'theme': theme, 'seed': SEED + i * 7919, 'cash': cash, 'entry': entry,
                    'mon': SCEN_MON[theme], 'year': 2025, 'months': months,
                    'goals': [{'k': k, 'v': v} for k, v in goals], 'stars': stars, 'map': m, 'prev': prev})
    return out

def mk_extra(vk, kind, r2, size, num):
    if size == 32:
        obj = draw_decor(kind, r2, vk % 9)
        nm = DECOR_KIND_NAMES.get(kind, 'Декор')
        nm = nm + ' (вариант %d)' % num
    else:
        obj = draw_prop(size, r2)
        nm = ['Мяч декоративный', 'Клумба-вазон', 'Скамеечка малая', 'Поилка для голубей'][vk % 4] + ' (тип %d)' % (num % 9 + 1)
    obj['n'] = nm
    obj['cost'] = 40 + (vk * 7) % 130
    return obj

def main():
    rnd = random.Random(SEED)
    rides = []
    for i, d in enumerate(RIDE_DEFS):
        nm, _d, tr, na, cost, up, cap, rate, brk, wear, cat, arch, mn, ac = d
        spr = [draw_ride(arch, t, mn, ac, rnd) for t in range(3)]
        rides.append({'n': RIDE_NAMES_RU[i], 'd': RIDE_DESC_RU[i], 'tr': tr, 'na': na, 'cost': cost, 'up': up,
                      'cap': cap, 'rate': rate, 'brk': brk, 'wear': wear, 'cat': cat, 'arch': arch,
                      'res': ('u%d' % i) if i >= 8 else None, 'spr': spr})
    shop_cols = {'food': ('#d9503f', '#f2c53d'), 'drink': ('#4a90c4', '#f2f2f2'), 'lux': ('#8a5aa5', '#f2c53d'), 'toilet': ('#3a7ac4', '#8ad0f0')}
    shops = []
    for i, (nm, good, price, cst, cost) in enumerate(SHOP_DEFS):
        mn, ac = shop_cols[good]
        spr = [draw_shop(t, mn, ac, good) for t in range(2)]
        shops.append({'n': nm, 'good': good, 'price': price, 'cst': cst, 'cost': cost, 'res': None, 'spr': spr})
    tiles = {'themes': []}
    for t in range(4):
        tiles['themes'].append({'g': [draw_ground(t, v, rnd) for v in range(3)],
                                'p': [draw_path(t, v, rnd) for v in range(3)],
                                'r': [draw_relief(t, 0, rnd), draw_relief(t, 1, rnd)]})
    guests = []
    for i in range(16):
        prop = ['drink', 'food', None][(i + rnd.randrange(3)) % 3] if i % 3 == 2 else None
        guests.append(draw_person(GUEST_COLS[i], SKIN[i % len(SKIN)], HAIR[i % len(HAIR)], 'guest', rnd, prop))
    for k in STAFF_ORDER:
        guests.append(draw_person('#c4b090', SKIN[1], HAIR[0], k, rnd, None))
    for i in range(9):
        guests.append(draw_person(GUEST_COLS[(i * 5 + 2) % len(GUEST_COLS)], SKIN[i % len(SKIN)], HAIR[i % len(HAIR)], 'guest', rnd, ['drink', 'food', None][i % 3]))
    icons = [draw_icon(i) for i in range(45)] + [draw_logo()]
    decor = []
    for nm, kind, cost in DECOR_DEFS:
        obj = draw_decor(kind, rnd, 0)
        obj['n'] = nm
        obj['cost'] = cost
        decor.append(obj)
    scen = build_scenarios()
    events = mk_events()
    thoughts = mk_thoughts()
    research = mk_research()
    tpl = open('template.html', encoding='utf-8').read()
    base = tpl
    for ph, data in (('__RIDES__', rides), ('__SHOPS__', shops), ('__TILES__', tiles), ('__GUESTS__', guests),
                     ('__ICONS__', icons), ('__DECOR__', decor), ('__SCENARIOS__', scen), ('__EVENTS__', events),
                     ('__THOUGHTS__', thoughts), ('__RESEARCH__', research)):
        base = base.replace(ph, json.dumps(data, ensure_ascii=False, separators=(',', ':')))
    def build(extras):
        return base.replace('__EXTRA__', '[' + ','.join(extras) + ']')
    extras = []
    f = build(extras)
    gap = TARGET - len(f.encode('utf-8'))
    stats = []
    print('base gap:', gap)
    vk = 0
    while gap > 480:
        vk += 1
        if gap > 1700:
            kind = EXTRA_KINDS[vk % len(EXTRA_KINDS)]
            r2 = random.Random(SEED + vk * 977)
            obj = mk_extra(vk, kind, r2, 32, vk)
            j = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
            L = len(j.encode('utf-8'))
            if L + 1 > gap - 480: break
            extras.append(j)
            stats.append((obj['n'], L))
            f = build(extras)
            gap = TARGET - len(f.encode('utf-8'))
            continue
        placed = False
        for size in (24, 20, 16, 12, 10, 8, 6, 4):
            r2 = random.Random(SEED * 7 + vk * 131)
            obj = mk_extra(vk, PROP_KINDS[vk % len(PROP_KINDS)], r2, size, vk)
            j = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
            L = len(j.encode('utf-8'))
            if L + 1 <= gap - 4:
                if gap - (L + 1) > 520 and size not in (4, 6):
                    continue
                pad = gap - (L + 1)
                if pad > 8:
                    want = min(pad - 6, 460)
                    frags = []
                    total = 0
                    fi = vk
                    while total < want:
                        fr = FRAGS[fi % len(FRAGS)]
                        add = len((', ' + fr).encode('utf-8'))
                        if total + add > want: break
                        frags.append(fr)
                        total += add
                        fi += 1
                    if frags: obj['d'] = 'Разновидность: ' + ', '.join(frags) + '.'
                    j = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
                    L = len(j.encode('utf-8'))
                if L + 1 <= gap:
                    extras.append(j)
                    stats.append((obj['n'], L))
                    placed = True
                    break
        if not placed:
            r2 = random.Random(SEED + vk * 313)
            obj = mk_extra(vk, PROP_KINDS[vk % len(PROP_KINDS)], r2, 4, vk)
            j = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
            if len(j.encode('utf-8')) + 1 <= gap:
                extras.append(j)
                stats.append((obj['n'], len(j.encode('utf-8'))))
                f = build(extras)
                gap = TARGET - len(f.encode('utf-8'))
                continue
            print('WARN: cannot fit extra at gap', gap)
            break
        f = build(extras)
        gap = TARGET - len(f.encode('utf-8'))
    tail = TARGET - len(f.encode('utf-8'))
    if tail < 0 or tail > TAIL_MAX:
        print('ERROR: tail out of range:', tail)
        sys.exit(1)
    f = f + '\n' * tail
    open('index.html', 'w', encoding='utf-8', newline='').write(f)
    size = len(open('index.html', 'rb').read())
    print('extras:', len(extras), 'tail newlines:', tail)
    print('FINAL SIZE:', size, 'OK' if size == TARGET else 'MISMATCH')
    def bl(name, arr):
        b = len(json.dumps(arr, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
        print('%-12s %6d bytes' % (name, b))
    bl('rides', rides)
    bl('shops', shops)
    bl('tiles', tiles)
    bl('guests', guests)
    bl('icons', icons)
    bl('decor', decor)
    bl('extras', [json.loads(e) for e in extras])
    bl('scen', scen)
    bl('events', events)
    bl('thoughts', thoughts)
    bl('research', research)
    print('template(engine):', len(tpl.encode('utf-8')))
    for ph in ('__RIDES__', '__SHOPS__', '__TILES__', '__GUESTS__', '__ICONS__', '__DECOR__', '__EXTRA__', '__SCENARIOS__', '__EVENTS__', '__THOUGHTS__', '__RESEARCH__'):
        if ph in open('index.html', encoding='utf-8').read():
            print('WARN: placeholder left:', ph)

STAFF_ORDER = ['jan', 'mec', 'ent', 'sec', 'ven']

if __name__ == '__main__':
    main()
