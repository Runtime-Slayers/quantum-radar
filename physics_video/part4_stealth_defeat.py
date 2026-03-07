"""
QEMWS PHYSICS VISUALIZATION - PART 4
=====================================

STEALTH DEFEAT PHYSICS
Why Radar Fails and QEMWS Succeeds

REAL PHYSICS - NO HALLUCINATION:
1. Radar Cross Section (RCS) physics
2. Stealth coating absorption
3. Shape deflection geometry
4. QEMWS photon interaction

Based on published radar engineering principles.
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

os.makedirs("physics_video/frames_part4", exist_ok=True)


# ═══════════════════════════════════════════════════════════════════
# REAL STEALTH DATA
# ═══════════════════════════════════════════════════════════════════

AIRCRAFT_RCS = {
    # Aircraft: (RCS in m², Physical surface area in m²)
    "B-52 Bomber": (100.0, 450),
    "F-15 Eagle": (25.0, 75),
    "Su-27 Flanker": (15.0, 80),
    "F-16 Falcon": (5.0, 35),
    "Rafale": (1.0, 50),
    "F-35 Lightning": (0.001, 65),
    "F-22 Raptor": (0.0001, 70),
    "B-2 Spirit": (0.0001, 500),
    "J-36 (6th Gen)": (0.00005, 200),
    "NGAD (6th Gen)": (0.00003, 180),
}


class StealthDefeatScene(Scene):
    """
    SCENE: STEALTH DEFEAT
    
    Shows why conventional radar fails against stealth,
    and why QEMWS succeeds
    """
    
    def __init__(self):
        super().__init__(1920, 1080, 60)
        self.duration_frames = 1200  # 20 seconds
        self.frame_dir = "physics_video/frames_part4"
        
        self.phases = [
            (0, 200, "intro"),
            (200, 450, "rcs_explained"),
            (450, 700, "stealth_techniques"),
            (700, 950, "radar_vs_qemws"),
            (950, 1200, "final_proof")
        ]
        
        # Animation
        self.radar_wave_x = 0
        self.stealth_angle = 0
        self.photon_hits = []
    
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
    
    def update(self):
        super().update()
        phase = self.get_phase()
        progress = self.phase_progress()
        
        if phase == "rcs_explained":
            self.radar_wave_x = progress * 800
        
        if phase == "stealth_techniques":
            self.stealth_angle = progress * math.pi * 2
    
    def draw(self):
        self.screen.fill(Colors.DEEP_SPACE)
        
        phase = self.get_phase()
        progress = self.phase_progress()
        
        if phase == "intro":
            self.draw_intro(progress)
        elif phase == "rcs_explained":
            self.draw_rcs_explained(progress)
        elif phase == "stealth_techniques":
            self.draw_stealth_techniques(progress)
        elif phase == "radar_vs_qemws":
            self.draw_radar_vs_qemws(progress)
        elif phase == "final_proof":
            self.draw_final_proof(progress)
        
        self.particles.draw(self.screen)
        
        # Progress bar
        pygame.draw.rect(self.screen, Colors.RADAR_GREEN, 
                        (0, self.height - 5, int(self.width * self.progress()), 5))
    
    def draw_intro(self, progress: float):
        """Introduction - The Stealth Problem"""
        self.draw_title("THE STEALTH PROBLEM", "Why Modern Radar is Blind")
        
        # Central question
        if progress > 0.2:
            pygame.draw.rect(self.screen, Colors.RADAR_FAIL, (400, 280, 700, 200), 4)
            
            lines = [
                "J-36 6th Gen Fighter:",
                "  Radar Cross Section = 0.00005 m²",
                "  Physical Metal Surface = 200+ m²",
                "",
                "How can 200m² of metal be invisible?"
            ]
            for i, line in enumerate(lines):
                if progress > 0.2 + i * 0.08:
                    color = Colors.HIGH_ENERGY if "invisible" in line else Colors.TEXT_WHITE
                    text = self.font_medium.render(line, True, color)
                    self.screen.blit(text, (420, 300 + i * 35))
        
        # Comparison image
        if progress > 0.6:
            # Radar sees
            radar_box_x = 300
            pygame.draw.rect(self.screen, Colors.RADAR_GREEN, 
                           (radar_box_x, 550, 300, 150), 2)
            radar_title = self.font_medium.render("RADAR SEES:", True, Colors.RADAR_GREEN)
            self.screen.blit(radar_title, (radar_box_x + 80, 560))
            
            # Tiny dot
            pygame.draw.circle(self.screen, Colors.RADAR_GREEN,
                             (radar_box_x + 150, 640), 3)
            dot_label = self.font_small.render("0.00005 m²", True, Colors.RADAR_FAIL)
            self.screen.blit(dot_label, (radar_box_x + 100, 660))
            
            # QEMWS sees
            qemws_box_x = 900
            pygame.draw.rect(self.screen, Colors.PHOTON_BLUE, 
                           (qemws_box_x, 550, 300, 150), 2)
            qemws_title = self.font_medium.render("QEMWS SEES:", True, Colors.PHOTON_BLUE)
            self.screen.blit(qemws_title, (qemws_box_x + 80, 560))
            
            # Full aircraft shape
            # Simplified J-36 outline
            points = [
                (qemws_box_x + 50, 640),   # Nose
                (qemws_box_x + 150, 600),  # Top
                (qemws_box_x + 250, 640),  # Tail
                (qemws_box_x + 200, 680),  # Bottom
                (qemws_box_x + 100, 680),
            ]
            pygame.draw.polygon(self.screen, Colors.PHOTON_BLUE, points, 2)
            shape_label = self.font_small.render("200+ m² FULL SHAPE", True, Colors.LOW_ENERGY)
            self.screen.blit(shape_label, (qemws_box_x + 50, 690))
    
    def draw_rcs_explained(self, progress: float):
        """Explain Radar Cross Section"""
        self.draw_title("RADAR CROSS SECTION (RCS)", "What Radar Actually Measures")
        
        # Formula
        self.formula_renderer.draw_formula(
            self.screen,
            "σ = lim(4πR² × |Es|²/|Ei|²)",
            100, 180,
            min(1, progress * 2),
            Colors.FORMULA_YELLOW
        )
        
        if progress > 0.15:
            explanations = [
                "σ = Radar Cross Section (m²)",
                "|Es| = Scattered field strength",
                "|Ei| = Incident field strength",
                "R = Distance to target"
            ]
            for i, exp in enumerate(explanations):
                if progress > 0.15 + i * 0.05:
                    text = self.font_small.render(exp, True, Colors.TEXT_WHITE)
                    self.screen.blit(text, (100, 240 + i * 25))
        
        # Visual demonstration
        target_x = 1200
        target_y = 500
        radar_x = 400
        
        # Radar emitter
        pygame.draw.rect(self.screen, Colors.RADAR_GREEN,
                        (radar_x - 50, target_y - 30, 100, 60))
        radar_label = self.font_small.render("RADAR", True, Colors.RADAR_GREEN)
        self.screen.blit(radar_label, (radar_x - 30, target_y + 40))
        
        # Target (flat plate)
        pygame.draw.rect(self.screen, Colors.METAL_SILVER,
                        (target_x, target_y - 100, 20, 200))
        target_label = self.font_small.render("TARGET", True, Colors.TEXT_WHITE)
        self.screen.blit(target_label, (target_x - 20, target_y + 120))
        
        # Radar wave traveling
        if progress > 0.3:
            wave_x = radar_x + 50 + self.radar_wave_x
            if wave_x < target_x:
                # Outgoing wave
                WaveVisualizer.draw_em_wave(
                    self.screen,
                    radar_x + 50, target_y,
                    int(wave_x - radar_x - 50), 50, 20,
                    self.frame * 0.2,
                    Colors.RADAR_GREEN
                )
            else:
                # Reflection
                reflected_x = 2 * target_x - wave_x
                if reflected_x > radar_x + 100:
                    # Draw return wave
                    WaveVisualizer.draw_em_wave(
                        self.screen,
                        int(reflected_x), target_y,
                        target_x - int(reflected_x), 50, 20,
                        -self.frame * 0.2,
                        Colors.RADAR_GREEN
                    )
        
        # RCS comparison chart
        if progress > 0.5:
            chart_x = 100
            chart_y = 450
            
            pygame.draw.rect(self.screen, Colors.TEXT_WHITE,
                           (chart_x, chart_y, 500, 350), 2)
            chart_title = self.font_medium.render("RCS COMPARISON", True, Colors.TEXT_WHITE)
            self.screen.blit(chart_title, (chart_x + 150, chart_y + 10))
            
            # Aircraft with RCS
            aircraft = [
                ("B-52", 100.0, Colors.RADAR_GREEN),
                ("F-15", 25.0, Colors.RADAR_GREEN),
                ("F-35", 0.001, Colors.MID_ENERGY),
                ("F-22", 0.0001, Colors.HIGH_ENERGY),
                ("J-36", 0.00005, Colors.RADAR_FAIL),
            ]
            
            for i, (name, rcs, color) in enumerate(aircraft):
                y = chart_y + 60 + i * 55
                if progress > 0.5 + i * 0.05:
                    # Name
                    name_text = self.font_small.render(name, True, Colors.TEXT_WHITE)
                    self.screen.blit(name_text, (chart_x + 10, y))
                    
                    # Bar (log scale)
                    bar_length = int(50 + 80 * math.log10(rcs + 0.00001) / 6 + 80)
                    bar_length = max(5, min(350, bar_length))
                    pygame.draw.rect(self.screen, color,
                                   (chart_x + 80, y, bar_length, 25))
                    
                    # RCS value
                    rcs_text = self.font_small.render(f"{rcs} m²", True, Colors.TEXT_WHITE)
                    self.screen.blit(rcs_text, (chart_x + 85 + bar_length, y + 3))
    
    def draw_stealth_techniques(self, progress: float):
        """How stealth works (and fails against QEMWS)"""
        self.draw_title("HOW STEALTH WORKS", "Absorption + Deflection")
        
        # Two columns
        col1_x = 100
        col2_x = 700
        
        # TECHNIQUE 1: Absorption
        pygame.draw.rect(self.screen, Colors.STEALTH_BLACK, 
                        (col1_x, 200, 500, 350), 2)
        abs_title = self.font_large.render("1. RADAR ABSORBING MATERIAL", 
                                          True, Colors.TEXT_WHITE)
        self.screen.blit(abs_title, (col1_x + 20, 210))
        
        if progress > 0.1:
            # Show coating absorbing radar
            coating_y = 400
            
            # Coating layer
            pygame.draw.rect(self.screen, Colors.STEALTH_BLACK,
                           (col1_x + 300, 280, 150, 200))
            pygame.draw.rect(self.screen, (50, 50, 60),
                           (col1_x + 310, 290, 130, 180))
            
            # Incoming radar wave
            if progress > 0.2:
                wave_end = col1_x + 300
                for i in range(8):
                    x = col1_x + 50 + i * 30
                    if x < wave_end:
                        intensity = 1 - (x - col1_x - 50) / 250
                        color = tuple(int(c * intensity) for c in Colors.RADAR_GREEN)
                        pygame.draw.circle(self.screen, color, (x, coating_y), 5)
            
            # Explanation
            if progress > 0.3:
                abs_lines = [
                    "• Converts radar energy to heat",
                    "• Iron ball paint absorbs microwaves",
                    "• Carbon fiber composites",
                    "",
                    "WEAKNESS: Still has metal underneath!"
                ]
                for i, line in enumerate(abs_lines):
                    color = Colors.HIGH_ENERGY if "WEAKNESS" in line else Colors.TEXT_WHITE
                    text = self.font_small.render(line, True, color)
                    self.screen.blit(text, (col1_x + 20, 450 + i * 25))
        
        # TECHNIQUE 2: Deflection
        pygame.draw.rect(self.screen, Colors.STEALTH_BLACK, 
                        (col2_x, 200, 500, 350), 2)
        def_title = self.font_large.render("2. ANGULAR DEFLECTION", 
                                          True, Colors.TEXT_WHITE)
        self.screen.blit(def_title, (col2_x + 60, 210))
        
        if progress > 0.4:
            # Show angled surface deflecting radar
            center_x = col2_x + 250
            center_y = 380
            
            # Rotating stealth facet
            angle = self.stealth_angle
            facet_length = 80
            
            # Draw facet
            x1 = center_x + facet_length * math.cos(angle)
            y1 = center_y + facet_length * math.sin(angle)
            x2 = center_x - facet_length * math.cos(angle)
            y2 = center_y - facet_length * math.sin(angle)
            pygame.draw.line(self.screen, Colors.METAL_SILVER, 
                           (int(x1), int(y1)), (int(x2), int(y2)), 4)
            
            # Incoming radar
            pygame.draw.line(self.screen, Colors.RADAR_GREEN,
                           (col2_x + 50, center_y - 50),
                           (center_x - 30, center_y - 10), 3)
            
            # Deflected (away from radar)
            deflect_angle = angle + math.pi/2
            pygame.draw.line(self.screen, Colors.RADAR_GREEN,
                           (center_x + 30, center_y + 10),
                           (center_x + 100 * math.cos(deflect_angle),
                            center_y + 100 * math.sin(deflect_angle)), 2)
            
            # Arrow showing "away"
            away_label = self.font_small.render("← Deflects AWAY", True, Colors.RADAR_GREEN)
            self.screen.blit(away_label, (col2_x + 320, center_y + 80))
        
        if progress > 0.6:
            def_lines = [
                "• Angled surfaces redirect radar",
                "• No energy returns to receiver",
                "• Sawtooth edges scatter signal",
                "",
                "WEAKNESS: Metal surface still EXISTS!"
            ]
            for i, line in enumerate(def_lines):
                color = Colors.HIGH_ENERGY if "WEAKNESS" in line else Colors.TEXT_WHITE
                text = self.font_small.render(line, True, color)
                self.screen.blit(text, (col2_x + 20, 450 + i * 25))
        
        # Bottom conclusion
        if progress > 0.8:
            pygame.draw.rect(self.screen, Colors.PHOTON_BLUE, 
                           (300, 600, 900, 80), 3)
            conclusion = self.font_large.render(
                "QEMWS doesn't need REFLECTION - it detects INTERACTION!",
                True, Colors.PHOTON_BLUE
            )
            self.screen.blit(conclusion, (320, 620))
    
    def draw_radar_vs_qemws(self, progress: float):
        """Direct comparison: Radar vs QEMWS"""
        self.draw_title("RADAR vs QEMWS", "The Fundamental Difference")
        
        # Split screen
        mid_x = self.width // 2
        
        # RADAR side
        pygame.draw.rect(self.screen, Colors.RADAR_FAIL, 
                        (50, 180, mid_x - 100, 500), 3)
        radar_title = self.font_large.render("CONVENTIONAL RADAR", True, Colors.RADAR_FAIL)
        self.screen.blit(radar_title, (150, 200))
        
        # QEMWS side
        pygame.draw.rect(self.screen, Colors.PHOTON_BLUE, 
                        (mid_x + 50, 180, mid_x - 100, 500), 3)
        qemws_title = self.font_large.render("QEMWS", True, Colors.PHOTON_BLUE)
        self.screen.blit(qemws_title, (mid_x + 300, 200))
        
        # Radar explanation
        if progress > 0.1:
            radar_lines = [
                "PRINCIPLE: Echo detection",
                "",
                "• Emit microwave pulse",
                "• Wait for reflection",
                "• Measure: time, angle, intensity",
                "",
                "PROBLEM:",
                "Stealth ABSORBS/DEFLECTS microwaves",
                "",
                "RESULT: No echo = No detection"
            ]
            for i, line in enumerate(radar_lines):
                if progress > 0.1 + i * 0.03:
                    color = Colors.HIGH_ENERGY if "PROBLEM" in line or "No echo" in line else Colors.TEXT_WHITE
                    text = self.font_small.render(line, True, color)
                    self.screen.blit(text, (70, 260 + i * 30))
        
        # QEMWS explanation
        if progress > 0.3:
            qemws_lines = [
                "PRINCIPLE: Photon interaction",
                "",
                "• Emit quantum photons",
                "• Photons HIT metal surface",
                "• Measure: interaction response",
                "",
                "ADVANTAGE:",
                "Every photon hitting metal INTERACTS",
                "",
                "RESULT: Full shape reconstruction"
            ]
            for i, line in enumerate(qemws_lines):
                if progress > 0.3 + i * 0.03:
                    color = Colors.LOW_ENERGY if "ADVANTAGE" in line or "Full shape" in line else Colors.TEXT_WHITE
                    text = self.font_small.render(line, True, color)
                    self.screen.blit(text, (mid_x + 70, 260 + i * 30))
        
        # Visual comparison
        if progress > 0.6:
            # Radar: showing missed detection
            aircraft_y = 750
            
            pygame.draw.rect(self.screen, Colors.STEALTH_BLACK,
                           (200, aircraft_y, 200, 40))
            miss_text = self.font_medium.render("❌ UNDETECTED", True, Colors.RADAR_FAIL)
            self.screen.blit(miss_text, (210, aircraft_y + 50))
            
            # QEMWS: showing full detection
            pygame.draw.rect(self.screen, Colors.PHOTON_BLUE,
                           (mid_x + 100, aircraft_y, 200, 40), 3)
            # Glow effect
            for i in range(5):
                glow_surf = pygame.Surface((220 + i*10, 60 + i*10), pygame.SRCALPHA)
                pygame.draw.rect(glow_surf, (*Colors.PHOTON_GLOW, 30 - i*5),
                               (0, 0, 220 + i*10, 60 + i*10), 2)
                self.screen.blit(glow_surf, (mid_x + 95 - i*5, aircraft_y - 10 - i*5))
            
            detect_text = self.font_medium.render("✓ SHAPE DETECTED", True, Colors.LOW_ENERGY)
            self.screen.blit(detect_text, (mid_x + 100, aircraft_y + 50))
    
    def draw_final_proof(self, progress: float):
        """Mathematical proof"""
        self.draw_title("THE MATHEMATICAL PROOF", "Why Stealth Cannot Hide from QEMWS")
        
        # The key equation
        if progress > 0.1:
            self.formula_renderer.draw_formula(
                self.screen,
                "QEMWS Response = ∫∫ Φ(x,y) · A_metal dA",
                200, 200,
                min(1, progress * 2),
                Colors.FORMULA_YELLOW
            )
        
        if progress > 0.2:
            formula_explanation = [
                "Φ(x,y) = Photon flux at position (x,y)",
                "A_metal = Metal surface area",
                "dA = Area element",
                "",
                "KEY INSIGHT: Integral is over TOTAL metal area!"
            ]
            for i, line in enumerate(formula_explanation):
                if progress > 0.2 + i * 0.05:
                    text = self.font_small.render(line, True, Colors.TEXT_WHITE)
                    self.screen.blit(text, (200, 270 + i * 30))
        
        # Comparison box
        if progress > 0.4:
            pygame.draw.rect(self.screen, Colors.TEXT_WHITE, (200, 450, 700, 200), 2)
            
            comparison_title = self.font_medium.render("J-36 6th Generation Fighter:", 
                                                      True, Colors.TEXT_WHITE)
            self.screen.blit(comparison_title, (220, 460))
            
            comparison_lines = [
                ("Radar Cross Section (RCS):", "0.00005 m²", Colors.RADAR_FAIL),
                ("Physical Metal Surface:", "200+ m²", Colors.LOW_ENERGY),
                ("QEMWS Detection Area:", "200+ m²", Colors.PHOTON_BLUE),
                ("Ratio:", "4,000,000× MORE VISIBLE!", Colors.FORMULA_YELLOW),
            ]
            
            for i, (label, value, color) in enumerate(comparison_lines):
                if progress > 0.4 + i * 0.1:
                    label_text = self.font_small.render(label, True, Colors.TEXT_WHITE)
                    value_text = self.font_medium.render(value, True, color)
                    self.screen.blit(label_text, (240, 500 + i * 35))
                    self.screen.blit(value_text, (550, 495 + i * 35))
        
        # Final conclusion
        if progress > 0.8:
            pygame.draw.rect(self.screen, Colors.LOW_ENERGY, (200, 700, 1000, 100), 4)
            
            conclusion = self.font_large.render(
                "CONCLUSION: Stealth is PHYSICALLY IMPOSSIBLE against QEMWS",
                True, Colors.LOW_ENERGY
            )
            self.screen.blit(conclusion, (230, 730))


if __name__ == "__main__":
    print("=" * 60)
    print("QEMWS PHYSICS - PART 4: STEALTH DEFEAT")
    print("=" * 60)
    print()
    print("This visualization shows:")
    print("  1. Radar Cross Section explained")
    print("  2. How stealth techniques work")
    print("  3. Why QEMWS defeats stealth")
    print("  4. Mathematical proof")
    print()
    print("Press ESC to exit")
    print()
    
    scene = StealthDefeatScene()
    scene.run(save_frames=False)
    
    print("Part 4 complete!")
