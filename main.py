import sys
import os
import json
import math
import random

import pygame

from settings import start
import fish
import main2
import barriers
from utils import fix_image_transparency_smart, fix_dark_background_transparency, draw_tiled_background_x, blur_surface


barriers.create_barriers()

pygame.init()
pygame.mixer.init()
pygame.joystick.init()
print("Controllers:", pygame.joystick.get_count())


speed, SHARK_BASE_W, SHARK_BASE_H, WIDTH, HEIGHT = start()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

pygame.mixer.music.load("music/music.ogg")
pygame.mixer.music.play(-1)


eat_sound = pygame.mixer.Sound("sounds/bite.ogg")
eat_sound.set_volume(0.7)
hurt_sound = pygame.mixer.Sound("sounds/hurt.ogg")
hurt_sound.set_volume(0.7)

bg_raw = pygame.image.load("images/background.png").convert()
bg = pygame.transform.smoothscale(bg_raw, (bg_raw.get_width() * 2, bg_raw.get_height() * 2))
WORLD_HEIGHT = bg.get_height()

SAVE_FILE = "save.json"

JOY_DEADZONE = 0.2
joysticks = {}

for i in range(pygame.joystick.get_count()):
    joy = pygame.joystick.Joystick(i)
    joy.init()
    joysticks[joy.get_instance_id()] = joy


def get_joystick_axes():
    if not joysticks:
        return 0.0, 0.0
    joy = next(iter(joysticks.values()))
    x = joy.get_axis(0)
    y = joy.get_axis(1)
    if abs(x) < JOY_DEADZONE:
        x = 0.0
    if abs(y) < JOY_DEADZONE:
        y = 0.0
    return x, y


def load_coins():
    if not os.path.exists(SAVE_FILE):
        return 0
    try:
        with open(SAVE_FILE, "r") as file:
            data = json.load(file)
        return data.get("coins", 0)
    except (json.JSONDecodeError, OSError):
        return 0


def save_coins(amount):
    try:
        with open(SAVE_FILE, "w") as file:
            json.dump({"coins": amount}, file)
    except OSError:
        pass


coins = load_coins()
score = 0
gold_rush = False
gold_rush_timer = 0
survival_timer = 0
player_can_eat_jellyfish = False
shop_open = False

goldfish_img = pygame.transform.scale(fix_image_transparency_smart("images/goldfish2.png"), (120, 70))
goldfish_img_flipped = pygame.transform.flip(goldfish_img, True, False)

shark = pygame.transform.scale(fix_image_transparency_smart("images/shark.png"), (SHARK_BASE_W, SHARK_BASE_H))
shark_flipped = pygame.transform.flip(shark, True, False)

jellyfish_img = pygame.transform.scale(fix_image_transparency_smart("images/jellyfishf.png"), (120, 120))
jellyfish_img_flipped = pygame.transform.flip(jellyfish_img, True, False)

tropical_fish_img = pygame.transform.scale(fix_image_transparency_smart("images/tropical_fish.png"), (120, 70))
tropical_fish_img_flipped = pygame.transform.flip(tropical_fish_img, True, False)

fish1_img = pygame.transform.scale(fix_image_transparency_smart("images/fish1.png"), (120, 70))
fish1_img_flipped = pygame.transform.flip(fish1_img, True, False)

whale_image = fix_image_transparency_smart("images/whale.png")
whale_image_flipped = pygame.transform.flip(whale_image, True, False)



FISH_IMAGES = {
    "tropical_fish": (tropical_fish_img, tropical_fish_img_flipped),
    "fish1": (fish1_img, fish1_img_flipped),
    "jellyfishf": (jellyfish_img, jellyfish_img_flipped),
    "goldfish2": (goldfish_img, goldfish_img_flipped),
}
FISH_SIZES = {kind: img.get_size() for kind, (img, _) in FISH_IMAGES.items()}
WHALE_SIZE = whale_image.get_size()

