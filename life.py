"""Запуск: python life.py (положи рядом с run.py)."""
import math
import os
import random
import runpy
import sys

import pygame

FOLDER = os.path.dirname(os.path.abspath(__file__))
os.chdir(FOLDER)
sys.path.insert(0, FOLDER)

import run
import game

T = game.T
VERA, ANNA = "Травница Вера", "Пекарь Анна"
# (x, y, дорога): где Вера разглядывает травы
HERBS = [(12, 16.3, 14.5), (34, 16.3, 14.5), (64, 16.3, 14.5),
         (70, 31.3, 29.5), (46, 31.3, 29.5), (20, 31.3, 29.5)]
dust = []
done = False


def point(x, y):
    return pygame.Vector2(x * T + T / 2, y * T + T / 2)


def path(start, end, road_from, road_to):
    """Идём по дорогам, между ними по вертикальной (x = 28.5)."""
    y1, y2 = point(0, road_from).y, point(0, road_to).y
    route = [pygame.Vector2(start.x, y1)]
    if road_from != road_to:
        cross = point(28.5, 0).x
        route += [pygame.Vector2(cross, y1), pygame.Vector2(cross, y2)]
    return route + [pygame.Vector2(end.x, y2), pygame.Vector2(end)]


def apply_life():
    global done
    import effects  # noqa: F401
    import fight
    import horse
    import play
    import rpg

    # ---------- меча на старте нет ----------
    def no_sword():
        if "Меч" in fight.hero["weapons"]:
            fight.hero["weapons"].remove("Меч")
        if fight.hero["weapon"] == "Меч":
            fight.hero["weapon"] = "Кулаки"

    no_sword()
    if done:
        return
    done = True

    old_reset = fight.reset_hero

    def reset_hero():
        old_reset()
        no_sword()

    fight.reset_hero = reset_hero

    # ---------- ходьба NPC: покачивание и подпрыгивание ----------
    old_render = play.render

    def render(screen, x, y, size, name, cloth, hair, item, step, facing):
        if not step or name == "hero":
            old_render(screen, x, y, size, name, cloth, hair, item, step, facing)
            return
        temp = pygame.Surface((240, 240), pygame.SRCALPHA)
        old_render(temp, 120, 120, size, name, cloth, hair, item, step, facing)
        temp = pygame.transform.rotate(temp, math.sin(step) * 5)
        bob = abs(math.sin(step)) * 4
        screen.blit(temp, temp.get_rect(center=(x, y - bob)))

    play.render = render

    # ---------- Вера и Анна ----------
    old_update = game.Villager.update

    def update(self, dt, t, player, lit):
        npc = self.npc
        calm = not npc.dead and not fight.state["alarm"]
        if npc.name == ANNA and not npc.dead:
            fight.state["updated"] = True
            npc.pos = point(61.5, 13)
            npc.step = 0
            npc.near = npc.pos.distance_to(player.center) < 75
            self.hidden, self.at_work = False, True
            return

        day = game.phase(t) in ("Утро", "День")
        if npc.name != VERA or not calm or not day:
            if npc.name == VERA and getattr(self, "walking", False):
                self.walking = npc.looking = False
                home = game.SCHEDULE[VERA][0]
                self.goal = home
                self.route = path(npc.pos, point(*home), self.road, 29.5)
            old_update(self, dt, t, player, lit)
            return

        fight.state["updated"] = True
        if not getattr(self, "walking", False):
            self.walking, self.spot, self.wait = True, 0, 0.0
            self.road = 29.5
            x, y, road = HERBS[0]
            self.route = path(npc.pos, point(x, y), self.road, road)
            self.road = road
        self.hidden = False
        npc.near = npc.pos.distance_to(player.center) < 75
        npc.step = 0
        npc.looking = not self.route
        if npc.near:
            return
        if self.route:
            npc.pos.move_towards_ip(self.route[0], 80 * dt)
            npc.step = pygame.time.get_ticks() / 110
            if npc.pos == self.route[0]:
                self.route.pop(0)
                self.wait = 0.0
            return
        self.wait += dt
        if self.wait > 5:  # насмотрелась, идёт дальше
            self.spot = (self.spot + 1) % len(HERBS)
            x, y, road = HERBS[self.spot]
            self.route = path(npc.pos, point(x, y), self.road, road)
            self.road = road

    game.Villager.update = update

    old_draw = rpg.NPC.draw

    def npc_draw(npc, screen, cam):
        looking = getattr(npc, "looking", False) and not npc.dead
        old_draw(npc, screen, cam)
        if not looking:
            return
        x, y = npc.pos - cam
        for i, color in enumerate(((250, 240, 240), (250, 210, 70), (220, 110, 180))):
            fx = x + 14 + i * 9
            pygame.draw.line(screen, (45, 125, 45), (fx, y + 22), (fx, y + 10), 3)
            pygame.draw.circle(screen, color, (fx, y + 9), 4)
        font = pygame.font.SysFont("arial", 14, bold=True)
        rpg.label(screen, font, "Хм, мята...", (x, y - 70))

    rpg.NPC.draw = npc_draw

    # ---------- диалог Марты без хлеба ----------
    old_dialog = game.Game.dialog

    def dialog(self):
        if self.name != "Марта":
            return old_dialog(self)
        bye = ("До встречи", lambda: None)
        if self.node == "answer":
            return "Спокойно. Только по ночам волки воют.", [
                ("Назад", lambda: "start"), bye]
        return "Здравствуй, путник!", [
            ("Что нового в деревне?", lambda: "answer"), bye]

    game.Game.dialog = dialog

    # ---------- галоп ----------
    brown, dark, mane = horse.BROWN, horse.DARK, horse.MANE

    def gallop(canvas, step):
        legs = ((30, 0.0), (40, 0.6), (66, 2.6), (76, 3.2))  # задние, передние
        for hip, shift in legs:
            swing = math.sin(step + shift) if step else 0
            lift = max(0, math.cos(step + shift)) * 9 if step else 0
            knee = (hip + swing * 7, 69 - lift / 2)
            foot = (hip + swing * 16, 81 - lift)
            pygame.draw.line(canvas, dark, (hip, 58), knee, 8)
            pygame.draw.line(canvas, dark, knee, foot, 6)
            pygame.draw.circle(canvas, mane, foot, 4)
        wave = math.sin(step * 2) * 7 if step else 0
        tail_y = 50 + wave if step else 70
        pygame.draw.line(canvas, mane, (24, 46), (4, tail_y), 9)
        pygame.draw.ellipse(canvas, brown, (20, 36, 66, 32))
        pygame.draw.polygon(canvas, brown, [(68, 46), (82, 14), (95, 22), (86, 56)])
        pygame.draw.ellipse(canvas, brown, (78, 10, 30, 19))
        pygame.draw.polygon(canvas, brown, [(82, 14), (84, 1), (91, 12)])
        pygame.draw.line(canvas, mane, (80, 14), (68 - abs(wave), 42), 8)
        pygame.draw.circle(canvas, (20, 15, 10), (93, 17), 2)
        pygame.draw.rect(canvas, (170, 40, 50), (39, 35, 28, 17), border_radius=6)

    horse.draw_side = gallop

    # ---------- пыль из-под копыт ----------
    old_player = game.draw_player

    def player_draw(screen, rect, step, facing, has_cat):
        player = horse.horse["player"]
        running = horse.horse["riding"] and step and player is not None
        now = pygame.time.get_ticks()
        dust[:] = [d for d in dust if now - d[2] < 600]
        if player is not None:
            cam = pygame.Vector2(player.topleft) - rect.topleft
            if running and (not dust or now - dust[-1][2] > 40):
                for _ in range(3):
                    pos = pygame.Vector2(player.midbottom)
                    pos.x += random.randint(-22, 22) - facing[0] * 28
                    pos.y += random.randint(-6, 6) - facing[1] * 20
                    dust.append((pos, random.randint(4, 7), now))
            for pos, radius, born in dust:
                life = (now - born) / 600
                size = int(radius * (1 + life * 1.5))
                puff = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
                pygame.draw.circle(puff, (205, 180, 130, int(170 * (1 - life))),
                                   (size, size), size)
                screen.blit(puff, pos - cam - (size, size + life * 14))
        if running:
            rect = rect.move(0, -round(abs(math.sin(step)) * 5))
        old_player(screen, rect, step, facing, has_cat)

    game.draw_player = player_draw


def life_main(*args, **kwargs):
    run.apply_patches()
    game.SCHEDULE[ANNA] = ((61.5, 13), (61.5, 13), 14)
    apply_life()
    return run.original_main(*args, **kwargs)


if __name__ == "__main__":
    game.main = life_main
    runpy.run_path(os.path.join(FOLDER, "start.py"), run_name="__main__")
