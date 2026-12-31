"""Боёвка: удары, оружие, лут, стража, бегство NPC, кровь и тела.

Объединяет бывшие fight.py и effects.py. Запуск игры: python start.py
"""
import random
import sys
from collections import deque

import pygame

import play
import game
import rpg

# старые "import fight" и "import effects" в других файлах получат этот модуль
sys.modules["fight"] = sys.modules["effects"] = sys.modules[__name__]

T = game.T
CELL = T // 2
NPC_HP, HERO_HP = 30, 50
DAMAGE = {"Кулаки": 5, "Копьё": 10, "Молот": 10, "Меч": 15}
HIT_KEY, LOOT_KEY = pygame.KSCAN_F, pygame.KSCAN_R
HIT_KEYS = {HIT_KEY}
FEMALE = {"Марта", "Лиза", "Пекарь Анна", "Травница Вера"}
RUN_SPEED = 190
PUNCH_MS = 220
BLOOD = (170, 10, 15)

actors, walls, blocked, pressed = [], [], set(), set()
guards, drops, corpses = [], [], {}
punch_start = -1000
hero_hp = None
hero = {}


def reset_hero():
    hero.update(hp=HERO_HP, weapon="Кулаки", weapons=["Кулаки", "Меч"],
                armor="Кожаная броня", helmet="Кожаный шлем", loot=[])


reset_hero()
state = {"alarm": False, "updated": False, "cooldown": 0.0, "swing": 0.0,
         "message": "", "time": 0.0, "paths": {}, "path_time": 0.0, "game": None}


def say(text):
    state["message"], state["time"] = text, 3.0


# ---------- оригинальные функции игры ----------

old_world = game.pretty_world
old_game_init = game.Game.__init__
old_events = pygame.event.get
old_villager_init = game.Villager.__init__
old_guard_init = game.Guard.__init__
old_villager_update = game.Villager.update
old_guard_update = game.Guard.update
old_npc_draw = rpg.NPC.draw
old_minimap = game.draw_minimap
old_player_draw = game.draw_player


# ---------- мир, игра, клавиши, персонажи ----------

