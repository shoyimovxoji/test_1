"""Главное меню: Играть, Настройки, Выйти. Вызывается из start.py."""
import json
import sys

import pygame

import music
from battle import draw_battle
from main import SCREEN_H, SCREEN_W

SETTINGS_FILE = "settings.json"
# действие, подпись, клавиша по умолчанию (её ждёт код игры), имя клавиши
ACTIONS = [
    ("up", "Вверх", pygame.KSCAN_W, "W"),
    ("down", "Вниз", pygame.KSCAN_S, "S"),
    ("left", "Влево", pygame.KSCAN_A, "A"),
    ("right", "Вправо", pygame.KSCAN_D, "D"),
    ("talk", "Разговор", pygame.KSCAN_E, "E"),
    ("hit", "Удар", pygame.KSCAN_F, "F"),
    ("loot", "Обыск", pygame.KSCAN_R, "R"),
    ("weapon", "Оружие", pygame.KSCAN_Q, "Q"),
    ("bag", "Инвентарь", pygame.KSCAN_I, "I"),
    ("map", "Карта", pygame.KSCAN_M, "M"),
    ("fish", "Рыбалка", pygame.KSCAN_SPACE, "SPACE"),
]
# Esc, цифры ответов в диалогах и T (перемотка) не переназначаются
RESERVED = {pygame.KSCAN_ESCAPE, pygame.KSCAN_1, pygame.KSCAN_2,
            pygame.KSCAN_3, pygame.KSCAN_T}


def default_keys():
    return {action: [code, name] for action, _, code, name in ACTIONS}


settings = {"fullscreen": False, "volume": 0.5, "keys": default_keys()}
original_set_mode = pygame.display.set_mode
original_get = None


def load_settings():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as file:
            data = json.load(file)
        settings["fullscreen"] = bool(data.get("fullscreen", False))
        settings["volume"] = max(0.0, min(1.0, float(data.get("volume", 0.5))))
        keys = default_keys()
        for action, value in data.get("keys", {}).items():
            if action in keys:
                keys[action] = [int(value[0]), str(value[1])]
        settings["keys"] = keys
    except (OSError, ValueError, TypeError, AttributeError, IndexError, KeyError):
        pass  # файла нет или он повреждён: настройки по умолчанию


def save_settings():
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
            json.dump(settings, file)
    except OSError as error:
        print(f"Не удалось сохранить настройки: {error}")


def rebind(action, code, name):
    """Если клавиша занята, действия меняются клавишами."""
    keys = settings["keys"]
    for other, value in keys.items():
        if other != action and value[0] == code:
            keys[other] = keys[action]
    keys[action] = [code, name]
    save_settings()


def set_volume(value):
    settings["volume"] = round(max(0.0, min(1.0, value)), 2)
    music.set_volume(settings["volume"])


def mapped_get(*args, **kwargs):
    """Переводит клавиши игрока в те, что ждёт код игры."""
    events = original_get(*args, **kwargs)
    table = {code: 0 for _, _, code, _ in ACTIONS}
    for action, _, code, _ in ACTIONS:
        table[settings["keys"][action][0]] = code
    pressed = set()
    for event in events:
        if event.type not in (pygame.KEYDOWN, pygame.KEYUP):
            continue
        if not getattr(event, "mapped", False):  # рыбалка возвращает события
            event.scancode = table.get(event.scancode, event.scancode)
            event.mapped = True
        if event.type == pygame.KEYDOWN:
            pressed.add(event.scancode)
    fight = sys.modules.get("fight")  # боёвка запоминает клавиши отдельно
    if fight is not None and hasattr(fight, "pressed"):
        fight.pressed.clear()
        fight.pressed.update(pressed)
    return events


def set_mode(size, *args, **kwargs):
    """Игра тоже открывает окно, поэтому режим экрана подставляем здесь."""
    flags = pygame.SCALED
    if settings["fullscreen"]:
        flags |= pygame.FULLSCREEN
    return original_set_mode(size, flags)


def open_window():
    pygame.display.quit()  # чистое переключение оконный/полный экран
    pygame.display.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Деревня")
    return screen


def draw_button(screen, font, rect, text, active=False):
    hover = active or rect.collidepoint(pygame.mouse.get_pos())
    color = (150, 105, 60) if hover else (85, 58, 40)
    pygame.draw.rect(screen, color, rect, border_radius=10)
    pygame.draw.rect(screen, (210, 170, 90), rect, 3, border_radius=10)
    image = font.render(text, True, (255, 240, 210))
    screen.blit(image, image.get_rect(center=rect.center))


