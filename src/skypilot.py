
import pygame
import random
import sys

pygame.init()
pygame.joystick.init()

# -----------------------------------------
# SETTINGS
# -----------------------------------------

WIDTH = 900
HEIGHT = 600
FPS = 60

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("SKY PILOT - Arcade Game")

clock = pygame.time.Clock()

font = pygame.font.SysFont("Arial", 28)
big_font = pygame.font.SysFont("Arial", 65)

# -----------------------------------------
# COLORS
# -----------------------------------------

SKY = (90, 190, 255)
WHITE = (255, 255, 255)
BLUE = (30, 100, 220)
RED = (230, 50, 50)
YELLOW = (255, 220, 0)
BLACK = (20, 20, 20)
GREEN = (50, 190, 80)

# -----------------------------------------
# JOYSTICK
# -----------------------------------------

joystick = None

if pygame.joystick.get_count() > 0:
    joystick = pygame.joystick.Joystick(0)
    joystick.init()
    print("Joystick connected:", joystick.get_name())
else:
    print("No joystick found. Keyboard controls enabled.")

# Change these button numbers if needed.
DIRECTION_BUTTONS = {
    "left": None,
    "right": None,
    "up": None,
    "down": None
}

# -----------------------------------------
# PLAYER
# -----------------------------------------

PLANE_WIDTH = 65
PLANE_HEIGHT = 40

player = pygame.Rect(
    120,
    HEIGHT // 2,
    PLANE_WIDTH,
    PLANE_HEIGHT
)

PLAYER_SPEED = 5

# -----------------------------------------
# GAME VARIABLES
# -----------------------------------------

lives = 3
score = 0
level = 1

obstacles = []
stars = []

obstacle_timer = 0
star_timer = 0

invulnerable_timer = 0

game_state = "playing"

# -----------------------------------------
# RESET GAME
# -----------------------------------------

def reset_game():

    global player, lives, score, level
    global obstacles, stars
    global obstacle_timer, star_timer
    global invulnerable_timer, game_state

    player = pygame.Rect(
        120, HEIGHT // 2,
        PLANE_WIDTH, PLANE_HEIGHT
    )

    lives = 3
    score = 0
    level = 1

    obstacles = []
    stars = []

    obstacle_timer = 0
    star_timer = 0
    invulnerable_timer = 0

    game_state = "playing"


# -----------------------------------------
# JOYSTICK INPUT
# -----------------------------------------

def get_direction():

    dx = 0
    dy = 0

    keys = pygame.key.get_pressed()

    # Keyboard backup
    if keys[pygame.K_LEFT]:
        dx = -1
    if keys[pygame.K_RIGHT]:
        dx = 1
    if keys[pygame.K_UP]:
        dy = -1
    if keys[pygame.K_DOWN]:
        dy = 1

    if joystick and joystick.get_init():

        # Analogue joystick
        if joystick.get_numaxes() >= 2:

            x = joystick.get_axis(0)
            y = joystick.get_axis(1)

            deadzone = 0.25

            if abs(x) > deadzone:
                dx = -1 if x < 0 else 1

            if abs(y) > deadzone:
                dy = -1 if y < 0 else 1

        # Digital joystick hat
        if joystick.get_numhats() > 0:

            hx, hy = joystick.get_hat(0)

            if hx != 0:
                dx = hx

            if hy != 0:
                dy = -hy

        # Separate arcade buttons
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

    return dx, dy


# -----------------------------------------
# DRAW PLANE
# -----------------------------------------

def draw_plane():

    # Blink while temporarily invulnerable
    if invulnerable_timer > 0:
        if int(invulnerable_timer * 10) % 2 == 0:
            return

    x = player.x
    y = player.y

    # Main body
    pygame.draw.polygon(
        screen,
        BLUE,
        [
            (x, y + 12),
            (x + 45, y + 12),
            (x + 65, y + 20),
            (x + 45, y + 28),
            (x, y + 28)
        ]
    )

    # Wings
    pygame.draw.polygon(
        screen,
        RED,
        [
            (x + 22, y + 15),
            (x + 35, y),
            (x + 43, y + 15)
        ]
    )

    pygame.draw.polygon(
        screen,
        RED,
        [
            (x + 22, y + 25),
            (x + 35, y + 40),
            (x + 43, y + 25)
        ]
    )

    # Cockpit
    pygame.draw.ellipse(
        screen,
        WHITE,
        (x + 38, y + 14, 12, 9)
    )


# -----------------------------------------
# CLOUD OBSTACLE
# -----------------------------------------

def create_obstacle():

    y = random.randint(40, HEIGHT - 90)

    obstacle = pygame.Rect(
        WIDTH,
        y,
        random.randint(45, 75),
        random.randint(35, 60)
    )

    obstacles.append(obstacle)


def draw_obstacle(obstacle):

    pygame.draw.ellipse(
        screen,
        WHITE,
        obstacle
    )

    pygame.draw.ellipse(
        screen,
        (210, 220, 230),
        (
            obstacle.x + 10,
            obstacle.y + 15,
            obstacle.width - 20,
            obstacle.height - 15
        )
    )


