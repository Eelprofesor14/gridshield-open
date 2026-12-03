"""
GridShield-Open: Open-Source Neighborhood Anti-Blackout LFP BESS,
IEEE Std C57.91 Transformer Thermal Protection, and Selective ESP32 Load Shedding.

Author: Santiago Zazo (2026)
License: MIT
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


@dataclass(frozen=True)
class GridShieldConfig:
    # Neighborhood & IRAM 2250 transformer parameters
    num_homes: int = 120
    xfmr_kva: float = 315.0
    power_factor: float = 0.90
    useful_kw_nominal: float = 280.0  # ~280 kW useful on 315 kVA @ PF 0.90 (exact 283.5 kW)

    # Brief BESS sizing parameters
    autonomy_hours: float = 4.0
    dod_lfp: float = 0.90
    eta_pcs: float = 0.90
    lce_kg_per_kwh: float = 0.80
    pack_usd_per_kwh: float = 88.0   # BNEF Dec 2026
    cell_usd_per_kwh: float = 58.0   # BNEF Dec 2026

    # IEEE Std C57.91 ONAN distribution transformer thermal constants
    delta_to_rated_c: float = 48.0
    delta_h_rated_c: float = 22.0
    loss_ratio_r: float = 5.5
    exp_n: float = 0.8
    exp_m: float = 0.8
    tau_to_min: float = 120.0
    solar_gain_exposed_c: float = 7.0
    solar_gain_shaded_c: float = 1.0


def compute_brief_sizing(cfg: GridShieldConfig) -> Dict[str, Dict[str, float]]:
    """Reproduce exact sizing formulas from Santiago's technical brief."""
    installed_usd_per_kwh = 210.0 + (430.0 / cfg.autonomy_hours)  # 317.5 USD/kWh @ 4h

    def calc(p_unit_kw: float) -> Dict[str, float]:
        pcs_kw = cfg.num_homes * p_unit_kw
        pcs_kva = pcs_kw / cfg.power_factor
        useful_kwh = pcs_kw * cfg.autonomy_hours
        nominal_kwh = useful_kwh / (cfg.dod_lfp * cfg.eta_pcs)
        lce_kg = nominal_kwh * cfg.lce_kg_per_kwh
        capex_usd = nominal_kwh * installed_usd_per_kwh
        packs_usd = nominal_kwh * cfg.pack_usd_per_kwh
        cells_usd = nominal_kwh * cfg.cell_usd_per_kwh
        bos_usd = capex_usd - packs_usd
        return {
            "p_unit_kw": p_unit_kw,
            "pcs_kw": round(pcs_kw, 1),
            "pcs_kva": round(pcs_kva, 1),
            "useful_kwh": round(useful_kwh, 1),
            "nominal_kwh": round(nominal_kwh, 1),
            "lce_kg": round(lce_kg, 1),
            "installed_usd_per_kwh": round(installed_usd_per_kwh, 2),
            "capex_usd": round(capex_usd, 0),
            "packs_usd": round(packs_usd, 0),
            "cells_usd": round(cells_usd, 0),
            "bos_usd": round(bos_usd, 0),
            "packs_share_pct": round(100.0 * packs_usd / capex_usd, 1),
        }

    full_hogar = calc(2.0)
    modo_esencial = calc(0.5)
    capex_reduction_pct = 100.0 * (1.0 - modo_esencial["capex_usd"] / full_hogar["capex_usd"])
    return {
        "full_hogar": full_hogar,
        "modo_esencial": modo_esencial,
        "capex_reduction_pct": round(capex_reduction_pct, 1),
    }


