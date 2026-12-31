"""Ночная битва под дождём: плавная анимация, камера сверху."""
import math
import random

import pygame

V = pygame.Vector2
SS, FRAMES = 3, 40  # сглаживание и кадры анимации
HORIZON = 250       # меньше число = камера выше
TEAMS = {1: [(165, 35, 40), (130, 25, 35), (190, 65, 40)],
         -1: [(40, 75, 165), (30, 50, 120), (55, 110, 180)]}
STEELS = [(170, 178, 192), (125, 132, 148), (195, 190, 180), (165, 135, 85)]
SKINS = [(225, 180, 140), (195, 145, 110), (150, 105, 75)]
HAIRS = [(60, 35, 20), (30, 25, 22), (170, 120, 50), (150, 150, 150)]
WOOD, GOLD, BLOOD = (105, 70, 40), (220, 180, 80), (110, 12, 18)
troops, archers, cache = [], [], {}


def shade(color, k):
    return [max(0, min(255, int(c * k))) for c in color]


def depth(y):
    """Масштаб по глубине: дальние меньше."""
    return 0.6 + 0.45 * (y - HORIZON) / (640 - HORIZON)


def make_look(rng, side, weapon, y):
    return {"side": side, "weapon": weapon, "color": rng.choice(TEAMS[side]),
            "steel": rng.choice(STEELS), "skin": rng.choice(SKINS),
            "hair": rng.choice(HAIRS), "helmet": rng.randrange(5),
            "armor": rng.randrange(3), "shield": rng.randrange(3),
            "emblem": rng.randrange(3), "beard": rng.random() < 0.5,
            "cape": rng.random() < 0.35, "size": depth(y) * rng.uniform(0.93, 1.07),
            "horse": rng.choice([(110, 68, 40), (50, 40, 38), (175, 165, 150)])}


