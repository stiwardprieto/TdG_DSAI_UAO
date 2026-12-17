"""
Fase 2 (OE-2): Alineación Multiescala, Extracción Espectral (Ventana Hann) y EDA
Procesa el dataset calibrado OE1_Sim v2.1:
  1. Extrae características espectrales por seguimiento síncrono de órdenes (1X, 2X, 6X BPF,
     banda de cavitación 400-1050 Hz excluyendo BPF) y geometría orbital 2D sobre ráfagas
     ruidosas realistas `x_meas_m` / `y_meas_m` (detrending AC estricto, ventana Hann).
  2. Alinea causalmente (merge_asof backward, cero fuga futura) las características micro
     sobre la serie macro de 10 min e ingenia descriptores termo-hidráulicos.
  3. Calcula el residuo 2X normalizado por torque (ajustado SOLO en train sano) para aislar
     la desalineación 2X del fondo de combustión del motor CAT 16 cil. (8*f_eng = 2*f_pump).
  4. Ajusta estadísticas de escalado robusto SOLO en train y exporta tablas alineadas + EDA.
"""

import json
import os
import sys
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
os.makedirs(DATA_OUT, exist_ok=True)

FS_HZ = 2560.0
SPEED_NOMINAL_RPM = 3820.0
FLOW_BEP_GPM = 3226.0
FLUID_SG = 0.903
LUBE_T0 = 40.0
LUBE_BETA = 0.034


def extract_burst_spectral_features(x_m: np.ndarray, y_m: np.ndarray,
                                    omega_rad_s: float) -> dict:
    """
    Extrae amplitudes espectrales (um) con ventana Hann y seguimiento síncrono de órdenes.
    """
    n = len(x_m)
    x_um = (x_m - np.mean(x_m)) * 1e6
    y_um = (y_m - np.mean(y_m)) * 1e6

    win = np.hanning(n)
    # Factor de corrección de amplitud coherente para ventana Hann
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
        # Energía integrada en la banda para compensar ciclos no enteros (spectral leakage)
        return float(np.sqrt(np.sum(spec[mask] ** 2)))

    amp_1x_x = order_amp(spec_x, f1x)
    amp_1x_y = order_amp(spec_y, f1x)
    amp_2x_x = order_amp(spec_x, f2x)
    amp_2x_y = order_amp(spec_y, f2x)
    amp_6x_bpf = 0.5 * (order_amp(spec_x, f6x, bw=3.5) + order_amp(spec_y, f6x, bw=3.5))

    # Banda de cavitación (400-1050 Hz) excluyendo 6X BPF +- 12 Hz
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


def process_run(run_name: str, split: str) -> Tuple[pd.DataFrame, dict]:
    """Procesa una corrida individual, alineando micro-espectro y macro-telemetría causalmente."""
    csv_path = os.path.join(DATA_IN, split, f"{run_name}.csv")
    npz_path = os.path.join(DATA_IN, "micro_waveforms", f"bursts_{run_name}.npz")

    df = pd.read_csv(csv_path)
    df["run_name"] = run_name
    df["split"] = split

    # Extraer características espectrales de cada ráfaga micro disponible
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
        spec_rows.append(feats)

        # Guardar última ráfaga representativa para gráfica EDA
        if st == step_keys[-1]:
            n = len(xm)
            win = np.hanning(n)
            freqs = np.fft.rfftfreq(n, d=1.0 / FS_HZ)
            sx = np.abs(np.fft.rfft((xm - np.mean(xm)) * 1e6 * win)) * (2.0 / np.sum(win))
            sample_spectra = {"freqs": freqs, "spec_x": sx, "omega": omega}

    df_spec = pd.DataFrame(spec_rows).sort_values("timestamp_step")
    df = df.sort_values("timestamp_step").reset_index(drop=True)

    # Alineación estrictamente causal (backward) sobre la serie macro de 10 min
    df = pd.merge_asof(df, df_spec, on="timestamp_step", direction="backward")
    spec_cols = [c for c in df_spec.columns if c != "timestamp_step"]
    # Si la bomba está apagada o antes de la primera ráfaga ON, las características espectrales son 0
    for c in spec_cols:
        df[c] = df[c].fillna(0.0)
        df.loc[df["pump_on"] == 0, c] = 0.0

    # Descriptores físicos macro (termodinámica e hidráulica)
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

    return df, sample_spectra


