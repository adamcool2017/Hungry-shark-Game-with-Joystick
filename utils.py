import pygame
from PIL import Image


def color_close(c1, c2, tolerance):
    return (
        abs(c1[0] - c2[0]) <= tolerance and
        abs(c1[1] - c2[1]) <= tolerance and
        abs(c1[2] - c2[2]) <= tolerance
    )


def fix_background_transparency(path, tolerance=40):
    img = Image.open(path).convert("RGBA")
    pixels = img.load()

    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = pixels[x, y]

            if r > 255 - tolerance and g > 255 - tolerance and b > 255 - tolerance:
                pixels[x, y] = (0, 0, 0, 0)
            elif r < tolerance and g < tolerance and b < tolerance:
                pixels[x, y] = (0, 0, 0, 0)

    return pygame.image.fromstring(img.tobytes(), img.size, img.mode)


def fix_dark_background_transparency(path, tolerance=40):
    img = Image.open(path).convert("RGBA")
    pixels = img.load()

    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = pixels[x, y]

            if r < tolerance and g < tolerance and b < tolerance:
                pixels[x, y] = (0, 0, 0, 0)

    return pygame.image.fromstring(img.tobytes(), img.size, img.mode)


def fix_image_transparency_smart(path, tolerance=30):
    img = pygame.image.load(path).convert_alpha()
    w, h = img.get_size()

    bg_color = img.get_at((0, 0))[:3]

    visited = [[False] * h for _ in range(w)]
    queue = []

    for x in range(w):
        queue.append((x, 0))
        queue.append((x, h - 1))
    for y in range(h):
        queue.append((0, y))
        queue.append((w - 1, y))

    while queue:
        x, y = queue.pop()

        if x < 0 or x >= w or y < 0 or y >= h:
            continue
        if visited[x][y]:
            continue

        r, g, b, a = img.get_at((x, y))

        if not color_close((r, g, b), bg_color, tolerance):
            continue

        visited[x][y] = True
        img.set_at((x, y), (r, g, b, 0))

        queue.append((x + 1, y))
        queue.append((x - 1, y))
        queue.append((x, y + 1))
        queue.append((x, y - 1))

    return img


def draw_tiled_background_x(screen, bg, camera_x, camera_y, WIDTH):
    bg_w, bg_h = bg.get_size()
    start_x = int(-(camera_x % bg_w))

    for x in range(start_x, WIDTH, bg_w):
        screen.blit(bg, (x, -camera_y))


def blur_surface(surface, amount):
    w, h = surface.get_size()
    small = pygame.transform.smoothscale(
        surface,
        (max(1, w // amount), max(1, h // amount))
    )
    return pygame.transform.smoothscale(small, (w, h))