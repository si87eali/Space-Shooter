# main.py
# Space Shooter - Full game (commits 1-12 integrated)
# Requirements: pygame, the four mp3 files in the same folder:
#   genesis.mp3, ego.mp3, ls_mob.mp3, spacy_funk.mp3
# Run: python main.py

import pygame
import random
import sys
import os
import csv
import time
from abc import ABC, abstractmethod

# ----------------------
# COMMIT 1: INITIAL SETUP (imports, pygame init, window, colors, font)
# ----------------------
pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 600, 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Space Shooter - Persistent Dataset CSV")

# ----------------------
# COMMIT 9: Game constants and colors
# ----------------------
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GRAY = (60, 60, 60)

clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 35)

# CSV setup (folder & path)
os.makedirs("data", exist_ok=True)
csv_path = os.path.join("data", "game_dataset.csv")

# ----------------------
# COMMIT 2: Abstract Base Class (GameObject)
# ----------------------
class GameObject(ABC):
    def __init__(self, x, y):
        self._x = x
        self._y = y

    @abstractmethod
    def move(self):
        pass

    @abstractmethod
    def draw(self):
        pass

    def get_position(self):
        return self._x, self._y

# ----------------------
# COMMIT 3: Player, Enemy, Bullet classes
# ----------------------
class Player(GameObject):
    def __init__(self):
        super().__init__(WIDTH//2, HEIGHT-80)
        self._size = 50
        self._speed = 5
        self._lives = 3
        self.bullets_fired = 0
        self.hits = 0
        self.lives_lost = 0

    def get_lives(self):
        return self._lives

    def reduce_life(self):
        self._lives -= 1
        self.lives_lost += 1

    def move(self):
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] and self._x > 0:
            self._x -= self._speed
        if keys[pygame.K_RIGHT] and self._x < WIDTH - self._size:
            self._x += self._speed
        # COMMIT 10: enforce boundary limits
        self._x = max(0, min(self._x, WIDTH - self._size))

    def draw(self):
        pygame.draw.rect(screen, WHITE, (self._x, self._y, self._size, self._size))

    def get_rect(self):
        return (self._x, self._y, self._size, self._size)


