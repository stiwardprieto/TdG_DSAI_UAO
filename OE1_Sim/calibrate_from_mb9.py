"""
System Identification & Physics Calibration for OCENSA Miraflores Pump 9 (MB9)
Reads local Miraflores MB9 historian telemetry (kept private) and fits:
  1. Hydraulic head H(Q, Omega) & shaft torque tau(Q, Omega) curves
  2. Dynamic Thermal LPTN parameters for Inboard (Couple/DE) and Outboard (Free/NDE) radial bearings
     across full 60-day trajectories including ~56 start/stop thermal transients
  3. Baseline rotordynamic vibration (Jeffcott eccentricity + noise floor)
Exports calibrated physical constants to calibrated_params_mb9.json (no raw plant data).
"""

import json
import os
import numpy as np
import pandas as pd
from scipy.optimize import minimize

DATA_PATH = r"C:\Users\ASUS\Documents\DS-AI\miraflores_MB9_2026-10-15_2026-12-14.csv"
OUT_JSON = os.path.join(os.path.dirname(__file__), "calibrated_params_mb9.json")

FLUID_SG = 0.903
RPM0 = 3820.0
Q_BEP_GPM = 3226.0
LUBE_MU0 = 0.046
LUBE_T0 = 40.0
LUBE_BETA = 0.034


def load_pump_subsystem(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["time"])
    pump = pd.DataFrame({
        "time": df["time"],
        "on": df["encendido_mb9"].fillna(0).astype(int),
        "Q_gpm": df["MRHS01_BPC9_CAT_AI_FI_420901_PNT"] * 0.70,            # BPH -> GPM
        "Ps_psi": df["MRHS01_BPC9_CAT_AI_PI_420903_PNT"],                  # PSIG
        "Pd_psi": df["MRHS01_BPC9_CAT_AI_PI_420907_PNT"],                  # PSIG
        "rpm_pump": df["MRHS01_BPC9_CAT_AI_SI_420916_PNT"],                # RPM (torquemeter / pump shaft)
        "rpm_eng": df["MRHS01_BPC9_CAT_AI_SI_420913_PNT"],                 # RPM (CAT engine)
        "power_hp": df["MRHS01_BPC9_CAT_AI_JI_420901_PNT"],                # HP
        "torque_nm": df["MRHS01_BPC9_CAT_AI_MI_420901_PNT"] * 1.355818,    # LB.FT -> N.m
        "T_rad_in_c": (df["MRHS01_BPC9_CAT_AI_TI_420938_PNT"] - 32.0) * 5.0 / 9.0,
        "T_rad_out_c": (df["MRHS01_BPC9_CAT_AI_TI_420939_PNT"] - 32.0) * 5.0 / 9.0,
        "T_thr_in_c": (df["MRHS01_BPC9_CAT_AI_TI_420940_PNT"] - 32.0) * 5.0 / 9.0,
        "T_thr_out_c": (df["MRHS01_BPC9_CAT_AI_TI_420941_PNT"] - 32.0) * 5.0 / 9.0,
        "T_casing_c": (df["MRHS01_BPC9_CAT_AI_TI_420942_PNT"] - 32.0) * 5.0 / 9.0,
        "T_disch_c": (df["MRHS01_BPC9_CAT_AI_TI_420943_PNT"] - 32.0) * 5.0 / 9.0,
        "T_oil_in_c": (df["MRHS01_BPC9_CAT_AI_TI_420952_PNT"] - 32.0) * 5.0 / 9.0,
        "T_oil_res_c": (df["MRHS01_BPC9_CAT_AI_TI_420950_PNT"] - 32.0) * 5.0 / 9.0,
        "vib_in_y_um_pp": df["MRHS01_BPC9_BEN_AI_VI_420922A_PNT"] * 25.4,  # MILS -> um pk-pk
        "vib_in_x_um_pp": df["MRHS01_BPC9_BEN_AI_VI_420922B_PNT"] * 25.4,
        "vib_out_y_um_pp": df["MRHS01_BPC9_BEN_AI_VI_420923A_PNT"] * 25.4,
        "vib_out_x_um_pp": df["MRHS01_BPC9_BEN_AI_VI_420923B_PNT"] * 25.4,
        "vib_axial_um": df["MRHS01_BPC9_BEN_AI_VI_420924A_PNT"] * 25.4,
    })
    pump["dP_psi"] = pump["Pd_psi"] - pump["Ps_psi"]
    return pump


