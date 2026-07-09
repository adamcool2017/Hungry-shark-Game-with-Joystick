import random


class Whale:
    def __init__(self, x, y, speed, timer):
        self.x = x
        self.y = y
        self.speed = speed
        self.timer = timer


whales = []
whale_spawn_timer = 0
last_shark_x = 0

SPAWN_DELAY = 900
CULL_DISTANCE = 2600
SPAWN_DISTANCE = 1400
Y_MARGIN = 200


def spawn_whale(shark_x, world_height):
    global whale_spawn_timer, last_shark_x

    last_shark_x = shark_x
    whale_spawn_timer += 1
    if whale_spawn_timer < SPAWN_DELAY:
        return

    whale_spawn_timer = 0

    direction = random.choice([-1, 1])
    x = shark_x + direction * SPAWN_DISTANCE
    y = random.randint(50, max(50, world_height - Y_MARGIN))
    speed = -direction * random.uniform(1.5, 2.5)
    timer = random.randint(300, 600)

    whales.append(Whale(x, y, speed, timer))


def update_whales():
    global whales

    for w in whales:
        w.x += w.speed
        w.timer -= 1

        if w.timer <= 0:
            w.speed = random.uniform(1.5, 2.5) * random.choice([-1, 1])
            w.timer = random.randint(300, 600)

    whales = [w for w in whales if abs(w.x - last_shark_x) < CULL_DISTANCE]


def reset_whales():
    global whales, whale_spawn_timer
    whales = []
    whale_spawn_timer = 0