"""
Mathematical Utilities for QEMWS

Common mathematical functions used throughout the system.
"""

import numpy as np
from typing import Tuple, Optional, Union


def normalize_angle(angle: float, center: float = 0.0) -> float:
    """
    Normalize angle to range [center-π, center+π)
    
    Args:
        angle: Angle in radians
        center: Center of normalization range
        
    Returns:
        Normalized angle
    """
    return ((angle - center + np.pi) % (2 * np.pi)) - np.pi + center


def normalize_angle_deg(angle: float, center: float = 0.0) -> float:
    """
    Normalize angle to range [center-180, center+180)
    
    Args:
        angle: Angle in degrees
        center: Center of normalization range
        
    Returns:
        Normalized angle
    """
    return ((angle - center + 180) % 360) - 180 + center


def db_to_linear(db: float) -> float:
    """Convert decibels to linear scale"""
    return 10 ** (db / 10)


def linear_to_db(linear: float) -> float:
    """Convert linear scale to decibels"""
    return 10 * np.log10(linear + 1e-30)


def db_to_amplitude(db: float) -> float:
    """Convert decibels to amplitude (voltage) ratio"""
    return 10 ** (db / 20)


def amplitude_to_db(amplitude: float) -> float:
    """Convert amplitude (voltage) ratio to decibels"""
    return 20 * np.log10(amplitude + 1e-30)


def sinc(x: Union[float, np.ndarray]) -> Union[float, np.ndarray]:
    """
    Normalized sinc function: sin(πx)/(πx)
    
    Args:
        x: Input value(s)
        
    Returns:
        sinc(x)
    """
    return np.sinc(x)


def gaussian(
    x: np.ndarray,
    mu: float = 0.0,
    sigma: float = 1.0
) -> np.ndarray:
    """
    Gaussian function
    
    Args:
        x: Input values
        mu: Mean
        sigma: Standard deviation
        
    Returns:
        Gaussian values
    """
    return np.exp(-0.5 * ((x - mu) / sigma) ** 2) / (sigma * np.sqrt(2 * np.pi))


def mahalanobis_distance(
    x: np.ndarray,
    y: np.ndarray,
    cov: np.ndarray
) -> float:
    """
    Calculate Mahalanobis distance between two vectors
    
    Args:
        x: First vector
        y: Second vector
        cov: Covariance matrix
        
    Returns:
        Mahalanobis distance
    """
    diff = x - y
    try:
        cov_inv = np.linalg.inv(cov)
        return np.sqrt(diff.T @ cov_inv @ diff)
    except np.linalg.LinAlgError:
        # Fallback to Euclidean if covariance is singular
        return np.linalg.norm(diff)


def chi2_gate(
    x: np.ndarray,
    y: np.ndarray,
    cov: np.ndarray,
    threshold: float = 9.21  # 99% for 2 DOF
) -> bool:
    """
    Chi-squared statistical distance gate
    
    Args:
        x: First vector (measurement)
        y: Second vector (prediction)
        cov: Innovation covariance
        threshold: Chi-squared threshold
        
    Returns:
        True if passes gate (associated)
    """
    d2 = mahalanobis_distance(x, y, cov) ** 2
    return d2 <= threshold


def rotation_matrix_2d(theta: float) -> np.ndarray:
    """
    2D rotation matrix
    
    Args:
        theta: Rotation angle in radians
        
    Returns:
        2x2 rotation matrix
    """
    c, s = np.cos(theta), np.sin(theta)
    return np.array([[c, -s], [s, c]])


def rotation_matrix_3d_z(theta: float) -> np.ndarray:
    """
    3D rotation matrix about Z axis
    
    Args:
        theta: Rotation angle in radians
        
    Returns:
        3x3 rotation matrix
    """
    c, s = np.cos(theta), np.sin(theta)
    return np.array([
        [c, -s, 0],
        [s, c, 0],
        [0, 0, 1]
    ])


def rotation_matrix_3d_y(theta: float) -> np.ndarray:
    """
    3D rotation matrix about Y axis
    
    Args:
        theta: Rotation angle in radians
        
    Returns:
        3x3 rotation matrix
    """
    c, s = np.cos(theta), np.sin(theta)
    return np.array([
        [c, 0, s],
        [0, 1, 0],
        [-s, 0, c]
    ])


def rotation_matrix_3d_x(theta: float) -> np.ndarray:
    """
    3D rotation matrix about X axis
    
    Args:
        theta: Rotation angle in radians
        
    Returns:
        3x3 rotation matrix
    """
    c, s = np.cos(theta), np.sin(theta)
    return np.array([
        [1, 0, 0],
        [0, c, -s],
        [0, s, c]
    ])