def fit_thermal_ode(t_meas: np.ndarray, on_arr: np.ndarray, rpm_arr: np.ndarray,
                    torque_arr: np.ndarray, t_oil_in: np.ndarray, t_amb: float,
                    dt_s: float = 60.0) -> dict:
    """
    Fits a 1st-order LPTN ODE to a bearing temperature time series across all ON/OFF cycles:
        C_th * dT/dt = E_fric(on, rpm, torque, mu(T)) - h_oil(on) * (T - T_oil_in) - h_amb * (T - T_amb)
    Normalized by C_th (so rates are in 1/s and heating in K/s):
        dT/dt = [a_speed * (rpm/RPM0)^2 * (mu(T)/mu0)^p_mu + a_load * (torque/6325)] * on
                - (k_oil_on * on + k_oil_off * (1 - on)) * (T - T_oil_in)
                - k_amb * (T - T_amb)
    Uses exact exponential integration per 1-minute step for unconditional stability.
    """
    n = len(t_meas)
    valid = ~np.isnan(t_meas) & ~np.isnan(rpm_arr) & ~np.isnan(t_oil_in) & ~np.isnan(torque_arr)
    # Forward-fill inputs for smooth integration; only score on valid timestamps
    rpm_f = pd.Series(rpm_arr).ffill().bfill().to_numpy()
    tau_f = pd.Series(torque_arr).ffill().bfill().to_numpy()
    toil_f = pd.Series(t_oil_in).ffill().bfill().to_numpy()
    t_init = float(t_meas[valid][0])

    # Downsample to 5-min steps for fast optimization, then verify on 1-min steps
    step_ds = 5
    idx = np.arange(0, n, step_ds)
    dt_ds = dt_s * step_ds
    on_ds = on_arr[idx]
    rpm_r_ds = np.clip(rpm_f[idx] / RPM0, 0.0, 1.5)
    tau_r_ds = np.clip(tau_f[idx] / 6325.0, 0.0, 2.0)
    toil_ds = toil_f[idx]
    t_meas_ds = t_meas[idx]
    valid_ds = valid[idx]

    def simulate_series(params, on_v, rpm_r, tau_r, toil_v, dt_step):
        a_speed, a_load, k_oil_on, k_oil_off, k_amb = params
        T = np.empty(len(on_v), dtype=np.float64)
        cur = t_init
        for i in range(len(on_v)):
            T[i] = cur
            is_on = on_v[i]
            mu_ratio = np.exp(-LUBE_BETA * (cur - LUBE_T0))
            if is_on:
                q_heat = a_speed * (rpm_r[i] ** 2) * (mu_ratio ** 0.5) + a_load * tau_r[i]
                k_oil = k_oil_on
            else:
                q_heat = 0.0
                k_oil = k_oil_off
            k_tot = k_oil + k_amb
            if k_tot > 1e-9:
                t_eq = (q_heat + k_oil * toil_v[i] + k_amb * t_amb) / k_tot
                cur = t_eq + (cur - t_eq) * np.exp(-k_tot * dt_step)
        return T

    def loss(log_params):
        params = np.exp(log_params)
        T_sim = simulate_series(params, on_ds, rpm_r_ds, tau_r_ds, toil_ds, dt_ds)
        err = T_sim[valid_ds] - t_meas_ds[valid_ds]
        return float(np.mean(err ** 2))

    # Initial guesses: tau_on ~ 15 min (k_oil_on ~ 1e-3), tau_off ~ 120 min (k_amb ~ 1.5e-4)
    x0 = np.log([0.04, 0.01, 1.0e-3, 1.0e-4, 1.5e-4])
    bounds = [
        (np.log(1e-5), np.log(1.0)),    # a_speed (K/s)
        (np.log(1e-6), np.log(0.5)),    # a_load (K/s)
        (np.log(1e-5), np.log(5e-2)),   # k_oil_on (1/s)
        (np.log(1e-6), np.log(1e-2)),   # k_oil_off (1/s)
        (np.log(1e-6), np.log(5e-3)),   # k_amb (1/s)
    ]
    res = minimize(loss, x0, method="L-BFGS-B", bounds=bounds)
    best_p = np.exp(res.x)

    # Full 1-min evaluation
    rpm_r_full = np.clip(rpm_f / RPM0, 0.0, 1.5)
    tau_r_full = np.clip(tau_f / 6325.0, 0.0, 2.0)
    T_full = simulate_series(best_p, on_arr, rpm_r_full, tau_r_full, toil_f, dt_s)
    err_all = T_full[valid] - t_meas[valid]
    valid_on = valid & (on_arr == 1)
    err_on = T_full[valid_on] - t_meas[valid_on]

    a_speed, a_load, k_oil_on, k_oil_off, k_amb = best_p
    tau_on_min = 1.0 / ((k_oil_on + k_amb) * 60.0)
    tau_off_min = 1.0 / ((k_oil_off + k_amb) * 60.0)
    r2_all = 1.0 - np.sum(err_all ** 2) / np.sum((t_meas[valid] - np.mean(t_meas[valid])) ** 2)

    return {
        "a_speed_K_s": float(a_speed),
        "a_load_K_s": float(a_load),
        "k_oil_on_1_s": float(k_oil_on),
        "k_oil_off_1_s": float(k_oil_off),
        "k_amb_1_s": float(k_amb),
        "tau_on_min": float(tau_on_min),
        "tau_off_min": float(tau_off_min),
        "rmse_all_c": float(np.sqrt(np.mean(err_all ** 2))),
        "mae_all_c": float(np.mean(np.abs(err_all))),
        "rmse_on_c": float(np.sqrt(np.mean(err_on ** 2))),
        "mae_on_c": float(np.mean(np.abs(err_on))),
        "r2_all": float(r2_all),
    }