pygame.display.set_caption("Hungry Shark Game Basic 2D")

font = pygame.font.SysFont(None, 50)
big_font = pygame.font.SysFont(None, 90)

retry_button_rect = pygame.Rect(WIDTH // 2 - 150, HEIGHT // 2 + 50, 300, 80)

EAT_RADIUS = 90
BITE_DURATION = 18
HUNGER_PER_FISH = 20
DAMAGE_COOLDOWN = 30
DAMAGE_AMOUNT = 10
FISH_KNOCKBACK = 60
WHALE_DAMAGE = 35
WHALE_KNOCKBACK = 150
SPEED_BOOST_COST = 20
JELLYFISH_IMMUNITY_COST = 100
SURVIVAL_REWARD_INTERVAL = 600
SURVIVAL_REWARD_AMOUNT = 30
GOLD_RUSH_FISH_TARGET = 5
GOLD_RUSH_DURATION = 300


def get_fish_image(f):
    normal_img, flipped_img = FISH_IMAGES[f.kind]
    return flipped_img if f.dx < 0 else normal_img


def reset_game():
    global shark_world_x, shark_world_y, facing_left
    global camera_x, camera_y, t, game_state, death_timer
    global hunger, MAX_HUNGER, HUNGER_DECAY
    global health, MAX_HEALTH, damage_timer
    global eating_target, bite_timer, shake_timer
    global shop_open

    shark_world_x = 0
    shark_world_y = WORLD_HEIGHT // 2
    facing_left = False

    hunger = 100
    MAX_HUNGER = 100
    HUNGER_DECAY = 0.03

    health = 100
    MAX_HEALTH = 100
    damage_timer = 0

    eating_target = None
    bite_timer = 0
    shake_timer = 0

    camera_x = shark_world_x - WIDTH // 2
    camera_y = shark_world_y - HEIGHT // 2
    t = 0
    game_state = "playing"
    death_timer = 0
    shop_open = False

    fish.reset_fish()
    main2.reset_whales()


reset_game()

running = True

while running:
    clock.tick(60)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.JOYDEVICEADDED:
            joy = pygame.joystick.Joystick(event.device_index)
            joy.init()
            joysticks[joy.get_instance_id()] = joy

        if event.type == pygame.JOYDEVICEREMOVED:
            if event.instance_id in joysticks:
                del joysticks[event.instance_id]

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_e and game_state == "playing":
                shop_open = not shop_open
                if shop_open:
                    pygame.mixer.music.load("music/shop_music.ogg")
                else:
                    pygame.mixer.music.load("music/music.ogg")
                pygame.mixer.music.play(-1)

            if shop_open:
                if event.key == pygame.K_1 and coins >= SPEED_BOOST_COST:
                    coins -= SPEED_BOOST_COST
                    speed += 1
                if event.key == pygame.K_2 and coins >= JELLYFISH_IMMUNITY_COST and not player_can_eat_jellyfish:
                    coins -= JELLYFISH_IMMUNITY_COST
                    player_can_eat_jellyfish = True

        if event.type == pygame.JOYBUTTONDOWN:
            if event.button == 9 and game_state == "playing":
                shop_open = not shop_open
                if shop_open:
                    pygame.mixer.music.load("music/shop_music.ogg")
                else:
                    pygame.mixer.music.load("music/music.ogg")
                pygame.mixer.music.play(-1)

            if shop_open:
                if event.button == 0 and coins >= SPEED_BOOST_COST:
                    coins -= SPEED_BOOST_COST
                    speed += 1
                if event.button == 1 and coins >= JELLYFISH_IMMUNITY_COST and not player_can_eat_jellyfish:
                    coins -= JELLYFISH_IMMUNITY_COST
                    player_can_eat_jellyfish = True

            if event.button == 0 and game_state == "dead_screen":
                reset_game()

        if event.type == pygame.MOUSEBUTTONDOWN and game_state == "dead_screen":
            if retry_button_rect.collidepoint(event.pos):
                reset_game()

    keys = pygame.key.get_pressed()

    if shop_open:
        screen.fill((20, 20, 40))

        title = big_font.render("SHOP", True, (255, 255, 255))
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 50))

        coin_text = font.render(f"Coins: {coins}", True, (255, 255, 0))
        screen.blit(coin_text, (100, 150))

        speed_text = font.render(f"1. Speed Boost ({SPEED_BOOST_COST} coins)", True, (255, 255, 255))
        screen.blit(speed_text, (100, 220))

        jelly_label = f"2. Jellyfish Immunity Shark ({JELLYFISH_IMMUNITY_COST} coins)"
        if player_can_eat_jellyfish:
            jelly_label = "2. Jellyfish Immunity Shark (Purchased)"
        jelly_text = font.render(jelly_label, True, (255, 255, 255))
        screen.blit(jelly_text, (100, 300))

        close_text = font.render("Press E or controller Options to close", True, (200, 200, 200))
        screen.blit(close_text, (100, 400))

    elif game_state == "playing":
        t += 1 / 60

        if gold_rush_timer <= 0:
            gold_rush = False
        if gold_rush:
            gold_rush_timer -= 1
            coins += 1

        survival_timer += 1
        if survival_timer >= SURVIVAL_REWARD_INTERVAL:
            coins += SURVIVAL_REWARD_AMOUNT
            save_coins(coins)
            survival_timer = 0

        hunger = max(0, hunger - HUNGER_DECAY)
        damage_timer += 1

        if hunger <= 0 or health <= 0:
            game_state = "dying"
            death_timer = 0

        if eating_target is None:
            move_x = 0.0
            move_y = 0.0

            if keys[pygame.K_LEFT]:
                move_x -= 1.0
            if keys[pygame.K_RIGHT]:
                move_x += 1.0
            if keys[pygame.K_UP]:
                move_y -= 1.0
            if keys[pygame.K_DOWN]:
                move_y += 1.0

            joy_x, joy_y = get_joystick_axes()
            if move_x == 0.0 and joy_x != 0.0:
                move_x = joy_x
            if move_y == 0.0 and joy_y != 0.0:
                move_y = joy_y

            if move_x < 0:
                facing_left = True
            elif move_x > 0:
                facing_left = False

            shark_world_x += move_x * speed
            shark_world_y += move_y * speed

        old_x = shark_world_x
        old_y = shark_world_y

        shark_world_x = max(0, shark_world_x)
        shark_world_y = max(0, shark_world_y)
        shark_world_y = min(WORLD_HEIGHT - SHARK_BASE_H, shark_world_y)

        test_rect = pygame.Rect(shark_world_x, old_y, SHARK_BASE_W, SHARK_BASE_H)
        if any(test_rect.colliderect(b) for b in barriers.barriers):
            shark_world_x = old_x

        test_rect = pygame.Rect(shark_world_x, shark_world_y, SHARK_BASE_W, SHARK_BASE_H)
        if any(test_rect.colliderect(b) for b in barriers.barriers):
            shark_world_y = old_y

        fish.spawn_fish(shark_world_x, WORLD_HEIGHT, gold_rush)
        fish.update_fish(shark_world_x, shark_world_y, WORLD_HEIGHT)

        main2.spawn_whale(shark_world_x, WORLD_HEIGHT)
        main2.update_whales()

        shark_cx = shark_world_x + SHARK_BASE_W // 2
        shark_cy = shark_world_y + SHARK_BASE_H // 2

        if eating_target is None:
            for f in fish.fishes:
                if f.kind not in ("tropical_fish", "goldfish2"):
                    continue

                fw, fh = FISH_SIZES[f.kind]
                fx = f.x + fw // 2
                fy = f.y + fh // 2

                if math.hypot(shark_cx - fx, shark_cy - fy) < EAT_RADIUS:
                    eating_target = f
                    bite_timer = 0
                    shake_timer = 0
                    break
        else:
            bite_timer += 1
            shake_timer += 1

            fw, fh = FISH_SIZES[eating_target.kind]
            pull = 0.35
            eating_target.x += (shark_cx - fw // 2 - eating_target.x) * pull
            eating_target.y += (shark_cy - fh // 2 - eating_target.y) * pull

            if bite_timer >= BITE_DURATION:
                if eating_target in fish.fishes:
                    fish.fishes.remove(eating_target)
                eat_sound.play()

                hunger = min(MAX_HUNGER, hunger + HUNGER_PER_FISH)
                health = min(MAX_HEALTH, health + 10)
                coins += 80 if eating_target.kind == "goldfish2" else 5
                score += 1

                if score >= GOLD_RUSH_FISH_TARGET:
                    gold_rush = True
                    gold_rush_timer = GOLD_RUSH_DURATION
                    score = 0

                save_coins(coins)
                eating_target = None
                bite_timer = 0

        shark_rect = pygame.Rect(shark_world_x, shark_world_y, SHARK_BASE_W, SHARK_BASE_H)

        for f in fish.fishes:
            if f.kind not in ("fish1", "jellyfishf"):
                continue

            fw, fh = FISH_SIZES[f.kind]
            fish_rect = pygame.Rect(f.x, f.y, fw, fh)

            if shark_rect.colliderect(fish_rect):
                if f.kind == "fish1" and damage_timer > DAMAGE_COOLDOWN:
                    health -= DAMAGE_AMOUNT
                    hurt_sound.play()
                    damage_timer = 0

                if f.kind == "jellyfishf" and not player_can_eat_jellyfish and damage_timer > DAMAGE_COOLDOWN:
                    health -= DAMAGE_AMOUNT
                    hurt_sound.play()
                    damage_timer = 0

                shark_world_x += FISH_KNOCKBACK if f.x < shark_world_x else -FISH_KNOCKBACK

                if health <= 0:
                    health = 0
                    game_state = "dying"
                    death_timer = 0

        whale_w, whale_h = WHALE_SIZE
        for w in main2.whales:
            whale_rect = pygame.Rect(w.x, w.y, whale_w, whale_h)

            if shark_rect.colliderect(whale_rect):
                if damage_timer > DAMAGE_COOLDOWN:
                    health -= WHALE_DAMAGE
                    hurt_sound.play()
                    damage_timer = 0

                shark_world_x += WHALE_KNOCKBACK if w.x < shark_world_x else -WHALE_KNOCKBACK

                if health <= 0:
                    health = 0
                    game_state = "dying"
                    death_timer = 0

        camera_x = shark_world_x - WIDTH // 2
        camera_y = shark_world_y - HEIGHT // 2
        camera_y = max(0, camera_y)
        camera_y = min(bg.get_height() - HEIGHT, camera_y)

        draw_tiled_background_x(screen, bg, camera_x, camera_y, WIDTH)

        if gold_rush:
            text = big_font.render("GOLD RUSH!", True, (255, 215, 0))
            screen.blit(text, (WIDTH // 2 - text.get_width() // 2, 50))

        for f in fish.fishes:
            img = get_fish_image(f)

            if f is eating_target:
                scale = 1.0 - (bite_timer / BITE_DURATION) * 0.6
                fw, fh = FISH_SIZES[f.kind]
                shrunk = pygame.transform.scale(img, (max(1, int(fw * scale)), max(1, int(fh * scale))))
                screen.blit(shrunk, (f.x - camera_x, f.y - camera_y))
            else:
                screen.blit(img, (f.x - camera_x, f.y - camera_y))

        for w in main2.whales:
            img = whale_image_flipped if w.speed < 0 else whale_image
            screen.blit(img, (w.x - camera_x, w.y - camera_y))

        shark_shake_x = 0
        shark_shake_y = 0
        if eating_target is not None:
            shark_shake_x = math.sin(shake_timer * 2.2) * 4
            shark_shake_y = math.cos(shake_timer * 3.1) * 2

        shark_img = shark_flipped if facing_left else shark
        screen.blit(shark_img, (shark_world_x - camera_x + shark_shake_x, shark_world_y - camera_y + shark_shake_y))

        bar_width = 300
        bar_height = 30
        bar_x = 20

        health_bar_y = 70
        pygame.draw.rect(screen, (60, 0, 0), (bar_x, health_bar_y, bar_width, bar_height))
        health_fill = int(bar_width * (health / MAX_HEALTH))
        pygame.draw.rect(screen, (255, 50, 50), (bar_x, health_bar_y, health_fill, bar_height))
        pygame.draw.rect(screen, (255, 255, 255), (bar_x, health_bar_y, bar_width, bar_height), 3)
        health_text = font.render(f"Health: {int(health)}", True, (255, 255, 255))
        screen.blit(health_text, (20, 20))

        hunger_bar_y = 160
        pygame.draw.rect(screen, (60, 40, 0), (bar_x, hunger_bar_y, bar_width, bar_height))
        hunger_fill = int(bar_width * (hunger / MAX_HUNGER))
        pygame.draw.rect(screen, (255, 180, 40), (bar_x, hunger_bar_y, hunger_fill, bar_height))
        pygame.draw.rect(screen, (255, 255, 255), (bar_x, hunger_bar_y, bar_width, bar_height), 3)
        hunger_text = font.render(f"Hunger: {int(hunger)}", True, (255, 255, 255))
        screen.blit(hunger_text, (20, 110))

        coin_text = font.render(f"Coins: {coins}", True, (255, 255, 0))
        screen.blit(coin_text, (20, 200))

    elif game_state == "dying":
        death_timer += 1

        camera_x = shark_world_x - WIDTH // 2
        camera_y = shark_world_y - HEIGHT // 2
        camera_y = max(0, camera_y)
        camera_y = min(bg.get_height() - HEIGHT, camera_y)

        draw_tiled_background_x(screen, bg, camera_x, camera_y, WIDTH)

        for f in fish.fishes:
            img = get_fish_image(f)
            screen.blit(img, (f.x - camera_x, f.y - camera_y))

        for w in main2.whales:
            img = whale_image_flipped if w.speed < 0 else whale_image
            screen.blit(img, (w.x - camera_x, w.y - camera_y))

        shark_img = shark_flipped if facing_left else shark
        sink_offset = death_timer * 1.5
        screen.blit(shark_img, (shark_world_x - camera_x, shark_world_y - camera_y + sink_offset))

        blur_amount = min(1 + death_timer // 5, 30)
        snapshot = screen.copy()
        blurred = blur_surface(snapshot, blur_amount)
        screen.blit(blurred, (0, 0))

        if death_timer > 90:
            game_state = "dead_screen"

    elif game_state == "dead_screen":
        screen.fill((0, 0, 0))

        game_over_text = big_font.render("GAME OVER", True, (255, 50, 50))
        screen.blit(game_over_text, (WIDTH // 2 - game_over_text.get_width() // 2, HEIGHT // 2 - 150))

        mouse_pos = pygame.mouse.get_pos()
        button_color = (200, 200, 200) if retry_button_rect.collidepoint(mouse_pos) else (150, 150, 150)

        pygame.draw.rect(screen, button_color, retry_button_rect)
        pygame.draw.rect(screen, (255, 255, 255), retry_button_rect, 3)

        retry_text = font.render("RETRY", True, (0, 0, 0))
        screen.blit(retry_text, (retry_button_rect.centerx - retry_text.get_width() // 2, retry_button_rect.centery - retry_text.get_height() // 2))

    pygame.display.flip()

pygame.quit()
sys.exit()