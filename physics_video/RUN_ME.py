"""
QEMWS PHYSICS VIDEO - QUICK START
==================================

Run this file to install dependencies and launch the visualization menu.

Usage:
    python RUN_ME.py
"""

import subprocess
import sys
import os

def install_pygame():
    """Install pygame if not present"""
    try:
        import pygame
        print("✓ pygame is already installed")
        return True
    except ImportError:
        print("Installing pygame...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pygame"])
        print("✓ pygame installed successfully")
        return True

def main():
    print()
    print("╔═══════════════════════════════════════════════════════════════════╗")
    print("║                                                                   ║")
    print("║      QEMWS PHYSICS VISUALIZATION - DRAMATIC DOCUMENTARY          ║")
    print("║                                                                   ║")
    print("║      'Real Physics. Visual Proofs. Zero Hallucination.'          ║")
    print("║                                                                   ║")
    print("╚═══════════════════════════════════════════════════════════════════╝")
    print()
    
    # Install pygame
    print("[1/2] Checking dependencies...")
    install_pygame()
    
    # Run the menu
    print()
    print("[2/2] Launching visualization menu...")
    print()
    print("═" * 70)
    
    # Get the directory of this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    menu_script = os.path.join(script_dir, "play_all.py")
    
    if os.path.exists(menu_script):
        subprocess.run([sys.executable, menu_script])
    else:
        print("Menu not found. Running individual parts...")
        print()
        print("Available visualizations:")
        print()
        
        parts = [
            ("part1_core_engine.py", "Core Physics Engine Demo"),
            ("part2_quantum_photon.py", "Quantum Photon Physics"),
            ("part3_underwater_physics.py", "Underwater Physics (Beer-Lambert)"),
            ("part4_stealth_defeat.py", "Stealth Defeat Physics"),
            ("part5_land_domain.py", "Land Domain Detection"),
            ("part6_maritime_indranet.py", "Maritime & INDRANET"),
            ("part7_complete_compilation.py", "Complete Video Compilation"),
        ]
        
        for filename, description in parts:
            filepath = os.path.join(script_dir, filename)
            if os.path.exists(filepath):
                print(f"  ✓ {filename}: {description}")
            else:
                print(f"  ✗ {filename}: NOT FOUND")
        
        print()
        print("Run individual parts with:")
        print(f"  python {script_dir}\\<filename>")

if __name__ == "__main__":
    main()
