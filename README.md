# KivEnt vs pygame 🥊

Two Python game engines get into a ring. One question decides every round:

> **How many things can you show before the game drops below 60 FPS?**

![The results, as an animated chart](media/chart.gif)

📖 **The story behind it:** [Python Is Too Slow for Games? I Put 125,000 Sprites on
Screen at 60 FPS](https://medium.com/@akubuekenechukwu/python-is-too-slow-for-games-i-put-125-000-sprites-on-screen-at-60-fps-923dbe0baec4)

🎮 **Learn KivEnt:** [the KivEnt documentation](https://kengoon.github.io/kivent/)

## The fighters

- **[KivEnt](https://github.com/kivy/kivent)** is a game engine for
  [Kivy](https://kivy.org). You write your game in Python, and the hard work
  runs in fast compiled code.
- **[pygame-ce](https://pyga.me)** is the community edition of pygame, the
  library that taught half of the world to make games in Python. It fights in
  two ways:
  - **pygame** draws with blits on a `Surface`, like almost every pygame game.
  - **pygame GPU** draws with its new `Renderer`, which uses the graphics card.
    It's still an experiment, but it's fast.

## The rounds

| Most things at 60 FPS | KivEnt | pygame | pygame GPU |
|---|--:|--:|--:|
| **Round 1: a crowd**<br>moving sprites | **125,257** 🏆 | 19,443 | 48,294 |
| **Round 2: a ball pit**<br>balls that bounce off each other | **33,007** 🏆 | 13,749 | 13,455 |
| **Round 3: fireworks**<br>glowing particles | **84,816** 🏆 | 45,255 | 33,417 |
| **Round 4: bullet storm**<br>bullets made and removed every frame | 1,719 | 15,322 | **29,986** 🏆 |
| **Final: all together**<br>balls, plus as many particles, on a background of 2,000 tiles | **31,314** 🏆 | 9,935 | 9,514 |

And how long does one frame take, when everyone gets the same number of things?
Here shorter is better. Behind the dashed line, a game has less than 60 FPS:

![How long one frame takes, as an animated chart](media/time.gif)

![30,000 balls in both engines](media/physics.gif)

![Balls, particles and a background in both engines](media/game.gif)

pygame has no physics of its own, so it uses
[pymunk](https://www.pymunk.org). KivEnt uses
[Cymunk](https://github.com/kivy/cymunk). Both are built on the same physics
library, Chipmunk, and get the same settings here.

**About round 4:** KivEnt lost it so clearly that we went and
[fixed it](https://github.com/kivy/kivent/pull/331). With the fix, which is
merged now, KivEnt gets 3,914 bullets instead of 1,719. pygame still wins!

### Bonus round: the comeback

Real games don't throw their bullets away. They hide them, and fire the same ones
again. So here is round 4 once more, but everyone may **reuse** their bullets:

![KivEnt wins with reused bullets](media/comeback.gif)

| Most bullets at 60 FPS | KivEnt | pygame | pygame GPU |
|---|--:|--:|--:|
| New bullets in every frame | 1,719 | 15,322 | **29,986** 🏆 |
| The same bullets, fired again | **69,792** 🏆 | 17,448 | 40,610 |

And this is how long one frame takes with 32,000 reused bullets. Shorter is
better:

![KivEnt needs the shortest time with reused bullets](media/comeback_time.gif)

The KivEnt documentation shows
[how to do it in your game](https://kengoon.github.io/kivent/guides/fast_python/).

## Try it yourself

You need Python 3.11 to 3.14.

```bash
git clone https://github.com/kengoon/kivent-vs-pygame.git
cd kivent-vs-pygame
python -m venv .venv
source .venv/bin/activate      # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Or, if you like [uv](https://docs.astral.sh/uv/):

```bash
uv venv
source .venv/bin/activate      # On Windows: .venv\Scripts\activate
uv pip install --index-strategy unsafe-best-match -r requirements.txt
```

KivEnt comes from its daily test builds, because the new version isn't on PyPI
yet. So you may get a newer KivEnt than we had, and other numbers.

Look at one round. The first number is how many things you want:

```bash
python kivent_side.py physics 5000
python pygame_side.py physics 5000
python pygame_side.py physics 5000 gpu
```

Each one prints how many milliseconds a frame took. **Below 16.67 means 60 FPS
or more.** The rounds are called `sprites`, `physics`, `particles`, `bullets`,
`game` and `reuse`, which is the bonus round.

Run the whole fight, and draw the charts:

```bash
python run.py
python chart.py
```

It opens and closes many small windows. Don't use the computer while it runs,
and plug in your laptop: saving power makes everything slower.

## The files

| File | What it does |
|---|---|
| `kivent_side.py` | All rounds in KivEnt |
| `pygame_side.py` | All rounds in pygame |
| `common.py` | What both share: the window, the places, and the clock |
| `run.py` | Searches for the most things at 60 FPS |
| `chart.py` | Draws the charts and their animations |
| `record.py` | Records the side by side GIFs |
| `results/results.json` | Every measurement we made |

## Is it fair?

We tried hard. Both sides:

- use the same window (1280×720), the same pictures and the same start places
- wait for the whole frame: moving, drawing and showing it
- don't wait for the screen (no vsync)
- get a second try when a result was too slow

And pygame gets every trick we know: `fblits`, `convert_alpha` with
`RLEACCEL`, pictures that are turned before the game starts, and numpy for the
particles.

Still, keep in mind:

- This is **one computer**: an Apple M1 Pro
  with macOS 27, Python 3.14, pygame-ce 2.5.9 and the KivEnt test build of
  27 December 2026. Yours will give other numbers.
- A limit can be off by some percent, because a computer always does something
  else, too.
- In the GIFs, each side is replayed at the speed that we measured, because
  recording makes a game slower. No side is shown faster than 60 FPS.
- In round 4, every bullet is replaced in every frame. No real game is that
  cruel.
- Speed isn't everything. pygame is easier to start with, has far more
  tutorials, and is a joy to use.

## Think you can make your side faster?

**Please do!** That's the whole point. Open a pull request that makes KivEnt or
pygame faster in any round. The rules:

1. Both sides must still show the same thing.
2. No tricks that nobody would use in a real game.
3. Run `python run.py ROUND` before and after, and tell us both numbers.

The more we fight, the faster Python games get. 🐍

## License

The code is under the [MIT license](LICENSE). The pictures `rock`, `star` and
`tile` and the shaders come from [KivEnt](https://github.com/kivy/kivent), under
its [MIT license](assets/KIVENT-LICENSE). The balls are our own.
