
import pygame
import random
import math
import json

pygame.init()

import math
import struct
import io
import wave

pygame.mixer.init()

def make_sound(frequency, duration, volume=0.3):
    sample_rate = 22050
    samples = int(sample_rate * duration)
    data = bytearray()

    for i in range(samples):
        t = i / sample_rate
        fade = max(0, 1 - i / samples)
        value = int(
            32767 * volume * fade *
            math.sin(2 * math.pi * frequency * t)
        )
        data.extend(struct.pack("<h", value))

    return pygame.mixer.Sound(buffer=bytes(data))


shoot_sound = make_sound(900, 0.10, 0.25)
hit_sound = make_sound(180, 0.25, 0.35)
coin_sound = make_sound(1200, 0.12, 0.25)
explosion_sound = make_sound(90, 0.40, 0.4)
powerup_sound = make_sound(700, 0.30, 0.3)
gameover_sound = make_sound(120, 0.8, 0.35)

# ---------------- SETTINGS ----------------
WIDTH, HEIGHT = 1000, 650
FPS = 60
GROUND = HEIGHT - 45

GRAVITY = 0.42
THRUST = -0.85

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("JETPACK MAYHEM")
clock = pygame.time.Clock()

FONT = pygame.font.SysFont("arial", 28, bold=True)
BIG_FONT = pygame.font.SysFont("arial", 64, bold=True)
SMALL_FONT = pygame.font.SysFont("arial", 20)

WHITE = (255, 255, 255)
BLACK = (10, 12, 25)
CYAN = (30, 220, 255)
YELLOW = (255, 220, 40)
RED = (255, 65, 75)
PURPLE = (180, 80, 255)
GREEN = (50, 255, 130)

# ---------------- JOYSTICK ----------------
pygame.joystick.init()
joystick = None

def connect_joystick():
    global joystick
    joystick = None
    pygame.joystick.quit()
    pygame.joystick.init()

    if pygame.joystick.get_count() > 0:
        joystick = pygame.joystick.Joystick(0)
        joystick.init()
        print("Joystick connected:", joystick.get_name())
    else:
        print("No joystick found. Keyboard controls active.")

connect_joystick()

# ---------------- HIGH SCORE ----------------
HIGH_SCORE_FILE = "jetpack_highscore.json"

def load_high_score():
    try:
        with open(HIGH_SCORE_FILE, "r") as f:
            return json.load(f).get("high_score", 0)
    except (OSError, ValueError):
        return 0

def save_high_score(score):
    try:
        with open(HIGH_SCORE_FILE, "w") as f:
            json.dump({"high_score": score}, f)
    except OSError:
        pass

high_score = load_high_score()

# ---------------- GAME VARIABLES ----------------
player = pygame.Rect(150, HEIGHT // 2, 42, 38)
player_y = float(player.y)
velocity_y = 0

bullets = []
enemies = []

shoot_cooldown = 0
enemy_spawn_timer = 0

obstacles = []
coins = []
powerups = []
particles = []

stars = [
    [random.randint(0, WIDTH),
     random.randint(0, HEIGHT),
     random.uniform(1, 4)]
    for _ in range(100)
]

score = 0
lives = 3
shield_timer = 0
game_speed = 5

spawn_timer = 0
coin_timer = 0
powerup_timer = 0
shake = 0

game_state = "menu"
paused = False
thrusting = False


# ---------------- FUNCTIONS ----------------
def draw_text(text, font, color, x, y, center=True):
    image = font.render(str(text), True, color)
    rect = image.get_rect()

    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)

    screen.blit(image, rect)

def shoot():
    global shoot_cooldown

    if shoot_cooldown <= 0:
        bullets.append(
            pygame.Rect(
                player.right,
                player.centery - 4,
                22,
                8
            )
        )

        shoot_sound.play()
        shoot_cooldown = 15

def spawn_enemy():
    enemies.append({
        "rect": pygame.Rect(
            WIDTH + 30,
            random.randint(80, GROUND - 80),
            45,
            35
        ),
        "speed": random.uniform(3, 6)
    })

def draw_enemies():
    for enemy in enemies:
        r = enemy["rect"]

        pygame.draw.rect(
            screen, RED, r, border_radius=8
        )

        pygame.draw.circle(
            screen, YELLOW,
            (r.centerx, r.centery), 7
        )

        pygame.draw.line(
            screen, WHITE,
            (r.left, r.top),
            (r.right, r.top), 3
        )

def create_explosion(x, y, color, amount=20):
    for _ in range(amount):
        angle = random.uniform(0, math.tau)
        velocity = random.uniform(1, 6)

        particles.append({
            "x": float(x),
            "y": float(y),
            "vx": math.cos(angle) * velocity,
            "vy": math.sin(angle) * velocity,
            "life": random.randint(15, 35),
            "color": color,
            "size": random.randint(2, 6)
        })


