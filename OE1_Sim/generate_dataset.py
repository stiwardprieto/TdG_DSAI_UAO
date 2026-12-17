"""
Script Orquestador de Generación del Dataset Multifísico v2 (Calibrado MB9)
Genera 10 trayectorias independientes (Train / Val / Test OOD) combinando:
  - Perfiles operativos derivados/perturbados de Miraflores MB9 (con ciclos reales de arranque/parada)
  - Perfiles paramétricos continuos
  - Fallas físicas inyectadas: desbalance 1X, desalineación 2X, caída de presión de lubricación,
    cavitación, falla compuesta (desbalance + lubricación) y estrés OOD extremo.
Guarda telemetría macro (CSV) y ráfagas micro a 2.560 Hz (NPZ) para PINN + LTC-AE + LNN.
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from simulator import OCENSAPumpSimulator

MB9_DATA_PATH = r"C:\Users\ASUS\Documents\DS-AI\miraflores_MB9_2026-10-15_2026-12-14.csv"


def load_mb9_base_profile(path: str) -> pd.DataFrame:
    """Carga perfiles de frontera (10-min) de MB9 para generar perfiles perturbados/anonimizados."""
    df = pd.read_csv(path, parse_dates=["time"])
    df = df.set_index("time").resample("10min").mean().reset_index()
    return pd.DataFrame({
        "on": (df["encendido_mb9"].fillna(0) >= 0.5).astype(int),
        "speed_rpm": df["MRHS01_BPC9_CAT_AI_SI_420916_PNT"].ffill().bfill(),
        "flow_gpm": (df["MRHS01_BPC9_CAT_AI_FI_420901_PNT"] * 0.70).ffill().bfill(),
        "suction_psi": df["MRHS01_BPC9_CAT_AI_PI_420903_PNT"].ffill().bfill(),
        "t_oil_in_c": ((df["MRHS01_BPC9_CAT_AI_TI_420952_PNT"] - 32.0) * 5.0 / 9.0).ffill().bfill(),
    })


def make_perturbed_profile(base_df: pd.DataFrame, days: float, dt_min: float, seed: int) -> pd.DataFrame:
    """
    Extrae una ventana circular de `days` días desde el perfil real y aplica perturbaciones
    estocásticas suaves (desplazamiento de fase + escala + ruido) para preservar la física
    real de arranques/paradas y cambios de carga sin replicar registros crudos de planta.
    """
    rng = np.random.RandomState(seed)
    n_steps = int(days * 24.0 * (60.0 / dt_min))
    n_base = len(base_df)
    start = rng.randint(0, n_base)
    idx = (np.arange(n_steps) + start) % n_base
    prof = base_df.iloc[idx].reset_index(drop=True).copy()

    # Escala suave por corrida (+/- 2% velocidad, +/- 5% caudal, +/- 1.5 C aceite)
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
        # Limpiar archivos antiguos v1 para evitar mezcla de esquemas
        for fn in os.listdir(d):
            if fn.endswith((".csv", ".npz")):
                os.remove(os.path.join(d, fn))

    mb9_base = load_mb9_base_profile(MB9_DATA_PATH) if os.path.exists(MB9_DATA_PATH) else None
    print("=" * 72)
    print("GENERACIÓN DATASET INDUSTRIAL MULTIFÍSICO v2 (CALIBRADO MB9 — OE-1)")
    print(f"Perfiles reales MB9 disponibles: {mb9_base is not None}")
    print("=" * 72)

    # (name, scenario, days, seed, target_dir, use_real_profile)
    scenarios = [
        # --- TRAIN SET (5 corridas, 180 días) ---
        ("train_run01_healthy_real_profile", "healthy", 30.0, 101, train_dir, True),
        ("train_run02_healthy_continuous", "healthy", 30.0, 102, train_dir, False),
        ("train_run03_unbalance_progression", "unbalance_progression", 40.0, 103, train_dir, True),
        ("train_run04_misalignment_progression", "misalignment_progression", 40.0, 104, train_dir, True),
        ("train_run05_lube_pressure_drop", "lube_pressure_drop", 40.0, 105, train_dir, False),
        # --- VALIDATION SET (2 corridas, 70 días) ---
        ("val_run01_lube_pressure_drop", "lube_pressure_drop", 35.0, 201, val_dir, True),
        ("val_run02_unbalance_progression", "unbalance_progression", 35.0, 202, val_dir, True),
        # --- TEST / OOD SET (3 corridas, 90 días) ---
        ("test_run01_cavitation_cycle", "cavitation_cycle", 30.0, 301, test_dir, True),
        ("test_run02_compound_unb_lube", "compound_unb_lube", 30.0, 302, test_dir, True),
        ("test_run03_ood_extreme_stress", "ood_extreme_stress", 30.0, 303, test_dir, False),
    ]

    all_summary = []
    saved_samples = {}

    for name, scenario_type, days_sim, seed, target_dir, use_real in scenarios:
        print(f"\nGenerando: {name} ({scenario_type}, {days_sim}d, real_profile={use_real})...")
        sim = OCENSAPumpSimulator(random_seed=seed)
        prof = make_perturbed_profile(mb9_base, days_sim, 10.0, seed + 1000) if (use_real and mb9_base is not None) else None

        df_macro, bursts = sim.run_simulation(
            days=days_sim,
            dt_macro_min=10.0,
            scenario=scenario_type,
            save_bursts=True,
            burst_every_steps=6,
            operating_profile=prof,
            add_sensor_noise=True,
        )

        csv_path = os.path.join(target_dir, f"{name}.csv")
        df_macro.to_csv(csv_path, index=False)

        npz_path = os.path.join(micro_dir, f"bursts_{name}.npz")
        burst_arrays = {}
        for step_idx, burst in bursts.items():
            burst_arrays[f"step_{step_idx}_time"] = burst["time_s"]
            burst_arrays[f"step_{step_idx}_x_m"] = burst["x_m"]
            burst_arrays[f"step_{step_idx}_y_m"] = burst["y_m"]
            burst_arrays[f"step_{step_idx}_vx"] = burst["vx_m_s"]
            burst_arrays[f"step_{step_idx}_vy"] = burst["vy_m_s"]
            burst_arrays[f"step_{step_idx}_ax"] = burst["ax_m_s2"]
            burst_arrays[f"step_{step_idx}_ay"] = burst["ay_m_s2"]

        np.savez_compressed(npz_path, **burst_arrays)
        print(f"  -> Macro: {len(df_macro)} filas | Micro PINN: {len(bursts)} ráfagas (2560 pts c/u)")

        if name in ("train_run03_unbalance_progression", "train_run04_misalignment_progression"):
            saved_samples[name] = (df_macro, bursts)

        all_summary.append({
            "run_name": name,
            "split": os.path.basename(target_dir),
            "scenario": scenario_type,
            "profile_type": "mb9_perturbed" if prof is not None else "parametric",
            "days": days_sim,
            "rows_macro": len(df_macro),
            "pct_on": round(float(df_macro["pump_on"].mean() * 100.0), 1),
            "micro_bursts_count": len(bursts),
            "final_rul_pct": round(float(df_macro["rul_percent"].iloc[-1]), 2),
        })

    df_summary = pd.DataFrame(all_summary)
    summary_path = os.path.join(data_dir, "dataset_summary.csv")
    df_summary.to_csv(summary_path, index=False)
    print("\n" + "=" * 72)
    print("RESUMEN DATASET v2 (CALIBRADO MB9):")
    print(df_summary.to_string(index=False))
    print(f"TOTAL: {df_summary['rows_macro'].sum()} filas macro | {df_summary['micro_bursts_count'].sum()} ráfagas PINN")
    print("=" * 72)

    # --------------------------------------------------------------------------
    # GRÁFICAS DE COHERENCIA FÍSICA v2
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
    ax1.set_title("Bomba Sulzer Bingham MSD (Calibrada MB9): Telemetría Hidráulica con Ciclos Reales")
    ax1.grid(True, alpha=0.3)

    ax2 = axs[1]
    ax2.plot(t, df_unb["torque_nm"], color="tab:brown", lw=0.9, label="Torque al Eje (N·m)")
    ax2.set_ylabel("Torque (N·m)", color="tab:brown")
    ax2_t = ax2.twinx()
    ax2_t.plot(t, df_unb["shaft_power_hp"], color="tab:orange", alpha=0.8, lw=0.9, label="Potencia al Eje (HP)")
    ax2_t.set_ylabel("Potencia (HP)", color="tab:orange")
    ax2.set_title("Tren de Potencia Acoplado (Motor CAT + Caja Multiplicadora 4:1)")
    ax2.grid(True, alpha=0.3)

    ax3 = axs[2]
    ax3.plot(t, df_unb["temp_bearing_free_c"], color="darkgreen", lw=1.0, label="Temp Cojinete Libre NDE (°C)")
    ax3.plot(t, df_unb["temp_bearing_couple_c"], color="darkred", lw=1.0, label="Temp Cojinete Acople DE (°C)")
    ax3.set_ylabel("Temperatura (°C)")
    ax3_t = ax3.twinx()
    ax3_t.plot(t, df_unb["vib_pk_x_microns"], color="purple", alpha=0.7, lw=0.9, label="Vibración pk-pk X (μm)")
    ax3_t.set_ylabel("Vibración pk-pk (μm)", color="purple")
    ax3.set_title("Acoplamiento Termo-Mecánico Calibrado (LPTN DE/NDE + Vibración Jeffcott)")
    ax3.grid(True, alpha=0.3)
    ax3.legend(loc="upper left")
    ax3_t.legend(loc="upper right")

    ax4 = axs[3]
    ax4.plot(t, df_unb["rul_percent"], color="navy", lw=2, label="RUL (%)")
    ax4.set_ylabel("RUL (%)", color="navy")
    ax4.set_xlabel("Tiempo de Operación (Días)")
    ax4.set_title("Prognosis y Desgaste Dinámico (Ley de Archard — Umbral Térmico 88 °C)")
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
    axes[0].set_title(f"Órbita 2D: Estado Sano MB9\n(pk-pk ~ {b_healthy['pk_x_microns']:.1f} μm)")
    axes[0].set_xlabel("Desplazamiento X (μm)")
    axes[0].set_ylabel("Desplazamiento Y (μm)")
    axes[0].grid(True, alpha=0.4)
    axes[0].set_aspect("equal", "box")

    b_unb = bursts_unb[last_step_unb]
    axes[1].plot(b_unb["x_microns"][-500:], b_unb["y_microns"][-500:], color="crimson")
    axes[1].set_title(f"Órbita 2D: Desbalance 1X\n(pk-pk ~ {b_unb['pk_x_microns']:.1f} μm)")
    axes[1].set_xlabel("Desplazamiento X (μm)")
    axes[1].set_ylabel("Desplazamiento Y (μm)")
    axes[1].grid(True, alpha=0.4)
    axes[1].set_aspect("equal", "box")

    b_mis = bursts_mis[last_step_mis]
    axes[2].plot(b_mis["x_microns"][-500:], b_mis["y_microns"][-500:], color="darkorchid")
    axes[2].set_title("Órbita 2D: Desalineación 2X\n(Lóbulo elíptico en 8)")
    axes[2].set_xlabel("Desplazamiento X (μm)")
    axes[2].set_ylabel("Desplazamiento Y (μm)")
    axes[2].grid(True, alpha=0.4)
    axes[2].set_aspect("equal", "box")

    plt.tight_layout()
    plt.savefig(os.path.join(base_dir, "orbitas_2d_micro.png"), dpi=150)
    plt.close()
    print("\nGráficas actualizadas y generación v2 completada con éxito!")


if __name__ == "__main__":
    run_dataset_generation()
