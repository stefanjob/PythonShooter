
import pygame
import random
import sys
import math

pygame.init()
pygame.joystick.init()

# =====================================
# SETTINGS
# =====================================

WIDTH = 900
HEIGHT = 700
FPS = 60

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("AIR COMBAT - Arcade Fighter")

clock = pygame.time.Clock()

font = pygame.font.SysFont("Arial", 26)
big_font = pygame.font.SysFont("Arial", 65)

# =====================================
# COLORS
# =====================================

SKY = (100, 180, 240)
WHITE = (255, 255, 255)
BLUE = (30, 80, 220)
RED = (220, 40, 40)
YELLOW = (255, 220, 0)
BLACK = (10, 10, 20)
GREEN = (40, 200, 90)
ORANGE = (255, 130, 20)

# =====================================
# JOYSTICK
# =====================================

joystick = None

if pygame.joystick.get_count() > 0:
    joystick = pygame.joystick.Joystick(0)
    joystick.init()
    print("Joystick:", joystick.get_name())
else:
    print("Keyboard controls enabled")

FIRE_BUTTON = 0

DIRECTION_BUTTONS = {
    "left": None,
    "right": None,
    "up": None,
    "down": None
}

# =====================================
# PLAYER
# =====================================

def create_player():
    return pygame.Rect(420, 560, 55, 65)

player = create_player()

player_speed = 6

# =====================================
# GAME VARIABLES
# =====================================

bullets = []
enemy_bullets = []
enemies = []
bonuses = []
particles = []

score = 0
lives = 3

enemy_timer = 0
bullet_timer = 0
bonus_timer = 0

invulnerable = 0

game_state = "playing"

# =====================================
# BACKGROUND STARS
# =====================================

stars = []

for i in range(90):
    stars.append([
        random.randint(0, WIDTH),
        random.randint(0, HEIGHT),
        random.randint(1, 3)
    ])

def draw_background():

    screen.fill(SKY)

    for star in stars:

        pygame.draw.circle(
            screen,
            WHITE,
            (star[0], star[1]),
            star[2]
        )

        star[1] += star[2] + 1

        if star[1] > HEIGHT:
            star[0] = random.randint(0, WIDTH)
            star[1] = 0

# =====================================
# DRAW PLAYER PLANE
# =====================================

def draw_player():

    if invulnerable > 0 and int(invulnerable * 10) % 2 == 0:
        return

    x = player.centerx
    y = player.centery

    # Wings
    pygame.draw.polygon(
        screen, BLUE,
        [
            (x, y - 25),
            (x - 42, y + 22),
            (x - 30, y + 28),
            (x + 30, y + 28),
            (x + 42, y + 22)
        ]
    )

    # Body
    pygame.draw.polygon(
        screen, WHITE,
        [
            (x, y - 34),
            (x - 10, y + 30),
            (x + 10, y + 30)
        ]
    )

    # Cockpit
    pygame.draw.ellipse(
        screen, RED,
        (x - 5, y - 10, 10, 20)
    )

# =====================================
# DRAW ENEMY
# =====================================

def draw_enemy(enemy):

    x = enemy.centerx
    y = enemy.centery

    pygame.draw.polygon(
        screen, RED,
        [
            (x, y + 28),
            (x - 40, y - 20),
            (x - 25, y - 25),
            (x + 25, y - 25),
            (x + 40, y - 20)
        ]
    )

    pygame.draw.polygon(
        screen, ORANGE,
        [
            (x, y + 32),
            (x - 10, y - 28),
            (x + 10, y - 28)
        ]
    )

# =====================================
# CREATE ENEMY
# =====================================

def create_enemy():

    x = random.randint(50, WIDTH - 80)

    enemies.append({
        "rect": pygame.Rect(x, -70, 55, 65),
        "speed": random.randint(3, 5),
        "shoot_timer": random.uniform(1, 3)
    })

# =====================================
# PLAYER SHOOTING
# =====================================

def shoot():

    bullets.append(
        pygame.Rect(
            player.centerx - 4,
            player.top - 15,
            8,
            20
        )
    )

# =====================================
# INPUT
# =====================================

def get_direction():

    dx = 0
    dy = 0

    keys = pygame.key.get_pressed()

    if keys[pygame.K_LEFT]:
        dx = -1
    if keys[pygame.K_RIGHT]:
        dx = 1
    if keys[pygame.K_UP]:
        dy = -1
    if keys[pygame.K_DOWN]:
        dy = 1

    if joystick and joystick.get_init():

        if joystick.get_numaxes() >= 2:

            x = joystick.get_axis(0)
            y = joystick.get_axis(1)

            if abs(x) > 0.25:
                dx = -1 if x < 0 else 1

            if abs(y) > 0.25:
                dy = -1 if y < 0 else 1

        if joystick.get_numhats() > 0:

            hx, hy = joystick.get_hat(0)

            if hx:
                dx = hx

            if hy:
                dy = -hy

        for direction, button in DIRECTION_BUTTONS.items():

            if button is not None and button < joystick.get_numbuttons():

                if joystick.get_button(button):

                    if direction == "left":
                        dx = -1
                    elif direction == "right":
                        dx = 1
                    elif direction == "up":
                        dy = -1
                    elif direction == "down":
                        dy = 1

    return dx, dy


def is_firing():

    keys = pygame.key.get_pressed()

    return (
        keys[pygame.K_SPACE]
        or (
            joystick is not None
            and joystick.get_init()
            and FIRE_BUTTON < joystick.get_numbuttons()
            and joystick.get_button(FIRE_BUTTON)
        )
    )

