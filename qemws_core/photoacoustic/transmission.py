"""
Photoacoustic Transmission Matrix
SVD-based absorption recovery from acoustic measurements

This module implements the forward model for photoacoustic
imaging, computing the transmission matrix that relates
optical absorption distribution to measured acoustic signals.

The transmission matrix K enables recovery of absorption μ_a:
    p = K * μ_a

where p is measured pressure and μ_a is absorption coefficient.

Reference:
QEMWS Document Section 2.3.2: "SVD Absorption Matrix Recovery"
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, List, Tuple
import logging

logger = logging.getLogger("QEMWS.Photoacoustic.Transmission")


@dataclass
class TransmissionConfig:
    """Transmission matrix configuration"""
    # Voxel grid
    n_voxels_x: int = 64
    n_voxels_y: int = 64
    n_voxels_z: int = 64
    voxel_size_mm: float = 1.0
    
    # Physical parameters
    speed_of_sound_m_s: float = 343.0
    gruneisen_parameter: float = 0.8  # Thermoelastic coupling
    
    # SVD parameters
    regularization: float = 1e-6
    truncation_threshold: float = 1e-4


@dataclass
class SVDResult:
    """SVD decomposition result"""
    U: np.ndarray  # Left singular vectors (sensor space)
    S: np.ndarray  # Singular values
    Vh: np.ndarray  # Right singular vectors (voxel space)
    rank: int
    condition_number: float


class TransmissionMatrix:
    """
    Photoacoustic Transmission Matrix
    
    Computes the forward model matrix K that maps absorption
    distribution to measured acoustic signals at the array.
    
    K(i,j) = response at sensor i due to unit absorption at voxel j
    """
    
    def __init__(
        self,
        sensor_positions: np.ndarray,
        config: Optional[TransmissionConfig] = None
    ):
        """
        Initialize transmission matrix
        
        Args:
            sensor_positions: (n_sensors, 3) array of positions
            config: Transmission configuration
        """
        self.sensor_positions = sensor_positions
        self.config = config or TransmissionConfig()
        
        # Voxel grid
        self._voxel_positions = None
        self._n_voxels = 0
        self._n_sensors = len(sensor_positions)
        
        # Transmission matrix
        self._K = None
        self._K_computed = False
        
        # SVD decomposition
        self._svd_result = None
        
        # Initialize voxel grid
        self._generate_voxel_grid()
        
        logger.info(f"Transmission matrix: {self._n_sensors} sensors, {self._n_voxels} voxels")
    
    def _generate_voxel_grid(self):
        """Generate 3D voxel grid"""
        nx = self.config.n_voxels_x
        ny = self.config.n_voxels_y
        nz = self.config.n_voxels_z
        voxel_size = self.config.voxel_size_mm / 1000  # Convert to meters
        
        # Create coordinate arrays
        x = np.arange(nx) * voxel_size - (nx - 1) * voxel_size / 2
        y = np.arange(ny) * voxel_size - (ny - 1) * voxel_size / 2
        z = np.arange(nz) * voxel_size - (nz - 1) * voxel_size / 2
        
        # Create 3D grid
        X, Y, Z = np.meshgrid(x, y, z, indexing='ij')
        
        # Flatten to (n_voxels, 3) array
        self._voxel_positions = np.column_stack([
            X.ravel(), Y.ravel(), Z.ravel()
        ])
        
        self._n_voxels = len(self._voxel_positions)
    
    def compute(self) -> np.ndarray:
        """
        Compute transmission matrix
        
        Returns:
            K: (n_sensors, n_voxels) transmission matrix
        """
        logger.info("Computing transmission matrix...")
        
        c = self.config.speed_of_sound_m_s
        gamma = self.config.gruneisen_parameter
        
        K = np.zeros((self._n_sensors, self._n_voxels))
        
        for i, sensor_pos in enumerate(self.sensor_positions):
            for j, voxel_pos in enumerate(self._voxel_positions):
                # Distance from voxel to sensor
                r = np.linalg.norm(sensor_pos - voxel_pos)
                
                if r > 1e-6:
                    # Green's function for acoustic propagation
                    # Simplified: p = γ * μ_a * H / (4πr)
                    # where H is deposited heat, proportional to fluence
                    K[i, j] = gamma / (4 * np.pi * r)
        
        self._K = K
        self._K_computed = True
        
        logger.info(f"Transmission matrix computed: shape {K.shape}")
        return K
    
    def get_matrix(self) -> np.ndarray:
        """Get transmission matrix (compute if needed)"""
        if not self._K_computed:
            self.compute()
        return self._K
    
    def get_voxel_positions(self) -> np.ndarray:
        """Get voxel positions"""
        return self._voxel_positions
    
    def get_voxel_grid_shape(self) -> Tuple[int, int, int]:
        """Get voxel grid dimensions"""
        return (
            self.config.n_voxels_x,
            self.config.n_voxels_y,
            self.config.n_voxels_z
        )


class SVDProcessor:
    """
    SVD-based Absorption Recovery
    
    Uses Singular Value Decomposition to invert the transmission
    matrix and recover absorption distribution from measurements.
    
    The SVD enables:
    1. Regularized pseudo-inverse for stable reconstruction
    2. Analysis of null space (unrecoverable features)
    3. Resolution and sensitivity analysis
    """
    
    def __init__(
        self,
        transmission_matrix: TransmissionMatrix,
        config: Optional[TransmissionConfig] = None
    ):
        self.transmission_matrix = transmission_matrix
        self.config = config or TransmissionConfig()
        
        # SVD components
        self._U = None
        self._S = None
        self._Vh = None
        self._computed = False
        
        # Pseudo-inverse
        self._K_pinv = None
        
        logger.info("SVD processor initialized")
    
    def compute_svd(self) -> SVDResult:
        """
        Compute SVD of transmission matrix
        
        Returns:
            SVDResult with decomposition components
        """
        logger.info("Computing SVD of transmission matrix...")
        
        K = self.transmission_matrix.get_matrix()
        
        # Full SVD
        self._U, self._S, self._Vh = np.linalg.svd(K, full_matrices=False)
        
        # Determine effective rank
        threshold = self.config.truncation_threshold * self._S[0]
        rank = np.sum(self._S > threshold)
        
        # Condition number
        if self._S[-1] > 1e-10:
            condition_number = self._S[0] / self._S[-1]
        else:
            condition_number = float('inf')
        
        self._computed = True
        
        result = SVDResult(
            U=self._U,
            S=self._S,
            Vh=self._Vh,
            rank=rank,
            condition_number=condition_number
        )
        
        logger.info(f"SVD complete: rank={rank}, condition={condition_number:.2e}")
        
        return result
    
    def compute_pseudoinverse(
        self,
        regularization: Optional[float] = None
    ) -> np.ndarray:
        """
        Compute regularized pseudo-inverse
        
        Uses Tikhonov regularization for stable inversion.
        
        Args:
            regularization: Regularization parameter (default from config)
            
        Returns:
            K_pinv: Pseudo-inverse matrix
        """
        if not self._computed:
            self.compute_svd()
        
        reg = regularization or self.config.regularization
        
        # Regularized inverse singular values
        # σ_inv = σ / (σ² + λ²)
        S_reg = self._S / (self._S**2 + reg**2)
        
        # Pseudo-inverse: V * S_inv * U^T
        self._K_pinv = (self._Vh.T * S_reg) @ self._U.T
        
        logger.info(f"Pseudo-inverse computed with regularization={reg:.2e}")
        
        return self._K_pinv
    
    def recover_absorption(
        self,
        measurements: np.ndarray,
        regularization: Optional[float] = None
    ) -> np.ndarray:
        """
        Recover absorption distribution from measurements
        
        Args:
            measurements: Measured acoustic signals (n_sensors,)
            regularization: Regularization parameter
            
        Returns:
            absorption: Recovered absorption (n_voxels,)
        """
        if self._K_pinv is None or regularization is not None:
            self.compute_pseudoinverse(regularization)
        
        # Apply pseudo-inverse
        absorption = self._K_pinv @ measurements
        
        # Ensure non-negative absorption
        absorption = np.maximum(absorption, 0)
        
        return absorption
    
    def recover_absorption_iterative(
        self,
        measurements: np.ndarray,
        n_iterations: int = 100,
        regularization: float = 1e-4
    ) -> np.ndarray:
        """
        Iterative LSQR recovery for large problems
        
        Uses conjugate gradient least squares for memory efficiency.
        
        Args:
            measurements: Measured signals
            n_iterations: Maximum iterations
            regularization: Regularization parameter
            
        Returns:
            absorption: Recovered absorption
        """
        from scipy.sparse.linalg import lsqr
        
        K = self.transmission_matrix.get_matrix()
        
        # LSQR with Tikhonov damping
        result = lsqr(K, measurements, damp=regularization, iter_lim=n_iterations)
        absorption = result[0]
        
        # Non-negative constraint
        absorption = np.maximum(absorption, 0)
        
        return absorption
    
    def analyze_resolution(self) -> Tuple[np.ndarray, np.ndarray]:
        """
        Analyze spatial resolution of reconstruction
        
        Returns:
            resolution_map: Local resolution at each voxel
            psf: Point spread functions
        """
        if not self._computed:
            self.compute_svd()
        
        if self._K_pinv is None:
            self.compute_pseudoinverse()
        
        K = self.transmission_matrix.get_matrix()
        
        # Resolution matrix R = K_pinv * K
        # R should be identity for perfect resolution
        R = self._K_pinv @ K
        
        # Local resolution (diagonal of R)
        resolution_diagonal = np.diag(R)
        
        # Point spread functions (columns of R)
        psf = R.T
        
        return resolution_diagonal, psf
    
    def analyze_sensitivity(self) -> np.ndarray:
        """
        Analyze sensitivity at each voxel
        
        Returns:
            sensitivity: Sensitivity map
        """
        K = self.transmission_matrix.get_matrix()
        
        # Sensitivity is column norm of K
        sensitivity = np.linalg.norm(K, axis=0)
        
        return sensitivity
    
    def get_singular_values(self) -> np.ndarray:
        """Get singular values"""
        if not self._computed:
            self.compute_svd()
        return self._S
    
    def get_rank(self) -> int:
        """Get effective rank"""
        if not self._computed:
            result = self.compute_svd()
            return result.rank
        
        threshold = self.config.truncation_threshold * self._S[0]
        return np.sum(self._S > threshold)
    
    def get_null_space(self) -> np.ndarray:
        """
        Get null space basis vectors
        
        These represent absorption patterns that cannot be
        recovered from the measurements.
        
        Returns:
            null_space: (n_null, n_voxels) null space basis
        """
        if not self._computed:
            self.compute_svd()
        
        rank = self.get_rank()
        
        # Null space is spanned by right singular vectors
        # corresponding to small singular values
        if rank < len(self._S):
            null_space = self._Vh[rank:, :]
        else:
            null_space = np.zeros((0, self._Vh.shape[1]))
        
        return null_space
    
    def get_statistics(self) -> dict:
        """Get processor statistics"""
        stats = {
            'computed': self._computed,
            'pseudoinverse_computed': self._K_pinv is not None,
            'n_sensors': len(self.transmission_matrix.sensor_positions),
            'n_voxels': self.transmission_matrix._n_voxels
        }
        
        if self._computed:
            stats['rank'] = self.get_rank()
            stats['condition_number'] = self._S[0] / (self._S[-1] + 1e-10)
            stats['singular_value_range'] = [float(self._S.min()), float(self._S.max())]
        
        return stats
