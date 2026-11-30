"""SkyFlight — a small, polished 2D flight animation built with Pygame."""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass

import pygame

WIDTH, HEIGHT = 1100, 680
FPS = 60
SKY_TOP = (18, 105, 184)
SKY_BOTTOM = (139, 211, 239)
WHITE = (245, 250, 255)
INK = (16, 39, 64)


def lerp_color(a: tuple[int, ...], b: tuple[int, ...], t: float) -> tuple[int, ...]:
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


@dataclass
class Cloud:
    x: float
    y: float
    scale: float
    speed: float
    alpha: int = 205

    def update(self, dt: float, multiplier: float) -> None:
        self.x -= self.speed * multiplier * dt
        if self.x < -150 * self.scale:
            self.x = WIDTH + random.randint(80, 280)
            self.y = random.randint(70, 300)

    def draw(self, surface: pygame.Surface, night: bool = False) -> None:
        layer = pygame.Surface((int(170 * self.scale), int(76 * self.scale)), pygame.SRCALPHA)
        color = (205, 218, 246, self.alpha) if night else (255, 255, 255, self.alpha)
        s = self.scale
        pygame.draw.ellipse(layer, color, (int(8*s), int(38*s), int(115*s), int(27*s)))
        for x, y, r in ((42, 37, 23), (72, 24, 31), (105, 39, 22)):
            pygame.draw.circle(layer, color, (int(x*s), int(y*s)), int(r*s))
        surface.blit(layer, (round(self.x), round(self.y)))


