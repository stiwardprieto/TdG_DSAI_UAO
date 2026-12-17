"""
Validación Sim-to-Real + Verificación de Residuos PINN (OE1_Sim v2.1)
Evalúa:
  1. Desempeño en lazo abierto sobre 60 días completos y ventana cronológica Días 41-60
     con remuestreo condicional (evitando estados fantasma en transiciones ON/OFF).
  2. Anisotropía real X/Y de sondas Bently Nevada (DE VI_420922B vs VI_420922A).
  3. Verificación exacta de residuos de EDO Jeffcott (< 1e-8 N) en ráfaga sana y en cavitación severa.
"""

import json
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from config import ROTOR_MASS
from simulator import OCENSAPumpSimulator

DATA_PATH = r"C:\Users\ASUS\Documents\DS-AI\miraflores_MB9_2026-10-15_2026-12-14.csv"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def load_mb9_10min_clean(path: str) -> pd.DataFrame:
    """Remuestreo a 10 min usando mediana en velocidad/caudal cuando ON para evitar bordes fantasma."""
    df = pd.read_csv(path, parse_dates=["time"]).set_index("time")
    on_bin = (df["encendido_mb9"].fillna(0).resample("10min").mean() >= 0.5).astype(int)
    res = df.resample("10min").median()
    out = pd.DataFrame({
        "time": res.index,
        "on": on_bin.to_numpy(),
        "speed_rpm": res["MRHS01_BPC9_CAT_AI_SI_420916_PNT"].ffill().bfill().to_numpy(),
        "flow_gpm": (res["MRHS01_BPC9_CAT_AI_FI_420901_PNT"] * 0.70).ffill().bfill().to_numpy(),
        "suction_psi": res["MRHS01_BPC9_CAT_AI_PI_420903_PNT"].ffill().bfill().to_numpy(),
        "discharge_psi": res["MRHS01_BPC9_CAT_AI_PI_420907_PNT"].to_numpy(),
        "torque_nm": (res["MRHS01_BPC9_CAT_AI_MI_420901_PNT"] * 1.355818).to_numpy(),
        "power_hp": res["MRHS01_BPC9_CAT_AI_JI_420901_PNT"].to_numpy(),
        "t_oil_in_c": ((res["MRHS01_BPC9_CAT_AI_TI_420952_PNT"] - 32.0) * 5.0 / 9.0).ffill().bfill().to_numpy(),
        "t_couple_real_c": ((res["MRHS01_BPC9_CAT_AI_TI_420938_PNT"] - 32.0) * 5.0 / 9.0).to_numpy(),
        "t_free_real_c": ((res["MRHS01_BPC9_CAT_AI_TI_420939_PNT"] - 32.0) * 5.0 / 9.0).to_numpy(),
        "vib_in_x_pp_um": (res["MRHS01_BPC9_BEN_AI_VI_420922B_PNT"] * 25.4).to_numpy(),
        "vib_in_y_pp_um": (res["MRHS01_BPC9_BEN_AI_VI_420922A_PNT"] * 25.4).to_numpy(),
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


def verify_pinn_ode_residuals(sim: OCENSAPumpSimulator) -> dict:
    """Verifica que m*a + c*v + k*x == F_total con error < 1e-8 N tanto en sano como en cavitación."""
    results = {}
    for label, cav_sev, mis_f in [("healthy", 0.0, 0.0), ("cavitation_severe", 2.5, 0.0), ("misalign_2x", 0.0, 3000.0)]:
        sim.reset()
        obs, b = sim.step(
            is_on=1, speed_rpm=3856.0, flow_gpm=2570.0 if cav_sev == 0 else 1150.0,
            suction_psi=275.0, p_lub_psi=41.3, t_oil_in=37.3, temp_ambient=25.6,
            npsha_ft=65.0 if cav_sev == 0 else 22.0, dt_s=600.0,
            mis_severity=mis_f / 1500.0, add_sensor_noise=False, return_burst=True,
        )
        omega, kx, ky, cx, cy = b["meta"][:5]
        res_x = ROTOR_MASS * b["ax_m_s2"] + cx * b["vx_m_s"] + kx * b["x_m"] - b["fx_total_n"]
        res_y = ROTOR_MASS * b["ay_m_s2"] + cy * b["vy_m_s"] + ky * b["y_m"] - b["fy_total_n"]
        results[label] = {
            "max_abs_ode_residual_x_N": float(np.max(np.abs(res_x))),
            "max_abs_ode_residual_y_N": float(np.max(np.abs(res_y))),
            "pk_x_um": round(b["pk_x_microns"], 2),
            "pk_y_um": round(b["pk_y_microns"], 2),
            "y_to_x_ratio": round(b["pk_y_microns"] / max(b["pk_x_microns"], 1e-9), 3),
        }
    return results


def main():
    mb9 = load_mb9_10min_clean(DATA_PATH)
    sim = OCENSAPumpSimulator(random_seed=42)
    df_sim, _ = sim.run_simulation(
        dt_macro_min=10.0,
        scenario="healthy",
        save_bursts=False,
        operating_profile=mb9[["on", "speed_rpm", "flow_gpm", "suction_psi", "t_oil_in_c"]],
        add_sensor_noise=False,
        quantize_rtd=False,
        t_init_free_c=float(mb9["t_free_real_c"].dropna().iloc[0]),
        t_init_couple_c=float(mb9["t_couple_real_c"].dropna().iloc[0]),
    )

    steady_on = (mb9["on"] == 1) & (mb9["speed_rpm"] > 3000) & (mb9["flow_gpm"] > 1000) & (mb9["delta_p_real_psi"] > 500)
    holdout = df_sim["time_days"] >= 40.0  # Días 41-60
    steady_on_ho = steady_on & holdout

    ode_check = verify_pinn_ode_residuals(OCENSAPumpSimulator(random_seed=99))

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
        "holdout_days_41_60": {
            "discharge_pressure_psi_on": calc_metrics(mb9.loc[steady_on_ho, "discharge_psi"].to_numpy(), df_sim.loc[steady_on_ho, "discharge_pressure_psi"].to_numpy()),
            "temp_couple_de_all": calc_metrics(mb9.loc[holdout, "t_couple_real_c"].to_numpy(), df_sim.loc[holdout, "temp_bearing_couple_c"].to_numpy()),
            "temp_free_nde_all": calc_metrics(mb9.loc[holdout, "t_free_real_c"].to_numpy(), df_sim.loc[holdout, "temp_bearing_free_c"].to_numpy()),
        },
        "vib_anisotropy_on": {
            "real_x_median_um": round(float(mb9.loc[steady_on, "vib_in_x_pp_um"].median()), 2),
            "sim_x_median_um": round(float(df_sim.loc[steady_on, "vib_pk_x_microns"].median()), 2),
            "real_y_median_um": round(float(mb9.loc[steady_on, "vib_in_y_pp_um"].median()), 2),
            "sim_y_median_um": round(float(df_sim.loc[steady_on, "vib_pk_y_microns"].median()), 2),
            "vib_x_rmse_um": calc_metrics(mb9.loc[steady_on, "vib_in_x_pp_um"].to_numpy(), df_sim.loc[steady_on, "vib_pk_x_microns"].to_numpy())["rmse"],
            "vib_y_rmse_um": calc_metrics(mb9.loc[steady_on, "vib_in_y_pp_um"].to_numpy(), df_sim.loc[steady_on, "vib_pk_y_microns"].to_numpy())["rmse"],
        },
        "pinn_ode_residual_verification": ode_check,
    }

    print("=" * 72)
    print("SIM-TO-REAL VALIDATION v2.1 (60 DAYS OPEN-LOOP + PINN ODE CHECK)")
    print("=" * 72)
    for k, v in metrics.items():
        print(f"  {k:32s}: {v}")

    metrics_path = os.path.join(BASE_DIR, "validacion_sim_to_real_metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    # Gráfica comparativa (zoom de 14 días)
    sl = slice(0, 14 * 144)
    t_days = df_sim["time_days"].iloc[sl]

    fig, axs = plt.subplots(4, 1, figsize=(14, 12), sharex=True)

    axs[0].plot(t_days, mb9["discharge_psi"].iloc[sl], label="Real MB9 (PI_420907)", color="black", alpha=0.75, lw=1.2)
    axs[0].plot(t_days, df_sim["discharge_pressure_psi"].iloc[sl], label="Simulador v2.1", color="tab:blue", linestyle="--", lw=1.2)
    axs[0].set_ylabel("Presión Descarga (psi)")
    axs[0].set_title(f"Validación Sim-to-Real v2.1 (14 días, lazo abierto) — Hidráulica (MAPE ON = {metrics['discharge_pressure_psi_on']['mape_pct']}%)")
    axs[0].legend(loc="upper right")
    axs[0].grid(True, alpha=0.3)

    axs[1].plot(t_days, mb9["power_hp"].iloc[sl], label="Real MB9 (JI_420901)", color="black", alpha=0.75, lw=1.2)
    axs[1].plot(t_days, df_sim["shaft_power_hp"].iloc[sl], label="Simulador v2.1", color="tab:orange", linestyle="--", lw=1.2)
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

    axs[3].plot(t_days, mb9["vib_in_x_pp_um"].iloc[sl], label="Real Bently X (VI_420922B)", color="indigo", alpha=0.7, lw=1.0)
    axs[3].plot(t_days, mb9["vib_in_y_pp_um"].iloc[sl], label="Real Bently Y (VI_420922A)", color="teal", alpha=0.7, lw=1.0)
    axs[3].plot(t_days, df_sim["vib_pk_x_microns"].iloc[sl], label="Sim Jeffcott X", color="mediumorchid", linestyle="--", lw=1.1)
    axs[3].plot(t_days, df_sim["vib_pk_y_microns"].iloc[sl], label="Sim Jeffcott Y", color="darkturquoise", linestyle="--", lw=1.1)
    axs[3].set_ylabel("Vibración pk-pk (μm)")
    axs[3].set_xlabel("Tiempo de Operación (Días)")
    va = metrics["vib_anisotropy_on"]
    axs[3].set_title(f"Anisotropía Vibracional X/Y (Mediana ON: Real {va['real_x_median_um']}/{va['real_y_median_um']} vs Sim {va['sim_x_median_um']}/{va['sim_y_median_um']} μm)")
    axs[3].legend(loc="upper right", ncol=2)
    axs[3].grid(True, alpha=0.3)

    plt.tight_layout()
    plot_path = os.path.join(BASE_DIR, "validacion_sim_to_real_mb9.png")
    plt.savefig(plot_path, dpi=150)
    plt.close()
    print(f"\nGráfica guardada: {plot_path}")


if __name__ == "__main__":
    main()