def main():
    summary = pd.read_csv(os.path.join(DATA_IN, "dataset_summary.csv"))
    split_dfs = {"train": [], "val": [], "test_ood": []}
    eda_spectra = {}

    print("=" * 72)
    print("FASE 2 — EXTRACCIÓN DE CARACTERÍSTICAS FÍSICAS Y ESPECTRALES (v2.1)")
    print("=" * 72)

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

    # Residuo 2X normalizado por torque (ajustado SOLO sobre train sano ON -> separa desalineación de CAT 2X)
    healthy_on = (df_train["anomaly_label"] == 0) & (df_train["pump_on"] == 1) & (df_train["spec_2x_mean_um"] > 0)
    tau_h = df_train.loc[healthy_on, "torque_nm"].to_numpy()
    y2x_h = df_train.loc[healthy_on, "spec_2x_mean_um"].to_numpy()
    A = np.vstack([np.ones_like(tau_h), tau_h]).T
    c_2x, _, _, _ = np.linalg.lstsq(A, y2x_h, rcond=None)
    print(f"\nModelo fondo 2X motor CAT (train sano): spec_2x_base = {c_2x[0]:.4f} + {c_2x[1]:.3e} * torque_nm")

    for d in (df_train, df_val, df_test):
        pred_2x = np.where(d["pump_on"] == 1, c_2x[0] + c_2x[1] * d["torque_nm"], 0.0)
        d["spec_2x_residual_um"] = np.where(d["pump_on"] == 1, np.maximum(0.0, d["spec_2x_mean_um"] - pred_2x), 0.0)

    # Lista oficial de features de entrada para Fase 3 (LTC-AE / LNN / Baselines)
    feature_cols = [
        "pump_on", "speed_rpm", "flow_gpm", "suction_pressure_psi", "discharge_pressure_psi",
        "delta_p_psi", "torque_nm", "shaft_power_hp", "lube_pressure_psi",
        "lube_oil_inlet_temp_c", "ambient_temp_c",
        "temp_bearing_free_c", "temp_bearing_couple_c",
        "delta_t_de_oil_c", "delta_t_nde_oil_c", "delta_t_de_nde_c",
        "dT_de_dt_c_per_min", "dT_nde_dt_c_per_min", "visc_ratio_de",
        "off_bep_index", "hydro_eff_proxy",
        "vib_rms_x_microns", "vib_rms_y_microns", "vib_pk_x_microns", "vib_pk_y_microns",
        "spec_1x_x_um", "spec_1x_y_um", "spec_2x_x_um", "spec_2x_y_um", "spec_2x_residual_um",
        "spec_6x_bpf_um", "spec_cav_band_um", "orbit_rms_2d_um", "orbit_ellipticity_yx", "crest_factor_x",
    ]

    # Ajuste de RobustScaler (mediana e IQR) ESTRICTAMENTE en train
    scaler_stats = {"cat_2x_baseline_coef": [float(c_2x[0]), float(c_2x[1])], "features": {}}
    for col in feature_cols:
        s = df_train[col].to_numpy(dtype=np.float64)
        med = float(np.median(s))
        q75, q25 = np.percentile(s, [75, 25])
        iqr = float(q75 - q25)
        scale = iqr if iqr > 1e-6 else float(max(np.std(s), 1.0))
        scaler_stats["features"][col] = {"median": med, "scale": scale}

    with open(os.path.join(DATA_OUT, "scaler_stats.json"), "w", encoding="utf-8") as f:
        json.dump(scaler_stats, f, indent=2)

    # Exportar tablas alineadas (Parquet si pyarrow está disponible, más CSV respaldo)
    has_parquet = False
    try:
        import pyarrow  # noqa: F401
        has_parquet = True
    except ImportError:
        pass

    for name, d in [("train", df_train), ("val", df_val), ("test_ood", df_test)]:
        if has_parquet:
            p_out = os.path.join(DATA_OUT, f"features_{name}.parquet")
            d.to_parquet(p_out, index=False)
        else:
            p_out = os.path.join(DATA_OUT, f"features_{name}.csv")
            d.to_csv(p_out, index=False)
        print(f"  Exportado: {p_out} ({len(d)} filas, NaNs={int(d[feature_cols].isna().sum().sum())})")

    # --------------------------------------------------------------------------
    # GRÁFICA EDA Y VALIDACIÓN ESPECTRAL (FASE 1/2)
    # --------------------------------------------------------------------------
    fig, axs = plt.subplots(2, 3, figsize=(16, 9))

    # Fila 1: Espectros FFT con ventana Hann (Sano vs Desbalance vs Desalineación vs Cavitación)
    plot_specs = [
        ("train_run01_healthy_real_profile", "Estado Sano (1X + CAT 2X + 6X BPF)", "teal", axs[0, 0]),
        ("train_run03_unbalance_progression", "Desbalance Severo (Dominancia 1X)", "crimson", axs[0, 1]),
        ("train_run04_misalignment_progression", "Desalineación 2X + Cavitación OOD", "darkorchid", axs[0, 2]),
    ]
    for key, title, col, ax in plot_specs:
        sp_d = eda_spectra[key]
        freqs = sp_d["freqs"]
        mask = freqs <= 1100.0
        ax.plot(freqs[mask], sp_d["spec_x"][mask], color=col, lw=1.0, label=title.split("(")[0].strip())
        if key == "train_run04_misalignment_progression":
            sp_cav = eda_spectra["test_run01_cavitation_cycle"]
            ax.plot(sp_cav["freqs"][mask], sp_cav["spec_x"][mask], color="darkorange", lw=0.9, alpha=0.85, label="Cavitación (400-1050 Hz)")
            ax.axvspan(400, 1050, color="orange", alpha=0.12)
            ax.legend(loc="upper right", fontsize=8)
        f1 = sp_d["omega"] / (2.0 * np.pi)
        for mult, lbl in [(1, "1X"), (2, "2X"), (6, "6X BPF")]:
            ax.axvline(mult * f1, color="gray", linestyle=":", alpha=0.6)
            ax.text(mult * f1 + 8, ax.get_ylim()[1] * 0.82 if ax.get_ylim()[1] > 0 else 1.0, lbl, fontsize=8, color="dimgray")
        ax.set_title(title)
        ax.set_xlabel("Frecuencia (Hz)")
        ax.set_ylabel("Amplitud Hann (μm)")
        ax.grid(True, alpha=0.3)

    # Fila 2: Separabilidad física de características clave (ON)
    all_df = pd.concat([df_train, df_val, df_test], ignore_index=True)
    on_df = all_df[all_df["pump_on"] == 1]

    # 2A: Residuo 2X normalizado por torque (Sano vs Desalineación)
    h_2x = on_df[on_df["anomaly_label"] == 0]["spec_2x_residual_um"]
    m_2x = on_df[on_df["anomaly_label"] == 2]["spec_2x_residual_um"]
    axs[1, 0].boxplot([h_2x, m_2x], tick_labels=["Sano (CAT 2X)", "Desalineación 2X"], showfliers=False)
    axs[1, 0].set_ylabel("Residuo 2X (μm)")
    axs[1, 0].set_title("Separabilidad: Residuo 2X Normalizado por Torque")
    axs[1, 0].grid(True, alpha=0.3)

    # 2B: Energía banda cavitación 400-1050 Hz
    h_cav = on_df[on_df["anomaly_label"] == 0]["spec_cav_band_um"]
    c_cav = on_df[on_df["anomaly_label"] == 4]["spec_cav_band_um"]
    axs[1, 1].boxplot([h_cav, c_cav], tick_labels=["Sano", "Cavitación OOD"], showfliers=False)
    axs[1, 1].set_ylabel("Energía Banda 400-1050 Hz (μm)")
    axs[1, 1].set_title("Separabilidad: Banda Espectral de Cavitación")
    axs[1, 1].grid(True, alpha=0.3)

    # 2C: Gradiente térmico DE - Aceite (Sano vs Caída de Lubricación)
    h_dt = on_df[on_df["anomaly_label"] == 0]["delta_t_de_oil_c"]
    l_dt = on_df[on_df["anomaly_label"] == 3]["delta_t_de_oil_c"]
    axs[1, 2].boxplot([h_dt, l_dt], tick_labels=["Sano", "Caída Presión Lub."], showfliers=False)
    axs[1, 2].set_ylabel("ΔT Cojinete DE - Aceite (°C)")
    axs[1, 2].set_title("Separabilidad: Gradiente Térmico LPTN")
    axs[1, 2].grid(True, alpha=0.3)

    plt.tight_layout()
    eda_plot = os.path.join(BASE_DIR, "eda_spectral_validation.png")
    plt.savefig(eda_plot, dpi=150)
    plt.close()
    print(f"\nGráfica EDA y validación espectral guardada: {eda_plot}")


if __name__ == "__main__":
    main()
