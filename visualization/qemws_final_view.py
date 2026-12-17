"""
QEMWS Final Refined Visualization
==================================
Fully enclosed military vehicle - no internal parts visible.
Clean, professional military TEL truck design.
"""

import pygame
from pygame.locals import *
import math
import random

# Initialize
pygame.init()

# Screen setup
info = pygame.display.Info()
WIDTH, HEIGHT = min(1920, info.current_w - 100), min(1080, info.current_h - 100)
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("QEMWS - Military Vehicle Final View")

# Colors - Military
CAMO_DARK = (42, 50, 42)
CAMO_BASE = (58, 68, 55)
CAMO_MID = (72, 82, 68)
CAMO_LIGHT = (88, 98, 82)
CAMO_HIGHLIGHT = (105, 115, 98)

# Metal
STEEL_DARK = (50, 55, 62)
STEEL_MID = (75, 82, 92)
STEEL_LIGHT = (105, 112, 122)
STEEL_SHINE = (140, 147, 157)

# Rubber
RUBBER = (28, 28, 32)
RUBBER_SIDE = (42, 42, 48)

# Glass
GLASS = (55, 85, 105)
GLASS_SHINE = (120, 160, 190)

# Effects
CYAN = (0, 255, 255)
CYAN_GLOW = (80, 220, 255)
PURPLE = (170, 90, 255)
GREEN = (0, 255, 80)
YELLOW = (255, 230, 0)
RED = (255, 70, 70)
ORANGE = (255, 150, 50)


class Camera:
    def __init__(self):
        self.dist = 26
        self.h_angle = 35
        self.v_angle = 22
        self.target_h = 35
        self.cx = WIDTH // 2
        self.cy = HEIGHT // 2 + 60
        self.scale = 34
        self.auto = True
    
    def project(self, x, y, z):
        rh = math.radians(self.h_angle)
        rv = math.radians(self.v_angle)
        
        x1 = x * math.cos(rh) - z * math.sin(rh)
        z1 = x * math.sin(rh) + z * math.cos(rh)
        
        y2 = y * math.cos(rv) - z1 * math.sin(rv)
        z2 = y * math.sin(rv) + z1 * math.cos(rv)
        
        p = self.dist / (self.dist + z2 * 0.35)
        return int(self.cx + x1 * self.scale * p), int(self.cy - y2 * self.scale * p), z2, p
    
    def update(self, dt):
        if self.auto:
            self.target_h += dt * 14
        self.h_angle += (self.target_h - self.h_angle) * 0.08


class Particle:
    def __init__(self, x, y, c, v, life, sz=3):
        self.x, self.y, self.c, self.vx, self.vy = x, y, c, v[0], v[1]
        self.life = self.max_life = life
        self.sz = sz
    
    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        return self.life > 0
    
    def draw(self, s):
        a = self.life / self.max_life
        sz = max(1, int(self.sz * a))
        c = tuple(int(v * a) for v in self.c)
        pygame.draw.circle(s, c, (int(self.x), int(self.y)), sz)


