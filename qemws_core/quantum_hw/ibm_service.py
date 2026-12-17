"""
IBM Quantum Service Connection
Interface to IBM Quantum Experience

Provides connection management and backend
selection for QEMWS quantum operations.

Reference:
User has IBM Quantum machine access for
real quantum hardware execution.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from enum import Enum, auto
import logging

logger = logging.getLogger("QEMWS.QuantumHW.IBMService")

# Try to import Qiskit
try:
    from qiskit import QuantumCircuit
    from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
    QISKIT_AVAILABLE = True
except ImportError:
    QISKIT_AVAILABLE = False
    logger.warning("Qiskit not available - quantum circuit features disabled")

try:
    from qiskit_ibm_runtime import QiskitRuntimeService, Session, Sampler, Estimator
    IBM_RUNTIME_AVAILABLE = True
except ImportError:
    IBM_RUNTIME_AVAILABLE = False
    logger.debug("qiskit-ibm-runtime not installed - local simulator mode active")


class QuantumBackend(Enum):
    """Available quantum backends"""
    SIMULATOR = "ibmq_qasm_simulator"
    BRISBANE = "ibm_brisbane"
    OSAKA = "ibm_osaka"
    KYOTO = "ibm_kyoto"
    SHERBROOKE = "ibm_sherbrooke"
    NAZCA = "ibm_nazca"
    CUSCO = "ibm_cusco"


@dataclass
class BackendInfo:
    """Quantum backend information"""
    name: str
    n_qubits: int
    operational: bool
    pending_jobs: int
    processor_type: str
    avg_t1_us: float  # Coherence time T1
    avg_t2_us: float  # Coherence time T2
    avg_cx_error: float  # Two-qubit gate error


class IBMQuantumService:
    """
    IBM Quantum Service Interface
    
    Manages connection to IBM Quantum Experience
    and provides backend selection for QEMWS.
    
    Features:
    - Account authentication
    - Backend discovery
    - Job management
    - Resource allocation
    
    Reference:
    QEMWS Document: Quantum imaging requires
    real quantum hardware for optimal performance.
    """
    
    def __init__(
        self,
        channel: str = "ibm_quantum",
        instance: str = "ibm-q/open/main"
    ):
        """
        Initialize IBM Quantum service
        
        Args:
            channel: Service channel (ibm_quantum, ibm_cloud)
            instance: Hub/group/project instance
        """
        self.channel = channel
        self.instance = instance
        
        self._service = None
        self._backends: Dict[str, Any] = {}
        self._selected_backend = None
        self._session = None
        
        self._connected = False
        
        logger.info("IBM Quantum service interface initialized")
    
    def connect(self, token: Optional[str] = None) -> bool:
        """
        Connect to IBM Quantum service
        
        Args:
            token: API token (or uses saved credentials)
            
        Returns:
            Connection success
        """
        if not QISKIT_AVAILABLE or not IBM_RUNTIME_AVAILABLE:
            logger.warning("IBM Quantum Runtime not available - using local simulator mode")
            return False
        
        try:
            if token:
                # Save and use new token
                QiskitRuntimeService.save_account(
                    channel=self.channel,
                    token=token,
                    overwrite=True
                )
            
            self._service = QiskitRuntimeService(
                channel=self.channel,
                instance=self.instance
            )
            
            self._connected = True
            logger.info("Connected to IBM Quantum service")
            
            # Discover backends
            self._discover_backends()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect: {e}")
            return False
    
    def _discover_backends(self):
        """Discover available backends"""
        if not self._connected or self._service is None:
            return
        
        try:
            backends = self._service.backends()
            
            for backend in backends:
                self._backends[backend.name] = backend
                logger.debug(f"Found backend: {backend.name}")
            
            logger.info(f"Discovered {len(self._backends)} backends")
            
        except Exception as e:
            logger.error(f"Backend discovery failed: {e}")
    
    def get_backend_info(self, backend_name: str) -> Optional[BackendInfo]:
        """Get detailed backend information"""
        if backend_name not in self._backends:
            return None
        
        backend = self._backends[backend_name]
        
        try:
            config = backend.configuration()
            status = backend.status()
            properties = backend.properties()
            
            # Calculate average metrics
            if properties:
                t1_values = [q.t1 for q in properties.qubits if q.t1]
                t2_values = [q.t2 for q in properties.qubits if q.t2]
                avg_t1 = np.mean(t1_values) * 1e6 if t1_values else 0
                avg_t2 = np.mean(t2_values) * 1e6 if t2_values else 0
                
                # Average CX error
                cx_errors = []
                for gate in properties.gates:
                    if gate.gate == 'cx':
                        cx_errors.extend([p.value for p in gate.parameters if p.name == 'gate_error'])
                avg_cx = np.mean(cx_errors) if cx_errors else 0
            else:
                avg_t1, avg_t2, avg_cx = 0, 0, 0
            
            return BackendInfo(
                name=backend_name,
                n_qubits=config.n_qubits,
                operational=status.operational,
                pending_jobs=status.pending_jobs,
                processor_type=config.processor_type if hasattr(config, 'processor_type') else 'unknown',
                avg_t1_us=avg_t1,
                avg_t2_us=avg_t2,
                avg_cx_error=avg_cx
            )
            
        except Exception as e:
            logger.error(f"Failed to get backend info: {e}")
            return None
    
    def select_backend(
        self,
        backend_name: Optional[str] = None,
        min_qubits: int = 5,
        prefer_least_busy: bool = True
    ) -> Optional[str]:
        """
        Select quantum backend
        
        Args:
            backend_name: Specific backend name
            min_qubits: Minimum required qubits
            prefer_least_busy: Select least busy if no name given
            
        Returns:
            Selected backend name
        """
        if not self._connected:
            logger.error("Not connected to IBM Quantum")
            return None
        
        if backend_name:
            if backend_name in self._backends:
                self._selected_backend = self._backends[backend_name]
                logger.info(f"Selected backend: {backend_name}")
                return backend_name
            else:
                logger.error(f"Backend not found: {backend_name}")
                return None
        
        # Auto-select
        try:
            if prefer_least_busy:
                from qiskit_ibm_runtime import least_busy
                suitable = [
                    b for b in self._backends.values()
                    if b.configuration().n_qubits >= min_qubits
                    and b.status().operational
                ]
                if suitable:
                    self._selected_backend = least_busy(suitable)
                    logger.info(f"Auto-selected backend: {self._selected_backend.name}")
                    return self._selected_backend.name
            
            # Fallback to simulator
            if QuantumBackend.SIMULATOR.value in self._backends:
                self._selected_backend = self._backends[QuantumBackend.SIMULATOR.value]
                return self._selected_backend.name
            
        except Exception as e:
            logger.error(f"Backend selection failed: {e}")
        
        return None
    
    def get_available_backends(self) -> List[str]:
        """Get list of available backend names"""
        return list(self._backends.keys())
    
    def get_operational_backends(self) -> List[str]:
        """Get list of operational backends"""
        operational = []
        for name, backend in self._backends.items():
            try:
                if backend.status().operational:
                    operational.append(name)
            except:
                pass
        return operational
    
    def start_session(self) -> bool:
        """Start runtime session for batch execution"""
        if not self._connected or self._selected_backend is None:
            logger.error("Must connect and select backend first")
            return False
        
        try:
            self._session = Session(
                service=self._service,
                backend=self._selected_backend
            )
            logger.info("Runtime session started")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start session: {e}")
            return False
    
    def close_session(self):
        """Close runtime session"""
        if self._session:
            self._session.close()
            self._session = None
            logger.info("Runtime session closed")
    
    def get_sampler(self):
        """Get Sampler primitive"""
        if not QISKIT_AVAILABLE:
            return None
        
        if self._session:
            return Sampler(session=self._session)
        elif self._selected_backend:
            return Sampler(backend=self._selected_backend)
        return None
    
    def get_estimator(self):
        """Get Estimator primitive"""
        if not QISKIT_AVAILABLE:
            return None
        
        if self._session:
            return Estimator(session=self._session)
        elif self._selected_backend:
            return Estimator(backend=self._selected_backend)
        return None
    
    def transpile_circuit(
        self,
        circuit,
        optimization_level: int = 1
    ):
        """
        Transpile circuit for selected backend
        
        Args:
            circuit: Qiskit QuantumCircuit
            optimization_level: 0-3 optimization level
            
        Returns:
            Transpiled circuit
        """
        if not QISKIT_AVAILABLE or self._selected_backend is None:
            return circuit
        
        try:
            pm = generate_preset_pass_manager(
                backend=self._selected_backend,
                optimization_level=optimization_level
            )
            return pm.run(circuit)
            
        except Exception as e:
            logger.error(f"Transpilation failed: {e}")
            return circuit
    
    def is_connected(self) -> bool:
        """Check whether IBM Quantum Runtime service is connected."""
        return bool(self._connected)

    def get_status(self) -> Dict[str, Any]:
        """Get service status"""
        status = {
            'connected': self._connected,
            'channel': self.channel,
            'instance': self.instance,
            'available_backends': len(self._backends),
            'selected_backend': self._selected_backend.name if self._selected_backend else None,
            'session_active': self._session is not None
        }
        
        if self._selected_backend:
            try:
                backend_status = self._selected_backend.status()
                status['backend_operational'] = backend_status.operational
                status['backend_pending_jobs'] = backend_status.pending_jobs
            except:
                pass
        
        return status
    
    def disconnect(self):
        """Disconnect from service"""
        self.close_session()
        self._service = None
        self._connected = False
        self._backends.clear()
        self._selected_backend = None
        logger.info("Disconnected from IBM Quantum")
