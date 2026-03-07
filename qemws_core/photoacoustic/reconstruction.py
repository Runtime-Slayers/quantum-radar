"""
Photoacoustic 3D Reconstruction
Volumetric reconstruction from acoustic measurements

This module implements 3D reconstruction of target internal
structure from photoacoustic measurements.

The reconstruction pipeline:
1. Time-reversal propagation
2. SVD-based absorption recovery
3. Multi-wavelength unmixing
4. 3D volume rendering

Reference:
QEMWS Document Section 2.3.3: "3D Volumetric Reconstruction"
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, List, Tuple, Dict
import logging

logger = logging.getLogger("QEMWS.Photoacoustic.Reconstruction")


@dataclass
class VolumeData:
    """3D volumetric data"""
    data: np.ndarray  # (nx, ny, nz) array
    voxel_size_mm: float
    origin: np.ndarray  # (x, y, z) of first voxel
    shape: Tuple[int, int, int] = field(init=False)
    
    def __post_init__(self):
        self.shape = self.data.shape
    
    def get_slice(self, axis: int, index: int) -> np.ndarray:
        """Get 2D slice along specified axis"""
        if axis == 0:
            return self.data[index, :, :]
        elif axis == 1:
            return self.data[:, index, :]
        else:
            return self.data[:, :, index]
    
    def get_mip(self, axis: int) -> np.ndarray:
        """Get Maximum Intensity Projection along axis"""
        return np.max(self.data, axis=axis)
    
    def get_isosurface(self, threshold: float) -> np.ndarray:
        """Get voxels above threshold (for surface rendering)"""
        return self.data >= threshold


@dataclass
class ReconstructionConfig:
    """Reconstruction configuration"""
    # Grid parameters
    n_voxels_x: int = 64
    n_voxels_y: int = 64
    n_voxels_z: int = 64
    voxel_size_mm: float = 1.0
    
    # Reconstruction algorithm
    algorithm: str = "time_reversal"  # time_reversal, svd, filtered_backprojection
    
    # Regularization
    regularization: float = 1e-4
    n_iterations: int = 50
    
    # Filtering
    apply_lowpass: bool = True
    lowpass_cutoff_mhz: float = 5.0
    
    # Multi-wavelength
    n_wavelengths: int = 4
    wavelengths_nm: List[float] = field(default_factory=lambda: [700, 800, 900, 1000])


class PhotoacousticReconstructor:
    """
    3D Photoacoustic Reconstruction Engine
    
    Reconstructs 3D volumetric images from photoacoustic
    array measurements using multiple algorithms.
    """
    
    def __init__(
        self,
        sensor_positions: np.ndarray,
        config: Optional[ReconstructionConfig] = None,
        system_config: Optional[dict] = None
    ):
        """
        Initialize reconstructor
        
        Args:
            sensor_positions: (n_sensors, 3) array positions
            config: Reconstruction configuration
            system_config: System-wide configuration
        """
        self.sensor_positions = sensor_positions
        self.config = config or ReconstructionConfig()
        self.system_config = system_config or {}
        
        # Voxel grid
        self._voxel_grid = None
        self._generate_voxel_grid()
        
        # Pre-computed quantities
        self._delays = None
        self._weights = None
        self._precomputed = False
        
        # Statistics
        self._reconstructions = 0
        
        logger.info(f"Photoacoustic reconstructor initialized: "
                   f"{self.config.n_voxels_x}x{self.config.n_voxels_y}x{self.config.n_voxels_z}")
    
    def _generate_voxel_grid(self):
        """Generate 3D voxel coordinate grid"""
        nx = self.config.n_voxels_x
        ny = self.config.n_voxels_y
        nz = self.config.n_voxels_z
        vs = self.config.voxel_size_mm / 1000  # Convert to meters
        
        # Centered grid
        x = np.arange(nx) * vs - (nx - 1) * vs / 2
        y = np.arange(ny) * vs - (ny - 1) * vs / 2
        z = np.arange(nz) * vs - (nz - 1) * vs / 2
        
        self._voxel_grid = np.meshgrid(x, y, z, indexing='ij')
        self._origin = np.array([x[0], y[0], z[0]])
    
    def precompute(self, speed_of_sound: float = 343.0):
        """
        Precompute delays and weights for fast reconstruction
        
        Args:
            speed_of_sound: Speed of sound in m/s
        """
        logger.info("Precomputing reconstruction parameters...")
        
        nx, ny, nz = self.config.n_voxels_x, self.config.n_voxels_y, self.config.n_voxels_z
        n_sensors = len(self.sensor_positions)
        
        X, Y, Z = self._voxel_grid
        
        # Compute delays and weights for each sensor
        self._delays = np.zeros((n_sensors, nx, ny, nz))
        self._weights = np.zeros((n_sensors, nx, ny, nz))
        
        for i, sensor_pos in enumerate(self.sensor_positions):
            # Distance from each voxel to sensor
            dx = X - sensor_pos[0]
            dy = Y - sensor_pos[1]
            dz = Z - sensor_pos[2]
            distance = np.sqrt(dx**2 + dy**2 + dz**2)
            
            # Time delay (in seconds)
            self._delays[i] = distance / speed_of_sound
            
            # Weight (inverse distance, avoiding division by zero)
            self._weights[i] = 1.0 / (distance + 1e-6)
        
        # Normalize weights
        weight_sum = np.sum(self._weights, axis=0)
        self._weights /= (weight_sum + 1e-10)
        
        self._precomputed = True
        logger.info("Precomputation complete")
    
    def reconstruct(
        self,
        measurements: np.ndarray,
        sample_rate_hz: float,
        algorithm: Optional[str] = None
    ) -> VolumeData:
        """
        Reconstruct 3D volume from measurements
        
        Args:
            measurements: (n_sensors, n_samples) array data
            sample_rate_hz: Sample rate
            algorithm: Override algorithm selection
            
        Returns:
            VolumeData with reconstructed volume
        """
        algorithm = algorithm or self.config.algorithm
        
        if algorithm == "time_reversal":
            volume = self._reconstruct_time_reversal(measurements, sample_rate_hz)
        elif algorithm == "svd":
            volume = self._reconstruct_svd(measurements)
        elif algorithm == "filtered_backprojection":
            volume = self._reconstruct_fbp(measurements, sample_rate_hz)
        else:
            raise ValueError(f"Unknown algorithm: {algorithm}")
        
        # Apply post-processing
        if self.config.apply_lowpass:
            volume = self._apply_lowpass(volume)
        
        # Create volume data
        result = VolumeData(
            data=volume,
            voxel_size_mm=self.config.voxel_size_mm,
            origin=self._origin
        )
        
        self._reconstructions += 1
        
        return result
    
    def _reconstruct_time_reversal(
        self,
        measurements: np.ndarray,
        sample_rate_hz: float
    ) -> np.ndarray:
        """
        Time-reversal reconstruction
        
        Propagates measured signals backward in time to
        reconstruct the initial pressure distribution.
        """
        if not self._precomputed:
            self.precompute()
        
        n_sensors, n_samples = measurements.shape
        nx, ny, nz = self.config.n_voxels_x, self.config.n_voxels_y, self.config.n_voxels_z
        
        volume = np.zeros((nx, ny, nz))
        
        for i in range(n_sensors):
            # Convert delays to sample indices
            delay_samples = (self._delays[i] * sample_rate_hz).astype(int)
            delay_samples = np.clip(delay_samples, 0, n_samples - 1)
            
            # Time-reverse and accumulate
            # For each voxel, sample the measurement at the appropriate delay
            for ix in range(nx):
                for iy in range(ny):
                    for iz in range(nz):
                        idx = delay_samples[ix, iy, iz]
                        volume[ix, iy, iz] += measurements[i, n_samples - 1 - idx] * self._weights[i, ix, iy, iz]
        
        # Normalize
        volume /= n_sensors
        
        return volume
    
    def _reconstruct_svd(self, measurements: np.ndarray) -> np.ndarray:
        """
        SVD-based reconstruction
        
        Uses pre-computed transmission matrix pseudo-inverse.
        """
        from .transmission import TransmissionMatrix, SVDProcessor
        
        # Create transmission matrix
        trans_config = type('Config', (), {
            'n_voxels_x': self.config.n_voxels_x,
            'n_voxels_y': self.config.n_voxels_y,
            'n_voxels_z': self.config.n_voxels_z,
            'voxel_size_mm': self.config.voxel_size_mm,
            'speed_of_sound_m_s': 343.0,
            'gruneisen_parameter': 0.8,
            'regularization': self.config.regularization,
            'truncation_threshold': 1e-4
        })()
        
        trans_matrix = TransmissionMatrix(self.sensor_positions, trans_config)
        svd_proc = SVDProcessor(trans_matrix, trans_config)
        
        # Use peak values from measurements
        measurement_peaks = np.max(np.abs(measurements), axis=1)
        
        # Recover absorption
        absorption_flat = svd_proc.recover_absorption(measurement_peaks)
        
        # Reshape to 3D
        volume = absorption_flat.reshape(
            self.config.n_voxels_x,
            self.config.n_voxels_y,
            self.config.n_voxels_z
        )
        
        return volume
    
    def _reconstruct_fbp(
        self,
        measurements: np.ndarray,
        sample_rate_hz: float
    ) -> np.ndarray:
        """
        Filtered backprojection reconstruction
        
        Standard CT-style reconstruction with ramp filter.
        """
        if not self._precomputed:
            self.precompute()
        
        n_sensors, n_samples = measurements.shape
        
        # Apply ramp filter in frequency domain
        freq = np.fft.fftfreq(n_samples, 1/sample_rate_hz)
        ramp_filter = np.abs(freq)
        
        # Filter measurements
        filtered = np.zeros_like(measurements)
        for i in range(n_sensors):
            spectrum = np.fft.fft(measurements[i])
            filtered[i] = np.real(np.fft.ifft(spectrum * ramp_filter))
        
        # Backproject
        return self._reconstruct_time_reversal(filtered, sample_rate_hz)
    
    def _apply_lowpass(self, volume: np.ndarray) -> np.ndarray:
        """Apply 3D lowpass filter"""
        from scipy.ndimage import gaussian_filter
        
        # Sigma based on cutoff frequency
        sigma = 1.0  # voxels
        return gaussian_filter(volume, sigma=sigma)
    
    def reconstruct_multiwavelength(
        self,
        measurements_dict: Dict[float, np.ndarray],
        sample_rate_hz: float
    ) -> Dict[str, VolumeData]:
        """
        Multi-wavelength reconstruction for spectral unmixing
        
        Args:
            measurements_dict: {wavelength_nm: measurements}
            sample_rate_hz: Sample rate
            
        Returns:
            Dictionary of reconstructed volumes and unmixed components
        """
        volumes = {}
        
        # Reconstruct at each wavelength
        wavelengths = sorted(measurements_dict.keys())
        spectral_cube = []
        
        for wl in wavelengths:
            vol = self.reconstruct(measurements_dict[wl], sample_rate_hz)
            volumes[f"wavelength_{wl}nm"] = vol
            spectral_cube.append(vol.data)
        
        spectral_cube = np.stack(spectral_cube, axis=-1)
        
        # Simple spectral unmixing (assuming 2 chromophores)
        # In practice, would use known absorption spectra
        if len(wavelengths) >= 2:
            # Pseudo-inverse for unmixing
            # Assume chromophore1 absorbs more at shorter wavelengths
            # chromophore2 absorbs more at longer wavelengths
            unmixed_1 = np.mean(spectral_cube[..., :len(wavelengths)//2], axis=-1)
            unmixed_2 = np.mean(spectral_cube[..., len(wavelengths)//2:], axis=-1)
            
            volumes['chromophore_1'] = VolumeData(
                data=unmixed_1,
                voxel_size_mm=self.config.voxel_size_mm,
                origin=self._origin
            )
            volumes['chromophore_2'] = VolumeData(
                data=unmixed_2,
                voxel_size_mm=self.config.voxel_size_mm,
                origin=self._origin
            )
        
        return volumes
    
    def analyze_resolution(self) -> Dict[str, float]:
        """
        Analyze reconstruction resolution
        
        Returns:
            Resolution metrics
        """
        if not self._precomputed:
            self.precompute()
        
        # Create point source at center
        measurements = np.zeros((len(self.sensor_positions), 1000))
        center_delays = self._delays[:, 
                                     self.config.n_voxels_x//2,
                                     self.config.n_voxels_y//2,
                                     self.config.n_voxels_z//2]
        
        # Simulate point source response
        sample_rate = 25e6
        for i, delay in enumerate(center_delays):
            sample_idx = int(delay * sample_rate)
            if 0 <= sample_idx < 1000:
                measurements[i, sample_idx] = 1.0
        
        # Reconstruct
        vol = self.reconstruct(measurements, sample_rate)
        
        # Analyze PSF
        center = np.array(vol.shape) // 2
        
        # FWHM in each direction
        fwhm = {}
        for axis, name in enumerate(['x', 'y', 'z']):
            profile = vol.get_slice(axis, center[axis])
            center_profile = profile[center[(axis+1)%3], :]
            
            half_max = np.max(center_profile) / 2
            above_half = center_profile > half_max
            fwhm[name] = np.sum(above_half) * self.config.voxel_size_mm
        
        return {
            'fwhm_x_mm': fwhm['x'],
            'fwhm_y_mm': fwhm['y'],
            'fwhm_z_mm': fwhm['z'],
            'resolution_mm': np.mean([fwhm['x'], fwhm['y'], fwhm['z']])
        }
    
    def get_status(self) -> dict:
        """Get reconstructor status"""
        return {
            'precomputed': self._precomputed,
            'grid_shape': (self.config.n_voxels_x, self.config.n_voxels_y, self.config.n_voxels_z),
            'voxel_size_mm': self.config.voxel_size_mm,
            'algorithm': self.config.algorithm,
            'n_sensors': len(self.sensor_positions),
            'reconstructions': self._reconstructions
        }