class SkyFlight:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("SkyFlight  |  A 2D Animation Studio")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("segoeui", 17)
        self.small = pygame.font.SysFont("segoeui", 13)
        self.title = pygame.font.SysFont("segoeui", 25, bold=True)
        self.running = True
        self.paused = False
        self.fullscreen = False
        self.night_mode = False
        self.speed = 1.0
        self.elapsed = 0.0
        self.plane_x = -130.0
        self.propeller_angle = 0.0
        random.seed(18)
        self.stars = [(random.randrange(25, WIDTH-25), random.randrange(25, 390), random.choice((1, 1, 2))) for _ in range(72)]
        self.clouds = [Cloud(x, y, s, v, a) for x, y, s, v, a in (
            (60, 98, .82, 15, 185), (350, 170, 1.12, 21, 210),
            (720, 82, .72, 13, 175), (900, 240, 1.0, 18, 195),
            (540, 300, .58, 11, 145))]
        # Pre-render city layers once; the transparent gaps reveal the mountains
        # as the route scrolls out of the city.
        self.city_far_day = self.make_city_layer(foreground=False, night=False)
        self.city_far_night = self.make_city_layer(foreground=False, night=True)
        self.city_near_day = self.make_city_layer(foreground=True, night=False)
        self.city_near_night = self.make_city_layer(foreground=True, night=True)
        self.buttons: dict[str, pygame.Rect] = {}

    def make_city_layer(self, foreground: bool, night: bool) -> pygame.Surface:
        """Build a reusable, transparent skyline strip with lit night windows."""
        tile_width = 2200
        base_y = 222 if foreground else 188
        layer = pygame.Surface((tile_width, base_y + 2), pygame.SRCALPHA)
        buildings = (
            (18, 56, 88, "flat"), (82, 47, 120, "spire"), (139, 74, 98, "step"),
            (221, 61, 146, "flat"), (291, 50, 104, "step"), (351, 88, 132, "flat"),
            (449, 58, 91, "spire"), (517, 76, 154, "step"), (605, 62, 111, "flat"),
            (678, 91, 126, "step"), (779, 53, 83, "flat"), (842, 70, 117, "spire"),
        )
        if not foreground:
            buildings = tuple((x, max(36, w - 10), int(h * .67), roof) for x, w, h, roof in buildings)

        if night:
            palette = ((24, 42, 72), (29, 52, 84), (35, 59, 91), (21, 37, 67)) if foreground else ((42, 62, 91), (49, 72, 100), (38, 57, 84), (55, 76, 101))
            window_day = (250, 202, 119)
        else:
            palette = ((35, 78, 111), (42, 91, 124), (49, 99, 131), (32, 70, 103)) if foreground else ((81, 128, 151), (93, 143, 163), (73, 120, 146), (102, 150, 169))
            window_day = (157, 207, 220)

        for index, (x, width, height, roof) in enumerate(buildings):
            top = base_y - height
            color = palette[index % len(palette)]
            shadow = tuple(max(0, channel - 17) for channel in color)
            pygame.draw.rect(layer, color, (x, top, width, height))
            pygame.draw.polygon(layer, shadow, [(x+width-9, top+5), (x+width, top), (x+width, base_y), (x+width-9, base_y)])
            pygame.draw.line(layer, tuple(min(255, channel+24) for channel in color), (x+3, top+3), (x+width-11, top+3), 2)

            if roof == "step":
                pygame.draw.rect(layer, shadow, (x+width//4, top-7, width//2, 7))
            elif roof == "spire":
                pygame.draw.line(layer, shadow, (x+width//2, top), (x+width//2, top-17), 3)
                pygame.draw.circle(layer, (255, 201, 113) if night else (207, 232, 241), (x+width//2, top-18), 2)

            for row, wy in enumerate(range(top+13, base_y-8, 17)):
                for col, wx in enumerate(range(x+8, x+width-10, 13)):
                    is_lit = (index*3 + row*2 + col) % 5 != 0
                    if not night or is_lit:
                        pygame.draw.rect(layer, window_day, (wx, wy, 5, 7), border_radius=1)
        return layer

    def draw_background(self, dt: float) -> None:
        sky_top, sky_bottom = ((7, 17, 48), (59, 67, 112)) if self.night_mode else (SKY_TOP, SKY_BOTTOM)
        for y in range(HEIGHT):
            pygame.draw.line(self.canvas, lerp_color(sky_top, sky_bottom, y / HEIGHT), (0, y), (WIDTH, y))
        if self.night_mode:
            for x, y, radius in self.stars:
                pygame.draw.circle(self.canvas, (226, 237, 255), (x, y), radius)
        # Sun by day, crescent moon at night.
        glow = pygame.Surface((190, 190), pygame.SRCALPHA)
        glow_color = (192, 207, 255) if self.night_mode else (255, 227, 145)
        for radius, alpha in ((88, 15), (68, 20), (48, 28)):
            pygame.draw.circle(glow, (*glow_color, alpha), (95, 95), radius)
        self.canvas.blit(glow, (625, 85))
        if self.night_mode:
            pygame.draw.circle(self.canvas, (228, 235, 255), (720, 180), 25)
            pygame.draw.circle(self.canvas, sky_top, (731, 169), 23)
        else:
            pygame.draw.circle(self.canvas, (255, 238, 174), (720, 180), 30)
            pygame.draw.circle(self.canvas, (255, 247, 213), (711, 171), 7)

        for cloud in self.clouds:
            cloud.update(dt, self.speed)
            cloud.draw(self.canvas, self.night_mode)

        # Mountain ridges form the distant route. Their slow drift creates depth.
        far_offset = (self.elapsed * 9 * self.speed) % 560
        far_color = (48, 68, 105) if self.night_mode else (119, 169, 190)
        far_light = (74, 96, 132) if self.night_mode else (153, 194, 207)
        for tile in range(-1, 4):
            x = tile * 560 - far_offset
            pygame.draw.polygon(self.canvas, far_color, [(x-80, 500), (x+96, 358), (x+218, 452), (x+351, 314), (x+535, 500)])
            pygame.draw.polygon(self.canvas, far_light, [(x+22, 500), (x+96, 358), (x+168, 447), (x+119, 416), (x+96, 390), (x+75, 418)])

        # Near foothills move faster than the mountains.
        near_offset = (self.elapsed * 21 * self.speed) % 700
        hill_far = (35, 80, 87) if self.night_mode else (78, 143, 133)
        hill_near = (37, 99, 82) if self.night_mode else (99, 166, 132)
        for tile in range(-1, 3):
            x = tile * 700 - near_offset
            pygame.draw.polygon(self.canvas, hill_far, [(x-120, 526), (x+118, 414), (x+318, 526)])
            pygame.draw.polygon(self.canvas, hill_near, [(x+220, 526), (x+457, 448), (x+700, 526)])

        # Ground and distant tree line bridge the city and the mountain route.
        ground_y = 520
        ground = (25, 68, 59) if self.night_mode else (57, 126, 91)
        edge = (43, 96, 76) if self.night_mode else (103, 165, 111)
        grass = (42, 91, 70) if self.night_mode else (76, 145, 93)
        pygame.draw.rect(self.canvas, ground, (0, ground_y, WIDTH, HEIGHT-ground_y))
        pygame.draw.rect(self.canvas, edge, (0, ground_y, WIDTH, 7))

        forest_offset = (self.elapsed * 30 * self.speed) % 88
        trunk = (48, 61, 56) if self.night_mode else (91, 83, 61)
        leaves = ((34, 69, 70), (41, 83, 77), (48, 91, 82)) if self.night_mode else ((39, 102, 82), (48, 121, 88), (65, 136, 93))
        for index, base_x in enumerate(range(-90, WIDTH+110, 88)):
            x = round(base_x - forest_offset)
            if x < 410:
                continue
            height = 20 + (index*17 % 17)
            pygame.draw.rect(self.canvas, trunk, (x-2, ground_y-height+13, 5, height-10))
            pygame.draw.circle(self.canvas, leaves[index % len(leaves)], (x, ground_y-height+7), 11 + height//5)

        # City layers move at different speeds. The blank part of each strip
        # lets the skyline give way to open foothills and mountains.
        tile_width = 2200
        far_city = self.city_far_night if self.night_mode else self.city_far_day
        near_city = self.city_near_night if self.night_mode else self.city_near_day
        far_city_offset = (self.elapsed * 13 * self.speed) % tile_width
        near_city_offset = (self.elapsed * 27 * self.speed) % tile_width
        for tile in (-tile_width, 0, tile_width):
            self.canvas.blit(far_city, (round(tile-far_city_offset), ground_y-190))
            self.canvas.blit(near_city, (round(tile-near_city_offset), ground_y-222))

        ground_offset = (self.elapsed * 105 * self.speed) % 90
        for x in range(-100, WIDTH + 100, 90):
            xx = x - ground_offset
            pygame.draw.line(self.canvas, grass, (xx, ground_y+8), (xx-32, 568), 3)
            pygame.draw.line(self.canvas, grass, (xx+18, ground_y+13), (xx+49, 561), 3)

    def draw_airplane(self) -> None:
        # Aircraft is drawn in local coordinates, then rotated as one sprite.
        sprite = pygame.Surface((300, 180), pygame.SRCALPHA)
        # Tailplane and vertical stabilizer
        pygame.draw.polygon(sprite, (200, 58, 63), [(54, 91), (17, 53), (68, 77), (91, 88)])
        pygame.draw.polygon(sprite, (189, 44, 55), [(60, 87), (30, 45), (74, 74), (94, 88)])
        # Main wings with a subtle shaded lower edge
        pygame.draw.polygon(sprite, (27, 91, 155), [(124, 80), (83, 16), (119, 22), (190, 79), (204, 90)])
        pygame.draw.polygon(sprite, (20, 72, 130), [(128, 91), (89, 151), (126, 143), (191, 96), (202, 88)])
        # Fuselage, nose points right
        pygame.draw.polygon(sprite, (244, 248, 246), [(28, 87), (76, 77), (167, 77), (232, 82), (262, 90), (232, 98), (162, 101), (75, 98), (32, 94)])
        pygame.draw.polygon(sprite, (210, 224, 234), [(75, 96), (162, 98), (232, 95), (247, 91), (231, 99), (162, 104), (75, 101)])
        # Cockpit and cabin windows
        pygame.draw.polygon(sprite, (30, 99, 145), [(198, 80), (221, 82), (237, 88), (200, 88)])
        for x in (146, 163, 180):
            pygame.draw.rect(sprite, (80, 154, 190), (x, 83, 10, 7), border_radius=3)
        # Red stripe and engine nacelles
        pygame.draw.polygon(sprite, (217, 60, 61), [(80, 94), (167, 94), (225, 91), (218, 95), (164, 98), (82, 98)])
        pygame.draw.ellipse(sprite, (196, 211, 219), (114, 115, 58, 15))
        pygame.draw.ellipse(sprite, (112, 137, 151), (112, 119, 61, 8))
        # Rotating propeller at nose.
        cx, cy = 264, 90
        a = math.radians(self.propeller_angle)
        for extra in (0, math.pi):
            ex, ey = math.cos(a+extra), math.sin(a+extra)
            pygame.draw.line(sprite, (36, 50, 67), (cx-ex*25, cy-ey*25), (cx+ex*25, cy+ey*25), 4)
        pygame.draw.circle(sprite, (220, 68, 57), (cx, cy), 6)
        rotated = pygame.transform.rotozoom(sprite, math.sin(self.elapsed*1.4)*2.2, 1.0)
        y = 320 + math.sin(self.elapsed*2.0)*16
        self.canvas.blit(rotated, rotated.get_rect(center=(round(self.plane_x), round(y))))

    def pill(self, text: str, center: tuple[int, int], active: bool = False) -> pygame.Rect:
        label = self.font.render(text, True, (255, 255, 255))
        rect = pygame.Rect(0, 0, label.get_width()+28, 38)
        rect.center = center
        pygame.draw.rect(self.canvas, (31, 65, 91, 235) if active else (29, 58, 82), rect, border_radius=19)
        pygame.draw.rect(self.canvas, (111, 173, 205), rect, 1, border_radius=19)
        self.canvas.blit(label, label.get_rect(center=rect.center))
        return rect

    def draw_hud(self) -> None:
        # Header plate
        pygame.draw.rect(self.canvas, (12, 37, 62), (24, 22, 286, 77), border_radius=18)
        pygame.draw.rect(self.canvas, (84, 170, 211), (24, 22, 4, 77), border_radius=2)
        self.canvas.blit(self.title.render("SKYFLIGHT", True, WHITE), (44, 30))
        self.canvas.blit(self.small.render("2D ANIMATION STUDIO  /  FLIGHT 01", True, (157, 202, 224)), (46, 65))
        # Live status panel
        status = "PAUSED" if self.paused else "IN FLIGHT"
        pygame.draw.circle(self.canvas, (250, 185, 75) if self.paused else (107, 225, 168), (44, 127), 5)
        self.canvas.blit(self.small.render(f"{status}   •   SPEED {self.speed:.1f}×", True, (236, 248, 252)), (57, 119))
        # Controls bar
        pygame.draw.rect(self.canvas, (12, 37, 62), (WIDTH//2-330, HEIGHT-76, 660, 54), border_radius=18)
        self.buttons["pause"] = self.pill("▶  Resume" if self.paused else "Ⅱ  Pause", (WIDTH//2-245, HEIGHT-49), self.paused)
        self.buttons["slower"] = self.pill("−", (WIDTH//2-135, HEIGHT-49))
        self.buttons["faster"] = self.pill("+", (WIDTH//2-70, HEIGHT-49))
        self.buttons["reset"] = self.pill("↺  Reset", (WIDTH//2+34, HEIGHT-49))
        self.buttons["daynight"] = self.pill("☼  Day" if self.night_mode else "☾  Night", (WIDTH//2+200, HEIGHT-49), self.night_mode)
        hint = self.small.render("SPACE pause   ·   ↑ / ↓ speed   ·   N day/night   ·   R reset   ·   ESC quit", True, (18, 58, 79))
        self.canvas.blit(hint, hint.get_rect(center=(WIDTH//2, HEIGHT-96)))

    def reset(self) -> None:
        self.elapsed = 0
        self.plane_x = -130
        self.propeller_angle = 0
        self.speed = 1.0
        self.paused = False

    def events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_F11:
                    self.fullscreen = not self.fullscreen
                    if self.fullscreen:
                        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                    else:
                        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
                elif event.key == pygame.K_SPACE:
                    self.paused = not self.paused
                elif event.key == pygame.K_n:
                    self.night_mode = not self.night_mode
                elif event.key in (pygame.K_UP, pygame.K_EQUALS, pygame.K_PLUS):
                    self.speed = min(3.0, self.speed + .2)
                elif event.key in (pygame.K_DOWN, pygame.K_MINUS):
                    self.speed = max(.2, self.speed - .2)
                elif event.key == pygame.K_r:
                    self.reset()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                point = event.pos
                # Map window coordinates to fixed design canvas.
                sx, sy = WIDTH/self.screen.get_width(), HEIGHT/self.screen.get_height()
                point = (int(point[0]*sx), int(point[1]*sy))
                if self.buttons.get("pause", pygame.Rect(0,0,0,0)).collidepoint(point):
                    self.paused = not self.paused
                elif self.buttons.get("slower", pygame.Rect(0,0,0,0)).collidepoint(point):
                    self.speed = max(.2, self.speed-.2)
                elif self.buttons.get("faster", pygame.Rect(0,0,0,0)).collidepoint(point):
                    self.speed = min(3.0, self.speed+.2)
                elif self.buttons.get("reset", pygame.Rect(0,0,0,0)).collidepoint(point):
                    self.reset()
                elif self.buttons.get("daynight", pygame.Rect(0,0,0,0)).collidepoint(point):
                    self.night_mode = not self.night_mode

    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(FPS)/1000, .05)
            self.events()
            if not self.paused:
                self.elapsed += dt
                self.plane_x += 150 * self.speed * dt
                if self.plane_x > WIDTH + 160:
                    self.plane_x = -150
                self.propeller_angle = (self.propeller_angle + 1100 * dt * self.speed) % 360
            self.draw_background(dt if not self.paused else 0)
            self.draw_airplane()
            self.draw_hud()
            scaled = pygame.transform.smoothscale(self.canvas, self.screen.get_size())
            self.screen.blit(scaled, (0, 0))
            pygame.display.flip()
        pygame.quit()


if __name__ == "__main__":
    try:
        SkyFlight().run()
    except KeyboardInterrupt:
        pygame.quit()
        sys.exit(0)
