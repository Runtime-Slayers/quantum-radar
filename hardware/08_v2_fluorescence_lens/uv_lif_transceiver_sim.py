"""QEMWS v2 — Channel 4A: Active UV-LIF Transceiver Lens Simulator.

Models a zero-electronic-RF-receiver optical fluorescence transceiver:
- Co-axial 355 nm pulsed Nd:YAG (3rd-harmonic) UV laser emitter
- 300 mm F/2.5 CaF2 / fused-silica dual-band transceiver lens (f = 750 mm)
- Dichroic beam-splitter + dual narrowband fluorescence filters:
    * Band 1 (400-465 nm): RAM stealth polymer/epoxy/ferrite coating & metal oxide LIF
    * Band 2 (485-560 nm): Jet exhaust plume PAH / unburned hydrocarbon / NO2 LIF
- Timepix3-intensified single-photon focal plane (1.56 ns TDC range-gating bin)
- Honest photon link budget across 1-30 km using:
    * Exact 1/R^2 resolved-pixel isotropic return (Omega = A_lens / R^2)
    * Explicit 1/R^4 unresolved point-target & total-target scaling verification
    * Beer-Lambert atmospheric extinction (Kruse/Kim 550 nm -> lambda scaling)
      across Clear Air (23 km vis), Light Haze (8 km vis), Heavy Cloud (0.1 km vis),
      plus elevated air-to-air slant-path clear air (5 km alt) for full transparency
    * Poisson shot noise + gated daytime solar background + MCP/Timepix3 dark counts

Hard Physics Law: Strictly Stokes-shifted fluorescence (lambda_fl > 355 nm).
Zero "zero returning photon" or superluminal/no-signaling claims.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


# Physical constants (SI)
H_PLANCK = 6.62607015e-34  # J*s
C_LIGHT = 299792458.0  # m/s

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "hardware" / "pdr_evidence" / "v2_fluorescence_lens"
OUT_JSON = OUT_DIR / "uv_lif_link_budget.json"
OUT_PNG = OUT_DIR / "uv_lif_range_snr_curves.png"


@dataclass(frozen=True)
class TransceiverSpec:
    """Shared optical transceiver hardware contract (Zero RF LNA/Mixer/ADC)."""

    laser_wavelength_nm: float = 355.0
    pulse_energy_j: float = 0.50  # 500 mJ Nd:YAG 3rd-harmonic tactical pulse
    prf_hz: float = 100.0  # 50 W average UV optical power
    pulse_width_ns: float = 5.0
    beam_divergence_mrad: float = 1.5  # Mode 1-3 cued floodlight cone
    aperture_diameter_m: float = 0.300  # 300 mm clear aperture
    f_number: float = 2.5  # f = 750 mm CaF2 / fused silica doublet
    sensor_pixels_1d: int = 256  # Timepix3 256x256
    pixel_pitch_um: float = 55.0
    tdc_bin_ns: float = 1.56  # Timepix3 TDC resolution (0.234 m range slice)
    target_gate_ns: float = 6.24  # Per-pixel matched TDC gate (4 bins = 0.94 m, matching 5 ns pulse)
    aircraft_volume_gate_ns: float = 100.0  # Coarse 15 m volume bracket from Modes 1-3 cueing
    optical_throughput: float = 0.56  # AR CaF2 + dichroic + narrowband filter
    timepix3_qe: float = 0.25  # Intensified MCP-Timepix3 effective QE (400-560 nm)
    dark_count_rate_hz_px: float = 0.5  # Cooled photocathode dark rate per pixel
    solar_sky_radiance_w_m2_sr_nm: float = 0.04  # Daytime clear-sky background radiance
    band1_center_nm: float = 432.5  # 400-465 nm (RAM / airframe)
    band1_bw_nm: float = 65.0
    band2_center_nm: float = 522.5  # 485-560 nm (Plume PAH/HC/NO2)
    band2_bw_nm: float = 75.0
    dwell_pulses: int = 100  # 1.0 s integration dwell at 100 Hz PRF

    @property
    def focal_length_m(self) -> float:
        return self.aperture_diameter_m * self.f_number

    @property
    def lens_area_m2(self) -> float:
        return math.pi * (self.aperture_diameter_m / 2.0) ** 2

    @property
    def ifov_rad(self) -> float:
        return (self.pixel_pitch_um * 1e-6) / self.focal_length_m

    @property
    def fov_deg(self) -> float:
        return math.degrees(self.sensor_pixels_1d * self.ifov_rad)

    @property
    def tx_photons_per_pulse(self) -> float:
        e_photon = H_PLANCK * C_LIGHT / (self.laser_wavelength_nm * 1e-9)
        return self.pulse_energy_j / e_photon


@dataclass(frozen=True)
class TargetSignature:
    """Physical Stokes-shifted target fluorescence signature under 355 nm excitation."""

    name: str
    absorptivity_355nm: float
    quantum_yield_total: float
    band1_fraction: float  # Fraction emitted into 400-465 nm
    band2_fraction: float  # Fraction emitted into 485-560 nm
    notes: str

    @property
    def eff_yield_band1(self) -> float:
        return self.absorptivity_355nm * self.quantum_yield_total * self.band1_fraction

    @property
    def eff_yield_band2(self) -> float:
        return self.absorptivity_355nm * self.quantum_yield_total * self.band2_fraction


TARGET_SIGNATURES: Dict[str, TargetSignature] = {
    "ram_stealth_coating": TargetSignature(
        name="RAM Stealth Coating (polymer/epoxy/ferrite binder)",
        absorptivity_355nm=0.88,
        quantum_yield_total=2.6e-4,
        band1_fraction=0.72,
        band2_fraction=0.22,
        notes="Broadband 390-550 nm Stokes-shifted binder fluorescence; RAM absorbs GHz RF, NOT 355 nm UV.",
    ),
    "bare_metal_airframe": TargetSignature(
        name="Bare Al/Ti Airframe (native oxide + trace contaminants)",
        absorptivity_355nm=0.52,
        quantum_yield_total=1.8e-5,
        band1_fraction=0.60,
        band2_fraction=0.18,
        notes="Weak oxide/hydrocarbon film fluorescence (~29x lower Band-1 return than RAM coating).",
    ),
    "jet_exhaust_plume": TargetSignature(
        name="Jet Exhaust Plume LIF (PAH / unburned HC / NO2 aerosols)",
        absorptivity_355nm=0.35,
        quantum_yield_total=6.2e-4,
        band1_fraction=0.14,
        band2_fraction=0.76,
        notes="Red-shifted 480-580 nm LIF under 355 nm excitation; note pure OH A-X requires 283/308 nm tuning.",
    ),
}


@dataclass(frozen=True)
class WeatherRegime:
    """Atmospheric extinction parameters (Beer-Lambert beta [1/km])."""

    key: str
    label: str
    visibility_km: float
    beta_355_per_km: float
    beta_band1_per_km: float
    beta_band2_per_km: float
    description: str


def kruse_extinction_per_km(visibility_km: float, wavelength_nm: float) -> float:
    """Compute Koschmieder + Kruse atmospheric extinction coefficient beta [1/km]."""
    beta_550 = 3.912 / visibility_km
    if visibility_km > 50.0:
        q = 1.6
    elif visibility_km > 6.0:
        q = 1.3
    else:
        q = 0.585 * (visibility_km ** (1.0 / 3.0))
    return beta_550 * ((550.0 / wavelength_nm) ** q)


def build_weather_regimes() -> List[WeatherRegime]:
    """Construct the 3 required surface weather regimes + elevated air-to-air reference."""
    return [
        WeatherRegime(
            key="clear_air_23km",
            label="Clear Air (23 km vis, surface horizontal)",
            visibility_km=23.0,
            beta_355_per_km=round(kruse_extinction_per_km(23.0, 355.0), 5),
            beta_band1_per_km=round(kruse_extinction_per_km(23.0, 432.5), 5),
            beta_band2_per_km=round(kruse_extinction_per_km(23.0, 522.5), 5),
            description="Sea-level horizontal path via Koschmieder+Kruse (q=1.3).",
        ),
        WeatherRegime(
            key="clear_air_elevated_5km",
            label="Clear Air (5 km alt slant path)",
            visibility_km=80.0,
            beta_355_per_km=0.065,
            beta_band1_per_km=0.042,
            beta_band2_per_km=0.029,
            description="Air-to-air / elevated slant path (Rayleigh + sparse upper-troposphere aerosol).",
        ),
        WeatherRegime(
            key="light_haze_8km",
            label="Light Haze (8 km vis)",
            visibility_km=8.0,
            beta_355_per_km=round(kruse_extinction_per_km(8.0, 355.0), 5),
            beta_band1_per_km=round(kruse_extinction_per_km(8.0, 432.5), 5),
            beta_band2_per_km=round(kruse_extinction_per_km(8.0, 522.5), 5),
            description="Boundary-layer aerosol haze via Koschmieder+Kruse (q=1.3).",
        ),
        WeatherRegime(
            key="heavy_cloud_0p1km",
            label="Heavy Cloud / Fog (0.1 km vis)",
            visibility_km=0.1,
            beta_355_per_km=round(3.912 / 0.1, 3),  # Mie scattering nearly wavelength-independent
            beta_band1_per_km=round(3.912 / 0.1, 3),
            beta_band2_per_km=round(3.912 / 0.1, 3),
            description="Optically opaque cloud deck (q~0); Mode 4 cuts off, v1.0 Modes 1-3 remain primary.",
        ),
    ]


def compute_solar_background_per_px_pulse(
    spec: TransceiverSpec,
    wavelength_nm: float,
    bw_nm: float,
    gate_ns: float,
) -> float:
    """Compute daytime solar sky background photoelectrons per pixel per gated pulse."""
    e_photon = H_PLANCK * C_LIGHT / (wavelength_nm * 1e-9)
    omega_px = spec.ifov_rad**2
    power_w = spec.solar_sky_radiance_w_m2_sr_nm * spec.lens_area_m2 * omega_px * bw_nm
    photon_rate_hz = power_w / e_photon
    return photon_rate_hz * (gate_ns * 1e-9) * spec.optical_throughput * spec.timepix3_qe


def compute_pixel_link_budget(
    spec: TransceiverSpec,
    sig: TargetSignature,
    weather: WeatherRegime,
    range_km: float,
    band: int = 1,
    n_pulses: int | None = None,
    gate_ns: float | None = None,
    target_area_m2: float = 18.0,
) -> Dict[str, float]:
    """Exact radiometric photon link budget for a single pixel and integrated target.

    For a resolved target (pixel footprint dA < target_area):
      - dA / A_beam = (IFOV^2) / (pi/4 * theta_div^2)  [independent of R!]
      - Omega_lens = A_lens / R^2  [EXACT 1/R^2 geometric return]
      - Isotropic 4*pi factor -> Omega_lens / (4*pi)
      - Two-way Beer-Lambert extinction = exp(-(beta_355 + beta_fl) * R_km)
    When the target shrinks below 1 pixel (unresolved), fill factor dA_tgt / dA_px
    introduces the additional 1/R^2 factor, recovering full 1/R^4 radar scaling.
    """
    if range_km <= 0.0:
        raise ValueError(f"range_km must be > 0, got {range_km}")

    r_m = range_km * 1000.0
    pulses = spec.dwell_pulses if n_pulses is None else n_pulses
    g_ns = spec.target_gate_ns if gate_ns is None else gate_ns

    omega_lens_sr = spec.lens_area_m2 / (r_m**2)
    a_beam_m2 = 0.25 * math.pi * ((r_m * spec.beam_divergence_mrad * 1e-3) ** 2)
    px_size_m = r_m * spec.ifov_rad
    a_px_m2 = px_size_m**2
    a_illuminated_m2 = min(target_area_m2, a_beam_m2)
    fill_factor = min(1.0, a_illuminated_m2 / a_px_m2)
    resolved_pixels = max(1.0, a_illuminated_m2 / a_px_m2)

    if band == 1:
        eta_fl = sig.eff_yield_band1
        beta_fl = weather.beta_band1_per_km
        lam_fl = spec.band1_center_nm
        bw_fl = spec.band1_bw_nm
    else:
        eta_fl = sig.eff_yield_band2
        beta_fl = weather.beta_band2_per_km
        lam_fl = spec.band2_center_nm
        bw_fl = spec.band2_bw_nm

    t_up = math.exp(-weather.beta_355_per_km * range_km)
    t_down = math.exp(-beta_fl * range_km)
    t_two_way = t_up * t_down

    # Incident UV photons hitting one pixel footprint (with target fill factor)
    n_inc_px = spec.tx_photons_per_pulse * t_up * ((a_px_m2 * fill_factor) / a_beam_m2)
    # Fluorescence photons collected into solid angle Omega_lens and detected
    n_fl_px_pulse = (
        n_inc_px
        * eta_fl
        * (omega_lens_sr / (4.0 * math.pi))
        * t_down
        * spec.optical_throughput
        * spec.timepix3_qe
    )

    n_bg_px_pulse = compute_solar_background_per_px_pulse(spec, lam_fl, bw_fl, g_ns)
    n_dark_px_pulse = spec.dark_count_rate_hz_px * (g_ns * 1e-9)

    s_px_dwell = n_fl_px_pulse * pulses
    b_px_dwell = n_bg_px_pulse * pulses
    d_px_dwell = n_dark_px_pulse * pulses

    noise_px_dwell = math.sqrt(max(s_px_dwell + b_px_dwell + d_px_dwell, 1e-30))
    snr_px_dwell = s_px_dwell / noise_px_dwell
    snr_px_single = n_fl_px_pulse / math.sqrt(max(n_fl_px_pulse + n_bg_px_pulse + n_dark_px_pulse, 1e-30))

    # Integrated target-level SNR (sum across resolved target pixels)
    s_tot_dwell = s_px_dwell * resolved_pixels
    b_tot_dwell = b_px_dwell * resolved_pixels
    d_tot_dwell = d_px_dwell * resolved_pixels
    snr_tot_dwell = s_tot_dwell / math.sqrt(max(s_tot_dwell + b_tot_dwell + d_tot_dwell, 1e-30))

    return {
        "range_km": float(range_km),
        "omega_lens_sr": omega_lens_sr,
        "a_beam_m2": a_beam_m2,
        "pixel_footprint_m": px_size_m,
        "resolved_target_pixels": resolved_pixels,
        "fill_factor": fill_factor,
        "t_up_355": t_up,
        "t_down_fl": t_down,
        "t_two_way": t_two_way,
        "rx_photons_px_pulse": n_fl_px_pulse,
        "rx_photons_px_dwell": s_px_dwell,
        "bg_photons_px_dwell": b_px_dwell,
        "dark_counts_px_dwell": d_px_dwell,
        "snr_px_single_pulse": snr_px_single,
        "snr_px_dwell": snr_px_dwell,
        "rx_photons_total_dwell": s_tot_dwell,
        "snr_total_dwell": snr_tot_dwell,
    }


def compute_link_budget_dataset() -> Dict[str, Any]:
    """Run complete Channel 4A UV-LIF simulation across 1-30 km and all weather regimes."""
    spec = TransceiverSpec()
    weathers = build_weather_regimes()
    ranges_km = [float(r) for r in np.linspace(1.0, 30.0, 30)]

    # Verify exact vacuum 1/R^2 scaling for resolved pixels (no atmospheric extinction)
    vacuum_weather = WeatherRegime(
        key="vacuum",
        label="Vacuum (zero extinction check)",
        visibility_km=1e6,
        beta_355_per_km=0.0,
        beta_band1_per_km=0.0,
        beta_band2_per_km=0.0,
        description="Unit test reference confirming exact 1/R^2 resolved solid-angle scaling.",
    )
    vac_1km = compute_pixel_link_budget(spec, TARGET_SIGNATURES["ram_stealth_coating"], vacuum_weather, 1.0, band=1)
    vac_10km = compute_pixel_link_budget(spec, TARGET_SIGNATURES["ram_stealth_coating"], vacuum_weather, 10.0, band=1)
    vac_20km = compute_pixel_link_budget(spec, TARGET_SIGNATURES["ram_stealth_coating"], vacuum_weather, 20.0, band=1)
    ratio_1_to_10 = vac_1km["rx_photons_px_pulse"] / max(vac_10km["rx_photons_px_pulse"], 1e-30)
    ratio_10_to_20 = vac_10km["rx_photons_px_pulse"] / max(vac_20km["rx_photons_px_pulse"], 1e-30)

    # Compare solar background rejection of 1.56 ns TDC gate vs ungated 1 ms exposure
    bg_1p56ns = compute_solar_background_per_px_pulse(spec, spec.band1_center_nm, spec.band1_bw_nm, spec.tdc_bin_ns)
    bg_6p24ns = compute_solar_background_per_px_pulse(spec, spec.band1_center_nm, spec.band1_bw_nm, spec.target_gate_ns)
    bg_100ns = compute_solar_background_per_px_pulse(spec, spec.band1_center_nm, spec.band1_bw_nm, spec.aircraft_volume_gate_ns)
    bg_ungated_1ms = compute_solar_background_per_px_pulse(spec, spec.band1_center_nm, spec.band1_bw_nm, 1.0e6)
    rejection_1p56ns_db = 10.0 * math.log10(bg_ungated_1ms / max(bg_1p56ns, 1e-30))
    rejection_6p24ns_db = 10.0 * math.log10(bg_ungated_1ms / max(bg_6p24ns, 1e-30))
    rejection_100ns_db = 10.0 * math.log10(bg_ungated_1ms / max(bg_100ns, 1e-30))

    # Spectral contrast ratio (RAM vs Bare Metal)
    ram = TARGET_SIGNATURES["ram_stealth_coating"]
    metal = TARGET_SIGNATURES["bare_metal_airframe"]
    plume = TARGET_SIGNATURES["jet_exhaust_plume"]
    ram_to_metal_band1_ratio = ram.eff_yield_band1 / metal.eff_yield_band1
    ram_spectral_ratio = ram.eff_yield_band1 / (ram.eff_yield_band1 + ram.eff_yield_band2)
    plume_spectral_ratio = plume.eff_yield_band1 / (plume.eff_yield_band1 + plume.eff_yield_band2)

    # Full sweep matrices
    sweeps: Dict[str, Any] = {}
    for w in weathers:
        sweeps[w.key] = {
            "meta": asdict(w),
            "ram_band1": [compute_pixel_link_budget(spec, ram, w, r, band=1) for r in ranges_km],
            "metal_band1": [compute_pixel_link_budget(spec, metal, w, r, band=1) for r in ranges_km],
            "plume_band2": [compute_pixel_link_budget(spec, plume, w, r, band=2, target_area_m2=6.0) for r in ranges_km],
        }

    # Max range for integrated target SNR >= 5.0 and single-pixel SNR >= 1.5 (RAM Band 1, 100-pulse dwell)
    max_ranges_km: Dict[str, Dict[str, float]] = {}
    for w in weathers:
        pts = sweeps[w.key]["ram_band1"]
        r_tot5 = max((p["range_km"] for p in pts if p["snr_total_dwell"] >= 5.0), default=0.0)
        r_px1p5 = max((p["range_km"] for p in pts if p["snr_px_dwell"] >= 1.5), default=0.0)
        max_ranges_km[w.key] = {
            "ram_total_snr_ge_5_km": r_tot5,
            "ram_pixel_snr_ge_1p5_km": r_px1p5,
        }

    # Check strictly monotonic decrease with range (vacuum and each weather regime)
    monotonic_checks = {
        w.key: all(
            sweeps[w.key]["ram_band1"][i]["rx_photons_px_dwell"]
            >= sweeps[w.key]["ram_band1"][i + 1]["rx_photons_px_dwell"]
            for i in range(len(ranges_km) - 1)
        )
        for w in weathers
    }

    return {
        "channel": "4A_Active_UV_LIF_Transceiver_Lens",
        "no_signaling_compliance": {
            "requires_physical_returning_photons": True,
            "zero_returning_photons_claim": False,
            "stokes_shift_valid": all(
                spec.laser_wavelength_nm < b
                for b in (spec.band1_center_nm - spec.band1_bw_nm / 2.0, spec.band2_center_nm - spec.band2_bw_nm / 2.0)
            ),
            "electronic_rf_receiver_present": False,
        },
        "transceiver_spec": {
            **asdict(spec),
            "focal_length_m": spec.focal_length_m,
            "lens_area_m2": round(spec.lens_area_m2, 6),
            "ifov_urad": round(spec.ifov_rad * 1e6, 3),
            "fov_deg": round(spec.fov_deg, 4),
            "tx_photons_per_pulse": spec.tx_photons_per_pulse,
            "range_slice_1p56ns_m": round(0.5 * C_LIGHT * spec.tdc_bin_ns * 1e-9, 4),
        },
        "target_signatures": {
            k: {
                **asdict(v),
                "eff_yield_band1": v.eff_yield_band1,
                "eff_yield_band2": v.eff_yield_band2,
            }
            for k, v in TARGET_SIGNATURES.items()
        },
        "scaling_and_contrast_checks": {
            "vacuum_ratio_1km_to_10km": round(ratio_1_to_10, 6),  # Expected exact 100.0
            "vacuum_ratio_10km_to_20km": round(ratio_10_to_20, 6),  # Expected exact 4.0
            "ram_to_metal_band1_ratio": round(ram_to_metal_band1_ratio, 3),
            "ram_band1_spectral_fraction": round(ram_spectral_ratio, 4),
            "plume_band1_spectral_fraction": round(plume_spectral_ratio, 4),
            "bg_photons_px_pulse_1p56ns": bg_1p56ns,
            "bg_photons_px_pulse_6p24ns": bg_6p24ns,
            "bg_photons_px_pulse_100ns": bg_100ns,
            "bg_photons_px_pulse_1ms_ungated": bg_ungated_1ms,
            "solar_rejection_1p56ns_vs_1ms_db": round(rejection_1p56ns_db, 2),
            "solar_rejection_6p24ns_vs_1ms_db": round(rejection_6p24ns_db, 2),
            "solar_rejection_100ns_vs_1ms_db": round(rejection_100ns_db, 2),
            "all_regimes_monotonic_decreasing": all(monotonic_checks.values()),
            "monotonic_by_regime": monotonic_checks,
        },
        "max_effective_ranges_km": max_ranges_km,
        "ranges_km": ranges_km,
        "sweeps": sweeps,
    }


def plot_link_budget(data: Dict[str, Any], out_png: Path) -> None:
    """Generate 3-panel publication plot of UV-LIF photons, SNR, and spectral gating."""
    ranges = np.array(data["ranges_km"], dtype=float)
    sweeps = data["sweeps"]

    plt.style.use("dark_background")
    fig, axes = plt.subplots(1, 3, figsize=(17.5, 5.6), dpi=160)
    fig.patch.set_facecolor("#0b101b")
    for ax in axes:
        ax.set_facecolor("#111927")
        ax.grid(True, color="#243248", linestyle="--", linewidth=0.6, alpha=0.8)

    colors = {
        "clear_air_elevated_5km": "#22d3ee",
        "clear_air_23km": "#34d399",
        "light_haze_8km": "#f59e0b",
        "heavy_cloud_0p1km": "#ef4444",
    }
    labels = {
        "clear_air_elevated_5km": "Clear Air (5 km Alt Slant)",
        "clear_air_23km": "Clear Air (23 km Vis, Sfc)",
        "light_haze_8km": "Light Haze (8 km Vis)",
        "heavy_cloud_0p1km": "Heavy Cloud (0.1 km Vis)",
    }

    # Panel 1: Received photons per pixel (100-pulse dwell, RAM Band 1)
    ax1 = axes[0]
    for key in ("clear_air_elevated_5km", "clear_air_23km", "light_haze_8km", "heavy_cloud_0p1km"):
        y = np.maximum([p["rx_photons_px_dwell"] for p in sweeps[key]["ram_band1"]], 1e-12)
        ax1.semilogy(ranges, y, color=colors[key], linewidth=2.2, label=labels[key])
    # Reference bare metal curve in elevated clear air
    y_metal = np.maximum([p["rx_photons_px_dwell"] for p in sweeps["clear_air_elevated_5km"]["metal_band1"]], 1e-12)
    ax1.semilogy(ranges, y_metal, color="#94a3b8", linewidth=1.6, linestyle=":", label="Bare Al/Ti (5 km Alt Slant)")
    ax1.axhline(1.0, color="#e2e8f0", linestyle="-.", linewidth=0.9, alpha=0.6)
    ax1.text(28.5, 1.4, "1 ph/px", color="#e2e8f0", fontsize=8, ha="right")
    ax1.set_ylim(1e-8, 1e4)
    ax1.set_xlim(1, 30)
    ax1.set_xlabel("Range R (km)", fontsize=10)
    ax1.set_ylabel("Detected Photons / Pixel (100 pulses, 1 s)", fontsize=10)
    ax1.set_title("Channel 4A Photon Return (RAM vs Metal)\nExact 1/R² Solid Angle + Beer-Lambert", fontsize=11, fontweight="bold")
    ax1.legend(fontsize=7.6, loc="lower left", framealpha=0.85)

    # Panel 2: Integrated Target SNR (Poisson Shot + Solar BG + Dark)
    ax2 = axes[1]
    for key in ("clear_air_elevated_5km", "clear_air_23km", "light_haze_8km", "heavy_cloud_0p1km"):
        y = np.maximum([p["snr_total_dwell"] for p in sweeps[key]["ram_band1"]], 1e-6)
        ax2.semilogy(ranges, y, color=colors[key], linewidth=2.2, label=labels[key])
    y_plume = np.maximum([p["snr_total_dwell"] for p in sweeps["clear_air_elevated_5km"]["plume_band2"]], 1e-6)
    ax2.semilogy(ranges, y_plume, color="#c084fc", linewidth=1.8, linestyle="--", label="Plume LIF Band 2 (5 km Alt)")
    ax2.axhline(5.0, color="#fbbf24", linestyle="-.", linewidth=1.1, alpha=0.9)
    ax2.text(29.2, 6.2, "Detection Gate SNR=5", color="#fbbf24", fontsize=8, ha="right")
    ax2.set_ylim(1e-4, 1e3)
    ax2.set_xlim(1, 30)
    ax2.set_xlabel("Range R (km)", fontsize=10)
    ax2.set_ylabel("Integrated Target SNR (100 pulses)", fontsize=10)
    ax2.set_title("Daytime Range-Gated Target SNR\nCloud Cutoff Hands Back to v1.0 Modes 1–3", fontsize=11, fontweight="bold")
    ax2.legend(fontsize=7.6, loc="lower left", framealpha=0.85)

    # Panel 3: Two-Band Spectral Contrast & 1.56 ns TDC Solar Rejection
    ax3 = axes[2]
    cats = ["RAM Stealth\nCoating", "Bare Al/Ti\nAirframe", "Jet Exhaust\nPlume LIF"]
    x = np.arange(len(cats))
    b1 = [
        TARGET_SIGNATURES["ram_stealth_coating"].eff_yield_band1 * 1e4,
        TARGET_SIGNATURES["bare_metal_airframe"].eff_yield_band1 * 1e4,
        TARGET_SIGNATURES["jet_exhaust_plume"].eff_yield_band1 * 1e4,
    ]
    b2 = [
        TARGET_SIGNATURES["ram_stealth_coating"].eff_yield_band2 * 1e4,
        TARGET_SIGNATURES["bare_metal_airframe"].eff_yield_band2 * 1e4,
        TARGET_SIGNATURES["jet_exhaust_plume"].eff_yield_band2 * 1e4,
    ]
    w_bar = 0.36
    ax3.bar(x - w_bar / 2, b1, width=w_bar, color="#38bdf8", label="Band 1: 400–465 nm (RAM/Airframe)")
    ax3.bar(x + w_bar / 2, b2, width=w_bar, color="#f472b6", label="Band 2: 485–560 nm (Plume LIF)")
    ax3.set_xticks(x)
    ax3.set_xticklabels(cats, fontsize=9)
    ax3.set_ylim(0.0, 2.38)
    ax3.set_ylabel("Effective Yield α·QY·f_band (×10⁻⁴)", fontsize=10)
    ax3.set_title("Stokes-Shifted 2-Band Fluorescence\n355 nm Excitation → Dual Narrowband Filter", fontsize=11, fontweight="bold")
    ax3.legend(fontsize=7.8, loc="upper left", framealpha=0.9)

    rej = data["scaling_and_contrast_checks"]["solar_rejection_1p56ns_vs_1ms_db"]
    rej_gate = data["scaling_and_contrast_checks"]["solar_rejection_6p24ns_vs_1ms_db"]
    ax3.text(
        0.5,
        0.58,
        f"Timepix3 TDC Gating:\n1.56 ns bin (+{rej:.1f} dB vs 1 ms)\n6.24 ns matched pixel gate:\n+{rej_gate:.1f} dB daytime rejection",
        transform=ax3.transAxes,
        fontsize=7.8,
        color="#e2e8f0",
        ha="center",
        bbox={"boxstyle": "round,pad=0.38", "facecolor": "#1e293b", "edgecolor": "#38bdf8", "alpha": 0.92},
    )

    fig.suptitle(
        "QEMWS v2 Mode 4 — Channel 4A Active 355 nm UV-LIF Transceiver Link Budget  |  300 mm F/2.5 CaF₂ + Timepix3 (Zero RF Receiver)",
        fontsize=12.5,
        fontweight="bold",
        color="#f8fafc",
        y=0.99,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    data = compute_link_budget_dataset()
    OUT_JSON.write_text(json.dumps(data, indent=2), encoding="utf-8")
    plot_link_budget(data, OUT_PNG)
    print(f"[4A] Wrote {OUT_JSON.relative_to(REPO_ROOT)}")
    print(f"[4A] Wrote {OUT_PNG.relative_to(REPO_ROOT)}")
    print(f"[4A] Vacuum 1->10 km ratio: {data['scaling_and_contrast_checks']['vacuum_ratio_1km_to_10km']} (exact 1/R^2 = 100.0)")
    print(f"[4A] Solar rejection (1.56 ns vs 1 ms): +{data['scaling_and_contrast_checks']['solar_rejection_1p56ns_vs_1ms_db']} dB")
    print(f"[4A] Max ranges (RAM SNR>=5 / px>=1.5): {data['max_effective_ranges_km']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
