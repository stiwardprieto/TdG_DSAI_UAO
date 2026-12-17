"""
Fase 2 (OE-2): Alineación Multiescala, Extracción Espectral (Ventana Hann) y EDA (v2.2 — Auditado PIML)
Correcciones PIML aplicadas:
  1. Alineación causal `merge_asof(..., by='on_seg_id', direction='backward')` para eliminar
     arrastre obsoleto de espectros a través de ciclos OFF -> ON.
  2. Transformación `log1p` en variables vibracionales/espectrales asimétricas + ajuste de
     `RobustScaler` estrictamente sobre `pump_on == 1` para variables ON-only (elimina picos
     de -188σ en `hydro_eff_proxy` y +600σ en cavitación/desalineación); `pump_on` permanece en {0,1}.
  3. Proxy observable `eps_orbit_obs` disponible tanto en sintético como en planta real.
  4. Exportación de tabla `features_mb9_real_d48_60.parquet` (local, gitignored) para validación
     zero-shot de tasa de falsas alarmas (FAR) en Fase 3 sobre Miraflores MB9 real (Días 48-60).
"""

import json
import os
from typing import Tuple
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SIM_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "OE1_Sim"))
DATA_IN = os.path.join(SIM_DIR, "data")
DATA_OUT = os.path.join(BASE_DIR, "processed_data")
MB9_REAL_PATH = r"C:\Users\ASUS\Documents\DS-AI\miraflores_MB9_2026-10-15_2026-12-14.csv"
os.makedirs(DATA_OUT, exist_ok=True)

FS_HZ = 2560.0
SPEED_NOMINAL_RPM = 3820.0
FLOW_BEP_GPM = 3226.0
FLUID_SG = 0.903
LUBE_T0 = 40.0
LUBE_BETA = 0.034
CLEARANCE_UM = 90.0

LOG1P_FEATURES = {
    "vib_rms_x_microns", "vib_rms_y_microns", "vib_pk_x_microns", "vib_pk_y_microns",
    "spec_1x_x_um", "spec_1x_y_um", "spec_2x_x_um", "spec_2x_y_um", "spec_2x_residual_um",
    "spec_6x_bpf_um", "spec_cav_band_um", "orbit_rms_2d_um",
}

ON_ONLY_FEATURES = {
    "speed_rpm", "flow_gpm", "discharge_pressure_psi", "delta_p_psi",
    "torque_nm", "shaft_power_hp", "lube_pressure_psi", "off_bep_index", "hydro_eff_proxy",
    "vib_rms_x_microns", "vib_rms_y_microns", "vib_pk_x_microns", "vib_pk_y_microns",
    "spec_1x_x_um", "spec_1x_y_um", "spec_2x_x_um", "spec_2x_y_um", "spec_2x_residual_um",
    "spec_6x_bpf_um", "spec_cav_band_um", "orbit_rms_2d_um", "orbit_ellipticity_yx", "crest_factor_x",
}


