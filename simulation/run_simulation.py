"""
QEMWS Complete System Simulation Runner

Integrates all simulation components for comprehensive
system demonstration and validation.

Usage:
    python -m simulation.run_simulation [options]
    
Options:
    --scenario: basic, swarm_attack, multi_threat, stealth_penetration
    --duration: simulation duration in seconds
    --mode: interactive, automated, benchmark
    --export: export results to files
"""

import argparse
import time
import sys
import os
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from simulation.physics_engine import EMPropagationEngine, QuantumOpticsSimulator, WaveParameters
from simulation.cad_generator import MetamaterialGeometryGenerator, CADExporter
from simulation.scenario_engine import ScenarioSimulator, TargetGenerator, TargetType
from simulation.live_demo import LiveDemonstration, DemoMode
from simulation.mil_std_docs import generate_all_documentation
from simulation.validation import PerformanceValidator
from simulation.visualization import IntegratedDisplay, Target, DetectionPlot, DisplayMode


def clear_screen():
    """Clear terminal screen"""
    os.system('cls' if os.name == 'nt' else 'clear')


def run_physics_demo():
    """Demonstrate physics simulation capabilities"""
    print("\n" + "=" * 70)
    print("PHYSICS SIMULATION DEMONSTRATION")
    print("=" * 70)
    
    # EM Propagation
    print("\n1. Electromagnetic Propagation Simulation")
    print("-" * 40)
    
    engine = EMPropagationEngine()
    wave = WaveParameters(frequency_hz=10e9, power_w=10000)
    
    source = [0, 0, 0]
    target_pos = [25000, 0, 5000]
    target_vel = [-200, 0, 0]
    
    result = engine.propagate(
        wave=wave,
        source_position=__import__('numpy').array(source),
        target_position=__import__('numpy').array(target_pos),
        target_velocity=__import__('numpy').array(target_vel)
    )
    
    print(f"  Source: {source}")
    print(f"  Target: {target_pos}")
    print(f"  Path Loss: {result.path_loss_db:.2f} dB")
    print(f"  Time Delay: {result.delay_s * 1e6:.2f} µs")
    print(f"  Doppler Shift: {result.doppler_hz:.2f} Hz")
    
    # Radar equation
    print("\n2. Radar Range Equation")
    print("-" * 40)
    
    radar_result = engine.compute_radar_equation(
        wave=wave,
        tx_gain_db=35,
        rx_gain_db=35,
        target_rcs_m2=1.0,
        range_m=25000
    )
    
    print(f"  Target RCS: 1.0 m²")
    print(f"  Range: 25 km")
    print(f"  Received Power: {radar_result['received_power_dbm']:.2f} dBm")
    print(f"  SNR: {radar_result['snr_db']:.2f} dB")
    
    # Quantum optics
    print("\n3. Quantum Optics Simulation")
    print("-" * 40)
    
    quantum = QuantumOpticsSimulator()
    spdc_result = quantum.simulate_spdc(pump_power_w=1.0)
    
    print(f"  Pair Rate: {spdc_result['pair_rate_per_sec']:.2e} pairs/s")
    print(f"  Heralding Efficiency: {spdc_result['heralding_efficiency']:.2f}")
    print(f"  State Purity: {spdc_result['state_purity']:.4f}")
    
    # Bell test
    quantum.simulate_bell_state('phi_plus')
    bell_result = quantum.measure_chsh_inequality()
    
    print(f"\n  CHSH Test:")
    print(f"    S Value: {bell_result['S_value']:.4f}")
    print(f"    Classical Bound: {bell_result['classical_bound']}")
    print(f"    Quantum Bound: {bell_result['quantum_bound']:.4f}")
    print(f"    Bell Violation: {'YES ✓' if bell_result['is_entangled'] else 'NO'}")
    
    return True


def run_cad_export_demo(output_dir: str = os.path.join("output", "cad_demo")):
    """Demonstrate CAD export capabilities"""
    print("\n" + "=" * 70)
    print("CAD/3D MODEL EXPORT DEMONSTRATION")
    print("=" * 70)
    
    os.makedirs(output_dir, exist_ok=True)
    
    print("\nGenerating 3D geometry...")
    
    generator = MetamaterialGeometryGenerator()
    
    # Generate components
    print("  • Generating split-ring resonators...")
    for i in range(8):
        angle = 2 * __import__('numpy').pi * i / 8
        x = 0.1 * __import__('numpy').cos(angle)
        y = 0.1 * __import__('numpy').sin(angle)
        generator.generate_split_ring_resonator(
            center=__import__('numpy').array([x, y, 0]),
            name=f"SRR_{i}"
        )
    
    print("  • Generating phased array...")
    generator.generate_phased_array(
        center=__import__('numpy').array([0, 0, 0.05]),
        n_elements_x=8,
        n_elements_y=8,
        name="main_array"
    )
    
    print("  • Generating sensor housing...")
    generator.generate_sensor_housing(
        center=__import__('numpy').array([0, 0, -0.1]),
        name="housing"
    )
    
    # Export to all formats
    print("\nExporting to multiple formats...")
    
    exporter = CADExporter(generator.meshes)
    base_path = os.path.join(output_dir, "qemws_model")
    
    results = exporter.export_all(base_path)
    
    for filepath, status in results.items():
        print(f"  • {os.path.basename(filepath)}: {status}")
    
    print(f"\nTotal meshes generated: {len(generator.meshes)}")
    print(f"Files exported to: {output_dir}/")
    
    return True


