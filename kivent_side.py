"""The KivEnt side. python kivent_side.py SCENE COUNT"""
import os
import sys

os.environ['KIVY_NO_ARGS'] = os.environ['KIVY_NO_FILELOG'] = '1'
from kivy.config import Config

for name, value in {'width': 640, 'height': 360, 'vsync': 0, 'maxfps': 0,
                    'multisamples': 0, 'resizable': 0}.items():
    Config.set('graphics', name, value)

import kivent_core  # noqa: F401
import kivent_cymunk  # noqa: F401
import kivent_particles  # noqa: F401
from cymunk import Segment, Vec2d
from kivent_core.managers.resource_managers import texture_manager
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics.opengl import glFinish
from kivy.lang import Builder
from kivy.uix.widget import Widget

from common import (ASSETS, DT, H, LIFE, RADIUS, SCENES, W, ball_places,
                    measure, places)

texture_manager.load_atlas(str(ASSETS / 'pictures.atlas'))

# The systems that KivEnt can use. A scene only gets those that it needs.
SYSTEMS = {
    'position': "PositionSystem2D:",
    'rotate': "RotateSystem2D:",
    'scale': "ScaleSystem2D:",
    'color': "ColorSystem:",
    'cymunk_physics': "CymunkPhysics:",
    'background': f'''Renderer:
            system_id: 'background'
            system_names: ['background', 'position']
            static_rendering: True
            updateable: False
            frame_count: 1
            shader_source: r"{ASSETS / 'sprites.glsl'}"''',
    'renderer': f'''Renderer:
            max_batches: 400
            shader_source: r"{ASSETS / 'sprites.glsl'}"''',
    'rotate_renderer': f'''RotateRenderer:
            max_batches: 100
            shader_source: r"{ASSETS / 'turning.glsl'}"''',
    'particles': '''ParticleSystem:
            id: particles
            particle_zone: 'particles\'''',
    'emitters': '''EmitterSystem:
            id: emitters
            particle_system: particles.__self__''',
    'particle_renderer': f'''ParticleRenderer:
            max_batches: 400
            shader_source: r"{ASSETS / 'particles.glsl'}"'''}
BALLS = ['position', 'rotate', 'cymunk_physics', 'rotate_renderer']
FIRE = ['scale', 'color', 'particles', 'emitters', 'particle_renderer']
NEEDED = {
    'sprites': ['position', 'renderer'],
    'bullets': ['position', 'renderer'],
    'reuse': ['position', 'renderer'],
    'physics': BALLS,
    'particles': ['position', 'rotate'] + FIRE,
    'game': ['position', 'rotate', 'background', 'cymunk_physics',
             'rotate_renderer'] + FIRE}


def make_kv(scene, count):
    # Particles are always in their own zone.
    zones = {'general': count + 5000}
    if scene in ('particles', 'game'):
        zones['particles'] = count + 5000
    kv = f'''
<Game>:
    GameWorld:
        id: gameworld
        gamescreenmanager: screens
        size_of_gameworld: 1500 * 1024
        system_count: 14
        zones: {zones}
'''
    for name in NEEDED[scene]:
        kv += f'''        {SYSTEMS[name]}
            gameworld: gameworld
            zones: {list(zones)}
'''
    return kv + '''    GameScreenManager:
        id: screens
        GameScreen:
            name: 'main'
'''


class Mover:
    """A thing that flies. It remembers its position in KivEnt."""
    __slots__ = 'place', 'look', 'vx', 'vy', 'number'


