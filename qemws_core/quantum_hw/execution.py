"""
Quantum Execution Manager
Job execution and result processing

Manages quantum circuit execution on IBM
Quantum hardware and simulators.

Reference:
QEMWS Document: Real-time quantum processing
for defense applications.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
import logging
import time

logger = logging.getLogger("QEMWS.QuantumHW.Execution")

# Try to import Qiskit
try:
    from qiskit import QuantumCircuit
    QISKIT_AVAILABLE = True
except ImportError:
    QISKIT_AVAILABLE = False

try:
    from qiskit_ibm_runtime import Sampler, Estimator, Options
    from qiskit.primitives import PrimitiveResult
    IBM_RUNTIME_AVAILABLE = True
except ImportError:
    IBM_RUNTIME_AVAILABLE = False

try:
    from qiskit_aer import AerSimulator
    AER_AVAILABLE = True
except ImportError:
    AER_AVAILABLE = False


@dataclass
class JobResult:
    """Quantum job result"""
    job_id: str
    success: bool
    counts: Dict[str, int]
    quasi_probabilities: Optional[Dict[str, float]] = None
    execution_time_s: float = 0.0
    shots: int = 0
    backend: str = ""
    error_message: Optional[str] = None


@dataclass
class ExecutionConfig:
    """Execution configuration"""
    shots: int = 4000
    optimization_level: int = 1
    resilience_level: int = 1  # Error mitigation
    max_execution_time_s: float = 300.0
    dynamical_decoupling: bool = True


class QuantumExecutor:
    """
    Quantum Circuit Executor
    
    Manages execution of quantum circuits on
    IBM Quantum backends with error mitigation.
    
    Features:
    - Job submission and monitoring
    - Result processing
    - Error mitigation options
    - Execution statistics
    """
    
    def __init__(
        self,
        ibm_service: Any = None,
        config: Optional[ExecutionConfig] = None,
        use_simulator: bool = False
    ):
        """
        Initialize executor
        
        Args:
            ibm_service: IBMQuantumService instance (optional in simulator mode)
            config: Execution configuration
            use_simulator: Use local Aer simulator when True
        """
        self.ibm_service = ibm_service
        self.use_simulator = use_simulator or (ibm_service is None)
        self.config = config or ExecutionConfig()
        self._aer_sim = AerSimulator() if (self.use_simulator and AER_AVAILABLE) else None
        
        # Job tracking
        self._submitted_jobs: Dict[str, Any] = {}
        self._completed_jobs: List[JobResult] = []
        
        # Statistics
        self._total_jobs = 0
        self._successful_jobs = 0
        self._total_shots = 0
        
        logger.info("Quantum executor initialized")
    
    def execute_circuit(
        self,
        circuit: 'QuantumCircuit',
        shots: Optional[int] = None
    ) -> Optional[JobResult]:
        """
        Execute a quantum circuit
        
        Args:
            circuit: Circuit to execute
            shots: Number of shots (overrides config)
            
        Returns:
            Job result
        """
        if not QISKIT_AVAILABLE:
            logger.error("Qiskit not available")
            return None
        
        shots = shots or self.config.shots
        
        if self.use_simulator and self._aer_sim is not None:
            start_time = time.time()
            qc = circuit.copy()
            if qc.num_clbits == 0:
                qc.measure_all()
            job = self._aer_sim.run(qc, shots=shots)
            counts = job.result().get_counts()
            exec_time = time.time() - start_time
            job_result = JobResult(
                job_id=f"aer_{int(start_time * 1000)}",
                success=True,
                counts=counts,
                quasi_probabilities=self._counts_to_probs(counts, shots),
                execution_time_s=exec_time,
                shots=shots,
                backend="aer_simulator"
            )
            self._completed_jobs.append(job_result)
            self._total_jobs += 1
            self._successful_jobs += 1
            self._total_shots += shots
            return job_result
        
        if self.ibm_service is None:
            logger.error("No IBM service configured")
            return None
        
        sampler = self.ibm_service.get_sampler()
        if sampler is None:
            logger.error("No sampler available")
            return None
        
        try:
            start_time = time.time()
            
            # Transpile circuit
            transpiled = self.ibm_service.transpile_circuit(
                circuit,
                optimization_level=self.config.optimization_level
            )
            
            # Execute
            job = sampler.run([transpiled], shots=shots)
            result = job.result()
            
            execution_time = time.time() - start_time
            
            # Process result
            quasi_dist = result[0].data.meas.get_counts() if hasattr(result[0].data, 'meas') else {}
            
            job_result = JobResult(
                job_id=job.job_id() if hasattr(job, 'job_id') else str(id(job)),
                success=True,
                counts=quasi_dist,
                quasi_probabilities=self._counts_to_probs(quasi_dist, shots),
                execution_time_s=execution_time,
                shots=shots,
                backend=self.ibm_service._selected_backend.name if self.ibm_service._selected_backend else "unknown"
            )
            
            self._completed_jobs.append(job_result)
            self._total_jobs += 1
            self._successful_jobs += 1
            self._total_shots += shots
            
            logger.info(f"Job completed in {execution_time:.2f}s")
            return job_result
            
        except Exception as e:
            logger.error(f"Execution failed: {e}")
            return JobResult(
                job_id="failed",
                success=False,
                counts={},
                error_message=str(e)
            )

    def execute(
        self,
        circuit: 'QuantumCircuit',
        shots: Optional[int] = None,
    ) -> Optional[JobResult]:
        """Alias for ``execute_circuit``."""
        return self.execute_circuit(circuit, shots=shots)
    
    def execute_circuits_batch(
        self,
        circuits: List['QuantumCircuit'],
        shots: Optional[int] = None
    ) -> List[JobResult]:
        """
        Execute multiple circuits in batch
        
        Args:
            circuits: List of circuits
            shots: Shots per circuit
            
        Returns:
            List of results
        """
        results = []
        
        for i, circuit in enumerate(circuits):
            logger.info(f"Executing circuit {i+1}/{len(circuits)}")
            result = self.execute_circuit(circuit, shots)
            results.append(result)
        
        return results
    
    def execute_with_estimation(
        self,
        circuit: 'QuantumCircuit',
        observables: List[Any],
        shots: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Execute with expectation value estimation
        
        Args:
            circuit: Parameterized circuit
            observables: Observables to measure
            shots: Number of shots
            
        Returns:
            Estimation results
        """
        if not QISKIT_AVAILABLE:
            return None
        
        estimator = self.ibm_service.get_estimator()
        if estimator is None:
            logger.error("No estimator available")
            return None
        
        try:
            job = estimator.run([(circuit, observables)])
            result = job.result()
            
            return {
                'values': [r.data.evs for r in result],
                'metadata': [r.metadata for r in result]
            }
            
        except Exception as e:
            logger.error(f"Estimation failed: {e}")
            return None
    
    def _counts_to_probs(
        self,
        counts: Dict[str, int],
        total_shots: int
    ) -> Dict[str, float]:
        """Convert counts to probabilities"""
        if total_shots == 0:
            return {}
        
        return {k: v / total_shots for k, v in counts.items()}
    
    def analyze_result(
        self,
        result: JobResult
    ) -> Dict[str, Any]:
        """
        Analyze job result
        
        Args:
            result: Job result to analyze
            
        Returns:
            Analysis dict
        """
        if not result.success or not result.counts:
            return {'error': 'No valid results'}
        
        counts = result.counts
        total = sum(counts.values())
        probs = {k: v / total for k, v in counts.items()}
        
        # Calculate statistics
        n_outcomes = len(counts)
        max_outcome = max(counts, key=counts.get)
        max_prob = probs[max_outcome]
        
        # Entropy
        entropy = -sum(p * np.log2(p) for p in probs.values() if p > 0)
        
        # Parity statistics
        even_parity = sum(v for k, v in counts.items() if k.count('1') % 2 == 0)
        odd_parity = total - even_parity
        
        return {
            'n_outcomes': n_outcomes,
            'total_shots': total,
            'max_outcome': max_outcome,
            'max_probability': max_prob,
            'entropy': entropy,
            'even_parity_fraction': even_parity / total,
            'odd_parity_fraction': odd_parity / total
        }
    
    def extract_coincidence_counts(
        self,
        result: JobResult,
        signal_bits: List[int],
        idler_bits: List[int]
    ) -> Dict[str, int]:
        """
        Extract coincidence counts for quantum imaging
        
        Coincidences occur when signal and idler
        measurements correlate.
        
        Args:
            result: Job result
            signal_bits: Signal qubit indices
            idler_bits: Idler qubit indices
            
        Returns:
            Coincidence counts
        """
        coincidences = {}
        
        for outcome, count in result.counts.items():
            # Reverse for Qiskit convention
            bits = outcome[::-1]
            
            signal_val = ''.join(bits[i] for i in signal_bits)
            idler_val = ''.join(bits[i] for i in idler_bits)
            
            # Coincidence when signal matches idler
            if signal_val == idler_val:
                key = signal_val
                coincidences[key] = coincidences.get(key, 0) + count
        
        return coincidences

    def extract_coincidences(
        self,
        result_or_counts: Any,
        signal_bits: Optional[List[int]] = None,
        idler_bits: Optional[List[int]] = None,
    ) -> Dict[str, int]:
        """Extract signal-idler coincidence counts from a ``JobResult`` or counts dict."""
        if isinstance(result_or_counts, dict):
            res = JobResult(job_id="counts", success=True, counts=result_or_counts)
        else:
            res = result_or_counts
        sig = [0] if signal_bits is None else signal_bits
        idl = [1] if idler_bits is None else idler_bits
        return self.extract_coincidence_counts(res, sig, idl)
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get execution statistics"""
        return {
            'total_jobs': self._total_jobs,
            'successful_jobs': self._successful_jobs,
            'success_rate': self._successful_jobs / max(self._total_jobs, 1),
            'total_shots': self._total_shots,
            'completed_jobs': len(self._completed_jobs)
        }
    
    def get_recent_jobs(self, n: int = 10) -> List[JobResult]:
        """Get recent job results"""
        return self._completed_jobs[-n:]
    
    def clear_history(self):
        """Clear job history"""
        self._completed_jobs.clear()
