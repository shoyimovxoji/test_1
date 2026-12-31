"""Запуск: python play.py (положи рядом с village.py и остальными файлами)."""
import math

import pygame

import village as v
import game
import rpg

T = v.T


# ---------- высокий забор вокруг деревни ----------


def tall_fence(world, walls, x1, y1, x2, y2):
    wood, light, edge = (150, 100, 52), (185, 135, 75), (70, 45, 25)
    flat = y1 == y2
    if flat:
        for dy in (-34, -10):
            pygame.draw.rect(world, edge, (x1, y1 + dy, x2 - x1, 8))
    else:
        pygame.draw.rect(world, edge, (x1 - 6, y1 - 30, 12, y2 - y1 + 30))
    for p in range(x1 if flat else y1, (x2 if flat else y2) + 1, 18):
        x, y = (p, y1) if flat else (x1, p)
        points = [(x - 7, y + 8), (x - 7, y - 42), (x, y - 54),
                  (x + 7, y - 42), (x + 7, y + 8)]
        pygame.draw.polygon(world, wood, points)
        pygame.draw.line(world, light, (x - 3, y - 40), (x - 3, y + 4), 3)
        pygame.draw.polygon(world, edge, points, 2)
    walls.append(pygame.Rect(x1 - 6, y1 - 10, max(x2 - x1, 0) + 12, max(y2 - y1, 0) + 18))


def village_fence(world, walls):
    left, right, top, bottom = 4 * T, 57 * T, 3 * T, 43 * T
    for y in (top, bottom):
        tall_fence(world, walls, left, y, 28 * T - 12, y)
        tall_fence(world, walls, 30 * T + 12, y, right, y)
    for x in (left, right):
        for a, b in ((top, 14 * T - 8), (16 * T + 24, 29 * T - 8), (31 * T + 24, bottom)):
            tall_fence(world, walls, x, a, x, b)


# ---------- повороты персонажей ----------


def draw_side(c, cloth, hair, item, step):
    """Вид сбоку (смотрит вправо)."""
    swing = math.sin(step) * 6
    head = -16
    dark = tuple(int(k * 0.7) for k in cloth)
    pygame.draw.ellipse(c, (0, 0, 0, 65), (v.pt(-15, 13), (30 * v.S, 11 * v.S)))
    if item in ("spear", "hero"):  # плащ развевается сзади
        v.poly(c, (160, 40, 50), [(-3, -6), (3, -6), (-9, 14), (-19 - abs(swing) / 2, 10)])
    v.line(c, dark, (0, -3), (-swing, 7), 5)  # дальняя рука
    for x, color in ((-swing, (60, 48, 40)), (swing, (80, 65, 55))):
        v.line(c, color, (0, 8), (x, 16), 6)
        v.rect(c, (60, 38, 24), x - 3, 14, 11, 6, 3)
    v.rect(c, cloth, -8, -7, 17, 21, 6)
    v.rect(c, (80, 50, 30), -8, 5, 17, 4, outline=False)
    v.line(c, cloth, (1, -3), (swing, 7), 6)  # ближняя рука
    v.circle(c, v.SKIN, swing, 8, 4)

    v.circle(c, v.DARK, 1, head, 13)
    v.circle(c, v.SKIN, 1, head, 12)
    v.circle(c, v.SKIN, 13, head + 2, 3)  # нос
    v.circle(c, hair, -1, head - 3, 12, draw_top_left=True, draw_top_right=True)
    v.circle(c, hair, -7, head + 1, 6)  # затылок
    v.circle(c, (45, 70, 110), 8, head, 2)
    v.line(c, (160, 75, 70), (7, head + 8), (11, head + 7), 1)

    if item == "beard":
        v.poly(c, hair, [(2, head + 6), (13, head + 5), (9, head + 19)])
    elif item == "ribbon":
        v.circle(c, hair, -13, head + 3, 6)
        v.circle(c, (240, 60, 110), -9, head - 6, 4)
    elif item == "apron":
        v.poly(c, (230, 80, 90), [(-12, head - 4), (-6, head - 13), (8, head - 13),
                                  (12, head - 6)])
    elif item == "hat":
        v.rect(c, (45, 40, 65), -9, head - 25, 19, 18, 3)
        v.rect(c, (45, 40, 65), -16, head - 10, 33, 5, 2)
    elif item == "rod":
        v.rect(c, (225, 190, 95), -9, head - 18, 19, 11, 5)
        v.rect(c, (225, 190, 95), -18, head - 9, 37, 5, 2)
        v.line(c, (120, 80, 40), (swing, 8), (42, -30), 2)
    elif item == "spear":
        v.circle(c, (165, 172, 185), 0, head - 3, 14,
                 draw_top_left=True, draw_top_right=True)
        v.line(c, (110, 70, 35), (swing + 3, 17), (swing + 3, -34), 3)
        v.poly(c, (215, 220, 230), [(swing - 2, -33), (swing + 3, -46), (swing + 8, -33)])


def render(screen, x, y, size, name, cloth, hair, item, step, facing):
    canvas = pygame.Surface((v.CANVAS[0] * v.S, v.CANVAS[1] * v.S), pygame.SRCALPHA)
    origin_x = v.ORIGIN[0]
    if facing[0]:
        draw_side(canvas, cloth, hair, item, step)
        if facing[0] < 0:
            canvas = pygame.transform.flip(canvas, True, False)
            origin_x = v.CANVAS[0] - v.ORIGIN[0]
    else:
        v.draw_person(canvas, name, cloth, hair, item, step, facing)
        if facing[1] < 0:  # вид со спины
            if item in ("hero", "spear"):
                v.poly(canvas, (160, 40, 50), [(-11, -4), (11, -4), (16, 13), (-16, 13)])
            else:
                v.rect(canvas, cloth, -12, -4, 24, 17, 5)
    target = (round(v.CANVAS[0] * size), round(v.CANVAS[1] * size))
    small = pygame.transform.smoothscale(canvas, target)
    screen.blit(small, (x - origin_x * size, y - v.ORIGIN[1] * size))


def draw_npc(npc, screen, cam):
    delta = npc.pos - getattr(npc, "last_pos", npc.pos)
    npc.last_pos = npc.pos.copy()
    facing = (0, 1)
    if abs(delta.x) > 0.1:
        facing = (1 if delta.x > 0 else -1, 0)
    elif delta.y < -0.1:
        facing = (0, -1)
    size = 0.8 if npc.item == "ribbon" else 1
    render(screen, round(npc.pos.x - cam[0]), round(npc.pos.y - cam[1]), size,
           npc.name, npc.cloth, npc.hair, npc.item, npc.step, facing)


def draw_hero(screen, body, step, facing):
    render(screen, body.centerx, body.y + 14, 1, "hero", (50, 85, 185),
           (110, 70, 35), "hero", step, facing)


# ---------- Лиза гуляет ----------

old_update = game.Villager.update


def villager_update(self, dt, t, player, lit):
    old_update(self, dt, t, player, lit)
    if self.npc.name == "Лиза" and self.at_work and not self.route:
        next_y = 26 if self.npc.pos.y < 22 * T else 17
        self.route = [game.px((28, next_y))]


v.village_fence = village_fence
game.Villager.update = villager_update
game.draw_hero = draw_hero
rpg.NPC.draw = draw_npc

if __name__ == "__main__":
    game.main()