def render(look, wave):
    """Рисует солдата крупно (лицом вправо) и уменьшает со сглаживанием."""
    art = pygame.Surface((140 * SS, 130 * SS), pygame.SRCALPHA)

    def p(x, y):
        return ((70 + x) * SS, (118 + y) * SS)

    def poly(color, *points):
        pygame.draw.polygon(art, color, [p(*q) for q in points])

    def line(color, a, b, width):
        pygame.draw.line(art, color, p(*a), p(*b), width * SS)
        for end in (a, b):
            pygame.draw.circle(art, color, p(*end), width * SS / 2)

    def circle(color, center, radius, width=0):
        pygame.draw.circle(art, color, p(*center), radius * SS, width * SS)

    color, steel, weapon = look["color"], look["steel"], look["weapon"]
    lift = -22 if weapon == "lance" else 0

    if weapon == "lance":  # конь под всадником
        coat = look["horse"]
        for x, phase in ((-22, 1), (-13, -1), (13, -1), (22, 1)):
            knee = (x + wave * 4 * phase, -13)
            line(shade(coat, 0.7), (x, -28), knee, 6)
            line(shade(coat, 0.6), knee, (x + wave * 6 * phase, -2), 4)
        line((35, 25, 20), (-27, -34), (-39, -12 + wave * 3), 6)
        pygame.draw.ellipse(art, coat, (*p(-30, -43), 60 * SS, 26 * SS))
        poly(coat, (15, -38), (27, -63), (38, -56), (31, -25))
        pygame.draw.ellipse(art, coat, (*p(25, -67), 27 * SS, 15 * SS))
        poly(coat, (29, -64), (31, -74), (36, -65))
        line((35, 25, 20), (27, -64), (15, -38), 5)
        circle((15, 10, 8), (40, -61), 2)
        poly(color, (-20, -40), (12, -40), (16, -18), (-24, -18))
        line(GOLD, (-24, -18), (16, -18), 2)

    if look["cape"]:
        poly(shade(color, 0.55), (-6, -46 + lift), (-24 - wave * 3, -14 + lift),
             (-8, -10 + lift))
    if weapon != "lance":
        for hip, foot in ((-5, -11 - wave * 2), (5, 11 + wave * 2)):
            line((55, 45, 40), (hip, -20), ((hip + foot) / 2, -11), 6)
            line(shade(steel, 0.65), ((hip + foot) / 2, -11), (foot, -2), 5)
            line((35, 25, 18), (foot, -2), (foot + 5, -2), 5)

    poly(color, (-10, -45 + lift), (10, -45 + lift), (12, -18 + lift), (-12, -18 + lift))
    poly(shade(color, 0.65), (-10, -45 + lift), (-3, -45 + lift),
         (-5, -18 + lift), (-12, -18 + lift))  # тень
    if look["armor"] == 0:  # кираса
        poly(steel, (-9, -44 + lift), (9, -44 + lift), (7, -26 + lift), (-7, -26 + lift))
        line(shade(steel, 1.4), (3, -41 + lift), (2, -30 + lift), 2)
    elif look["armor"] == 1:  # кольчуга
        for row in range(5):
            for col in range(6):
                circle(steel, (-8 + col * 3 + row % 2, -41 + row * 4 + lift), 2, 1)
    else:  # накидка с крестом
        line(GOLD, (0, -42 + lift), (0, -22 + lift), 3)
        line(GOLD, (-6, -35 + lift), (6, -35 + lift), 3)
    line((55, 35, 20), (-11, -23 + lift), (11, -23 + lift), 3)
    for x in (-10, 10):
        circle(steel, (x, -42 + lift), 5)

    head = -54 + lift
    circle(look["skin"], (0, head), 8)
    circle((25, 15, 10), (4, head - 1), 1)
    if look["beard"]:
        poly(look["hair"], (-3, head + 3), (8, head + 3), (4, head + 13))
    kind = look["helmet"]
    if kind == 4:  # без шлема
        pygame.draw.circle(art, look["hair"], p(-1, head - 2), 9 * SS,
                           draw_top_left=True, draw_top_right=True)
        line(look["hair"], (-7, head - 2), (-8, head + 6), 4)
    elif kind == 3:  # капюшон
        poly(shade(color, 0.6), (-11, head + 8), (-8, head - 9), (3, head - 12),
             (9, head - 4), (-2, head - 4), (-3, head + 8))
    else:
        poly(steel, (-9, head - 1), (-7, head - 8), (0, head - 11),
             (7, head - 8), (9, head - 1))
        line(shade(steel, 1.35), (-9, head - 1), (10, head - 1), 2)
        if kind == 1:  # плюмаж
            line(color, (0, head - 11), (-8, head - 18), 5)
            line(color, (-8, head - 18), (-15, head - 13 + wave * 2), 4)
        elif kind == 2:  # рога
            for x in (-1, 1):
                poly((225, 215, 190), (x * 6, head - 6), (x * 15, head - 14),
                     (x * 9, head - 3))

    hand = V(14, -31 + lift)
    line(shade(color, 0.8), (8, -41 + lift), hand, 6)
    swing = V(0, -30).rotate(48 + wave * 45)
    tip = hand + swing
    if weapon in ("spear", "lance"):
        x, y = 48 + wave * 9, -34 + lift
        line(WOOD, (-18, -28 + lift), (x, y), 3)
        poly((215, 220, 230), (x, y - 4), (x + 12, y), (x, y + 4))
        poly(color, (x - 8, y), (x - 20, y + 10), (x - 14, y))
    elif weapon == "axe":
        line(WOOD, hand, tip, 4)
        edge = swing.rotate(90).normalize() * 11
        poly(steel, tip, tip + edge - swing * 0.15, tip + edge - swing * 0.45,
             tip - swing * 0.3)
    elif weapon == "bow":
        pygame.draw.arc(art, WOOD, (*p(4, -55), 20 * SS, 46 * SS), -1.5, 1.5, 3 * SS)
        line((220, 220, 200), (15, -54), (6 - wave * 3, -31), 1)
        line((220, 220, 200), (6 - wave * 3, -31), (15, -10), 1)
        line((90, 55, 30), (-12, -44), (-6, -24), 8)  # колчан
    else:
        if weapon == "banner":
            line(WOOD, (-12, -10), (-12, -108), 3)
            f = wave * 4
            poly(color, (-12, -106), (-52, -100 + f), (-42, -90), (-54, -78 - f), (-12, -80))
            circle(GOLD, (-28, -92), 6, 2)
        line((225, 230, 240), hand, tip, 4)
        guard = swing.rotate(90).normalize() * 6
        line(GOLD, hand + guard + swing * 0.15, hand - guard + swing * 0.15, 3)
    circle(look["skin"], hand, 3)

    if weapon not in ("bow", "spear"):  # щиты трёх форм
        x, y = 8, -30 + lift
        if look["shield"] == 0:
            circle(shade(steel, 0.8), (x, y), 12)
            circle(color, (x, y), 9)
        elif look["shield"] == 1:
            poly(shade(steel, 0.8), (x - 10, y - 13), (x + 10, y - 13),
                 (x + 8, y + 4), (x, y + 16), (x - 8, y + 4))
            poly(color, (x - 7, y - 10), (x + 7, y - 10), (x + 5, y + 2),
                 (x, y + 11), (x - 5, y + 2))
        else:
            pygame.draw.rect(art, shade(steel, 0.8), (*p(x - 9, y - 15), 18 * SS, 30 * SS),
                             border_radius=4 * SS)
            pygame.draw.rect(art, color, (*p(x - 6, y - 12), 12 * SS, 24 * SS))
        if look["emblem"] == 0:
            circle(GOLD, (x, y), 4)
        elif look["emblem"] == 1:
            line(GOLD, (x - 5, y - 5), (x + 5, y + 5), 2)
            line(GOLD, (x + 5, y - 5), (x - 5, y + 5), 2)
        else:
            poly(GOLD, (x, y - 7), (x + 5, y), (x, y + 7), (x - 5, y))
    size = (int(140 * look["size"]), int(130 * look["size"]))
    image = pygame.transform.smoothscale(art, size)
    return pygame.transform.flip(image, look["side"] < 0, False)