# -----------------------------------------
# STARS
# -----------------------------------------

def create_star():

    y = random.randint(40, HEIGHT - 40)

    star = pygame.Rect(
        WIDTH,
        y,
        20,
        20
    )

    stars.append(star)


def draw_star(star):

    pygame.draw.circle(
        screen,
        YELLOW,
        star.center,
        10
    )


# -----------------------------------------
# BACKGROUND
# -----------------------------------------

clouds = []

for i in range(8):

    clouds.append([
        random.randint(0, WIDTH),
        random.randint(0, HEIGHT),
        random.randint(30, 60)
    ])


def draw_background():

    screen.fill(SKY)

    for cloud in clouds:

        x, y, size = cloud

        pygame.draw.circle(
            screen, WHITE,
            (x, y), size // 2
        )

        pygame.draw.circle(
            screen, WHITE,
            (x + 20, y - 10), size // 2
        )

        pygame.draw.circle(
            screen, WHITE,
            (x + 40, y), size // 2
        )


def move_background(speed):

    for cloud in clouds:

        cloud[0] -= speed * 0.35

        if cloud[0] < -80:
            cloud[0] = WIDTH + random.randint(10, 100)
            cloud[1] = random.randint(0, HEIGHT)


# -----------------------------------------
# MAIN GAME LOOP
# -----------------------------------------

running = True

while running:

    dt = clock.tick(FPS) / 1000

    # -------------------------------------
    # EVENTS
    # -------------------------------------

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

            joystick = pygame.joystick.Joystick(
                event.device_index
            )
            joystick.init()
            print("Joystick connected")

        if event.type == pygame.JOYDEVICEREMOVED:

            joystick = None
            print("Joystick disconnected")

    # -------------------------------------
    # BACKGROUND
    # -------------------------------------

    current_speed = 4 + level * 0.7

    draw_background()
    move_background(current_speed)

    # -------------------------------------
    # GAME
    # -------------------------------------

    if game_state == "playing":

        # Player movement
        dx, dy = get_direction()

        player.x += int(dx * PLAYER_SPEED)
        player.y += int(dy * PLAYER_SPEED)

        # Keep plane inside screen
        player.clamp_ip(screen.get_rect())

        # Increase level every 100 points
        level = score // 100 + 1

        # Spawn obstacles
        obstacle_timer += dt

        spawn_interval = max(
            0.65,
            1.5 - level * 0.08
        )

        if obstacle_timer >= spawn_interval:

            create_obstacle()
            obstacle_timer = 0

        # Spawn stars
        star_timer += dt

        if star_timer >= 2.0:

            create_star()
            star_timer = 0

        # Move obstacles
        for obstacle in obstacles[:]:

            obstacle.x -= int(current_speed)

            if obstacle.right < 0:
                obstacles.remove(obstacle)
                score += 5

        # Move stars
        for star in stars[:]:

            star.x -= int(current_speed)

            if star.right < 0:
                stars.remove(star)

        # Collect stars
        for star in stars[:]:

            if player.colliderect(star):

                stars.remove(star)
                score += 20

        # Collision detection
        if invulnerable_timer > 0:

            invulnerable_timer -= dt

        else:

            for obstacle in obstacles[:]:

                if player.colliderect(obstacle):

                    # Lose exactly one life
                    lives -= 1

                    obstacles.remove(obstacle)

                    # Temporary protection
                    invulnerable_timer = 1.5

                    print("CRASH! Lives remaining:", lives)

                    if lives <= 0:
                        game_state = "game_over"

                    break

        # ---------------------------------
        # DRAW OBJECTS
        # ---------------------------------

        for obstacle in obstacles:
            draw_obstacle(obstacle)

        for star in stars:
            draw_star(star)

        draw_plane()

        # ---------------------------------
        # HUD
        # ---------------------------------

        screen.blit(
            font.render(
                f"Score: {score}",
                True,
                BLACK
            ),
            (20, 20)
        )

        screen.blit(
            font.render(
                f"Lives: {lives}",
                True,
                RED
            ),
            (250, 20)
        )

        screen.blit(
            font.render(
                f"Level: {level}",
                True,
                BLACK
            ),
            (450, 20)
        )

    # -------------------------------------
    # GAME OVER
    # -------------------------------------

    else:

        title = big_font.render(
            "GAME OVER",
            True,
            RED
        )

        screen.blit(
            title,
            title.get_rect(
                center=(WIDTH // 2, HEIGHT // 2 - 60)
            )
        )

        final_score = font.render(
            f"Final score: {score}",
            True,
            BLACK
        )

        screen.blit(
            final_score,
            final_score.get_rect(
                center=(WIDTH // 2, HEIGHT // 2 + 5)
            )
        )

        restart = font.render(
            "Press ENTER to play again",
            True,
            BLACK
        )

        screen.blit(
            restart,
            restart.get_rect(
                center=(WIDTH // 2, HEIGHT // 2 + 60)
            )
        )

    pygame.display.flip()

pygame.quit()
sys.exit()
