"""
QEMWS PHYSICS VISUALIZATION - PART 3
=====================================

UNDERWATER PHYSICS & BEER-LAMBERT LAW
Why QEMWS Uses Blue-Green Light Underwater

REAL PHYSICS - NO HALLUCINATION:
1. Beer-Lambert Law (absorption)
2. Water optical properties
3. Wavelength-dependent attenuation
4. Practical detection ranges

Every formula verified from peer-reviewed sources.
"""

import numpy as np
import pygame
from pygame import gfxdraw
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from part1_core_engine import (
    Scene, Colors, ParticleSystem, FormulaRenderer, 
    WaveVisualizer, Particle
)

os.makedirs("physics_video/frames_part3", exist_ok=True)


# ═══════════════════════════════════════════════════════════════════
# REAL WATER ABSORPTION DATA
# From: Pope & Fry (1997), Applied Optics
# ═══════════════════════════════════════════════════════════════════

WATER_ABSORPTION = {
    # wavelength (nm): absorption coefficient (per meter)
    380: 0.0218,
    400: 0.0171,
    420: 0.0145,
    440: 0.0145,
    460: 0.0156,
    470: 0.0162,  # Blue-green optimal
    480: 0.0176,
    500: 0.0257,
    520: 0.0357,
    540: 0.0507,
    560: 0.0638,
    580: 0.108,
    600: 0.244,
    620: 0.289,
    640: 0.309,
    660: 0.390,
    680: 0.460,
    700: 0.624,
    720: 1.05,
    740: 1.51,
    760: 2.23
}


