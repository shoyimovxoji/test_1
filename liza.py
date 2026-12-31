"""Лиза: бегает по всей деревне и чаще всего заглядывает в центр."""
import pygame

import rpg

# точки в тайлах, все переходы идут по дорогам; (29, 20) это центр
ROUTE = [(36, 14), (29, 14), (29, 20), (29, 29), (50, 29), (29, 29),
         (29, 20), (29, 14), (10, 14), (29, 14), (29, 20), (29, 29),
         (10, 29), (29, 29), (29, 20), (29, 14), (68, 14), (29, 14)]
PHRASES = ["А ты настоящий герой?", "Поиграем в догонялки?", "Я всю деревню обегала!"]
CENTER_PAUSE = 4  # сколько секунд гуляет в центре на месте


def install(game):
    old_update = game.Villager.update
    px, T = game.px, game.T

    def way_home(pos):
        points = []
        if pos.y > px((0, 14)).y + T / 2:  # она ниже верхней дороги
            if abs(pos.y - px((0, 29)).y) < T / 2:
                points.append((29, 29))
            points.append((29, 14))
        return [px(p) for p in points + [(36, 14), (36, 13)]]

    def setup(v):
        v.index, v.pause, v.phrase = 0, 0.0, -1
        v.back, v.was_near = None, False
        font = pygame.font.SysFont("arial", 16, bold=True)
        draw = v.npc.draw

        def draw_with_text(screen, cam):
            draw(screen, cam)
            if v.npc.near:  # говорит, только когда игрок рядом
                pos = v.npc.pos - pygame.Vector2(cam) - (0, 80)
                rpg.label(screen, font, PHRASES[v.phrase], pos)

        v.npc.draw = draw_with_text

    def update(v, dt, t, player, lit):
        npc = v.npc
        if npc.name != "Лиза" or getattr(npc, "dead", False):
            return old_update(v, dt, t, player, lit)
        if not hasattr(v, "index"):
            setup(v)

        night = game.phase(t) in ("Вечер", "Ночь")
        if night and v.back is None:
            v.back, v.pause = way_home(npc.pos), 0.0
        elif not night and v.back is not None:
            v.back, v.index, v.hidden = None, 0, False

        npc.step = 0
        npc.near = not v.hidden and npc.pos.distance_to(player.center) < 75
        if npc.near and not v.was_near:
            v.phrase = (v.phrase + 1) % len(PHRASES)
        v.was_near = npc.near
        if npc.near or v.hidden:
            return
        if v.pause > 0:
            v.pause -= dt
            return

        if night:
            if not v.back:
                v.hidden = True
                return
            target = v.back[0]
        else:
            target = px(ROUTE[v.index])

        npc.pos.move_towards_ip(target, 100 * dt)
        npc.step = pygame.time.get_ticks() / 110
        if npc.pos == target:
            if night:
                v.back.pop(0)
            else:
                if ROUTE[v.index] == (29, 20):
                    v.pause = CENTER_PAUSE
                v.index = (v.index + 1) % len(ROUTE)

    game.Villager.update = update
