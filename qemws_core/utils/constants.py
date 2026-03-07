"""
Physical and Mathematical Constants for QEMWS

All constants in SI units unless otherwise noted.
"""

import numpy as np


# ============================================================================
# Physical Constants
# ============================================================================

# Speed of light (m/s)
C = 299792458.0

# Planck constant (J·s)
H = 6.62607015e-34

# Reduced Planck constant (J·s)
HBAR = H / (2 * np.pi)

# Boltzmann constant (J/K)
K_B = 1.380649e-23

# Elementary charge (C)
E = 1.602176634e-19

# Electron mass (kg)
M_E = 9.1093837015e-31


# ============================================================================
# QEMWS System Constants
# ============================================================================

# Wavelengths (m)
PUMP_WAVELENGTH = 532e-9      # 532 nm (green)
SIGNAL_WAVELENGTH = 910e-9    # 910 nm (near-IR)
IDLER_WAVELENGTH = 1550e-9    # 1550 nm (telecom)

# Frequencies (Hz)
PUMP_FREQUENCY = C / PUMP_WAVELENGTH
SIGNAL_FREQUENCY = C / SIGNAL_WAVELENGTH
IDLER_FREQUENCY = C / IDLER_WAVELENGTH

# Photon energies (J)
PUMP_ENERGY = H * PUMP_FREQUENCY
SIGNAL_ENERGY = H * SIGNAL_FREQUENCY
IDLER_ENERGY = H * IDLER_FREQUENCY

# Pair generation rate (pairs/second)
PAIR_GENERATION_RATE = 1e11

# Coincidence window (seconds)
COINCIDENCE_WINDOW = 100e-12  # 100 ps

# Noise rejection ratio
NOISE_REJECTION_RATIO = 250


# ============================================================================
# Antenna Parameters
# ============================================================================

# Maximum steering angle (degrees)
MAX_STEERING_ANGLE = 60.0

# Beamwidth (degrees)
BEAMWIDTH = 0.5

# Sidelobe level (dB)
SIDELOBE_LEVEL_DB = -40.0

# Number of array elements
N_ARRAY_ELEMENTS = 64


# ============================================================================
# LPI Waveform Parameters
# ============================================================================

# Time-bandwidth product
TIME_BANDWIDTH_PRODUCT = 10000

# Detection threshold
DETECTION_THRESHOLD = 0.01

# Maximum hopping rate (hops/second)
MAX_HOPPING_RATE = 10000

# Number of frequency channels
N_FREQUENCY_CHANNELS = 1000


# ============================================================================
# Tracking Parameters
# ============================================================================

# Maximum tracking range (m)
MAX_TRACKING_RANGE = 50000.0  # 50 km

# Maximum number of tracks
MAX_TRACKS = 200

# Track confirmation threshold
TRACK_CONFIRM_THRESHOLD = 3

# Coast timeout (seconds)
COAST_TIMEOUT = 10.0

# Minimum detection probability
MIN_DETECTION_PROB = 0.01


# ============================================================================
# Photoacoustic Parameters
# ============================================================================

# Number of sensor elements
N_PHOTOACOUSTIC_ELEMENTS = 192

# Array diameter (m)
PHOTOACOUSTIC_ARRAY_DIAMETER = 0.2

# Operating frequency (Hz)
PHOTOACOUSTIC_FREQUENCY = 1e6  # 1 MHz


# ============================================================================
# Network Parameters
# ============================================================================

# LINK-16 update rate (seconds)
LINK16_UPDATE_RATE = 12.0

# C4ISR message timeout (seconds)
C4ISR_TIMEOUT = 30.0


# ============================================================================
# Unit Conversions
# ============================================================================

# Degrees to radians
DEG2RAD = np.pi / 180.0

# Radians to degrees
RAD2DEG = 180.0 / np.pi

# Meters to kilometers
M2KM = 1e-3

# Kilometers to meters
KM2M = 1e3

# Meters per second to knots
MPS2KTS = 1.94384

# Knots to meters per second
KTS2MPS = 0.514444

# Feet to meters
FT2M = 0.3048

# Meters to feet
M2FT = 3.28084


# ============================================================================
# Threat Classification Thresholds
# ============================================================================

# Speed thresholds (m/s)
FIGHTER_MIN_SPEED = 150.0
MISSILE_MIN_SPEED = 200.0
HGV_MIN_SPEED = 1500.0

# RCS thresholds (m²)
UAV_MAX_RCS = 0.1
CRUISE_MISSILE_MAX_RCS = 0.5
FIGHTER_TYPICAL_RCS = 5.0


# ============================================================================
# Performance Targets (from QEMWS specification)
# ============================================================================

SPEC_TRACKING_RANGE_KM = 50
SPEC_DETECTION_PROBABILITY = 0.01
SPEC_NOISE_REJECTION = 250
SPEC_BEAMWIDTH_DEG = 0.5
SPEC_SIDELOBE_LEVEL_DB = -40
SPEC_TIME_BANDWIDTH_PRODUCT = 10000
SPEC_STEERING_RANGE_DEG = 60