def simulate_c5791_thermal(
    load_kw: np.ndarray,
    t_amb_c: np.ndarray,
    solar_gain_c: np.ndarray,
    dt_min: float,
    cfg: GridShieldConfig,
) -> Dict[str, np.ndarray]:
    """
    Integrate IEEE Std C57.91 top-oil and winding hot-spot thermal equations
    plus Arrhenius insulation aging acceleration factor F_AA.
    """
    rated_kw = cfg.xfmr_kva * cfg.power_factor  # 283.5 kW
    k_load = load_kw / rated_kw

    theta_to = np.zeros_like(load_kw)
    # Initialize in pre-dawn steady state (approx t_amb[0] + 15 C)
    theta_to[0] = t_amb_c[0] + 14.0

    for i in range(1, len(load_kw)):
        k_val = k_load[i]
        t_eff = t_amb_c[i] + solar_gain_c[i]
        theta_to_ult = t_eff + cfg.delta_to_rated_c * (
            (1.0 + cfg.loss_ratio_r * (k_val ** 2)) / (1.0 + cfg.loss_ratio_r)
        ) ** cfg.exp_n
        d_theta = (theta_to_ult - theta_to[i - 1]) * (1.0 - np.exp(-dt_min / cfg.tau_to_min))
        theta_to[i] = theta_to[i - 1] + d_theta

    theta_h = theta_to + cfg.delta_h_rated_c * (k_load ** (2.0 * cfg.exp_m))
    # IEEE C57.91 insulation aging acceleration factor (reference 110 C = 383.15 K)
    f_aa = np.exp((15000.0 / 383.15) - (15000.0 / (theta_h + 273.15)))
    return {
        "k_load": k_load,
        "theta_to_c": theta_to,
        "theta_h_c": theta_h,
        "f_aa": f_aa,
    }