# =====================================
# RESET GAME
# =====================================

def reset_game():

    global player, bullets, enemy_bullets
    global enemies, bonuses, particles
    global score, lives, enemy_timer
    global bullet_timer, bonus_timer
    global invulnerable, game_state

    player = create_player()

    bullets = []
    enemy_bullets = []
    enemies = []
    bonuses = []
    particles = []

    score = 0
    lives = 3

    enemy_timer = 0
    bullet_timer = 0
    bonus_timer = 0

    invulnerable = 0

    game_state = "playing"

# =====================================
# MAIN LOOP
# =====================================

running = True

while running:

    dt = clock.tick(FPS) / 1000

    # EVENTS
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                running = False

            if game_state != "playing":
                if event.key == pygame.K_RETURN:
                    reset_game()

        if event.type == pygame.JOYDEVICEADDED:

            joystick = pygame.joystick.Joystick(event.device_index)
            joystick.init()

        if event.type == pygame.JOYDEVICEREMOVED:

            joystick = None

    draw_background()

    if game_state == "playing":

        level = score // 1000 + 1

        # PLAYER MOVEMENT
        dx, dy = get_direction()

        player.x += int(dx * player_speed)
        player.y += int(dy * player_speed)

        player.clamp_ip(screen.get_rect())

        # SHOOTING
        bullet_timer -= dt

        if is_firing() and bullet_timer <= 0:

            shoot()
            bullet_timer = 0.22

        # PLAYER BULLETS
        for bullet in bullets[:]:

            bullet.y -= 10

            if bullet.bottom < 0:
                bullets.remove(bullet)

        # ENEMY GENERATION
        enemy_timer += dt

        if enemy_timer > max(0.45, 1.4 - level * 0.1):

            create_enemy()
            enemy_timer = 0

        # ENEMY MOVEMENT AND SHOOTING
        for enemy in enemies[:]:

            enemy["rect"].y += enemy["speed"] + level

            enemy["shoot_timer"] -= dt

            if enemy["shoot_timer"] <= 0:

                enemy_bullets.append(
                    pygame.Rect(
                        enemy["rect"].centerx - 4,
                        enemy["rect"].bottom,
                        8,
                        16
                    )
                )

                enemy["shoot_timer"] = random.uniform(1.5, 3)

            if enemy["rect"].top > HEIGHT:

                enemies.remove(enemy)

        # ENEMY BULLETS
        for bullet in enemy_bullets[:]:

            bullet.y += 7 + level

            if bullet.top > HEIGHT:
                enemy_bullets.remove(bullet)

        # ENEMY COLLISION WITH PLAYER BULLETS
        for bullet in bullets[:]:

            for enemy in enemies[:]:

                if bullet.colliderect(enemy["rect"]):

                    bullets.remove(bullet)
                    enemies.remove(enemy)

                    score += 100

                    break

        # BONUS GENERATION
        bonus_timer += dt

        if bonus_timer > 10:

            bonuses.append(
                pygame.Rect(
                    random.randint(30, WIDTH - 50),
                    -30,
                    25,
                    25
                )
            )

            bonus_timer = 0

        for bonus in bonuses[:]:

            bonus.y += 4

            if bonus.top > HEIGHT:
                bonuses.remove(bonus)

            elif bonus.colliderect(player):

                bonuses.remove(bonus)
                lives = min(3, lives + 1)
                score += 50

        # PLAYER DAMAGE
        if invulnerable > 0:
            invulnerable -= dt

        else:

            hit = False

            for enemy in enemies[:]:

                if player.colliderect(enemy["rect"]):

                    enemies.remove(enemy)
                    hit = True
                    break

            if not hit:

                for bullet in enemy_bullets[:]:

                    if player.colliderect(bullet):

                        enemy_bullets.remove(bullet)
                        hit = True
                        break

            if hit:

                lives -= 1
                invulnerable = 1.5

                if lives <= 0:
                    game_state = "game_over"

        # DRAW PLAYER AND ENEMIES
        for enemy in enemies:
            draw_enemy(enemy["rect"])

        for bullet in bullets:
            pygame.draw.rect(screen, YELLOW, bullet)

        for bullet in enemy_bullets:
            pygame.draw.rect(screen, RED, bullet)

        for bonus in bonuses:

            pygame.draw.circle(
                screen, GREEN,
                bonus.center, 13
            )

        draw_player()

        # HUD
        screen.blit(
            font.render(f"Score: {score}", True, WHITE),
            (20, 20)
        )

        screen.blit(
            font.render(f"Lives: {lives}", True, WHITE),
            (250, 20)
        )

        screen.blit(
            font.render(f"Level: {level}", True, WHITE),
            (450, 20)
        )

    else:

        title = big_font.render(
            "GAME OVER",
            True,
            RED
        )

        screen.blit(
            title,
            title.get_rect(
                center=(WIDTH // 2, HEIGHT // 2 - 50)
            )
        )

        result = font.render(
            f"Final score: {score}",
            True,
            WHITE
        )

        screen.blit(
            result,
            result.get_rect(
                center=(WIDTH // 2, HEIGHT // 2 + 10)
            )
        )

        restart = font.render(
            "Press ENTER to restart",
            True,
            WHITE
        )

        screen.blit(
            restart,
            restart.get_rect(
                center=(WIDTH // 2, HEIGHT // 2 + 65)
            )
        )

    pygame.display.flip()

pygame.quit()
sys.exit()