def draw_slider(screen, font, area, track):
    volume = settings["volume"]
    draw_button(screen, font, area, "")
    label = font.render(f"Музыка в меню: {round(volume * 100)}%", True, (255, 240, 210))
    screen.blit(label, label.get_rect(midleft=(area.x + 20, area.centery)))
    pygame.draw.rect(screen, (40, 28, 20), track, border_radius=4)
    filled = (track.x, track.y, int(track.w * volume), track.h)
    pygame.draw.rect(screen, (235, 190, 90), filled, border_radius=4)
    knob = (track.x + int(track.w * volume), track.centery)
    pygame.draw.circle(screen, (255, 240, 210), knob, 11)


def run_menu():
    """True: начать игру, False: выйти."""
    global original_get
    pygame.init()
    load_settings()
    pygame.display.set_mode = set_mode
    if original_get is None:  # подменяем только один раз
        original_get = pygame.event.get
        pygame.event.get = mapped_get
    screen = open_window()
    clock = pygame.time.Clock()
    title = pygame.font.SysFont("arial", 64, bold=True)
    font = pygame.font.SysFont("arial", 24, bold=True)
    shade = pygame.Surface((660, 510), pygame.SRCALPHA)
    pygame.draw.rect(shade, (10, 10, 20, 195), shade.get_rect(), border_radius=18)
    page, waiting, dragging = "main", None, False

    main_buttons = [pygame.Rect(300, 250 + i * 90, 360, 64) for i in range(3)]
    key_buttons = [pygame.Rect(170 + (i % 2) * 320, 175 + (i // 2) * 48, 300, 40)
                   for i in range(len(ACTIONS))]
    full = pygame.Rect(170, 465, 300, 40)
    reset = pygame.Rect(490, 465, 300, 40)
    slider = pygame.Rect(170, 515, 620, 40)
    track = pygame.Rect(490, 531, 270, 8)
    back = pygame.Rect(330, 567, 300, 40)

    music.start(settings["volume"])

    while True:
        # original_get: в меню нужны настоящие клавиши, без перевода
        for event in original_get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if waiting:
                    if event.scancode != pygame.KSCAN_ESCAPE and event.scancode in RESERVED:
                        continue
                    if event.scancode != pygame.KSCAN_ESCAPE:
                        rebind(waiting, event.scancode, pygame.key.name(event.key).upper())
                    waiting = None
                elif event.scancode == pygame.KSCAN_ESCAPE:
                    page = "main"
                elif page == "settings" and event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    step = 0.05 if event.key == pygame.K_RIGHT else -0.05
                    set_volume(settings["volume"] + step)
                    save_settings()
            if event.type == pygame.MOUSEMOTION and dragging:
                set_volume((event.pos[0] - track.x) / track.w)
            if event.type == pygame.MOUSEBUTTONUP and event.button == 1 and dragging:
                dragging = False
                save_settings()
            if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
                continue
            if page == "main":
                if main_buttons[0].collidepoint(event.pos):
                    music.stop()
                    return True
                if main_buttons[1].collidepoint(event.pos):
                    page = "settings"
                elif main_buttons[2].collidepoint(event.pos):
                    return False
                continue
            waiting = None
            for (action, *_), rect in zip(ACTIONS, key_buttons):
                if rect.collidepoint(event.pos):
                    waiting = action
            if slider.collidepoint(event.pos) and event.pos[0] >= track.x - 12:
                dragging = True
                set_volume((event.pos[0] - track.x) / track.w)
            elif full.collidepoint(event.pos):
                settings["fullscreen"] = not settings["fullscreen"]
                save_settings()
                screen = open_window()
            elif reset.collidepoint(event.pos):
                settings["keys"] = default_keys()
                save_settings()
            elif back.collidepoint(event.pos):
                page = "main"

        draw_battle(screen)
        if page == "settings":
            screen.blit(shade, (150, 110))
        image = title.render("Деревня" if page == "main" else "Настройки", True,
                             (255, 225, 150))
        screen.blit(image, image.get_rect(center=(SCREEN_W // 2, 140)))

        if page == "main":
            for rect, text in zip(main_buttons, ("Играть", "Настройки", "Выйти")):
                draw_button(screen, font, rect, text)
        else:
            for (action, label, *_), rect in zip(ACTIONS, key_buttons):
                key = "нажми..." if waiting == action else settings["keys"][action][1]
                draw_button(screen, font, rect, f"{label}: {key}", waiting == action)
            mode = "вкл" if settings["fullscreen"] else "выкл"
            draw_button(screen, font, full, f"Полный экран: {mode}")
            draw_button(screen, font, reset, "Сбросить клавиши")
            draw_slider(screen, font, slider, track)
            draw_button(screen, font, back, "Назад")

        pygame.display.flip()
        clock.tick(60)