def extract_burst_spectral_features(x_m: np.ndarray, y_m: np.ndarray,
                                    omega_rad_s: float) -> dict:
    n = len(x_m)
    x_um = (x_m - np.mean(x_m)) * 1e6
    y_um = (y_m - np.mean(y_m)) * 1e6

    win = np.hanning(n)
    amp_corr = 2.0 / np.sum(win)
    freqs = np.fft.rfftfreq(n, d=1.0 / FS_HZ)

    spec_x = np.abs(np.fft.rfft(x_um * win)) * amp_corr
    spec_y = np.abs(np.fft.rfft(y_um * win)) * amp_corr

    f1x = omega_rad_s / (2.0 * np.pi)
    f2x = 2.0 * f1x
    f6x = 6.0 * f1x

    def order_amp(spec: np.ndarray, f_target: float, bw: float = 2.5) -> float:
        mask = (freqs >= max(1.0, f_target - bw)) & (freqs <= f_target + bw)
        if not np.any(mask):
            return 0.0
        return float(np.sqrt(np.sum(spec[mask] ** 2)))

    amp_1x_x = order_amp(spec_x, f1x)
    amp_1x_y = order_amp(spec_y, f1x)
    amp_2x_x = order_amp(spec_x, f2x)
    amp_2x_y = order_amp(spec_y, f2x)
    amp_6x_bpf = 0.5 * (order_amp(spec_x, f6x, bw=3.5) + order_amp(spec_y, f6x, bw=3.5))

    cav_mask = (freqs >= 400.0) & (freqs <= 1050.0) & (np.abs(freqs - f6x) > 12.0)
    cav_band_um = float(np.sqrt(0.5 * (np.sum(spec_x[cav_mask] ** 2) + np.sum(spec_y[cav_mask] ** 2))))

    rms_x = float(np.sqrt(np.mean(x_um ** 2)))
    rms_y = float(np.sqrt(np.mean(y_um ** 2)))
    orbit_rms_2d = float(np.sqrt(0.5 * (rms_x ** 2 + rms_y ** 2)))
    ellip_yx = float(rms_y / max(rms_x, 1e-6))
    pk_x = float(np.max(np.abs(x_um)))
    crest_x = float(pk_x / max(rms_x, 1e-6))

    return {
        "spec_1x_x_um": amp_1x_x,
        "spec_1x_y_um": amp_1x_y,
        "spec_2x_x_um": amp_2x_x,
        "spec_2x_y_um": amp_2x_y,
        "spec_2x_mean_um": 0.5 * (amp_2x_x + amp_2x_y),
        "spec_6x_bpf_um": amp_6x_bpf,
        "spec_cav_band_um": cav_band_um,
        "orbit_rms_2d_um": orbit_rms_2d,
        "orbit_ellipticity_yx": ellip_yx,
        "crest_factor_x": crest_x,
    }


def add_macro_descriptors(df: pd.DataFrame) -> pd.DataFrame:
    df["delta_t_de_oil_c"] = df["temp_bearing_couple_c"] - df["lube_oil_inlet_temp_c"]
    df["delta_t_nde_oil_c"] = df["temp_bearing_free_c"] - df["lube_oil_inlet_temp_c"]
    df["delta_t_de_nde_c"] = df["temp_bearing_couple_c"] - df["temp_bearing_free_c"]
    df["dT_de_dt_c_per_min"] = df["temp_bearing_couple_c"].diff().fillna(0.0) / 10.0
    df["dT_nde_dt_c_per_min"] = df["temp_bearing_free_c"].diff().fillna(0.0) / 10.0
    df["visc_ratio_de"] = np.exp(-LUBE_BETA * (df["temp_bearing_couple_c"] - LUBE_T0))

    speed_ratio = np.where(df["pump_on"] == 1, df["speed_rpm"] / SPEED_NOMINAL_RPM, 1.0)
    q_eq = np.where(df["pump_on"] == 1, df["flow_gpm"] / np.maximum(speed_ratio, 0.1), 0.0)
    df["off_bep_index"] = np.where(df["pump_on"] == 1, np.abs(1.0 - (q_eq / FLOW_BEP_GPM) ** 2), 0.0)

    hyd_hp = (df["flow_gpm"] * df["head_ft"] * FLUID_SG) / 3960.0
    df["hydro_eff_proxy"] = np.where(
        (df["pump_on"] == 1) & (df["shaft_power_hp"] > 50.0),
        np.clip(hyd_hp / df["shaft_power_hp"], 0.0, 1.0),
        0.0,
    )
    # Proxy observable de excentricidad orbital (disponible en planta real sin oracle k_x)
    vib_rms_2d = np.sqrt(0.5 * (df["vib_rms_x_microns"] ** 2 + df["vib_rms_y_microns"] ** 2))
    df["eps_orbit_obs"] = np.where(
        df["pump_on"] == 1,
        np.clip(vib_rms_2d / CLEARANCE_UM, 0.0, 0.90),
        0.0,
    )
    return df


