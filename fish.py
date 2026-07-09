import math
import random


class Fish:
    def __init__(self, x, y, dx, dy, kind, timer):
        self.x = x
        self.y = y
        self.dx = dx
        self.dy = dy
        self.kind = kind
        self.timer = timer


fishes = []
fish_spawn_timer = 0

SPAWN_DELAY = 120
CULL_DISTANCE = 2200

TROPICAL_FLEE_RADIUS = 260
TROPICAL_FLEE_SPEED = 4.5

FISH1_CHASE_RADIUS = 280
FISH1_CHASE_SPEED = 4.0


def spawn_fish(shark_x, world_height, gold_rush):
    global fish_spawn_timer

    fish_spawn_timer += 1
    if fish_spawn_timer < SPAWN_DELAY:
        return

    fish_spawn_timer = 0

    x = shark_x + random.randint(-800, 800)
    y = random.randint(50, world_height - 100)
    dx = random.choice([-1, 1]) * random.uniform(3, 6)
    dy = random.uniform(-2, 2)

    if gold_rush and random.randint(1, 4) != 1:
        kind = "goldfish2"
    else:
        kind = random.choices(
            ["tropical_fish", "fish1", "jellyfishf"],
            weights=[10, 5, 3],
        )[0]

    fishes.append(Fish(x, y, dx, dy, kind, random.randint(120, 360)))


def update_fish(shark_x, shark_y, world_height):
    global fishes

    for f in fishes:
        reacting = False

        if f.kind == "tropical_fish":
            dist_x = f.x - shark_x
            dist_y = f.y - shark_y
            dist = math.hypot(dist_x, dist_y)
            if 0 < dist < TROPICAL_FLEE_RADIUS:
                f.dx = (dist_x / dist) * TROPICAL_FLEE_SPEED
                f.dy = (dist_y / dist) * TROPICAL_FLEE_SPEED
                reacting = True

        if f.kind == "fish1":
            dist_x = shark_x - f.x
            dist_y = shark_y - f.y
            dist = math.hypot(dist_x, dist_y)
            if 0 < dist < FISH1_CHASE_RADIUS:
                f.dx = (dist_x / dist) * FISH1_CHASE_SPEED
                f.dy = (dist_y / dist) * FISH1_CHASE_SPEED
                reacting = True

        if f.kind == "jellyfishf":
            f.dx = 0
            f.dy = math.sin(f.timer * 0.05) * 0.8

        f.x += f.dx
        f.y += f.dy

        if not reacting:
            f.timer -= 1

            if f.timer <= 0:
                if f.kind == "tropical_fish":
                    f.dx = random.choice([-1, 1]) * random.uniform(2, 5)
                    f.dy = random.uniform(-2, 2)
                    f.timer = random.randint(120, 360)
                elif f.kind == "fish1":
                    f.dx = random.choice([-1, 1]) * random.uniform(2, 4)
                    f.dy = random.uniform(-1.5, 1.5)
                    f.timer = random.randint(120, 360)
                elif f.kind == "goldfish2":
                    f.dx = random.choice([-1, 1]) * random.uniform(3, 6)
                    f.dy = random.uniform(-2, 2)
                    f.timer = random.randint(120, 360)
                elif f.kind == "jellyfishf":
                    f.dx = 0
                    f.timer = random.randint(60, 180)

        if f.y < 0:
            f.y = 0
            f.dy *= -1
        if f.y > world_height - 70:
            f.y = world_height - 70
            f.dy *= -1

    fishes = [f for f in fishes if abs(f.x - shark_x) < CULL_DISTANCE]


def reset_fish():
    global fishes, fish_spawn_timer
    fishes = []
    fish_spawn_timer = 0