def world_with_walls():
    world, new_walls, houses = old_world()
    walls.extend(new_walls)
    for x in range(game.MAP_W * 2):
        for y in range(game.MAP_H * 2):
            body = pygame.Rect(0, 0, 18, 18)
            body.center = (x * CELL + CELL // 2, y * CELL + CELL // 2)
            if body.collidelist(walls) != -1:
                blocked.add((x, y))
    return world, new_walls, houses


def game_init(self):
    old_game_init(self)
    state["game"] = self


def events(*args, **kwargs):
    global punch_start
    result = old_events(*args, **kwargs)
    now = pygame.time.get_ticks()
    for event in result:
        if event.type != pygame.KEYDOWN:
            continue
        pressed.add(event.scancode)
        if event.scancode in HIT_KEYS and now - punch_start > PUNCH_MS:
            punch_start = now
    return result


def register(actor):
    actor.npc.hp = NPC_HP
    actor.npc.dead = actor.npc.looted = False
    actor.cooldown = 1.0
    actors.append(actor)


def villager_init(self, npc):
    old_villager_init(self, npc)
    register(self)


def guard_init(self, name):
    old_guard_init(self, name)
    register(self)
    guards.append(self)


# ---------- мирные жители: бегство ----------

def flee_route(actor):
    """Маршрут по дорогам: домой или к страже, смотря что ближе."""
    npc = actor.npc
    home, _, road = game.SCHEDULE[npc.name]
    road_y = game.px((0, road)).y
    home_pos = game.px(home)
    alive = [g for g in guards if not g.npc.dead]
    guard = min(alive, key=lambda g: npc.pos.distance_to(g.npc.pos), default=None)
    route = [pygame.Vector2(npc.pos.x, road_y)]
    if guard is None or npc.pos.distance_to(home_pos) <= npc.pos.distance_to(guard.npc.pos):
        return route + [pygame.Vector2(home_pos.x, road_y), home_pos], True
    target = guard.npc.pos.copy()
    guard_y = game.px((0, guard.road)).y
    if guard.road != road:  # переходим по вертикальной дороге
        cross = game.px((29, 0)).x
        route += [pygame.Vector2(cross, road_y), pygame.Vector2(cross, guard_y)]
    else:
        guard_y = road_y
    return route + [pygame.Vector2(target.x, guard_y), target], False


def villager_update(self, dt, t, player, lit):
    npc = self.npc
    hurt = npc.hp < getattr(npc, "flee_hp", NPC_HP)
    npc.flee_hp = npc.hp
    if npc.name in FEMALE and hurt and not npc.dead:
        self.route, self.to_home = flee_route(self)
        self.fleeing, self.safe_time, self.hidden = True, 20.0, False

    state["updated"] = True
    if npc.dead:
        npc.near = self.at_work = False
        return
    if not getattr(self, "fleeing", False):
        old_villager_update(self, dt, t, player, lit)
        return

    npc.near = self.at_work = False
    npc.step = 0
    if self.route:
        npc.pos.move_towards_ip(self.route[0], RUN_SPEED * dt)
        npc.step = pygame.time.get_ticks() / 70
        if npc.pos == self.route[0]:
            self.route.pop(0)
        return
    self.hidden = self.to_home  # дома прячется
    self.safe_time -= dt
    if self.safe_time <= 0:  # успокоилась, возвращается к делам
        self.fleeing, self.goal, self.hidden = False, None, False


# ---------- стражники: поиск пути и атака ----------

def cell(pos):
    return int(pos[0]) // CELL, int(pos[1]) // CELL


def find_paths(target):
    """BFS от игрока: для каждой клетки следующий шаг в его сторону."""
    paths, queue = {target: target}, deque([target])
    while queue:
        x, y = current = queue.popleft()
        for nxt in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nxt not in paths and nxt not in blocked
                    and 0 <= nxt[0] < game.MAP_W * 2 and 0 <= nxt[1] < game.MAP_H * 2):
                paths[nxt] = current
                queue.append(nxt)
    return paths


