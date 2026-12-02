#!/usr/bin/env python3
import json, math, random
TAU = math.pi*2

SPR_SIZE = 40

class Spr:
    def __init__(self):
        self.w = SPR_SIZE; self.h = SPR_SIZE
        self.g = [[0]*self.w for _ in range(self.h)]
        self.pal = []
    def idx(self, col):
        if col in self.pal: return self.pal.index(col)+1
        if len(self.pal) >= 15: return self.pal.index(min(self.pal, key=lambda c: col_dist(c,col)))+1
        self.pal.append(col); return len(self.pal)
    def px(self, x, y, col):
        if 0 <= x < self.w and 0 <= y < self.h:
            if not col: self.g[y][x] = 0
            else: self.g[y][x] = self.idx(col)
    def get(self, x, y):
        return self.g[y][x] if 0 <= x < self.w and 0 <= y < self.h else 0
    def ellipse(self, cx, cy, rx, ry, col):
        for y in range(self.h):
            for x in range(self.w):
                if ((x-cx)/rx)**2 + ((y-cy)/ry)**2 <= 1: self.px(x, y, col)
    def ring(self, cx, cy, rx, ry, col):
        for y in range(self.h):
            for x in range(self.w):
                v = ((x-cx)/rx)**2 + ((y-cy)/ry)**2
                if .55 <= v <= 1: self.px(x, y, col)
    def rect(self, x0, y0, w, h, col):
        for y in range(y0, y0+h):
            for x in range(x0, x0+w): self.px(x, y, col)
    def line(self, x0, y0, x1, y1, col, thick=1):
        steps = int(max(abs(x1-x0), abs(y1-y0)))*2+1
        for i in range(steps+1):
            t = i/steps
            x, y = x0+(x1-x0)*t, y0+(y1-y0)*t
            for dx in range(thick):
                for dy in range(thick): self.px(int(x)+dx, int(y)+dy, col)
    def diamond(self, cx, cy, r, col):
        for y in range(self.h):
            for x in range(self.w):
                if abs(x-cx)+abs(y-cy) <= r: self.px(x, y, col)
    def noise(self, rng, cols, n):
        for _ in range(n):
            x, y = rng.randrange(self.w), rng.randrange(self.h)
            if self.get(x, y): self.px(x, y, rng.choice(cols))
    def mirror(self):
        for y in range(self.h):
            for x in range(self.w//2):
                v = self.get(x, y)
                if v: self.g[y][self.w-1-x] = v
    def outline(self, col):
        add = []
        for y in range(self.h):
            for x in range(self.w):
                if self.get(x, y): continue
                for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
                    if self.get(x+dx, y+dy): add.append((x, y)); break
        for x, y in add: self.px(x, y, col)
    def data(self):
        d = "".join(format(v, "x") for row in self.g for v in row)
        return {"w": self.w, "h": self.h, "p": self.pal, "d": d}

def col_dist(a, b):
    na, nb = int(a[1:3],16)*65536+int(a[3:5],16)*256+int(a[5:7],16), int(b[1:3],16)*65536+int(b[3:5],16)*256+int(b[5:7],16)
    return abs((na>>16&255)-(nb>>16&255))+abs((na>>8&255)-(nb>>8&255))+abs((na&255)-(nb&255))

def hx(r, g, b): return "#%02x%02x%02x" % (clampi(r), clampi(g), clampi(b))
def clampi(v): return 0 if v < 0 else 255 if v > 255 else int(v)
def shift(col, f):
    n = int(col[1:], 16)
    return hx(((n>>16)&255)*f, ((n>>8)&255)*f, (n&255)*f)

TIER_SUFFIX = ["", "+", " Мастер", " Ветеран", " Легенда"]
def tower_defs():
    T = []
    def tw(n, c, k, d, dmg, rate, rng, x1, x2):
        s = []
        for t in range(5):
            m = 1.65**t
            if k == 7: s.append([0, round(x1*1.6**t), rng, 0, 0])
            elif k == 8: s.append([0, x1+9*t, rng+10*t, 0, 0])
            elif k == 2: s.append([round(dmg*m), round(rate*(1+.12*t), 2), rng*1.6+8*t, min(60, x1+8*t), round(x2+.3*t, 1)])
            elif k == 3: s.append([round(dmg*m*.7), round(rate*(1+.1*t), 2), rng*1.6+8*t, round(x1*1.5**t), round(x2+.4*t, 1)])
            elif k == 4: s.append([round(dmg*m*1.1), round(rate*(1+.08*t), 2), rng*1.6+7*t, 2+t, 0])
            elif k == 6: s.append([round(dmg*m*1.3), round(rate*(1+.06*t), 2), rng*1.6+26*t, .05+.05*t, 0])
            elif k == 1: s.append([round(dmg*m), round(rate*(1+.06*t), 2), rng*1.6+5*t, 26+7*t, 0])
            elif k == 9: s.append([round(dmg*m), round(rate*(1+.1*t), 2), 130+20*t, 0, 0])
            elif k == 10: s.append([round(dmg*m), round(rate*(1+.14*t), 2), rng*1.6+10*t, 14+4*t, 0])
            else: s.append([round(dmg*m*1.15), round(rate*(1+.12*t), 2), rng*1.6+9*t, 0, 0])
        T.append({"n": n, "c": c, "k": k, "d": d,
                  "t": [n.split(" ")[0]+TIER_SUFFIX[i] for i in range(5)], "s": s})
    tw("Башня Стрелок", 60, 0, "Надёжная скорострельная стрелковая башня — основа любой обороны.", 12, 1.7, 95, 0, 0)
    tw("Пушка", 110, 1, "Чугунное ядро взрывается, задевая всех вокруг. Не достаёт летающих.", 22, 0.55, 105, 0, 0)
    tw("Морозная Башня", 90, 2, "Ледяные снаряды замедляют врагов — дай остальным время расстрелять их.", 6, 0.9, 95, 25, 1.3)
    tw("Ядовитый Плеватель", 100, 3, "Химические снаряды травят броню ядом, игнорируя её.", 5, 1.0, 100, 6, 2.0)
    tw("Башня Тесла", 150, 4, "Цепная молния перескакивает между врагами.", 14, 0.8, 100, 2, 0)
    tw("Лазерный Резак", 180, 5, "Луч света мгновенно бьёт цель и почти не обращает внимания на броню.", 18, 1.1, 110, 0, 0)
    tw("Снайперская Вышка", 160, 6, "Бьёт по самой жирной цели через полкарты. Шанс крита.", 45, 0.4, 170, 0.05, 0)
    tw("Монетный Двор", 120, 7, "Не стреляет, но приносит золото каждые 5 секунд. Вложение в будущее.", 0, 0, 60, 12, 0)
    tw("Командный Центр", 170, 8, "Аура усиливает урон всех башен рядом. Сила в координации.", 0, 0, 90, 10, 0)
    tw("Радарная Станция", 130, 9, "Раскрывает невидимок и бьёт импульсом по площади.", 8, 0.7, 85, 0, 0)
    tw("Зенитный Комплекс", 145, 10, "Зенитный автомат. Только воздух, зато какой темп.", 7, 2.4, 120, 0, 0)
    tw("Гаубица «Молот»", 260, 1, "Тяжёлая осадная гаубица: огромный сплэш по земле.", 55, 0.4, 130, 0, 0)
    tw("Криогенный Излучатель", 230, 2, "Почти останавливает врагов в радиусе действия.", 12, 1.0, 105, 38, 1.8)
    tw("Химическая Мортира", 250, 3, "Концентрированные реагенты: яд выедает даже титанов.", 10, 0.9, 115, 14, 3.0)
    tw("Гроза «Перун»", 310, 4, "Разряд бьёт по цепочке из пяти и более врагов.", 40, 0.7, 115, 5, 0)
    tw("Плазменная Пушка", 350, 5, "Сгусток плазмы выжигает всё, до чего дотянется.", 55, 1.3, 120, 0, 0)
    tw("Царь-Вышка", 380, 6, "Легендарный снайпер: один выстрел — одна драма.", 130, 0.35, 210, 0.1, 0)
    tw("Банк «Солид»", 300, 7, "Крупные дивиденды каждые 5 секунд. Деньги решают.", 0, 0, 60, 45, 0)
    tw("Аурум-Маяк", 330, 8, "Золотая аура: башни рядом бьют заметно больнее.", 0, 0, 110, 18, 0)
    tw("Гатлинг «Шершень»", 280, 0, "Шквал свинца: рекордная скорострельность среди стволов.", 9, 4.2, 100, 0, 0)
    return T

def enemy_defs():
    E = []
    def en(n, h, sp, b, d, **kw): E.append(dict(n=n, h=h, sp=round(sp*0.8), b=b, d=d, sz=kw.get("sz", 1),
        ar=kw.get("ar", 0), f=kw.get("f", 0), i=kw.get("i", 0), r=kw.get("r", 0), sh=kw.get("sh", 0),
        he=kw.get("he", 0), spl=kw.get("spl"), dg=kw.get("dg", 0), boss=kw.get("boss", 0),
        col=kw.get("col", "#ff5c5c")))
    en("Крыса-разведчик", 26, 62, 4, "Быстрая, мелкая, наглая. Ходит стаями.", col="#c9a27e", sz=.7)
    en("Зелёный Слизень", 40, 40, 6, "Медленный ком желе. При смерти делится надвое.", col="#7dff5c", sz=1, spl=[0, 2])
    en("Орк-пехотинец", 55, 48, 8, "Рядовой зелёной орды.", col="#6fae4a", sz=1)
    en("Летучая мышь", 30, 78, 7, "Летает по прямой — наземным пушкам недоступна.", col="#8a6fbf", sz=.75, f=1)
    en("Жук-броневик", 90, 36, 12, "Хитиновый панцирь держит половину урона.", col="#b0764a", ar=.5, sz=1)
    en("Скелет-пехотинец", 45, 55, 7, "Дешёвый, злой, рассыпается красиво.", col="#e8e6d8", sz=.95)
    en("Зомби", 110, 32, 11, "Медленный, но живучий. Очень живучий.", col="#7f9f5c", sz=1.1)
    en("Дрон-разведчик", 55, 92, 10, "Летающий скоростной зонд.", col="#5cc9e8", sz=.8, f=1)
    en("Гоблин-вор", 60, 66, 9, "Уклоняется от снарядов, но не от яда.", col="#a8d84a", dg=.25, sz=.9)
    en("Паучок-скакун", 50, 84, 9, "Стремительный и скользкий.", col="#6b6b7f", sz=.85)
    en("Каменный Голем", 260, 26, 26, "Идёт медленно, умирает долго.", col="#9a9a8f", ar=.55, sz=1.35)
    en("Потусторонний Дух", 70, 52, 14, "Невидим без радара. Ненавидит радар.", col="#b8d8ff", i=1, sz=.95)
    en("Лютый Волк", 80, 104, 13, "Скорость волчьей стаи.", col="#8f8f9a", sz=.95)
    en("Рыцарь Тьмы", 220, 44, 24, "Тёмный доспеш гасит физический урон.", col="#5c5c7f", ar=.45, sz=1.15)
    en("Гарпия", 120, 86, 17, "Летает и уворачивается.", col="#e87f9f", f=1, dg=.15, sz=1)
    en("Шаман Племени", 130, 46, 18, "Лечит соседей — убивай первым.", col="#5ce89f", he=.03, sz=1)
    en("Слизень-Король", 420, 30, 40, "Делится на троих. Мажордом желе.", col="#4adf7f", sz=1.5, spl=[1, 3])
    en("Некромант", 240, 40, 30, "Щит, регенерация и лечение свиты.", col="#9f5ce8", sh=.5, r=3, he=.02, sz=1.1)
    en("Стальная Черепаха", 520, 20, 45, "Броня 70%. Лучше зовите лазер.", col="#7f9fbf", ar=.7, sz=1.3)
    en("Виверна", 300, 78, 36, "Летающий танк с чешуёй.", col="#e85c5c", f=1, ar=.3, sz=1.2)
    en("Ассасин Тени", 160, 88, 26, "Невидим и стремителен.", col="#4a4a5c", i=1, sz=.95)
    en("Палач", 480, 38, 48, "Идёт рубить портал. Медленно и страшно.", col="#bf4a4a", sz=1.35)
    en("Личинка Пустоты", 90, 56, 12, "Лопается на четырёх личинках поменьше.", col="#d8ff5c", sz=.9, spl=[22, 4])
    en("Каменный Страж", 400, 30, 40, "Ожившая кладка крепостной стены.", col="#afaf9f", ar=.6, sz=1.25)
    en("Феникс", 350, 84, 42, "Летает и восстаёт из пепла — лечится на лету.", col="#ffb02e", f=1, r=6, sz=1.15)
    en("Призрак Стража", 200, 62, 30, "Невидимый уклончивый фантом.", col="#cfe8ff", i=1, dg=.2, sz=1)
    en("ТИТАН Бездны", 1400, 24, 120, "Босс. Медленный гора мышц. Двигайся, оборона!", col="#ff4a4a", boss=1, sz=1.8, ar=.35)
    en("Древний Дракон", 1100, 58, 130, "Летающий босс. Зенитки, срочно!", col="#ff7f2e", boss=1, f=1, sz=1.7, ar=.25)
    en("Лич Мороза", 950, 34, 125, "Босс-некромант: щит, лечение свиты.", col="#5c8fff", boss=1, sh=.6, he=.03, r=4, sz=1.6)
    en("Пожиратель Миров", 2000, 26, 180, "Финальный босс. Умирая, изрыгает титанов.", col="#c94aff", boss=1, sz=2, spl=[26, 2])
    return E

THEMES = [
    ("Зелёные Луга",      "#3f7a3a", "#8fbb5c", "#c9b06a", "#5c9f4a", "#2e5c2e"),
    ("Песчаный Тракт",    "#c2a25c", "#e0c98a", "#b08d4a", "#d4b06a", "#8f7a3a"),
    ("Осенний Лес",       "#8f5c2e", "#c9884a", "#a06a3a", "#e0a05c", "#5c3a1a"),
    ("Ледяной Перевал",   "#7fb8d8", "#cfeaff", "#9fc8e8", "#e8f6ff", "#4a7f9f"),
    ("Лавовые Пустоши",   "#4a2a2a", "#8f5c3a", "#3a2a2a", "#e86a3a", "#2a1a1a"),
    ("Токсичные Топи",    "#4a6a2a", "#7f9f4a", "#5c7f3a", "#b8e83a", "#2a3f1a"),
    ("Каменное Плато",    "#7a7a72", "#a8a89a", "#8f8f82", "#c9c9b8", "#4a4a44"),
    ("Грибной Лес",       "#5c3a6a", "#9f6ac9", "#7a4a8f", "#e8a8ff", "#3a2450"),
    ("Золотая Саванна",   "#b8952e", "#e0c25c", "#c9a83a", "#f6e08a", "#7f6a1a"),
    ("Алые Пустоши",      "#8f3a3a", "#c95c5c", "#a84242", "#ff9f8a", "#5c1f1f"),
    ("Изумрудная Долина", "#2e8f5c", "#5cc98f", "#3aa870", "#a8ffcf", "#1a5c3a"),
    ("Ночные Пустоши",    "#2a2a4a", "#4a4a7f", "#3a3a5c", "#8f8fff", "#14142a"),
    ("Коралловый Риф",    "#e87f9f", "#ffc9d8", "#ff9fb8", "#ffe8f0", "#b84a6a"),
    ("Пепельная Земля",   "#5c5c5c", "#8a8a8a", "#6f6f6f", "#b8b8b8", "#3a3a3a"),
    ("Джунгли Развратa",  "#1f6a3a", "#4aaf5c", "#2e8f4a", "#8fff5c", "#0f3a1f"),
    ("Мёрзлые Скалы",     "#6a8fa8", "#a8c9de", "#7fa8bf", "#d8ecff", "#3a5c72"),
    ("Вулканический Разлом", "#3a2a3a", "#7f4a5c", "#5c3a4a", "#ff6a4a", "#1f141f"),
    ("Небесные Острова",  "#8fc9e8", "#d8f2ff", "#a8dcf0", "#ffffff", "#5c9fc9"),
    ("Багровая Пустошь",  "#6a2a3a", "#a84a5c", "#8f3a4a", "#ff8a9f", "#3a141f"),
    ("Бездна Хаоса",      "#2a1a3a", "#5c3a8f", "#3a2a5c", "#c95cff", "#140a1f"),
]

def gen_path(rng, mi):
    rows = list(range(2, 12))
    r0 = rng.choice(rows)
    turns = rng.randint(3, 5)
    cols = sorted(rng.sample(range(4, 17), turns))
    path = [[0, r0]]
    x, y = 0, r0
    dirn = 1 if rng.random() < .5 else -1
    for i, cx in enumerate(cols):
        x = cx
        path.append([x, y])
        ny = clampi2(y + dirn*rng.randint(3, 7), 1, 12)
        if ny == y: ny = clampi2(y - dirn*4, 1, 12)
        y = ny
        path.append([x, y])
        dirn = -dirn
    path.append([19, y])
    clean = [path[0]]
    for p in path[1:]:
        if p != clean[-1]: clean.append(p)
    return clean

def clampi2(v, a, b): return a if v < a else b if v > b else int(v)
def clampf(v, a, b): return a if v < a else b if v > b else v

def shade_hex(hxcol, f):
    n = int(hxcol[1:], 16)
    return hx(((n>>16)&255)*f, ((n>>8)&255)*f, (n&255)*f)

BOSS_POOL = [26, 27, 28, 29]
def gen_waves(rng, mi):
    allow = min(25, 6 + int(mi*1.2))
    pool = [i for i in range(allow) if i not in BOSS_POOL and not EDEF[i]["f"] and not EDEF[i]["i"]]
    fly = [i for i in range(allow) if EDEF[i]["f"]]
    inv = [i for i in range(allow) if EDEF[i]["i"]]
    wv = []
    for w in range(1, 31):
        groups = []
        if w % 5 == 0:
            picks = [0] if mi < 6 else ([0, 1] if mi < 12 else [1, 2, 3])
            if w < 15:
                picks = [c for c in picks if not EDEF[BOSS_POOL[c]]["f"]] or [0]
            if w < 10:
                picks = [c for c in picks if EDEF[BOSS_POOL[c]]["h"] <= 1500] or [0]
            b = BOSS_POOL[rng.choice(picks)]
            groups.append([b, 1 + (1 if mi >= 12 and w >= 25 else 0), 2.5])
            if pool: groups.append([rng.choice(pool), 6 + w//2, .8])
        else:
            ramp = [i for i in pool if EDEF[i]["h"] <= 35 + w*22]
            if not ramp: ramp = pool[:3]
            n = rng.randint(2, 3)
            picked = rng.sample(ramp, min(n, len(ramp)))
            for ei in picked:
                cnt = clampi2(int(6 + w*0.8 - EDEF[ei]["h"]*0.03), 3, 24)
                groups.append([ei, cnt, round(clampf(0.9 - w*0.012, 0.35, 0.9), 2)])
            if w >= 4 and fly and rng.random() < .5:
                framp = [i for i in fly if EDEF[i]["h"] <= 60 + w*30] or fly[:1]
                groups.append([rng.choice(framp), 4 + w//2, .6])
            if w >= 6 and inv and rng.random() < .3:
                iramp = [i for i in inv if EDEF[i]["h"] <= 60 + w*30] or inv[:1]
                groups.append([rng.choice(iramp), 3 + w//3, .9])
        wv.append(groups)
    return wv

def top_light(col): return shift(col, 1.28)
def side_dark(col): return shift(col, .62)
def side_darker(col): return shift(col, .45)
def outline_col(col): return shift(col, .32)

def ellipse25(s, cx, cy, rx, ry, col):
    for y in range(s.h):
        for x in range(s.w):
            v = ((x-cx)/rx)**2 + ((y-cy)/ry)**2
            if v <= 1:
                s.px(x, y, top_light(col) if y < cy - ry*.15 else (side_darker(col) if v > .82 or y > cy + ry*.55 else col))
def rect25(s, x0, y0, w, h, col):
    for y in range(y0, y0+h):
        for x in range(x0, x0+w):
            if y == y0 or x == x0: s.px(x, y, top_light(col))
            elif y == y0+h-1 or x == x0+w-1: s.px(x, y, side_darker(col))
            else: s.px(x, y, col)
def diamond25(s, cx, cy, r, col):
    for y in range(s.h):
        for x in range(s.w):
            d = abs(x-cx) + abs(y-cy)*1.6
            if d <= r:
                s.px(x, y, top_light(col) if y < cy-r*.2 else (side_darker(col) if d > r*.75 else col))
def iso_base(s, cx, cy, rx, ry, col, depth):
    for y in range(int(cy+ry), min(s.h, int(cy+ry+depth))):
        for x in range(s.w):
            t = (y - cy - ry) / depth
            v = ((x-cx)/rx)**2 + 1
            if abs(x-cx) <= rx*(1 - t*.25):
                s.px(x, y, side_dark(col) if x < cx else side_darker(col))
    for y in range(s.h):
        for x in range(s.w):
            if ((x-cx)/rx)**2 + ((y-cy)/ry)**2 <= 1:
                s.px(x, y, top_light(col) if y < cy else col)
def cyl25(s, cx, ytop, r, h, col):
    for y in range(ytop, ytop+h):
        for x in range(s.w):
            if abs(x-cx) <= r:
                rel = (x-cx)/r
                if rel < -.6: s.px(x, y, top_light(col))
                elif rel > .6: s.px(x, y, side_darker(col))
                else: s.px(x, y, col)
    ellipse25(s, cx, ytop, r, max(2, r//2), col)
def shade_col_by_x(s, x, base):
    return top_light(base) if x < 13 else (side_darker(base) if x > 26 else side_dark(base))

def tower_sprite(kind, tier, seed, acc):
    rng = random.Random(seed)
    s = Spr()
    body_cols = ["#9f4a4a","#8f8f9f","#5cb8d8","#7fbf5c","#c9b84a","#b86ad8","#d8d8e8",
                 "#d84a8f","#5c5c7f","#4a9f8f","#e8955c","#7f5c3a","#8fd8ff","#a86a3a",
                 "#ff8f4a","#ff5c9f","#ffd257","#d84a4a","#5cff8f","#c94aff"]
    base = body_cols[kind % len(body_cols)]
    metal = "#8a8f9f"; gold = "#ffd257"
    iso_base(s, 20, 28, 15, 7, metal, 7)
    if tier >= 3:
        for k in range(4):
            a = k/4*TAU + .6
            s.px(int(20+11*math.cos(a)), int(28+5*math.sin(a)), side_darker(metal))
    if tier >= 4:
        for k in range(8):
            a = k/8*TAU
            s.px(int(20+13*math.cos(a)), int(28+6*math.sin(a)), gold)
    if tier >= 5:
        for k in range(6):
            a = k/6*TAU + .3
            s.px(int(20+15*math.cos(a)), int(28+7*math.sin(a)), top_light(gold))
    cx, ty = 20, 14
    if kind == 0:
        cyl25(s, cx, ty, 6, 12, base)
        rect25(s, cx-2, ty-8, 4, 9, side_dark(base))
    elif kind == 1 or kind == 11:
        cyl25(s, cx, ty, 8, 10, base)
        rect25(s, cx-3, ty-6, 6, 14, side_dark(shift(base,.7)))
        ellipse25(s, cx, ty-6, 3, 2, side_darker(base))
    elif kind == 2:
        cyl25(s, cx, ty, 6, 10, base)
        diamond25(s, cx, ty-7, 6, "#7fd8ff")
        s.px(cx, ty-11, "#ffffff"); s.px(cx-1, ty-10, "#ffffff")
    elif kind == 3:
        cyl25(s, cx, ty, 6, 9, base)
        ellipse25(s, cx, ty-5, 4, 3, "#8dff6a")
        rect25(s, cx-1, ty-10, 2, 5, side_dark(base))
        for dx, dy in ((-3,-9),(3,-7),(0,-12)): s.px(cx+dx, ty+dy, "#c9ff8a")
    elif kind == 4:
        rect25(s, cx-2, ty-4, 4, 14, shift(base,.8))
        for k in range(3): ellipse25(s, cx, ty-2+k*4, 5, 2, top_light(base))
        ellipse25(s, cx, ty-9, 3, 3, "#c9e8ff")
    elif kind == 5:
        cyl25(s, cx, ty, 6, 10, base)
        ellipse25(s, cx, ty-6, 4, 3, "#ff5c9f")
        rect25(s, cx+2, ty-9, 2, 6, side_dark(base))
    elif kind == 6:
        rect25(s, cx-3, ty, 6, 12, base)
        rect25(s, cx-1, ty-14, 2, 15, side_dark(base))
        rect25(s, cx-2, ty-15, 4, 3, top_light(base))
    elif kind == 7:
        for k in range(3):
            ellipse25(s, cx, 24-k*4, 6-k, 3, gold if k % 2 == 0 else shift(gold,.8))
        s.px(cx-2, 14, "#fff2b0"); s.px(cx+1, 18, "#fff2b0")
    elif kind == 8:
        iso_base(s, 20, 26, 10, 5, gold, 4)
        ellipse25(s, 20, 16, 4, 4, top_light(gold))
        s.ring(20, 16, 7, 5, shift(gold,.85))
    elif kind == 9:
        rect25(s, cx-1, ty, 3, 13, shift(base,.8))
        for k in range(7):
            a = -1.2 + k*.4
            s.px(int(cx+8*math.cos(a)), int(ty-4+8*math.sin(a)), top_light(base))
        s.px(cx+7, ty-8, "#ff5c5c")
    elif kind == 10:
        cyl25(s, cx, ty, 6, 10, base)
        rect25(s, cx-5, ty-7, 3, 8, side_dark(base))
        rect25(s, cx+2, ty-7, 3, 8, side_dark(base))
    else:
        cyl25(s, cx, ty, 6, 12, base)
        rect25(s, cx-2, ty-8, 4, 9, side_dark(base))
    if tier >= 2:
        rect25(s, 10, 20, 3, 6, shift(base,.85))
        rect25(s, 27, 20, 3, 6, shift(base,.85))
    if tier >= 4:
        rect25(s, 12, 10, 2, 6, gold); rect25(s, 26, 10, 2, 6, gold)
    s.outline(outline_col(base))
    return s

def enemy_sprite(i, seed):
    rng = random.Random(seed)
    d = EDEF[i]
    s = Spr()
    col = d["col"]
    cx = 20
    ground_y = 34
    if not d["f"]:
        ellipse25(s, cx, ground_y+2, 9, 3, shift(col, .3))
    cy = 20 if not d["f"] else 17
    if d["boss"]:
        ellipse25(s, cx, cy, 13, 11, col)
        for sx in (-1, 1):
            for k in range(6):
                s.px(cx+sx*(9+k//2), cy-8+k, side_dark(col))
        for k in range(5): s.px(cx-6+k*3, cy-13, gold := "#ffd257")
    elif d["spl"]:
        ellipse25(s, cx-5, cy+3, 7, 6, col)
        ellipse25(s, cx+5, cy+3, 7, 6, col)
        ellipse25(s, cx, cy-4, 8, 6, top_light(col))
    else:
        rx = int(9*d["sz"]); ry = int(8*d["sz"])
        ellipse25(s, cx, cy, rx, ry, col)
        ellipse25(s, cx, cy-ry, int(rx*.7), int(ry*.6), top_light(col))
    if d["f"]:
        for sx in (-1, 1):
            for k in range(7):
                w = 7 - abs(k-3)
                for j in range(w):
                    s.px(cx+sx*(10+k), cy-6+j, top_light(col) if j < 2 else shift(col, .75))
    if d["ar"]:
        rect25(s, cx-8, cy-6, 16, 4, "#9aa4b8")
        rect25(s, cx-6, cy-1, 12, 3, "#7f8a9f")
    if d["i"]:
        for k in range(0, 14):
            if k % 3 != 0:
                s.px(cx-9+k, cy+8, 0)
    if d["he"]:
        rect25(s, cx-1, cy-2, 2, 6, "#e8ffe8")
        rect25(s, cx-3, cy, 6, 2, "#e8ffe8")
    if d["dg"]:
        for k in range(3):
            s.line(cx-6, cy+2+k*3, cx-1, cy+k*3, side_darker(col))
            s.line(cx-1, cy+k*3, cx+4, cy+2+k*3, side_darker(col))
    if d["sh"]:
        s.ring(cx, cy, 12, 10, "#5db8ff")
    ex = 3
    s.px(cx-ex, cy-2, "#ffffff"); s.px(cx-ex+1, cy-2, "#ffffff")
    s.px(cx+ex-1, cy-2, "#ffffff"); s.px(cx+ex, cy-2, "#ffffff")
    s.px(cx-ex, cy-1, "#1a1a2a"); s.px(cx+ex, cy-1, "#1a1a2a")
    s.outline(outline_col(col))
    return s

def ground_sprite(theme, rng, variant):
    name, ground, road, plat, accent, dark = theme
    s = Spr()
    s.rect(0, 0, 40, 40, ground)
    specks = [shift(ground, 1.18), shift(ground, .82)]
    for _ in range(26 + variant*14):
        s.px(rng.randrange(40), rng.randrange(40), rng.choice(specks))
    if variant:
        for _ in range(4):
            gx, gy = rng.randrange(3, 37), rng.randrange(3, 37)
            s.px(gx, gy, accent); s.px(gx, gy-1, accent); s.px(gx-1, gy-2, shift(accent, .8))
    for x in range(40):
        s.px(x, 39, shift(ground, .85)); s.px(39, x, shift(ground, .85))
    return s

def road_sprite(theme, rng):
    name, ground, road, plat, accent, dark = theme
    s = Spr()
    s.rect(0, 0, 40, 40, road)
    for _ in range(20):
        s.px(rng.randrange(40), rng.randrange(40), rng.choice([shift(road, 1.2), shift(road, .8)]))
    for x in range(40):
        s.px(x, 0, shift(road, .7)); s.px(x, 39, shift(road, .7))
    for _ in range(3):
        px, py = rng.randrange(4, 36), rng.randrange(4, 36)
        ellipse25(s, px, py, 2, 1, shift(road, 1.3))
    return s

def deco_sprite(theme, rng, variant):
    name, ground, road, plat, accent, dark = theme
    s = Spr()
    kind = variant % 6
    ellipse25(s, 20, 36, 8, 3, shift(dark, .9))
    if kind == 0:
        rect25(s, 17, 20, 6, 14, shift("#8a5c2e", .9+rng.random()*.3))
        ellipse25(s, 20, 14, 11, 8, shift(accent, .85+rng.random()*.4))
        ellipse25(s, 16, 11, 5, 4, top_light(accent))
    elif kind == 1:
        ellipse25(s, 20, 28, 9, 7, shift(road, .8))
        ellipse25(s, 16, 24, 5, 3, top_light(road))
        rect25(s, 14, 30, 12, 4, shift(road, .55))
    elif kind == 2:
        r = 8 + rng.randint(0, 3)
        diamond25(s, 20, 24, r, plat)
        s.px(18, 20, "#ffffff"); s.px(19, 21, "#ffffff"); s.px(21, 22, "#ffffff")
    elif kind == 3:
        rect25(s, 18, 26, 4, 8, shift(plat, .7))
        ellipse25(s, 20, 22, 7, 5, accent)
        for dx in (-3, 0, 3): s.px(20+dx, 20, top_light(accent))
    elif kind == 4:
        cyl25(s, 20, 22, 6, 12, shift("#8a5c2e", .8))
        for y in (24, 29): s.line(15, y, 25, y, shift("#8a5c2e", .5))
    else:
        rect25(s, 19, 22, 2, 12, "#6a5238")
        diamond25(s, 20, 18, 4, accent)
        s.px(20, 15, "#fff2b0")
    s.outline(outline_col(dark))
    return s

def build_all():
    global TDEF, EDEF, TOWERS_OUT, ENEMIES_OUT, MAPS_OUT, SPR_OUT
    EDEF = enemy_defs()
    TDEF = tower_defs()
    tw = []
    for ti in range(20):
        kind = TDEF[ti]["k"]
        tw.append([tower_sprite(kind, tier, ti*17+tier*7, THEMES[ti][4]).data() for tier in range(1, 6)])
    en = [enemy_sprite(i, 500+i).data() for i in range(30)]
    base_tiles = []
    for mi in range(20):
        rng = random.Random(7000+mi)
        theme = THEMES[mi]
        base_tiles += [ground_sprite(theme, rng, 0).data(), ground_sprite(theme, rng, 1).data(),
                       road_sprite(theme, rng).data()]
        for v in range(4):
            base_tiles.append(deco_sprite(theme, random.Random(9000+mi*10+v), v).data())
    n_extra = EXTRA_COUNT
    extras = []
    extras_by_map = [[] for _ in range(20)]
    for k in range(n_extra):
        mi = k % 20
        spr = deco_sprite(THEMES[mi], random.Random(11000+k), 6 + k).data()
        abs_idx = 140 + len(extras)
        extras.append(spr)
        extras_by_map[mi].append(abs_idx)
    def deco_for(mi, rng):
        base = [140 - 4 + 0]
        base = [mi*7+3, mi*7+4, mi*7+5, mi*7+6] + extras_by_map[mi]
        return rng.choice(base)
    maps = []
    for mi in range(20):
        rng = random.Random(1000+mi)
        name, ground, road, plat, accent, dark = THEMES[mi]
        p = gen_path(rng, mi)
        roadset = set()
        for i in range(1, len(p)):
            x0, y0 = p[i-1]; x1, y1 = p[i]
            x, y = x0, y0
            roadset.add((x, y))
            while (x, y) != (x1, y1):
                x += (x1 > x) - (x1 < x); y += (y1 > y) - (y1 < y)
                roadset.add((x, y))
        bl = []
        cand = [(x, y) for x in range(20) for y in range(14)
                if (x, y) not in roadset and not any((x+dx, y+dy) in roadset for dx in (-1,0,1) for dy in (-1,0,1))]
        rng.shuffle(cand)
        for (x, y) in cand[:rng.randint(12, 18)]:
            bl.append([x, y, deco_for(mi, rng)])
        maps.append({"n": name, "th": [shade_hex(dark, .9), accent], "m": 300+mi*45, "l": 20,
                     "p": p, "bl": bl, "w": gen_waves(rng, mi)})
    TOWERS_OUT = TDEF; ENEMIES_OUT = EDEF; MAPS_OUT = maps
    SPR_OUT = {"tw": tw, "en": en, "tile": base_tiles + extras}

def dumps(obj):
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False)

def sizes():
    return (len(dumps(TOWERS_OUT)), len(dumps(ENEMIES_OUT)), len(dumps(MAPS_OUT)),
            len(dumps(SPR_OUT["tw"])), len(dumps(SPR_OUT["en"])), len(dumps(SPR_OUT["tile"])))

if __name__ == "__main__":
    import sys
    EXTRA_COUNT = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    build_all()
    t, e, m, tw, en, ti = sizes()
    print("towers:", t, "enemies:", e, "maps:", m, "tw_sp:", tw, "en_sp:", en, "tiles(%d):" % len(SPR_OUT["tile"]), ti)
    print("data total:", t+e+m+tw+en+ti)