def run_24h_heatwave_and_islanding(cfg: GridShieldConfig) -> Tuple[Dict[str, object], Dict[str, np.ndarray]]:
    sizing = compute_brief_sizing(cfg)
    dt_min = 5.0
    n_steps = int(24 * 60 / dt_min)  # 288 steps
    t_h = np.arange(n_steps) * (dt_min / 60.0)

    # Argentine January heatwave ambient temperature profile (25.5 C dawn -> 40.5 C at 15:30)
    t_amb_c = 33.0 - 7.5 * np.cos(2.0 * np.pi * (t_h - 3.5) / 24.0)
    solar_norm = np.maximum(0.0, np.sin(np.pi * (t_h - 6.5) / 13.0))
    solar_norm = np.where((t_h >= 6.5) & (t_h <= 19.5), solar_norm, 0.0)

    # Unmitigated 120-home summer load profile (morning 125 kW, 15:30 peak 318 kW, evening 185 kW, night 105 kW)
    p_base = (
        118.0
        + 178.0 * np.exp(-0.5 * ((t_h - 15.6) / 2.05) ** 2)
        + 62.0 * np.exp(-0.5 * ((t_h - 21.0) / 1.6) ** 2)
        - 20.0 * np.exp(-0.5 * ((t_h - 4.5) / 2.2) ** 2)
    )
    # Normalize exact peak to 318.0 kW (113.6% of 280 kW useful transformer capacity)
    p_base = p_base * (318.0 / np.max(p_base))

    # Phase 1: Selective open-hardware ESP32-C3/MQTT load shedding (32 kW peak deferral + AC cycling)
    shed_window = np.exp(-0.5 * ((t_h - 15.6) / 2.05) ** 2)
    p_shed_kw = 32.0 * (shed_window / np.max(shed_window))
    p_phase1 = p_base - p_shed_kw  # peaks at 286.0 kW (~102.1% of 280 kW)

    # Phase 3: GridShield-Open (Phase 1 + 60 kW / 296.3 kWh Modo Esencial BESS peak shaving)
    # Cap transformer active load at 240.0 kW (85.7% of 280 kW) while reserving >=55% SoC for islanding
    xfmr_cap_kw = 240.0
    p_bess_shave = np.clip(p_phase1 - xfmr_cap_kw, 0.0, sizing["modo_esencial"]["pcs_kw"])
    p_gridshield = p_phase1 - p_bess_shave

    # Thermal simulation across all 3 scenarios
    th_base = simulate_c5791_thermal(p_base, t_amb_c, cfg.solar_gain_exposed_c * solar_norm, dt_min, cfg)
    th_phase1 = simulate_c5791_thermal(p_phase1, t_amb_c, cfg.solar_gain_shaded_c * solar_norm, dt_min, cfg)
    th_gridshield = simulate_c5791_thermal(p_gridshield, t_amb_c, cfg.solar_gain_shaded_c * solar_norm, dt_min, cfg)

    # Peak-shaving BESS SoC energy used
    bess_dc_kwh_shave = float(np.sum(p_bess_shave / cfg.eta_pcs) * (dt_min / 60.0))
    nom_kwh = sizing["modo_esencial"]["nominal_kwh"]
    shave_soc_used_pct = 100.0 * bess_dc_kwh_shave / nom_kwh
    remaining_backup_hours_after_shave = (
        (nom_kwh * (0.90 - bess_dc_kwh_shave / nom_kwh)) * cfg.eta_pcs / sizing["modo_esencial"]["pcs_kw"]
    )

    # Dedicated 4.0-hour Islanding Blackout Test (Modo Esencial 60 kW @ Eta=0.90, SoC 95% -> 5%)
    t_island_h = np.linspace(0.0, 4.0, 49)
    dc_draw_kw = sizing["modo_esencial"]["pcs_kw"] / cfg.eta_pcs  # 66.67 kW DC
    soc_island_full_pct = 95.0 - 100.0 * (dc_draw_kw * t_island_h) / nom_kwh
    # Also trace post-peak-shave emergency backup starting from (95 - shave_soc_used_pct)%
    soc_start_post_shave = 95.0 - shave_soc_used_pct
    soc_island_post_shave_pct = np.maximum(
        5.0, soc_start_post_shave - 100.0 * (dc_draw_kw * t_island_h) / nom_kwh
    )

    # Main-Tie-Main (IEEE C37.2 #83) heatwave transfer analysis onto neighbor at 95% load
    neighbor_pre_kw = 0.95 * cfg.useful_kw_nominal  # 266.0 kW
    neighbor_combined_kw = neighbor_pre_kw + float(np.max(p_base))
    neighbor_overload_pct = 100.0 * neighbor_combined_kw / cfg.useful_kw_nominal

    # 24h equivalent aging factors
    f_eq_base = float(np.mean(th_base["f_aa"]))
    f_eq_phase1 = float(np.mean(th_phase1["f_aa"]))
    f_eq_gs = float(np.mean(th_gridshield["f_aa"]))
    aging_reduction_pct = 100.0 * (1.0 - f_eq_gs / f_eq_base)

    # Phased CAPEX estimates (Phase 1 -> Phase 2 -> Phase 3 vs Full Hogar)
    phase1_zone_usd = 2800.0   # 100 ESP32-C3/MQTT relays (~$18) + transformer radiative chimney shield (~$1,000)
    phase2_caps_usd = 14200.0  # 40 kWh second-life LFP CAPS/school/pump pilot + Libre Solar / foxBMS 2 + inverter

    metrics = {
        "sizing": sizing,
        "heatwave_24h": {
            "ambient_peak_c": round(float(np.max(t_amb_c)), 1),
            "baseline_peak_kw": round(float(np.max(p_base)), 1),
            "baseline_peak_pct_useful": round(100.0 * float(np.max(p_base)) / cfg.useful_kw_nominal, 1),
            "phase1_peak_kw": round(float(np.max(p_phase1)), 1),
            "phase1_peak_pct_useful": round(100.0 * float(np.max(p_phase1)) / cfg.useful_kw_nominal, 1),
            "gridshield_peak_kw": round(float(np.max(p_gridshield)), 1),
            "gridshield_peak_pct_useful": round(100.0 * float(np.max(p_gridshield)) / cfg.useful_kw_nominal, 1),
            "baseline_peak_top_oil_c": round(float(np.max(th_base["theta_to_c"])), 1),
            "baseline_peak_hotspot_c": round(float(np.max(th_base["theta_h_c"])), 1),
            "phase1_peak_hotspot_c": round(float(np.max(th_phase1["theta_h_c"])), 1),
            "gridshield_peak_top_oil_c": round(float(np.max(th_gridshield["theta_to_c"])), 1),
            "gridshield_peak_hotspot_c": round(float(np.max(th_gridshield["theta_h_c"])), 1),
            "hotspot_reduction_c": round(
                float(np.max(th_base["theta_h_c"]) - np.max(th_gridshield["theta_h_c"])), 1
            ),
            "baseline_f_aa_eq": round(f_eq_base, 3),
            "phase1_f_aa_eq": round(f_eq_phase1, 3),
            "gridshield_f_aa_eq": round(f_eq_gs, 3),
            "aging_reduction_pct": round(aging_reduction_pct, 1),
            "bess_shave_peak_kw": round(float(np.max(p_bess_shave)), 1),
            "bess_shave_dc_kwh": round(bess_dc_kwh_shave, 1),
            "shave_soc_used_pct": round(shave_soc_used_pct, 1),
        },
        "islanding": {
            "full_reserve_autonomy_h": 4.0,
            "post_peak_shave_autonomy_h": round(remaining_backup_hours_after_shave, 2),
            "dc_draw_kw": round(dc_draw_kw, 2),
        },
        "main_tie_main_failure": {
            "neighbor_pre_kw": round(neighbor_pre_kw, 1),
            "combined_kw": round(neighbor_combined_kw, 1),
            "neighbor_overload_pct": round(neighbor_overload_pct, 1),
        },
        "phased_capex_usd": {
            "phase1_passive_shedding": phase1_zone_usd,
            "phase2_caps_second_life_40kwh": phase2_caps_usd,
            "phase3_modo_esencial_296kwh": sizing["modo_esencial"]["capex_usd"],
            "full_hogar_1185kwh": sizing["full_hogar"]["capex_usd"],
        },
    }

    series = {
        "t_h": t_h,
        "t_amb_c": t_amb_c,
        "p_base": p_base,
        "p_phase1": p_phase1,
        "p_gridshield": p_gridshield,
        "p_bess_shave": p_bess_shave,
        "th_base_to": th_base["theta_to_c"],
        "th_base_h": th_base["theta_h_c"],
        "th_phase1_h": th_phase1["theta_h_c"],
        "th_gs_to": th_gridshield["theta_to_c"],
        "th_gs_h": th_gridshield["theta_h_c"],
        "t_island_h": t_island_h,
        "soc_island_full_pct": soc_island_full_pct,
        "soc_island_post_shave_pct": soc_island_post_shave_pct,
    }
    return metrics, series