def guard_update(self, dt, t, player, lit):
    state["updated"] = True
    npc = self.npc
    if npc.dead:
        npc.near = False
        return
    if not state["alarm"]:
        old_guard_update(self, dt, t, player, lit)
        return
    npc.near = False
    npc.step = 0
    self.cooldown -= dt
    if npc.pos.distance_to(player.center) < 46:
        if self.cooldown <= 0:
            self.cooldown = 1.2
            hero["hp"] -= DAMAGE["Копьё"]
        return
    nxt = state["paths"].get(cell(npc.pos))
    if nxt:
        goal = (nxt[0] * CELL + CELL // 2, nxt[1] * CELL + CELL // 2)
        npc.pos.move_towards_ip(goal, 115 * dt)
        npc.step = pygame.time.get_ticks() / 110


# ---------- удар и лут ----------

def attack(player):
    targets = [a for a in actors if not a.npc.dead and not a.hidden
               and a.npc.pos.distance_to(player.center) < 65]
    state["cooldown"], state["swing"] = 0.4, 0.2
    if not targets:
        return
    npc = min(targets, key=lambda a: a.npc.pos.distance_to(player.center)).npc
    npc.hp -= DAMAGE[hero["weapon"]]
    state["alarm"] = True
    if npc.hp <= 0:
        npc.hp, npc.dead = 0, True
        say(f"{npc.name} повержен. R: обыскать")
    else:
        say(f"{npc.name}: {npc.hp}/{NPC_HP} HP. Стража!")


def loot(player):
    for actor in actors:
        npc = actor.npc
        if not npc.dead or npc.looted or npc.pos.distance_to(player.center) > 70:
            continue
        npc.looted = True
        gold = random.randint(5, 30)
        state["game"].gold += gold
        weapon = None
        is_guard = isinstance(actor, game.Guard)
        if is_guard:
            weapon = "Копьё"
            hero["armor"], hero["helmet"] = "Стальная броня", "Стальной шлем"
            hero["loot"] += ["нагрудник стража", "шлем стража"]
        elif npc.item == "beard":
            weapon = "Молот"
        if weapon and weapon not in hero["weapons"]:
            hero["weapons"].append(weapon)
        say(f"Добыча: {gold} золота" + (f", {weapon}" if weapon else "")
            + (", броня, шлем" if is_guard else ""))
        return


# ---------- интерфейс ----------

frame_clock = pygame.time.Clock()


def hud(screen, world, player, npcs):
    old_minimap(screen, world, player, npcs)
    font = pygame.font.SysFont("arial", 18, bold=True)
    # реальное время кадра; ограничение спасает от скачка после паузы
    elapsed = min(frame_clock.tick() / 1000, 0.05)
    if state["updated"]:  # во время диалога не деремся
        for key in ("cooldown", "swing", "time", "path_time"):
            state[key] -= elapsed
        if state["alarm"] and state["path_time"] <= 0:
            state["paths"], state["path_time"] = find_paths(cell(player.center)), 0.4
        if HIT_KEY in pressed and state["cooldown"] <= 0:
            attack(player)
        if LOOT_KEY in pressed:
            loot(player)
        if pygame.KSCAN_Q in pressed:
            owned = hero["weapons"]
            hero["weapon"] = owned[(owned.index(hero["weapon"]) + 1) % len(owned)]
        if hero["hp"] <= 0:
            player.topleft = (28 * T + 30, 19 * T)
            hero["hp"], state["alarm"] = HERO_HP, False
            say("Тебя одолели! Ты очнулся у дороги")
    state["updated"] = False
    pressed.clear()

    pygame.draw.rect(screen, (60, 20, 20), (20, 80, 200, 18))
    pygame.draw.rect(screen, (210, 50, 50), (20, 80, max(0, hero["hp"]) * 4, 18))
    rpg.label(screen, font, f"HP {max(0, hero['hp'])}/{HERO_HP}", (120, 89))
    rpg.label(screen, font, f"Q: {hero['weapon']}  F: удар  R: обыск", (150, 120))
    if state["time"] > 0:
        rpg.label(screen, font, state["message"], (game.SCREEN_W // 2, 130))


def inventory(screen, font, current):
    box = pygame.Rect(0, 0, 520, 280)
    box.center = screen.get_rect().center
    pygame.draw.rect(screen, (80, 55, 35), box, border_radius=14)
    pygame.draw.rect(screen, (210, 170, 90), box, 4, border_radius=14)
    lines = ["Экипировка (I: закрыть)",
             f"Оружие: {hero['weapon']} (урон {DAMAGE[hero['weapon']]})",
             f"Шлем: {hero['helmet']}",
             f"Броня: {hero['armor']}",
             "Арсенал (Q): " + ", ".join(hero["weapons"]),
             f"Золото: {current.gold}",
             "Вещи: хлеб, карта" + (", Барсик" if current.quest == "found" else ""),
             f"Трофеи стражи: {len(hero['loot'])}"]
    for i, text in enumerate(lines):
        rpg.label(screen, font, text, (box.centerx, box.y + 25 + i * 32))


# ---------- кровь и тела ----------

def splash(x, y, count=24):
    """Брызги в координатах мира."""
    now = pygame.time.get_ticks()
    for _ in range(count):
        drops.append((x, y, random.uniform(-90, 90), random.uniform(-160, 10),
                      now, random.randint(2, 5)))


def draw_drops(screen, cam):
    now = pygame.time.get_ticks()
    drops[:] = [d for d in drops if now - d[4] < 700]
    for x, y, vx, vy, born, r in drops:
        t = (now - born) / 1000
        pos = (x + vx * t - cam[0], y + vy * t + 250 * t * t - cam[1])
        pygame.draw.circle(screen, BLOOD, pos, r)


def make_body(npc):
    """Тело на боку лицом вверх, глаз закрыт."""
    body = pygame.Surface((120, 120), pygame.SRCALPHA)
    play.render(body, 60, 64, 1, npc.name, npc.cloth, npc.hair, npc.item, 0, (1, 0))
    pygame.draw.circle(body, game.SKIN, (68, 48), 3)  # стираем открытый глаз
    pygame.draw.line(body, (60, 35, 30), (65, 48), (71, 48), 2)  # веко
    return pygame.transform.rotate(body, 90)


def npc_draw(npc, screen, cam):
    if npc.hp < getattr(npc, "seen_hp", NPC_HP):
        splash(npc.pos.x, npc.pos.y - 10)
    npc.seen_hp = npc.hp

    if not npc.dead:
        old_npc_draw(npc, screen, cam)
        if npc.hp < NPC_HP:  # полоска здоровья
            x, y = npc.pos - cam
            pygame.draw.rect(screen, (60, 20, 20), (x - 20, y - 46, 40, 6))
            pygame.draw.rect(screen, (90, 210, 80),
                             (x - 20, y - 46, 40 * npc.hp / NPC_HP, 6))
        draw_drops(screen, cam)
        return

    if npc.name not in corpses:
        corpses[npc.name] = make_body(npc), pygame.time.get_ticks()

    image, died = corpses[npc.name]
    pos = npc.pos - cam
    size = min(1, 0.3 + (pygame.time.get_ticks() - died) / 3000)  # лужа растекается
    for dx, dy, w, h in ((0, 6, 80, 40), (-24, 18, 38, 22), (24, -2, 34, 20)):
        area = pygame.Rect(0, 0, w * size, h * size)
        area.center = (pos.x + dx, pos.y + dy)
        pygame.draw.ellipse(screen, (125, 8, 12), area)
    screen.blit(image, image.get_rect(center=(pos.x, pos.y)))
    draw_drops(screen, cam)


# ---------- герой: оружие, кулак, кровь ----------

def draw_weapon(screen, rect, facing):
    side = -1 if facing[0] < 0 else 1
    hand = pygame.Vector2(rect.centerx + side * 17, rect.centery + 6)
    weapon = hero["weapon"]
    tip = hand + ((side * 30, -4) if state["swing"] > 0 else (side * 8, -30))
    pygame.draw.line(screen, (110, 70, 35) if weapon != "Меч" else (220, 225, 235),
                     hand, tip, 5)
    if weapon == "Молот":
        pygame.draw.rect(screen, (140, 145, 155), (tip.x - 8, tip.y - 6, 16, 12))
    else:
        pygame.draw.circle(screen, (220, 225, 235), tip, 4)


def draw_punch(screen, rect, facing):
    k = (pygame.time.get_ticks() - punch_start) / PUNCH_MS
    if k >= 1:
        return
    reach = 30 * (1 - abs(2 * k - 1))  # вперёд и назад
    direction = pygame.Vector2(facing)
    direction = direction.normalize() if direction.length() else pygame.Vector2(0, 1)
    start = pygame.Vector2(rect.centerx, rect.centery + 4)
    fist = start + direction * (10 + reach)
    pygame.draw.line(screen, (30, 30, 36), start, fist, 9)
    pygame.draw.circle(screen, game.SKIN, fist, 7)
    pygame.draw.circle(screen, (90, 55, 40), fist, 7, 2)


def player_draw(screen, rect, step, facing, has_cat):
    global hero_hp
    old_player_draw(screen, rect, step, facing, has_cat)
    if hero_hp is not None and hero["hp"] < hero_hp:
        for _ in range(20):
            pos = (rect.centerx + random.randint(-28, 28),
                   rect.centery + random.randint(-25, 25))
            pygame.draw.circle(screen, BLOOD, pos, random.randint(2, 5))
    hero_hp = hero["hp"]
    if hero["weapon"] == "Кулаки":
        draw_punch(screen, rect, facing)
    else:
        draw_weapon(screen, rect, facing)


# ---------- подключение ----------

game.pretty_world = world_with_walls
game.Game.__init__ = game_init
pygame.event.get = events
game.Villager.__init__ = villager_init
game.Guard.__init__ = guard_init
game.Villager.update = villager_update
game.Guard.update = guard_update
rpg.NPC.draw = npc_draw
game.draw_minimap = hud
game.draw_player = player_draw
game.draw_inventory = inventory
