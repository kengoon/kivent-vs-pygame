"""What both sides share: the same window, the same numbers, the same clock."""
import json
import random
import time
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / 'assets'
W, H = 1280, 720
DT = 1 / 60
RADIUS = 2  # of a ball
LIFE = 2.0  # Seconds that a particle lives
SCENES = ('sprites', 'physics', 'particles', 'bullets', 'game', 'reuse')


def places(count):
    """Where things start, and how fast they fly: x, y, speed x, speed y."""
    rnd = random.Random(1)  # The same numbers every time
    return [(rnd.uniform(20, W - 20), rnd.uniform(20, H - 20),
             rnd.uniform(-30, 30), rnd.uniform(-30, 30))
            for _ in range(count)]


def ball_places(count):
    """The same for balls, but they don't touch each other at the start."""
    step = RADIUS * 2 + .5
    columns, rows = int((W - 40) / step), int((H - 40) / step)
    if count > columns * rows:
        raise SystemExit(f'Only {columns * rows} balls fit in the window')
    spots = [(20 + column * step, 20 + row * step)
             for row in range(rows) for column in range(columns)]
    rnd = random.Random(1)
    rnd.shuffle(spots)
    return [(x, y, rnd.uniform(-100, 100), rnd.uniform(-100, 100))
            for x, y in spots[:count]]


def measure(engine, scene, count, update, draw, show, finish=lambda: None):
    """Time whole frames: move everything, draw it, and show it."""
    def frame():
        update()
        draw()
        show()
    for _ in range(20):  # Warm up
        frame()
    start = time.perf_counter()
    frames = 0
    while frames < 200 and (frames < 20 or time.perf_counter() - start < 2):
        frame()
        frames += 1
    finish()  # Wait until the graphics card is done, too
    ms = (time.perf_counter() - start) / frames * 1000
    print('RESULT ' + json.dumps({
        'engine': engine, 'scene': scene, 'count': count,
        'ms': round(ms, 3)}), flush=True)