class QEMWSVehicle:
    def __init__(self):
        self.cam = Camera()
        self.t = 0
        self.particles = []
        self.target = None
        self.detecting = False
        self.progress = 0
        self.timer = 2.0
        
        self.font_lg = pygame.font.Font(None, 50)
        self.font_md = pygame.font.Font(None, 34)
        self.font_sm = pygame.font.Font(None, 24)
        self.font_xs = pygame.font.Font(None, 18)
    
    def background(self, s):
        for y in range(HEIGHT):
            r = y / HEIGHT
            c = (int(10 + 15 * r), int(18 + 22 * r), int(40 + 30 * r))
            pygame.draw.line(s, c, (0, y), (WIDTH, y))
        
        random.seed(99)
        for _ in range(70):
            sx, sy = random.randint(0, WIDTH), random.randint(0, HEIGHT//2)
            pygame.draw.circle(s, (random.randint(130, 255),)*3, (sx, sy), random.choice([1,1,2]))
    
    def ground(self, s):
        c = (22, 32, 45)
        for r in range(4, 28, 4):
            pts = []
            for a in range(0, 361, 10):
                px, py, _, _ = self.cam.project(r*math.cos(math.radians(a)), 0, r*math.sin(math.radians(a)))
                pts.append((px, py))
            if len(pts) > 2:
                pygame.draw.lines(s, c, True, pts, 1)
        
        for a in range(0, 360, 30):
            x1, y1, _, _ = self.cam.project(0, 0, 0)
            x2, y2, _, _ = self.cam.project(28*math.cos(math.radians(a)), 0, 28*math.sin(math.radians(a)))
            pygame.draw.line(s, c, (x1, y1), (x2, y2), 1)
    
    def box(self, s, cx, cy, cz, w, h, d, color):
        """Solid shaded box - fully enclosed"""
        r, g, b = color
        top = (min(255, int(r*1.2)), min(255, int(g*1.2)), min(255, int(b*1.2)))
        front = color
        side = (int(r*0.7), int(g*0.7), int(b*0.7))
        dark = (int(r*0.5), int(g*0.5), int(b*0.5))
        
        v = [
            self.cam.project(cx-w/2, cy, cz-d/2),
            self.cam.project(cx+w/2, cy, cz-d/2),
            self.cam.project(cx+w/2, cy+h, cz-d/2),
            self.cam.project(cx-w/2, cy+h, cz-d/2),
            self.cam.project(cx-w/2, cy, cz+d/2),
            self.cam.project(cx+w/2, cy, cz+d/2),
            self.cam.project(cx+w/2, cy+h, cz+d/2),
            self.cam.project(cx-w/2, cy+h, cz+d/2),
        ]
        
        faces = [
            ([4,5,6,7], side), ([0,4,7,3], side), ([1,5,6,2], side),
            ([0,1,5,4], dark), ([3,2,6,7], top), ([0,1,2,3], front),
        ]
        
        faces.sort(key=lambda f: sum(v[i][2] for i in f[0])/4, reverse=True)
        
        for idx, col in faces:
            pts = [(v[i][0], v[i][1]) for i in idx]
            pygame.draw.polygon(s, col, pts)
            pygame.draw.polygon(s, (int(col[0]*0.6), int(col[1]*0.6), int(col[2]*0.6)), pts, 1)
    
    def cylinder(self, s, cx, cy, cz, rad, h, color, seg=16):
        r, g, b = color
        bot, top = [], []
        for i in range(seg):
            a = 2*math.pi*i/seg
            dx, dz = rad*math.cos(a), rad*math.sin(a)
            bot.append(self.cam.project(cx+dx, cy, cz+dz))
            top.append(self.cam.project(cx+dx, cy+h, cz+dz))
        
        for i in range(seg):
            ni = (i+1)%seg
            shade = 0.5 + 0.5*math.cos(2*math.pi*i/seg - math.radians(self.cam.h_angle))
            fc = (int(r*shade), int(g*shade), int(b*shade))
            quad = [(bot[i][0], bot[i][1]), (bot[ni][0], bot[ni][1]),
                    (top[ni][0], top[ni][1]), (top[i][0], top[i][1])]
            pygame.draw.polygon(s, fc, quad)
        
        top_pts = [(p[0], p[1]) for p in top]
        pygame.draw.polygon(s, (min(255,int(r*1.2)), min(255,int(g*1.2)), min(255,int(b*1.2))), top_pts)
    
    def wheel(self, s, wx, wy, wz):
        """Detailed wheel"""
        self.cylinder(s, wx, wy-0.28, wz, 0.72, 0.56, RUBBER, 20)
        
        sx, sy, _, f = self.cam.project(wx, wy, wz)
        
        # Hub layers
        pygame.draw.circle(s, STEEL_DARK, (sx, sy), int(20*f))
        pygame.draw.circle(s, STEEL_MID, (sx, sy), int(15*f))
        pygame.draw.circle(s, STEEL_LIGHT, (sx, sy), int(10*f))
        pygame.draw.circle(s, STEEL_SHINE, (sx, sy), int(5*f))
        
        # Bolts
        for i in range(5):
            a = 2*math.pi*i/5 + self.t*0.3
            bx = sx + int(12*f*math.cos(a))
            by = sy + int(12*f*math.sin(a))
            pygame.draw.circle(s, STEEL_DARK, (bx, by), 2)
    
    def vehicle(self, s):
        """Fully enclosed military truck body"""
        
        # ========== MAIN CHASSIS - SOLID BODY ==========
        # Lower frame
        self.box(s, 0, 0.15, 0, 14.8, 0.35, 3.3, CAMO_DARK)
        
        # Main body hull - SOLID COVERED
        self.box(s, 0, 0.45, 0, 14.5, 1.8, 3.2, CAMO_BASE)
        
        # Upper body panel - covers everything
        self.box(s, 0, 2.2, 0, 14.2, 0.5, 3.1, CAMO_MID)
        
        # Top deck - flat solid surface
        self.box(s, -0.5, 2.65, 0, 13.0, 0.15, 2.9, CAMO_LIGHT)
        
        # ========== SIDE PANELS - FULLY COVERED ==========
        # Side armor - solid panels covering sides
        self.box(s, 0, 1.2, 1.65, 13.5, 1.3, 0.2, CAMO_MID)
        self.box(s, 0, 1.2, -1.65, 13.5, 1.3, 0.2, CAMO_MID)
        
        # Lower side skirts - cover wheel wells
        self.box(s, 0, 0.5, 1.75, 13.0, 0.7, 0.15, CAMO_DARK)
        self.box(s, 0, 0.5, -1.75, 13.0, 0.7, 0.15, CAMO_DARK)
        
        # ========== WHEEL FENDERS - COVER WHEELS FROM TOP ==========
        for wx in [-5.3, -2.3, 1.7, 4.7]:
            # Fender covers
            self.box(s, wx, 1.5, 1.88, 1.9, 0.2, 0.5, CAMO_MID)
            self.box(s, wx, 1.5, -1.88, 1.9, 0.2, 0.5, CAMO_MID)
            
            # Fender sides
            self.box(s, wx, 1.05, 2.0, 1.85, 0.65, 0.1, CAMO_DARK)
            self.box(s, wx, 1.05, -2.0, 1.85, 0.65, 0.1, CAMO_DARK)
        
        # ========== WHEELS ==========
        wheels = [
            (-5.3, 0.72, 1.95), (-5.3, 0.72, -1.95),
            (-2.3, 0.72, 1.95), (-2.3, 0.72, -1.95),
            (1.7, 0.72, 1.95), (1.7, 0.72, -1.95),
            (4.7, 0.72, 1.95), (4.7, 0.72, -1.95),
        ]
        for wx, wy, wz in wheels:
            self.wheel(s, wx, wy, wz)
        
        # ========== CAB - FULLY ENCLOSED ==========
        # Main cab body
        self.box(s, -5.3, 2.6, 0, 3.0, 1.7, 2.7, CAMO_BASE)
        
        # Cab front panel
        self.box(s, -6.7, 1.8, 0, 0.2, 2.3, 2.6, CAMO_MID)
        
        # Cab roof
        self.box(s, -5.3, 4.2, 0, 2.9, 0.18, 2.6, CAMO_LIGHT)
        
        # Windshield
        self.box(s, -6.65, 2.8, 0, 0.08, 1.1, 2.1, GLASS)
        wx, wy, _, _ = self.cam.project(-6.65, 3.4, 0)
        pygame.draw.line(s, GLASS_SHINE, (wx-22, wy-12), (wx+18, wy+18), 2)
        
        # Side windows
        self.box(s, -5.3, 3.15, 1.4, 1.6, 0.65, 0.06, GLASS)
        self.box(s, -5.3, 3.15, -1.4, 1.6, 0.65, 0.06, GLASS)
        
        # Door panels
        dx, dy, _, _ = self.cam.project(-5.3, 2.8, 1.38)
        pygame.draw.line(s, CAMO_DARK, (dx-22, dy-28), (dx-22, dy+30), 2)
        pygame.draw.line(s, CAMO_DARK, (dx+18, dy-28), (dx+18, dy+30), 2)
        pygame.draw.rect(s, STEEL_MID, (dx-8, dy+8, 20, 5))
        
        # Mirrors
        self.box(s, -5.9, 3.5, 1.65, 0.22, 0.22, 0.35, STEEL_DARK)
        self.box(s, -5.9, 3.5, -1.65, 0.22, 0.22, 0.35, STEEL_DARK)
        
        # Headlights
        for zp in [0.85, -0.85]:
            hx, hy, _, _ = self.cam.project(-6.8, 2.1, zp)
            pygame.draw.circle(s, STEEL_DARK, (hx, hy), 11)
            pygame.draw.circle(s, (255, 255, 210), (hx, hy), 7)
        
        # Grille
        self.box(s, -6.75, 1.5, 0, 0.12, 0.9, 1.8, STEEL_MID)
        gx, gy, _, _ = self.cam.project(-6.75, 1.5, 0)
        for i in range(6):
            pygame.draw.line(s, STEEL_DARK, (gx-22, gy-12+i*6), (gx+22, gy-12+i*6), 2)
        
        # Front bumper
        self.box(s, -7.0, 0.9, 0, 0.25, 0.55, 2.6, STEEL_DARK)
        
        # ========== REAR EQUIPMENT HOUSING - FULLY ENCLOSED ==========
        # Main housing - solid box covering equipment
        self.box(s, 4.8, 2.6, 0, 3.8, 1.3, 2.5, CAMO_BASE)
        
        # Top cover
        self.box(s, 4.8, 3.85, 0, 3.6, 0.15, 2.4, CAMO_MID)
        
        # Rear panel
        self.box(s, 6.55, 2.1, 0, 0.12, 1.6, 2.3, CAMO_MID)
        
        # Side storage boxes
        self.box(s, 2.8, 2.7, 1.6, 1.0, 0.45, 0.35, STEEL_MID)
        self.box(s, 2.8, 2.7, -1.6, 1.0, 0.45, 0.35, STEEL_MID)
        
        # Tail lights
        for zp in [1.0, -1.0]:
            tx, ty, _, _ = self.cam.project(6.6, 1.7, zp)
            pygame.draw.rect(s, RED, (tx-7, ty-10, 14, 20), border_radius=2)
        
        # Exhaust
        self.cylinder(s, -3.8, 2.5, 1.55, 0.1, 2.2, STEEL_MID, 10)
        
        # Fuel tanks
        self.cylinder(s, 0.3, 1.2, 1.7, 0.32, 1.8, STEEL_DARK, 12)
        self.cylinder(s, 0.3, 1.2, -1.7, 0.32, 1.8, STEEL_DARK, 12)
    
    def emitter(self, s):
        """Quantum Photon Emitter"""
        ex = 1.3
        
        # Base mount
        self.box(s, ex, 2.75, 0, 2.0, 0.35, 2.0, STEEL_MID)
        
        # Tower
        self.cylinder(s, ex, 3.0, 0, 0.5, 3.5, STEEL_MID, 18)
        
        # Bands
        for h in [3.8, 4.7, 5.6]:
            self.cylinder(s, ex, h, 0, 0.6, 0.12, STEEL_LIGHT, 14)
        
        # Emitter head
        self.cylinder(s, ex, 6.3, 0, 0.85, 0.55, STEEL_DARK, 18)
        
        # Core position
        cx, cy, _, _ = self.cam.project(ex, 7.8, 0)
        
        pulse = math.sin(self.t * 5) * 0.5 + 0.5
        
        # Glow rings
        for i in range(5):
            r = 32 + i*16 + int(pulse*10)
            gc = (0, int(170 + 85*pulse), 255)
            pygame.draw.circle(s, gc, (cx, cy), r, 3)
        
        # Energy discs
        for h, rad in [(6.7, 1.1), (7.1, 0.85), (7.5, 0.55)]:
            rx, ry, _, f = self.cam.project(ex, h, 0)
            rr = int(rad * self.cam.scale * f)
            rh = int(rr * 0.25)
            gv = int(150 + 100*pulse)
            pygame.draw.ellipse(s, (0, gv, 255), (rx-rr, ry-rh, rr*2, rh*2), 3)
        
        # Core
        pygame.draw.circle(s, CYAN, (cx, cy), 26)
        pygame.draw.circle(s, (255, 255, 255), (cx, cy), 16)
        pygame.draw.circle(s, (200, 255, 255), (cx, cy), 8)
        
        # Beams
        if pulse > 0.35:
            for a in range(0, 360, 20):
                rad = math.radians(a + self.t*55)
                l = 2.2 + pulse*1.5
                ex2 = ex + l*math.cos(rad)
                ey2 = 7.8 + l*0.22*math.sin(rad*0.6)
                ez2 = l*math.sin(rad)
                bx, by, _, _ = self.cam.project(ex2, ey2, ez2)
                bc = (int(70+180*pulse), int(205+50*pulse), 255)
                pygame.draw.line(s, bc, (cx, cy), (bx, by), 2)
                pygame.draw.circle(s, CYAN, (bx, by), 3)
        
        # Particles
        if random.random() < 0.3:
            px = cx + random.randint(-22, 22)
            py = cy + random.randint(-22, 22)
            self.particles.append(Particle(px, py, CYAN_GLOW, 
                                          (random.uniform(-35, 35), random.uniform(-55, -12)), 
                                          random.uniform(0.5, 1.3), 3))
    
    def lens(self, s):
        """Metamaterial Lens"""
        lx = -2.8
        
        # Mast
        self.cylinder(s, lx, 2.7, 0, 0.4, 2.5, STEEL_MID, 12)
        
        # Rotation mount
        self.cylinder(s, lx, 5.0, 0, 0.75, 0.22, STEEL_DARK, 14)
        
        # Dish frame
        self.cylinder(s, lx, 5.2, 0, 2.2, 0.18, STEEL_MID, 22)
        
        # Lens center
        lcx, lcy, _, _ = self.cam.project(lx, 5.6, 0)
        
        # Concentric rings
        for i in range(1, 6):
            pygame.draw.circle(s, STEEL_LIGHT, (lcx, lcy), 10+i*11, 1)
        
        # Struts
        for a in range(0, 360, 45):
            rad = math.radians(a)
            ex = lcx + int(62*math.cos(rad))
            ey = lcy + int(30*math.sin(rad))
            pygame.draw.line(s, STEEL_MID, (lcx, lcy), (ex, ey), 2)
        
        # Detector glow
        pulse = math.sin(self.t*4+1)*0.5+0.5
        for i in range(4):
            gc = (int(130+120*pulse), 55, 255)
            pygame.draw.circle(s, gc, (lcx, lcy), 6+i*9, 2)
        
        pygame.draw.circle(s, GREEN, (lcx, lcy), 9)
        pygame.draw.circle(s, (140, 255, 170), (lcx, lcy), 4)
        
        # Detection rays
        if self.detecting and self.target:
            tx, ty, _, _ = self.cam.project(self.target['x'], self.target['y'], self.target['z'])
            for off in range(-8, 9, 8):
                pygame.draw.line(s, (int(70+90*pulse), 170, 255), (lcx, lcy), (tx+off, ty), 1)
    
    def processor(self, s):
        """Shape Processor with screen"""
        px = 5.0
        
        # Housing
        self.box(s, px, 2.7, 0, 2.0, 1.2, 1.6, STEEL_MID)
        
        # Top vent
        self.box(s, px, 3.85, 0, 1.8, 0.18, 1.4, STEEL_DARK)
        
        # Fans
        for i in range(3):
            fx, fy, _, _ = self.cam.project(px-0.55+i*0.55, 4.1, 0)
            pygame.draw.circle(s, STEEL_DARK, (fx, fy), 8)
            for b in range(3):
                ba = self.t*10 + b*2.094
                pygame.draw.line(s, STEEL_LIGHT, (fx, fy), 
                               (fx+int(5*math.cos(ba)), fy+int(5*math.sin(ba))), 2)
        
        # Screen
        sx, sy, _, _ = self.cam.project(px, 3.3, 0.88)
        pygame.draw.rect(s, STEEL_DARK, (sx-40, sy-36, 80, 62), border_radius=3)
        pygame.draw.rect(s, (0, 32, 50), (sx-35, sy-31, 70, 52), border_radius=2)
        pygame.draw.rect(s, CYAN, (sx-35, sy-31, 70, 52), 2, border_radius=2)
        
        if self.target and self.progress > 0.2:
            prog = min(1, (self.progress-0.2)/0.8)
            
            if self.target['type'] == 'Fighter':
                pts = [(sx-16, sy+8), (sx, sy-20), (sx+16, sy+8), (sx, sy+15)]
            elif self.target['type'] == 'Bomber':
                pts = [(sx-26, sy), (sx-10, sy-10), (sx+10, sy-10), (sx+26, sy), (sx, sy+10)]
            elif self.target['type'] == 'UAV':
                pts = [(sx-20, sy), (sx, sy-13), (sx+20, sy), (sx, sy+8)]
            else:
                pts = [(sx-18, sy+5), (sx-8, sy-9), (sx+8, sy-9), (sx+18, sy+5), (sx, sy+10)]
            
            vis = pts[:max(3, int(len(pts)*prog))]
            if len(vis) >= 3:
                sc = (0, int(255*prog), int(255*prog))
                pygame.draw.polygon(s, sc, vis)
                pygame.draw.polygon(s, CYAN, vis, 2)
            
            lbl = self.font_xs.render(self.target['type'].upper(), True, CYAN)
            s.blit(lbl, (sx-lbl.get_width()//2, sy-28))
        else:
            scan_y = sy - 26 + int((self.t*32)%46)
            pygame.draw.line(s, CYAN, (sx-30, scan_y), (sx+30, scan_y), 1)
    
    def command(self, s):
        """DefenseNet Command on cab roof"""
        cx = -5.3
        
        # Equipment box
        self.box(s, cx, 4.35, 0, 2.2, 0.7, 1.6, CAMO_DARK)
        
        # Antenna mast
        self.cylinder(s, cx+0.7, 4.4, 0.65, 0.05, 1.8, STEEL_MID, 8)
        
        # Dish
        dx, dy, _, _ = self.cam.project(cx+0.7, 6.3, 0.65)
        pygame.draw.ellipse(s, STEEL_LIGHT, (dx-14, dy-7, 28, 14), 2)
        pygame.draw.circle(s, GREEN, (dx, dy), 3)
        
        # Whip
        self.cylinder(s, cx+0.15, 4.4, 0.65, 0.025, 1.5, STEEL_DARK, 6)
        
        # Status panel
        px, py, _, _ = self.cam.project(cx-0.9, 3.75, 1.4)
        pygame.draw.rect(s, STEEL_DARK, (px-50, py-10, 100, 24), border_radius=2)
        
        colors = [GREEN, GREEN, GREEN, YELLOW, ORANGE, RED]
        for i, c in enumerate(colors):
            lx = px - 42 + i*16
            if c in [ORANGE, RED] and int(self.t*4)%2 == 0:
                c = tuple(v//3 for v in c)
            pygame.draw.circle(s, c, (lx, py), 5)
        
        # Labels
        lx, ly, _, _ = self.cam.project(cx, 4.7, 1.35)
        t1 = self.font_xs.render("DEFENSENET AI", True, GREEN)
        s.blit(t1, (lx-t1.get_width()//2, ly))
        
        st = "TRACKING" if self.detecting else "SCANNING"
        t2 = self.font_xs.render(st, True, GREEN if self.detecting else YELLOW)
        s.blit(t2, (lx-t2.get_width()//2, ly+14))
    
    def aircraft(self, s):
        if not self.target:
            return
        
        t = self.target
        tx, ty, _, f = self.cam.project(t['x'], t['y'], t['z'])
        sz = max(8, int(28*f))
        
        if t['type'] == 'Fighter':
            pts = [(tx-sz, ty+sz//2), (tx, ty-sz), (tx+sz, ty+sz//2), (tx, ty+sz//4)]
        elif t['type'] == 'Bomber':
            pts = [(tx-int(sz*1.4), ty), (tx-sz//2, ty-sz//2), (tx+sz//2, ty-sz//2), 
                   (tx+int(sz*1.4), ty), (tx, ty+sz//2)]
        elif t['type'] == 'UAV':
            pts = [(tx-sz, ty), (tx, ty-sz//2), (tx+sz, ty), (tx, ty+sz//3)]
        else:
            pts = [(tx-sz, ty+sz//3), (tx-sz//2, ty-sz//2), (tx+sz//2, ty-sz//2), 
                   (tx+sz, ty+sz//3), (tx, ty+sz//2)]
        
        color = (255, 90, 90) if t['detected'] else (135, 135, 145)
        pygame.draw.polygon(s, color, pts)
        pygame.draw.polygon(s, (255, 180, 180) if t['detected'] else (175, 175, 185), pts, 2)
        
        if t['detected']:
            bsz = sz + 14
            pygame.draw.rect(s, (255, 90, 90), (tx-bsz, ty-bsz, bsz*2, bsz*2), 2)
            
            for cx2, cy2 in [(tx-bsz, ty-bsz), (tx+bsz, ty-bsz), (tx-bsz, ty+bsz), (tx+bsz, ty+bsz)]:
                dx = 1 if cx2 > tx else -1
                dy = 1 if cy2 > ty else -1
                pygame.draw.line(s, CYAN, (cx2, cy2), (cx2-dx*9, cy2), 3)
                pygame.draw.line(s, CYAN, (cx2, cy2), (cx2, cy2-dy*9), 3)
            
            lbl = self.font_xs.render(f"TARGET: {t['type'].upper()}", True, (255, 90, 90))
            s.blit(lbl, (tx-lbl.get_width()//2, ty-bsz-18))
    
    def beam(self, s):
        if not self.target or not self.detecting:
            return
        
        sx, sy, _, _ = self.cam.project(1.3, 7.8, 0)
        tx, ty, _, _ = self.cam.project(self.target['x'], self.target['y'], self.target['z'])
        
        pulse = math.sin(self.t*10)*0.5+0.5
        bc = (int(70+180*pulse), int(200+55*pulse), 255)
        pygame.draw.line(s, bc, (sx, sy), (tx, ty), 2)
        
        for i in range(5):
            t2 = (self.t*2.5+i*0.18)%1
            bx = sx + (tx-sx)*t2
            by = sy + (ty-sy)*t2
            pygame.draw.circle(s, CYAN, (int(bx), int(by)), 4)
    
    def hud(self, s):
        # Title
        t1 = self.font_lg.render("QEMWS", True, CYAN)
        s.blit(t1, (28, 18))
        
        t2 = self.font_sm.render("QUANTUM ELECTROMAGNETIC METAMATERIAL WARFARE SYSTEM", True, (100, 145, 195))
        s.blit(t2, (28, 62))
        
        t3 = self.font_xs.render("Revolutionary Shape-Detection Defense Technology", True, (75, 115, 155))
        s.blit(t3, (28, 88))
        
        # Innovation panel
        p1 = pygame.Rect(18, 125, 345, 145)
        pygame.draw.rect(s, (12, 22, 42), p1, border_radius=8)
        pygame.draw.rect(s, CYAN, p1, 2, border_radius=8)
        
        s.blit(self.font_md.render("KEY INNOVATION", True, CYAN), (32, 135))
        
        lines = ["• Photons interact with METAL bodies",
                 "• Captures ACTUAL SHAPE (not blip)",
                 "• DefenseNet AI predicts strategy",
                 "• Detects even STEALTH aircraft"]
        for i, ln in enumerate(lines):
            s.blit(self.font_xs.render(ln, True, (175, 195, 215)), (32, 168+i*23))
        
        # Specs panel
        p2 = pygame.Rect(WIDTH-363, 125, 345, 145)
        pygame.draw.rect(s, (12, 22, 42), p2, border_radius=8)
        pygame.draw.rect(s, GREEN, p2, 2, border_radius=8)
        
        s.blit(self.font_md.render("SPECIFICATIONS", True, GREEN), (WIDTH-348, 135))
        
        specs = ["• Ref: 50 km X-band (P^1/4 scaling)",
                 "• Shape Resolution: Sub-meter",
                 "• DefenseNet Accuracy: 91-95%",
                 "• Platform: 8x8 Mobile TEL"]
        for i, sp in enumerate(specs):
            s.blit(self.font_xs.render(sp, True, (175, 195, 215)), (WIDTH-348, 168+i*23))
        
        # Detection status
        if self.target:
            sr = pygame.Rect(WIDTH//2-155, 18, 310, 82)
            pygame.draw.rect(s, (18, 10, 10), sr, border_radius=6)
            
            if self.detecting:
                pygame.draw.rect(s, (255, 90, 90), sr, 2, border_radius=6)
                at = self.font_md.render("⚠ TARGET DETECTED", True, (255, 90, 90))
            else:
                pygame.draw.rect(s, YELLOW, sr, 2, border_radius=6)
                at = self.font_md.render("SCANNING...", True, YELLOW)
            
            s.blit(at, (WIDTH//2-at.get_width()//2, 26))
            
            if self.detecting:
                tt = self.font_sm.render(f"Type: {self.target['type']}", True, (195, 195, 195))
                s.blit(tt, (WIDTH//2-tt.get_width()//2, 55))
                
                bw = 210
                bx = WIDTH//2-bw//2
                pygame.draw.rect(s, (45, 45, 55), (bx, 82, bw, 10), border_radius=3)
                pygame.draw.rect(s, CYAN, (bx, 82, int(bw*self.progress), 10), border_radius=3)
        
        # Controls
        ctrl = self.font_xs.render("← → Rotate | ↑ ↓ Tilt | SPACE Auto | T Target | ESC Exit", True, (65, 85, 105))
        s.blit(ctrl, (WIDTH//2-ctrl.get_width()//2, HEIGHT-26))
        
        ci = self.font_xs.render(f"View: H={self.cam.h_angle:.0f}° V={self.cam.v_angle:.0f}°", True, (55, 70, 90))
        s.blit(ci, (WIDTH-150, HEIGHT-26))
    
    def spawn(self):
        a = random.uniform(0, 2*math.pi)
        d = random.uniform(14, 20)
        self.target = {
            'x': d*math.cos(a), 'y': random.uniform(9, 13), 'z': d*math.sin(a),
            'type': random.choice(['Fighter', 'Bomber', 'UAV', 'Stealth']),
            'speed': random.uniform(0.5, 1.6), 'angle': a+math.pi, 'detected': False
        }
        self.detecting = False
        self.progress = 0
    
    def update(self, dt):
        self.t += dt
        self.cam.update(dt)
        
        self.particles = [p for p in self.particles if p.update(dt)]
        
        self.timer -= dt
        if self.timer <= 0 and not self.target:
            self.spawn()
            self.timer = 6.5
        
        if self.target:
            t = self.target
            t['x'] += math.cos(t['angle'])*t['speed']*dt
            t['z'] += math.sin(t['angle'])*t['speed']*dt
            
            dist = math.sqrt(t['x']**2 + t['z']**2)
            if dist < 11 and not t['detected']:
                t['detected'] = True
                self.detecting = True
            
            if self.detecting:
                self.progress = min(1, self.progress + dt*0.5)
            
            if dist < 2.5 or (self.progress >= 1 and self.t%5 < dt):
                self.target = None
                self.detecting = False
                self.progress = 0
                self.timer = 2.5
    
    def draw(self, s):
        self.background(s)
        self.ground(s)
        
        if self.target and self.target['z'] < 0:
            self.aircraft(s)
        
        self.vehicle(s)
        self.command(s)
        self.lens(s)
        self.processor(s)
        self.emitter(s)
        
        if self.target and self.target['z'] >= 0:
            self.aircraft(s)
        
        self.beam(s)
        
        for p in self.particles:
            p.draw(s)
        
        self.hud(s)


def main():
    clock = pygame.time.Clock()
    v = QEMWSVehicle()
    running = True
    
    print("\n" + "="*65)
    print("   QEMWS REFINED MILITARY VEHICLE")
    print("   Fully Enclosed Design - No Internal Parts Visible")
    print("="*65)
    print("\n   Controls:")
    print("   ← →   : Rotate view")
    print("   ↑ ↓   : Tilt camera")
    print("   SPACE : Toggle auto-rotate")
    print("   T     : Spawn target")
    print("   ESC   : Exit")
    print("="*65 + "\n")
    
    while running:
        dt = clock.tick(60)/1000
        
        for e in pygame.event.get():
            if e.type == QUIT:
                running = False
            elif e.type == KEYDOWN:
                if e.key == K_ESCAPE:
                    running = False
                elif e.key == K_SPACE:
                    v.cam.auto = not v.cam.auto
                elif e.key == K_t:
                    v.spawn()
        
        keys = pygame.key.get_pressed()
        if keys[K_LEFT]:
            v.cam.target_h -= 85*dt
            v.cam.auto = False
        if keys[K_RIGHT]:
            v.cam.target_h += 85*dt
            v.cam.auto = False
        if keys[K_UP]:
            v.cam.v_angle = min(68, v.cam.v_angle + 55*dt)
        if keys[K_DOWN]:
            v.cam.v_angle = max(6, v.cam.v_angle - 55*dt)
        
        v.update(dt)
        v.draw(screen)
        pygame.display.flip()
    
    pygame.quit()


if __name__ == "__main__":
    main()
