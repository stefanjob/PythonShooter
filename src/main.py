from pathlib import Path
import subprocess
import sys

import pygame


WIDTH = 900
HEIGHT = 700
FPS = 60

BASE_DIR = Path(__file__).resolve().parent.parent

GAMES = (
    {
        "file": "src/plane.py",
        "title": "Air Combat",
        "description": "Fly your fighter and destroy enemy planes.",
        "accent": (255, 190, 45),
    },
    {
        "file": "src/space_shooter.py",
        "title": "Space Shooter",
        "description": "Defend the galaxy from waves of enemies.",
        "accent": (75, 180, 255),
    },
    {
        "file": "src/maze.py",
        "title": "Maze Chase",
        "description": "Collect every coin while avoiding enemies.",
        "accent": (255, 110, 190),
    },
    {
        "file": "src/skypilot.py",
        "title": "Sky Pilot",
        "description": "Weave through obstacles and collect stars.",
        "accent": (70, 225, 150),
    },
    {
        "file": "src/jetpack_mayhem.py",
        "title": "Jetpack Mayhem",
        "description": "Fly with a jetpack, dodge hazards, and blast enemies.",
        "accent": (180, 80, 255),
    },
)

BACKGROUND = (10, 15, 35)
PANEL = (22, 30, 55)
PANEL_HOVER = (32, 43, 72)
WHITE = (245, 248, 255)
MUTED = (155, 166, 190)
ERROR = (255, 105, 105)


def initialize_pygame():
    pygame.init()
    pygame.joystick.init()

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Python Arcade - Choose a Game")
    clock = pygame.time.Clock()

    fonts = {
        "title": pygame.font.SysFont("Arial", 64, bold=True),
        "subtitle": pygame.font.SysFont("Arial", 24),
        "card": pygame.font.SysFont("Arial", 24, bold=True),
        "description": pygame.font.SysFont("Arial", 17),
        "hint": pygame.font.SysFont("Arial", 17),
        "status": pygame.font.SysFont("Arial", 20, bold=True),
    }

    if pygame.joystick.get_count() > 0:
        pygame.joystick.Joystick(0).init()

    return screen, clock, fonts


def card_rects():
    rects = []
    card_width = 260
    card_height = 180
    gap_x = 30
    gap_y = 25

    for index in range(len(GAMES)):
        row, column = divmod(index, 3)
        x = 30 + column * (card_width + gap_x)
        y = 180 + row * (card_height + gap_y)
        rects.append(pygame.Rect(x, y, card_width, card_height))

    return rects


def wrapped_lines(text, font, max_width):
    lines = []
    current_line = ""

    for word in text.split():
        candidate = f"{current_line} {word}".strip()

        if font.size(candidate)[0] <= max_width:
            current_line = candidate
        else:
            if current_line:
                lines.append(current_line)
            current_line = word

    if current_line:
        lines.append(current_line)

    return lines


def draw_background(screen):
    screen.fill(BACKGROUND)

    for x, y, radius in (
        (80, 90, 2),
        (220, 50, 1),
        (390, 90, 2),
        (510, 55, 1),
        (690, 95, 2),
        (835, 65, 1),
        (125, 625, 1),
        (300, 655, 2),
        (580, 630, 1),
        (815, 610, 2),
    ):
        pygame.draw.circle(screen, (55, 70, 105), (x, y), radius)


def draw_menu(screen, fonts, selected, rects, status_message):
    draw_background(screen)

    title = fonts["title"].render("PYTHON ARCADE", True, WHITE)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 72)))

    subtitle = fonts["subtitle"].render(
        "Choose a game to play",
        True,
        MUTED,
    )
    screen.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, 125)))

    for index, (game, rect) in enumerate(zip(GAMES, rects)):
        is_selected = index == selected
        panel_color = PANEL_HOVER if is_selected else PANEL
        border_color = game["accent"] if is_selected else (60, 72, 105)

        pygame.draw.rect(screen, panel_color, rect, border_radius=14)
        pygame.draw.rect(screen, border_color, rect, 3, border_radius=14)
        pygame.draw.rect(
            screen,
            game["accent"],
            (rect.x + 18, rect.y + 18, 8, rect.height - 36),
            border_radius=4,
        )

        number = fonts["hint"].render(f"{index + 1}", True, game["accent"])
        screen.blit(number, (rect.x + 42, rect.y + 22))

        name = fonts["card"].render(game["title"], True, WHITE)
        screen.blit(name, (rect.x + 42, rect.y + 54))

        description_lines = wrapped_lines(
            game["description"],
            fonts["description"],
            rect.width - 62,
        )
        description_y = rect.y + 96

        for line in description_lines:
            description = fonts["description"].render(line, True, MUTED)
            screen.blit(description, (rect.x + 42, description_y))
            description_y += fonts["description"].get_linesize()

        hint = fonts["hint"].render(
            "PRESS ENTER" if is_selected else "CLICK TO PLAY",
            True,
            game["accent"] if is_selected else MUTED,
        )
        screen.blit(hint, (rect.x + 42, rect.y + 160))

    controls = fonts["hint"].render(
        "UP / DOWN to choose   ENTER to play   ESC to quit",
        True,
        MUTED,
    )
    screen.blit(controls, controls.get_rect(center=(WIDTH // 2, 655)))

    if status_message:
        status = fonts["status"].render(status_message, True, ERROR)
        screen.blit(status, status.get_rect(center=(WIDTH // 2, 680)))

    pygame.display.flip()


def launch_game(game):
    game_path = BASE_DIR / game["file"]

    pygame.quit()

    try:
        result = subprocess.run(
            [sys.executable, str(game_path)],
            cwd=str(BASE_DIR),
            check=False,
        )
    except OSError as error:
        return f"Could not start {game['title']}: {error}"

    if result.returncode != 0:
        return f"{game['title']} exited with code {result.returncode}"

    return ""


def run_menu():
    screen, clock, fonts = initialize_pygame()
    rects = card_rects()
    selected = 0
    status_message = ""
    status_until = 0
    running = True

    while running:
        launch_index = None

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key in (pygame.K_UP, pygame.K_w):
                    selected = (selected - 1) % len(GAMES)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    selected = (selected + 1) % len(GAMES)
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    launch_index = selected
                elif event.key in (
                    pygame.K_1,
                    pygame.K_2,
                    pygame.K_3,
                    pygame.K_4,
                    pygame.K_5,
                ):
                    launch_index = event.key - pygame.K_1

            elif event.type == pygame.MOUSEMOTION:
                for index, rect in enumerate(rects):
                    if rect.collidepoint(event.pos):
                        selected = index
                        break

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for index, rect in enumerate(rects):
                    if rect.collidepoint(event.pos):
                        selected = index
                        launch_index = index
                        break

            elif event.type == pygame.JOYHATMOTION:
                if event.value[1] == 1:
                    selected = (selected - 1) % len(GAMES)
                elif event.value[1] == -1:
                    selected = (selected + 1) % len(GAMES)

            elif event.type == pygame.JOYBUTTONDOWN and event.button == 0:
                launch_index = selected

        if not running:
            break

        if launch_index is not None:
            status_message = launch_game(GAMES[launch_index])
            screen, clock, fonts = initialize_pygame()
            pygame.event.clear()
            status_until = pygame.time.get_ticks() + 6000

        if status_message and pygame.time.get_ticks() >= status_until:
            status_message = ""

        draw_menu(screen, fonts, selected, rects, status_message)
        clock.tick(FPS)

    pygame.quit()


def main():
    run_menu()


if __name__ == "__main__":
    main()
