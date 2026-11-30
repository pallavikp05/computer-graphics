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
        random.seed(18)
        self.stars = [(random.randrange(25, WIDTH-25), random.randrange(25, 390), random.choice((1, 1, 2))) for _ in range(72)]
        self.clouds = [Cloud(x, y, s, v, a) for x, y, s, v, a in (
            (60, 98, .82, 15, 185), (350, 170, 1.12, 21, 210),
            (720, 82, .72, 13, 175), (900, 240, 1.0, 18, 195),
            (540, 300, .58, 11, 145))]
        self.buttons: dict[str, pygame.Rect] = {}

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

        # Distant peaks and nearer foothills scroll at different rates.
        far_offset = (self.elapsed * 8 * self.speed) % 520
        near_offset = (self.elapsed * 20 * self.speed) % 430
        for offset in (-520, 0, 520, 1040):
            x = offset - far_offset
            far_color = (50, 68, 108) if self.night_mode else (104, 158, 174)
            snow_color = (151, 165, 198) if self.night_mode else (224, 238, 232)
            second_peak = (59, 83, 119) if self.night_mode else (121, 177, 180)
            pygame.draw.polygon(self.canvas, far_color, [(x-90, 490), (x+105, 285), (x+270, 490)])
            pygame.draw.polygon(self.canvas, snow_color, [(x+64, 329), (x+105, 285), (x+146, 330), (x+120, 321), (x+105, 338), (x+91, 320)])
            pygame.draw.polygon(self.canvas, second_peak, [(x+175, 490), (x+355, 338), (x+540, 490)])
        for offset in (-430, 0, 430, 860, 1290):
            x = offset - near_offset
            hill_far = (36, 79, 83) if self.night_mode else (83, 151, 139)
            hill_near = (43, 96, 82) if self.night_mode else (104, 168, 143)
            pygame.draw.polygon(self.canvas, hill_far, [(x-60, 510), (x+130, 411), (x+285, 510)])
            pygame.draw.polygon(self.canvas, hill_near, [(x+110, 510), (x+305, 430), (x+465, 510)])

        ground = (26, 72, 59) if self.night_mode else (60, 137, 91)
        edge = (48, 107, 78) if self.night_mode else (119, 177, 112)
        grass = (43, 95, 70) if self.night_mode else (76, 151, 99)
        pygame.draw.rect(self.canvas, ground, (0, 502, WIDTH, HEIGHT-502))
        pygame.draw.rect(self.canvas, edge, (0, 502, WIDTH, 8))
        ground_offset = (self.elapsed * 105 * self.speed) % 90
        for x in range(-100, WIDTH + 100, 90):
            xx = x - ground_offset
            pygame.draw.line(self.canvas, grass, (xx, 510), (xx-32, 568), 3)
            pygame.draw.line(self.canvas, grass, (xx+18, 515), (xx+49, 561), 3)

    def draw_airplane(self) -> None:
        # Aircraft is drawn in local coordinates, then rotated as one sprite.
        sprite = pygame.Surface((300, 180), pygame.SRCALPHA)
        # Swept wings and tail surfaces are drawn behind the body. This is a
        # compact three-quarter view of a conventional twin-engine passenger jet.
        pygame.draw.polygon(sprite, (43, 105, 159), [(142, 84), (105, 43), (135, 49), (193, 84), (184, 91)])
        pygame.draw.polygon(sprite, (28, 78, 129), [(132, 98), (102, 139), (137, 130), (195, 98), (184, 91)])
        pygame.draw.line(sprite, (105, 160, 194), (117, 52), (174, 84), 2)
        # Rear stabilizer and tall swept vertical fin.
        pygame.draw.polygon(sprite, (179, 48, 58), [(55, 88), (18, 72), (29, 91), (62, 99)])
        pygame.draw.polygon(sprite, (204, 53, 62), [(53, 88), (44, 52), (69, 67), (79, 88)])
        pygame.draw.line(sprite, (239, 119, 121), (50, 62), (64, 78), 2)
        # Two turbofan nacelles under the wings, with dark intake lips and a
        # shaded lower surface. The openings face the jet's nose (to the right).
        pygame.draw.rect(sprite, (157, 175, 188), (129, 101, 39, 15), border_radius=7)
        pygame.draw.ellipse(sprite, (75, 96, 111), (160, 101, 10, 15))
        pygame.draw.ellipse(sprite, (211, 222, 227), (164, 103, 4, 11))
        pygame.draw.rect(sprite, (174, 190, 201), (176, 96, 31, 12), border_radius=6)
        pygame.draw.ellipse(sprite, (83, 103, 117), (201, 96, 8, 12))
        # Sleek white fuselage with a rounded nose facing right.
        pygame.draw.polygon(sprite, (239, 245, 244), [(27, 89), (42, 84), (76, 79), (157, 78), (211, 81), (240, 86), (253, 92), (247, 96), (220, 101), (164, 105), (86, 103), (48, 99), (30, 95)])
        pygame.draw.ellipse(sprite, (239, 245, 244), (235, 85, 19, 14))
        pygame.draw.polygon(sprite, (188, 207, 219), [(46, 97), (87, 100), (164, 101), (219, 97), (244, 93), (234, 100), (210, 105), (158, 108), (84, 106), (49, 101)])
        # Cockpit windows, cabin windows, doors and a slim airline livery stripe.
        pygame.draw.polygon(sprite, (24, 91, 137), [(205, 82), (225, 84), (240, 89), (235, 92), (207, 89)])
        pygame.draw.line(sprite, (156, 215, 237), (211, 83), (232, 88), 2)
        for x in (104, 119, 134, 149, 164, 179, 194):
            pygame.draw.ellipse(sprite, (55, 139, 177), (x, 85, 7, 5))
        pygame.draw.line(sprite, (81, 146, 177), (88, 84), (88, 100), 1)
        pygame.draw.line(sprite, (81, 146, 177), (202, 83), (202, 99), 1)
        pygame.draw.polygon(sprite, (202, 55, 62), [(76, 96), (157, 97), (218, 93), (215, 97), (158, 101), (77, 100)])
        # Fine wingtip light and retracted gear doors add small aircraft details.
        pygame.draw.circle(sprite, (230, 72, 67), (105, 43), 2)
        pygame.draw.line(sprite, (135, 151, 161), (111, 104), (126, 105), 2)
        pygame.draw.line(sprite, (135, 151, 161), (183, 101), (195, 102), 2)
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
