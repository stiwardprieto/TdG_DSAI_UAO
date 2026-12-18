"""
Fase 4 (OE-3) — Sprint 5: Exportador y Verificador de Contrato de Datos OE-2 -> OE-3
=====================================================================================
Carga los checkpoints congelados del Autoencoder Líquido Físicamente Informado (Track B):
  - `ltc_phys_35f_s42_best.pt`            -> splits sintéticos (train, val, test_ood)
  - `ltc_phys_25f_zeroshot_mb9_s42_best.pt` -> telemetría real MB9 (d0_36, d36_48, d48_60)

Genera dos representaciones verificadas y libres de fuga de datos:
  1. `windows` (`extract_phase4_features` estándar, seq_len=36, stride=6):
     [z_latent (16), recon_err_per_step (36), R_LPTN_DE, R_LPTN_NDE, R_hydro,
      anomaly_label, rul_percent, timestamp_step, run_id]
  2. `sequences` (trayectorias causales paso-a-paso por corrida para muestreo irregular dt):
     [z_seq (T, 16), recon_err_step (T), r_lptn_de_step (T), r_lptn_nde_step (T),
      r_hydro_step (T), x_scaled (T, F), pump_on (T), timestamp_step (T),
      anomaly_label (T), rul_percent (T)]

Guarda:
  - `OE4_LNN_Diagnosis/handoff_data/*.npz` (gitignored, regenerable)
  - `OE4_LNN_Diagnosis/phase4_handoff_contract.json` (versionado en Git)
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader

ROOT = Path(__file__).resolve().parents[1]
OE2_DIR = ROOT / "OE2_Features_PINN"
OE3_DIR = ROOT / "OE3_Models_Colab"
OE4_DIR = Path(__file__).resolve().parent
OUT_DIR = OE4_DIR / "handoff_data"

sys.path.insert(0, str(OE2_DIR))
sys.path.insert(0, str(OE3_DIR))

from colab_dataset_loader import MacroSequenceDataset  # noqa: E402
from models.macro_autoencoders import (  # noqa: E402
    build_macro_ae,
    unscale_physical_channels,
)
from physics_loss import (  # noqa: E402
    EPS_ORBIT_NOMINAL,
    FLOW_BEP_GPM,
    LUBE_BETA,
    LUBE_PRESSURE_BASE_PSI,
    LUBE_T0,
    P_REF_KW,
    SPEED_NOMINAL_RPM,
    T_SCALE_C,
    THERMAL_DE_A_SPEED,
    THERMAL_DE_K_AMB,
    THERMAL_DE_K_OIL_OFF,
    THERMAL_DE_K_OIL_ON,
    THERMAL_NDE_A_SPEED,
    THERMAL_NDE_K_AMB,
    THERMAL_NDE_K_OIL_OFF,
    THERMAL_NDE_K_OIL_ON,
    TORQUE_COEF_C0,
    TORQUE_COEF_C1,
)


def load_frozen_ltcae(ckpt_path: Path, device: torch.device):
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    model = build_macro_ae(
        arch=ckpt["arch"],
        in_dim=int(ckpt["in_dim"]),
        hidden_dim=64,
        latent_dim=16,
    ).to(device)
    model.load_state_dict(ckpt["model_state"])
    model.eval()
    for p in model.parameters():
        p.requires_grad_(False)
    return model, ckpt


def scale_dataframe(df: pd.DataFrame, stats: dict, feature_cols: List[str]) -> np.ndarray:
    clip_lo, clip_hi = stats.get("clip_range", [-10.0, 10.0])
    on_mask = df["pump_on"].to_numpy(dtype=np.float32) > 0.5
    x_scaled = np.zeros((len(df), len(feature_cols)), dtype=np.float32)
    for j, col in enumerate(feature_cols):
        cfg = stats["features"][col]
        arr = df[col].to_numpy(dtype=np.float64)
        if cfg["transform"] == "identity":
            x_scaled[:, j] = arr.astype(np.float32)
            continue
        if cfg["transform"] == "log1p":
            arr = np.log1p(np.maximum(0.0, arr))
        scaled = (arr - cfg["median"]) / cfg["scale"]
        if cfg["zero_when_off"]:
            scaled = np.where(on_mask, scaled, 0.0)
        x_scaled[:, j] = np.clip(scaled, clip_lo, clip_hi).astype(np.float32)
    return x_scaled


@torch.no_grad()
def compute_stepwise_physics_residuals(
    t_de_hat: torch.Tensor,
    t_nde_hat: torch.Tensor,
    p_kw_hat: torch.Tensor,
    grp: pd.DataFrame,
    dt_s: float = 600.0,
) -> Dict[str, np.ndarray]:
    """
    Calcula residuos físicos paso-a-paso (t -> t+1) en °C² y (kW/1500)² para cada
    instante de la corrida causal. El paso t=0 se rellena con 0.0 (sin predecesor).
    """
    device = t_de_hat.device
    pump_on = torch.tensor(grp["pump_on"].to_numpy(dtype=np.float32), device=device).unsqueeze(0)
    rpm = torch.tensor(grp["speed_rpm"].to_numpy(dtype=np.float32), device=device).unsqueeze(0)
    eps_col = "eps_orbit_obs" if "eps_orbit_obs" in grp.columns else "eps_orbit_tot"
    eps = torch.tensor(grp[eps_col].to_numpy(dtype=np.float32), device=device).unsqueeze(0)
    t_oil = torch.tensor(grp["lube_oil_inlet_temp_c"].to_numpy(dtype=np.float32), device=device).unsqueeze(0)
    t_amb = torch.tensor(grp["ambient_temp_c"].to_numpy(dtype=np.float32), device=device).unsqueeze(0)
    p_lube = torch.tensor(grp["lube_pressure_psi"].to_numpy(dtype=np.float32), device=device).unsqueeze(0)
    flow = torch.tensor(grp["flow_gpm"].to_numpy(dtype=np.float32), device=device).unsqueeze(0)

    def _lptn_step_err(t_hat: torch.Tensor, bearing: str) -> np.ndarray:
        """Réplica exacta paso-a-paso de HybridPhysicsLoss.lptn_thermal_residual (adimensional)."""
        if bearing == "de":
            a_spd, k_on, k_off, k_amb = (
                THERMAL_DE_A_SPEED, THERMAL_DE_K_OIL_ON, THERMAL_DE_K_OIL_OFF, THERMAL_DE_K_AMB
            )
        else:
            a_spd, k_on, k_off, k_amb = (
                THERMAL_NDE_A_SPEED, THERMAL_NDE_K_OIL_ON, THERMAL_NDE_K_OIL_OFF, THERMAL_NDE_K_AMB
            )

        same_regime = (pump_on[:, :-1] == pump_on[:, 1:]).float()
        on_m = pump_on[:, 1:].float()

        t_prev = t_hat[:, :-1]
        t_next = t_hat[:, 1:]
        t_mid = 0.5 * (t_prev + t_next)

        rpm_r = (rpm[:, 1:] / SPEED_NOMINAL_RPM).clamp(min=0.0)
        eps_c = eps[:, 1:].clamp(0.0, 0.90)
        toil_m = t_oil[:, 1:]
        tamb_m = t_amb[:, 1:]
        plub_m = p_lube[:, 1:].clamp(min=2.0)

        mu_r = torch.exp(-LUBE_BETA * (t_mid - LUBE_T0))
        orb_fac = ((1.0 - EPS_ORBIT_NOMINAL ** 2) ** 0.5) / torch.sqrt((1.0 - eps_c ** 2).clamp(min=0.05))
        q_fric = on_m * a_spd * (rpm_r ** 2) * torch.sqrt(mu_r) * orb_fac
        k_oil = on_m * k_on * torch.sqrt(plub_m / LUBE_PRESSURE_BASE_PSI) + (1.0 - on_m) * k_off
        k_tot = (k_oil + k_amb).clamp(min=1e-8)

        t_eq = (q_fric + k_oil * toil_m + k_amb * tamb_m) / k_tot
        t_next_phys = t_eq + (t_prev - t_eq) * torch.exp(-k_tot * dt_s)

        res_sq = (same_regime * (t_next - t_next_phys) / T_SCALE_C) ** 2
        out = np.zeros(t_hat.shape[1], dtype=np.float32)
        out[1:] = res_sq.squeeze(0).cpu().numpy()
        return out

    # Réplica exacta paso-a-paso de HybridPhysicsLoss.hydraulic_power_residual (adimensional)
    on_m = pump_on.float()
    speed_r = (rpm / SPEED_NOMINAL_RPM).clamp(min=0.1)
    q_eq = flow / speed_r
    tau_nm = ((rpm / 60.0) ** 2) * (TORQUE_COEF_C0 + TORQUE_COEF_C1 * (q_eq / FLOW_BEP_GPM))
    omega = rpm * (2.0 * 3.141592653589793 / 60.0)
    p_pred_kw = (tau_nm * omega) / 1000.0
    r_hyd_step = (on_m * (p_kw_hat - p_pred_kw) / P_REF_KW) ** 2

    return {
        "r_lptn_de_step": _lptn_step_err(t_de_hat, "de"),
        "r_lptn_nde_step": _lptn_step_err(t_nde_hat, "nde"),
        "r_hydro_step": r_hyd_step.squeeze(0).cpu().numpy().astype(np.float32),
    }


@torch.no_grad()
def export_split(
    split_name: str,
    parquet_path: Path,
    scaler_path: Path,
    model,
    feature_cols: List[str],
    use_macro_only: bool,
    device: torch.device,
) -> dict:
    with open(scaler_path, "r", encoding="utf-8") as f:
        stats = json.load(f)

    # 1) Exportación de ventanas usando la interfaz oficial extract_phase4_features()
    ds = MacroSequenceDataset(
        str(parquet_path),
        str(scaler_path),
        seq_len=36,
        stride=6,
        healthy_only=False,
        use_macro_only=use_macro_only,
    )
    loader = DataLoader(ds, batch_size=64, shuffle=False)

    z_list, recon_list, r_de_list, r_nde_list, r_hyd_list, lbl_list, rul_list = (
        [], [], [], [], [], [], []
    )
    for batch in loader:
        batch_dev = {k: v.to(device) for k, v in batch.items()}
        feats = model.extract_phase4_features(batch_dev, stats, feature_cols, dt_s=600.0)
        z_list.append(feats["z_latent"].cpu().numpy())
        recon_list.append(feats["recon_err_per_step"].cpu().numpy())
        r_de_list.append(feats["R_LPTN_DE"].cpu().numpy())
        r_nde_list.append(feats["R_LPTN_NDE"].cpu().numpy())
        r_hyd_list.append(feats["R_hydro"].cpu().numpy())
        lbl_list.append(batch["anomaly_label"].numpy())
        rul_list.append(batch["rul_percent"].numpy())

    z_win = np.concatenate(z_list, axis=0).astype(np.float32)
    recon_win = np.concatenate(recon_list, axis=0).astype(np.float32)
    r_de_win = np.concatenate(r_de_list, axis=0).astype(np.float32)
    r_nde_win = np.concatenate(r_nde_list, axis=0).astype(np.float32)
    r_hyd_win = np.concatenate(r_hyd_list, axis=0).astype(np.float32)
    lbl_win = np.concatenate(lbl_list, axis=0).astype(np.int64)
    rul_win = np.concatenate(rul_list, axis=0).astype(np.float32)

    # 2) Exportación causal paso-a-paso por corrida para muestreo irregular dt en OE-3
    df = pd.read_parquet(parquet_path)
    seq_payload = {}
    run_summaries = {}

    for run_idx, (run_name, grp) in enumerate(df.groupby("run_name", sort=False)):
        grp = grp.sort_values("timestamp_step").reset_index(drop=True)
        x_sc = scale_dataframe(grp, stats, feature_cols)
        x_t = torch.tensor(x_sc, dtype=torch.float32, device=device).unsqueeze(0)

        enc_out, _ = model.enc_cfc(x_t)
        z_seq = model.to_latent(enc_out)
        dec_out, _ = model.dec_cfc(z_seq)
        x_hat = model.out_proj(dec_out)

        on_mask = torch.tensor(grp["pump_on"].to_numpy(dtype=np.float32), device=device).unsqueeze(0)
        recon_step = (((x_hat - x_t) ** 2).mean(dim=-1) * on_mask).squeeze(0).cpu().numpy().astype(np.float32)

        t_de_hat, t_nde_hat, p_kw_hat = unscale_physical_channels(x_hat, stats, feature_cols)
        phys_steps = compute_stepwise_physics_residuals(t_de_hat, t_nde_hat, p_kw_hat, grp, dt_s=600.0)

        prefix = f"run{run_idx}"
        seq_payload[f"{prefix}_name"] = np.array(run_name)
        seq_payload[f"{prefix}_z_seq"] = z_seq.squeeze(0).cpu().numpy().astype(np.float32)
        seq_payload[f"{prefix}_recon_err_step"] = recon_step
        seq_payload[f"{prefix}_r_lptn_de_step"] = phys_steps["r_lptn_de_step"]
        seq_payload[f"{prefix}_r_lptn_nde_step"] = phys_steps["r_lptn_nde_step"]
        seq_payload[f"{prefix}_r_hydro_step"] = phys_steps["r_hydro_step"]
        seq_payload[f"{prefix}_x_scaled"] = x_sc
        seq_payload[f"{prefix}_pump_on"] = grp["pump_on"].to_numpy(dtype=np.float32)
        seq_payload[f"{prefix}_timestamp_step"] = grp["timestamp_step"].to_numpy(dtype=np.int64)
        seq_payload[f"{prefix}_anomaly_label"] = grp["anomaly_label"].to_numpy(dtype=np.int64)
        seq_payload[f"{prefix}_rul_percent"] = grp["rul_percent"].to_numpy(dtype=np.float32)

        # Verificación estricta de finitud
        for k_chk in (f"{prefix}_z_seq", f"{prefix}_recon_err_step", f"{prefix}_r_lptn_de_step",
                      f"{prefix}_r_lptn_nde_step", f"{prefix}_r_hydro_step"):
            arr = seq_payload[k_chk]
            assert np.isfinite(arr).all(), f"NaN/Inf detectado en {split_name}/{k_chk}"

        lbls, cnts = np.unique(seq_payload[f"{prefix}_anomaly_label"], return_counts=True)
        run_summaries[run_name] = {
            "n_steps": int(len(grp)),
            "on_ratio": float(np.mean(seq_payload[f"{prefix}_pump_on"] > 0.5)),
            "label_counts": {int(k): int(v) for k, v in zip(lbls, cnts)},
            "mean_recon_err_on": float(np.mean(recon_step[seq_payload[f"{prefix}_pump_on"] > 0.5]))
            if np.any(seq_payload[f"{prefix}_pump_on"] > 0.5) else 0.0,
            "mean_r_lptn_de": float(np.mean(phys_steps["r_lptn_de_step"])),
            "mean_r_lptn_nde": float(np.mean(phys_steps["r_lptn_nde_step"])),
        }

    # Guardar NPZ
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    win_npz = OUT_DIR / f"phase4_windows_{split_name}.npz"
    seq_npz = OUT_DIR / f"phase4_sequences_{split_name}.npz"

    np.savez_compressed(
        win_npz,
        z_latent=z_win,
        recon_err_per_step=recon_win,
        R_LPTN_DE=r_de_win,
        R_LPTN_NDE=r_nde_win,
        R_hydro=r_hyd_win,
        anomaly_label=lbl_win,
        rul_percent=rul_win,
    )
    np.savez_compressed(seq_npz, n_runs=np.array(len(run_summaries)), **seq_payload)

    assert np.isfinite(z_win).all() and np.isfinite(recon_win).all()
    assert np.isfinite(r_de_win).all() and np.isfinite(r_nde_win).all() and np.isfinite(r_hyd_win).all()

    lbls_w, cnts_w = np.unique(lbl_win, return_counts=True)
    return {
        "n_windows": int(len(z_win)),
        "latent_dim": int(z_win.shape[1]),
        "seq_len": int(recon_win.shape[1]),
        "n_features": int(len(feature_cols)),
        "window_label_counts": {int(k): int(v) for k, v in zip(lbls_w, cnts_w)},
        "window_stats": {
            "recon_err_mean": float(recon_win.mean()),
            "R_LPTN_DE_mean": float(r_de_win.mean()),
            "R_LPTN_NDE_mean": float(r_nde_win.mean()),
            "R_hydro_mean": float(r_hyd_win.mean()),
        },
        "runs": run_summaries,
    }


def main():
    device = torch.device("cpu")
    proc_dir = OE2_DIR / "processed_data"
    scaler_path = proc_dir / "scaler_stats.json"

    ckpt_35f = OE3_DIR / "results_track_b" / "ltc_phys_35f_s42_best.pt"
    ckpt_25f = OE3_DIR / "results_track_b" / "ltc_phys_25f_zeroshot_mb9_s42_best.pt"

    print("=== Sprint 5: Phase 4 (OE-3) Feature Handoff Export ===")
    model_35f, meta_35f = load_frozen_ltcae(ckpt_35f, device)
    model_25f, meta_25f = load_frozen_ltcae(ckpt_25f, device)

    contract = {
        "version": "phase4_handoff_v1.0",
        "dt_nominal_s": 600.0,
        "checkpoints": {
            "synthetic_35f": ckpt_35f.name,
            "real_mb9_25f": ckpt_25f.name,
        },
        "label_taxonomy": {
            "0": "healthy",
            "1": "unbalance_progression (ID)",
            "2": "misalignment_progression (ID)",
            "3": "lube_pressure_drop (ID)",
            "4": "cavitation_cycle (OOD)",
            "5": "compound_unb_lube (OOD)",
            "6": "ood_extreme_stress (OOD)",
        },
        "step_feature_vector_spec": {
            "z_seq": 16,
            "recon_err_step": 1,
            "r_lptn_de_step": 1,
            "r_lptn_nde_step": 1,
            "r_hydro_step": 1,
            "total_handoff_dim": 20,
            "note": "Concatenating z_seq (16) + 4 physics/recon channels = 20-D compact OE-2 representation; x_scaled also saved for ablation.",
        },
        "splits": {},
    }

    synth_splits = [
        ("train", proc_dir / "features_train.parquet"),
        ("val", proc_dir / "features_val.parquet"),
        ("test_ood", proc_dir / "features_test_ood.parquet"),
    ]
    for name, path in synth_splits:
        print(f"  Exporting synthetic split: {name} ...")
        contract["splits"][name] = export_split(
            name, path, scaler_path, model_35f, meta_35f["feature_cols"],
            use_macro_only=False, device=device,
        )

    real_splits = [
        ("mb9_real_d0_36", proc_dir / "features_mb9_real_d0_36.parquet"),
        ("mb9_real_d36_48", proc_dir / "features_mb9_real_d36_48.parquet"),
        ("mb9_real_d48_60", proc_dir / "features_mb9_real_d48_60.parquet"),
    ]
    for name, path in real_splits:
        print(f"  Exporting real MB9 split: {name} ...")
        contract["splits"][name] = export_split(
            name, path, scaler_path, model_25f, meta_25f["feature_cols"],
            use_macro_only=True, device=device,
        )

    contract_path = OE4_DIR / "phase4_handoff_contract.json"
    with open(contract_path, "w", encoding="utf-8") as f:
        json.dump(contract, f, indent=2)

    print(f"\n[OK] Export complete. Contract saved to: {contract_path}")
    for sp_name, sp_info in contract["splits"].items():
        print(
            f"  - {sp_name:16s} | wins={sp_info['n_windows']:4d} | "
            f"recon={sp_info['window_stats']['recon_err_mean']:.4f} | "
            f"R_DE={sp_info['window_stats']['R_LPTN_DE_mean']:.4f} | "
            f"labels={sp_info['window_label_counts']}"
        )


if __name__ == "__main__":
    main()