def reset_game():
    global player, player_y, velocity_y
    global obstacles, coins, powerups, particles
    global score, lives, shield_timer, game_speed
    global spawn_timer, coin_timer, powerup_timer
    global shake, paused, game_state

    player = pygame.Rect(150, HEIGHT // 2, 42, 38)
    player_y = float(player.y)
    velocity_y = 0

    obstacles = []
    coins = []
    powerups = []
    particles = []

    score = 0
    lives = 3
    shield_timer = 0
    game_speed = 5

    spawn_timer = 0
    coin_timer = 0
    powerup_timer = 0

    shake = 0
    paused = False
    game_state = "playing"


def spawn_obstacle():
    # Gaps become smaller as the score increases
    gap_size = max(105, 270 - (score // 100) * 12)

    gap_y = random.randint(
        int(gap_size / 2 + 30),
        int(HEIGHT - gap_size / 2 - 30)
    )

    obstacles.append({
        "x": WIDTH + 20,
        "gap_y": gap_y,
        "gap": gap_size,
        "passed": False
    })


def spawn_coin():
    coins.append({
        "x": WIDTH + 20,
        "y": random.randint(100, HEIGHT - 100)
    })


def spawn_powerup():
    powerups.append({
        "x": WIDTH + 20,
        "y": random.randint(100, HEIGHT - 100)
    })


def hit_player():
    global lives, shield_timer, shake, game_state

    if shield_timer > 0:
        return

    lives -= 1
    shield_timer = 100
    shake = 15
    
    hit_sound.play()

    create_explosion(
        player.centerx,
        player.centery,
        RED,
        35
    )

    if lives <= 0:
        gameover_sound.play()
        game_state = "gameover"


def draw_player():
    if thrusting:
        pygame.draw.polygon(screen, YELLOW, [
            (player.left + 5, player.centery - 7),
            (player.left - random.randint(12, 28), player.centery),
            (player.left + 5, player.centery + 7)
        ])

    pygame.draw.ellipse(screen, CYAN, player)

    pygame.draw.circle(
        screen, WHITE,
        (player.right - 9, player.y + 11), 8
    )

    pygame.draw.circle(
        screen, BLACK,
        (player.right - 6, player.y + 11), 4
    )

    if shield_timer > 0:
        pygame.draw.ellipse(
            screen, PURPLE,
            player.inflate(22, 22), 3
        )


def draw_background():
    screen.fill(BLACK)

    for star in stars:
        star[0] -= star[2] * (game_speed / 5)

        if star[0] < 0:
            star[0] = WIDTH
            star[1] = random.randint(0, HEIGHT)

        pygame.draw.circle(
            screen,
            (120, 140, 180),
            (int(star[0]), int(star[1])),
            max(1, int(star[2] / 2))
        )


def draw_obstacles():
    for obs in obstacles:
        x = int(obs["x"])

        gap_top = int(obs["gap_y"] - obs["gap"] / 2)
        gap_bottom = int(obs["gap_y"] + obs["gap"] / 2)

        pygame.draw.rect(
            screen, (65, 70, 100),
            (x, 0, 65, gap_top)
        )

        pygame.draw.rect(
            screen, CYAN,
            (x, gap_top - 8, 65, 8)
        )

        pygame.draw.rect(
            screen, (65, 70, 100),
            (x, gap_bottom, 65, HEIGHT - gap_bottom)
        )

        pygame.draw.rect(
            screen, CYAN,
            (x, gap_bottom, 65, 8)
        )


def draw_coins():
    for coin in coins:
        x, y = int(coin["x"]), int(coin["y"])

        pygame.draw.circle(screen, YELLOW, (x, y), 12)
        pygame.draw.circle(screen, WHITE, (x, y), 5)


def draw_powerups():
    for item in powerups:
        x, y = int(item["x"]), int(item["y"])

        pygame.draw.circle(screen, PURPLE, (x, y), 17)
        draw_text("S", SMALL_FONT, WHITE, x, y)


def update_particles():
    for p in particles[:]:
        p["x"] += p["vx"]
        p["y"] += p["vy"]
        p["life"] -= 1

        if p["life"] <= 0:
            particles.remove(p)
        else:
            pygame.draw.circle(
                screen,
                p["color"],
                (int(p["x"]), int(p["y"])),
                p["size"]
            )


def draw_hud():
    difficulty = min(10, 1 + score // 150)

    draw_text(f"SCORE: {score}", FONT, WHITE, 20, 18, False)
    draw_text(f"BEST: {high_score}", FONT, YELLOW, 20, 52, False)

    draw_text(
        f"LIVES: {'♥ ' * lives}",
        FONT, RED, WIDTH - 190, 18, False
    )

    draw_text(
        f"DIFFICULTY: {difficulty}/10",
        FONT,
        RED if difficulty >= 7 else WHITE,
        WIDTH // 2, 18
    )

    if shield_timer > 0:
        draw_text(
            "SHIELD ACTIVE",
            SMALL_FONT, PURPLE,
            WIDTH // 2, 55
        )


# ---------------- MAIN LOOP ----------------
running = True

while running:
    dt = min(clock.tick(FPS) / 16.667, 2)

    # -------- EVENTS --------
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.JOYDEVICEADDED:
            connect_joystick()

        elif event.type == pygame.JOYDEVICEREMOVED:
            connect_joystick()

        elif event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                running = False

            if game_state == "menu":
                if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    reset_game()

            elif game_state == "gameover":
                if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    reset_game()

            elif event.key == pygame.K_p:
                paused = not paused

    keys = pygame.key.get_pressed()

    # -------- GAME UPDATE --------
    if game_state == "playing" and not paused:

        # Controls
        horizontal = 0
        thrusting = keys[pygame.K_SPACE] or keys[pygame.K_UP]

        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            horizontal -= 1

        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            horizontal += 1

        if joystick and joystick.get_init():

            if joystick.get_numaxes() > 0:
                axis_x = joystick.get_axis(0)

                if abs(axis_x) > 0.25:
                    horizontal = axis_x

            if joystick.get_numaxes() > 1:
                if joystick.get_axis(1) < -0.35:
                    thrusting = True

            if joystick.get_numhats() > 0:
                hat_x, hat_y = joystick.get_hat(0)

                if hat_x:
                    horizontal = hat_x

                if hat_y > 0:
                    thrusting = True

            if joystick.get_numbuttons() > 0:
                if joystick.get_button(0):
                    thrusting = True

            shooting = keys[pygame.K_x] or keys[pygame.K_LCTRL]

            if joystick and joystick.get_init():
                if joystick.get_numbuttons() > 1:
                    if joystick.get_button(1):
                        shooting = True

            if shooting:
                shoot()

            if shoot_cooldown > 0:
                shoot_cooldown -= dt

            # Gegner erscheinen
            enemy_spawn_timer += dt

            if enemy_spawn_timer > max(25, 100 - score / 30):
                spawn_enemy()
                enemy_spawn_timer = 0

            # Geschosse bewegen
            for bullet in bullets[:]:
                bullet.x += 12 * dt

                if bullet.left > WIDTH:
                    bullets.remove(bullet)

            # Gegner bewegen und Kollision prüfen
            for enemy in enemies[:]:
                enemy["rect"].x -= enemy["speed"] * dt

                if player.colliderect(enemy["rect"]):
                    hit_player()
                    enemies.remove(enemy)
                    continue

                if enemy["rect"].right < 0:
                    enemies.remove(enemy)
                    continue

                # Geschoss trifft Gegner
                for bullet in bullets[:]:
                    if bullet.colliderect(enemy["rect"]):
                        bullets.remove(bullet)
                        enemies.remove(enemy)

                        score += 50
                        explosion_sound.play()

                        create_explosion(
                            enemy["rect"].centerx,
                            enemy["rect"].centery,
                            RED,
                            25
                        )
                        break

        # Difficulty: speed increases
        game_speed = min(17, 5 + score / 120)

        # Difficulty: gravity increases after 500 points
        if score >= 500:
            current_gravity = GRAVITY + min(
                0.35, (score - 500) / 3000
            )
        else:
            current_gravity = GRAVITY

        # Player physics
        if thrusting:
            velocity_y += THRUST * dt
        else:
            velocity_y += current_gravity * dt

        velocity_y = max(-9, min(velocity_y, 9))

        player_y += velocity_y * dt

        player.x += int(horizontal * 5 * dt)
        player.x = max(20, min(WIDTH // 2, player.x))

        player.y = int(player_y)

        # Spawn obstacles more frequently
        spawn_timer += dt
        coin_timer += dt
        powerup_timer += dt

        obstacle_interval = max(
            30, 105 - score / 12
        )

        if spawn_timer > obstacle_interval:
            spawn_obstacle()
            spawn_timer = 0

        if coin_timer > 65:
            spawn_coin()
            coin_timer = 0

        if powerup_timer > 650:
            spawn_powerup()
            powerup_timer = 0

        # Obstacles
        for obs in obstacles[:]:
            obs["x"] -= game_speed * dt

            gap_top = obs["gap_y"] - obs["gap"] / 2
            gap_bottom = obs["gap_y"] + obs["gap"] / 2

            top_rect = pygame.Rect(
                int(obs["x"]), 0, 65, int(gap_top)
            )

            bottom_rect = pygame.Rect(
                int(obs["x"]), int(gap_bottom),
                65, HEIGHT - int(gap_bottom)
            )

            if player.colliderect(top_rect) or \
               player.colliderect(bottom_rect):
                hit_player()

            if not obs["passed"] and obs["x"] + 65 < player.left:
                obs["passed"] = True
                score += 10

            if obs["x"] < -80:
                obstacles.remove(obs)

        # Coins
        for coin in coins[:]:
            coin["x"] -= game_speed * dt

            rect = pygame.Rect(
                int(coin["x"]) - 12,
                int(coin["y"]) - 12,
                24, 24
            )

            if player.colliderect(rect):
                score += 25
                coin_sound.play()

                create_explosion(
                    coin["x"], coin["y"], YELLOW, 12
                )

                coins.remove(coin)

            elif coin["x"] < -30:
                coins.remove(coin)

        # Powerups
        for item in powerups[:]:
            item["x"] -= game_speed * dt

            rect = pygame.Rect(
                int(item["x"]) - 17,
                int(item["y"]) - 17,
                34, 34
            )

            if player.colliderect(rect):
                shield_timer = 600
                score += 50

                create_explosion(
                    item["x"], item["y"], PURPLE, 20
                )

                powerups.remove(item)

            elif item["x"] < -30:
                powerups.remove(item)

        # Screen boundaries
        if player.top < 0 or player.bottom > GROUND:
            hit_player()

            player_y = max(
                0, min(player_y, GROUND - player.height)
            )

            player.y = int(player_y)
            velocity_y = 0

        if shield_timer > 0:
            shield_timer = max(0, shield_timer - dt)

        # High score
        if score > high_score:
            high_score = score
            save_high_score(high_score)

        shake = max(0, shake - dt)

    # -------- DRAW --------
    draw_background()

    if shake > 0:
        offset_x = random.randint(-int(shake), int(shake))
        offset_y = random.randint(-int(shake), int(shake))
    else:
        offset_x = offset_y = 0

    world = pygame.Surface((WIDTH, HEIGHT))

    old_screen = screen
    screen = world

    draw_obstacles()
    draw_coins()
    draw_powerups()

    if game_state == "playing":
        draw_player()

    update_particles()

    pygame.draw.rect(
        screen, (45, 45, 65),
        (0, GROUND, WIDTH, HEIGHT - GROUND)
    )

    pygame.draw.line(
        screen, CYAN,
        (0, GROUND), (WIDTH, GROUND), 3
    )

    # Laser zeichnen
    for bullet in bullets:
        pygame.draw.rect(
            screen,
            GREEN,
            bullet,
            border_radius=4
        )

    # Gegner zeichnen
    draw_enemies()

    screen = old_screen
    screen.blit(world, (offset_x, offset_y))

    if game_state == "playing":
        draw_hud()

    elif game_state == "menu":
        draw_text(
            "JETPACK MAYHEM",
            BIG_FONT, CYAN,
            WIDTH // 2, 190
        )

        draw_text(
            "FLY. DODGE. COLLECT. SURVIVE.",
            FONT, WHITE,
            WIDTH // 2, 270
        )

        draw_text(
            "PRESS SPACE OR ENTER TO START",
            FONT, YELLOW,
            WIDTH // 2, 370
        )

        draw_text(
            "SPACE / UP = FLY | LEFT / RIGHT = MOVE",
            SMALL_FONT, WHITE,
            WIDTH // 2, 430
        )

        draw_text(
            "JOYSTICK: UP TO FLY, LEFT/RIGHT TO MOVE",
            SMALL_FONT, WHITE,
            WIDTH // 2, 465
        )

    elif game_state == "gameover":
        draw_text(
            "GAME OVER!",
            BIG_FONT, RED,
            WIDTH // 2, 220
        )

        draw_text(
            f"YOUR SCORE: {score}",
            FONT, WHITE,
            WIDTH // 2, 310
        )

        draw_text(
            f"BEST SCORE: {high_score}",
            FONT, YELLOW,
            WIDTH // 2, 355
        )

        draw_text(
            "PRESS SPACE OR ENTER TO PLAY AGAIN",
            FONT, CYAN,
            WIDTH // 2, 430
        )

    if paused:
        overlay = pygame.Surface(
            (WIDTH, HEIGHT), pygame.SRCALPHA
        )

        overlay.fill((0, 0, 0, 160))
        screen.blit(overlay, (0, 0))

        draw_text(
            "PAUSED", BIG_FONT, YELLOW,
            WIDTH // 2, HEIGHT // 2
        )

        draw_text(
            "PRESS P TO CONTINUE",
            FONT, WHITE,
            WIDTH // 2, HEIGHT // 2 + 70
        )

    pygame.display.flip()

pygame.quit()