class Game(Widget):
    def on_kv_post(self, base_widget):
        # The world itself is faster than the weak reference in ids.
        self.world = self.ids.gameworld.__self__
        self.world.init_gameworld(NEEDED[SCENE], callback=self.start)

    def start(self):
        renderers = [name for name in NEEDED[SCENE]
                     if 'renderer' in name or name == 'background']
        self.world.add_state('main', systems_added=renderers,
                             systems_unpaused=renderers)
        self.world.state = 'main'
        Clock.unschedule(self.world.update)  # We call it ourselves.
        Clock.schedule_once(self.go, .5)

    # The scenes

    def make_sprites(self):
        self.movers = [self.add_mover(*place) for place in places(COUNT)]
        self.jobs = [self.move]

    def make_bullets(self):
        """In every frame, all bullets are new and the old ones are removed."""
        starts = places(COUNT)
        self.movers = [self.add_mover(*place) for place in starts]

        def new_bullets():
            for mover in self.movers:
                self.world.remove_entity(mover.number)
            self.movers = [self.add_mover(*place) for place in starts]
        self.jobs = [new_bullets, self.move]

    def make_reuse(self):
        """Like bullets, but the old ones are fired again from the start."""
        starts = places(COUNT)
        self.movers = [self.add_mover(*place) for place in starts]

        def fire_again():
            for mover in self.movers:  # Hide the old bullets
                mover.look.render = False
            for mover, (x, y, vx, vy) in zip(self.movers, starts):
                mover.place.pos = x, y
                mover.vx, mover.vy = vx, vy
                mover.look.render = True
        self.jobs = [fire_again, self.move]

    def make_physics(self):
        physics = self.world.system_manager['cymunk_physics']
        corners = [(0, 0), (W, 0), (W, H), (0, H), (0, 0)]
        for a, b in zip(corners, corners[1:]):
            wall = Segment(physics.space.static_body, Vec2d(*a), Vec2d(*b), 5)
            wall.elasticity = 1
            physics.space.add_static(wall)
        for number, (x, y, vx, vy) in enumerate(ball_places(COUNT)):
            ball = {
                'main_shape': 'circle', 'position': (x, y), 'angle': 0,
                'velocity': (vx, vy), 'angular_velocity': 1, 'mass': 1,
                'vel_limit': 1000, 'ang_vel_limit': 100,
                'col_shapes': [{
                    'shape_type': 'circle', 'elasticity': 1, 'friction': .5,
                    'collision_type': 1, 'shape_info': {
                        'inner_radius': 0, 'outer_radius': RADIUS, 'mass': 1,
                        'offset': (0, 0)}}]}
            look = {'texture': f'ball{number % 4}',
                    'size': (RADIUS * 2, RADIUS * 2)}
            self.world.init_entity(
                {'position': (x, y), 'rotate': 0, 'cymunk_physics': ball,
                 'rotate_renderer': look},
                ['position', 'rotate', 'rotate_renderer', 'cymunk_physics'])

    def make_particles(self):
        self.ids.emitters.load_effect_from_data({
            'texture': 'star', 'number_of_particles': COUNT,
            'life_span': LIFE, 'life_span_variance': 0.,
            'speed': 100., 'speed_variance': 60.,
            'emit_angle_variance': 360., 'pos_variance': (300., 180.),
            'start_scale': .5, 'end_scale': .125,
            'start_color': (255, 200, 0, 255), 'end_color': (255, 0, 0, 0),
        }, 'fire')
        self.world.init_entity(
            {'position': (W / 2, H / 2), 'rotate': 0, 'emitters': ['fire']},
            ['position', 'rotate', 'emitters'])
        for _ in range(int(LIFE * 60) + 10):  # Until all of them are there
            self.world.update(DT + 1e-7)

    def make_game(self):
        for x, y, _, _ in places(2000):
            self.world.init_entity(
                {'position': (x, y),
                 'background': {'texture': 'tile', 'size': (28, 28)}},
                ['position', 'background'])
        self.world.system_manager['background'].update(True, 0)
        self.make_physics()
        self.make_particles()

    # The parts

    def add_mover(self, x, y, vx, vy):
        mover = Mover()
        mover.vx, mover.vy = vx, vy
        mover.number = self.world.init_entity(
            {'position': (x, y),
             'renderer': {'texture': 'rock', 'size': (32, 32)}},
            ['position', 'renderer'])
        entity = self.world.entities[mover.number]
        mover.place, mover.look = entity.position, entity.renderer
        return mover

    def move(self):
        for mover in self.movers:
            place = mover.place
            place.x += mover.vx * DT
            place.y += mover.vy * DT

    def go(self, dt):
        self.jobs = []
        getattr(self, 'make_' + SCENE)()

        def update():
            for job in self.jobs:
                job()
            self.world.update(DT + 1e-7)

        def draw():
            Window.dispatch('on_draw')
        if RECORD:
            RECORD(self, update, draw)
        else:
            measure('KivEnt', SCENE, COUNT, update, draw, Window.flip,
                    glFinish)
        os._exit(0)


class BenchmarkApp(App):
    def build(self):
        # Kivy counts real dots, and a Mac has two for each point.
        if tuple(Window.size) != (W, H):
            Window.size = W, H
        return Game()


RECORD = None


def main(scene, count, record=None):
    global SCENE, COUNT, RECORD
    SCENE, COUNT, RECORD = scene, int(count), record
    assert SCENE in SCENES
    Builder.load_string(make_kv(SCENE, COUNT))
    BenchmarkApp().run()


if __name__ == '__main__':
    main(*sys.argv[1:3])
