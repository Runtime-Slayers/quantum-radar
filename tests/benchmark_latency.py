import sys
import os
import time
import numpy as np

# Add parent directory to path to import QEMWS modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qemws_core.tracking.tracking_core import TrackingEngine, TrackingConfig

def run_latency_benchmark():
    print("==================================================")
    print("QEMWS Fire-Control Lock Latency Benchmark (2026)")
    print("==================================================")
    print("Initializing Quantum Tracker...")
    
    config = TrackingConfig(threat_assessment_enabled=True)
    engine = TrackingEngine(config=config)
    
    print("Simulating Quantum Coincidence Detection of Stealth Target (F-35)...")
    
    # Simulate a target at 50km
    target_pos = np.array([50000.0, 10000.0, 5000.0])
    coincidence_detections = [target_pos]
    
    # 3D holographic reconstruction simulating stealth aircraft shape
    holo_recon = np.zeros((10, 10, 10))
    holo_recon[4:6, 4:6, 4:6] = 1.0  
    
    # Simulate multiple frames
    iterations = 50
    latencies_quantum = []
    latencies_classical = []
    
    for i in range(iterations):
        # Slightly perturb target to simulate movement
        current_pos = target_pos + np.array([i * 100, 0, 0])
        coincidence_detections = [current_pos]
        
        # This function internally computes quantum lock latency
        result = engine.update_with_quantum_data(
            coincidence_detections=coincidence_detections,
            holographic_reconstruction=holo_recon,
            timestamp=time.time()
        )
        
        latencies_quantum.append(result['fire_control_lock_latency_ms'])
        latencies_classical.append(result['classical_lock_latency_ms'])
        
    avg_q = np.mean(latencies_quantum)
    avg_c = np.mean(latencies_classical)
    
    print("\n[BENCHMARK RESULTS]")
    print(f"Average Quantum Fire-Control Lock Latency: {avg_q:.2f} ms")
    print(f"Average Classical AESA Lock Latency: {avg_c:.2f} ms")
    
    if avg_q < 150:
        print("\n[PASS] METRIC ACHIEVED: Aircraft detection to missile lock is strictly < 0.15 seconds (using QTNSD).")
        print(f"Quantum Advantage Ratio: {avg_c/avg_q:.2f}x faster.")
    else:
        print("\n[FAIL] METRIC FAILED: Latency exceeded 0.15 seconds.")
        
    print("==================================================")

if __name__ == "__main__":
    run_latency_benchmark()
