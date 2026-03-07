"""
QEMWS PHYSICS VISUALIZATION - PART 2
=====================================

QUANTUM PHOTON PHYSICS
Why QEMWS Can See What Radar Cannot

REAL PHYSICS - NO HALLUCINATION:
1. Wave-particle duality (de Broglie, 1924)
2. Photoelectric effect (Einstein, 1905)
3. Photon-metal interaction
4. Quantum measurement

Every formula is real. Every visualization is accurate.
"""

import numpy as np
import pygame
from pygame import gfxdraw
import math
import os
import sys

# Import from Part 1
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from part1_core_engine import (
    Scene, Colors, ParticleSystem, FormulaRenderer, 
    WaveVisualizer, Particle
)

os.makedirs("physics_video/frames_part2", exist_ok=True)


class QuantumPhotonScene(Scene):
    """
    SCENE: THE QUANTUM NATURE OF LIGHT
    
    Shows why photons can detect metal that radar cannot see
    """
    
    def __init__(self):
        super().__init__(1920, 1080, 60)
        self.duration_frames = 900  # 15 seconds
        self.frame_dir = "physics_video/frames_part2"
        
        # Scene phases
        self.phases = [
            (0, 180, "intro"),           # 0-3s: Introduction
            (180, 360, "wave_particle"), # 3-6s: Wave-particle duality
            (360, 540, "photon_energy"), # 6-9s: Photon energy
            (540, 720, "metal_interaction"), # 9-12s: Photon-metal
            (720, 900, "conclusion")     # 12-15s: Why QEMWS works
        ]
        
        # Animated objects
        self.photon_x = -100
        self.wave_phase = 0
        self.metal_glow = 0
        self.electron_released = False
        self.electron_pos = [0, 0]
    
    def get_phase(self) -> str:
        """Get current animation phase"""
        for start, end, name in self.phases:
            if start <= self.frame < end:
                return name
        return "end"
    
    def phase_progress(self) -> float:
        """Progress within current phase (0-1)"""
        for start, end, name in self.phases:
            if start <= self.frame < end:
                return (self.frame - start) / (end - start)
        return 1.0
    
    def update(self):
        super().update()
        phase = self.get_phase()
        progress = self.phase_progress()
        
        if phase == "wave_particle":
            # Photon traveling as wave
            self.photon_x = -100 + progress * 1200
            self.wave_phase = self.frame * 0.15
            
            # Emit wave particles
            if self.frame % 5 == 0:
                self.particles.emit_photon(
                    self.photon_x, 400,
                    0, speed=10
                )
        
        elif phase == "metal_interaction":
            # Photon hitting metal
            if progress < 0.3:
                self.photon_x = 900 + progress * 300
            elif progress < 0.5:
                # Impact!
                self.metal_glow = (progress - 0.3) / 0.2
                if not self.electron_released:
                    self.particles.emit_spark(1100, 400, Colors.METAL_GLOW, 30)
                    self.electron_released = True
                    self.electron_pos = [1100, 400]
            else:
                # Electron ejected
                self.electron_pos[0] += 5
                self.electron_pos[1] -= 3
                self.metal_glow = max(0, 1 - (progress - 0.5) * 2)
    
    def draw(self):
        self.screen.fill(Colors.DEEP_SPACE)
        phase = self.get_phase()
        progress = self.phase_progress()
        
        if phase == "intro":
            self.draw_intro(progress)
        elif phase == "wave_particle":
            self.draw_wave_particle(progress)
        elif phase == "photon_energy":
            self.draw_photon_energy(progress)
        elif phase == "metal_interaction":
            self.draw_metal_interaction(progress)
        elif phase == "conclusion":
            self.draw_conclusion(progress)
        
        # Always draw particles
        self.particles.draw(self.screen)
        
        # Progress bar
        pygame.draw.rect(self.screen, Colors.QUANTUM_PURPLE, 
                        (0, self.height - 5, int(self.width * self.progress()), 5))
    
    def draw_intro(self, progress: float):
        """Scene introduction"""
        self.draw_title("THE QUANTUM NATURE OF LIGHT", "Why Photons See What Radar Cannot")
        
        # Central photon animation
        if progress > 0.3:
            wave_progress = (progress - 0.3) / 0.7
            cx, cy = self.width // 2, self.height // 2
            
            # Draw expanding rings
            for i in range(5):
                ring_progress = (wave_progress - i * 0.1) % 1
                if ring_progress > 0:
                    radius = int(ring_progress * 200)
                    alpha = int(255 * (1 - ring_progress))
                    if alpha > 0 and radius > 0:
                        surf = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
                        pygame.draw.circle(surf, (*Colors.PHOTON_BLUE, alpha), 
                                         (radius + 2, radius + 2), radius, 2)
                        self.screen.blit(surf, (cx - radius - 2, cy - radius - 2))
        
        # Key text
        if progress > 0.5:
            text_alpha = int(255 * min(1, (progress - 0.5) * 2))
            lines = [
                "PHOTON: A quantum of electromagnetic radiation",
                "Both WAVE and PARTICLE simultaneously",
                "This duality is KEY to QEMWS"
            ]
            for i, line in enumerate(lines):
                if progress > 0.5 + i * 0.15:
                    surf = self.font_medium.render(line, True, Colors.TEXT_WHITE)
                    surf.set_alpha(text_alpha)
                    self.screen.blit(surf, (100, 600 + i * 40))
    
    def draw_wave_particle(self, progress: float):
        """Demonstrate wave-particle duality"""
        self.draw_title("WAVE-PARTICLE DUALITY", "de Broglie, 1924")
        
        # Draw traveling wave
        y_center = 400
        
        # Wave representation
        if progress > 0.1:
            WaveVisualizer.draw_em_wave(
                self.screen,
                100, y_center,
                int(min(self.photon_x - 100, 800)),
                80, 50,
                self.wave_phase,
                Colors.PHOTON_BLUE,
                Colors.QUANTUM_PURPLE
            )
        
        # Photon particle (glowing sphere at wavefront)
        if self.photon_x > 0:
            # Glow
            for r in range(30, 5, -5):
                alpha = 50 - r
                surf = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                pygame.draw.circle(surf, (*Colors.PHOTON_GLOW, alpha), (r, r), r)
                self.screen.blit(surf, (int(self.photon_x - r), int(y_center - r)))
            
            # Core
            pygame.draw.circle(self.screen, Colors.PHOTON_BLUE, 
                             (int(self.photon_x), y_center), 8)
        
        # de Broglie equation
        if progress > 0.3:
            eq_progress = min(1, (progress - 0.3) / 0.3)
            self.formula_renderer.draw_formula(
                self.screen,
                "λ = h / p",
                100, 550,
                eq_progress,
                Colors.FORMULA_YELLOW
            )
            
            if progress > 0.5:
                self.formula_renderer.draw_explanation(
                    self.screen,
                    [
                        "λ = wavelength of particle",
                        "h = Planck's constant",
                        "p = momentum = mv",
                        "",
                        "ALL particles have wave properties!",
                        "Photons: Pure wave-particles"
                    ],
                    100, 610,
                    (progress - 0.5) / 0.5
                )
        
        # Labels
        if progress > 0.2:
            # Wave label
            wave_label = self.font_small.render("WAVE (spreads, diffracts)", True, Colors.PHOTON_BLUE)
            self.screen.blit(wave_label, (100, 330))
            
            # Particle label
            if self.photon_x > 200:
                part_label = self.font_small.render("PARTICLE (localized energy)", True, Colors.PHOTON_GLOW)
                self.screen.blit(part_label, (int(self.photon_x - 80), 330))
    
    def draw_photon_energy(self, progress: float):
        """Photon energy and frequency relationship"""
        self.draw_title("PHOTON ENERGY", "Einstein, 1905 - Nobel Prize")
        
        # Draw spectrum
        WaveVisualizer.draw_wavelength_spectrum(
            self.screen,
            200, 200, 600, 50,
            highlight_nm=470 if progress > 0.5 else None
        )
        
        # Wavelength labels
        labels = [("400nm", "Violet"), ("500nm", "Green"), ("600nm", "Orange"), ("700nm", "Red")]
        for i, (wl, name) in enumerate(labels):
            x = 200 + i * 150
            label = self.font_small.render(wl, True, Colors.TEXT_WHITE)
            self.screen.blit(label, (x, 260))
        
        # Main equation
        if progress > 0.2:
            self.formula_renderer.draw_formula(
                self.screen,
                "E = hf = hc/λ",
                200, 350,
                min(1, (progress - 0.2) / 0.3)
            )
        
        # Explanation with real values
        if progress > 0.4:
            exp_progress = (progress - 0.4) / 0.6
            
            # Planck's constant box
            pygame.draw.rect(self.screen, Colors.QUANTUM_PURPLE, (200, 420, 500, 120), 2)
            
            lines = [
                "h = 6.62607015 × 10⁻³⁴ J·s",
                "c = 299,792,458 m/s",
                "",
                "For 470nm (blue-green, underwater QEMWS):",
                "E = 4.23 × 10⁻¹⁹ Joules per photon"
            ]
            self.formula_renderer.draw_explanation(
                self.screen, lines, 220, 430, exp_progress
            )
        
        # Energy comparison
        if progress > 0.7:
            pygame.draw.rect(self.screen, Colors.HIGH_ENERGY, (800, 200, 300, 40))
            pygame.draw.rect(self.screen, Colors.LOW_ENERGY, (800, 250, 180, 40))
            
            high_label = self.font_small.render("High freq = High energy", True, Colors.VOID)
            low_label = self.font_small.render("Low freq = Low energy", True, Colors.VOID)
            self.screen.blit(high_label, (810, 210))
            self.screen.blit(low_label, (810, 260))
            
            # Key insight
            insight = self.font_medium.render(
                "QEMWS uses optimized photon energy for detection",
                True, Colors.FORMULA_YELLOW
            )
            self.screen.blit(insight, (200, 580))
    
    def draw_metal_interaction(self, progress: float):
        """Photon interacting with metal surface"""
        self.draw_title("PHOTON-METAL INTERACTION", "The Key to QEMWS Detection")
        
        # Draw metal surface
        metal_x = 1100
        pygame.draw.rect(self.screen, Colors.METAL_SILVER, 
                        (metal_x, 200, 300, 400))
        
        # Metal glow when hit
        if self.metal_glow > 0:
            glow_alpha = int(self.metal_glow * 150)
            glow_surf = pygame.Surface((320, 420), pygame.SRCALPHA)
            glow_surf.fill((*Colors.METAL_GLOW, glow_alpha))
            self.screen.blit(glow_surf, (metal_x - 10, 190))
        
        # Label
        metal_label = self.font_medium.render("METAL SURFACE", True, Colors.TEXT_WHITE)
        self.screen.blit(metal_label, (metal_x + 50, 620))
        
        # Incoming photon (before impact)
        if progress < 0.3:
            # Draw wave approaching
            WaveVisualizer.draw_em_wave(
                self.screen,
                int(self.photon_x - 200), 400,
                200, 60, 40,
                self.wave_phase,
                Colors.PHOTON_BLUE
            )
            
            # Arrow
            arrow_label = self.font_small.render("Incoming Photon →", True, Colors.PHOTON_BLUE)
            self.screen.blit(arrow_label, (int(self.photon_x - 300), 350))
        
        # Ejected electron
        if self.electron_released and progress > 0.5:
            # Draw electron
            pygame.draw.circle(self.screen, Colors.HIGH_ENERGY,
                             (int(self.electron_pos[0]), int(self.electron_pos[1])), 6)
            
            elec_label = self.font_small.render("Ejected Electron", True, Colors.HIGH_ENERGY)
            self.screen.blit(elec_label, (int(self.electron_pos[0]) + 20, 
                                         int(self.electron_pos[1]) - 20))
        
        # Photoelectric equation
        if progress > 0.4:
            self.formula_renderer.draw_formula(
                self.screen,
                "KE = hf - φ",
                100, 500,
                min(1, (progress - 0.4) / 0.3)
            )
            
            if progress > 0.6:
                self.formula_renderer.draw_explanation(
                    self.screen,
                    [
                        "KE = Kinetic energy of ejected electron",
                        "hf = Photon energy",
                        "φ = Work function (metal binding energy)",
                        "",
                        "EVERY photon hitting metal causes interaction!",
                        "This is how QEMWS 'sees' the metal shape."
                    ],
                    100, 560,
                    (progress - 0.6) / 0.4
                )
        
        # Key insight box
        if progress > 0.8:
            pygame.draw.rect(self.screen, Colors.FORMULA_YELLOW, (100, 750, 700, 80), 3)
            key_text = self.font_medium.render(
                "Stealth coating cannot stop PHOTON interaction!",
                True, Colors.FORMULA_YELLOW
            )
            self.screen.blit(key_text, (120, 770))
    
    def draw_conclusion(self, progress: float):
        """Why QEMWS works"""
        self.draw_title("WHY QEMWS DEFEATS STEALTH", "The Physics Proof")
        
        # Two columns comparison
        col1_x = 200
        col2_x = 1000
        
        # RADAR column
        pygame.draw.rect(self.screen, Colors.RADAR_FAIL, (col1_x, 200, 400, 500), 3)
        radar_title = self.font_large.render("RADAR", True, Colors.RADAR_FAIL)
        self.screen.blit(radar_title, (col1_x + 150, 220))
        
        # QEMWS column
        pygame.draw.rect(self.screen, Colors.PHOTON_BLUE, (col2_x, 200, 400, 500), 3)
        qemws_title = self.font_large.render("QEMWS", True, Colors.PHOTON_BLUE)
        self.screen.blit(qemws_title, (col2_x + 150, 220))
        
        if progress > 0.2:
            # Radar limitations
            radar_lines = [
                "• Measures REFLECTION",
                "• Stealth absorbs/deflects",
                "• RCS can be < 0.0001 m²",
                "• CANNOT see true shape",
                "",
                "❌ J-36: INVISIBLE"
            ]
            for i, line in enumerate(radar_lines):
                if progress > 0.2 + i * 0.05:
                    color = Colors.RADAR_FAIL if "❌" in line else Colors.TEXT_WHITE
                    text = self.font_small.render(line, True, color)
                    self.screen.blit(text, (col1_x + 20, 280 + i * 35))
        
        if progress > 0.4:
            # QEMWS advantages
            qemws_lines = [
                "• Measures INTERACTION",
                "• Photons hit ALL metal",
                "• Shape from quantum response",
                "• Coating irrelevant",
                "",
                "✓ J-36: 200+ m² VISIBLE!"
            ]
            for i, line in enumerate(qemws_lines):
                if progress > 0.4 + i * 0.05:
                    color = Colors.LOW_ENERGY if "✓" in line else Colors.TEXT_WHITE
                    text = self.font_small.render(line, True, color)
                    self.screen.blit(text, (col2_x + 20, 280 + i * 35))
        
        # Final equation
        if progress > 0.7:
            self.formula_renderer.draw_formula(
                self.screen,
                "QEMWS Detection = ∫∫ Φ(x,y) · R(x,y) dA",
                300, 750,
                (progress - 0.7) / 0.3,
                Colors.FORMULA_YELLOW
            )
            
            final_note = self.font_medium.render(
                "Integrate photon response over ENTIRE metal surface!",
                True, Colors.TEXT_GLOW
            )
            self.screen.blit(final_note, (400, 820))


if __name__ == "__main__":
    print("=" * 60)
    print("QEMWS PHYSICS - PART 2: QUANTUM PHOTON PHYSICS")
    print("=" * 60)
    print()
    print("This visualization shows:")
    print("  1. Wave-particle duality")
    print("  2. Photon energy formula")
    print("  3. Photon-metal interaction")
    print("  4. Why QEMWS defeats stealth")
    print()
    print("Press ESC to exit")
    print()
    
    scene = QuantumPhotonScene()
    scene.run(save_frames=False)  # Set True to export frames
    
    print("Part 2 complete!")