def process_run(run_name: str, split: str) -> Tuple[pd.DataFrame, dict]:
    csv_path = os.path.join(DATA_IN, split, f"{run_name}.csv")
    npz_path = os.path.join(DATA_IN, "micro_waveforms", f"bursts_{run_name}.npz")

    df = pd.read_csv(csv_path).sort_values("timestamp_step").reset_index(drop=True)
    df["run_name"] = run_name
    df["split"] = split

    # Identificador de segmento ON contiguo (evita arrastre de espectros tras paradas OFF -> ON)
    on_start = (df["pump_on"] == 1) & (df["pump_on"].shift(1, fill_value=0) == 0)
    df["on_seg_id"] = np.where(df["pump_on"] == 1, on_start.cumsum(), -1).astype(np.int64)
    step_to_seg = dict(zip(df["timestamp_step"].to_numpy(), df["on_seg_id"].to_numpy()))

    npz = np.load(npz_path)
    step_keys = sorted(
        {int(k.split("_")[1]) for k in npz.files if k.startswith("step_") and k.endswith("_x_meas_m")}
    )

    spec_rows = []
    sample_spectra = {}
    for st in step_keys:
        xm = npz[f"step_{st}_x_meas_m"]
        ym = npz[f"step_{st}_y_meas_m"]
        omega = float(npz[f"step_{st}_meta"][0])
        feats = extract_burst_spectral_features(xm, ym, omega)
        feats["timestamp_step"] = st
        feats["on_seg_id"] = int(step_to_seg.get(st, -1))
        spec_rows.append(feats)

        if st == step_keys[-1]:
            n = len(xm)
            win = np.hanning(n)
            freqs = np.fft.rfftfreq(n, d=1.0 / FS_HZ)
            sx = np.abs(np.fft.rfft((xm - np.mean(xm)) * 1e6 * win)) * (2.0 / np.sum(win))
            sample_spectra = {"freqs": freqs, "spec_x": sx, "omega": omega}

    df_spec = pd.DataFrame(spec_rows).sort_values("timestamp_step")
    df = pd.merge_asof(df, df_spec, on="timestamp_step", by="on_seg_id", direction="backward")
    spec_cols = [c for c in df_spec.columns if c not in ("timestamp_step", "on_seg_id")]

    for c in spec_cols:
        # En los 1-5 pasos iniciales de un arranque antes de la 1.ª ráfaga del ciclo, usar 0 (no espectro viejo)
        df[c] = df[c].fillna(0.0)
        df.loc[df["pump_on"] == 0, c] = 0.0

    df = add_macro_descriptors(df)
    return df, sample_spectra


def build_zero_shot_mb9_real(path: str, day_start: float = 48.0, day_end: float = 60.0) -> pd.DataFrame:
    """Construye la tabla macro de Miraflores MB9 real (Días 48-60) para prueba zero-shot de FAR en Fase 3."""
    raw = pd.read_csv(path, parse_dates=["time"]).set_index("time")
    on_bin = (raw["encendido_mb9"].fillna(0).resample("10min").mean() >= 0.5).astype(int)
    res = raw.resample("10min").median()
    steps_per_day = 144
    i0, i1 = int(day_start * steps_per_day), min(len(res), int(day_end * steps_per_day))
    res = res.iloc[i0:i1]
    on_s = on_bin.iloc[i0:i1].to_numpy()

    ps = res["MRHS01_BPC9_CAT_AI_PI_420903_PNT"].ffill().bfill().to_numpy()
    pd_p = res["MRHS01_BPC9_CAT_AI_PI_420907_PNT"].ffill().bfill().to_numpy()
    dp = np.where(on_s == 1, np.maximum(0.0, pd_p - ps), 0.0)
    head_ft = dp * 2.31 / FLUID_SG
    vib_x_pk = np.where(on_s == 1, res["MRHS01_BPC9_BEN_AI_VI_420922B_PNT"].ffill().bfill().to_numpy() * 25.4, 0.0)
    vib_y_pk = np.where(on_s == 1, res["MRHS01_BPC9_BEN_AI_VI_420922A_PNT"].ffill().bfill().to_numpy() * 25.4, 0.0)
    vib_x_rms = vib_x_pk / (2.0 * np.sqrt(2.0))
    vib_y_rms = vib_y_pk / (2.0 * np.sqrt(2.0))
    p_hp = np.where(on_s == 1, res["MRHS01_BPC9_CAT_AI_JI_420901_PNT"].ffill().bfill().to_numpy(), 0.0)

    df = pd.DataFrame({
        "timestamp_step": np.arange(len(res)),
        "time_days": np.arange(len(res)) / 144.0,
        "run_name": "mb9_real_zero_shot_d48_60",
        "split": "real_zero_shot",
        "pump_on": on_s,
        "speed_rpm": np.where(on_s == 1, res["MRHS01_BPC9_CAT_AI_SI_420916_PNT"].ffill().bfill().to_numpy(), 0.0),
        "flow_gpm": np.where(on_s == 1, res["MRHS01_BPC9_CAT_AI_FI_420901_PNT"].ffill().bfill().to_numpy() * 0.70, 0.0),
        "head_ft": head_ft,
        "suction_pressure_psi": ps,
        "discharge_pressure_psi": pd_p,
        "delta_p_psi": dp,
        "torque_nm": np.where(on_s == 1, res["MRHS01_BPC9_CAT_AI_MI_420901_PNT"].ffill().bfill().to_numpy() * 1.355818, 0.0),
        "shaft_power_hp": p_hp,
        "shaft_power_kw": p_hp * 0.745699872,
        "lube_pressure_psi": np.full(len(res), 41.3),
        "lube_oil_inlet_temp_c": (res["MRHS01_BPC9_CAT_AI_TI_420952_PNT"].ffill().bfill().to_numpy() - 32.0) * 5.0 / 9.0,
        "ambient_temp_c": np.full(len(res), 25.6),
        "temp_bearing_couple_c": (res["MRHS01_BPC9_CAT_AI_TI_420938_PNT"].ffill().bfill().to_numpy() - 32.0) * 5.0 / 9.0,
        "temp_bearing_free_c": (res["MRHS01_BPC9_CAT_AI_TI_420939_PNT"].ffill().bfill().to_numpy() - 32.0) * 5.0 / 9.0,
        "vib_rms_x_microns": vib_x_rms,
        "vib_rms_y_microns": vib_y_rms,
        "vib_pk_x_microns": vib_x_pk,
        "vib_pk_y_microns": vib_y_pk,
        "eps_orbit_tot": np.where(on_s == 1, np.clip(np.sqrt(0.5 * (vib_x_rms ** 2 + vib_y_rms ** 2)) / CLEARANCE_UM, 0.0, 0.90), 0.0),
        "anomaly_label": 0,
        "rul_percent": 100.0,
    })
    return add_macro_descriptors(df)


