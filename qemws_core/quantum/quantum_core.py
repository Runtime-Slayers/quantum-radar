"""
Quantum Imaging Core
Main controller for QEMWS quantum imaging subsystem

Integrates:
- SPDC Source (entangled photon generation)
- Quantum Camera (signal photon detection)
- Entanglement Management
- Quantum Distillation (noise rejection)
"""

import numpy as np
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass
import logging
from datetime import datetime

from .spdc_source import SPDCSource, SPDCParameters
from .quantum_camera import QuantumCamera, CameraParameters, CameraFrame
from .entanglement import EntanglementManager, EntanglementState
from .distillation import QuantumDistillation, DistillationResult

logger = logging.getLogger("QEMWS.QuantumCore")


@dataclass
class QuantumImagingResult:
    """Result from quantum imaging cycle"""
    frame: CameraFrame
    distillation_result: DistillationResult
    entanglement_quality: float
    target_signature: np.ndarray
    wave_interaction_map: np.ndarray
    timestamp: datetime
    processing_time_ms: float


class QuantumImagingCore:
    """
    Quantum Imaging Core Controller
    
    Orchestrates the complete quantum imaging pipeline:
    
    1. SPDC Source generates entangled photon pairs
    2. Idler photons illuminate target (undetected)
    3. Signal photons detected by quantum camera
    4. Quantum correlations reveal target information
    5. Distillation extracts signal from noise
    
    This is the "imaging with undetected photons" that makes
    QEMWS unique - the detected photons never touch the target,
    making the system inherently stealthy.
    
    Reference:
    Lemos, G. B., et al. (2014). "Quantum imaging with undetected photons."
    Nature, 512(7515), 409-412.
    """
    
    def __init__(self, config: Optional[dict] = None):
        """
        Initialize Quantum Imaging Core
        
        Args:
            config: System configuration dictionary
        """
        self.config = config or {}
        
        # Initialize subsystems
        self.spdc_source = SPDCSource(config=config)
        self.camera = QuantumCamera(config=config)
        self.entanglement_mgr = EntanglementManager(config)
        self.distillation = QuantumDistillation(config)
        
        # State
        self._initialized = True
        self._hardware_started = False
        self._illuminating = False
        self._target_range_m = 0
        self._mode = 'quantum_illumination'
        
        # Buffers
        self._correlation_buffer = []
        self._frame_history = []
        
        # Statistics
        self._total_imaging_cycles = 0
        self._successful_detections = 0
        
        logger.info("Quantum Imaging Core created")
    
    def initialize(self) -> bool:
        """Initialize all quantum subsystems"""
        logger.info("Initializing Quantum Imaging Core...")
        
        try:
            # Initialize camera
            if not self.camera.initialize():
                logger.error("Camera initialization failed")
                return False
            
            # Start SPDC source
            if not self.spdc_source.start():
                logger.error("SPDC source start failed")
                return False
            
            self._initialized = True
            self._hardware_started = True
            logger.info("Quantum Imaging Core initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Initialization error: {e}")
            return False
    
    def calibrate(self) -> bool:
        """Calibrate quantum imaging system"""
        logger.info("Calibrating quantum imaging system...")
        
        # Camera calibration (dark frame, flat field)
        self.camera.calibrate()
        
        # Verify entanglement quality
        test_states = self.entanglement_mgr.create_entangled_state(100)
        avg_fidelity = np.mean([s.fidelity for s in test_states])
        logger.info(f"Entanglement fidelity: {avg_fidelity:.3f}")
        
        if avg_fidelity < 0.85:
            logger.warning("Low entanglement fidelity - check alignment")
        
        # Optimize distillation parameters
        cal_frames = [self.camera.acquire_frame().processed_image for _ in range(10)]
        self.distillation.optimize_parameters(cal_frames)
        
        logger.info("Calibration complete")
        return True
    
    def begin_illumination(self, track) -> bool:
        """
        Begin target illumination with idler photons
        
        Args:
            track: Target track object
            
        Returns:
            True if illumination started successfully
        """
        if not self._initialized:
            raise RuntimeError("System not initialized")
        
        self._target_range_m = track.range_m
        self._illuminating = True
        
        # Adjust SPDC power based on range
        # More power needed for longer ranges due to atmospheric loss
        range_factor = min(2.0, track.range_m / 10000)  # Scale up to 2x for 20km
        base_power = 300  # mW
        self.spdc_source.set_pump_power(base_power * (1 + range_factor))
        
        logger.info(f"Illumination started: range={track.range_m/1000:.1f}km")
        return True
    
    def stop_illumination(self):
        """Stop target illumination"""
        self._illuminating = False
        logger.info("Illumination stopped")
    
    def get_frame(self) -> CameraFrame:
        """
        Get single frame from quantum camera
        
        Returns:
            CameraFrame with raw and processed data
        """
        return self.camera.acquire_frame()
    
    def imaging_cycle(
        self,
        n_photon_pairs: int = 10000,
        integration_frames: int = 10
    ) -> QuantumImagingResult:
        """
        Perform complete quantum imaging cycle
        
        This is the core imaging operation:
        1. Generate entangled pairs
        2. Send idlers to target
        3. Detect signals
        4. Correlate for image
        5. Distill to enhance SNR
        
        Args:
            n_photon_pairs: Number of photon pairs per frame
            integration_frames: Number of frames to integrate
            
        Returns:
            QuantumImagingResult with processed image data
        """
        import time
        start_time = time.time()
        
        if not self._initialized:
            raise RuntimeError("System not initialized")
        
        # Generate entangled photon pairs
        photon_pairs = list(self.spdc_source.generate_pairs(
            duration_sec=integration_frames / 100  # 10ms per frame
        ))
        
        # Create entanglement states
        entanglement_states = self.entanglement_mgr.create_entangled_state(len(photon_pairs))
        
        # Propagate entanglement through atmosphere
        if self._target_range_m > 0:
            propagated_states = [
                self.entanglement_mgr.propagate_entanglement(
                    state, self._target_range_m * 2, 100  # Round trip
                )
                for state in entanglement_states
            ]
        else:
            propagated_states = entanglement_states
        
        # Average entanglement quality
        avg_entanglement = np.mean([s.fidelity for s in propagated_states])
        
        # Acquire frames
        frames = []
        for _ in range(integration_frames):
            frame = self.camera.acquire_frame()
            frames.append(frame.processed_image)
        
        # Build correlation data from entanglement
        correlation_data = self._build_correlation_data(photon_pairs, propagated_states)
        
        # Apply quantum distillation
        distilled, distill_result = self.distillation.distill_sequence(
            frames, 
            [correlation_data] * len(frames)
        )
        
        # Extract target signature
        target_signature = self._extract_target_signature(distilled)
        
        # Compute wave interaction map
        wave_interaction_map = self._compute_wave_interaction(distilled, target_signature)
        
        processing_time = (time.time() - start_time) * 1000
        
        self._total_imaging_cycles += 1
        if distill_result.output_snr > 5:
            self._successful_detections += 1
        
        return QuantumImagingResult(
            frame=frames[-1] if frames else None,
            distillation_result=distill_result,
            entanglement_quality=avg_entanglement,
            target_signature=target_signature,
            wave_interaction_map=wave_interaction_map,
            timestamp=datetime.now(),
            processing_time_ms=processing_time
        )
    
    def _build_correlation_data(
        self,
        photon_pairs: list,
        entanglement_states: list
    ) -> np.ndarray:
        """Build correlation matrix from photon pairs and entanglement"""
        n = len(photon_pairs)
        if n == 0:
            return np.ones((64, 64))
        
        # Extract phases and fidelities
        phases = np.array([p.relative_phase for p in photon_pairs[:min(n, 1000)]])
        fidelities = np.array([s.fidelity for s in entanglement_states[:min(n, 1000)]])
        
        # Build 2D correlation map (simplified)
        size = 64
        correlation = np.zeros((size, size))
        
        for i, (phase, fidelity) in enumerate(zip(phases, fidelities)):
            # Map phase to position
            x = int((phase / (2 * np.pi)) * size) % size
            y = i % size
            correlation[y, x] += fidelity
        
        # Normalize
        if correlation.max() > 0:
            correlation /= correlation.max()
        
        return correlation
    
    def _extract_target_signature(self, image: np.ndarray) -> np.ndarray:
        """Extract target signature from distilled image"""
        # Threshold to find target regions
        threshold = np.percentile(image, 95)
        target_mask = image > threshold
        
        # Extract signature profile
        if np.any(target_mask):
            # Centroid
            y_coords, x_coords = np.where(target_mask)
            cy, cx = int(np.mean(y_coords)), int(np.mean(x_coords))
            
            # Extract radial profile
            max_radius = min(50, min(cy, cx, image.shape[0]-cy, image.shape[1]-cx))
            profile = np.zeros(max_radius)
            
            for r in range(max_radius):
                # Sample at radius r
                angles = np.linspace(0, 2*np.pi, 36)
                values = []
                for angle in angles:
                    y = int(cy + r * np.sin(angle))
                    x = int(cx + r * np.cos(angle))
                    if 0 <= y < image.shape[0] and 0 <= x < image.shape[1]:
                        values.append(image[y, x])
                profile[r] = np.mean(values) if values else 0
            
            return profile
        
        return np.zeros(50)
    
    def _compute_wave_interaction(
        self,
        image: np.ndarray,
        signature: np.ndarray
    ) -> np.ndarray:
        """
        Compute wave-target interaction map
        
        This shows WHERE the wave energy is being absorbed or reflected.
        Key QEMWS capability - visualizing wave propagation path.
        """
        # Interaction strength based on image intensity
        interaction = image.copy().astype(float)
        
        # Normalize
        if interaction.max() > 0:
            interaction /= interaction.max()
        
        # Highlight absorption regions (high interaction)
        interaction = np.power(interaction, 0.5)  # Gamma correction
        
        return interaction
    
    def holographic_imaging(
        self,
        n_phase_steps: int = 4,
        integration_per_step: int = 5
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Perform quantum holographic imaging
        
        Uses phase-shifting holography with quantum correlations
        to reconstruct both amplitude and phase of target.
        
        Reference:
        Töpfer, S., et al. (2022). "Quantum holography with undetected light."
        Science Advances, 8(2), eabl4301.
        
        Args:
            n_phase_steps: Number of phase steps (typically 4)
            integration_per_step: Frames per phase step
            
        Returns:
            (amplitude_image, phase_image)
        """
        logger.info(f"Holographic imaging: {n_phase_steps} steps")
        
        # Acquire frames at each phase step
        phase_steps = [2 * np.pi * i / n_phase_steps for i in range(n_phase_steps)]
        step_images = []
        
        for phase in phase_steps:
            # Acquire with reference phase
            frames = [
                self.camera.acquire_frame(phase_reference=phase)
                for _ in range(integration_per_step)
            ]
            
            # Average
            avg = np.mean([f.processed_image for f in frames], axis=0)
            step_images.append(avg)
        
        # Phase-shifting holography reconstruction
        # I(φ) = I0 + Ic*cos(Δφ - φ) + Is*sin(Δφ - φ)
        
        I = np.array(step_images)
        
        if n_phase_steps == 4:
            # 4-step algorithm: φ = atan2(I4-I2, I1-I3)
            amplitude = 0.5 * np.sqrt((I[0] - I[2])**2 + (I[1] - I[3])**2)
            phase = np.arctan2(I[3] - I[1], I[0] - I[2])
        else:
            # General N-step algorithm
            cos_sum = np.sum(I * np.cos(phase_steps)[:, np.newaxis, np.newaxis], axis=0)
            sin_sum = np.sum(I * np.sin(phase_steps)[:, np.newaxis, np.newaxis], axis=0)
            amplitude = (2/n_phase_steps) * np.sqrt(cos_sum**2 + sin_sum**2)
            phase = np.arctan2(sin_sum, cos_sum)
        
        logger.info("Holographic reconstruction complete")
        
        return amplitude, phase
    
    def is_initialized(self) -> bool:
        """Check if quantum imaging core is initialized."""
        return self._initialized
    
    def set_mode(self, mode: str):
        """Set quantum imaging operating mode."""
        self._mode = str(mode)
        logger.info(f"Quantum imaging mode set to: {self._mode}")
    
    def capture_frame(self, exposure_time: float = 0.001) -> Dict[str, Any]:
        """Capture and distill a quantum imaging frame."""
        if not self._hardware_started:
            self.initialize()
        cam_result = self.camera.capture_frame(exposure_time=exposure_time)
        sig = cam_result['signal_image']
        n_coinc = cam_result['n_coincidences']
        # Extract up to 3 coincidence peak coordinates without scanning millions of indices
        coinc = cam_result['coincidences']
        sub = coinc[::32, ::32]
        coords = np.argwhere(sub > 0)
        detections = []
        if len(coords) > 0:
            step = max(1, len(coords) // 3)
            for idx in range(0, min(len(coords), step * 3), step):
                cy, cx = coords[idx] * 32
                detections.append(np.array([float(cx) * 20.0 + 1000.0, float(cy) * 20.0 + 500.0, 1500.0]))
        return {
            'mode': self._mode,
            'frame': cam_result['frame'],
            'signal_image': sig,
            'idler_image': cam_result['idler_image'],
            'n_coincidences': n_coinc,
            'coincidences': detections,
            'snr': cam_result['snr'],
        }
    
    def get_status(self) -> Dict[str, Any]:
        """Get concise subsystem status."""
        return {
            'initialized': self._initialized,
            'mode': self._mode,
            'ready': self.is_ready(),
            'illuminating': self._illuminating,
            'spdc_active': self.spdc_source.is_active,
            'camera_ready': self.camera.is_ready(),
        }
    
    def is_ready(self) -> bool:
        """Check if system is ready for imaging"""
        return self._initialized and self.spdc_source.is_active and self.camera.is_ready()
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get comprehensive statistics"""
        return {
            'initialized': self._initialized,
            'illuminating': self._illuminating,
            'target_range_m': self._target_range_m,
            'total_imaging_cycles': self._total_imaging_cycles,
            'successful_detections': self._successful_detections,
            'detection_rate': self._successful_detections / max(1, self._total_imaging_cycles),
            'spdc': self.spdc_source.get_statistics(),
            'camera': self.camera.get_statistics(),
            'entanglement': self.entanglement_mgr.get_statistics(),
            'distillation': self.distillation.get_statistics()
        }
    
    def stop(self):
        """Stop all quantum operations"""
        self.stop_illumination()
        self.spdc_source.stop()
        logger.info("Quantum imaging stopped")
    
    def shutdown(self):
        """Shutdown quantum imaging system"""
        logger.info("Shutting down Quantum Imaging Core...")
        self.stop()
        self.camera.shutdown()
        self._initialized = False
        logger.info("Quantum Imaging Core shutdown complete")
