"""Draw results/results.json: media/chart.png and media/chart.gif."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
COLORS = {'KivEnt': '#338ced', 'pygame': '#e76624', 'pygame GPU': '#00a888'}
BACK, TEXT, SOFT, LINE = '#191919', '#efefef', '#9c9c9c', '#383838'
ROUNDS = {
    'sprites': ('Round 1: a crowd', 'moving sprites'),
    'physics': ('Round 2: a ball pit', 'balls that bounce off each other'),
    'particles': ('Round 3: fireworks', 'glowing particles'),
    'bullets': ('Round 4: bullet storm', 'bullets made and removed every frame'),
    'game': ('Final: all together',
             'balls, plus as many particles, on a background of 2,000 tiles')}
S = 2  # Draw everything twice as big, for sharp letters
WIDTH, LEFT, RIGHT, TOP, PANEL = 1000, 150, 110, 104, 132


def font(size, bold=False):
    for path, number in (('/System/Library/Fonts/HelveticaNeue.ttc',
                          1 if bold else 0),
                         ('DejaVuSans-Bold.ttf' if bold
                          else 'DejaVuSans.ttf', 0)):
        try:
            return ImageFont.truetype(path, size * S, index=number)
        except OSError:
            pass
    return ImageFont.load_default(size * S)


BIG, MIDDLE, SMALL = font(26, True), font(17, True), font(14)


def picture(rounds, progress):
    """progress has a number from 0 to 1 for every round."""
    height = TOP + PANEL * len(rounds) + 30
    image = Image.new('RGB', (WIDTH * S, height * S), BACK)
    draw = ImageDraw.Draw(image)

    def write(x, y, text, style=SMALL, color=TEXT, anchor='lm'):
        draw.text((x * S, y * S), text, font=style, fill=color, anchor=anchor)

    write(28, 34, 'How many things fit into one frame at 60 FPS?', BIG)
    write(28, 64, 'Longer is better. Every round has its own scale.',
          color=SOFT)
    x = 28
    for name, color in COLORS.items():
        draw.rounded_rectangle([x * S, 83 * S, (x + 12) * S, 95 * S],
                               3 * S, color)
        write(x + 18, 89, name, color=SOFT)
        x += 110
    for number, (scene, engines) in enumerate(rounds.items()):
        y = TOP + PANEL * number
        title, what = ROUNDS[scene]
        draw.line([28 * S, (y + 6) * S, (WIDTH - 28) * S, (y + 6) * S],
                  LINE, S)
        write(28, y + 26, title, MIDDLE)
        write(28 + draw.textlength(title, MIDDLE) / S + 12, y + 27, what,
              color=SOFT)
        most = max(engine['limit'] for engine in engines.values())
        # All bars grow equally fast, and stop at their limit.
        now = most * progress[number]
        for row, (name, engine) in enumerate(engines.items()):
            top = y + 44 + row * 26
            value = min(now, engine['limit'])
            length = (WIDTH - LEFT - RIGHT) * value / most
            write(LEFT - 12, top + 10, name, anchor='rm')
            if length >= 1:
                draw.rounded_rectangle(
                    [LEFT * S, top * S, (LEFT + length) * S, (top + 20) * S],
                    min(4, length / 2) * S, COLORS[name],
                    corners=(False, True, True, False))
            if progress[number]:
                write(LEFT + length + 8, top + 10, f'{round(value):,}')
    return image


def main():
    rounds = json.loads(
        (HERE / 'results' / 'results.json').read_text())['rounds']
    media = HERE / 'media'
    media.mkdir(exist_ok=True)
    full = [1] * len(rounds)
    picture(rounds, full).save(media / 'chart.png')
    frames, times = [], []
    steps = 22
    for number in range(len(rounds)):
        for step in range(1, steps + 1):
            progress = [1] * number + [step / steps]
            progress += [0] * (len(rounds) - len(progress))
            frames.append(picture(rounds, progress))
            times.append(60 if step < steps else 900)
    times[-1] = 5000
    small = [frame.resize((WIDTH, frame.height // S), Image.LANCZOS)
             for frame in frames]
    # One palette for all frames, so that the colors don't flicker.
    palette = small[-1].quantize(64)
    small = [frame.quantize(palette=palette, dither=0) for frame in small]
    small[0].save(media / 'chart.gif', save_all=True,
                  append_images=small[1:], duration=times, loop=0,
                  optimize=True)


if __name__ == '__main__':
    main()
