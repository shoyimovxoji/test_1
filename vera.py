"""Травница Вера: прогулка по дорогам, остановки, побег и путь домой."""
import pygame

import rpg

ROUTE = [(75, 29), (29, 29), (29, 14), (10, 14), (68, 14),
         (29, 14), (29, 29), (75, 29)]
PHRASES = ["Какая ромашка!", "Ой, какой цветочек!", "Мята, чудесно пахнет!"]
WALK_TIME = 20   # сколько секунд идёт между остановками
PAUSE_TIME = 3   # сколько секунд стоит


def install(game):
    old_update = game.Villager.update
    px, T = game.px, game.T

    def way_home(pos):
        points = []
        if pos.y < px((0, 29)).y - 1.5 * T:  # она не на нижней дороге
            if abs(pos.y - px((0, 14)).y) < T / 2:
                points.append((29, 14))
            points.append((29, 29))
        return [px(p) for p in points + [(75, 29), (75, 28)]]

    def setup(v):
        v.index, v.walked, v.pause, v.flee = 0, 0.0, 0.0, 0.0
        v.phrase, v.back, v.was_near = -1, None, False
        v.last_hp = getattr(v.npc, "hp", 0)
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
        if npc.name != "Травница Вера" or getattr(npc, "dead", False):
            return old_update(v, dt, t, player, lit)
        if not hasattr(v, "index"):
            setup(v)

        if getattr(npc, "hp", 0) < v.last_hp:  # ударили
            v.flee, v.pause = 6.0, 0.0
        v.last_hp = getattr(npc, "hp", 0)
        v.flee = max(0, v.flee - dt)

        night = game.phase(t) in ("Вечер", "Ночь")
        if night and v.back is None:
            v.back, v.pause = way_home(npc.pos), 0.0
        elif not night and v.back is not None:
            v.back, v.index, v.hidden = None, 0, False

        npc.step = 0
        npc.near = (not v.hidden and not v.flee
                    and npc.pos.distance_to(player.center) < 75)
        if npc.near and not v.was_near:  # новая встреча, новая фраза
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

        speed = 220 if v.flee else 85
        npc.pos.move_towards_ip(target, speed * dt)
        npc.step = pygame.time.get_ticks() / 110
        if npc.pos == target:
            if night:
                v.back.pop(0)
            else:
                v.index = (v.index + 1) % len(ROUTE)

        if not night and not v.flee:
            v.walked += dt
            if v.walked > WALK_TIME:
                v.walked, v.pause = 0.0, PAUSE_TIME

    game.Villager.update = update
