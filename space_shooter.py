from pathlib import Path

import pygame
import random
import sys

# ----------------------------------
# INITIALIZATION
# ----------------------------------

pygame.init()
pygame.joystick.init()

WIDTH = 800
HEIGHT = 600
FPS = 60

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("USB Joystick Space Shooter")

clock = pygame.time.Clock()

font = pygame.font.SysFont(None, 36)
large_font = pygame.font.SysFont(None, 64)

enemy_image = pygame.image.load(str(Path(__file__).parent / "imgs" / "enemy.png"))
player_image = pygame.image.load(str(Path(__file__).parent / "imgs" / "player.png"))

# ----------------------------------
# JOYSTICK SETUP
# ----------------------------------

joystick = None

if pygame.joystick.get_count() > 0:
    joystick = pygame.joystick.Joystick(0)
    joystick.init()
    print("Connected:", joystick.get_name())
else:
    print("No joystick found. Use keyboard controls.")

# For digital arcade encoders, enter the
# button numbers discovered in input_test.py.
#
# Example: {"left": 0, "right": 1,
#           "up": 2, "down": 3}

DIRECTION_BUTTONS = {
    "left": None,
    "right": None,
    "up": None,
    "down": None
}

FIRE_BUTTON = 0

# ----------------------------------
# COLORS
# ----------------------------------

BLACK = (10, 10, 25)
WHITE = (255, 255, 255)
BLUE = (50, 150, 255)
RED = (255, 70, 70)
YELLOW = (255, 220, 50)
GREEN = (50, 220, 100)

# ----------------------------------
# PLAYER
# ----------------------------------

player = pygame.Rect(
    WIDTH // 2 - 20,
    HEIGHT - 80,
    40,
    40
)

PLAYER_SPEED = 5

# ----------------------------------
# GAME OBJECTS
# ----------------------------------

bullets = []
enemies = []

score = 0
lives = 3
game_over = False

shoot_delay = 0
enemy_timer = 0

# ----------------------------------
# INPUT
# ----------------------------------

def get_direction():

    dx = 0
    dy = 0

    keys = pygame.key.get_pressed()

    # Keyboard fallback
    if keys[pygame.K_LEFT]:
        dx -= 1
    if keys[pygame.K_RIGHT]:
        dx += 1
    if keys[pygame.K_UP]:
        dy -= 1
    if keys[pygame.K_DOWN]:
        dy += 1

    if joystick and joystick.get_init():

        # Analogue axes
        if joystick.get_numaxes() >= 2:

            x = joystick.get_axis(0)
            y = joystick.get_axis(1)

            deadzone = 0.20

            if abs(x) > deadzone:
                dx = x

            if abs(y) > deadzone:
                dy = y

        # Digital directional hat
        if joystick.get_numhats() > 0:
            hat_x, hat_y = joystick.get_hat(0)

            if hat_x != 0:
                dx = hat_x

            if hat_y != 0:
                dy = -hat_y

        # Digital arcade buttons
        for direction, button in DIRECTION_BUTTONS.items():

            if button is not None:
                if button < joystick.get_numbuttons():
                    if joystick.get_button(button):

                        if direction == "left":
                            dx = -1
                        elif direction == "right":
                            dx = 1
                        elif direction == "up":
                            dy = -1
                        elif direction == "down":
                            dy = 1

    # Normalize diagonal movement
    if dx != 0 and dy != 0:
        dx *= 0.7071
        dy *= 0.7071

    return dx, dy


def is_shooting():

    keys = pygame.key.get_pressed()

    keyboard_fire = keys[pygame.K_SPACE]

    joystick_fire = (
        joystick is not None
        and joystick.get_init()
        and FIRE_BUTTON < joystick.get_numbuttons()
        and joystick.get_button(FIRE_BUTTON)
    )

    return keyboard_fire or joystick_fire


# ----------------------------------
# GAME FUNCTIONS
# ----------------------------------

def create_enemy():

    x = random.randint(20, WIDTH - 50)

    enemy = pygame.Rect(x, -40, 35, 35)

    enemies.append(enemy)


def draw_player():
    # Spaceship body
    screen.blit(player_image, player)


