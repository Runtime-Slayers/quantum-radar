"""
Kalman Filter Implementation
State estimation for target tracking

Implements:
- Standard Kalman Filter (linear systems)
- Extended Kalman Filter (nonlinear systems)
- Unscented Kalman Filter (highly nonlinear)

Reference:
QEMWS tracking requires optimal state estimation for
hypersonic threat tracking (Mach 5+ velocities).
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, Tuple, List
import logging

logger = logging.getLogger("QEMWS.Tracking.Kalman")


@dataclass
class KalmanState:
    """Kalman filter state"""
    x: np.ndarray  # State vector
    P: np.ndarray  # Covariance matrix
    timestamp: float = 0.0
    innovation: Optional[np.ndarray] = None


@dataclass
class KalmanConfig:
    """Kalman filter configuration"""
    state_dim: int = 6  # [x, y, z, vx, vy, vz]
    measurement_dim: int = 3  # [range, azimuth, elevation]
    process_noise_std: float = 10.0  # m/s^2
    measurement_noise_std: float = 1.0  # m or rad


class KalmanFilter:
    """
    Standard Kalman Filter
    
    Optimal state estimation for linear systems with
    Gaussian noise.
    
    State model: x[k+1] = F*x[k] + w, w ~ N(0, Q)
    Measurement: z[k] = H*x[k] + v, v ~ N(0, R)
    """
    
    def __init__(
        self,
        config: Optional[KalmanConfig] = None,
        dim_x: Optional[int] = None,
        dim_z: Optional[int] = None,
    ):
        if config is None:
            config = KalmanConfig(
                state_dim=dim_x if dim_x is not None else 6,
                measurement_dim=dim_z if dim_z is not None else 3,
            )
        else:
            if dim_x is not None:
                config.state_dim = int(dim_x)
            if dim_z is not None:
                config.measurement_dim = int(dim_z)
        self.config = config
        
        # State dimensions
        self.n = self.config.state_dim
        self.m = self.config.measurement_dim
        
        # State and covariance
        self._x = np.zeros(self.n)
        self._P = np.eye(self.n) * 1000  # Large initial uncertainty
        
        # System matrices
        self._F = np.eye(self.n)  # State transition
        self._H = np.zeros((self.m, self.n))  # Measurement
        self._Q = np.eye(self.n) * self.config.process_noise_std**2  # Process noise
        self._R = np.eye(self.m) * self.config.measurement_noise_std**2  # Measurement noise
        
        # Setup default matrices
        self._setup_default_matrices()
        
        # Statistics
        self._updates = 0
        
        logger.debug(f"Kalman filter initialized: state_dim={self.n}")
    
    @property
    def dim_x(self) -> int:
        return self.n
    
    @property
    def dim_z(self) -> int:
        return self.m
    
    @property
    def x(self) -> np.ndarray:
        return self._x.reshape(-1, 1)
    
    @x.setter
    def x(self, value: np.ndarray):
        arr = np.asarray(value, dtype=float).flatten()
        if len(arr) != self.n:
            raise ValueError(f"Expected state vector of length {self.n}, got {len(arr)}")
        self._x = arr.copy()
    
    @property
    def P(self) -> np.ndarray:
        return self._P
    
    @P.setter
    def P(self, value: np.ndarray):
        self._P = np.asarray(value, dtype=float).copy()
    
    def _setup_default_matrices(self):
        """Setup default system matrices for position-velocity tracking"""
        if self.n >= 6:
            # Position-velocity model
            # State: [x, y, z, vx, vy, vz]
            
            # State transition (constant velocity)
            self._F = np.eye(self.n)
            self._F[0, 3] = 1  # dt placeholder
            self._F[1, 4] = 1
            self._F[2, 5] = 1
            
            # Measurement (position only)
            if self.m >= 3:
                self._H[:3, :3] = np.eye(3)
    
    def initialize(self, x0: np.ndarray, P0: Optional[np.ndarray] = None):
        """
        Initialize filter state
        
        Args:
            x0: Initial state estimate
            P0: Initial covariance (optional)
        """
        self._x = x0.copy()
        if P0 is not None:
            self._P = P0.copy()
        else:
            self._P = np.eye(self.n) * 1000
    
    def set_transition_matrix(self, F: np.ndarray):
        """Set state transition matrix"""
        self._F = F.copy()
    
    def set_measurement_matrix(self, H: np.ndarray):
        """Set measurement matrix"""
        self._H = H.copy()
    
    def set_process_noise(self, Q: np.ndarray):
        """Set process noise covariance"""
        self._Q = Q.copy()
    
    def set_measurement_noise(self, R: np.ndarray):
        """Set measurement noise covariance"""
        self._R = R.copy()
    
    def predict(self, dt: float = 1.0, u: Optional[np.ndarray] = None) -> KalmanState:
        """
        Prediction step
        
        Args:
            dt: Time step
            u: Control input (optional)
            
        Returns:
            Predicted state
        """
        # Update transition matrix with dt
        F = self._F.copy()
        if self.n >= 6:
            F[0, 3] = dt
            F[1, 4] = dt
            F[2, 5] = dt
        
        # Process noise adjusted for dt
        Q = self._Q * dt
        
        # Predict state
        self._x = F @ self._x
        if u is not None:
            self._x += u
        
        # Predict covariance
        self._P = F @ self._P @ F.T + Q
        
        return KalmanState(x=self._x.copy(), P=self._P.copy())
    
    def update(self, z: np.ndarray) -> KalmanState:
        """
        Update step (correction)
        
        Args:
            z: Measurement vector
            
        Returns:
            Updated state
        """
        z_vec = np.asarray(z, dtype=float).flatten()
        # Innovation (measurement residual)
        y = z_vec - self._H @ self._x
        
        # Innovation covariance
        S = self._H @ self._P @ self._H.T + self._R
        
        # Kalman gain
        K = self._P @ self._H.T @ np.linalg.inv(S)
        
        # Update state
        self._x = self._x + K @ y
        
        # Update covariance (Joseph form for numerical stability)
        I_KH = np.eye(self.n) - K @ self._H
        self._P = I_KH @ self._P @ I_KH.T + K @ self._R @ K.T
        
        self._updates += 1
        
        return KalmanState(x=self._x.copy(), P=self._P.copy(), innovation=y)
    
    def get_state(self) -> KalmanState:
        """Get current state"""
        return KalmanState(x=self._x.copy(), P=self._P.copy())
    
    def get_position(self) -> np.ndarray:
        """Get position estimate"""
        return self._x[:3].copy()
    
    def get_velocity(self) -> np.ndarray:
        """Get velocity estimate"""
        if self.n >= 6:
            return self._x[3:6].copy()
        return np.zeros(3)
    
    def get_position_uncertainty(self) -> np.ndarray:
        """Get position uncertainty (1-sigma)"""
        return np.sqrt(np.diag(self._P[:3, :3]))
    
    def get_statistics(self) -> dict:
        """Get filter statistics"""
        return {
            'state_dim': self.n,
            'measurement_dim': self.m,
            'updates': self._updates,
            'position_uncertainty': self.get_position_uncertainty().tolist()
        }


class ExtendedKalmanFilter(KalmanFilter):
    """
    Extended Kalman Filter (EKF)
    
    For nonlinear systems, linearizes about current estimate.
    
    State model: x[k+1] = f(x[k]) + w
    Measurement: z[k] = h(x[k]) + v
    """
    
    def __init__(
        self,
        config: Optional[KalmanConfig] = None,
        dim_x: Optional[int] = None,
        dim_z: Optional[int] = None,
    ):
        super().__init__(config=config, dim_x=dim_x, dim_z=dim_z)
        
        # Nonlinear functions
        self._f = None  # State transition function
        self._h = None  # Measurement function
        self._jacobian_F = None  # Jacobian of f
        self._jacobian_H = None  # Jacobian of h
        
        logger.debug("Extended Kalman filter initialized")
    
    def compute_F_jacobian(self, dt: float = 0.1) -> np.ndarray:
        """Compute state-transition Jacobian matrix F."""
        if self._jacobian_F is not None:
            return self._jacobian_F(self._x, dt)
        F = self._F.copy()
        if self.n >= 6:
            F[0, 3] = dt
            F[1, 4] = dt
            F[2, 5] = dt
        return F
    
    def set_state_function(self, f, jacobian_F):
        """Set nonlinear state transition function"""
        self._f = f
        self._jacobian_F = jacobian_F
    
    def set_measurement_function(self, h, jacobian_H):
        """Set nonlinear measurement function"""
        self._h = h
        self._jacobian_H = jacobian_H
    
    def predict(self, dt: float = 1.0, u: Optional[np.ndarray] = None) -> KalmanState:
        """Prediction step using nonlinear model"""
        if self._f is None:
            return super().predict(dt, u)
        
        # Compute Jacobian at current state
        F = self._jacobian_F(self._x, dt)
        
        # Predict state using nonlinear function
        self._x = self._f(self._x, dt)
        if u is not None:
            self._x += u
        
        # Predict covariance using linearized model
        Q = self._Q * dt
        self._P = F @ self._P @ F.T + Q
        
        return KalmanState(x=self._x.copy(), P=self._P.copy())
    
    def update(self, z: np.ndarray) -> KalmanState:
        """Update step using nonlinear measurement"""
        if self._h is None:
            return super().update(z)
        
        # Compute Jacobian at predicted state
        H = self._jacobian_H(self._x)
        
        # Predicted measurement
        z_pred = self._h(self._x)
        
        # Innovation
        y = z - z_pred
        
        # Innovation covariance
        S = H @ self._P @ H.T + self._R
        
        # Kalman gain
        K = self._P @ H.T @ np.linalg.inv(S)
        
        # Update
        self._x = self._x + K @ y
        I_KH = np.eye(self.n) - K @ H
        self._P = I_KH @ self._P @ I_KH.T + K @ self._R @ K.T
        
        self._updates += 1
        
        return KalmanState(x=self._x.copy(), P=self._P.copy(), innovation=y)


class UnscentedKalmanFilter(KalmanFilter):
    """
    Unscented Kalman Filter (UKF)
    
    Uses sigma points for better nonlinear approximation.
    No Jacobian computation required.
    """
    
    def __init__(
        self,
        config: Optional[KalmanConfig] = None,
        dim_x: Optional[int] = None,
        dim_z: Optional[int] = None,
    ):
        super().__init__(config=config, dim_x=dim_x, dim_z=dim_z)
        
        # UKF parameters
        self._alpha = 1e-3  # Spread of sigma points
        self._beta = 2.0    # Prior knowledge (2 for Gaussian)
        self._kappa = 0.0   # Secondary scaling
        
        # Compute lambda
        self._lambda = self._alpha**2 * (self.n + self._kappa) - self.n
        
        # Nonlinear functions
        self._f = None
        self._h = None
        
        logger.debug("Unscented Kalman filter initialized")
    
    @property
    def n_sigma_points(self) -> int:
        return 2 * self.n + 1
    
    def compute_sigma_points(self) -> np.ndarray:
        """Return sigma points with shape (dim_x, 2*dim_x + 1)."""
        return self._compute_sigma_points().T
    
    def set_state_function(self, f):
        """Set nonlinear state transition function"""
        self._f = f
    
    def set_measurement_function(self, h):
        """Set nonlinear measurement function"""
        self._h = h
    
    def _compute_sigma_points(self) -> np.ndarray:
        """Compute sigma points"""
        n = self.n
        
        # Square root of (n + lambda) * P
        sqrt_npl_P = np.linalg.cholesky((n + self._lambda) * self._P)
        
        # Sigma points
        sigma = np.zeros((2 * n + 1, n))
        sigma[0] = self._x
        
        for i in range(n):
            sigma[i + 1] = self._x + sqrt_npl_P[:, i]
            sigma[n + i + 1] = self._x - sqrt_npl_P[:, i]
        
        return sigma
    
    def _compute_weights(self) -> Tuple[np.ndarray, np.ndarray]:
        """Compute sigma point weights"""
        n = self.n
        
        # Mean weights
        Wm = np.zeros(2 * n + 1)
        Wm[0] = self._lambda / (n + self._lambda)
        Wm[1:] = 1 / (2 * (n + self._lambda))
        
        # Covariance weights
        Wc = Wm.copy()
        Wc[0] += 1 - self._alpha**2 + self._beta
        
        return Wm, Wc
    
    def predict(self, dt: float = 1.0, u: Optional[np.ndarray] = None) -> KalmanState:
        """Prediction using sigma points"""
        if self._f is None:
            return super().predict(dt, u)
        
        # Compute sigma points
        sigma = self._compute_sigma_points()
        Wm, Wc = self._compute_weights()
        
        # Transform sigma points through state function
        sigma_pred = np.array([self._f(s, dt) for s in sigma])
        if u is not None:
            sigma_pred += u
        
        # Predicted mean
        self._x = np.sum(Wm[:, None] * sigma_pred, axis=0)
        
        # Predicted covariance
        diff = sigma_pred - self._x
        self._P = np.zeros((self.n, self.n))
        for i, (w, d) in enumerate(zip(Wc, diff)):
            self._P += w * np.outer(d, d)
        self._P += self._Q * dt
        
        return KalmanState(x=self._x.copy(), P=self._P.copy())
    
    def update(self, z: np.ndarray) -> KalmanState:
        """Update using sigma points"""
        if self._h is None:
            return super().update(z)
        
        # Compute sigma points
        sigma = self._compute_sigma_points()
        Wm, Wc = self._compute_weights()
        
        # Transform through measurement function
        sigma_z = np.array([self._h(s) for s in sigma])
        
        # Predicted measurement
        z_pred = np.sum(Wm[:, None] * sigma_z, axis=0)
        
        # Cross covariance
        diff_x = sigma - self._x
        diff_z = sigma_z - z_pred
        
        Pxz = np.zeros((self.n, self.m))
        Pzz = np.zeros((self.m, self.m))
        
        for w, dx, dz in zip(Wc, diff_x, diff_z):
            Pxz += w * np.outer(dx, dz)
            Pzz += w * np.outer(dz, dz)
        
        Pzz += self._R
        
        # Kalman gain
        K = Pxz @ np.linalg.inv(Pzz)
        
        # Update
        y = z - z_pred
        self._x = self._x + K @ y
        self._P = self._P - K @ Pzz @ K.T
        
        self._updates += 1
        
        return KalmanState(x=self._x.copy(), P=self._P.copy(), innovation=y)
