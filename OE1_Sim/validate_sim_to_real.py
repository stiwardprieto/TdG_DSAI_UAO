"""
Validación Sim-to-Real del Simulador Calibrado (OE1_Sim v2) vs. Telemetría Real Miraflores MB9.
Evalúa el desempeño del modelo en lazo abierto (sin corrección de estado) sobre 60 días completos
(8,728 pasos de 10 min, incluyendo ~56 ciclos reales de arranque/parada) y genera:
  - Métricas cuantitativas (RMSE, MAE, MAPE, R2) en validacion_sim_to_real_metrics.json
  - Gráfica de validación en validacion_sim_to_real_mb9.png
"""

import json
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from simulator import OCENSAPumpSimulator

DATA_PATH = r"C:\Users\ASUS\Documents\DS-AI\miraflores_MB9_2026-10-15_2026-12-14.csv"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def load_mb9_10min(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["time"])
    df = df.set_index("time").resample("10min").mean().reset_index()
    out = pd.DataFrame({
        "time": df["time"],
        "on": (df["encendido_mb9"].fillna(0) >= 0.5).astype(int),
        "speed_rpm": df["MRHS01_BPC9_CAT_AI_SI_420916_PNT"].ffill().bfill(),
        "flow_gpm": (df["MRHS01_BPC9_CAT_AI_FI_420901_PNT"] * 0.70).ffill().bfill(),
        "suction_psi": df["MRHS01_BPC9_CAT_AI_PI_420903_PNT"].ffill().bfill(),
        "discharge_psi": df["MRHS01_BPC9_CAT_AI_PI_420907_PNT"],
        "torque_nm": df["MRHS01_BPC9_CAT_AI_MI_420901_PNT"] * 1.355818,
        "power_hp": df["MRHS01_BPC9_CAT_AI_JI_420901_PNT"],
        "t_oil_in_c": ((df["MRHS01_BPC9_CAT_AI_TI_420952_PNT"] - 32.0) * 5.0 / 9.0).ffill().bfill(),
        "t_couple_real_c": (df["MRHS01_BPC9_CAT_AI_TI_420938_PNT"] - 32.0) * 5.0 / 9.0,
        "t_free_real_c": (df["MRHS01_BPC9_CAT_AI_TI_420939_PNT"] - 32.0) * 5.0 / 9.0,
        "vib_in_pp_um": 0.5 * (
            df["MRHS01_BPC9_BEN_AI_VI_420922A_PNT"] + df["MRHS01_BPC9_BEN_AI_VI_420922B_PNT"]
        ) * 25.4,
    })
    out["delta_p_real_psi"] = out["discharge_psi"] - out["suction_psi"]
    return out


def calc_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    mask = ~np.isnan(y_true) & ~np.isnan(y_pred)
    yt, yp = y_true[mask], y_pred[mask]
    err = yp - yt
    rmse = float(np.sqrt(np.mean(err ** 2)))
    mae = float(np.mean(np.abs(err)))
    denom = np.where(np.abs(yt) > 1e-6, np.abs(yt), np.nan)
    mape = float(np.nanmean(np.abs(err) / denom) * 100.0)
    ss_res = np.sum(err ** 2)
    ss_tot = np.sum((yt - np.mean(yt)) ** 2)
    r2 = float(1.0 - ss_res / ss_tot) if ss_tot > 0 else float("nan")
    return {"rmse": round(rmse, 3), "mae": round(mae, 3), "mape_pct": round(mape, 2), "r2": round(r2, 4)}