def draw_text(text, x, y):

    image = font.render(text, True, WHITE)
    screen.blit(image, (x, y))


# ----------------------------------
# MAIN GAME LOOP
# ----------------------------------

running = True

while running:

    dt = clock.tick(FPS) / 1000.0

    # ----------------------------------
    # EVENTS
    # ----------------------------------

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                running = False

            if game_over and event.key == pygame.K_RETURN:
                player.x = WIDTH // 2 - 20
                bullets.clear()
                enemies.clear()
                score = 0
                lives = 3
                game_over = False

        elif event.type == pygame.JOYDEVICEREMOVED:

            joystick = None
            print("Joystick disconnected")

        elif event.type == pygame.JOYDEVICEADDED:

            joystick = pygame.joystick.Joystick(event.device_index)
            joystick.init()
            print("Joystick connected:", joystick.get_name())

    if not game_over:

        # ----------------------------------
        # PLAYER MOVEMENT
        # ----------------------------------

        dx, dy = get_direction()

        player.x += int(dx * PLAYER_SPEED)
        player.y += int(dy * PLAYER_SPEED)

        player.clamp_ip(screen.get_rect())

        # ----------------------------------
        # SHOOTING
        # ----------------------------------

        shoot_delay -= dt

        if is_shooting() and shoot_delay <= 0:

            bullet = pygame.Rect(
                player.centerx - 3,
                player.top - 12,
                6,
                15
            )

            bullets.append(bullet)
            shoot_delay = 0.25

            shot_sound = pygame.mixer.music.load(str(Path(__file__).parent / "sounds" / "shot.mp3"))
            pygame.mixer.music.play()

        # ----------------------------------
        # BULLETS
        # ----------------------------------

        for bullet in bullets[:]:

            bullet.y -= 9

            if bullet.bottom < 0:
                bullets.remove(bullet)

        # ----------------------------------
        # ENEMIES
        # ----------------------------------

        enemy_timer += dt

        if enemy_timer >= 1.0:

            create_enemy()
            enemy_timer = 0

        for enemy in enemies[:]:

            enemy.y += 3

            if enemy.top > HEIGHT:

                death_sound = pygame.mixer.music.load(str(Path(__file__).parent / "sounds" / "death.wav"))
                pygame.mixer.music.play()

                enemies.remove(enemy)
                lives -= 1

        # ----------------------------------
        # COLLISIONS
        # ----------------------------------

        for bullet in bullets[:]:

            for enemy in enemies[:]:

                if bullet.colliderect(enemy):

                    explosion_sound = pygame.mixer.music.load(str(Path(__file__).parent / "sounds" / "explosion.mp3"))
                    pygame.mixer.music.play()

                    bullets.remove(bullet)
                    enemies.remove(enemy)

                    score += 10
                    break

        # Player collision
        for enemy in enemies[:]:

            if player.colliderect(enemy):

                death_sound = pygame.mixer.music.load(str(Path(__file__).parent / "sounds" / "death.wav"))
                pygame.mixer.music.play()
                
                enemies.remove(enemy)
                lives -= 1

        if lives <= 0:
            game_over = True
            gameover_sound = pygame.mixer.music.load(str(Path(__file__).parent / "sounds" / "gameover.wav"))
            pygame.mixer.music.play()

    # ----------------------------------
    # DRAWING
    # ----------------------------------

    screen.fill(BLACK)

    if not game_over:

        draw_player()

        for bullet in bullets:
            pygame.draw.rect(screen, YELLOW, bullet)

        for enemy in enemies:
            screen.blit(enemy_image, enemy)

        draw_text(f"Score: {score}", 20, 20)
        draw_text(f"Lives: {lives}", 650, 20)

    else:
           
        message = large_font.render(
            "GAME OVER",
            True,
            RED
        )

        screen.blit(
            message,
            message.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 40))
        )

        draw_text(
            f"Final score: {score}",
            WIDTH // 2 - 90,
            HEIGHT // 2 + 20
        )

        draw_text(
            "Press ENTER to restart",
            WIDTH // 2 - 130,
            HEIGHT // 2 + 70
        )

    pygame.display.flip()

pygame.quit()
sys.exit()