def blit_soldier(screen, images, x, y, look, phase):
    i = int(phase / math.tau * FRAMES) % FRAMES
    if images[i] is None:  # кадр рисуется один раз, при первом показе
        images[i] = render(look, math.sin(i / FRAMES * math.tau))
    s = look["size"]
    pygame.draw.ellipse(screen, (15, 17, 18), (x - 19 * s, y - 5 * s, 38 * s, 10 * s))
    screen.blit(images[i], (x - images[i].get_width() / 2, y - 118 * s))


def radial(radius, color):
    light = pygame.Surface((radius * 2, radius * 2))
    for r in range(radius, 0, -2):
        pygame.draw.circle(light, shade(color, (1 - r / radius) ** 1.6), (radius, radius), r)
    return light


def glow(screen, light, pos):
    screen.blit(light, light.get_rect(center=pos), special_flags=pygame.BLEND_RGB_ADD)


def build(w, h):
    rng = random.Random(21)
    ground = pygame.Surface((w, h))
    for y in range(h):
        k = min(1, y / HORIZON)
        color = ((7 + 28 * k, 9 + 32 * k, 24 + 48 * k) if y < HORIZON else
                 shade((44, 42, 36), 1 - (y - HORIZON) / (h - HORIZON) * 0.5))
        pygame.draw.line(ground, color, (0, y), (w, y))
    glow(ground, radial(90, (70, 80, 105)), (800, 65))
    pygame.draw.circle(ground, (210, 215, 225), (800, 65), 26)
    for lift, color in ((55, (28, 34, 52)), (28, (20, 27, 35)), (6, (16, 22, 25))):
        points = [(x, HORIZON - lift + rng.randrange(-20, 16)) for x in range(0, w + 80, 80)]
        pygame.draw.polygon(ground, color, [(0, HORIZON + 8), *points, (w, HORIZON + 8)])
    for _ in range(2600):  # грязь и трава
        x, y = rng.randrange(w), rng.randrange(HORIZON + 8, h)
        if rng.random() < 0.3:
            pygame.draw.line(ground, (48, 62, 42), (x, y), (x + rng.randrange(-3, 4), y - 5))
        else:
            pygame.draw.circle(ground, rng.choice([(30, 26, 22), (65, 58, 48)]), (x, y), 1)
    for _ in range(60):  # лужи воды и крови
        x, y = rng.randrange(w), rng.randrange(HORIZON + 20, h - 10)
        water = rng.random() < 0.5
        s = depth(y)
        rect = (x, y, rng.randrange(20, 65) * s, rng.randrange(8, 18) * s)
        pygame.draw.ellipse(ground, (38, 52, 78) if water else BLOOD, rect)
        pygame.draw.arc(ground, (110, 135, 170) if water else (160, 35, 40),
                        rect, 0.4, 2.5, 1)
    for _ in range(30):  # павшие
        x, y = rng.randrange(20, w - 20), rng.randrange(HORIZON + 35, h - 10)
        look = make_look(rng, rng.choice((1, -1)), rng.choice(["sword", "axe"]), y)
        body = pygame.transform.rotate(render(look, 0), 90 * look["side"])
        pygame.draw.ellipse(ground, BLOOD, (x - 30, y - 6, 60 * look["size"], 17))
        body.fill((165, 160, 165, 255), special_flags=pygame.BLEND_RGBA_MULT)
        ground.blit(body, body.get_rect(center=(x, y - 4)))
    cache["ground"] = ground

    weapons = ["sword", "spear", "axe", "lance", "banner"]
    for row, y in enumerate((325, 385, 450, 525, 605)):
        for col in range(5):
            x = 105 + col * 180 + (row % 2) * 45 + rng.randrange(-12, 13)
            pair = [make_look(rng, s, rng.choice(weapons), y) for s in (1, -1)]
            gap = (46 if "lance" in (pair[0]["weapon"], pair[1]["weapon"]) else 31) * depth(y)
            troops.append((y, x, gap, rng.uniform(0, 6.3),
                           [(look, [None] * FRAMES) for look in pair]))
    for side in (1, -1):
        for i in range(5):
            y = HORIZON + 30 + i * 10
            archers.append((480 - side * (450 - i % 2 * 38), y,
                            make_look(rng, side, "bow", y), [None] * FRAMES, rng.random()))
    cache["fire"] = radial(95, (120, 62, 18))
    cache["spark"] = radial(20, (150, 110, 45))
    edge = pygame.Surface((96, 64), pygame.SRCALPHA)
    for x in range(96):
        for y in range(64):
            d = math.hypot((x - 48) / 48, (y - 32) / 32)
            edge.set_at((x, y), (0, 0, 0, int(min(1, max(0, d - 0.6)) * 200)))
    cache["edge"] = pygame.transform.smoothscale(edge, (w, h))


