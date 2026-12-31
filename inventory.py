"""Инвентарь на I: персонаж, слоты шлема и брони, 5 ячеек сумки.

Клик по предмету надевает его, клик по слоту снимает.
Подключать ПОСЛЕ effects.
"""
import pygame

import game

worn = {"helmet": False, "armor": False}
NAMES = {"helmet": "Шлем", "armor": "Броня", "gold": "Золото",
         "bread": "Хлеб", "map": "Карта", "cat": "Барсик"}
buttons = []      # (прямоугольник, "helmet"/"armor") для кликов
last_shown = -1000


def draw_gear(screen, body):
    """Рисует надетое поверх героя. body: видимые границы спрайта."""
    x, y, w, h = body
    if worn["armor"]:
        chest = pygame.Rect(x + w * 0.18, y + h * 0.43, w * 0.64, h * 0.30)
        pygame.draw.rect(screen, (150, 155, 165), chest, border_radius=4)
        pygame.draw.rect(screen, (70, 75, 85), chest, 2, border_radius=4)
        pygame.draw.line(screen, (70, 75, 85), chest.midtop, chest.midbottom, 2)
    if worn["helmet"]:
        dome = pygame.Rect(x + w * 0.12, y - h * 0.03, w * 0.76, h * 0.22)
        radius = dome.w // 2
        pygame.draw.rect(screen, (175, 180, 190), dome,
                         border_top_left_radius=radius, border_top_right_radius=radius)
        pygame.draw.line(screen, (70, 75, 85), dome.bottomleft, dome.bottomright, 3)


def hero_sprite(step, facing):
    """Герой на отдельном холсте и его видимые границы."""
    surface = pygame.Surface((100, 100), pygame.SRCALPHA)
    rect = pygame.Rect(0, 0, 26, 32)
    rect.center = (50, 55)
    game.draw_hero(surface, rect, step, facing)
    return surface, surface.get_bounding_rect()


old_player_draw = game.draw_player


def player_draw(screen, rect, step, facing, has_cat):
    old_player_draw(screen, rect, step, facing, has_cat)
    _, body = hero_sprite(step, facing)
    draw_gear(screen, body.move(rect.centerx - 50, rect.centery - 55))


def draw_icon(screen, kind, center):
    x, y = center
    if kind == "helmet":
        pygame.draw.circle(screen, (150, 155, 165), (x, y + 8), 22,
                           draw_top_left=True, draw_top_right=True)
        pygame.draw.rect(screen, (90, 95, 105), (x - 26, y + 8, 52, 7))
    elif kind == "armor":
        pygame.draw.polygon(screen, (140, 145, 155), [
            (x - 26, y - 20), (x - 9, y - 22), (x, y - 12), (x + 9, y - 22),
            (x + 26, y - 20), (x + 18, y - 4), (x + 16, y + 22),
            (x - 16, y + 22), (x - 18, y - 4)])
    elif kind == "gold":
        pygame.draw.circle(screen, (240, 190, 40), center, 22)
        pygame.draw.circle(screen, (170, 120, 20), center, 15, 3)
    elif kind == "bread":
        pygame.draw.ellipse(screen, (190, 125, 55), (x - 27, y - 16, 54, 32))
    elif kind == "map":
        pygame.draw.rect(screen, (245, 235, 200), (x - 23, y - 19, 46, 38))
        pygame.draw.line(screen, (180, 60, 40), (x - 16, y + 9), (x + 16, y - 9), 3)
    else:
        game.draw_cat(screen, (x, y + 4))


def draw_slot(screen, font, rect, kind, empty=""):
    pygame.draw.rect(screen, (235, 215, 170), rect, border_radius=8)
    pygame.draw.rect(screen, (130, 90, 45), rect, 3, border_radius=8)
    if kind:
        draw_icon(screen, kind, rect.center)
    text = NAMES.get(kind, empty)
    if text:
        game.label(screen, font, text, (rect.centerx, rect.bottom + 14))


def draw_inventory(screen, font, state):
    global last_shown
    last_shown = pygame.time.get_ticks()
    buttons.clear()
    box = pygame.Rect(0, 0, 500, 440)
    box.center = screen.get_rect().center
    pygame.draw.rect(screen, (80, 55, 35), box, border_radius=14)
    pygame.draw.rect(screen, (210, 170, 90), box, 4, border_radius=14)
    game.label(screen, font, "Инвентарь (I: закрыть)", (box.centerx, box.y + 22))

    # персонаж крупно
    sprite, body = hero_sprite(0, (0, 1))
    draw_gear(sprite, body)
    big = pygame.transform.scale_by(sprite.subsurface(body.inflate(8, 8).clip(sprite.get_rect())), 3.5)
    place = big.get_rect(midtop=(box.centerx, box.y + 50))
    screen.blit(big, place)

    for kind, y in (("helmet", box.y + 55), ("armor", box.y + 165)):
        slot = pygame.Rect(box.centerx + 110, y, 76, 76)
        draw_slot(screen, font, slot, kind if worn[kind] else None, NAMES[kind])
        if worn[kind]:
            buttons.append((slot, kind))

    items = [None if worn["helmet"] else "helmet",
             None if worn["armor"] else "armor",
             "gold", "bread", "cat" if state.quest == "found" else "map"]
    for i, kind in enumerate(items):
        slot = pygame.Rect(box.x + 26 + i * 94, box.y + 320, 72, 72)
        draw_slot(screen, font, slot, kind)
        if kind in worn:
            buttons.append((slot, kind))
    game.label(screen, font, f"Золото: {state.gold}", (box.centerx, box.bottom - 16))


old_events = pygame.event.get


def events(*args, **kwargs):
    result = old_events(*args, **kwargs)
    for event in result:
        opened = pygame.time.get_ticks() - last_shown < 150
        if opened and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for rect, kind in buttons:
                if rect.collidepoint(event.pos):
                    worn[kind] = not worn[kind]
                    break
    return result


game.draw_player = player_draw
game.draw_inventory = draw_inventory
pygame.event.get = events
