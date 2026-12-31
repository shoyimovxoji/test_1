"""Квест «Помощь рыбаку» с мини-игрой. Подключается строкой `import fishing`."""
import random

import pygame

import game

FISHERMAN = "Рыбак Семён"
FISH_NEEDED = 3
GOLD_REWARD, XP_REWARD = 30, 60  # 60 совпадает с надписью о выполнении в game.py

BAR = pygame.Rect(450, 140, 60, 360)
ZONE_H, FISH_SPEED = 100, 150

BaseGame = game.Game


def fishing_minigame():
    """Возвращает True, если поймано FISH_NEEDED рыб, False при выходе."""
    screen = pygame.display.get_surface()
    background = screen.copy()
    shade = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    shade.fill((10, 30, 60, 190))
    background.blit(shade, (0, 0))
    font = pygame.font.SysFont("arial", 22, bold=True)
    clock = pygame.time.Clock()

    caught, holding = 0, False
    released = []  # отпускания клавиш вернём основной игре
    message = "Ждём поклёвку..."
    state, timer = "wait", random.uniform(1.5, 3.5)
    zone, velocity, fish, target, turn, progress = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0

    def finish(result):
        for old in released:
            pygame.event.post(old)
        return result

    def text(line, y):
        image = font.render(line, True, (255, 245, 220))
        screen.blit(image, image.get_rect(center=(screen.get_width() // 2, y)))

    while True:
        dt = min(clock.tick(60) / 1000, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                released.append(event)
                return finish(False)
            if event.type == pygame.KEYUP:
                released.append(event)
                if event.scancode == pygame.KSCAN_SPACE:
                    holding = False
            elif event.type == pygame.KEYDOWN:
                if event.scancode == pygame.KSCAN_ESCAPE:
                    return finish(False)
                if event.scancode != pygame.KSCAN_SPACE:
                    continue
                holding = True
                if state == "bite":  # подсекли вовремя
                    state, progress = "reel", 0.35
                    zone, velocity = BAR.height - ZONE_H, 0.0
                    fish = target = BAR.height / 2
                    turn = 0.0
                    message = "Держи рыбу в зелёной зоне!"
                elif state == "wait":  # поспешил
                    timer = random.uniform(1.5, 3.5)
                    message = "Рано! Ждём дальше..."

        if state == "wait":
            timer -= dt
            if timer <= 0:
                state, timer = "bite", 0.8
                message = "КЛЮЁТ! Жми ПРОБЕЛ!"
        elif state == "bite":
            timer -= dt
            if timer <= 0:
                state, timer = "wait", random.uniform(1.5, 3.5)
                message = "Сорвалась... Ждём ещё."
        else:
            velocity += (-700 if holding else 600) * dt
            zone += velocity * dt
            if not 0 <= zone <= BAR.height - ZONE_H:
                zone = max(0, min(zone, BAR.height - ZONE_H))
                velocity = 0.0

            turn -= dt
            if turn <= 0:
                target = random.uniform(15, BAR.height - 15)
                turn = random.uniform(0.6, 1.4)
            step = FISH_SPEED * dt
            fish += max(-step, min(step, target - fish))

            inside = zone <= fish <= zone + ZONE_H
            progress += (0.3 if inside else -0.2) * dt

            if progress >= 1:
                caught += 1
                if caught == FISH_NEEDED:
                    return finish(True)
                message = "Поймал! Ждём следующую..."
                state, timer = "wait", random.uniform(1.5, 3.5)
            elif progress <= 0:
                message = "Ушла! Пробуем снова..."
                state, timer = "wait", random.uniform(1.5, 3.5)

        screen.blit(background, (0, 0))
        text(f"Поймано: {caught}/{FISH_NEEDED}", 60)
        text(message, 100)
        text("ПРОБЕЛ: подсечь / держать    Esc: выйти", 560)

        if state == "reel":
            pygame.draw.rect(screen, (30, 80, 140), BAR, border_radius=8)
            pygame.draw.rect(screen, (90, 200, 100),
                             (BAR.x, BAR.y + zone, BAR.width, ZONE_H), border_radius=8)
            x, y = BAR.centerx, BAR.y + fish
            pygame.draw.ellipse(screen, (255, 160, 60), (x - 18, y - 9, 30, 18))
            pygame.draw.polygon(screen, (255, 160, 60),
                                [(x + 8, y), (x + 22, y - 10), (x + 22, y + 10)])
            meter = pygame.Rect(BAR.right + 20, BAR.y, 16, BAR.height)
            pygame.draw.rect(screen, (60, 60, 70), meter)
            filled = int(meter.height * max(0, min(progress, 1)))
            pygame.draw.rect(screen, (250, 210, 70),
                             (meter.x, meter.bottom - filled, meter.width, filled))
        else:  # поплавок
            y = 320 + (20 if state == "bite" else 0)
            pygame.draw.line(screen, (230, 230, 230), (480, 140), (480, y), 2)
            pygame.draw.circle(screen, (220, 50, 50), (480, y), 14)
            pygame.draw.circle(screen, (255, 255, 255), (480, y - 7), 7)

        pygame.display.flip()


class FishingGame(BaseGame):
    def __init__(self):
        super().__init__()
        self.fish_quest = "none"  # none -> active -> done

    def start_fishing(self):
        self.fish_quest = "active"
        if not fishing_minigame():
            return "fish_failed"
        self.fish_quest = "done"
        self.gold += GOLD_REWARD
        self.xp += XP_REWARD
        self.message_time = 5.0
        return "fish_done"

    def dialog(self):
        if self.name != FISHERMAN:
            return super().dialog()

        bye = ("До встречи", lambda: None)
        if self.node == "fish_done":
            return f"Вот это улов! Держи {GOLD_REWARD} золотых.", [bye]
        if self.node == "fish_failed":
            return "Ничего, рыбалка терпение любит.", [
                ("Попробовать ещё", self.start_fishing), bye]
        if self.node == "ask":
            return f"Помоги наловить {FISH_NEEDED} рыбы, а то спина болит.", [
                ("Да, помогу", self.start_fishing), ("Не сейчас", lambda: None)]
        if self.node == "start" and self.fish_quest != "done":
            return "Тише, рыбу распугаешь...", [
                ("Нужна помощь?", lambda: "ask"), bye]
        if self.node == "start":
            return "Спасибо за помощь с рыбой!", [bye]
        return super().dialog()


game.Game = FishingGame
