"""
Script Orquestador de Generación del Dataset Multifísico v2.1 (Auditado Control + E&I)
Mejoras v2.1:
  - Remuestreo limpio por mediana (sin estados fantasma en bordes ON/OFF)
  - Ventanas CRONOLÓGICAMENTE DISJUNTAS y CONTIGUAS sobre MB9 (cero wrap circular, cero fuga entre splits):
      * Train: Días 0-36   | Val: Días 36-48   | Test OOD: Días 48-60
  - Contrato completo PINN en .npz: x_dyn_m (AC), x_m (DC+AC), x_meas_m (con ruido sonda),
    vx/vy/ax/ay, fx_total_n/fy_total_n y vector `meta` (omega, kx, ky, cx, cy, unb_ecc, mis_f, ...)
  - Cuantización real de RTDs (1 °F = 0.556 °C) y ruido independiente por canal X/Y
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from simulator import OCENSAPumpSimulator

MB9_DATA_PATH = r"C:\Users\ASUS\Documents\DS-AI\miraflores_MB9_2026-10-15_2026-12-14.csv"


def load_mb9_clean_profile(path: str) -> pd.DataFrame:
    """Carga perfiles de frontera (10-min) de MB9 usando mediana para evitar bordes fantasma."""
    df = pd.read_csv(path, parse_dates=["time"]).set_index("time")
    on_bin = (df["encendido_mb9"].fillna(0).resample("10min").mean() >= 0.5).astype(int)
    res = df.resample("10min").median()
    return pd.DataFrame({
        "on": on_bin.to_numpy(),
        "speed_rpm": res["MRHS01_BPC9_CAT_AI_SI_420916_PNT"].ffill().bfill().to_numpy(),
        "flow_gpm": (res["MRHS01_BPC9_CAT_AI_FI_420901_PNT"] * 0.70).ffill().bfill().to_numpy(),
        "suction_psi": res["MRHS01_BPC9_CAT_AI_PI_420903_PNT"].ffill().bfill().to_numpy(),
        "t_oil_in_c": ((res["MRHS01_BPC9_CAT_AI_TI_420952_PNT"] - 32.0) * 5.0 / 9.0).ffill().bfill().to_numpy(),
    })


def slice_disjoint_perturbed_profile(base_df: pd.DataFrame, day_start: float, day_end: float,
                                     dt_min: float, seed: int) -> pd.DataFrame:
    """
    Extrae un bloque CONTIGUO [day_start, day_end) sin wrap circular y aplica perturbaciones
    estocásticas suaves para preservar la física real de arranques/paradas sin replicar datos crudos.
    """
    rng = np.random.RandomState(seed)
    steps_per_day = int(round(1440.0 / dt_min))
    i0 = int(round(day_start * steps_per_day))
    i1 = min(len(base_df), int(round(day_end * steps_per_day)))
    prof = base_df.iloc[i0:i1].reset_index(drop=True).copy()
    n_steps = len(prof)

    rpm_scale = rng.uniform(0.985, 1.015)
    flow_scale = rng.uniform(0.95, 1.05)
    ps_shift = rng.uniform(-15.0, 15.0)
    toil_shift = rng.uniform(-1.5, 1.5)

    on_mask = prof["on"] == 1
    prof.loc[on_mask, "speed_rpm"] = np.clip(
        prof.loc[on_mask, "speed_rpm"] * rpm_scale + rng.normal(0.0, 4.0, on_mask.sum()),
        3100.0, 3980.0,
    )
    prof.loc[on_mask, "flow_gpm"] = np.clip(
        prof.loc[on_mask, "flow_gpm"] * flow_scale + rng.normal(0.0, 15.0, on_mask.sum()),
        1300.0, 4100.0,
    )
    prof["suction_psi"] = np.clip(prof["suction_psi"] + ps_shift + rng.normal(0.0, 3.0, n_steps), 80.0, 650.0)
    prof["t_oil_in_c"] = np.clip(prof["t_oil_in_c"] + toil_shift + rng.normal(0.0, 0.2, n_steps), 28.0, 50.0)
    return prof


def run_dataset_generation():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base_dir, "data")
    train_dir = os.path.join(data_dir, "train")
    val_dir = os.path.join(data_dir, "val")
    test_dir = os.path.join(data_dir, "test_ood")
    micro_dir = os.path.join(data_dir, "micro_waveforms")

    for d in [train_dir, val_dir, test_dir, micro_dir]:
        os.makedirs(d, exist_ok=True)
        for fn in os.listdir(d):
            if fn.endswith((".csv", ".npz")):
                os.remove(os.path.join(d, fn))

    mb9_base = load_mb9_clean_profile(MB9_DATA_PATH) if os.path.exists(MB9_DATA_PATH) else None
    print("=" * 74)
    print("GENERACIÓN DATASET INDUSTRIAL MULTIFÍSICO v2.1 (AUDITADO CONTROL + E&I)")
    print(f"Perfiles reales MB9 disponibles: {mb9_base is not None} (división cronológica disjunta)")
    print("=" * 74)

    # (name, scenario, days, seed, target_dir, mb9_window_tuple_or_None)
    scenarios = [
        # --- TRAIN SET (Días MB9 0-36 + paramétricas) ---
        ("train_run01_healthy_real_profile", "healthy", 30.0, 101, train_dir, (0.0, 30.0)),
        ("train_run02_healthy_continuous", "healthy", 30.0, 102, train_dir, None),
        ("train_run03_unbalance_progression", "unbalance_progression", 36.0, 103, train_dir, (0.0, 36.0)),
        ("train_run04_misalignment_progression", "misalignment_progression", 36.0, 104, train_dir, (0.0, 36.0)),
        ("train_run05_lube_pressure_drop", "lube_pressure_drop", 36.0, 105, train_dir, None),
        # --- VALIDATION SET (Días MB9 36-48 exclusivamente) ---
        ("val_run00_healthy", "healthy", 12.0, 200, val_dir, (36.0, 48.0)),
        ("val_run01_lube_pressure_drop", "lube_pressure_drop", 12.0, 201, val_dir, (36.0, 48.0)),
        ("val_run02_unbalance_progression", "unbalance_progression", 12.0, 202, val_dir, (36.0, 48.0)),
        # --- TEST / OOD SET (Días MB9 48-60 exclusivamente + paramétrica OOD) ---
        ("test_run00_healthy", "healthy", 12.0, 300, test_dir, (48.0, 60.0)),
        ("test_run01_cavitation_cycle", "cavitation_cycle", 12.0, 301, test_dir, (48.0, 60.0)),
        ("test_run02_compound_unb_lube", "compound_unb_lube", 12.0, 302, test_dir, (48.0, 60.0)),
        ("test_run03_ood_extreme_stress", "ood_extreme_stress", 20.0, 303, test_dir, None),
    ]

    all_summary = []
    saved_samples = {}

    for name, scenario_type, days_sim, seed, target_dir, mb9_win in scenarios:
        use_real = (mb9_win is not None) and (mb9_base is not None)
        print(f"\nGenerando: {name} ({scenario_type}, {days_sim}d, mb9_window={mb9_win})...")
        sim = OCENSAPumpSimulator(random_seed=seed)
        prof = slice_disjoint_perturbed_profile(mb9_base, mb9_win[0], mb9_win[1], 10.0, seed + 1000) if use_real else None

        df_macro, bursts = sim.run_simulation(
            days=days_sim,
            dt_macro_min=10.0,
            scenario=scenario_type,
            save_bursts=True,
            burst_every_steps=6,
            operating_profile=prof,
            add_sensor_noise=True,
            quantize_rtd=True,
        )

        csv_path = os.path.join(target_dir, f"{name}.csv")
        df_macro.to_csv(csv_path, index=False)

        npz_path = os.path.join(micro_dir, f"bursts_{name}.npz")
        burst_arrays = {
            "meta_columns": np.array([
                "omega_rad_s", "kx", "ky", "cx", "cy", "unb_ecc_m",
                "mis_force_n", "engine_2x_n", "bpf_force_n", "f_radial_n", "cav_sev",
            ])
        }
        for step_idx, burst in bursts.items():
            burst_arrays[f"step_{step_idx}_time"] = burst["time_s"]
            burst_arrays[f"step_{step_idx}_x_dyn_m"] = burst["x_dyn_m"]
            burst_arrays[f"step_{step_idx}_y_dyn_m"] = burst["y_dyn_m"]
            burst_arrays[f"step_{step_idx}_x_m"] = burst["x_m"]
            burst_arrays[f"step_{step_idx}_y_m"] = burst["y_m"]
            burst_arrays[f"step_{step_idx}_x_meas_m"] = burst["x_meas_m"]
            burst_arrays[f"step_{step_idx}_y_meas_m"] = burst["y_meas_m"]
            burst_arrays[f"step_{step_idx}_vx"] = burst["vx_m_s"]
            burst_arrays[f"step_{step_idx}_vy"] = burst["vy_m_s"]
            burst_arrays[f"step_{step_idx}_ax"] = burst["ax_m_s2"]
            burst_arrays[f"step_{step_idx}_ay"] = burst["ay_m_s2"]
            burst_arrays[f"step_{step_idx}_fx_n"] = burst["fx_total_n"]
            burst_arrays[f"step_{step_idx}_fy_n"] = burst["fy_total_n"]
            burst_arrays[f"step_{step_idx}_meta"] = burst["meta"]

        np.savez_compressed(npz_path, **burst_arrays)
        print(f"  -> Macro: {len(df_macro)} filas | Micro PINN: {len(bursts)} ráfagas | Final RUL: {df_macro['rul_percent'].iloc[-1]:.2f}%")

        if name in ("train_run03_unbalance_progression", "train_run04_misalignment_progression"):
            saved_samples[name] = (df_macro, bursts)

        all_summary.append({
            "run_name": name,
            "split": os.path.basename(target_dir),
            "scenario": scenario_type,
            "profile_type": f"mb9_d{int(mb9_win[0])}_{int(mb9_win[1])}" if use_real else "parametric_coupled",
            "days": round(float(df_macro["time_days"].iloc[-1]), 1),
            "rows_macro": len(df_macro),
            "pct_on": round(float(df_macro["pump_on"].mean() * 100.0), 1),
            "micro_bursts_count": len(bursts),
            "final_rul_pct": round(float(df_macro["rul_percent"].iloc[-1]), 2),
        })

    df_summary = pd.DataFrame(all_summary)
    summary_path = os.path.join(data_dir, "dataset_summary.csv")
    df_summary.to_csv(summary_path, index=False)
    print("\n" + "=" * 74)
    print("RESUMEN DATASET v2.1 (DISJUNTO CRONOLÓGICAMENTE + CONTRATO PINN COMPLETO):")
    print(df_summary.to_string(index=False))
    print(f"TOTAL: {df_summary['rows_macro'].sum()} filas macro | {df_summary['micro_bursts_count'].sum()} ráfagas PINN")
    print("=" * 74)

    # --------------------------------------------------------------------------
    # GRÁFICAS DE COHERENCIA FÍSICA v2.1
    # --------------------------------------------------------------------------
    df_unb, bursts_unb = saved_samples["train_run03_unbalance_progression"]
    fig, axs = plt.subplots(4, 1, figsize=(14, 12), sharex=True)
    t = df_unb["time_days"]

    ax1 = axs[0]
    ax1.plot(t, df_unb["flow_gpm"], color="tab:blue", lw=0.9, label="Caudal Q (GPM)")
    ax1.axhline(1425.0, color="red", linestyle="--", alpha=0.7, label="MCSF (1425 GPM)")
    ax1.set_ylabel("Caudal (GPM)", color="tab:blue")
    ax1_t = ax1.twinx()
    ax1_t.plot(t, df_unb["discharge_pressure_psi"], color="tab:cyan", alpha=0.7, lw=0.9, label="P_descarga (psi)")
    ax1_t.set_ylabel("Presión Descarga (psi)", color="tab:cyan")
    ax1.set_title("Bomba Sulzer Bingham MSD (v2.1 Auditado): Telemetría Hidráulica con Ciclos Reales")
    ax1.grid(True, alpha=0.3)

    ax2 = axs[1]
    ax2.plot(t, df_unb["torque_nm"], color="tab:brown", lw=0.9, label="Torque al Eje (N·m)")
    ax2.set_ylabel("Torque (N·m)", color="tab:brown")
    ax2_t = ax2.twinx()
    ax2_t.plot(t, df_unb["shaft_power_hp"], color="tab:orange", alpha=0.8, lw=0.9, label="Potencia al Eje (HP)")
    ax2_t.set_ylabel("Potencia (HP)", color="tab:orange")
    ax2.set_title("Tren de Potencia Acoplado (Motor CAT 16 cil. + Caja Multiplicadora 4:1)")
    ax2.grid(True, alpha=0.3)

    ax3 = axs[2]
    ax3.plot(t, df_unb["temp_bearing_free_c"], color="darkgreen", lw=1.0, label="Temp Cojinete Libre NDE (°C)")
    ax3.plot(t, df_unb["temp_bearing_couple_c"], color="darkred", lw=1.0, label="Temp Cojinete Acople DE (°C)")
    ax3.set_ylabel("Temperatura (°C)")
    ax3_t = ax3.twinx()
    ax3_t.plot(t, df_unb["vib_pk_x_microns"], color="indigo", alpha=0.65, lw=0.8, label="Vib pk-pk X (μm)")
    ax3_t.plot(t, df_unb["vib_pk_y_microns"], color="mediumorchid", alpha=0.65, lw=0.8, label="Vib pk-pk Y (μm)")
    ax3_t.set_ylabel("Vibración pk-pk (μm)", color="indigo")
    ax3.set_title("Acoplamiento Termo-Mecánico Anisotrópico (LPTN DE/NDE + Jeffcott 2D)")
    ax3.grid(True, alpha=0.3)
    ax3.legend(loc="upper left")
    ax3_t.legend(loc="upper right")

    ax4 = axs[3]
    ax4.plot(t, df_unb["rul_percent"], color="navy", lw=2, label="RUL (%) — Archard Puramente Físico")
    ax4.set_ylabel("RUL (%)", color="navy")
    ax4.set_xlabel("Tiempo de Operación (Días)")
    ax4.set_title("Prognosis y Desgaste Dinámico (Sin Atajo Exógeno anom_stress)")
    ax4.grid(True, alpha=0.3)
    ax4.legend(loc="lower left")

    plt.tight_layout()
    plt.savefig(os.path.join(base_dir, "validacion_coherencia_sulzer.png"), dpi=150)
    plt.close()

    # Órbitas 2D
    fig2, axes = plt.subplots(1, 3, figsize=(15, 5))
    first_step = min(bursts_unb.keys())
    last_step_unb = max(bursts_unb.keys())
    _, bursts_mis = saved_samples["train_run04_misalignment_progression"]
    last_step_mis = max(bursts_mis.keys())

    b_healthy = bursts_unb[first_step]
    axes[0].plot(b_healthy["x_microns"][-500:], b_healthy["y_microns"][-500:], color="teal")
    axes[0].set_title(f"Órbita 2D: Estado Sano Anisotrópico\n(X={b_healthy['pk_x_microns']:.1f}, Y={b_healthy['pk_y_microns']:.1f} μm)")
    axes[0].set_xlabel("Desplazamiento X (μm)")
    axes[0].set_ylabel("Desplazamiento Y (μm)")
    axes[0].grid(True, alpha=0.4)
    axes[0].set_aspect("equal", "box")

    b_unb = bursts_unb[last_step_unb]
    axes[1].plot(b_unb["x_microns"][-500:], b_unb["y_microns"][-500:], color="crimson")
    axes[1].set_title(f"Órbita 2D: Desbalance 1X\n(X={b_unb['pk_x_microns']:.1f}, Y={b_unb['pk_y_microns']:.1f} μm)")
    axes[1].set_xlabel("Desplazamiento X (μm)")
    axes[1].set_ylabel("Desplazamiento Y (μm)")
    axes[1].grid(True, alpha=0.4)
    axes[1].set_aspect("equal", "box")

    b_mis = bursts_mis[last_step_mis]
    axes[2].plot(b_mis["x_microns"][-500:], b_mis["y_microns"][-500:], color="darkorchid")
    axes[2].set_title("Órbita 2D: Desalineación 2X + CAT + BPF\n(Lóbulo elíptico en 8)")
    axes[2].set_xlabel("Desplazamiento X (μm)")
    axes[2].set_ylabel("Desplazamiento Y (μm)")
    axes[2].grid(True, alpha=0.4)
    axes[2].set_aspect("equal", "box")

    plt.tight_layout()
    plt.savefig(os.path.join(base_dir, "orbitas_2d_micro.png"), dpi=150)
    plt.close()
    print("\nGráficas actualizadas y generación v2.1 completada con éxito!")


if __name__ == "__main__":
    run_dataset_generation()
