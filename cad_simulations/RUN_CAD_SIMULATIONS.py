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
        '1': ('Naval Ship Integration', 'ship_cad_simulation.py', 'INS Chennai (Kolkata-class Destroyer)', 'sim_naval_ship.png'),
        '2': ('Submarine Integration', 'submarine_cad_simulation.py', 'INS Kalvari (Scorpene-class)', 'sim_submarine_mast.png'),
        '3': ('Aircraft Integration', 'aircraft_cad_simulation.py', 'Su-30MKI (Diamond-Hull Pod)', 'sim_aircraft_pod.png'),
        '4': ('AWACS Integration', 'awacs_cad_simulation.py', 'A-50EI Phalcon AEW&C', 'sim_awacs.png'),
        '5': ('Ballistic Missile Defense', 'bmd_simulation.py', 'Layered BMD + HEL + THAAD', 'sim_bmd.png'),
    }

    if len(sys.argv) > 1 and sys.argv[1] == '--save-all':
        out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(script_dir, '..', 'cad_output', 'renders')
        os.makedirs(out_dir, exist_ok=True)
        for key in ('1', '2', '3', '4', '5'):
            name, filename, platform, out_name = simulations[key]
            script_path = os.path.join(script_dir, filename)
            out_path = os.path.join(out_dir, out_name)
            print(f"  Rendering {name} -> {out_path}")
            subprocess.run([sys.executable, script_path, '--save', out_path], check=True)
        return
    
    print("  Available CAD Simulations:")
    print()
    for key, (name, _, platform, _) in simulations.items():
        print(f"    [{key}] {name}")
        print(f"        Platform: {platform}")
        print()
    
    print("    [6] Run ALL simulations sequentially")
    print("    [Q] Quit")
    print()
    
    while True:
        choice = input("  Select simulation (1-6 or Q): ").strip().upper()
        
        if choice == 'Q':
            print()
            print("  Exiting CAD Simulation Suite.")
            print()
            break
        
        if choice == '6':
            print()
            print("  Running all simulations sequentially...")
            print("  (Close each window to proceed to the next)")
            print()
            
            for key in ('1', '2', '3', '4', '5'):
                name, filename, platform, _ = simulations[key]
                print(f"  Loading: {name} ({platform})...")
                script_path = os.path.join(script_dir, filename)
                subprocess.run([sys.executable, script_path])
                print(f"  Completed: {name}")
                print()
            
            print("  All simulations completed!")
            print()
            continue
        
        if choice in simulations:
            name, filename, platform, _ = simulations[choice]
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
            print("  Invalid selection. Please enter 1-6 or Q.")


if __name__ == "__main__":
    main()
