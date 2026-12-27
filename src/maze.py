import pygame
import random
import math
import sys

pygame.init()
pygame.joystick.init()

# --------------------------------
# SETTINGS
# --------------------------------

WIDTH = 800
HEIGHT = 640
TILE = 40
FPS = 60

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("USB Arcade - Maze Chase")

clock = pygame.time.Clock()

font = pygame.font.SysFont("Arial", 25)
big_font = pygame.font.SysFont("Arial", 55)

# --------------------------------
# COLORS
# --------------------------------

BLACK = (0, 0, 0)
BLUE = (30, 80, 220)
YELLOW = (255, 220, 0)
WHITE = (255, 255, 255)
RED = (240, 50, 50)
PINK = (255, 120, 180)
CYAN = (50, 220, 255)

# --------------------------------
# JOYSTICK
# --------------------------------

joystick = None

if pygame.joystick.get_count() > 0:
    joystick = pygame.joystick.Joystick(0)
    joystick.init()
    print("Connected:", joystick.get_name())
else:
    print("No joystick found. Keyboard enabled.")

# Adapt these numbers to your arcade encoder.
DIRECTION_BUTTONS = {
    "left": None,
    "right": None,
    "up": None,
    "down": None
}

# --------------------------------
# MAZE
# --------------------------------

# # = Wall
# . = Coin
# P = Player
# E = Enemy

maze = [
    "####################",
    "#P....#............#",
    "#.##..#.####.####..#",
    "#......#...........#",
    "#.####...##..##....#",
    "#......#...........#",
    "###.##.#.##..##.####",
    "#......#...........#",
    "#.####...##..##....#",
    "#......#...........#",
    "#.##..#.####.####..#",
    "#..................#",
    "####################"
]

ROWS = len(maze)
COLS = len(maze[0])

# Center maze in window
OFFSET_X = (WIDTH - COLS * TILE) // 2
OFFSET_Y = 55

# --------------------------------
# GAME STATE
# --------------------------------

def reset_game():

    global player, enemies, coins, score, lives, game_state

    player = [1, 1]

    enemies = [
        {"pos": [18, 1], "color": RED, "timer": 0},
        {"pos": [18, 11], "color": PINK, "timer": 0},
        {"pos": [1, 11], "color": CYAN, "timer": 0}
    ]

    coins = set()

    for y, row in enumerate(maze):
        for x, char in enumerate(row):
            if char == ".":
                coins.add((x, y))

    score = 0
    lives = 3
    game_state = "playing"


reset_game()

# --------------------------------
# INPUT
# --------------------------------

def get_direction():

    dx = 0
    dy = 0

    keys = pygame.key.get_pressed()

    if keys[pygame.K_LEFT]:
        dx = -1
    elif keys[pygame.K_RIGHT]:
        dx = 1
    elif keys[pygame.K_UP]:
        dy = -1
    elif keys[pygame.K_DOWN]:
        dy = 1

    if joystick and joystick.get_init():

        # Analogue axes
        if joystick.get_numaxes() >= 2:

            x = joystick.get_axis(0)
            y = joystick.get_axis(1)

            if abs(x) > 0.4:
                dx = -1 if x < 0 else 1
                dy = 0

            elif abs(y) > 0.4:
                dy = -1 if y < 0 else 1
                dx = 0

        # Digital hat
        if joystick.get_numhats() > 0:

            hx, hy = joystick.get_hat(0)

            if hx != 0:
                dx = hx
                dy = 0

            elif hy != 0:
                dx = 0
                dy = -hy

        # Arcade direction buttons
        for direction, button in DIRECTION_BUTTONS.items():

            if button is not None and button < joystick.get_numbuttons():

                if joystick.get_button(button):

                    if direction == "left":
                        dx, dy = -1, 0
                    elif direction == "right":
                        dx, dy = 1, 0
                    elif direction == "up":
                        dx, dy = 0, -1
                    elif direction == "down":
                        dx, dy = 0, 1

    return dx, dy


# --------------------------------
# COLLISION
# --------------------------------

def is_wall(x, y):

    if x < 0 or x >= COLS or y < 0 or y >= ROWS:
        return True

    return maze[y][x] == "#"


# --------------------------------
# DRAW MAZE
# --------------------------------