def main():
    mb9 = load_mb9_10min(DATA_PATH)
    sim = OCENSAPumpSimulator(random_seed=42)
    df_sim, _ = sim.run_simulation(
        dt_macro_min=10.0,
        scenario="healthy",
        save_bursts=False,
        operating_profile=mb9[["on", "speed_rpm", "flow_gpm", "suction_psi", "t_oil_in_c"]],
        add_sensor_noise=False,
        t_init_free_c=float(mb9["t_free_real_c"].dropna().iloc[0]),
        t_init_couple_c=float(mb9["t_couple_real_c"].dropna().iloc[0]),
    )

    steady_on = (mb9["on"] == 1) & (mb9["speed_rpm"] > 3000) & (mb9["flow_gpm"] > 1000) & (mb9["delta_p_real_psi"] > 500)

    metrics = {
        "n_steps_10min": int(len(mb9)),
        "n_steps_steady_on": int(steady_on.sum()),
        "discharge_pressure_psi_on": calc_metrics(mb9.loc[steady_on, "discharge_psi"].to_numpy(), df_sim.loc[steady_on, "discharge_pressure_psi"].to_numpy()),
        "delta_p_psi_on": calc_metrics(mb9.loc[steady_on, "delta_p_real_psi"].to_numpy(), df_sim.loc[steady_on, "delta_p_psi"].to_numpy()),
        "torque_nm_on": calc_metrics(mb9.loc[steady_on, "torque_nm"].to_numpy(), df_sim.loc[steady_on, "torque_nm"].to_numpy()),
        "shaft_power_hp_on": calc_metrics(mb9.loc[steady_on, "power_hp"].to_numpy(), df_sim.loc[steady_on, "shaft_power_hp"].to_numpy()),
        "temp_couple_de_all": calc_metrics(mb9["t_couple_real_c"].to_numpy(), df_sim["temp_bearing_couple_c"].to_numpy()),
        "temp_couple_de_on": calc_metrics(mb9.loc[steady_on, "t_couple_real_c"].to_numpy(), df_sim.loc[steady_on, "temp_bearing_couple_c"].to_numpy()),
        "temp_free_nde_all": calc_metrics(mb9["t_free_real_c"].to_numpy(), df_sim["temp_bearing_free_c"].to_numpy()),
        "temp_free_nde_on": calc_metrics(mb9.loc[steady_on, "t_free_real_c"].to_numpy(), df_sim.loc[steady_on, "temp_bearing_free_c"].to_numpy()),
        "vib_pk_um_on_summary": {
            "real_median_um": round(float(mb9.loc[steady_on, "vib_in_pp_um"].median()), 2),
            "sim_median_um": round(float(df_sim.loc[steady_on, "vib_pk_x_microns"].median()), 2),
        },
    }

    print("=" * 72)
    print("SIM-TO-REAL VALIDATION (60 DAYS OPEN-LOOP, 10-MIN RESOLUTION)")
    print("=" * 72)
    for k, v in metrics.items():
        print(f"  {k:28s}: {v}")

    metrics_path = os.path.join(BASE_DIR, "validacion_sim_to_real_metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    # Gráfica comparativa (zoom de 14 días con múltiples ciclos de arranque/parada)
    sl = slice(0, 14 * 144)  # 14 días * 144 pasos/día
    t_days = df_sim["time_days"].iloc[sl]

    fig, axs = plt.subplots(4, 1, figsize=(14, 12), sharex=True)

    axs[0].plot(t_days, mb9["discharge_psi"].iloc[sl], label="Real MB9 (PI_420907)", color="black", alpha=0.75, lw=1.2)
    axs[0].plot(t_days, df_sim["discharge_pressure_psi"].iloc[sl], label="Simulador Calibrado", color="tab:blue", linestyle="--", lw=1.2)
    axs[0].set_ylabel("Presión Descarga (psi)")
    axs[0].set_title(f"Validación Sim-to-Real (14 días, lazo abierto) — Hidráulica (MAPE ON = {metrics['discharge_pressure_psi_on']['mape_pct']}%)")
    axs[0].legend(loc="upper right")
    axs[0].grid(True, alpha=0.3)

    axs[1].plot(t_days, mb9["power_hp"].iloc[sl], label="Real MB9 (JI_420901)", color="black", alpha=0.75, lw=1.2)
    axs[1].plot(t_days, df_sim["shaft_power_hp"].iloc[sl], label="Simulador Calibrado", color="tab:orange", linestyle="--", lw=1.2)
    axs[1].set_ylabel("Potencia al Eje (HP)")
    axs[1].set_title(f"Tren de Potencia CAT + Caja 4:1 (MAPE ON = {metrics['shaft_power_hp_on']['mape_pct']}%)")
    axs[1].legend(loc="upper right")
    axs[1].grid(True, alpha=0.3)

    axs[2].plot(t_days, mb9["t_couple_real_c"].iloc[sl], label="Real DE / Acople (TI_420938)", color="darkred", alpha=0.75, lw=1.2)
    axs[2].plot(t_days, df_sim["temp_bearing_couple_c"].iloc[sl], label="Sim DE / Acople", color="salmon", linestyle="--", lw=1.4)
    axs[2].plot(t_days, mb9["t_free_real_c"].iloc[sl], label="Real NDE / Libre (TI_420939)", color="darkgreen", alpha=0.75, lw=1.2)
    axs[2].plot(t_days, df_sim["temp_bearing_free_c"].iloc[sl], label="Sim NDE / Libre", color="limegreen", linestyle="--", lw=1.4)
    axs[2].set_ylabel("Temp. Cojinetes (°C)")
    axs[2].set_title(f"Red Térmica LPTN en Ciclos Arranque/Parada (R² DE = {metrics['temp_couple_de_all']['r2']}, R² NDE = {metrics['temp_free_nde_all']['r2']})")
    axs[2].legend(loc="lower right", ncol=2)
    axs[2].grid(True, alpha=0.3)

    axs[3].plot(t_days, mb9["vib_in_pp_um"].iloc[sl], label="Real Bently Nevada DE (VI_420922)", color="indigo", alpha=0.75, lw=1.1)
    axs[3].plot(t_days, df_sim["vib_pk_x_microns"].iloc[sl], label="Sim Jeffcott 2D (pk-pk)", color="mediumorchid", linestyle="--", lw=1.2)
    axs[3].set_ylabel("Vibración pk-pk (μm)")
    axs[3].set_xlabel("Tiempo de Operación (Días)")
    axs[3].set_title(f"Línea Base Vibracional (Mediana ON: Real = {metrics['vib_pk_um_on_summary']['real_median_um']} μm vs. Sim = {metrics['vib_pk_um_on_summary']['sim_median_um']} μm)")
    axs[3].legend(loc="upper right")
    axs[3].grid(True, alpha=0.3)

    plt.tight_layout()
    plot_path = os.path.join(BASE_DIR, "validacion_sim_to_real_mb9.png")
    plt.savefig(plot_path, dpi=150)
    plt.close()
    print(f"\nGráfica guardada: {plot_path}")


if __name__ == "__main__":
    main()