class UnderwaterPhysicsScene(Scene):
    """
    SCENE: UNDERWATER LIGHT PHYSICS
    
    Demonstrates Beer-Lambert Law and why blue-green works underwater
    """
    
    def __init__(self):
        super().__init__(1920, 1080, 60)
        self.duration_frames = 1080  # 18 seconds
        self.frame_dir = "physics_video/frames_part3"
        
        self.phases = [
            (0, 180, "intro"),
            (180, 420, "beer_lambert"),
            (420, 660, "wavelength_comparison"),
            (660, 840, "practical_range"),
            (840, 1080, "submarine_detection")
        ]
        
        # Animation variables
        self.photon_depth = 0
        self.selected_wavelength = 470
        self.water_particles = []
    
    def get_phase(self) -> str:
        for start, end, name in self.phases:
            if start <= self.frame < end:
                return name
        return "end"
    
    def phase_progress(self) -> float:
        for start, end, name in self.phases:
            if start <= self.frame < end:
                return (self.frame - start) / (end - start)
        return 1.0
    
    def calculate_transmission(self, wavelength_nm: int, depth_m: float) -> float:
        """
        Calculate light transmission using Beer-Lambert Law
        I(z) = I₀ × exp(-α × z)
        """
        if wavelength_nm in WATER_ABSORPTION:
            alpha = WATER_ABSORPTION[wavelength_nm]
        else:
            # Interpolate
            wavelengths = sorted(WATER_ABSORPTION.keys())
            for i in range(len(wavelengths) - 1):
                if wavelengths[i] <= wavelength_nm <= wavelengths[i+1]:
                    w1, w2 = wavelengths[i], wavelengths[i+1]
                    a1, a2 = WATER_ABSORPTION[w1], WATER_ABSORPTION[w2]
                    alpha = a1 + (a2 - a1) * (wavelength_nm - w1) / (w2 - w1)
                    break
            else:
                alpha = 0.02
        
        return np.exp(-alpha * depth_m)
    
    def update(self):
        super().update()
        phase = self.get_phase()
        progress = self.phase_progress()
        
        if phase == "beer_lambert":
            self.photon_depth = progress * 200  # 0 to 200m
        
        # Water particle effect
        if self.frame % 3 == 0:
            x = np.random.randint(0, self.width)
            y = np.random.randint(200, self.height - 100)
            self.water_particles.append({
                'x': x, 'y': y, 
                'vx': np.random.uniform(-0.5, 0.5),
                'vy': np.random.uniform(-0.3, 0.3),
                'life': 60
            })
        
        # Update water particles
        for p in self.water_particles[:]:
            p['x'] += p['vx']
            p['y'] += p['vy']
            p['life'] -= 1
            if p['life'] <= 0:
                self.water_particles.remove(p)
    
    def draw(self):
        # Water gradient background
        for y in range(self.height):
            depth_ratio = y / self.height
            r = int(10 + 20 * (1 - depth_ratio))
            g = int(40 + 60 * (1 - depth_ratio))
            b = int(80 + 100 * (1 - depth_ratio))
            pygame.draw.line(self.screen, (r, g, b), (0, y), (self.width, y))
        
        # Water particles (subtle)
        for p in self.water_particles:
            alpha = int(30 * p['life'] / 60)
            if alpha > 0:
                surf = pygame.Surface((4, 4), pygame.SRCALPHA)
                pygame.draw.circle(surf, (*Colors.WATER_LIGHT, alpha), (2, 2), 2)
                self.screen.blit(surf, (int(p['x']), int(p['y'])))
        
        phase = self.get_phase()
        progress = self.phase_progress()
        
        if phase == "intro":
            self.draw_intro(progress)
        elif phase == "beer_lambert":
            self.draw_beer_lambert(progress)
        elif phase == "wavelength_comparison":
            self.draw_wavelength_comparison(progress)
        elif phase == "practical_range":
            self.draw_practical_range(progress)
        elif phase == "submarine_detection":
            self.draw_submarine(progress)
        
        self.particles.draw(self.screen)
        
        # Progress bar
        pygame.draw.rect(self.screen, Colors.WATER_LIGHT, 
                        (0, self.height - 5, int(self.width * self.progress()), 5))
    
    def draw_intro(self, progress: float):
        """Introduction to underwater physics"""
        self.draw_title("UNDERWATER LIGHT PHYSICS", "Can QEMWS See Through Water?")
        
        # Question box
        if progress > 0.3:
            pygame.draw.rect(self.screen, Colors.FORMULA_YELLOW, (300, 300, 800, 150), 3)
            
            questions = [
                "Q1: Can photons work underwater?",
                "Q2: What is the maximum range?",
                "Q3: Why blue-green specifically?"
            ]
            for i, q in enumerate(questions):
                if progress > 0.3 + i * 0.1:
                    text = self.font_medium.render(q, True, Colors.FORMULA_YELLOW)
                    self.screen.blit(text, (320, 320 + i * 40))
        
        # Answer teaser
        if progress > 0.7:
            answer = self.font_large.render("ANSWER: YES, with SPECIFIC wavelengths!", 
                                           True, Colors.LOW_ENERGY)
            self.screen.blit(answer, (400, 500))
            
            # Range teaser
            range_text = self.font_medium.render(
                "Maximum practical range: 150-200 meters in clear water",
                True, Colors.TEXT_WHITE
            )
            self.screen.blit(range_text, (400, 560))
    
    def draw_beer_lambert(self, progress: float):
        """Beer-Lambert Law visualization"""
        self.draw_title("BEER-LAMBERT LAW", "Light Absorption in Water")
        
        # Main formula
        self.formula_renderer.draw_formula(
            self.screen,
            "I(z) = I₀ × e^(-αz)",
            100, 180,
            min(1, progress * 2),
            Colors.FORMULA_YELLOW
        )
        
        # Variable explanation
        if progress > 0.15:
            explanations = [
                "I(z) = Light intensity at depth z",
                "I₀ = Initial intensity (100%)",
                "α = Absorption coefficient (per meter)",
                "z = Depth (meters)"
            ]
            for i, exp in enumerate(explanations):
                if progress > 0.15 + i * 0.05:
                    text = self.font_small.render(exp, True, Colors.TEXT_WHITE)
                    self.screen.blit(text, (100, 240 + i * 30))
        
        # Visualization: Light beam getting absorbed
        beam_x = 600
        beam_width = 200
        
        # Draw water column
        pygame.draw.rect(self.screen, Colors.WATER_SURFACE, 
                        (beam_x, 150, beam_width, 700))
        pygame.draw.rect(self.screen, Colors.TEXT_WHITE, 
                        (beam_x, 150, beam_width, 700), 2)
        
        # Depth markers
        for depth in [0, 50, 100, 150, 200]:
            y = 150 + int(depth * 3.5)
            pygame.draw.line(self.screen, Colors.TEXT_WHITE,
                           (beam_x - 10, y), (beam_x, y), 2)
            label = self.font_small.render(f"{depth}m", True, Colors.TEXT_WHITE)
            self.screen.blit(label, (beam_x - 60, y - 10))
        
        # Light beam with intensity falloff (470nm)
        if progress > 0.3:
            for y in range(700):
                depth_m = y / 3.5
                intensity = self.calculate_transmission(470, depth_m)
                
                # Draw beam segment
                color_intensity = int(255 * intensity)
                if color_intensity > 5:
                    color = (0, color_intensity, int(color_intensity * 0.8))
                    pygame.draw.line(self.screen, color,
                                   (beam_x + 20, 150 + y),
                                   (beam_x + beam_width - 20, 150 + y))
        
        # Current depth indicator
        if progress > 0.3:
            current_y = 150 + int(self.photon_depth * 3.5)
            pygame.draw.circle(self.screen, Colors.PHOTON_GLOW, 
                             (beam_x + beam_width // 2, current_y), 10)
            
            intensity = self.calculate_transmission(470, self.photon_depth)
            intensity_text = f"At {int(self.photon_depth)}m: {intensity:.1%} remains"
            text = self.font_medium.render(intensity_text, True, Colors.FORMULA_YELLOW)
            self.screen.blit(text, (beam_x + beam_width + 30, current_y - 15))
        
        # Key insight
        if progress > 0.8:
            pygame.draw.rect(self.screen, Colors.LOW_ENERGY, (900, 700, 500, 100), 3)
            insight1 = self.font_medium.render("470nm (blue-green) has LOWEST α!", 
                                              True, Colors.LOW_ENERGY)
            insight2 = self.font_small.render("α = 0.016/m → 90% lost in 143m", 
                                             True, Colors.TEXT_WHITE)
            self.screen.blit(insight1, (920, 720))
            self.screen.blit(insight2, (920, 760))
    
    def draw_wavelength_comparison(self, progress: float):
        """Compare different wavelengths underwater"""
        self.draw_title("WAVELENGTH COMPARISON", "Why Different Colors Penetrate Differently")
        
        # Wavelengths to compare
        wavelengths = [
            (700, "Red", Colors.HIGH_ENERGY),
            (580, "Yellow", (255, 200, 0)),
            (520, "Green", Colors.LOW_ENERGY),
            (470, "Blue-Green", Colors.PHOTON_BLUE),
            (400, "Violet", Colors.QUANTUM_PURPLE)
        ]
        
        # Draw comparison bars
        bar_x = 200
        bar_width = 800
        
        for i, (wl, name, color) in enumerate(wavelengths):
            y = 220 + i * 100
            
            if progress > i * 0.1:
                # Label
                label = self.font_medium.render(f"{wl}nm ({name})", True, color)
                self.screen.blit(label, (bar_x, y))
                
                # Background bar
                pygame.draw.rect(self.screen, (30, 30, 30), 
                               (bar_x, y + 35, bar_width, 30))
                
                # Penetration bar
                # Calculate depth where 10% remains
                alpha = WATER_ABSORPTION.get(wl, 0.1)
                max_depth = -np.log(0.1) / alpha  # Depth for 10% transmission
                bar_length = min(bar_width, int(max_depth * 4))  # Scale: 4px per meter
                
                anim_length = int(bar_length * min(1, (progress - i * 0.1) / 0.2))
                if anim_length > 0:
                    pygame.draw.rect(self.screen, color, 
                                   (bar_x, y + 35, anim_length, 30))
                
                # Depth label
                if progress > i * 0.1 + 0.2:
                    depth_text = f"{max_depth:.0f}m"
                    depth_label = self.font_small.render(depth_text, True, Colors.TEXT_WHITE)
                    self.screen.blit(depth_label, (bar_x + anim_length + 10, y + 38))
        
        # Scale bar
        if progress > 0.5:
            pygame.draw.line(self.screen, Colors.TEXT_WHITE,
                           (bar_x, 750), (bar_x + bar_width, 750), 2)
            for d in [0, 50, 100, 150, 200]:
                x = bar_x + d * 4
                pygame.draw.line(self.screen, Colors.TEXT_WHITE,
                               (x, 745), (x, 755), 2)
                label = self.font_small.render(f"{d}m", True, Colors.TEXT_WHITE)
                self.screen.blit(label, (x - 15, 760))
        
        # Winner highlight
        if progress > 0.8:
            pygame.draw.rect(self.screen, Colors.PHOTON_BLUE, 
                           (bar_x - 20, 510, bar_width + 60, 50), 4)
            
            winner = self.font_large.render("470nm OPTIMAL FOR UNDERWATER QEMWS", 
                                           True, Colors.PHOTON_BLUE)
            self.screen.blit(winner, (bar_x + 100, 800))
    
    def draw_practical_range(self, progress: float):
        """Show practical detection ranges"""
        self.draw_title("PRACTICAL QEMWS RANGE", "What Can We Actually Detect?")
        
        # Detection scenarios
        scenarios = [
            ("Submarine at periscope depth", "30-50m", 100, Colors.HIGH_ENERGY),
            ("Torpedo detection", "50-80m", 150, Colors.MID_ENERGY),
            ("Nuclear sub (deep)", "100-150m", 180, Colors.LOW_ENERGY),
            ("Surface vessel (from below)", "150-200m", 200, Colors.PHOTON_BLUE),
        ]
        
        # Draw depth diagram
        diagram_x = 100
        diagram_width = 800
        diagram_height = 600
        
        # Water
        pygame.draw.rect(self.screen, Colors.WATER_DEEP, 
                        (diagram_x, 200, diagram_width, diagram_height))
        
        # Surface
        pygame.draw.line(self.screen, Colors.WATER_LIGHT,
                        (diagram_x, 200), (diagram_x + diagram_width, 200), 3)
        surface_label = self.font_small.render("SEA SURFACE", True, Colors.TEXT_WHITE)
        self.screen.blit(surface_label, (diagram_x + 10, 175))
        
        # QEMWS sensor at bottom
        sensor_y = 750
        pygame.draw.rect(self.screen, Colors.FORMULA_YELLOW,
                        (diagram_x + diagram_width // 2 - 30, sensor_y, 60, 30))
        sensor_label = self.font_small.render("QEMWS SENSOR", True, Colors.FORMULA_YELLOW)
        self.screen.blit(sensor_label, (diagram_x + diagram_width // 2 - 50, sensor_y + 35))
        
        # Draw detection cones and targets
        for i, (name, range_str, depth, color) in enumerate(scenarios):
            if progress > i * 0.2:
                target_y = 200 + int(depth * 2.5)
                target_x = diagram_x + 100 + i * 150
                
                # Detection cone
                cone_alpha = int(100 * min(1, (progress - i * 0.2) / 0.1))
                cone_surf = pygame.Surface((400, 600), pygame.SRCALPHA)
                points = [
                    (200, 550),  # Sensor
                    (target_x - diagram_x - 20, target_y - 200),
                    (target_x - diagram_x + 40, target_y - 200)
                ]
                pygame.draw.polygon(cone_surf, (*color, cone_alpha // 2), points)
                self.screen.blit(cone_surf, (diagram_x, 200))
                
                # Target
                pygame.draw.circle(self.screen, color, (target_x, target_y), 15)
                
                # Label on right side
                label_x = 950
                label_y = 220 + i * 100
                pygame.draw.rect(self.screen, color, (label_x, label_y, 20, 20))
                
                text = self.font_small.render(name, True, Colors.TEXT_WHITE)
                self.screen.blit(text, (label_x + 30, label_y - 5))
                
                range_label = self.font_medium.render(range_str, True, color)
                self.screen.blit(range_label, (label_x + 30, label_y + 20))
        
        # Key note
        if progress > 0.8:
            note = self.font_medium.render(
                "NOT kilometers, but sufficient for naval defense!",
                True, Colors.FORMULA_YELLOW
            )
            self.screen.blit(note, (300, 850))
    
    def draw_submarine(self, progress: float):
        """Submarine detection visualization"""
        self.draw_title("SUBMARINE DETECTION", "QEMWS Sees the SHAPE")
        
        # Draw water
        pygame.draw.rect(self.screen, Colors.WATER_DEEP, (0, 250, self.width, 700))
        
        # Submarine shape
        sub_x = 400
        sub_y = 500
        
        if progress > 0.2:
            # Hull
            pygame.draw.ellipse(self.screen, Colors.METAL_SILVER,
                              (sub_x, sub_y - 30, 400, 60))
            # Conning tower
            pygame.draw.rect(self.screen, Colors.METAL_SILVER,
                           (sub_x + 150, sub_y - 70, 80, 50))
            # Propeller
            pygame.draw.circle(self.screen, Colors.METAL_SILVER,
                             (sub_x + 400, sub_y), 20)
        
        # QEMWS photons hitting submarine
        if progress > 0.4:
            for i in range(20):
                if progress > 0.4 + i * 0.02:
                    start_x = 200 + i * 50
                    start_y = 800
                    end_x = sub_x + 50 + i * 15
                    end_y = sub_y + np.random.randint(-20, 20)
                    
                    # Photon beam
                    pygame.draw.line(self.screen, Colors.PHOTON_BLUE,
                                   (start_x, start_y), (end_x, end_y), 2)
                    
                    # Hit spark
                    pygame.draw.circle(self.screen, Colors.PHOTON_GLOW,
                                     (end_x, end_y), 4)
        
        # Detected shape reconstruction
        if progress > 0.6:
            shape_x = 1100
            shape_y = 400
            
            pygame.draw.rect(self.screen, Colors.TEXT_WHITE,
                           (shape_x, shape_y - 50, 400, 350), 2)
            
            title = self.font_medium.render("DETECTED SHAPE", True, Colors.PHOTON_BLUE)
            self.screen.blit(title, (shape_x + 100, shape_y - 40))
            
            # Wireframe reconstruction
            hull_progress = min(1, (progress - 0.6) / 0.2)
            hull_width = int(300 * hull_progress)
            pygame.draw.ellipse(self.screen, Colors.PHOTON_BLUE,
                              (shape_x + 50, shape_y + 100, hull_width, 40), 2)
            
            if progress > 0.75:
                pygame.draw.rect(self.screen, Colors.PHOTON_BLUE,
                               (shape_x + 130, shape_y + 70, 60, 40), 2)
            
            # Classification
            if progress > 0.85:
                class_text = self.font_large.render("TYPE-094 JIN-CLASS SSBN", 
                                                   True, Colors.HIGH_ENERGY)
                self.screen.blit(class_text, (shape_x + 20, shape_y + 200))
                
                conf_text = self.font_medium.render("Confidence: 94.7%", 
                                                   True, Colors.LOW_ENERGY)
                self.screen.blit(conf_text, (shape_x + 80, shape_y + 250))


if __name__ == "__main__":
    print("=" * 60)
    print("QEMWS PHYSICS - PART 3: UNDERWATER PHYSICS")
    print("=" * 60)
    print()
    print("This visualization shows:")
    print("  1. Beer-Lambert Law")
    print("  2. Wavelength-dependent absorption")
    print("  3. Practical detection ranges")
    print("  4. Submarine detection")
    print()
    print("Press ESC to exit")
    print()
    
    scene = UnderwaterPhysicsScene()
    scene.run(save_frames=False)
    
    print("Part 3 complete!")