def draw_battle(screen, *_):
    w, h = screen.get_size()
    if "ground" not in cache:
        build(w, h)
    now = pygame.time.get_ticks() / 1000
    screen.blit(cache["ground"], (0, 0))

    for x, y, look, images, shift in archers:
        side, life = look["side"], (now * 0.45 + shift) % 1
        blit_soldier(screen, images, x, y, look, life * math.tau)
        pos = V(x + side * 600 * life, y - 25 - 140 * math.sin(life * math.pi))
        tail = V(side * 15, -11 * math.cos(life * math.pi))
        pygame.draw.aaline(screen, (225, 200, 150), pos - tail, pos)

    for y, x, gap, offset, pair in troops:
        push = math.sin(now * 1.5 + offset) * 6
        phase = (now * 5 + offset) % math.tau
        for i, (look, images) in enumerate(pair):
            blit_soldier(screen, images, x - gap * look["side"] + push, y, look,
                         phase + i * math.pi)
        if abs(math.sin(phase)) > 0.92:  # искры от клинков
            hit = V(x + push, y - 40 * depth(y))
            glow(screen, cache["spark"], hit)
            for i in range(8):
                ray = V(6 + i % 3 * 4, 0).rotate(i * 47 + offset * 60)
                pygame.draw.aaline(screen, (255, 220, 130), hit + ray * 0.4, hit + ray)

    for x in (35, 290, 660, 925):  # костры
        y = 625
        glow(screen, cache["fire"], (x, y - 12))
        for color, size in (((230, 75, 25), 1), ((255, 165, 40), 0.68), ((255, 240, 180), 0.35)):
            tip = (x + math.sin(now * 11 + x) * 6 * size, y - 42 * size)
            pygame.draw.polygon(screen, color, [(x - 14 * size, y), tip,
                                                (x + 14 * size, y), (x, y + 5)])

    for i in range(280):  # дождь
        y = (now * (640 + i % 7 * 45) + i * 137) % h
        x = (i * 89 - y * 0.2) % w
        pygame.draw.aaline(screen, (115, 135, 170), (x, y), (x - 3, y + 14))
    screen.blit(cache["edge"], (0, 0))
    flash = now % 7
    if flash < 0.12 or 0.22 < flash < 0.3:  # молния
        screen.fill((45, 50, 70), special_flags=pygame.BLEND_RGB_ADD)
        bolt = [(150 + math.sin(i * 9 + int(now / 7)) * 35 + i * 8, i * 30) for i in range(9)]
        pygame.draw.lines(screen, (225, 235, 255), False, bolt, 3)
