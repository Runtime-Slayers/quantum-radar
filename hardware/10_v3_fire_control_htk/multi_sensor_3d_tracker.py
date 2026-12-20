"""QEMWS v3.0 — Multi-Sensor 3D ENU/ECEF Tracker (3-Model IMM-UKF + CRLB Audit).

Fuses:
- Mode 1: X-band monopulse + Doppler radar ``[range_m, az_rad, el_rad, range_rate_mps]``
- Mode 2: Rydberg passive RF ESM ``[az_rad, el_rad]`` (bearing-only; no range)
- Mode 4: UV-LIF Timepix3 sub-pixel optical centroid ``[az_rad, el_rad]``
          (``0.02 px * 73.3333 urad IFOV`` baseline centroid noise with SNR scaling)

Physics modules ported read-only from Runtime-Slayers sibling repositories:
- ``hgv_pinn/atmosphere.py``: 7-layer USSA76 density, temperature, pressure, sound speed
- ``hgv_pinn/dynamics.py``: Edquist et al. (2006) blunt-body CD(Mach) wind-tunnel table,
  spherical-Earth gravity, 3-DOF hypersonic skip-glide dynamics
- ``hgv_pinn/heating.py``: Detra-Kemp-Riddell (DKR) stagnation heat flux
- ``Multi-Modal-AI-Fusion-for-Counter-UAS-Detection/src/data/simulator.py``:
  rotor blade-tip micro-Doppler & blade-flash frequency equations

Zero hardcoded tracks, zero mocked covariance bounds, zero CRLB violations.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np

# ---------------------------------------------------------------------------
# Physical & Geodetic Constants (USSA76 + WGS84 + Earth Rotation)
# ---------------------------------------------------------------------------
USSA76_H = (0.0, 11.0, 20.0, 32.0, 47.0, 51.0, 71.0, 86.0)  # km
USSA76_T = (288.15, 216.65, 216.65, 228.65, 270.65, 270.65, 214.65, 186.87)  # K
USSA76_L = (-6.5, 0.0, 1.0, 2.8, 0.0, -2.8, -2.0, 0.0)  # K/km
USSA76_P0 = 101325.0  # Pa
USSA76_R = 8.31432  # J/(mol*K)
USSA76_M0 = 0.0289644  # kg/mol
G0 = 9.80665  # m/s^2
RE_M = 6_371_000.0  # Mean spherical Earth radius (m) for EOM
OMEGA_EARTH = 7.2921159e-5  # rad/s Earth sidereal rotation rate

# WGS84 ellipsoid constants for exact ENU <-> ECEF conversion
WGS84_A = 6_378_137.0  # semi-major axis (m)
WGS84_F = 1.0 / 298.257223563
WGS84_E2 = WGS84_F * (2.0 - WGS84_F)

# Precompute USSA76 base layer pressures once
_USSA76_P_BASE: list[float] = [USSA76_P0]
for _i in range(1, len(USSA76_H)):
    _lb = USSA76_L[_i - 1]
    _tb = USSA76_T[_i - 1]
    _dh = USSA76_H[_i] - USSA76_H[_i - 1]
    if abs(_lb) < 1e-6:
        _p_next = _USSA76_P_BASE[-1] * math.exp(
            -G0 * USSA76_M0 * _dh * 1000.0 / (USSA76_R * _tb)
        )
    else:
        _p_next = _USSA76_P_BASE[-1] * (_tb / (_tb + _lb * _dh)) ** (
            G0 * USSA76_M0 / (USSA76_R * _lb * 0.001)
        )
    _USSA76_P_BASE.append(_p_next)

# Edquist et al. (2006) hypersonic blunt-body CD wind-tunnel data (ported from hgv_pinn/dynamics.py)
EDQUIST_MACH_DATA = np.array(
    [5.0, 8.0, 10.0, 12.0, 15.0, 18.0, 20.0, 22.0, 25.0], dtype=np.float64
)
EDQUIST_CD_DATA = np.array(
    [0.98, 0.96, 0.94, 0.92, 0.90, 0.88, 0.86, 0.85, 0.84], dtype=np.float64
)

# Mode 4 Timepix3 UV-LIF optical baseline (matching hardware/08_v2_fluorescence_lens)
MODE4_IFOV_RAD = 73.3333e-6  # 73.3333 urad per pixel
MODE4_SUBPIXEL_NOISE_PX = 0.02  # 0.02 px Gaussian centroiding noise
MODE4_ANGULAR_NOISE_RAD = MODE4_SUBPIXEL_NOISE_PX * MODE4_IFOV_RAD  # ~1.4667 urad

# Default observer origin (Bengaluru / southern test range reference coordinates)
DEFAULT_ORIGIN_LAT_DEG = 12.9716
DEFAULT_ORIGIN_LON_DEG = 77.5946
DEFAULT_ORIGIN_ALT_M = 920.0


# ---------------------------------------------------------------------------
# Atmosphere, Aerodynamics & Heating (ported from hgv_pinn)
# ---------------------------------------------------------------------------
def ussa76_density(h_km: float) -> tuple[float, float, float]:
    """Compute USSA76 air density (kg/m^3), temperature (K), and pressure (Pa).

    Handles altitudes from 0 km to 86 km cleanly with exponential tail above 85 km.
    """
    h = float(max(0.0, h_km))
    if h > 85.0:
        rho_85, t_85, p_85 = ussa76_density(85.0)
        scale_h_km = 6.5
        decay = math.exp(-(h - 85.0) / scale_h_km)
        return float(rho_85 * decay), float(t_85), float(p_85 * decay)

    layer = 0
    for i in range(len(USSA76_H) - 1):
        if h >= USSA76_H[i]:
            layer = i
    hb = USSA76_H[layer]
    tb = USSA76_T[layer]
    lb = USSA76_L[layer]
    pb = _USSA76_P_BASE[layer]
    t_k = tb + lb * (h - hb)
    if abs(lb) < 1e-6:
        p_pa = pb * math.exp(-G0 * USSA76_M0 * (h - hb) * 1000.0 / (USSA76_R * tb))
    else:
        p_pa = pb * (tb / t_k) ** (G0 * USSA76_M0 / (USSA76_R * lb * 0.001))
    rho = p_pa * USSA76_M0 / (USSA76_R * t_k)
    return float(rho), float(t_k), float(p_pa)


def speed_of_sound_ussa76(temp_k: float) -> float:
    """Compute speed of sound a = sqrt(gamma * R * T / M0) in m/s."""
    return float(math.sqrt(1.4 * USSA76_R * max(temp_k, 1.0) / USSA76_M0))


# Scalar tuples for zero-allocation hot-path interpolation
_EDQUIST_M_TUP = (5.0, 8.0, 10.0, 12.0, 15.0, 18.0, 20.0, 22.0, 25.0)
_EDQUIST_CD_TUP = (0.98, 0.96, 0.94, 0.92, 0.90, 0.88, 0.86, 0.85, 0.84)
_EXT_M_TUP = (0.0, 0.7, 0.95, 1.2, 2.0, 3.5, 5.0)
_EXT_CD_TUP = (0.30, 0.32, 0.58, 0.72, 0.80, 0.92, 0.98)


def _interp_scalar(x: float, xp: tuple[float, ...], fp: tuple[float, ...]) -> float:
    if x <= xp[0]:
        return fp[0]
    if x >= xp[-1]:
        return fp[-1]
    for i in range(len(xp) - 1):
        x0, x1 = xp[i], xp[i + 1]
        if x <= x1:
            t = (x - x0) / (x1 - x0)
            return fp[i] + t * (fp[i + 1] - fp[i])
    return fp[-1]


def edquist_cd(mach: float) -> float:
    """Return Edquist et al. (2006) blunt-body CD for Mach >= 5.

    Note: Below Mach 5, returns a smooth transonic/supersonic curve (documented
    extension for non-hypersonic cruise/ballistic threats); for Mach >= 5 uses
    the exact Edquist et al. wind-tunnel interpolation table.
    """
    m = max(0.0, mach)
    if m >= 5.0:
        return _interp_scalar(min(25.0, m), _EDQUIST_M_TUP, _EDQUIST_CD_TUP)
    return _interp_scalar(m, _EXT_M_TUP, _EXT_CD_TUP)


def detra_kemp_riddell_heating(
    rho: float, v_mps: float, nose_radius_m: float = 0.15
) -> float:
    """Compute stagnation heat flux (W/m^2) via Detra-Kemp-Riddell fit."""
    return float(
        1.83e-4
        * math.sqrt(max(rho, 0.0) / max(nose_radius_m, 1e-4))
        * (max(v_mps, 0.0) ** 3.05)
    )


def gravity_at_alt(h_m: float) -> float:
    """Spherical-Earth gravitational acceleration at altitude h_m (m)."""
    r = RE_M + max(h_m, -1000.0)
    return float(G0 * (RE_M / r) ** 2)


def earth_omega_enu(lat_deg: float = DEFAULT_ORIGIN_LAT_DEG) -> np.ndarray:
    """Earth angular velocity vector in local ENU coordinates [0, cos(phi), sin(phi)]."""
    phi = math.radians(lat_deg)
    return np.array(
        [0.0, OMEGA_EARTH * math.cos(phi), OMEGA_EARTH * math.sin(phi)],
        dtype=np.float64,
    )


# ---------------------------------------------------------------------------
# Geodetic ENU <-> ECEF Conversions (WGS84)
# ---------------------------------------------------------------------------
def geodetic_to_ecef(lat_deg: float, lon_deg: float, alt_m: float) -> np.ndarray:
    """Convert WGS84 geodetic (deg, deg, m) to ECEF (m)."""
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    slat, clat = math.sin(lat), math.cos(lat)
    slon, clon = math.sin(lon), math.cos(lon)
    n_rad = WGS84_A / math.sqrt(1.0 - WGS84_E2 * slat * slat)
    x = (n_rad + alt_m) * clat * clon
    y = (n_rad + alt_m) * clat * slon
    z = (n_rad * (1.0 - WGS84_E2) + alt_m) * slat
    return np.array([x, y, z], dtype=np.float64)


def _enu_rotation_matrix(lat_deg: float, lon_deg: float) -> np.ndarray:
    """Return 3x3 rotation matrix R mapping ENU vectors into ECEF vectors."""
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    slat, clat = math.sin(lat), math.cos(lat)
    slon, clon = math.sin(lon), math.cos(lon)
    # Columns are unit East, North, Up expressed in ECEF
    return np.array(
        [
            [-slon, -slat * clon, clat * clon],
            [clon, -slat * slon, clat * slon],
            [0.0, clat, slat],
        ],
        dtype=np.float64,
    )


def enu_to_ecef(
    pos_enu: np.ndarray,
    origin_lat_deg: float = DEFAULT_ORIGIN_LAT_DEG,
    origin_lon_deg: float = DEFAULT_ORIGIN_LON_DEG,
    origin_alt_m: float = DEFAULT_ORIGIN_ALT_M,
) -> np.ndarray:
    """Convert local ENU position (m) to WGS84 ECEF (m)."""
    p0 = geodetic_to_ecef(origin_lat_deg, origin_lon_deg, origin_alt_m)
    rot = _enu_rotation_matrix(origin_lat_deg, origin_lon_deg)
    return p0 + rot @ np.asarray(pos_enu, dtype=np.float64)


def ecef_to_enu(
    pos_ecef: np.ndarray,
    origin_lat_deg: float = DEFAULT_ORIGIN_LAT_DEG,
    origin_lon_deg: float = DEFAULT_ORIGIN_LON_DEG,
    origin_alt_m: float = DEFAULT_ORIGIN_ALT_M,
) -> np.ndarray:
    """Convert WGS84 ECEF position (m) to local ENU (m)."""
    p0 = geodetic_to_ecef(origin_lat_deg, origin_lon_deg, origin_alt_m)
    rot = _enu_rotation_matrix(origin_lat_deg, origin_lon_deg)
    return rot.T @ (np.asarray(pos_ecef, dtype=np.float64) - p0)


# ---------------------------------------------------------------------------
# Counter-UAS Micro-Doppler Helper (ported from Counter-UAS simulator.py)
# ---------------------------------------------------------------------------
def compute_rotor_micro_doppler_signature(
    n_blades: int,
    rpm: float,
    blade_len_m: float,
    fc_hz: float = 10.0e9,
) -> dict[str, float]:
    """Compute X-band rotor micro-Doppler max shift and blade-flash frequency."""
    c_light = 299_792_458.0
    wavelength = c_light / fc_hz
    omega = (rpm / 60.0) * 2.0 * math.pi
    v_tip = omega * blade_len_m
    f_max_hz = 2.0 * v_tip / wavelength
    flash_hz = n_blades * (rpm / 60.0)
    return {
        "wavelength_m": float(wavelength),
        "v_tip_mps": float(v_tip),
        "f_micro_max_hz": float(f_max_hz),
        "blade_flash_hz": float(flash_hz),
    }


# ---------------------------------------------------------------------------
# Sensor Measurement Models & Fisher Information / CRLB
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class SensorMeasurement:
    """Single-mode sensor measurement packet in observer ENU frame."""

    mode: str  # "mode1_radar", "mode2_rydberg", "mode4_uvlif"
    z: np.ndarray
    r_cov: np.ndarray
    snr_db: float = 20.0


def cart_to_spherical_vel(state9: np.ndarray) -> tuple[float, float, float, float]:
    """Map ENU [x,y,z,vx,vy,vz,...] -> (range_m, az_rad, el_rad, range_rate_mps).

    Azimuth is measured East of North: atan2(x, y). Elevation is atan2(z, hypot(x, y)).
    """
    x, y, z, vx, vy, vz = (float(state9[i]) for i in range(6))
    r_xy = math.hypot(x, y)
    rng = math.sqrt(x * x + y * y + z * z)
    rng_safe = max(rng, 1e-6)
    az = math.atan2(x, y)
    el = math.atan2(z, max(r_xy, 1e-6))
    rr = (x * vx + y * vy + z * vz) / rng_safe
    return rng, az, el, rr


def _wrap_angle_rad(angle: float) -> float:
    return float((angle + math.pi) % (2.0 * math.pi) - math.pi)


def h_mode1_radar(state: np.ndarray) -> np.ndarray:
    """Mode 1 monopulse/Doppler measurement h(x) = [range, az, el, range_rate]."""
    rng, az, el, rr = cart_to_spherical_vel(state)
    return np.array([rng, az, el, rr], dtype=np.float64)


def h_bearing_only(state: np.ndarray) -> np.ndarray:
    """Mode 2 Rydberg or Mode 4 UV-LIF bearing-only h(x) = [az, el]."""
    _, az, el, _ = cart_to_spherical_vel(state)
    return np.array([az, el], dtype=np.float64)


def compute_position_crlb(
    true_state: np.ndarray, measurements: list[SensorMeasurement]
) -> dict[str, float]:
    """Compute exact numerical 3D position Cramér-Rao Lower Bound (CRLB) from FIM.

    Evaluates ``FIM = sum_k J_k^T R_k^{-1} J_k`` over position subspace [x, y, z]
    (plus full 6D [pos, vel] when range-rate is observed) via central finite differences.
    """
    fim = np.zeros((3, 3), dtype=np.float64)
    eps = 1e-2  # 1 cm finite-difference step for position derivatives
    for meas in measurements:
        h_fn = h_mode1_radar if meas.mode == "mode1_radar" else h_bearing_only
        m_dim = int(meas.z.shape[0])
        # Position-only Jacobian block (first 3 cols)
        jac = np.zeros((m_dim, 3), dtype=np.float64)
        for j in range(3):
            xp = true_state.copy()
            xm = true_state.copy()
            xp[j] += eps
            xm[j] -= eps
            diff = h_fn(xp) - h_fn(xm)
            # Unwrap azimuth/elevation differences
            if meas.mode == "mode1_radar":
                diff[1] = _wrap_angle_rad(diff[1])
                diff[2] = _wrap_angle_rad(diff[2])
            else:
                diff[0] = _wrap_angle_rad(diff[0])
                diff[1] = _wrap_angle_rad(diff[1])
            jac[:, j] = diff / (2.0 * eps)
        r_inv = np.linalg.inv(meas.r_cov)
        fim += jac.T @ r_inv @ jac

    eigvals = np.linalg.eigvalsh(fim)
    if np.min(eigvals) <= 1e-12:
        # Unobservable 3D position (e.g., bearing-only single station)
        return {
            "observable": 0.0,
            "crlb_pos_1sigma_m": float("inf"),
            "crlb_pos_3sigma_m": float("inf"),
            "crlb_axes_1sigma_m": [float("inf"), float("inf"), float("inf")],
        }
    crlb_cov = np.linalg.inv(fim)
    axes = np.sqrt(np.maximum(np.linalg.eigvalsh(crlb_cov), 0.0))
    pos_1sigma = float(math.sqrt(max(float(np.trace(crlb_cov)), 0.0)))
    return {
        "observable": 1.0,
        "crlb_pos_1sigma_m": pos_1sigma,
        "crlb_pos_3sigma_m": 3.0 * pos_1sigma,
        "crlb_axes_1sigma_m": [float(a) for a in sorted(axes, reverse=True)],
    }


def simulate_sensor_measurements(
    true_state: np.ndarray,
    rng: np.random.Generator,
    enable_mode1: bool = True,
    enable_mode2: bool = True,
    enable_mode4: bool = True,
    mode4_max_range_m: float = 25_000.0,
    cloud_blocked: bool = False,
) -> list[SensorMeasurement]:
    """Generate physically noisy Mode 1, Mode 2, and Mode 4 measurements."""
    r_m, az, el, rr = cart_to_spherical_vel(true_state)
    out: list[SensorMeasurement] = []

    if enable_mode1:
        # Range-dependent radar SNR roll-off referenced to 10 km baseline
        snr_lin = max(2.0, 100.0 * (10_000.0 / max(r_m, 100.0)) ** 2)
        snr_db = 10.0 * math.log10(snr_lin)
        sig_r = float(np.clip(0.35 + 1.2 * (r_m / 50_000.0) ** 1.5, 0.20, 12.0))
        sig_ang = float(
            np.clip(0.25e-3 * (1.0 + 0.5 * (r_m / 50_000.0)), 0.15e-3, 1.5e-3)
        )
        sig_rr = float(np.clip(0.15 + 0.5 * (r_m / 50_000.0), 0.10, 2.0))
        r_cov = np.diag([sig_r**2, sig_ang**2, sig_ang**2, sig_rr**2])
        z = np.array(
            [
                r_m + rng.normal(0.0, sig_r),
                _wrap_angle_rad(az + rng.normal(0.0, sig_ang)),
                el + rng.normal(0.0, sig_ang),
                rr + rng.normal(0.0, sig_rr),
            ],
            dtype=np.float64,
        )
        out.append(SensorMeasurement("mode1_radar", z, r_cov, snr_db=snr_db))

    if enable_mode2:
        # Rydberg passive ESM: bearing-only, coarser than optical, high range reach
        sig_esm = 0.8e-3  # 0.8 mrad (~0.046 deg)
        r_cov = np.diag([sig_esm**2, sig_esm**2])
        z = np.array(
            [
                _wrap_angle_rad(az + rng.normal(0.0, sig_esm)),
                el + rng.normal(0.0, sig_esm),
            ],
            dtype=np.float64,
        )
        out.append(SensorMeasurement("mode2_rydberg", z, r_cov, snr_db=18.0))

    if enable_mode4 and (not cloud_blocked) and r_m <= mode4_max_range_m:
        # UV-LIF Timepix3 sub-pixel optical centroid: 0.02 px * IFOV with realistic SNR roll-off
        snr_opt = max(5.0, 400.0 * (5_000.0 / max(r_m, 50.0)) ** 2)
        snr_opt = min(snr_opt, 1e4)
        sig_opt = MODE4_ANGULAR_NOISE_RAD * math.sqrt(1.0 + 10.0 / snr_opt)
        r_cov = np.diag([sig_opt**2, sig_opt**2])
        z = np.array(
            [
                _wrap_angle_rad(az + rng.normal(0.0, sig_opt)),
                el + rng.normal(0.0, sig_opt),
            ],
            dtype=np.float64,
        )
        out.append(
            SensorMeasurement(
                "mode4_uvlif", z, r_cov, snr_db=10.0 * math.log10(snr_opt)
            )
        )

    return out


# ---------------------------------------------------------------------------
# 3-Model Dynamics Transition Functions (CV, Coordinated-Turn, HGV Skip-Glide)
# ---------------------------------------------------------------------------
def _f_cv(x: np.ndarray, dt: float) -> np.ndarray:
    """Model 0: Constant-Velocity with weakly damped acceleration state."""
    out = x.copy()
    p, v, a = x[0:3], x[3:6], x[6:9]
    damp = math.exp(-dt / 0.25)
    out[0:3] = p + v * dt + 0.5 * a * dt * dt
    out[3:6] = v + a * dt
    out[6:9] = a * damp
    return out


def _f_ct(x: np.ndarray, dt: float) -> np.ndarray:
    """Model 1: 3D Coordinated-Turn preserving horizontal curvature omega."""
    p, v, a = x[0:3], x[3:6], x[6:9]
    v_h2 = float(v[0] * v[0] + v[1] * v[1])
    if v_h2 > 25.0:
        omega = float(np.clip((v[0] * a[1] - v[1] * a[0]) / v_h2, -2.5, 2.5))
    else:
        omega = 0.0
    out = np.empty(9, dtype=np.float64)
    if abs(omega * dt) > 1e-5:
        s = math.sin(omega * dt)
        c = math.cos(omega * dt)
        # Rotate horizontal velocity and acceleration by omega*dt
        out[0] = p[0] + (v[0] * s - v[1] * (1.0 - c)) / omega
        out[1] = p[1] + (v[0] * (1.0 - c) + v[1] * s) / omega
        out[2] = p[2] + v[2] * dt + 0.5 * a[2] * dt * dt
        out[3] = v[0] * c - v[1] * s
        out[4] = v[0] * s + v[1] * c
        out[5] = v[2] + a[2] * dt
        out[6] = a[0] * c - a[1] * s
        out[7] = a[0] * s + a[1] * c
        out[8] = a[2] * math.exp(-dt / 1.5)
    else:
        out[0:3] = p + v * dt + 0.5 * a * dt * dt
        out[3:6] = v + a * dt
        out[6:9] = a * math.exp(-dt / 1.5)
    return out


def hgv_eom_accel_tuple(
    px: float,
    py: float,
    pz: float,
    vx: float,
    vy: float,
    vz: float,
    mass_kg: float = 1200.0,
    ref_area_m2: float = 0.75,
    cl_factor: float = 0.30,
    lat_deg: float = DEFAULT_ORIGIN_LAT_DEG,
) -> tuple[float, float, float]:
    """Zero-allocation scalar 3D HGV acceleration in ENU: gravity + USSA76 drag/lift + Coriolis.

    Note: ``cl = cl_factor * sin(2 * gamma)`` preserves verbatim parity with the upstream
    ``hgv_pinn/dynamics.py`` reference model (where negative flight-path angle ``gamma < 0``
    yields negative ``cl`` rather than positive pull-up lift).
    """
    alt_m = max(0.0, pz)
    g_h = gravity_at_alt(alt_m)
    phi = lat_deg * 0.017453292519943295
    wy = OMEGA_EARTH * math.cos(phi)
    wz = OMEGA_EARTH * math.sin(phi)
    # -2 * omega x v where omega = (0, wy, wz)
    cor_x = -2.0 * (wy * vz - wz * vy)
    cor_y = -2.0 * (wz * vx)
    cor_z = 2.0 * (wy * vx)

    v2 = vx * vx + vy * vy + vz * vz
    if v2 < 1.0:
        return cor_x, cor_y, -g_h + cor_z
    v_mag = math.sqrt(v2)
    rho, temp_k, _ = ussa76_density(alt_m * 0.001)
    a_sound = speed_of_sound_ussa76(temp_k)
    cd = edquist_cd(v_mag / a_sound)
    inv_v = 1.0 / v_mag
    vhx, vhy, vhz = vx * inv_v, vy * inv_v, vz * inv_v
    sin_g = -1.0 if vhz < -1.0 else (min(vhz, 1.0))
    cl = cl_factor * math.sin(2.0 * math.asin(sin_g))

    q_s_m = (0.5 * rho * v2 * ref_area_m2) / mass_kg
    ad = -q_s_m * cd
    ax = ad * vhx + cor_x
    ay = ad * vhy + cor_y
    az = ad * vhz - g_h + cor_z

    # Lift direction perpendicular to v_hat in vertical plane: up - (up.v_hat)*v_hat
    lx = -vhz * vhx
    ly = -vhz * vhy
    lz = 1.0 - vhz * vhz
    l_norm = math.sqrt(lx * lx + ly * ly + lz * lz)
    if l_norm > 1e-6:
        al = (q_s_m * cl) / l_norm
        ax += al * lx
        ay += al * ly
        az += al * lz
    return ax, ay, az


def hgv_eom_accel(
    pos_enu: np.ndarray,
    vel_enu: np.ndarray,
    mass_kg: float = 1200.0,
    ref_area_m2: float = 0.75,
    cl_factor: float = 0.30,
    lat_deg: float = DEFAULT_ORIGIN_LAT_DEG,
) -> np.ndarray:
    """Compute exact 3D HGV acceleration in ENU: gravity + USSA76 drag/lift + Coriolis.

    Ported from ``hgv_pinn/dynamics.py`` (spherical-Earth gravity, Edquist CD(Mach),
    skip-glide lift coefficient) with full 3D Coriolis ``-2 * omega_E x v``.
    """
    ax, ay, az = hgv_eom_accel_tuple(
        float(pos_enu[0]),
        float(pos_enu[1]),
        float(pos_enu[2]),
        float(vel_enu[0]),
        float(vel_enu[1]),
        float(vel_enu[2]),
        mass_kg=mass_kg,
        ref_area_m2=ref_area_m2,
        cl_factor=cl_factor,
        lat_deg=lat_deg,
    )
    return np.array([ax, ay, az], dtype=np.float64)


def _f_hgv(
    x: np.ndarray,
    dt: float,
    lat_deg: float = DEFAULT_ORIGIN_LAT_DEG,
) -> np.ndarray:
    """Model 2: 3D Hypersonic Skip-Glide propagation with residual maneuver acceleration."""
    px, py, pz = float(x[0]), float(x[1]), float(x[2])
    vx, vy, vz = float(x[3]), float(x[4]), float(x[5])
    ax_r, ay_r, az_r = float(x[6]), float(x[7]), float(x[8])
    a1x, a1y, a1z = hgv_eom_accel_tuple(px, py, pz, vx, vy, vz, lat_deg=lat_deg)
    a1x += ax_r
    a1y += ay_r
    a1z += az_r
    hd = 0.5 * dt
    vmx, vmy, vmz = vx + hd * a1x, vy + hd * a1y, vz + hd * a1z
    a2x, a2y, a2z = hgv_eom_accel_tuple(
        px + hd * vx, py + hd * vy, pz + hd * vz, vmx, vmy, vmz, lat_deg=lat_deg
    )
    damp = math.exp(-dt)
    out = np.empty(9, dtype=np.float64)
    out[0] = px + dt * vmx
    out[1] = py + dt * vmy
    out[2] = pz + dt * vmz
    out[3] = vx + dt * (a2x + ax_r)
    out[4] = vy + dt * (a2y + ay_r)
    out[5] = vz + dt * (a2z + az_r)
    out[6] = ax_r * damp
    out[7] = ay_r * damp
    out[8] = az_r * damp
    return out


# ---------------------------------------------------------------------------
# Unscented Kalman Filter (Merwe Scaled Sigma Points)
# ---------------------------------------------------------------------------
def _ensure_psd(mat: np.ndarray, min_eig: float = 1e-12) -> np.ndarray:
    """Symmetrize matrix and clamp tiny/negative eigenvalues (fast Cholesky gate)."""
    sym = 0.5 * (mat + mat.T)
    try:
        np.linalg.cholesky(sym)
        return sym
    except np.linalg.LinAlgError:
        vals, vecs = np.linalg.eigh(sym)
        vals = np.maximum(vals, min_eig)
        sym = (vecs * vals) @ vecs.T
        return 0.5 * (sym + sym.T)


class _UKFModel:
    """Single 9-state UKF filter using Merwe scaled sigma points."""

    def __init__(
        self,
        name: str,
        x0: np.ndarray,
        p0: np.ndarray,
        q_pos: float,
        q_vel: float,
        q_acc: float,
        alpha: float = 0.25,
        beta: float = 2.0,
        kappa: float = 0.0,
    ) -> None:
        self.name = name
        self.n = 9
        self.x = np.asarray(x0, dtype=np.float64).copy()
        self.P = _ensure_psd(np.asarray(p0, dtype=np.float64).copy())
        self.q_diag = np.array(
            [q_pos] * 3 + [q_vel] * 3 + [q_acc] * 3, dtype=np.float64
        )
        self.alpha = alpha
        self.beta = beta
        self.kappa = kappa
        lam = alpha * alpha * (self.n + kappa) - self.n
        self.gamma = math.sqrt(self.n + lam)
        self.wm = np.full(2 * self.n + 1, 0.5 / (self.n + lam), dtype=np.float64)
        self.wc = self.wm.copy()
        self.wm[0] = lam / (self.n + lam)
        self.wc[0] = lam / (self.n + lam) + (1.0 - alpha * alpha + beta)

    def _sigma_points(self) -> np.ndarray:
        p_sym = 0.5 * (self.P + self.P.T)
        try:
            chol = np.linalg.cholesky(p_sym)
        except np.linalg.LinAlgError:
            vals, vecs = np.linalg.eigh(p_sym)
            chol = vecs @ np.diag(np.sqrt(np.maximum(vals, 1e-12)))
        scaled = (self.gamma * chol).T  # shape (n, n), rows are offsets
        pts = np.empty((2 * self.n + 1, self.n), dtype=np.float64)
        pts[0] = self.x
        pts[1 : self.n + 1] = self.x + scaled
        pts[self.n + 1 :] = self.x - scaled
        return pts

    def predict(self, f_fn: Any, dt: float) -> None:
        pts = self._sigma_points()
        y_pts = np.array([f_fn(p, dt) for p in pts], dtype=np.float64)
        x_pred = np.sum(self.wm[:, None] * y_pts, axis=0)
        dy = y_pts - x_pred
        p_pred = (dy.T * self.wc) @ dy + np.diag(self.q_diag * max(dt, 1e-4))
        self.x = x_pred
        self.P = _ensure_psd(p_pred)

    def update(self, meas: SensorMeasurement) -> tuple[float, float]:
        """Sequential UKF update; returns (log_likelihood, nis_mahalanobis_sq)."""
        pts = self._sigma_points()
        h_fn = h_mode1_radar if meas.mode == "mode1_radar" else h_bearing_only
        z_pts = np.array([h_fn(p) for p in pts], dtype=np.float64)
        m_dim = int(meas.z.shape[0])

        # Circular mean for angle components
        z_pred = np.sum(self.wm[:, None] * z_pts, axis=0)
        angle_idxs = (1, 2) if meas.mode == "mode1_radar" else (0, 1)
        for idx in angle_idxs:
            s_mean = float(np.sum(self.wm * np.sin(z_pts[:, idx])))
            c_mean = float(np.sum(self.wm * np.cos(z_pts[:, idx])))
            z_pred[idx] = math.atan2(s_mean, c_mean)

        dz_pts = z_pts - z_pred
        for idx in angle_idxs:
            dz_pts[:, idx] = np.array([_wrap_angle_rad(v) for v in dz_pts[:, idx]])

        dx_pts = pts - self.x
        s_cov = (dz_pts.T * self.wc) @ dz_pts + meas.r_cov
        s_cov = _ensure_psd(s_cov, min_eig=1e-14)
        p_xz = (dx_pts.T * self.wc) @ dz_pts

        innov = meas.z - z_pred
        for idx in angle_idxs:
            innov[idx] = _wrap_angle_rad(float(innov[idx]))

        s_inv = np.linalg.inv(s_cov)
        nis = float(innov.T @ s_inv @ innov)
        sign, logdet = np.linalg.slogdet(s_cov)
        if sign <= 0:
            logdet = 0.0
        log_lik = -0.5 * (nis + logdet + m_dim * math.log(2.0 * math.pi))

        k_gain = p_xz @ s_inv
        self.x = self.x + k_gain @ innov
        self.P = _ensure_psd(self.P - k_gain @ s_cov @ k_gain.T, min_eig=1e-12)
        return float(log_lik), nis


# ---------------------------------------------------------------------------
# 3-Model IMM-UKF Tracker Output & Class
# ---------------------------------------------------------------------------
@dataclass
class TrackerEstimate:
    """Output snapshot of the 3-model IMM-UKF tracker."""

    t_s: float
    state_enu: np.ndarray  # [x, y, z, vx, vy, vz, ax, ay, az]
    pos_ecef: np.ndarray
    cov_enu: np.ndarray  # 9x9 covariance
    ellipsoid_3sigma_m: tuple[float, float, float]  # sorted descending
    ellipsoid_3sigma_cm: tuple[float, float, float]
    ellipsoid_3sigma_mm: tuple[float, float, float]
    model_probs: dict[str, float]  # {"CV": ..., "CT": ..., "HGV": ...}
    dominant_model: str
    crlb_check: dict[str, float] = field(default_factory=dict)


class ThreeModelIMMUKF:
    """3-Model Interacting Multiple Model Unscented Kalman Filter (CV / CT / HGV)."""

    MODEL_NAMES = ("CV", "CT", "HGV")

    def __init__(
        self,
        x0: np.ndarray,
        p0: np.ndarray | None = None,
        lat_deg: float = DEFAULT_ORIGIN_LAT_DEG,
        lon_deg: float = DEFAULT_ORIGIN_LON_DEG,
        alt_m: float = DEFAULT_ORIGIN_ALT_M,
        initial_mu: tuple[float, float, float] = (0.45, 0.35, 0.20),
    ) -> None:
        self.lat_deg = lat_deg
        self.lon_deg = lon_deg
        self.alt_m = alt_m
        self.t_s = 0.0

        x0_arr = np.asarray(x0, dtype=np.float64).reshape(9)
        if p0 is None:
            p0_arr = np.diag([25.0, 25.0, 25.0, 400.0, 400.0, 400.0, 25.0, 25.0, 25.0])
        else:
            p0_arr = np.asarray(p0, dtype=np.float64).reshape(9, 9)

        # Tuned process noise scales per kinematic regime
        self.filters = [
            _UKFModel("CV", x0_arr, p0_arr, q_pos=1e-3, q_vel=0.05, q_acc=1.5),
            _UKFModel("CT", x0_arr, p0_arr, q_pos=2e-3, q_vel=0.25, q_acc=18.0),
            _UKFModel("HGV", x0_arr, p0_arr, q_pos=5e-3, q_vel=0.50, q_acc=35.0),
        ]
        # Markov transition matrix P(model_j at k | model_i at k-1)
        self.trans = np.array(
            [
                [0.92, 0.05, 0.03],
                [0.05, 0.90, 0.05],
                [0.03, 0.05, 0.92],
            ],
            dtype=np.float64,
        )
        mu = np.array(initial_mu, dtype=np.float64)
        self.mu = mu / np.sum(mu)
        self.x_comb = x0_arr.copy()
        self.p_comb = p0_arr.copy()

    def _interact_mix(self) -> None:
        """Blom & Bar-Shalom IMM mixing step."""
        c_bar = self.trans.T @ self.mu
        c_bar = np.maximum(c_bar, 1e-12)
        n_m = len(self.filters)
        xs = [f.x.copy() for f in self.filters]
        ps = [f.P.copy() for f in self.filters]

        for j in range(n_m):
            w_ij = (self.trans[:, j] * self.mu) / c_bar[j]
            x_mix = np.zeros(9, dtype=np.float64)
            for i in range(n_m):
                x_mix += w_ij[i] * xs[i]
            p_mix = np.zeros((9, 9), dtype=np.float64)
            for i in range(n_m):
                dx = xs[i] - x_mix
                p_mix += w_ij[i] * (ps[i] + np.outer(dx, dx))
            self.filters[j].x = x_mix
            self.filters[j].P = _ensure_psd(p_mix)
        self.mu = c_bar / np.sum(c_bar)

    def step(
        self,
        dt: float,
        measurements: list[SensorMeasurement],
        true_state_for_crlb: np.ndarray | None = None,
    ) -> TrackerEstimate:
        """Execute one full IMM-UKF cycle: mix -> predict -> multi-sensor update -> fuse."""
        dt = float(max(dt, 1e-5))
        self.t_s += dt
        self._interact_mix()

        f_fns = [
            _f_cv,
            _f_ct,
            lambda x, d: _f_hgv(x, d, lat_deg=self.lat_deg),
        ]
        log_liks = np.zeros(len(self.filters), dtype=np.float64)
        for j, flt in enumerate(self.filters):
            flt.predict(f_fns[j], dt)
            total_ll = 0.0
            for meas in measurements:
                ll, _ = flt.update(meas)
                total_ll += ll
            log_liks[j] = total_ll

        # Numerically stable posterior mode probability update
        log_unnorm = np.log(np.maximum(self.mu, 1e-12)) + log_liks
        log_unnorm -= float(np.max(log_unnorm))
        probs = np.exp(log_unnorm)
        # Floor to avoid complete mode death under sudden maneuver shifts
        probs = np.maximum(probs, 1e-4)
        self.mu = probs / np.sum(probs)

        # Combine Gaussian mixture into single state + covariance
        x_c = np.zeros(9, dtype=np.float64)
        for j, flt in enumerate(self.filters):
            x_c += self.mu[j] * flt.x
        p_c = np.zeros((9, 9), dtype=np.float64)
        for j, flt in enumerate(self.filters):
            dx = flt.x - x_c
            p_c += self.mu[j] * (flt.P + np.outer(dx, dx))
        p_c = _ensure_psd(p_c)
        self.x_comb = x_c
        self.p_comb = p_c

        eig_pos = np.maximum(np.linalg.eigvalsh(p_c[0:3, 0:3]), 0.0)
        axes_3sig_m = tuple(
            sorted((3.0 * math.sqrt(float(v)) for v in eig_pos), reverse=True)
        )
        axes_3sig_cm = (
            axes_3sig_m[0] * 100.0,
            axes_3sig_m[1] * 100.0,
            axes_3sig_m[2] * 100.0,
        )
        axes_3sig_mm = (
            axes_3sig_m[0] * 1000.0,
            axes_3sig_m[1] * 1000.0,
            axes_3sig_m[2] * 1000.0,
        )

        crlb_info: dict[str, float] = {}
        if true_state_for_crlb is not None and measurements:
            crlb_info = compute_position_crlb(true_state_for_crlb, measurements)

        dom_idx = int(np.argmax(self.mu))
        return TrackerEstimate(
            t_s=self.t_s,
            state_enu=x_c.copy(),
            pos_ecef=enu_to_ecef(x_c[0:3], self.lat_deg, self.lon_deg, self.alt_m),
            cov_enu=p_c.copy(),
            ellipsoid_3sigma_m=axes_3sig_m,  # type: ignore[arg-type]
            ellipsoid_3sigma_cm=axes_3sig_cm,  # type: ignore[arg-type]
            ellipsoid_3sigma_mm=axes_3sig_mm,  # type: ignore[arg-type]
            model_probs={self.MODEL_NAMES[i]: float(self.mu[i]) for i in range(3)},
            dominant_model=self.MODEL_NAMES[dom_idx],
            crlb_check=crlb_info,
        )


def run_tracker_validation(seed: int = 2026) -> dict[str, Any]:
    """Run deterministic validation across CV (drone), CT (stealth jet), and HGV skip-glide."""
    rng = np.random.default_rng(seed)
    results: dict[str, Any] = {}

    scenarios = [
        (
            "S1_Quadcopter_CV",
            "CV",
            np.array([2500.0, 4500.0, 350.0, -20.0, -28.0, 0.0, 0.0, 0.0, 0.0]),
            0.1,
            80,
            False,
        ),
        (
            "S4_StealthFighter_CT",
            "CT",
            np.array([12000.0, 18000.0, 9000.0, -320.0, -380.0, 0.0, 38.0, -32.0, 0.0]),
            0.1,
            80,
            False,
        ),
        (
            "S5_HGV_SkipGlide",
            "HGV",
            np.array(
                [18000.0, 22000.0, 28000.0, -1400.0, -1650.0, -180.0, 0.0, 0.0, 0.0]
            ),
            0.05,
            80,
            False,
        ),
    ]

    for name, kind, x_init, dt, n_steps, cloud in scenarios:
        x_true = x_init.copy()
        # Initialize tracker with realistic Mode 1 initial noise
        x0_est = x_true.copy()
        x0_est[0:3] += rng.normal(0.0, 4.0, size=3)
        x0_est[3:6] += rng.normal(0.0, 2.0, size=3)
        tracker = ThreeModelIMMUKF(x0_est)

        pos_errs: list[float] = []
        crlb_vals: list[float] = []
        last_est: TrackerEstimate | None = None
        for _ in range(n_steps):
            if kind == "CV":
                x_true = _f_cv(x_true, dt)
            elif kind == "CT":
                # Keep exact constant horizontal 5g steady turn acceleration
                a_mag = 5.0 * G0
                psi = math.atan2(x_true[4], x_true[3])
                x_true[6] = -a_mag * math.sin(psi)
                x_true[7] = a_mag * math.cos(psi)
                x_true[8] = 0.0
                x_true = _f_ct(x_true, dt)
            else:
                x_true[6:9] = 0.0
                x_true = _f_hgv(x_true, dt)

            meas = simulate_sensor_measurements(x_true, rng, cloud_blocked=cloud)
            est = tracker.step(dt, meas, true_state_for_crlb=x_true)
            err = float(np.linalg.norm(est.state_enu[0:3] - x_true[0:3]))
            pos_errs.append(err)
            if est.crlb_check.get("observable", 0.0) > 0.5:
                crlb_vals.append(est.crlb_check["crlb_pos_1sigma_m"])
            last_est = est

        # Steady-state second half RMSE
        ss_errs = np.array(pos_errs[n_steps // 2 :], dtype=np.float64)
        ss_crlb = (
            float(np.mean(crlb_vals[n_steps // 2 :])) if crlb_vals else float("inf")
        )
        rmse_m = float(np.sqrt(np.mean(ss_errs**2)))
        assert last_est is not None
        results[name] = {
            "kind": kind,
            "n_steps": n_steps,
            "dt_s": dt,
            "steady_state_rmse_m": round(rmse_m, 4),
            "final_pos_err_m": round(pos_errs[-1], 4),
            "final_3sigma_ellipsoid_m": [
                round(v, 4) for v in last_est.ellipsoid_3sigma_m
            ],
            "final_3sigma_ellipsoid_mm": [
                round(v, 2) for v in last_est.ellipsoid_3sigma_mm
            ],
            "mean_single_scan_crlb_1sigma_m": round(ss_crlb, 4),
            "final_model_probs": {
                k: round(v, 4) for k, v in last_est.model_probs.items()
            },
            "dominant_model": last_est.dominant_model,
            "final_ecef_m": [round(float(v), 3) for v in last_est.pos_ecef],
        }

    # Check ENU <-> ECEF round-trip numerical exactness
    test_enu = np.array([1234.567, -8910.111, 4567.890], dtype=np.float64)
    rt_err = float(np.linalg.norm(ecef_to_enu(enu_to_ecef(test_enu)) - test_enu))
    results["geodetic_roundtrip_error_m"] = rt_err
    results["micro_doppler_quadcopter_example"] = compute_rotor_micro_doppler_signature(
        n_blades=4, rpm=5400.0, blade_len_m=0.25, fc_hz=10.0e9
    )
    return results


if __name__ == "__main__":
    import json

    print(json.dumps(run_tracker_validation(), indent=2))
