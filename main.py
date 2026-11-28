from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle, Ellipse, Line, Triangle
from kivy.uix.widget import Widget
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.metrics import dp
from kivy.utils import platform
import math
import random

# Coin Racing: lightweight perspective 3D-style renderer built with Kivy shapes.
# This avoids native 3D dependencies and is suitable for Android / OpenGL ES.

class GameView(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.player_x = 0.0          # world-space lateral position (-1..1)
        self.speed = 0.62
        self.score = 0
        self.best = 0
        self.paused = False
        self.game_over = False
        self.distance = 0.0
        self.coins = []
        self.obstacles = []
        self.spawn_coin()
        self.spawn_coin(z=1.55)
        self.spawn_obstacle(z=2.3)
        self.keys = set()
        self.bind(size=self.redraw, pos=self.redraw)
        Clock.schedule_interval(self.update, 1 / 60)

    def reset(self):
        self.player_x = 0.0
        self.speed = 0.62
        self.score = 0
        self.distance = 0
        self.coins = []
        self.obstacles = []
        self.game_over = False
        self.paused = False
        self.spawn_coin()
        self.spawn_coin(z=1.55)
        self.spawn_obstacle(z=2.3)
        self.redraw()

    def spawn_coin(self, z=None):
        self.coins.append({"x": random.uniform(-0.78, 0.78), "z": z or random.uniform(2.2, 3.8), "spin": random.random()*6.28})

    def spawn_obstacle(self, z=None):
        self.obstacles.append({"x": random.uniform(-0.78, 0.78), "z": z or random.uniform(3.0, 4.5)})

    def move(self, direction):
        if not self.paused and not self.game_over:
            self.player_x = max(-0.88, min(0.88, self.player_x + direction * 0.16))

    def accelerate(self, amount):
        if not self.paused and not self.game_over:
            self.speed = max(0.25, min(1.25, self.speed + amount))

    def project(self, x, z, y=0.0):
        # Camera at (0, 2.8, -4.5), looking toward horizon. z is forward distance.
        w, h = self.size
        horizon = h * 0.64
        depth = max(0.25, z + 1.15)
        scale = h * 0.72 / depth
        px = self.center_x + x * scale * 0.88
        py = horizon - (z * 0.34 - y) * scale * 0.55
        return px, py, scale

    def poly3d(self, points, color):
        pts = []
        for x, z, y in points:
            px, py, _ = self.project(x, z, y)
            pts.extend([px, py])
        Color(*color)
        from kivy.graphics import Mesh
        # Kivy Mesh expects triangle vertices. Fan triangulation.
        verts = []
        for i in range(1, len(points)-1):
            for idx in (0, i, i+1):
                x, z, y = points[idx]
                px, py, _ = self.project(x, z, y)
                verts.extend([px, py, 0, 0])
        indices = list(range(len(verts)//4))
        Mesh(vertices=verts, indices=indices, mode="triangles")

    def draw_cuboid(self, x, z, width, length, height, body, roof=None):
        # World-space box with front facing the player.
        x0, x1 = x-width/2, x+width/2
        z0, z1 = z-length/2, z+length/2
        # Side face
        self.poly3d([(x0,z0,0),(x1,z0,0),(x1,z0,height),(x0,z0,height)], body)
        self.poly3d([(x1,z0,0),(x1,z1,0),(x1,z1,height),(x1,z0,height)], tuple(c*0.72 for c in body[:3])+(body[3],))
        if roof:
            self.poly3d([(x0,z0,height),(x1,z0,height),(x1,z1,height),(x0,z1,height)], roof)

    def redraw(self, *args):
        self.canvas.clear()
        if self.width <= 0 or self.height <= 0:
            return
        with self.canvas:
            # Sky and distant landscape
            Color(0.035, 0.055, 0.10, 1)
            Rectangle(pos=self.pos, size=self.size)
            Color(0.10, 0.20, 0.18, 1)
            Rectangle(pos=(self.x, self.y), size=(self.width, self.height*0.36))
            Color(0.15, 0.27, 0.23, 1)
            Ellipse(pos=(self.center_x-self.width*0.45, self.y+self.height*0.51),
                    size=(self.width*0.9, self.height*0.35))
            # Road trapezoid
            self.poly3d([(-1.85,0,0),(1.85,0,0),(0.90,7,0),(-0.90,7,0)], (0.17,0.18,0.21,1))
            # Road edge lines
            for side in (-1, 1):
                self.poly3d([(side*1.72,0,0),(side*1.85,0,0),(side*0.90,7,0),(side*0.84,7,0)], (0.92,0.92,0.88,1))
            # Moving lane dashes
            for i in range(9):
                z = ((i*0.85 + self.distance*0.95) % 7.0) + 0.15
                for lane in (-0.62, 0.0, 0.62):
                    if lane == 0.0:
                        continue
                    self.poly3d([(lane-0.018,z,0.01),(lane+0.018,z,0.01),(lane+0.018,z+0.34,0.01),(lane-0.018,z+0.34,0.01)], (0.82,0.84,0.86,0.85))
            # Coins and obstacles, far to near
            for item in sorted(self.coins, key=lambda a:a["z"], reverse=True):
                x, z = item["x"], item["z"]
                px, py, scale = self.project(x,z,0.22)
                r = max(3, scale*0.075)
                squash = 0.35 + abs(math.cos(item["spin"]))*0.65
                Color(1.0, 0.68, 0.05, 1)
                Ellipse(pos=(px-r*squash, py-r), size=(2*r*squash, 2*r))
                Color(1.0, 0.91, 0.30, 1)
                Line(ellipse=(px-r*squash, py-r, 2*r*squash, 2*r), width=max(1,dp(1.5)))
                Color(1,0.97,0.72,1)
                Line(points=[px,py-r*0.55,px,py+r*0.55], width=max(1,dp(1.2)))
            for item in sorted(self.obstacles, key=lambda a:a["z"], reverse=True):
                self.draw_cuboid(item["x"], item["z"], 0.42, 0.30, 0.45,
                                 (0.78,0.12,0.10,1), (0.95,0.32,0.18,1))
            # Player car in foreground
            self.draw_cuboid(self.player_x, 0.18, 0.62, 0.90, 0.34,
                             (0.04,0.32,0.88,1), (0.10,0.52,1.0,1))
            self.draw_cuboid(self.player_x, 0.10, 0.39, 0.36, 0.49,
                             (0.04,0.18,0.35,1), (0.20,0.75,0.95,1))
            # Wheels
            for wx in (-0.31,0.31):
                for wz in (-0.10,0.45):
                    px,py,sc = self.project(self.player_x+wx, wz, 0.06)
                    Color(0.025,0.025,0.03,1)
                    Ellipse(pos=(px-dp(6),py-dp(9)), size=(dp(12),dp(18)))
            # HUD overlay
            Color(0,0,0,0.48)
            from kivy.graphics import RoundedRectangle
            RoundedRectangle(pos=(self.x+dp(12),self.top-dp(64)), size=(dp(155),dp(48)), radius=[dp(12)])
            Color(1,0.82,0.12,1)
            # score text is drawn as widget labels in overlay

    def update(self, dt):
        if self.paused or self.game_over:
            return
        self.distance += self.speed * dt * 2.8
        for c in self.coins:
            c["z"] -= self.speed * dt * 1.8
            c["spin"] += dt * 8
        for o in self.obstacles:
            o["z"] -= self.speed * dt * 1.8
        # Coin collection / missed objects
        for c in self.coins[:]:
            if c["z"] < 0.48 and abs(c["x"]-self.player_x) < 0.36:
                self.score += 1
                self.coins.remove(c)
                self.spawn_coin()
            elif c["z"] < -0.2:
                self.coins.remove(c)
                self.spawn_coin()
        for o in self.obstacles[:]:
            if o["z"] < 0.48 and abs(o["x"]-self.player_x) < 0.43:
                self.game_over = True
                self.best = max(self.best, self.score)
            elif o["z"] < -0.2:
                self.obstacles.remove(o)
                self.spawn_obstacle()
        self.redraw()


class GameScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = FloatLayout()
        self.game = GameView(size_hint=(1,1))
        root.add_widget(self.game)

        self.score_label = Label(text="COINS  0", bold=True, font_size="20sp",
                                 color=(1,0.86,0.20,1), size_hint=(None,None),
                                 size=(dp(170),dp(45)), pos_hint={"x":0.02,"top":0.99})
        self.speed_label = Label(text="SPEED  62", bold=True, font_size="14sp",
                                 color=(1,1,1,1), size_hint=(None,None),
                                 size=(dp(150),dp(35)), pos_hint={"right":0.98,"top":0.99})
        root.add_widget(self.score_label)
        root.add_widget(self.speed_label)

        # Touch control buttons. Buttons use press/release state, so holding works.
        self.left_btn = self.make_button("◀", {"x":0.04,"y":0.035}, (0.22,0.14))
        self.right_btn = self.make_button("▶", {"x":0.29,"y":0.035}, (0.22,0.14))
        self.gas_btn = self.make_button("▲", {"right":0.96,"y":0.11}, (0.22,0.16), (0.12,0.48,0.20,0.94))
        self.brake_btn = self.make_button("▼", {"right":0.96,"y":0.025}, (0.22,0.12), (0.65,0.16,0.12,0.94))
        self.pause_btn = Button(text="Ⅱ", size_hint=(None,None), size=(dp(48),dp(44)),
                                pos_hint={"right":0.98,"top":0.88}, background_color=(0.12,0.14,0.19,0.95))
        self.pause_btn.bind(on_release=self.toggle_pause)
        root.add_widget(self.pause_btn)

        self.left_btn.bind(on_press=lambda *_: self.game.move(-0.16))
        self.right_btn.bind(on_press=lambda *_: self.game.move(0.16))
        self.gas_btn.bind(on_press=lambda *_: self.game.accelerate(0.10))
        self.brake_btn.bind(on_press=lambda *_: self.game.accelerate(-0.12))

        self.overlay = BoxLayout(orientation="vertical", spacing=dp(12), padding=dp(22),
                                 size_hint=(0.82,0.38), pos_hint={"center_x":0.5,"center_y":0.52})
        self.overlay_label = Label(text="", font_size="24sp", bold=True, halign="center")
        self.restart_btn = Button(text="PLAY AGAIN", size_hint=(1,None), height=dp(54),
                                  background_color=(0.85,0.12,0.12,1))
        self.restart_btn.bind(on_release=self.restart)
        self.overlay.add_widget(self.overlay_label)
        self.overlay.add_widget(self.restart_btn)
        self.overlay.opacity = 0
        self.overlay.disabled = True
        root.add_widget(self.overlay)
        self.add_widget(root)
        Clock.schedule_interval(self.check_state, 0.1)

    def make_button(self, text, pos_hint, size, color=(0.10,0.14,0.22,0.88)):
        b = Button(text=text, size_hint=size, pos_hint=pos_hint, font_size="30sp",
                   bold=True, background_normal="", background_color=color,
                   color=(1,1,1,1))
        self.children  # keep widget tree explicit
        return b

    def on_enter(self, *args):
        # Add controls to the FloatLayout after screen is shown.
        root = self.children[0]
        for b in (self.left_btn,self.right_btn,self.gas_btn,self.brake_btn):
            if b.parent is None:
                root.add_widget(b)

    def update_hud(self):
        if hasattr(self, "score_label"):
            self.score_label.text = f"🪙  {self.game.score}"
            self.speed_label.text = f"SPEED  {int(self.game.speed*100)}"

    def toggle_pause(self, *_):
        self.game.paused = not self.game.paused
        self.pause_btn.text = "▶" if self.game.paused else "Ⅱ"

    def check_state(self, dt):
        self.update_hud()
        if self.game.game_over:
            self.overlay.opacity = 1
            self.overlay.disabled = False
            self.overlay_label.text = f"CRASH!\nCOINS: {self.game.score}"
        elif self.game.paused:
            self.overlay.opacity = 1
            self.overlay.disabled = False
            self.overlay_label.text = "PAUSED"
        else:
            self.overlay.opacity = 0
            self.overlay.disabled = True

    def restart(self, *_):
        self.game.reset()
        self.pause_btn.text = "Ⅱ"
        self.overlay.opacity = 0
        self.overlay.disabled = True


class CoinRacingApp(App):
    title = "Coin Racing"
    def build(self):
        Window.clearcolor = (0.03,0.04,0.07,1)
        sm = ScreenManager()
        sm.add_widget(GameScreen(name="game"))
        return sm

if __name__ == "__main__":
    CoinRacingApp().run()