def run_scenario_simulation(scenario: str = "basic", duration: float = 30.0):
    """Run target engagement scenario"""
    print("\n" + "=" * 70)
    print(f"SCENARIO SIMULATION: {scenario.upper()}")
    print("=" * 70)
    
    sim = ScenarioSimulator()
    sim.add_scenario_targets(scenario)
    
    print(f"\nScenario: {scenario}")
    print(f"Duration: {duration} seconds")
    print(f"Targets: {len(sim.targets)}")
    
    print("\nStarting simulation...")
    print("-" * 40)
    
    # Create display
    display = IntegratedDisplay()
    
    # Run simulation with updates
    n_steps = int(duration / sim.time_step)
    update_interval = max(1, n_steps // 20)  # 20 status updates
    
    for i in range(n_steps):
        state = sim.step()
        
        # Update display
        display_targets = []
        for tid, tdata in state['targets'].items():
            display_targets.append(Target(
                id=tid,
                range_km=__import__('numpy').linalg.norm(tdata['position'][:2]) / 1000,
                azimuth_deg=__import__('numpy').degrees(__import__('numpy').arctan2(
                    tdata['position'][0], tdata['position'][1]
                )) % 360,
                altitude_m=tdata['altitude_m'],
                velocity_mps=tdata['speed_mps'],
                heading_deg=tdata['heading_deg'],
                rcs_m2=tdata['rcs_m2'],
                threat_level=tdata['category']
            ))
        
        display.ppi.targets = display_targets
        
        # Progress update
        if i % update_interval == 0:
            progress = (i + 1) / n_steps * 100
            n_active = len(state['targets'])
            n_det = len(state['detections'])
            print(f"  Progress: {progress:5.1f}% | Time: {state['time']:6.1f}s | "
                  f"Active: {n_active} | Detections: {n_det}")
    
    # Final statistics
    metrics = sim.get_performance_metrics()
    
    print("\n" + "-" * 40)
    print("SIMULATION RESULTS")
    print("-" * 40)
    print(f"  Detection Probability: {metrics['detection_probability']:.4f}")
    print(f"  False Alarm Rate: {metrics['false_alarm_rate']:.2e}")
    print(f"  Total Targets: {metrics['total_targets']}")
    print(f"  Total Detections: {metrics['total_detections']}")
    print(f"  True Detections: {metrics['true_detections']}")
    print(f"  False Alarms: {metrics['false_alarms']}")
    
    # Export scenario
    sim.export_scenario("scenario_results.json")
    print("\nResults exported to scenario_results.json")
    
    return metrics


def run_live_demonstration(mode: str = "automated"):
    """Run live system demonstration"""
    print("\n" + "=" * 70)
    print("STARTING LIVE DEMONSTRATION")
    print("=" * 70)
    
    demo_mode = DemoMode.INTERACTIVE if mode == "interactive" else DemoMode.AUTOMATED
    demo = LiveDemonstration(mode=demo_mode)
    
    if mode == "interactive":
        print("\nRunning in INTERACTIVE mode - press Enter to advance")
    else:
        print("\nRunning in AUTOMATED mode")
    
    time.sleep(2)
    
    demo.run_automated()
    
    # Export demo results into gitignored output/
    os.makedirs("output", exist_ok=True)
    demo.export_results(os.path.join("output", "demo_results.json"))
    
    return True


def run_validation_suite():
    """Run performance validation"""
    print("\n" + "=" * 70)
    print("PERFORMANCE VALIDATION SUITE")
    print("=" * 70)
    
    validator = PerformanceValidator()
    report = validator.run_full_validation()
    
    # Generate detailed report
    text_report = validator.generate_validation_report(report)
    
    # Save to output/ to keep repository root clean
    os.makedirs("output", exist_ok=True)
    report_path = os.path.join("output", "validation_report.txt")
    json_path = os.path.join("output", "validation_results.json")
    with open(report_path, 'w') as f:
        f.write(text_report)
    
    validator.export_results_json(report, json_path)
    
    print("\nReports generated:")
    print(f"  • {report_path}")
    print(f"  • {json_path}")
    
    return report


def run_documentation_generation(output_dir: str = os.path.join("output", "docs")):
    """Generate military standard documentation"""
    print("\n" + "=" * 70)
    print("MILITARY STANDARD DOCUMENTATION")
    print("=" * 70)
    
    result = generate_all_documentation(output_dir)
    
    print(f"\nCompliance: {result['compliance_percentage']:.1f}%")
    print("Generated files:")
    for f in result['files_generated']:
        print(f"  • {f}")
    
    return result


def run_visualization_demo():
    """Run visualization demonstration"""
    print("\n" + "=" * 70)
    print("VISUALIZATION SYSTEM DEMONSTRATION")
    print("=" * 70)
    
    display = IntegratedDisplay()
    
    # Initialize subsystems
    display.status.update_subsystem('quantum_source', 'online', 0.95)
    display.status.update_subsystem('antenna_array', 'online', 0.98)
    display.status.update_subsystem('signal_processor', 'online', 0.97)
    display.status.update_subsystem('tracker', 'online', 0.96)
    display.status.update_subsystem('network', 'online', 0.99)
    
    display.status.update_metrics(
        cpu_percent=45.0,
        gpu_percent=62.0,
        memory_mb=1250.0,
        temperature_c=42.5,
        uptime_s=3600
    )
    
    # Add sample targets
    import numpy as np
    display.ppi.targets = [
        Target(id="TGT-001", range_km=25, azimuth_deg=45, altitude_m=5000,
               velocity_mps=250, heading_deg=180, rcs_m2=1.0, threat_level="hostile"),
        Target(id="TGT-002", range_km=35, azimuth_deg=120, altitude_m=8000,
               velocity_mps=300, heading_deg=200, rcs_m2=5.0, threat_level="unknown"),
        Target(id="TGT-003", range_km=15, azimuth_deg=270, altitude_m=500,
               velocity_mps=50, heading_deg=90, rcs_m2=0.01, threat_level="neutral"),
    ]
    
    display.ppi.detections = [
        DetectionPlot(range_km=25, azimuth_deg=45, snr_db=22, is_confirmed=True),
        DetectionPlot(range_km=35, azimuth_deg=120, snr_db=18, is_confirmed=True),
        DetectionPlot(range_km=15, azimuth_deg=270, snr_db=15, is_confirmed=False),
    ]
    
    # Update quantum metrics
    display.quantum.update(fidelity=0.93, pair_rate=1.2e11, chsh_value=2.6)
    
    # Render all displays
    print("\n1. PPI RADAR DISPLAY")
    print(display.ppi.render())
    
    print("\n2. RANGE-DOPPLER MAP")
    display.range_doppler.update([
        {'range_km': 25, 'velocity_mps': -200, 'snr_db': 22},
        {'range_km': 35, 'velocity_mps': -150, 'snr_db': 18},
        {'range_km': 15, 'velocity_mps': 50, 'snr_db': 15},
    ])
    print(display.range_doppler.render_ascii())
    
    print("\n3. QUANTUM STATE DISPLAY")
    print(display.quantum.render_metrics())
    
    print("\n4. SYSTEM STATUS DASHBOARD")
    print(display.status.render())
    
    return True


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="QEMWS System Simulation")
    parser.add_argument('--scenario', default='multi_threat',
                       choices=['basic', 'swarm_attack', 'multi_threat', 'stealth_penetration'],
                       help='Scenario to simulate')
    parser.add_argument('--duration', type=float, default=30.0,
                       help='Simulation duration in seconds')
    parser.add_argument('--mode', default='automated',
                       choices=['interactive', 'automated', 'benchmark'],
                       help='Demonstration mode')
    parser.add_argument('--component', default='all',
                       choices=['all', 'physics', 'cad', 'scenario', 'demo', 
                               'validation', 'docs', 'viz'],
                       help='Component to run')
    
    args = parser.parse_args()
    
    # Banner
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║   ██████  ███████ ███    ███ ██     ██ ███████                               ║
║  ██    ██ ██      ████  ████ ██     ██ ██                                    ║
║  ██    ██ █████   ██ ████ ██ ██  █  ██ ███████                               ║
║  ██ ▄▄ ██ ██      ██  ██  ██ ██ ███ ██      ██                               ║
║   ██████  ███████ ██      ██  ███ ███  ███████                               ║
║      ▀▀                                                                      ║
║                                                                              ║
║   Quantum Electromagnetic Metamaterial Warfare System                          ║
║   Comprehensive Simulation & Validation Suite                                ║
║                                                                              ║
║   Version 1.0.0 | Classification: UNCLASSIFIED                               ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
    """)
    
    results = {}
    
    if args.component in ['all', 'physics']:
        results['physics'] = run_physics_demo()
    
    if args.component in ['all', 'cad']:
        results['cad'] = run_cad_export_demo()
    
    if args.component in ['all', 'scenario']:
        results['scenario'] = run_scenario_simulation(args.scenario, args.duration)
    
    if args.component in ['all', 'viz']:
        results['visualization'] = run_visualization_demo()
    
    if args.component in ['all', 'validation']:
        results['validation'] = run_validation_suite()
    
    if args.component in ['all', 'docs']:
        results['documentation'] = run_documentation_generation()
    
    if args.component == 'demo':
        results['demo'] = run_live_demonstration(args.mode)
    
    # Final summary
    print("\n" + "=" * 70)
    print("SIMULATION COMPLETE")
    print("=" * 70)
    print(f"\nComponents executed: {list(results.keys())}")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print("\nOutput files generated in current directory.")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