def main():
    summary = pd.read_csv(os.path.join(DATA_IN, "dataset_summary.csv"))
    split_dfs = {"train": [], "val": [], "test_ood": []}
    eda_spectra = {}

    print("=" * 74)
    print("FASE 2 — EXTRACCIÓN DE CARACTERÍSTICAS FÍSICAS Y ESPECTRALES (v2.2 PIML)")
    print("=" * 74)

    for _, row in summary.iterrows():
        rname = row["run_name"]
        sp = row["split"]
        df_run, samp = process_run(rname, sp)
        split_dfs[sp].append(df_run)
        if rname in (
            "train_run01_healthy_real_profile",
            "train_run03_unbalance_progression",
            "train_run04_misalignment_progression",
            "test_run01_cavitation_cycle",
        ):
            eda_spectra[rname] = samp
        print(f"  [{sp:8s}] {rname:38s} -> {df_run.shape[0]} filas x {df_run.shape[1]} cols")

    df_train = pd.concat(split_dfs["train"], ignore_index=True)
    df_val = pd.concat(split_dfs["val"], ignore_index=True)
    df_test = pd.concat(split_dfs["test_ood"], ignore_index=True)

    # Residuo 2X normalizado por torque (ajustado SOLO sobre train sano ON)
    healthy_on = (df_train["anomaly_label"] == 0) & (df_train["pump_on"] == 1) & (df_train["spec_2x_mean_um"] > 0)
    tau_h = df_train.loc[healthy_on, "torque_nm"].to_numpy()
    y2x_h = df_train.loc[healthy_on, "spec_2x_mean_um"].to_numpy()
    A = np.vstack([np.ones_like(tau_h), tau_h]).T
    c_2x, _, _, _ = np.linalg.lstsq(A, y2x_h, rcond=None)
    print(f"\nModelo fondo 2X motor CAT (train sano): spec_2x_base = {c_2x[0]:.4f} + {c_2x[1]:.3e} * torque_nm")

    for d in (df_train, df_val, df_test):
        pred_2x = np.where(d["pump_on"] == 1, c_2x[0] + c_2x[1] * d["torque_nm"], 0.0)
        d["spec_2x_residual_um"] = np.where(
            (d["pump_on"] == 1) & (d["spec_2x_mean_um"] > 0),
            np.maximum(0.0, d["spec_2x_mean_um"] - pred_2x),
            0.0,
        )

    # Features macro observables en planta real (para zero-shot MB9) + features espectrales micro
    macro_observable_cols = [
        "pump_on", "speed_rpm", "flow_gpm", "suction_pressure_psi", "discharge_pressure_psi",
        "delta_p_psi", "torque_nm", "shaft_power_hp", "lube_pressure_psi",
        "lube_oil_inlet_temp_c", "ambient_temp_c",
        "temp_bearing_free_c", "temp_bearing_couple_c",
        "delta_t_de_oil_c", "delta_t_nde_oil_c", "delta_t_de_nde_c",
        "dT_de_dt_c_per_min", "dT_nde_dt_c_per_min", "visc_ratio_de",
        "off_bep_index", "hydro_eff_proxy",
        "vib_rms_x_microns", "vib_rms_y_microns", "vib_pk_x_microns", "vib_pk_y_microns",
    ]
    spectral_cols = [
        "spec_1x_x_um", "spec_1x_y_um", "spec_2x_x_um", "spec_2x_y_um", "spec_2x_residual_um",
        "spec_6x_bpf_um", "spec_cav_band_um", "orbit_rms_2d_um", "orbit_ellipticity_yx", "crest_factor_x",
    ]
    feature_cols = macro_observable_cols + spectral_cols

    # Ajuste de RobustScaler estable:
    # - `pump_on`: identity en {0, 1}
    # - ON_ONLY_FEATURES: ajustado SOLO en filas `pump_on == 1` de train (+ `log1p` si es asimétrica)
    # - Resto (temperaturas, ambient, suction): ajustado sobre todo train
    scaler_stats = {
        "cat_2x_baseline_coef": [float(c_2x[0]), float(c_2x[1])],
        "macro_observable_cols": macro_observable_cols,
        "spectral_cols": spectral_cols,
        "clip_range": [-10.0, 10.0],
        "features": {},
    }

    train_on_mask = df_train["pump_on"] == 1
    for col in feature_cols:
        if col == "pump_on":
            scaler_stats["features"][col] = {
                "median": 0.0, "scale": 1.0, "transform": "identity", "zero_when_off": False
            }
            continue

        is_on_only = col in ON_ONLY_FEATURES
        use_log1p = col in LOG1P_FEATURES
        s = df_train.loc[train_on_mask, col].to_numpy(dtype=np.float64) if is_on_only else df_train[col].to_numpy(dtype=np.float64)
        if use_log1p:
            s = np.log1p(np.maximum(0.0, s))

        med = float(np.median(s))
        q75, q25 = np.percentile(s, [75, 25])
        iqr = float(q75 - q25)
        # Piso mínimo de escala para evitar explosión en variables casi constantes en sano (p. ej. cav_band)
        scale = max(iqr, float(np.std(s)), 0.05 if use_log1p else 0.01)
        scaler_stats["features"][col] = {
            "median": med,
            "scale": scale,
            "transform": "log1p" if use_log1p else "linear",
            "zero_when_off": is_on_only,
        }

    with open(os.path.join(DATA_OUT, "scaler_stats.json"), "w", encoding="utf-8") as f:
        json.dump(scaler_stats, f, indent=2)

    # Exportar tablas alineadas
    for name, d in [("train", df_train), ("val", df_val), ("test_ood", df_test)]:
        p_out = os.path.join(DATA_OUT, f"features_{name}.parquet")
        d.to_parquet(p_out, index=False)
        print(f"  Exportado: {p_out} ({len(d)} filas, NaNs={int(d[feature_cols].isna().sum().sum())})")

    if os.path.exists(MB9_REAL_PATH):
        df_mb9_real = build_zero_shot_mb9_real(MB9_REAL_PATH, day_start=48.0, day_end=60.0)
        p_real = os.path.join(DATA_OUT, "features_mb9_real_d48_60.parquet")
        df_mb9_real.to_parquet(p_real, index=False)
        print(f"  Exportado zero-shot MB9 real (Días 48-60): {p_real} ({len(df_mb9_real)} filas)")

    print("\nPipeline v2.2 completado exitosamente.")


if __name__ == "__main__":
    main()
