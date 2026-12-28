"""The pygame side. python pygame_side.py SCENE COUNT [gpu]

Without gpu, it draws like most pygame games: with blits on a Surface. With
gpu, it uses the new Renderer of pygame-ce, which is still an experiment.
"""
import math
import os
import sys

os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
import numpy as np
import pygame
import pymunk

from common import (ASSETS, DT, H, LIFE, RADIUS, SCENES, W, ball_places,
                    measure, places)

updates, draws = [], []


class Thing:
    __slots__ = 'x', 'y', 'vx', 'vy'

    def __init__(self, x, y, vx, vy):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy


def load(name, size=None):
    picture = pygame.image.load(ASSETS / f'{name}.png')
    if size:
        picture = pygame.transform.smoothscale(picture, (size, size))
    return picture


def open_window():
    global screen, renderer, Texture
    pygame.init()
    if GPU:
        from pygame._sdl2.video import Renderer, Texture
        window = pygame.Window('pygame', (W // 2, H // 2),
                               allow_high_dpi=True)
        renderer = Renderer(window, vsync=False)
        renderer.logical_size = W, H
        renderer.draw_color = 0, 0, 0, 255
    else:
        screen = pygame.display.set_mode((W, H))


def ready(picture):
    """Bring a picture into the form that is drawn the fastest."""
    if GPU:
        return Texture.from_surface(renderer, picture)
    picture = picture.convert_alpha()
    picture.set_alpha(255, pygame.RLEACCEL)  # Up to 8 times faster
    return picture


# The scenes

def make_sprites():
    global things
    picture = ready(load('rock'))
    things = [Thing(*place) for place in places(COUNT)]

    def move():
        for thing in things:
            thing.x += thing.vx * DT
            thing.y += thing.vy * DT

    def draw():
        if GPU:
            for thing in things:
                picture.draw(None, (thing.x - 16, thing.y - 16, 32, 32))
        else:
            screen.fblits([(picture, (thing.x - 16, thing.y - 16))
                           for thing in things])
    updates.append(move)
    draws.append(draw)


def make_bullets():
    """In every frame, all bullets are new and the old ones are removed."""
    starts = places(COUNT)

    def new_bullets():
        things[:] = [Thing(*place) for place in starts]
    updates.append(new_bullets)
    make_sprites()


def make_reuse():
    """Like bullets, but the old ones are fired again from the start."""
    starts = places(COUNT)

    def fire_again():
        for thing, (x, y, vx, vy) in zip(things, starts):
            thing.x, thing.y = x, y
            thing.vx, thing.vy = vx, vy
    updates.append(fire_again)
    make_sprites()


def make_physics():
    space = pymunk.Space()
    # The same settings as KivEnt
    space.iterations = 2
    space.collision_slop = .25
    space.sleep_time_threshold = 5.
    corners = [(0, 0), (W, 0), (W, H), (0, H), (0, 0)]
    for a, b in zip(corners, corners[1:]):
        wall = pymunk.Segment(space.static_body, a, b, 5)
        wall.elasticity = 1
        space.add(wall)
    bodies = []
    for x, y, vx, vy in ball_places(COUNT):
        body = pymunk.Body(1, pymunk.moment_for_circle(1, 0, RADIUS))
        body.position, body.velocity = (x, y), (vx, vy)
        body.angular_velocity = 1
        shape = pymunk.Circle(body, RADIUS)
        shape.elasticity, shape.friction = 1, .5
        space.add(body, shape)
        bodies.append(body)
    updates.append(lambda: space.step(DT))

    size = RADIUS * 2
    balls = [load(f'ball{color}', size) for color in range(4)]
    if GPU:
        colors = [ready(ball) for ball in balls]
        looks = [(body, colors[number % 4])
                 for number, body in enumerate(bodies)]

        def draw():
            for body, picture in looks:
                x, y = body.position
                picture.draw(None, (x - RADIUS, y - RADIUS, size, size),
                             math.degrees(body.angle))
    else:
        # Turning a picture is slow, so do it before the game starts.
        colors = []
        for ball in balls:
            turned = []
            for number in range(72):
                picture = pygame.transform.rotate(ball, number * 5)
                turned.append((ready(picture), picture.get_width() / 2))
            colors.append(turned)
        looks = [(body, colors[number % 4])
                 for number, body in enumerate(bodies)]

        def draw():
            blits = []
            for body, turned in looks:
                x, y = body.position
                picture, half = turned[int(body.angle * 36 / math.pi) % 72]
                blits.append((picture, (x - half, y - half)))
            screen.fblits(blits)
    draws.append(draw)


def make_particles():
    """pygame has no particles, so this is a fast version with numpy."""
    rnd = np.random.default_rng(2)
    age = rnd.uniform(0, LIFE, COUNT)
    place, speed = np.empty((COUNT, 2)), np.empty((COUNT, 2))

    def born(which):
        count = int(which.sum())
        if count:
            place[which] = rnd.uniform(
                (W / 2 - 300, H / 2 - 180), (W / 2 + 300, H / 2 + 180),
                (count, 2))
            angle = rnd.uniform(0, 2 * np.pi, count)
            fast = rnd.uniform(40, 160, count)
            speed[which] = np.stack(
                (np.cos(angle) * fast, np.sin(angle) * fast), 1)

    def move():
        np.add(place, speed * DT, place)
        np.add(age, DT, age)
        dead = age >= LIFE
        age[dead] -= LIFE
        born(dead)
    born(np.ones(COUNT, bool))
    updates.append(move)

    if GPU:
        picture = ready(load('star'))

        def draw():
            part = age / LIFE  # 0 is new, and 1 is old
            size = 16 - 12 * part
            corner = place - size[:, None] / 2
            green = (200 * (1 - part)).astype(int).tolist()
            alpha = (255 * (1 - part)).astype(int).tolist()
            for (x, y), s, g, a in zip(corner.tolist(), size.tolist(),
                                       green, alpha):
                picture.color = 255, g, 0
                picture.alpha = a
                picture.draw(None, (x, y, s, s))
    else:
        # Every size and color is painted before the game starts.
        looks, halves = [], []
        for number in range(32):
            part = number / 32
            size = max(1, round(16 - 12 * part))
            picture = load('star', size).convert_alpha()
            picture.fill((255, int(200 * (1 - part)), 0,
                          int(255 * (1 - part))),
                         special_flags=pygame.BLEND_RGBA_MULT)
            looks.append(ready(picture))
            halves.append(size / 2)
        halves = np.array(halves)

        def draw():
            number = (age / LIFE * 32).astype(int).clip(0, 31)
            corner = place - halves[number][:, None]
            screen.fblits([(looks[n], p) for n, p in
                           zip(number.tolist(), corner.tolist())])
    draws.append(draw)


def make_game():
    # The background never changes, so it becomes one ready picture.
    back = pygame.Surface((W, H), pygame.SRCALPHA)
    back.fill((0, 0, 0, 255))
    tile = load('tile')
    for x, y, _, _ in places(2000):
        back.blit(tile, (x - 14, y - 14))
    if GPU:
        picture = ready(back)
        draws.append(lambda: picture.draw())
    else:
        back = back.convert()
        draws.append(lambda: screen.blit(back, (0, 0)))
    make_physics()
    make_particles()


def update():
    pygame.event.pump()
    for job in updates:
        job()


def draw():
    if GPU:
        renderer.clear()
    else:
        screen.fill((0, 0, 0))
    for job in draws:
        job()


def main(scene, count, gpu=None, record=None):
    global COUNT, GPU
    COUNT, GPU = int(count), gpu == 'gpu'
    assert scene in SCENES
    open_window()
    globals()['make_' + scene]()
    if record:
        record(update, draw)
        return
    measure('pygame GPU' if GPU else 'pygame', scene, COUNT, update, draw,
            renderer.present if GPU else pygame.display.flip)


if __name__ == '__main__':
    main(*sys.argv[1:4])
