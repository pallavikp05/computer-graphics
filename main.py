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
        # Three-quarter front view: the nose leads upper-right while the wings
        # spread across the frame, like a passenger jet flying toward the viewer.
        sprite = pygame.Surface((360, 270), pygame.SRCALPHA)
        # Far and near swept wings, with shaded panels and bright leading edges.
        pygame.draw.polygon(sprite, (123, 143, 167), [(193, 105), (213, 96), (113, 32), (72, 27), (112, 78)])
        pygame.draw.polygon(sprite, (221, 228, 234), [(193, 105), (112, 78), (80, 39), (111, 43), (202, 98)])
        pygame.draw.polygon(sprite, (80, 102, 139), [(194, 125), (215, 119), (310, 169), (337, 206), (271, 187), (207, 149)])
        pygame.draw.polygon(sprite, (180, 194, 211), [(205, 127), (270, 176), (320, 195), (305, 174), (218, 121)])
        pygame.draw.line(sprite, (236, 240, 244), (86, 35), (177, 94), 3)
        pygame.draw.line(sprite, (224, 231, 237), (218, 128), (318, 188), 3)
        # Horizontal tailplanes and the red vertical tail at the rear.
        pygame.draw.polygon(sprite, (124, 19, 38), [(88, 165), (29, 142), (43, 177), (106, 190)])
        pygame.draw.polygon(sprite, (187, 29, 47), [(87, 163), (53, 211), (89, 221), (123, 177)])
        pygame.draw.polygon(sprite, (218, 42, 57), [(94, 160), (73, 207), (111, 195), (140, 146)])
        pygame.draw.polygon(sprite, (246, 99, 105), [(84, 202), (105, 190), (123, 173), (108, 201)])
        # Twin turbofan nacelles. Each intake faces forward toward the viewer.
        pygame.draw.ellipse(sprite, (112, 19, 35), (146, 67, 39, 36))
        pygame.draw.ellipse(sprite, (213, 35, 52), (150, 66, 34, 31))
        pygame.draw.ellipse(sprite, (175, 187, 199), (162, 65, 23, 31))
        pygame.draw.ellipse(sprite, (24, 33, 48), (166, 68, 16, 25))
        pygame.draw.ellipse(sprite, (93, 113, 144), (170, 73, 7, 14))
        pygame.draw.ellipse(sprite, (105, 17, 34), (212, 153, 51, 45))
        pygame.draw.ellipse(sprite, (204, 34, 51), (215, 151, 46, 39))
        pygame.draw.ellipse(sprite, (181, 194, 207), (229, 149, 30, 40))
        pygame.draw.ellipse(sprite, (22, 31, 47), (234, 153, 21, 31))
        pygame.draw.ellipse(sprite, (83, 105, 139), (240, 159, 9, 17))
        # Broad tapered fuselage, with a rounded nose and softly shaded underside.
        pygame.draw.polygon(sprite, (236, 240, 241), [(55, 174), (76, 154), (112, 132), (154, 108), (199, 84), (239, 62), (274, 42), (302, 31), (325, 34), (340, 46), (338, 62), (324, 77), (298, 91), (266, 108), (229, 127), (188, 148), (145, 170), (109, 188), (82, 195), (63, 188)])
        pygame.draw.polygon(sprite, (179, 193, 202), [(63, 183), (91, 183), (124, 167), (164, 146), (208, 124), (251, 103), (289, 84), (322, 68), (338, 57), (330, 73), (302, 91), (268, 111), (230, 132), (190, 153), (147, 176), (111, 193), (84, 201), (66, 194)])
        pygame.draw.ellipse(sprite, (247, 248, 247), (303, 32, 37, 31))
        # Cockpit glazing, a row of passenger windows, doors, and red livery.
        pygame.draw.polygon(sprite, (18, 28, 43), [(294, 43), (308, 36), (326, 39), (337, 47), (331, 55), (310, 55)])
        pygame.draw.line(sprite, (117, 185, 207), (306, 41), (328, 44), 2)
        for x, wy in ((118, 131), (130, 124), (143, 117), (156, 110), (169, 104), (182, 97), (195, 90), (208, 84), (221, 77), (234, 70), (247, 64), (260, 58), (273, 53)):
            pygame.draw.ellipse(sprite, (31, 65, 78), (x, wy, 6, 8))
        pygame.draw.line(sprite, (132, 154, 164), (110, 132), (122, 160), 2)
        pygame.draw.line(sprite, (132, 154, 164), (283, 48), (293, 75), 2)
        pygame.draw.polygon(sprite, (188, 27, 45), [(108, 153), (151, 130), (196, 107), (241, 84), (282, 63), (313, 48), (321, 50), (296, 69), (257, 92), (214, 115), (171, 138), (130, 160)])
        pygame.draw.polygon(sprite, (239, 76, 87), [(111, 151), (152, 129), (196, 106), (241, 84), (277, 65), (270, 72), (230, 96), (188, 119), (145, 143), (119, 157)])
        # Fine wingtip lights and small gear-door details.
        pygame.draw.circle(sprite, (237, 53, 49), (74, 28), 4)
        pygame.draw.circle(sprite, (46, 91, 214), (335, 203), 4)
        pygame.draw.line(sprite, (140, 153, 163), (156, 154), (174, 145), 2)
        pygame.draw.line(sprite, (140, 153, 163), (179, 143), (194, 136), 2)
        rotated = pygame.transform.rotozoom(sprite, math.sin(self.elapsed*1.4)*1.2, 1.0)
        y = 320 + math.sin(self.elapsed*2.0)*10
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
