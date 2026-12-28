"""Record the side by side videos: python record.py SCENE COUNT

Reading a picture back from the screen takes time, so we don't record live. We
first measure how long a frame takes, and then play the frames at exactly that
speed. What you see is how fast each side really is.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
SIZE = 480, 270  # Of each side
RATE = 15  # Pictures in a second of the GIF
SECONDS = 4
NAMES = {'sprites': 'sprites', 'physics': 'balls', 'particles': 'particles',
         'bullets': 'new bullets per frame', 'game': 'balls and particles'}


def play(engine, scene, count, ms, out):
    """Runs in its own process, and saves the pictures of one side."""
    pictures = []

    def frames(update, draw, grab):
        done = 0
        # No screen shows more than 60 FPS here.
        real = max(ms, 1000 / 60)
        for number in range(RATE * SECONDS):
            while done <= number / RATE * 1000 / real:
                update()
                done += 1
            draw()
            picture = grab()
            if scene == 'physics':  # Small balls, so look from nearby
                picture = picture.crop((480, 270, 800, 450))
            picture = picture.resize(SIZE, Image.LANCZOS)
            pictures.append(np.asarray(picture.convert('RGB')))
        np.save(out, np.array(pictures))

    if engine == 'KivEnt':
        import kivent_side
        from common import H, W

        def record(game, update, draw):
            from kivy.graphics.opengl import (GL_RGBA, GL_UNSIGNED_BYTE,
                                              glReadPixels)

            def grab():
                data = glReadPixels(0, 0, W, H, GL_RGBA, GL_UNSIGNED_BYTE)
                return Image.frombytes('RGBA', (W, H), bytes(data)).transpose(
                    Image.FLIP_TOP_BOTTOM)
            frames(update, draw, grab)
        kivent_side.main(scene, count, record)
    else:
        import pygame

        import pygame_side
        from common import H, W

        def record(update, draw):
            def grab():
                surface = (pygame_side.renderer.to_surface()
                           if pygame_side.GPU else pygame_side.screen)
                return Image.frombytes(
                    'RGB', (W, H), pygame.image.tobytes(surface, 'RGB'))
            frames(update, draw, grab)
        pygame_side.main(scene, count,
                         'gpu' if engine == 'pygame GPU' else None, record)


def main(scene, count):
    from chart import BACK, COLORS, SOFT, TEXT, S, font
    from run import ENGINES, measure
    ms = {engine: measure(engine, scene, count) for engine in ENGINES}
    # KivEnt against the faster way of pygame
    rival = min(('pygame', 'pygame GPU'), key=ms.get)
    sides = {}
    with tempfile.TemporaryDirectory() as folder:
        for engine in ('KivEnt', rival):
            out = Path(folder) / 'side.npy'
            subprocess.run([sys.executable, __file__, '--play', engine, scene,
                            str(count), str(ms[engine]), out],
                           check=True, stderr=subprocess.DEVNULL)
            sides[engine] = np.load(out)
    bar = 44
    images = []
    for number in range(RATE * SECONDS):
        image = Image.new('RGB', (SIZE[0] * 2 + 6, SIZE[1] + bar), BACK)
        for side, (engine, pictures) in enumerate(sides.items()):
            x = side * (SIZE[0] + 6)
            image.paste(Image.fromarray(pictures[number]), (x, bar))
            head = Image.new('RGB', (SIZE[0] * S, bar * S), BACK)
            draw = ImageDraw.Draw(head)
            draw.rounded_rectangle([12 * S, 15 * S, 26 * S, 29 * S], 3 * S,
                                   COLORS[engine])
            draw.text((34 * S, 22 * S), engine, TEXT, font(18, True), 'lm')
            fps = min(60, round(1000 / ms[engine]))
            draw.text((468 * S, 22 * S), f'{fps} FPS', TEXT, font(18, True),
                      'rm')
            draw.text((250 * S, 22 * S), f'{int(count):,} {NAMES[scene]}',
                      SOFT,
                      font(13), 'mm')
            image.paste(head.resize((SIZE[0], bar), Image.LANCZOS), (x, 0))
        images.append(image)
    media = HERE / 'media'
    # A palette from the middle of the video, for all frames. The color of an
    # engine is only on a few dots, so make sure that it's not forgotten.
    look = images[len(images) // 2].copy()
    for number, engine in enumerate(sides):
        look.paste(COLORS[engine], (number * 100, 60, number * 100 + 80, 140))
    palette = look.quantize(64)
    small = [image.quantize(palette=palette, dither=0) for image in images]
    small[0].save(media / f'{scene}.gif', save_all=True,
                  append_images=small[1:], duration=round(1000 / RATE),
                  loop=0, optimize=True)
    images[-1].save(media / f'{scene}.png')
    print(json.dumps({'scene': scene, 'count': int(count), 'ms': ms}))


if __name__ == '__main__':
    if sys.argv[1] == '--play':
        play(*sys.argv[2:5], float(sys.argv[5]), sys.argv[6])
    else:
        main(*sys.argv[1:3])