def euler_to_rotation_matrix(
    roll: float,
    pitch: float,
    yaw: float
) -> np.ndarray:
    """
    Convert Euler angles to rotation matrix (ZYX convention)
    
    Args:
        roll: Roll angle (radians)
        pitch: Pitch angle (radians)
        yaw: Yaw angle (radians)
        
    Returns:
        3x3 rotation matrix
    """
    Rx = rotation_matrix_3d_x(roll)
    Ry = rotation_matrix_3d_y(pitch)
    Rz = rotation_matrix_3d_z(yaw)
    return Rz @ Ry @ Rx


def cross_correlation(
    signal1: np.ndarray,
    signal2: np.ndarray,
    normalize: bool = True
) -> np.ndarray:
    """
    Cross-correlation of two signals
    
    Args:
        signal1: First signal
        signal2: Second signal
        normalize: Whether to normalize result
        
    Returns:
        Cross-correlation
    """
    corr = np.correlate(signal1, signal2, mode='full')
    
    if normalize:
        corr = corr / (np.std(signal1) * np.std(signal2) * len(signal1))
    
    return corr


def moving_average(
    data: np.ndarray,
    window: int
) -> np.ndarray:
    """
    Moving average filter
    
    Args:
        data: Input data
        window: Window size
        
    Returns:
        Filtered data
    """
    return np.convolve(data, np.ones(window) / window, mode='valid')


def exponential_moving_average(
    data: np.ndarray,
    alpha: float = 0.3
) -> np.ndarray:
    """
    Exponential moving average
    
    Args:
        data: Input data
        alpha: Smoothing factor (0-1)
        
    Returns:
        Filtered data
    """
    result = np.zeros_like(data)
    result[0] = data[0]
    
    for i in range(1, len(data)):
        result[i] = alpha * data[i] + (1 - alpha) * result[i-1]
    
    return result


def interpolate_linear(
    x: np.ndarray,
    xp: np.ndarray,
    fp: np.ndarray
) -> np.ndarray:
    """
    Linear interpolation
    
    Args:
        x: Points to interpolate at
        xp: Known x values
        fp: Known function values
        
    Returns:
        Interpolated values
    """
    return np.interp(x, xp, fp)


def fit_polynomial(
    x: np.ndarray,
    y: np.ndarray,
    degree: int = 2
) -> np.ndarray:
    """
    Polynomial curve fitting
    
    Args:
        x: X values
        y: Y values
        degree: Polynomial degree
        
    Returns:
        Polynomial coefficients
    """
    return np.polyfit(x, y, degree)


def fft_analysis(
    signal: np.ndarray,
    sample_rate: float
) -> Tuple[np.ndarray, np.ndarray]:
    """
    FFT frequency analysis
    
    Args:
        signal: Time-domain signal
        sample_rate: Sampling rate (Hz)
        
    Returns:
        frequencies, magnitudes
    """
    n = len(signal)
    fft_result = np.fft.fft(signal)
    frequencies = np.fft.fftfreq(n, 1/sample_rate)
    magnitudes = np.abs(fft_result)
    
    # Return positive frequencies only
    pos_mask = frequencies >= 0
    return frequencies[pos_mask], magnitudes[pos_mask]


def psd(
    signal: np.ndarray,
    sample_rate: float
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Power spectral density
    
    Args:
        signal: Time-domain signal
        sample_rate: Sampling rate (Hz)
        
    Returns:
        frequencies, power
    """
    freqs, mags = fft_analysis(signal, sample_rate)
    power = mags ** 2 / len(signal)
    return freqs, power


def nearest_positive_definite(A: np.ndarray) -> np.ndarray:
    """
    Find nearest positive definite matrix
    
    Args:
        A: Input matrix
        
    Returns:
        Nearest positive definite matrix
    """
    B = (A + A.T) / 2
    _, s, V = np.linalg.svd(B)
    H = V.T @ np.diag(s) @ V
    A2 = (B + H) / 2
    A3 = (A2 + A2.T) / 2
    
    if is_positive_definite(A3):
        return A3
    
    # Add small value to diagonal
    spacing = np.spacing(np.linalg.norm(A))
    I = np.eye(A.shape[0])
    k = 1
    
    while not is_positive_definite(A3):
        min_eig = np.min(np.real(np.linalg.eigvals(A3)))
        A3 += I * (-min_eig * k ** 2 + spacing)
        k += 1
    
    return A3


def is_positive_definite(A: np.ndarray) -> bool:
    """
    Check if matrix is positive definite
    
    Args:
        A: Matrix to check
        
    Returns:
        True if positive definite
    """
    try:
        np.linalg.cholesky(A)
        return True
    except np.linalg.LinAlgError:
        return False


def clamp(value: float, min_val: float, max_val: float) -> float:
    """
    Clamp value to range
    
    Args:
        value: Input value
        min_val: Minimum
        max_val: Maximum
        
    Returns:
        Clamped value
    """
    return max(min_val, min(max_val, value))


def wrap_to_pi(angle: float) -> float:
    """Wrap angle to [-π, π)"""
    return normalize_angle(angle)


def wrap_to_2pi(angle: float) -> float:
    """Wrap angle to [0, 2π)"""
    return angle % (2 * np.pi)
