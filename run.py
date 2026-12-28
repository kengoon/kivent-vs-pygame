"""How many things can each engine show at 60 FPS?

python run.py                     all rounds, about 15 minutes
python run.py bullets sprites     only these rounds

It starts every scene again and again with more or fewer things, until a frame
takes 1/60 of a second. The results are in results/results.json.
"""
import json
import platform
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

from common import SCENES

HERE = Path(__file__).resolve().parent
FILE = HERE / 'results' / 'results.json'
FRAME = 1000 / 60  # Milliseconds
ENGINES = {
    'KivEnt': ['kivent_side.py'],
    'pygame': ['pygame_side.py'],
    'pygame GPU': ['pygame_side.py', 'gpu']}
START = {'sprites': 16000, 'physics': 4000, 'particles': 8000,
         'bullets': 1000, 'game': 4000, 'reuse': 16000}
MOST = {'physics': 41000, 'game': 41000}  # More balls don't fit


def measure(engine, scene, count, tries=2):
    """Milliseconds for one frame."""
    script, *options = ENGINES[engine]
    best = None
    for _ in range(tries):
        run = subprocess.run(
            [sys.executable, HERE / script, scene, str(count), *options],
            capture_output=True, text=True, cwd=HERE)
        lines = [line for line in run.stdout.splitlines()
                 if line.startswith('RESULT ')]
        if not lines:
            raise SystemExit(f'{engine} {scene} {count} failed:\n'
                             + run.stderr[-3000:])
        ms = json.loads(lines[-1][7:])['ms']
        best = min(ms, best or ms)
        # Something else on the computer may have disturbed it, so a slow
        # result gets a second chance.
        if best <= FRAME:
            break
    print(f'  {engine:10} {scene:9} {count:7} things  {best:6.2f} ms',
          flush=True)
    return best


def find_limit(engine, scene):
    """The most things with 60 FPS, and everything we measured on the way."""
    count, most = START[scene], MOST.get(scene, 400000)
    seen = {}
    good = bad = None
    while good is None or bad is None:
        seen[count] = measure(engine, scene, count)
        if seen[count] <= FRAME:
            good = count
            if count == most:
                return good, seen
            count = min(count * 2, most)
        else:
            bad = count
            count //= 2
    while bad / good > 1.04:
        count = round((good * bad) ** .5)
        seen[count] = measure(engine, scene, count)
        if seen[count] <= FRAME:
            good = count
        else:
            bad = count
    return good, seen


def main(scenes):
    results = json.loads(FILE.read_text()) if FILE.exists() else {}
    results['computer'] = f'{platform.system()} {platform.machine()}'
    results['python'] = platform.python_version()
    results['versions'] = {
        name: version(name) for name in
        ('kivy', 'kivent-core', 'cymunk', 'pygame-ce', 'pymunk')}
    rounds = results.setdefault('rounds', {})
    for scene in scenes or SCENES:
        rounds[scene] = {}
        for engine in ENGINES:
            limit, seen = find_limit(engine, scene)
            rounds[scene][engine] = {
                'limit': limit,
                'measured': {str(n): seen[n] for n in sorted(seen)}}
            FILE.write_text(json.dumps(results, indent=1) + '\n')
        print(scene, {engine: found['limit']
                      for engine, found in rounds[scene].items()}, flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
