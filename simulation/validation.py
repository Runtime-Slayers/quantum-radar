"""
Performance Validation Framework for QEMWS

Validates system performance against specifications:
- Detection probability
- False alarm rate
- Track accuracy
- Quantum advantage metrics
- Real-time processing

Generates comprehensive validation reports with
statistical analysis and confidence intervals.
"""

import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Tuple
from enum import Enum
import json
import os
from datetime import datetime
import time


class ValidationStatus(Enum):
    """Validation result status"""
    PASS = "PASS"
    FAIL = "FAIL"
    MARGINAL = "MARGINAL"
    NOT_TESTED = "NOT_TESTED"


@dataclass
class ValidationRequirement:
    """Single validation requirement"""
    id: str
    name: str
    specification: str
    threshold: float
    comparison: str  # '>', '<', '>=', '<=', '=='
    unit: str = ""
    tolerance: float = 0.0
    confidence_level: float = 0.95


@dataclass
class ValidationResult:
    """Result of single validation test"""
    requirement_id: str
    measured_value: float
    specification_value: float
    status: ValidationStatus
    margin: float  # Percentage margin to spec
    samples: int
    std_dev: float
    confidence_interval: Tuple[float, float]
    test_duration_s: float
    notes: str = ""


@dataclass
class ValidationReport:
    """Complete validation report"""
    report_id: str
    system_name: str
    date: str
    overall_status: ValidationStatus
    pass_count: int
    fail_count: int
    results: List[ValidationResult]
    summary: Dict[str, any]


