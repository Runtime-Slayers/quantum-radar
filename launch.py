"""
QEMWS Visualization Launcher
============================
Complete launcher for all QEMWS visualizations, demos, and CAD tools.

★★★ INDIA DEFENSE NETWORK EDITION ★★★
- 6TH/7TH GEN FIGHTER DETECTION: J-36, NGAD, Tempest (defeats all stealth)
- INDRANET: India's Quantum Defense Network with QKD
- UNDERWATER BORDER SECURITY: Maritime border protection
- DEFENSENET AI: Formation detection and engagement coordination
"""

import subprocess
import sys
import os

def main():
    print("\n" + "="*70)
    print("  QEMWS - QUANTUM ELECTROMAGNETIC METAMATERIAL WARFARE SYSTEM")
    print("  'See the SHAPE, Not the Blip'")
    print("  ★ INDIA DEFENSE NETWORK EDITION ★")
    print("="*70)
    print("\n" + "-"*70)
    print("  ★★★ INDIA STRATEGIC SYSTEMS (NEW!)")
    print("-"*70)
    print("")
    print("  [E] ★★★ 6TH/7TH GEN FIGHTER DETECTION")
    print("      - J-36 (China), NGAD (USA), Tempest, FCAS, MiG-41")
    print("      - DEFEATS ALL STEALTH: See 200m² metal, not 0.00005m² RCS")
    print("      - Why conventional radar CANNOT detect, but QEMWS CAN")
    print("")
    print("  [F] ★★★ INDRANET - INDIA QUANTUM DEFENSE NETWORK")
    print("      - Covert quantum-secured network across all platforms")
    print("      - Tejas, Rafale, Su-30MKI, INS Vikrant, INS Arihant")
    print("      - QKD (Quantum Key Distribution) - unhackable")
    print("")
    print("  [G] ★★★ UNDERWATER PHYSICS ANALYSIS")
    print("      - Can photons work underwater? Scientific answer")
    print("      - Beer-Lambert law, blue-green wavelengths")
    print("      - Range: 150-200m (not km, but sufficient for subs)")
    print("")
    print("  [H] ★★★ MARITIME BORDER SECURITY")
    print("      - Vishakhapatnam Command (Eastern Naval Command)")
    print("      - Underwater QEMWS sensor network")
    print("      - Submarine detection: Type-094, Type-093, Agosta")
    print("")
    print("  [I] ★★★ DEFENSENET AI - FORMATION DETECTION")
    print("      - Recognizes enemy formations (Finger Four, Wall, Swarm)")
    print("      - Recommends counter-tactics")
    print("      - Coordinates multi-platform engagement")
    print("")
    print("-"*70)
    print("  ★ INTERACTIVE 3D VISUALIZATIONS")
    print("-"*70)
    print("")
    print("  [1] ★ QEMWS MILITARY VEHICLE")
    print("      - Full 8x8 TEL truck with all systems")
    print("")
    print("  [2] ★★ UNIFIED SENSOR DASHBOARD")
    print("      - Real-time radar + 3D shape reconstruction")
    print("")
    print("  [3] ★★★ MULTI-DOMAIN COMMAND CENTER")
    print("      - LAND + MARITIME domains in split screen")
    print("  [4] S-400 Class Air Defense Demo")
    print("  [5] Full Simulation Video Demo")
    print("  [6] Live Radar Track Display")
    print("")
    print("-"*70)
    print("  ★ ADVANCED DETECTION MODULES")
    print("-"*70)
    print("")
    print("  [7] Shape-Threat Pipeline Demo")
    print("  [8] Hypersonic Tracking Demo")
    print("  [9] Land Domain Detection Demo")
    print("  [A] Maritime Domain Detection Demo")
    print("  [B] Coastal Defense System Demo")
    print("")
    print("-"*70)
    print("  UTILITIES & EXPORT")
    print("-"*70)
    print("")
    print("  [C] Generate 3D CAD Models")
    print("  [D] Generate SVG Diagrams")
    print("  [T] Run All Tests")
    print("")
    print("  [Q] Quit")
    print("")
    
    choice = input("Enter choice (1-9, A-I, C-D, T or Q): ").strip().upper()
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    # ==================== INDIA STRATEGIC SYSTEMS ====================
    
    if choice == 'E':
        print("\n★★★ Running 6th/7th Gen Fighter Detection Demo...")
        print("  Detecting: J-36, NGAD, Tempest, FCAS, MiG-41")
        print("  WHY QEMWS DEFEATS STEALTH:")
        print("  - J-36 RCS: 0.00005 m² (radar sees nothing)")
        print("  - J-36 Metal Surface: 200+ m² (QEMWS sees ALL)")
        subprocess.run([sys.executable, os.path.join(base_dir, "qemws_core", "advanced", "gen6_fighter_detection.py")])
    
    elif choice == 'F':
        print("\n★★★ Running INDRANET Demo...")
        print("  India Quantum Defense Network with QKD")
        print("  Connecting: Tejas, Rafale, Su-30MKI, INS Vikrant, INS Arihant")
        subprocess.run([sys.executable, os.path.join(base_dir, "qemws_core", "network", "indranet.py")])
    
    elif choice == 'G':
        print("\n★★★ Running Underwater Physics Analysis...")
        print("  SCIENTIFIC QUESTION: Can quantum photons work underwater?")
        print("  ANSWER: YES, but with limitations (150-200m range)")
        subprocess.run([sys.executable, os.path.join(base_dir, "qemws_core", "physics", "underwater_physics.py")])
    
    elif choice == 'H':
        print("\n★★★ Running Maritime Border Security Demo...")
        print("  Vishakhapatnam Command - Underwater QEMWS Network")
        print("  Detecting: Chinese and Pakistani submarines")
        subprocess.run([sys.executable, os.path.join(base_dir, "qemws_core", "border", "maritime_border_security.py")])
    
    elif choice == 'I':
        print("\n★★★ Running DefenseNet AI Training Demo...")
        print("  Formation Detection and Engagement Coordination")
        subprocess.run([sys.executable, os.path.join(base_dir, "qemws_core", "ai", "defensenet_ai.py")])
    
    # ==================== VISUALIZATIONS ====================
    
    elif choice == '1':
        print("\n★ Launching QEMWS Military Vehicle Visualization...")
        print("  Controls: Arrow keys to rotate, SPACE for auto-rotate, T for target, ESC to exit")
        subprocess.run([sys.executable, os.path.join(base_dir, "visualization", "qemws_final_view.py")])
    
    elif choice == '2':
        print("\n★★ Launching Unified Sensor Dashboard...")
        print("  Controls: LEFT/RIGHT to select targets, Q to quit")
        subprocess.run([sys.executable, os.path.join(base_dir, "visualization", "unified_sensor_dashboard.py")])
    
    elif choice == '3':
        print("\n★★★ Launching Multi-Domain Command Center...")
        print("  Controls: SPACE for new threat, N for nuclear drill, Click to select, ESC to exit")
        subprocess.run([sys.executable, os.path.join(base_dir, "visualization", "multi_domain_dashboard.py")])
    
    elif choice == '4':
        print("\nLaunching S-400 Class Demo with DefenseNet AI...")
        subprocess.run([sys.executable, os.path.join(base_dir, "visualization", "s400_qemws_demo.py")])
    
    elif choice == '5':
        print("\nLaunching Full Video Demo...")
        subprocess.run([sys.executable, os.path.join(base_dir, "visualization", "video_demo.py")])
        
    elif choice == '6':
        print("\nLaunching Live Radar Display...")
        subprocess.run([sys.executable, os.path.join(base_dir, "visualization", "live_radar_display.py")])
        
    elif choice == '7':
        print("\n★ Running Shape-Threat Pipeline Demo...")
        subprocess.run([sys.executable, os.path.join(base_dir, "qemws_core", "integration", "shape_threat_pipeline.py")])
        
    elif choice == '8':
        print("\n★ Running Hypersonic Tracking Demo...")
        subprocess.run([sys.executable, os.path.join(base_dir, "qemws_core", "tracking", "hypersonic_tracker.py")])
    
    elif choice == '9':
        print("\n★ Running Land Domain Detection Demo...")
        print("  Detecting: Cruise missiles, nuclear warheads, drones, fighters, bombers")
        subprocess.run([sys.executable, os.path.join(base_dir, "qemws_core", "land", "land_system.py")])
    
    elif choice == 'A':
        print("\n★ Running Maritime Domain Detection Demo...")
        print("  Detecting: Submarines, torpedoes, underwater threats")
        subprocess.run([sys.executable, os.path.join(base_dir, "qemws_core", "maritime", "maritime_system.py")])
    
    elif choice == 'B':
        print("\n★ Running Coastal Defense System Demo...")
        print("  Shore-based maritime protection system")
        subprocess.run([sys.executable, os.path.join(base_dir, "qemws_core", "coastal", "coastal_defense.py")])
        
    elif choice == 'C':
        print("\n★ Generating 3D CAD Model for Blender/Fusion 360...")
        subprocess.run([sys.executable, os.path.join(base_dir, "cad_models", "qemws_3d_system.py")])
        print("\n  Output files in: cad_output/")
        print("  - QEMWS_complete_system.obj (for Blender)")
        print("  - QEMWS_complete_system.stl (for Fusion 360 / 3D printing)")
        
    elif choice == 'D':
        print("\n★ Generating SVG Visualizations...")
        subprocess.run([sys.executable, os.path.join(base_dir, "cad_models", "qemws_iconic_visualization.py")])
        print("\n  Output files in: cad_output/visualizations/")
        
    elif choice == 'T':
        print("\nRunning Tests...")
        subprocess.run([sys.executable, os.path.join(base_dir, "run_demo.py")])
        
    elif choice == 'Q':
        print("\n  Thank you for using QEMWS!")
        print("  'See the SHAPE, Not the Blip'")
        print("  Revolutionary Shape-Detection Defense Technology")
        print("")
        return
        
    else:
        print("\nInvalid choice. Please try again.")
        main()
    
    # Return to menu after running
    print("\n")
    again = input("Return to main menu? (Y/N): ").strip().upper()
    if again == 'Y':
        main()


if __name__ == "__main__":
    main()