def main():
    pump = load_pump_subsystem(DATA_PATH)
    on = pump[
        (pump["on"] == 1)
        & (pump["rpm_pump"] > 3000)
        & (pump["Q_gpm"] > 1000)
        & (pump["dP_psi"] > 500)
    ].dropna()
    off = pump[pump["on"] == 0].dropna()

    print(f"Total rows: {len(pump)} | Clean steady ON rows: {len(on)} | OFF rows: {len(off)}")
    gb_ratio = float((on["rpm_pump"] / on["rpm_eng"]).median())
    print(f"Gearbox ratio (pump/engine): {gb_ratio:.4f}")

    # Check mechanical power consistency: P_hp = tau_lbft * rpm / 5252
    p_calc_pump = (on["torque_nm"] / 1.355818) * on["rpm_pump"] / 5252.0
    print(f"Power HP median: measured={on['power_hp'].median():.1f} | tau*omega_pump={p_calc_pump.median():.1f} (ratio={(on['power_hp']/p_calc_pump).median():.4f})")

    # 1. Hydraulics fit H(Q, Omega)
    Q_norm = on["Q_gpm"] * (RPM0 / on["rpm_pump"])
    H_ft = on["dP_psi"] * 2.31 / FLUID_SG
    H_norm = H_ft * (RPM0 / on["rpm_pump"]) ** 2

    A_h = np.vstack([np.ones_like(Q_norm), Q_norm, Q_norm ** 2]).T
    coef_H, _, _, _ = np.linalg.lstsq(A_h, H_norm, rcond=None)
    H_pred = (on["rpm_pump"] / RPM0) ** 2 * (coef_H[0] + coef_H[1] * Q_norm + coef_H[2] * Q_norm ** 2)
    dP_pred = H_pred * FLUID_SG / 2.31
    dP_rmse = float(np.sqrt(np.mean((on["dP_psi"] - dP_pred) ** 2)))
    dP_mape = float(np.mean(np.abs(on["dP_psi"] - dP_pred) / on["dP_psi"]) * 100.0)

    H_sulz = (on["rpm_pump"] / RPM0) ** 2 * (4550.0 - 0.0248 * Q_norm - 7.21e-5 * Q_norm ** 2)
    dP_sulz = H_sulz * FLUID_SG / 2.31
    dP_sulz_rmse = float(np.sqrt(np.mean((on["dP_psi"] - dP_sulz) ** 2)))

    print("\n--- 1. HYDRAULICS ---")
    print(f"Fitted H(Q) @ 3820 RPM: a0={coef_H[0]:.2f}, a1={coef_H[1]:.5f}, a2={coef_H[2]:.3e}")
    print(f"Calibrated dP RMSE: {dP_rmse:.2f} psi | MAPE: {dP_mape:.2f}%")
    print(f"Original Sulzer dP RMSE: {dP_sulz_rmse:.2f} psi | Mean bias (real - sulz): {(on['dP_psi'] - dP_sulz).mean():.2f} psi")

    # 2. Torque fit tau_nm = (rpm/60)^2 * (c0 + c1 * (Q_norm / Q_BEP))
    X_tau = np.vstack([(on["rpm_pump"] / 60.0) ** 2, (on["rpm_pump"] / 60.0) ** 2 * (Q_norm / Q_BEP_GPM)]).T
    coef_tau, _, _, _ = np.linalg.lstsq(X_tau, on["torque_nm"], rcond=None)
    tau_pred = X_tau @ coef_tau
    tau_rmse = float(np.sqrt(np.mean((on["torque_nm"] - tau_pred) ** 2)))
    tau_mape = float(np.mean(np.abs(on["torque_nm"] - tau_pred) / on["torque_nm"]) * 100.0)

    print("\n--- 2. SHAFT TORQUE ---")
    print(f"tau_nm = (rpm/60)^2 * ({coef_tau[0]:.4f} + {coef_tau[1]:.4f} * Q_norm/Q_BEP)")
    print(f"Torque RMSE: {tau_rmse:.1f} N-m | MAPE: {tau_mape:.2f}%")

    # 3. Thermal LPTN dynamic fit across full 60 days
    t_amb_est = float(off["T_casing_c"].quantile(0.25))  # ~21-22 C ambient when stopped
    print(f"\n--- 3. THERMAL LPTN DYNAMIC FIT (T_amb_est={t_amb_est:.2f} C) ---")
    therm_in = fit_thermal_ode(
        pump["T_rad_in_c"].to_numpy(),
        pump["on"].to_numpy(),
        pump["rpm_pump"].to_numpy(),
        pump["torque_nm"].to_numpy(),
        pump["T_oil_in_c"].to_numpy(),
        t_amb=t_amb_est,
    )
    therm_out = fit_thermal_ode(
        pump["T_rad_out_c"].to_numpy(),
        pump["on"].to_numpy(),
        pump["rpm_pump"].to_numpy(),
        pump["torque_nm"].to_numpy(),
        pump["T_oil_in_c"].to_numpy(),
        t_amb=t_amb_est,
    )
    print(f"Inboard  (Couple/DE) TI_420938: RMSE_all={therm_in['rmse_all_c']:.2f} C, RMSE_on={therm_in['rmse_on_c']:.2f} C, R2={therm_in['r2_all']:.4f}, tau_on={therm_in['tau_on_min']:.1f} min, tau_off={therm_in['tau_off_min']:.1f} min")
    print(f"Outboard (Free/NDE)  TI_420939: RMSE_all={therm_out['rmse_all_c']:.2f} C, RMSE_on={therm_out['rmse_on_c']:.2f} C, R2={therm_out['r2_all']:.4f}, tau_on={therm_out['tau_on_min']:.1f} min, tau_off={therm_out['tau_off_min']:.1f} min")

    # 4. Vibration calibration
    vib_in_rms_x = float(on["vib_in_x_um_pp"].median() / (2.0 * np.sqrt(2.0)))
    vib_in_rms_y = float(on["vib_in_y_um_pp"].median() / (2.0 * np.sqrt(2.0)))
    vib_out_rms_x = float(on["vib_out_x_um_pp"].median() / (2.0 * np.sqrt(2.0)))
    vib_out_rms_y = float(on["vib_out_y_um_pp"].median() / (2.0 * np.sqrt(2.0)))
    vib_in_pp_med = float(0.5 * (on["vib_in_x_um_pp"].median() + on["vib_in_y_um_pp"].median()))
    vib_out_pp_med = float(0.5 * (on["vib_out_x_um_pp"].median() + on["vib_out_y_um_pp"].median()))
    vib_in_noise_pp = float(0.5 * (on["vib_in_x_um_pp"].diff().std() + on["vib_in_y_um_pp"].diff().std()) / np.sqrt(2.0))

    # Solve for equivalent Jeffcott base eccentricity e0 that produces ~vib_in_rms at nominal conditions
    # At T=81 C, mu/mu0 = exp(-0.034*(81-40)) = 0.248
    mu_r_nom = np.exp(-LUBE_BETA * (81.0 - LUBE_T0))
    k_nom = 8.5e7 * (mu_r_nom ** 0.6)
    c_nom = 4.2e4 * (mu_r_nom ** 0.8)
    omega_nom = RPM0 * 2.0 * np.pi / 60.0
    m = 180.0
    den1 = np.sqrt((k_nom - m * omega_nom ** 2) ** 2 + (c_nom * omega_nom) ** 2)
    # Peak amplitude x1 = vib_pp / 2 => e0 = x1 * den1 / (m * omega^2)
    x1_target_m = (vib_in_pp_med * 0.5) * 1e-6
    e0_calibrated = float(x1_target_m * den1 / (m * omega_nom ** 2))

    print("\n--- 4. VIBRATION CALIBRATION ---")
    print(f"Inboard  (DE) median pk-pk: X={on['vib_in_x_um_pp'].median():.2f} um, Y={on['vib_in_y_um_pp'].median():.2f} um (RMS ~ {vib_in_rms_x:.2f} / {vib_in_rms_y:.2f} um)")
    print(f"Outboard (NDE) median pk-pk: X={on['vib_out_x_um_pp'].median():.2f} um, Y={on['vib_out_y_um_pp'].median():.2f} um (RMS ~ {vib_out_rms_x:.2f} / {vib_out_rms_y:.2f} um)")
    print(f"Calibrated Jeffcott UNBALANCE_ECCENTRICITY_BASE: {e0_calibrated*1e6:.2f} um (was 4.50 um)")
    print(f"High-freq sensor noise std (pk-pk): {vib_in_noise_pp:.3f} um")

    out = {
        "source": "OCENSA Miraflores MB9 (2026-10-15 to 2026-12-14, 1-min historian, private)",
        "gearbox_ratio": gb_ratio,
        "operating_stats_on": {
            "rpm_pump_p05_p50_p95": [float(np.percentile(on["rpm_pump"], p)) for p in (5, 50, 95)],
            "flow_gpm_p05_p50_p95": [float(np.percentile(on["Q_gpm"], p)) for p in (5, 50, 95)],
            "suction_psi_p05_p50_p95": [float(np.percentile(on["Ps_psi"], p)) for p in (5, 50, 95)],
            "discharge_psi_p05_p50_p95": [float(np.percentile(on["Pd_psi"], p)) for p in (5, 50, 95)],
            "T_oil_in_c_p05_p50_p95": [float(np.percentile(on["T_oil_in_c"], p)) for p in (5, 50, 95)],
            "T_rad_in_c_p05_p50_p95": [float(np.percentile(on["T_rad_in_c"], p)) for p in (5, 50, 95)],
            "T_rad_out_c_p05_p50_p95": [float(np.percentile(on["T_rad_out_c"], p)) for p in (5, 50, 95)],
            "T_amb_est_c": t_amb_est,
        },
        "hydraulics": {
            "poly_h_a0": float(coef_H[0]),
            "poly_h_a1": float(coef_H[1]),
            "poly_h_a2": float(coef_H[2]),
            "dp_rmse_psi": dP_rmse,
            "dp_mape_pct": dP_mape,
            "original_sulzer_dp_rmse_psi": dP_sulz_rmse,
        },
        "torque": {
            "c0": float(coef_tau[0]),
            "c1": float(coef_tau[1]),
            "torque_rmse_nm": tau_rmse,
            "torque_mape_pct": tau_mape,
        },
        "thermal_lptn": {
            "inboard_couple_de": therm_in,
            "outboard_free_nde": therm_out,
        },
        "vibration": {
            "inboard_pp_median_um": vib_in_pp_med,
            "outboard_pp_median_um": vib_out_pp_med,
            "inboard_rms_x_um": vib_in_rms_x,
            "inboard_rms_y_um": vib_in_rms_y,
            "outboard_rms_x_um": vib_out_rms_x,
            "outboard_rms_y_um": vib_out_rms_y,
            "calibrated_unbalance_eccentricity_m": e0_calibrated,
            "sensor_noise_pp_um": vib_in_noise_pp,
        },
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"\nSaved calibrated parameters to {OUT_JSON}")


if __name__ == "__main__":
    main()