def plot_figures(
    metrics: Dict[str, object],
    series: Dict[str, np.ndarray],
    out_dir: Path,
    lang: str,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9.2,
            "axes.edgecolor": "#334155",
            "axes.linewidth": 0.8,
        }
    )
    es = lang == "es"
    t_h = series["t_h"]
    hw = metrics["heatwave_24h"]  # type: ignore[index]

    # --- Fig 1: 24h Heatwave Load & Peak Shaving ---
    fig, ax = plt.subplots(figsize=(6.3, 4.0), dpi=300)
    ax.plot(t_h, series["p_base"], color="#dc2626", lw=1.9, label=("Carga Base (pico 318 kW / 113,6%)" if es else "Baseline Load (318 kW / 113.6%)"))
    ax.plot(t_h, series["p_phase1"], color="#d97706", lw=1.7, ls="--", label=("Fase 1: Deslastre ESP32 (286 kW)" if es else "Phase 1: ESP32 Shedding (286 kW)"))
    ax.plot(t_h, series["p_gridshield"], color="#0f766e", lw=2.1, label=(f"GridShield-Open (<={hw['gridshield_peak_kw']} kW / {hw['gridshield_peak_pct_useful']}%)" if es else f"GridShield-Open (<={hw['gridshield_peak_kw']} kW / {hw['gridshield_peak_pct_useful']}%)"))
    ax.axhline(280.0, color="#475569", ls=":", lw=1.4, label=("Límite útil Trafo 315 kVA (280 kW)" if es else "315 kVA Useful Limit (280 kW)"))
    ax.fill_between(t_h, series["p_gridshield"], series["p_phase1"], color="#14b8a6", alpha=0.22, label=(f"Recorte BESS (hasta {hw['bess_shave_peak_kw']} kW)" if es else f"BESS Peak Shaving (up to {hw['bess_shave_peak_kw']} kW)"))
    ax.set_xlim(0, 24)
    ax.set_xticks([0, 4, 8, 12, 16, 20, 24])
    ax.set_xlabel("Hora del día (h)" if es else "Hour of Day (h)")
    ax.set_ylabel("Potencia Activa (kW)" if es else "Active Power (kW)")
    ax.set_title("Despacho en Ola de Calor (40,5 °C, 120 Viviendas)" if es else "24h Summer Heatwave Dispatch (40.5 C, 120 Homes)", fontsize=10.2, fontweight="bold", color="#0f172a")
    ax.grid(True, ls=":", alpha=0.45)
    ax.legend(loc="upper left", fontsize=7.3, framealpha=0.95)
    fig.tight_layout()
    fig.savefig(out_dir / "fig1_heatwave_dispatch.png", dpi=300)
    plt.close(fig)

    # --- Fig 2: IEEE C57.91 Transformer Hot-Spot Temperature ---
    fig, ax = plt.subplots(figsize=(6.3, 4.0), dpi=300)
    ax.plot(t_h, series["th_base_h"], color="#dc2626", lw=2.0, label=(f"Base Punto Caliente (pico {hw['baseline_peak_hotspot_c']} °C)" if es else f"Baseline Hot-Spot (peak {hw['baseline_peak_hotspot_c']} C)"))
    ax.plot(t_h, series["th_phase1_h"], color="#d97706", lw=1.7, ls="--", label=(f"Fase 1 Parasol+ESP32 ({hw['phase1_peak_hotspot_c']} °C)" if es else f"Phase 1 Shield+ESP32 ({hw['phase1_peak_hotspot_c']} C)"))
    ax.plot(t_h, series["th_gs_h"], color="#0f766e", lw=2.1, label=(f"GridShield-Open ({hw['gridshield_peak_hotspot_c']} °C, -{hw['aging_reduction_pct']}% desgaste)" if es else f"GridShield-Open ({hw['gridshield_peak_hotspot_c']} C, -{hw['aging_reduction_pct']}% aging)"))
    ax.axhline(110.0, color="#64748b", ls=":", lw=1.3, label=("Referencia IEEE C57.91 (110 °C)" if es else "IEEE C57.91 Rated Hot-Spot (110 C)"))
    ax.set_xlim(0, 24)
    ax.set_xticks([0, 4, 8, 12, 16, 20, 24])
    ax.set_xlabel("Hora del día (h)" if es else "Hour of Day (h)")
    ax.set_ylabel("Temperatura Punto Caliente (°C)" if es else "Winding Hot-Spot Temp (C)")
    ax.set_title("Protección Térmica del Transformador (IEEE Std C57.91)" if es else "Transformer Thermal Relief (IEEE Std C57.91)", fontsize=10.2, fontweight="bold", color="#0f172a")
    ax.grid(True, ls=":", alpha=0.45)
    ax.legend(loc="upper left", fontsize=7.3, framealpha=0.95)
    fig.tight_layout()
    fig.savefig(out_dir / "fig2_transformer_thermal.png", dpi=300)
    plt.close(fig)

    # --- Fig 3: 4-Hour Islanding Autonomy (Modo Esencial) ---
    fig, ax = plt.subplots(figsize=(6.0, 3.8), dpi=300)
    ti = series["t_island_h"]
    ax.plot(ti, series["soc_island_full_pct"], color="#1d4ed8", lw=2.2, label=("Reserva dedicada 95%->5% (4,00 h @ 60 kW)" if es else "Dedicated Reserve 95%->5% (4.00 h @ 60 kW)"))
    ax.plot(ti, series["soc_island_post_shave_pct"], color="#0f766e", lw=1.9, ls="--", label=(f"Post-recorte vespertino ({metrics['islanding']['post_peak_shave_autonomy_h']} h @ 60 kW)" if es else f"Post Peak-Shave ({metrics['islanding']['post_peak_shave_autonomy_h']} h @ 60 kW)"))
    ax.axhline(5.0, color="#dc2626", ls=":", lw=1.3, label=("Límite mínimo LFP (5% SoC / 90% DoD)" if es else "LFP Min Reserve (5% SoC / 90% DoD)"))
    ax.set_xlim(0, 4.0)
    ax.set_ylim(0, 102)
    ax.set_xlabel("Duración del Corte en Media Tensión (h)" if es else "Upstream Grid Outage Duration (h)")
    ax.set_ylabel("Estado de Carga BESS (% SoC)" if es else "BESS State of Charge (% SoC)")
    ax.set_title("Autonomía en Isla 'Modo Esencial' (296,3 kWh LFP, 120 Casas)" if es else "Islanded 'Essential Mode' Autonomy (296.3 kWh LFP, 120 Homes)", fontsize=9.8, fontweight="bold", color="#0f172a")
    ax.grid(True, ls=":", alpha=0.45)
    ax.legend(loc="upper right", fontsize=7.4, framealpha=0.95)
    fig.tight_layout()
    fig.savefig(out_dir / "fig3_bess_islanding_soc.png", dpi=300)
    plt.close(fig)

    # --- Fig 4: Phased CAPEX Ladder vs Full Hogar ---
    fig, ax = plt.subplots(figsize=(6.0, 3.8), dpi=300)
    ph = metrics["phased_capex_usd"]  # type: ignore[index]
    if es:
        labels = ["Fase 1\nParasol +\nESP32", "Fase 2\nCAPS 2ª Vida\n(40 kWh)", "Fase 3\nModo Esencial\n(296 kWh)", "Full Hogar\ncon AA\n(1.185 kWh)"]
        title = "Escalera de Inversión Abierta (CAPEX Llave en Mano)"
        ylabel = "Inversión Estimada (USD)"
    else:
        labels = ["Phase 1\nShield +\nESP32", "Phase 2\n2nd-Life CAPS\n(40 kWh)", "Phase 3\nEssential Mode\n(296 kWh)", "Full Home\nwith AC\n(1,185 kWh)"]
        title = "Phased Open-Hardware CAPEX Ladder (Turnkey USD)"
        ylabel = "Estimated CAPEX (USD)"

    vals = [ph["phase1_passive_shedding"], ph["phase2_caps_second_life_40kwh"], ph["phase3_modo_esencial_296kwh"], ph["full_hogar_1185kwh"]]
    colors = ["#16a34a", "#0284c7", "#0f766e", "#64748b"]
    bars = ax.bar(labels, vals, color=colors, width=0.52, edgecolor="#0f172a", lw=0.8)
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=10.0, fontweight="bold", color="#0f172a")
    ax.set_ylim(0, max(vals) * 1.18)
    ax.grid(True, axis="y", ls=":", alpha=0.45)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2.0, v + 8000, f"USD {v:,.0f}", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color="#0f172a")
    fig.tight_layout()
    fig.savefig(out_dir / "fig4_capex_roadmap.png", dpi=300)
    plt.close(fig)


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    cfg = GridShieldConfig()
    metrics, series = run_24h_heatwave_and_islanding(cfg)
    plot_figures(metrics, series, base_dir / "figures_es", "es")
    plot_figures(metrics, series, base_dir / "figures_en", "en")
    (base_dir / "gridshield_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print("GridShield-Open simulation complete.")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