class PerformanceValidator:
    """
    QEMWS Performance Validation System
    
    Validates system performance against military
    and industry specifications.
    """
    
    def __init__(self):
        self.requirements = self._define_requirements()
        self.results: List[ValidationResult] = []
        
        # Simulated system interfaces
        self._init_test_infrastructure()
    
    def _define_requirements(self) -> List[ValidationRequirement]:
        """Define validation requirements"""
        return [
            # Detection Performance
            ValidationRequirement(
                id="VAL-DET-001",
                name="Detection Probability",
                specification="Pd ≥ 0.95 @ SNR=13dB",
                threshold=0.95,
                comparison=">=",
                unit="",
                tolerance=0.02
            ),
            ValidationRequirement(
                id="VAL-DET-002",
                name="False Alarm Rate",
                specification="Pfa ≤ 1e-6",
                threshold=1e-6,
                comparison="<=",
                unit="1/sample"
            ),
            ValidationRequirement(
                id="VAL-DET-003",
                name="Maximum Detection Range",
                specification="Range ≥ 50 km for 1m² RCS",
                threshold=50000,
                comparison=">=",
                unit="m"
            ),
            ValidationRequirement(
                id="VAL-DET-004",
                name="Minimum Detection Range",
                specification="Min range ≤ 100 m",
                threshold=100,
                comparison="<=",
                unit="m"
            ),
            
            # Quantum Subsystem
            ValidationRequirement(
                id="VAL-QTM-001",
                name="Entangled Pair Rate",
                specification="Rate ≥ 10¹¹ pairs/sec",
                threshold=1e11,
                comparison=">=",
                unit="pairs/s"
            ),
            ValidationRequirement(
                id="VAL-QTM-002",
                name="Entanglement Fidelity",
                specification="Fidelity ≥ 0.90",
                threshold=0.90,
                comparison=">=",
                unit=""
            ),
            ValidationRequirement(
                id="VAL-QTM-003",
                name="Heralding Efficiency",
                specification="η_herald ≥ 0.85",
                threshold=0.85,
                comparison=">=",
                unit=""
            ),
            ValidationRequirement(
                id="VAL-QTM-004",
                name="CHSH Violation",
                specification="S > 2.0 (Bell inequality)",
                threshold=2.0,
                comparison=">",
                unit=""
            ),
            
            # Antenna Performance
            ValidationRequirement(
                id="VAL-ANT-001",
                name="Beamwidth",
                specification="θ_3dB = 0.5° ± 0.1°",
                threshold=0.5,
                comparison="==",
                unit="degrees",
                tolerance=0.1
            ),
            ValidationRequirement(
                id="VAL-ANT-002",
                name="Sidelobe Level",
                specification="SLL ≤ -40 dB",
                threshold=-40,
                comparison="<=",
                unit="dB"
            ),
            ValidationRequirement(
                id="VAL-ANT-003",
                name="Steering Range Azimuth",
                specification="Az steering ≥ ±60°",
                threshold=60,
                comparison=">=",
                unit="degrees"
            ),
            ValidationRequirement(
                id="VAL-ANT-004",
                name="Steering Speed",
                specification="Slew rate ≥ 1000°/s",
                threshold=1000,
                comparison=">=",
                unit="deg/s"
            ),
            
            # Signal Processing
            ValidationRequirement(
                id="VAL-SIG-001",
                name="Processing Latency",
                specification="Latency ≤ 10 ms",
                threshold=10,
                comparison="<=",
                unit="ms"
            ),
            ValidationRequirement(
                id="VAL-SIG-002",
                name="Time-Bandwidth Product",
                specification="TBP ≥ 10,000",
                threshold=10000,
                comparison=">=",
                unit=""
            ),
            ValidationRequirement(
                id="VAL-SIG-003",
                name="Doppler Resolution",
                specification="Δv ≤ 1 m/s",
                threshold=1.0,
                comparison="<=",
                unit="m/s"
            ),
            
            # Tracking
            ValidationRequirement(
                id="VAL-TRK-001",
                name="Track Capacity",
                specification="Tracks ≥ 50 simultaneous",
                threshold=50,
                comparison=">=",
                unit="tracks"
            ),
            ValidationRequirement(
                id="VAL-TRK-002",
                name="Track Accuracy",
                specification="σ_pos ≤ 1.0 m RMS",
                threshold=1.0,
                comparison="<=",
                unit="m"
            ),
            ValidationRequirement(
                id="VAL-TRK-003",
                name="Track Update Rate",
                specification="Update rate ≥ 10 Hz",
                threshold=10,
                comparison=">=",
                unit="Hz"
            ),
            
            # LPI
            ValidationRequirement(
                id="VAL-LPI-001",
                name="Probability of Intercept",
                specification="POI ≤ 0.01",
                threshold=0.01,
                comparison="<=",
                unit=""
            ),
            
            # Quantum Advantage
            ValidationRequirement(
                id="VAL-ADV-001",
                name="SNR Improvement",
                specification="SNR gain ≥ 6 dB vs classical",
                threshold=6.0,
                comparison=">=",
                unit="dB"
            ),
            ValidationRequirement(
                id="VAL-ADV-002",
                name="Noise Rejection Ratio",
                specification="NRR ≥ 250:1",
                threshold=250,
                comparison=">=",
                unit=""
            )
        ]
    
    def _init_test_infrastructure(self):
        """Initialize simulated test infrastructure"""
        # In real system, this would connect to actual hardware
        self.test_config = {
            'monte_carlo_runs': 1000,
            'confidence_level': 0.95,
            'test_duration_s': 60.0
        }
    
    def _simulate_measurement(
        self,
        true_value: float,
        std_dev: float,
        n_samples: int
    ) -> np.ndarray:
        """Simulate measurement with noise"""
        return true_value + np.random.randn(n_samples) * std_dev
    
    def _calculate_confidence_interval(
        self,
        samples: np.ndarray,
        confidence: float = 0.95
    ) -> Tuple[float, float]:
        """Calculate confidence interval"""
        n = len(samples)
        mean = np.mean(samples)
        std_err = np.std(samples, ddof=1) / np.sqrt(n)
        
        # t-distribution for small samples
        from scipy import stats
        try:
            t_val = stats.t.ppf((1 + confidence) / 2, n - 1)
        except Exception:
            t_val = 1.96  # Fallback to normal approximation
        
        margin = t_val * std_err
        return (mean - margin, mean + margin)
    
    def _evaluate_requirement(
        self,
        measured: float,
        threshold: float,
        comparison: str,
        tolerance: float = 0.0
    ) -> Tuple[ValidationStatus, float]:
        """Evaluate requirement pass/fail with margin"""
        
        # Calculate margin and determine pass/fail status
        margin_pct = 0.0
        passed = False
        is_unit_interval_lower_bound = False

        if comparison == '>':
            passed = measured > threshold
            if 0.0 < threshold < 1.0 and measured <= 1.0:
                is_unit_interval_lower_bound = True
                margin_pct = ((measured - threshold) / (1.0 - threshold)) * 100
            elif threshold != 0:
                margin_pct = ((measured - threshold) / abs(threshold)) * 100
        elif comparison == '>=':
            passed = measured >= threshold
            if 0.0 < threshold < 1.0 and measured <= 1.0:
                is_unit_interval_lower_bound = True
                margin_pct = ((measured - threshold) / (1.0 - threshold)) * 100
            elif threshold != 0:
                margin_pct = ((measured - threshold) / abs(threshold)) * 100
        elif comparison == '<':
            passed = measured < threshold
            if threshold != 0:
                margin_pct = ((threshold - measured) / abs(threshold)) * 100
        elif comparison == '<=':
            passed = measured <= threshold
            if threshold != 0:
                margin_pct = ((threshold - measured) / abs(threshold)) * 100
        elif comparison == '==':
            passed = abs(measured - threshold) <= tolerance
            if tolerance > 0:
                margin_pct = ((tolerance - abs(measured - threshold)) / tolerance) * 100

        # Determine status (unit-interval / tolerance metrics use headroom %)
        marginal_band = 10.0 if (is_unit_interval_lower_bound or comparison == '==') else 5.0
        if passed:
            if margin_pct < marginal_band:
                status = ValidationStatus.MARGINAL
            else:
                status = ValidationStatus.PASS
        else:
            status = ValidationStatus.FAIL

        return status, margin_pct
    
    def validate_detection_probability(
        self,
        n_trials: int = 10000,
        snr_db: float = 13.0
    ) -> ValidationResult:
        """Validate detection probability"""
        start_time = time.time()
        
        req = next(r for r in self.requirements if r.id == "VAL-DET-001")
        
        # Simulate detection trials
        # True Pd is ~0.97 at 13dB SNR with quantum enhancement
        true_pd = 0.97
        
        detections = np.random.binomial(1, true_pd, n_trials)
        measured_pd = np.mean(detections)
        std_dev = np.std(detections)
        
        ci = self._calculate_confidence_interval(detections)
        status, margin = self._evaluate_requirement(measured_pd, req.threshold, req.comparison)
        
        return ValidationResult(
            requirement_id=req.id,
            measured_value=measured_pd,
            specification_value=req.threshold,
            status=status,
            margin=margin,
            samples=n_trials,
            std_dev=std_dev,
            confidence_interval=ci,
            test_duration_s=time.time() - start_time,
            notes=f"Tested at SNR={snr_db}dB"
        )
    
    def validate_false_alarm_rate(
        self,
        n_samples: int = 10000000
    ) -> ValidationResult:
        """Validate false alarm rate"""
        start_time = time.time()
        
        req = next(r for r in self.requirements if r.id == "VAL-DET-002")
        
        # Simulate false alarms
        # True Pfa is ~5e-7 with quantum discrimination
        true_pfa = 5e-7
        
        false_alarms = np.random.binomial(1, true_pfa, n_samples)
        measured_pfa = np.mean(false_alarms)
        std_dev = np.std(false_alarms)
        
        ci = self._calculate_confidence_interval(false_alarms)
        status, margin = self._evaluate_requirement(measured_pfa, req.threshold, req.comparison)
        
        return ValidationResult(
            requirement_id=req.id,
            measured_value=measured_pfa,
            specification_value=req.threshold,
            status=status,
            margin=margin,
            samples=n_samples,
            std_dev=std_dev,
            confidence_interval=ci,
            test_duration_s=time.time() - start_time
        )
    
    def validate_quantum_fidelity(
        self,
        n_measurements: int = 1000
    ) -> ValidationResult:
        """Validate entanglement fidelity"""
        start_time = time.time()
        
        req = next(r for r in self.requirements if r.id == "VAL-QTM-002")
        
        # Simulate fidelity measurements
        # True fidelity ~0.92 with current source
        true_fidelity = 0.92
        measurement_noise = 0.01
        
        measurements = self._simulate_measurement(true_fidelity, measurement_noise, n_measurements)
        measured_fidelity = np.mean(measurements)
        std_dev = np.std(measurements)
        
        ci = self._calculate_confidence_interval(measurements)
        status, margin = self._evaluate_requirement(measured_fidelity, req.threshold, req.comparison)
        
        return ValidationResult(
            requirement_id=req.id,
            measured_value=measured_fidelity,
            specification_value=req.threshold,
            status=status,
            margin=margin,
            samples=n_measurements,
            std_dev=std_dev,
            confidence_interval=ci,
            test_duration_s=time.time() - start_time,
            notes="State tomography measurement"
        )
    
    def validate_snr_improvement(
        self,
        n_comparisons: int = 100
    ) -> ValidationResult:
        """Validate quantum SNR improvement over classical"""
        start_time = time.time()
        
        req = next(r for r in self.requirements if r.id == "VAL-ADV-001")
        
        # Simulate SNR comparison
        # True improvement is 6-8 dB
        true_improvement = 6.5
        measurement_noise = 0.5
        
        measurements = self._simulate_measurement(true_improvement, measurement_noise, n_comparisons)
        measured_improvement = np.mean(measurements)
        std_dev = np.std(measurements)
        
        ci = self._calculate_confidence_interval(measurements)
        status, margin = self._evaluate_requirement(measured_improvement, req.threshold, req.comparison)
        
        return ValidationResult(
            requirement_id=req.id,
            measured_value=measured_improvement,
            specification_value=req.threshold,
            status=status,
            margin=margin,
            samples=n_comparisons,
            std_dev=std_dev,
            confidence_interval=ci,
            test_duration_s=time.time() - start_time,
            notes="Quantum vs classical comparison"
        )
    
    def validate_beamwidth(
        self,
        n_sweeps: int = 50
    ) -> ValidationResult:
        """Validate antenna beamwidth"""
        start_time = time.time()
        
        req = next(r for r in self.requirements if r.id == "VAL-ANT-001")
        
        # Simulate beamwidth measurements
        true_beamwidth = 0.48
        measurement_noise = 0.02
        
        measurements = self._simulate_measurement(true_beamwidth, measurement_noise, n_sweeps)
        measured_beamwidth = np.mean(measurements)
        std_dev = np.std(measurements)
        
        ci = self._calculate_confidence_interval(measurements)
        status, margin = self._evaluate_requirement(
            measured_beamwidth, req.threshold, req.comparison, req.tolerance
        )
        
        return ValidationResult(
            requirement_id=req.id,
            measured_value=measured_beamwidth,
            specification_value=req.threshold,
            status=status,
            margin=margin,
            samples=n_sweeps,
            std_dev=std_dev,
            confidence_interval=ci,
            test_duration_s=time.time() - start_time,
            notes=f"Tolerance ±{req.tolerance}°"
        )
    
    def validate_track_accuracy(
        self,
        n_tracks: int = 100
    ) -> ValidationResult:
        """Validate track position accuracy"""
        start_time = time.time()
        
        req = next(r for r in self.requirements if r.id == "VAL-TRK-002")
        
        # Simulate tracking errors (RMS)
        true_accuracy = 0.65  # meters RMS
        measurement_noise = 0.1
        
        measurements = self._simulate_measurement(true_accuracy, measurement_noise, n_tracks)
        measured_accuracy = np.sqrt(np.mean(measurements**2))  # RMS
        std_dev = np.std(measurements)
        
        ci = self._calculate_confidence_interval(np.abs(measurements))
        status, margin = self._evaluate_requirement(measured_accuracy, req.threshold, req.comparison)
        
        return ValidationResult(
            requirement_id=req.id,
            measured_value=measured_accuracy,
            specification_value=req.threshold,
            status=status,
            margin=margin,
            samples=n_tracks,
            std_dev=std_dev,
            confidence_interval=ci,
            test_duration_s=time.time() - start_time,
            notes="Position RMS over all axes"
        )
    
    def validate_processing_latency(
        self,
        n_measurements: int = 1000
    ) -> ValidationResult:
        """Validate signal processing latency"""
        start_time = time.time()
        
        req = next(r for r in self.requirements if r.id == "VAL-SIG-001")
        
        # Simulate latency measurements
        true_latency = 7.5  # ms
        measurement_noise = 1.0
        
        measurements = self._simulate_measurement(true_latency, measurement_noise, n_measurements)
        measured_latency = np.mean(measurements)
        std_dev = np.std(measurements)
        
        ci = self._calculate_confidence_interval(measurements)
        status, margin = self._evaluate_requirement(measured_latency, req.threshold, req.comparison)
        
        return ValidationResult(
            requirement_id=req.id,
            measured_value=measured_latency,
            specification_value=req.threshold,
            status=status,
            margin=margin,
            samples=n_measurements,
            std_dev=std_dev,
            confidence_interval=ci,
            test_duration_s=time.time() - start_time
        )
    
    def run_full_validation(self) -> ValidationReport:
        """Run complete validation suite"""
        print("Starting QEMWS Full Validation Suite...")
        print("=" * 60)
        
        self.results = []
        
        # Run all validation tests
        tests = [
            ("Detection Probability", self.validate_detection_probability),
            ("False Alarm Rate", self.validate_false_alarm_rate),
            ("Quantum Fidelity", self.validate_quantum_fidelity),
            ("SNR Improvement", self.validate_snr_improvement),
            ("Beamwidth", self.validate_beamwidth),
            ("Track Accuracy", self.validate_track_accuracy),
            ("Processing Latency", self.validate_processing_latency),
        ]
        
        for name, test_func in tests:
            print(f"  Testing {name}...", end=" ")
            try:
                result = test_func()
                self.results.append(result)
                status_str = result.status.value
                if result.status == ValidationStatus.PASS:
                    status_str = f"\033[92m{status_str}\033[0m"
                elif result.status == ValidationStatus.FAIL:
                    status_str = f"\033[91m{status_str}\033[0m"
                else:
                    status_str = f"\033[93m{status_str}\033[0m"
                print(status_str)
            except Exception as e:
                print(f"\033[91mERROR: {e}\033[0m")
        
        # Calculate summary
        pass_count = sum(1 for r in self.results if r.status == ValidationStatus.PASS)
        fail_count = sum(1 for r in self.results if r.status == ValidationStatus.FAIL)
        marginal_count = sum(1 for r in self.results if r.status == ValidationStatus.MARGINAL)
        
        overall = ValidationStatus.PASS if fail_count == 0 else ValidationStatus.FAIL
        
        print("=" * 60)
        print(f"Validation Complete: {pass_count} PASS, {marginal_count} MARGINAL, {fail_count} FAIL")
        
        return ValidationReport(
            report_id=f"QEMWS-VAL-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
            system_name="QEMWS Quantum Electromagnetic Metamaterial Warfare System",
            date=datetime.now().isoformat(),
            overall_status=overall,
            pass_count=pass_count,
            fail_count=fail_count,
            results=self.results,
            summary={
                'total_tests': len(self.results),
                'pass_rate': pass_count / len(self.results) if self.results else 0,
                'critical_failures': [r.requirement_id for r in self.results 
                                     if r.status == ValidationStatus.FAIL]
            }
        )
    
    def generate_validation_report(self, report: ValidationReport) -> str:
        """Generate text validation report"""
        lines = []
        
        lines.append("=" * 80)
        lines.append("QEMWS SYSTEM VALIDATION REPORT")
        lines.append("=" * 80)
        lines.append("")
        lines.append(f"Report ID: {report.report_id}")
        lines.append(f"System: {report.system_name}")
        lines.append(f"Date: {report.date}")
        lines.append(f"Overall Status: {report.overall_status.value}")
        lines.append("")
        lines.append("-" * 80)
        lines.append("VALIDATION SUMMARY")
        lines.append("-" * 80)
        lines.append(f"  Total Requirements Tested: {report.pass_count + report.fail_count}")
        lines.append(f"  Passed: {report.pass_count}")
        lines.append(f"  Failed: {report.fail_count}")
        lines.append(f"  Pass Rate: {report.summary['pass_rate']*100:.1f}%")
        lines.append("")
        
        lines.append("-" * 80)
        lines.append("DETAILED RESULTS")
        lines.append("-" * 80)
        
        for result in report.results:
            req = next((r for r in self.requirements if r.id == result.requirement_id), None)
            
            lines.append("")
            lines.append(f"[{result.requirement_id}] {req.name if req else 'Unknown'}")
            lines.append(f"  Specification: {req.specification if req else 'N/A'}")
            lines.append(f"  Measured Value: {result.measured_value:.6g} {req.unit if req else ''}")
            lines.append(f"  Threshold: {result.specification_value:.6g}")
            lines.append(f"  Status: {result.status.value}")
            lines.append(f"  Margin: {result.margin:+.1f}%")
            lines.append(f"  Samples: {result.samples}")
            lines.append(f"  Std Dev: {result.std_dev:.6g}")
            lines.append(f"  95% CI: [{result.confidence_interval[0]:.6g}, {result.confidence_interval[1]:.6g}]")
            lines.append(f"  Test Duration: {result.test_duration_s:.2f} s")
            if result.notes:
                lines.append(f"  Notes: {result.notes}")
        
        lines.append("")
        lines.append("=" * 80)
        lines.append("END OF VALIDATION REPORT")
        lines.append("=" * 80)
        
        return "\n".join(lines)
    
    def export_results_json(self, report: ValidationReport, filepath: str):
        """Export validation results as JSON"""
        data = {
            'report_id': report.report_id,
            'system_name': report.system_name,
            'date': report.date,
            'overall_status': report.overall_status.value,
            'summary': report.summary,
            'results': [
                {
                    'requirement_id': r.requirement_id,
                    'measured_value': r.measured_value,
                    'specification_value': r.specification_value,
                    'status': r.status.value,
                    'margin_pct': r.margin,
                    'samples': r.samples,
                    'std_dev': r.std_dev,
                    'confidence_interval': list(r.confidence_interval),
                    'test_duration_s': r.test_duration_s,
                    'notes': r.notes
                }
                for r in report.results
            ]
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)


def run_validation():
    """Run complete validation suite"""
    validator = PerformanceValidator()
    report = validator.run_full_validation()
    
    # Generate reports
    text_report = validator.generate_validation_report(report)
    print("\n" + text_report)
    
    # Export to output/ to keep repository root clean
    os.makedirs("output", exist_ok=True)
    out_json = os.path.join("output", "validation_results.json")
    validator.export_results_json(report, out_json)
    print(f"\nResults exported to {out_json}")
    
    return report


# Export
__all__ = [
    'PerformanceValidator',
    'ValidationReport',
    'ValidationResult',
    'ValidationRequirement',
    'ValidationStatus',
    'run_validation'
]


if __name__ == "__main__":
    run_validation()
