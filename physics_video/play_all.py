"""
QEMWS PHYSICS VIDEO - COMPLETE MASTER
======================================

Combines all parts into one dramatic physics documentary

Run this file to see the complete QEMWS physics explanation.

Parts:
1. Core Engine (particles, formulas, effects)
2. Quantum Photon Physics
3. Underwater Physics (Beer-Lambert)
4. Stealth Defeat Physics

Total Duration: ~60 seconds per part = ~4 minutes total
"""

import pygame
import os
import sys
import subprocess

def print_header():
    print()
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 68 + "║")
    print("║" + "    QEMWS PHYSICS VISUALIZATION - CINEMATIC DOCUMENTARY".center(68) + "║")
    print("║" + " " * 68 + "║")
    print("║" + "    'See the Physics, Understand the Truth'".center(68) + "║")
    print("║" + " " * 68 + "║")
    print("╚" + "═" * 68 + "╝")
    print()

def main_menu():
    print_header()
    
    print("  ┌─────────────────────────────────────────────────────────────┐")
    print("  │  VISUAL PHYSICS EXPLANATIONS                               │")
    print("  │  Every formula is REAL. Every visualization is ACCURATE.   │")
    print("  └─────────────────────────────────────────────────────────────┘")
    print()
    print("  [1] ▶ PART 1: Core Engine Test")
    print("        Particle effects, wave visualization, spectrum display")
    print()
    print("  [2] ▶ PART 2: QUANTUM PHOTON PHYSICS")
    print("        Wave-particle duality, photon energy E=hf=hc/λ")
    print("        Photoelectric effect, why photons detect metal")
    print()
    print("  [3] ▶ PART 3: UNDERWATER PHYSICS")
    print("        Beer-Lambert Law: I(z) = I₀·e^(-αz)")
    print("        Why blue-green (470nm) penetrates best")
    print("        Practical detection ranges: 150-200m")
    print()
    print("  [4] ▶ PART 4: STEALTH DEFEAT PHYSICS")
    print("        Radar Cross Section (RCS) explained")
    print("        How stealth works (and fails against QEMWS)")
    print("        Mathematical proof: 4,000,000× more visible!")
    print()
    print("  [A] ▶ PLAY ALL PARTS SEQUENTIALLY")
    print()
    print("  [E] ▶ EXPORT ALL FRAMES (for video editing)")
    print("        Creates PNG frames in physics_video/frames_*/")
    print()
    print("  [Q] ▶ Quit")
    print()
    
    return input("  Select option: ").strip().upper()

def run_part(part_num: int, export: bool = False):
    """Run a specific part"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    parts = {
        1: "part1_core_engine.py",
        2: "part2_quantum_photon.py",
        3: "part3_underwater_physics.py",
        4: "part4_stealth_defeat.py"
    }
    
    if part_num not in parts:
        print(f"  Invalid part number: {part_num}")
        return
    
    script = os.path.join(base_dir, parts[part_num])
    
    if not os.path.exists(script):
        print(f"  ❌ File not found: {script}")
        return
    
    print()
    print(f"  ▶ Running Part {part_num}...")
    print("    Press ESC to exit visualization")
    print()
    
    subprocess.run([sys.executable, script])

def export_all():
    """Export all parts as frame sequences"""
    print()
    print("  ═══════════════════════════════════════════════════════════════")
    print("  FRAME EXPORT MODE")
    print("  ═══════════════════════════════════════════════════════════════")
    print()
    print("  This will export PNG frames for each part.")
    print("  You can then combine them into a video using:")
    print()
    print("    ffmpeg -framerate 60 -i frame_%05d.png -c:v libx264 output.mp4")
    print()
    print("  Or import into video editing software (DaVinci Resolve, etc.)")
    print()
    
    confirm = input("  Proceed with export? (Y/N): ").strip().upper()
    if confirm != 'Y':
        return
    
    # Modify each script to export frames
    # (Would need to edit the scripts or pass a command-line argument)
    print()
    print("  To export frames, edit each part*.py file and set:")
    print("    scene.run(save_frames=True)")
    print()
    print("  Then run each part individually.")
    print()

def main():
    while True:
        choice = main_menu()
        
        if choice == '1':
            run_part(1)
        elif choice == '2':
            run_part(2)
        elif choice == '3':
            run_part(3)
        elif choice == '4':
            run_part(4)
        elif choice == 'A':
            print("\n  ▶ Playing all parts sequentially...")
            for i in range(1, 5):
                run_part(i)
        elif choice == 'E':
            export_all()
        elif choice == 'Q':
            print()
            print("  Thank you for exploring QEMWS Physics!")
            print("  'Every formula is real. Every proof is valid.'")
            print()
            break
        else:
            print("  Invalid choice. Please try again.")
        
        input("\n  Press Enter to continue...")

if __name__ == "__main__":
    main()