def draw_maze():

    for y, row in enumerate(maze):

        for x, char in enumerate(row):

            px = OFFSET_X + x * TILE
            py = OFFSET_Y + y * TILE

            if char == "#":

                pygame.draw.rect(
                    screen,
                    BLUE,
                    (px, py, TILE, TILE)
                )

            elif (x, y) in coins:

                pygame.draw.circle(
                    screen,
                    YELLOW,
                    (px + TILE // 2, py + TILE // 2),
                    4
                )


# --------------------------------
# DRAW PLAYER
# --------------------------------

def draw_player():

    x, y = player

    px = OFFSET_X + x * TILE + TILE // 2
    py = OFFSET_Y + y * TILE + TILE // 2

    pygame.draw.circle(screen, YELLOW, (px, py), 15)

    # Eyes
    pygame.draw.circle(
        screen, BLACK,
        (px + 5, py - 6), 3
    )


# --------------------------------
# DRAW ENEMIES
# --------------------------------

def draw_enemies():

    for enemy in enemies:

        x, y = enemy["pos"]

        px = OFFSET_X + x * TILE + TILE // 2
        py = OFFSET_Y + y * TILE + TILE // 2

        pygame.draw.circle(
            screen,
            enemy["color"],
            (px, py),
            15
        )

        pygame.draw.circle(
            screen,
            WHITE,
            (px - 5, py - 3),
            4
        )

        pygame.draw.circle(
            screen,
            WHITE,
            (px + 5, py - 3),
            4
        )


# --------------------------------
# MOVE ENEMIES
# --------------------------------

def move_enemies(dt):

    for enemy in enemies:

        enemy["timer"] += dt

        if enemy["timer"] < 0.35:
            continue

        enemy["timer"] = 0

        ex, ey = enemy["pos"]
        px, py = player

        options = [
            (ex - 1, ey),
            (ex + 1, ey),
            (ex, ey - 1),
            (ex, ey + 1)
        ]

        options = [
            pos for pos in options
            if not is_wall(*pos)
        ]

        if options:

            # Chase player with occasional random movement
            if random.random() < 0.8:

                options.sort(
                    key=lambda pos:
                    abs(pos[0] - px) + abs(pos[1] - py)
                )

                enemy["pos"] = options[0]

            else:

                enemy["pos"] = random.choice(options)


# --------------------------------
# MAIN LOOP
# --------------------------------

running = True
move_timer = 0

while running:

    dt = clock.tick(FPS) / 1000

    # EVENTS
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                running = False

            if game_state != "playing" and event.key == pygame.K_RETURN:
                reset_game()

        if event.type == pygame.JOYDEVICEADDED:

            joystick = pygame.joystick.Joystick(event.device_index)
            joystick.init()
            print("Joystick connected")

        if event.type == pygame.JOYDEVICEREMOVED:

            joystick = None
            print("Joystick disconnected")

    screen.fill(BLACK)

    if game_state == "playing":

        # PLAYER MOVEMENT
        move_timer += dt

        if move_timer >= 0.13:

            dx, dy = get_direction()

            new_x = player[0] + dx
            new_y = player[1] + dy

            if not is_wall(new_x, new_y):
                player = [new_x, new_y]

            move_timer = 0

        # COLLECT COINS
        if tuple(player) in coins:

            coins.remove(tuple(player))
            score += 10

        # MOVE ENEMIES
        move_enemies(dt)

        # CHECK ENEMY COLLISIONS
        for enemy in enemies:

            if enemy["pos"] == player:

                lives -= 1

                # Reset player position
                player = [1, 1]

                # Briefly reposition enemies
                enemy["pos"] = [18, 11]

                if lives <= 0:
                    game_state = "lost"

                break

        # WIN CONDITION
        if len(coins) == 0:
            game_state = "won"

        # DRAW GAME
        draw_maze()
        draw_player()
        draw_enemies()

        # SCORE AND LIVES
        screen.blit(
            font.render(f"Score: {score}", True, WHITE),
            (20, 15)
        )

        screen.blit(
            font.render(f"Lives: {lives}", True, WHITE),
            (WIDTH - 120, 15)
        )

    else:

        if game_state == "won":
            message = "YOU WIN!"
            color = YELLOW
        else:
            message = "GAME OVER"
            color = RED

        title = big_font.render(message, True, color)

        screen.blit(
            title,
            title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 30))
        )

        restart = font.render(
            "Press ENTER to restart",
            True,
            WHITE
        )

        screen.blit(
            restart,
            restart.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 35))
        )

    pygame.display.flip()

pygame.quit()
sys.exit()