class Enemy(GameObject):
    def __init__(self):
        x_pos = random.randint(0, WIDTH-40)
        super().__init__(x_pos, 0)
        self._size = 40
        self._speed = 3

    def move(self):
        self._y += self._speed

    def draw(self):
        pygame.draw.circle(screen, RED, (self._x+self._size//2, self._y+self._size//2), self._size//2)

    def off_screen(self):
        return self._y > HEIGHT

    def get_rect(self):
        return (self._x, self._y, self._size, self._size)


class Bullet(GameObject):
    def __init__(self, x, y):
        # place bullet roughly at center-top of the player
        super().__init__(x, y)
        self._width = 5
        self._height = 15
        self._speed = 7

    def move(self):
        self._y -= self._speed

    def draw(self):
        pygame.draw.rect(screen, WHITE, (self._x, self._y, self._width, self._height))

    def off_screen(self):
        return self._y < -10

    def get_rect(self):
        return (self._x, self._y, self._width, self._height)

# ----------------------
# COMMIT 4: Collision, game variables, spawn enemy, CSV start index
# ----------------------
def check_collision(rect1, rect2):
    x1, y1, w1, h1 = rect1
    x2, y2, w2, h2 = rect2
    return x1 < x2+w2 and x1+w1 > x2 and y1 < y2+h2 and y1+h1 > y2

# game objects and state
player = Player()
enemies = []
bullets = []
score = 0
game_over = False
start_time = time.time()

# Enemy stats
enemies_spawned = 0
enemies_destroyed = 0
enemies_reached_bottom = 0

# Memory for dataset histories
score_history = []
player_lives_history = []
bullets_fired_history = []
hits_history = []
enemies_spawned_history = []
enemies_destroyed_history = []
enemies_reached_bottom_history = []

def spawn_enemy():
    global enemies_spawned
    enemies.append(Enemy())
    enemies_spawned += 1

# determine CSV starting index (time_start)
if os.path.exists(csv_path):
    with open(csv_path, 'r', newline='') as f:
        reader = csv.reader(f)
        # attempt to skip header safely
        try:
            next(reader)
        except StopIteration:
            pass
        time_start = sum(1 for _ in reader)
else:
    time_start = 0

# ----------------------
# Audio playlist (COMMIT 12 audio system)
# ----------------------
playlist = [
    "bgm\\genesis.mp3",
    "bgm\\ego.mp3",
    "bgm\\ls_mob.mp3",
    "bgm\\spacy_funk.mp3"
]
# ensure tracks exist (if not, ignore missing entries)
playlist = [p for p in playlist if os.path.exists(p)]
current_track_index = 0

def play_next_track():
    global current_track_index
    if not playlist:
        return
    try:
        pygame.mixer.music.load(playlist[current_track_index])
        pygame.mixer.music.play()
    except Exception as e:
        # fail silently if a file cannot be loaded
        print(f"Audio error loading {playlist[current_track_index]}: {e}")
    current_track_index = (current_track_index + 1) % len(playlist)

# start the first track if playlist available
if playlist:
    play_next_track()

# ----------------------
# COMMIT 11: Pause & restart variables
# ----------------------
paused = False

def reset_game():
    global player, enemies, bullets, score, game_over, start_time
    global enemies_spawned, enemies_destroyed, enemies_reached_bottom
    global score_history, player_lives_history, bullets_fired_history, hits_history
    global enemies_spawned_history, enemies_destroyed_history, enemies_reached_bottom_history

    player = Player()
    enemies = []
    bullets = []
    score = 0
    game_over = False
    start_time = time.time()

    enemies_spawned = 0
    enemies_destroyed = 0
    enemies_reached_bottom = 0

    score_history = []
    player_lives_history = []
    bullets_fired_history = []
    hits_history = []
    enemies_spawned_history = []
    enemies_destroyed_history = []
    enemies_reached_bottom_history = []

# explosion effect variables
explosions = []  # list of tuples: (x, y, radius, ttl_seconds, created_time)

def add_explosion(x, y, radius=18, ttl=0.25):
    explosions.append((x, y, radius, ttl, time.time()))

# ----------------------
# MAIN GAME LOOP
# ----------------------
while True:
    # Event handling
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            # Save dataset CSV at exit (append)
            try:
                with open(csv_path, "a", newline="") as file:
                    writer = csv.writer(file)
                    # write header if file empty
                    if time_start == 0:
                        writer.writerow(["Time(sec)", "Score", "Player Lives", "Bullets Fired", "Hits",
                                         "Enemies Spawned", "Enemies Destroyed", "Enemies Reached Bottom"])
                    for i in range(len(score_history)):
                        writer.writerow([time_start + i, score_history[i], player_lives_history[i],
                                         bullets_fired_history[i], hits_history[i],
                                         enemies_spawned_history[i], enemies_destroyed_history[i],
                                         enemies_reached_bottom_history[i]])
                print(f"Dataset CSV updated at: {os.path.abspath(csv_path)}")
            except Exception as e:
                print("Error saving CSV:", e)
            pygame.quit()
            sys.exit()

        # audio playlist auto-advance: pygame.mixer.music.get_busy() is used in loop, no special event necessary

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE and not game_over and not paused:
                # fire a bullet from player's center
                bullets.append(Bullet(player._x + player._size//2 - 2, player._y))
                player.bullets_fired += 1
            if event.key == pygame.K_p:
                paused = not paused
            if event.key == pygame.K_r and game_over:
                # restart the game
                reset_game()

    # play next track if current finished
    if playlist and not pygame.mixer.music.get_busy():
        play_next_track()

    # Clear screen
    screen.fill(BLACK)

    # Pause handling
    if paused:
        pause_text = font.render("PAUSED - Press P to resume", True, WHITE)
        screen.blit(pause_text, (WIDTH//2 - pause_text.get_width()//2, HEIGHT//2 - 20))
        # still update FPS and small UI
        fps_text = font.render(f"FPS: {int(clock.get_fps())}", True, WHITE)
        screen.blit(fps_text, (10, 10))
        pygame.display.update()
        clock.tick(30)
        continue

    # Game over screen
    if game_over:
        enemies.clear()
        bullets.clear()
        over_text = font.render("GAME OVER! Press R to restart", True, RED)
        screen.blit(over_text, (WIDTH//2 - over_text.get_width()//2, HEIGHT//2 - 20))
        score_text = font.render(f"Final Score: {score}", True, WHITE)
        screen.blit(score_text, (WIDTH//2 - score_text.get_width()//2, HEIGHT//2 + 20))

        # still append final frame to histories so CSV captures final state
        score_history.append(score)
        player_lives_history.append(player.get_lives())
        bullets_fired_history.append(player.bullets_fired)
        hits_history.append(player.hits)
        enemies_spawned_history.append(enemies_spawned)
        enemies_destroyed_history.append(enemies_destroyed)
        enemies_reached_bottom_history.append(enemies_reached_bottom)

        pygame.display.update()
        clock.tick(30)
        continue

    # Regular game updates
    player.move()
    player.draw()

    # Randomly spawn enemy occasionally
    if random.randint(1, 30) == 1:
        spawn_enemy()

    # Update enemies
    for enemy in enemies[:]:
        enemy.move()
        enemy.draw()

        if check_collision(player.get_rect(), enemy.get_rect()):
            # collision with player
            if enemy in enemies:
                enemies.remove(enemy)
            player.reduce_life()
            if player.get_lives() == 0:
                game_over = True

        elif enemy.off_screen():
            if enemy in enemies:
                enemies.remove(enemy)
            enemies_reached_bottom += 1

    # Update bullets
    for bullet in bullets[:]:
        bullet.move()
        bullet.draw()
        for enemy in enemies[:]:
            if check_collision(bullet.get_rect(), enemy.get_rect()):
                # explosion visual at enemy center
                ex = enemy._x + enemy._size//2
                ey = enemy._y + enemy._size//2
                add_explosion(ex, ey, radius=20, ttl=0.3)

                if enemy in enemies:
                    enemies.remove(enemy)
                    enemies_destroyed += 1
                if bullet in bullets:
                    bullets.remove(bullet)
                player.hits += 1
                score += 1
                # small sound effect could be played here if present
        if bullet.off_screen() and bullet in bullets:
            bullets.remove(bullet)

    # Draw and update explosions (simple fade by time)
    now = time.time()
    new_explosions = []
    for (x, y, radius, ttl, created) in explosions:
        age = now - created
        if age < ttl:
            # draw a shrinking circle proportional to remaining life
            frac = 1 - (age / ttl)
            draw_r = max(1, int(radius * frac))
            # orange-ish explosion
            pygame.draw.circle(screen, (255, 150, 0), (int(x), int(y)), draw_r)
            new_explosions.append((x, y, radius, ttl, created))
    explosions = new_explosions

    # Save current metrics into histories (per-frame sampling)
    score_history.append(score)
    player_lives_history.append(player.get_lives())
    bullets_fired_history.append(player.bullets_fired)
    hits_history.append(player.hits)
    enemies_spawned_history.append(enemies_spawned)
    enemies_destroyed_history.append(enemies_destroyed)
    enemies_reached_bottom_history.append(enemies_reached_bottom)

    # UI: score & lives & FPS
    score_text = font.render(f"Score: {score}", True, WHITE)
    lives_text = font.render(f"Lives: {player.get_lives()}", True, WHITE)
    screen.blit(score_text, (10, 10))
    screen.blit(lives_text, (10, 40))

    # COMMIT 11: FPS counter (display)
    fps_text = font.render(f"FPS: {int(clock.get_fps())}", True, WHITE)
    screen.blit(fps_text, (10, 70))

    pygame.display.update()
    clock.tick(60)
