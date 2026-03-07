"""
QEMWS CAD SIMULATION LAUNCHER
==============================
Master launcher for all CAD simulations
"""

import subprocess
import sys
import os

def print_banner():
    print()
    print("=" * 70)
    print()
    print("    ██████╗ ███████╗███╗   ███╗██╗    ██╗███████╗")
    print("   ██╔═══██╗██╔════╝████╗ ████║██║    ██║██╔════╝")
    print("   ██║   ██║█████╗  ██╔████╔██║██║ █╗ ██║███████╗")
    print("   ██║▄▄ ██║██╔══╝  ██║╚██╔╝██║██║███╗██║╚════██║")
    print("   ╚██████╔╝███████╗██║ ╚═╝ ██║╚███╔███╔╝███████║")
    print("    ╚══▀▀═╝ ╚══════╝╚═╝     ╚═╝ ╚══╝╚══╝ ╚══════╝")
    print()
    print("        CAD SIMULATION SUITE")
    print("        Platform Integration Visualizations")
    print()
    print("=" * 70)
    print()

def main():
    print_banner()
    
    # Get the directory of this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    simulations = {
        '1': ('Naval Ship Integration', 'ship_cad_simulation.py', 'INS Chennai (Kolkata-class Destroyer)'),
        '2': ('Submarine Integration', 'submarine_cad_simulation.py', 'INS Kalvari (Scorpene-class)'),
        '3': ('Aircraft Integration', 'aircraft_cad_simulation.py', 'Su-30MKI (IAF)')
    }
    
    print("  Available CAD Simulations:")
    print()
    for key, (name, _, platform) in simulations.items():
        print(f"    [{key}] {name}")
        print(f"        Platform: {platform}")
        print()
    
    print("    [4] Run ALL simulations sequentially")
    print("    [Q] Quit")
    print()
    
    while True:
        choice = input("  Select simulation (1-4 or Q): ").strip().upper()
        
        if choice == 'Q':
            print()
            print("  Exiting CAD Simulation Suite.")
            print()
            break
        
        if choice == '4':
            print()
            print("  Running all simulations sequentially...")
            print("  (Close each window to proceed to the next)")
            print()
            
            for key in ['1', '2', '3']:
                name, filename, platform = simulations[key]
                print(f"  Loading: {name} ({platform})...")
                script_path = os.path.join(script_dir, filename)
                subprocess.run([sys.executable, script_path])
                print(f"  Completed: {name}")
                print()
            
            print("  All simulations completed!")
            print()
            continue
        
        if choice in simulations:
            name, filename, platform = simulations[choice]
            print()
            print(f"  Loading: {name}")
            print(f"  Platform: {platform}")
            print()
            
            script_path = os.path.join(script_dir, filename)
            subprocess.run([sys.executable, script_path])
            
            print()
            print(f"  Simulation closed: {name}")
            print()
        else:
            print("  Invalid selection. Please enter 1, 2, 3, 4, or Q.")


if __name__ == "__main__":
    main()
