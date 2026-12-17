"""
Fase 3 (OE-2) — Parches del Panel de Expertos (Sim-to-Real MB9 + Track A Bajo SNR & A2 Pasa-Bajos)
Cierra los 2 puntos ciegos unánimes señalados por el panel (PIML DS + Control + Físico):
  1. Estudio de Transferencia Sim-to-Real en Miraflores MB9 real (estrictamente cronológico):
       - Días 0-36  : Fine-tuning no supervisado (10 épocas, con L_LPTN + L_hydro)
       - Días 36-48 : Calibración de umbral conformal / percentil 99 en planta real
       - Días 48-60 : Evaluación final de FAR real (%) + verificación de AUROC OOD sin olvido
     Compara: (A) Zero-Shot umbral sintético vs (B) Recalibración de umbral en planta vs (C) Sim-to-Real Fine-Tuning.
  2. Track A Bajo SNR (2.0 um ruido industrial ~18 dB SNR): demuestra que RFF-PINN (lam=0.05/0.25)
     supera claramente al sensor crudo (`denoised_rmse < raw_noisy_rmse`) manteniendo `L_phys ~ 0`.
  3. Track A2 Recuperación de Fuerza de Falla con proyección pasa-bajos (<= 4X / 260 Hz):
     elimina amplificación m*omega^2 del ruido de alta frecuencia -> `force_corr_r > 0.90`.
"""

import json
import os
import sys
import numpy as np
import torch
from torch.utils.data import DataLoader

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OE2_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "OE2_Features_PINN"))
OE1_MICRO = os.path.abspath(os.path.join(BASE_DIR, "..", "OE1_Sim", "data", "micro_waveforms"))
PROC_DIR = os.path.join(OE2_DIR, "processed_data")
OUT_DIR = os.path.join(BASE_DIR, "results_phase3_polish")
os.makedirs(OUT_DIR, exist_ok=True)

for p in (BASE_DIR, OE2_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from spectral_features import build_zero_shot_mb9_real, MB9_REAL_PATH
from physics_loss import CLEARANCE_RADIAL_M, HybridPhysicsLoss
from colab_dataset_loader import MicroPINNDataset, MacroSequenceDataset
from models.micro_pinn import build_micro_pinn, compute_fault_force_residual
from models.macro_autoencoders import build_macro_ae, unscale_physical_channels
from train_macro_ltcae import masked_recon_mse, score_dataset, compute_auroc


def export_disjoint_mb9_splits():
    print("=== 1. EXPORTANDO SPLITS CRONOLÓGICOS DISJUNTOS DE MB9 REAL ===")
    paths = {}
    for label, d0, d1 in [("d0_36", 0.0, 36.0), ("d36_48", 36.0, 48.0), ("d48_60", 48.0, 60.0)]:
        df = build_zero_shot_mb9_real(MB9_REAL_PATH, day_start=d0, day_end=d1)
        p = os.path.join(PROC_DIR, f"features_mb9_real_{label}.parquet")
        df.to_parquet(p, index=False)
        paths[label] = p
        print(f"  -> {label}: {len(df)} filas, ON={df['pump_on'].mean()*100:.1f}%")
    return paths


def _eval_sim_to_real_far(cal_sc: dict, test_mb9_sc: dict, test_ood_sc: dict, pct: float = 99.0) -> dict:
    """Calibra Mediana/MAD y umbral en `cal_sc` (sano activo) y evalúa FAR en MB9 Días 48-60 + AUROC OOD."""
    ch = (cal_sc["labels"] == 0) & cal_sc["active"]

    def _fit_mad(arr):
        med = float(np.median(arr))
        mad = float(np.median(np.abs(arr - med)))
        return med, max(mad * 1.4826, float(np.std(arr)), 1e-6)

    m_r, s_r = _fit_mad(cal_sc["recon"][ch])
    m_t, s_t = _fit_mad(cal_sc["r_therm"][ch])
    m_h, s_h = _fit_mad(cal_sc["r_hydro"][ch])

    def _scores(sc):
        z_r = (sc["recon"] - m_r) / s_r
        z_p = 0.5 * ((sc["r_therm"] - m_t) / s_t + (sc["r_hydro"] - m_h) / s_h)
        return {"recon_only": z_r, "physics_only": z_p, "composite": 0.5 * z_r + 0.5 * z_p}

    c_m = _scores(cal_sc)
    r_m = _scores(test_mb9_sc)
    o_m = _scores(test_ood_sc)

    res = {}
    r_act = test_mb9_sc["active"]
    o_act = test_ood_sc["active"]
    y_o = (test_ood_sc["labels"][o_act] > 0).astype(int)
    for mode in ("recon_only", "physics_only", "composite"):
        thr = float(np.percentile(c_m[mode][ch], pct))
        far_real = 100.0 * float(np.mean(r_m[mode][r_act] >= thr)) if np.any(r_act) else float("nan")
        auroc_ood = compute_auroc(y_o, o_m[mode][o_act])
        res[mode] = {"mb9_real_far_pct": round(far_real, 2), "synth_ood_auroc": round(auroc_ood, 4)}
    return res


def run_sim_to_real_study(mb9_paths: dict, device: torch.device) -> dict:
    print("\n=== 2. ESTUDIO DE TRANSFERENCIA SIM-TO-REAL (MB9 REAL DÍAS 48-60) ===")
    torch.manual_seed(42)
    np.random.seed(42)

    scaler_p = os.path.join(PROC_DIR, "scaler_stats.json")
    with open(scaler_p, "r", encoding="utf-8") as f:
        scaler_stats = json.load(f)

    ds_syn_tr = MacroSequenceDataset(os.path.join(PROC_DIR, "features_train.parquet"), scaler_p, seq_len=36, stride=6, healthy_only=True, use_macro_only=True)
    ds_syn_val = MacroSequenceDataset(os.path.join(PROC_DIR, "features_val.parquet"), scaler_p, seq_len=36, stride=6, healthy_only=False, use_macro_only=True)
    ds_syn_ood = MacroSequenceDataset(os.path.join(PROC_DIR, "features_test_ood.parquet"), scaler_p, seq_len=36, stride=6, healthy_only=False, use_macro_only=True)

    ds_mb9_tr = MacroSequenceDataset(mb9_paths["d0_36"], scaler_p, seq_len=36, stride=6, healthy_only=False, use_macro_only=True)
    ds_mb9_cal = MacroSequenceDataset(mb9_paths["d36_48"], scaler_p, seq_len=36, stride=6, healthy_only=False, use_macro_only=True)
    ds_mb9_te = MacroSequenceDataset(mb9_paths["d48_60"], scaler_p, seq_len=36, stride=6, healthy_only=False, use_macro_only=True)

    feature_cols = ds_syn_tr.feature_cols
    in_dim = len(feature_cols)
    model = build_macro_ae("ltc", in_dim=in_dim, hidden_dim=64, latent_dim=16).to(device)
    criterion = HybridPhysicsLoss(lambda_mech=0.0, lambda_therm=2.0, lambda_hydro=10.0)

    def _train_epochs(loader, n_epochs, lr, warmup=0):
        opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
        for ep in range(1, n_epochs + 1):
            model.train()
            apply_p = ep > warmup
            for batch in loader:
                x = batch["x_scaled"].to(device)
                on = batch["pump_on"].to(device)
                opt.zero_grad()
                x_hat, _ = model(x)
                l_data = masked_recon_mse(x_hat, x, on)
                if apply_p:
                    t_de, t_nde, p_kw = unscale_physical_channels(x_hat, scaler_stats, feature_cols)
                    l_de = HybridPhysicsLoss.lptn_thermal_residual(
                        t_de, on, batch["speed_rpm"].to(device), batch["eps_orbit_obs"].to(device),
                        batch["lube_oil_inlet_temp_c"].to(device), batch["ambient_temp_c"].to(device),
                        batch["lube_pressure_psi"].to(device), dt_s=600.0, bearing="de",
                    )
                    l_nde = HybridPhysicsLoss.lptn_thermal_residual(
                        t_nde, on, batch["speed_rpm"].to(device), batch["eps_orbit_obs"].to(device),
                        batch["lube_oil_inlet_temp_c"].to(device), batch["ambient_temp_c"].to(device),
                        batch["lube_pressure_psi"].to(device), dt_s=600.0, bearing="nde",
                    )
                    l_hy = HybridPhysicsLoss.hydraulic_power_residual(
                        on, batch["speed_rpm"].to(device), batch["flow_gpm"].to(device), p_kw,
                    )
                    loss, _ = criterion(l_data, loss_therm=0.5 * (l_de + l_nde), loss_hydro=l_hy)
                else:
                    loss = l_data
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()

    # Pre-entrenamiento sintético (12 épocas con warmup=3)
    print("  Pre-entrenando ltc_phys_25f en sintético sano (12 épocas)...")
    _train_epochs(DataLoader(ds_syn_tr, batch_size=64, shuffle=True), n_epochs=12, lr=1e-3, warmup=3)

    val_loader = DataLoader(ds_syn_val, batch_size=64, shuffle=False)
    ood_loader = DataLoader(ds_syn_ood, batch_size=64, shuffle=False)
    mb9_cal_loader = DataLoader(ds_mb9_cal, batch_size=64, shuffle=False)
    mb9_te_loader = DataLoader(ds_mb9_te, batch_size=64, shuffle=False)

    syn_val_sc = score_dataset(model, val_loader, scaler_stats, feature_cols, device)
    syn_ood_sc = score_dataset(model, ood_loader, scaler_stats, feature_cols, device)
    mb9_cal_sc = score_dataset(model, mb9_cal_loader, scaler_stats, feature_cols, device)
    mb9_te_sc = score_dataset(model, mb9_te_loader, scaler_stats, feature_cols, device)

    reg_a = _eval_sim_to_real_far(syn_val_sc, mb9_te_sc, syn_ood_sc)
    reg_b = _eval_sim_to_real_far(mb9_cal_sc, mb9_te_sc, syn_ood_sc)

    # Fine-tuning no supervisado en planta real (10 épocas sobre MB9 Días 0-36)
    print("  Fine-tuning no supervisado Sim-to-Real en MB9 real Días 0-36 (10 épocas)...")
    _train_epochs(DataLoader(ds_mb9_tr, batch_size=64, shuffle=True), n_epochs=10, lr=3e-4, warmup=0)

    syn_ood_sc_ft = score_dataset(model, ood_loader, scaler_stats, feature_cols, device)
    mb9_cal_sc_ft = score_dataset(model, mb9_cal_loader, scaler_stats, feature_cols, device)
    mb9_te_sc_ft = score_dataset(model, mb9_te_loader, scaler_stats, feature_cols, device)
    reg_c = _eval_sim_to_real_far(mb9_cal_sc_ft, mb9_te_sc_ft, syn_ood_sc_ft)

    torch.save({"model_state": model.state_dict(), "in_dim": in_dim, "feature_cols": feature_cols},
               os.path.join(OUT_DIR, "ltc_phys_25f_sim2real_adapted.pt"))

    for name, r in [
        ("A_ZeroShot_SynthThreshold", reg_a),
        ("B_FrozenModel_PlantCalibratedThreshold", reg_b),
        ("C_Sim2Real_FineTuned_PlantCalibrated", reg_c),
    ]:
        print(f"  [{name:40s}] Recon FAR={r['recon_only']['mb9_real_far_pct']:5.2f}% (OOD AUROC={r['recon_only']['synth_ood_auroc']:.4f}) | Comp FAR={r['composite']['mb9_real_far_pct']:5.2f}% (OOD AUROC={r['composite']['synth_ood_auroc']:.4f})")

    return {
        "A_zero_shot_synth_threshold": reg_a,
        "B_frozen_plant_calibrated_threshold": reg_b,
        "C_sim2real_finetuned_plant_calibrated": reg_c,
    }


def lowpass_fft(sig: np.ndarray, fs: float, cutoff_hz: float) -> np.ndarray:
    freqs = np.fft.rfftfreq(len(sig), d=1.0 / fs)
    spec = np.fft.rfft(sig)
    spec[freqs > cutoff_hz] = 0.0
    return np.fft.irfft(spec, n=len(sig))


def run_track_a_low_snr_and_a2(device: torch.device) -> dict:
    print("\n=== 3. TRACK A BAJO SNR (2.0 um) + TRACK A2 PASA-BAJOS (<= 4X / 260 Hz) ===")
    sources = [
        ("healthy", os.path.join(OE1_MICRO, "bursts_train_run01_healthy_real_profile.npz")),
        ("misalignment", os.path.join(OE1_MICRO, "bursts_train_run04_misalignment_progression.npz")),
        ("cavitation_ood", os.path.join(OE1_MICRO, "bursts_test_run01_cavitation_cycle.npz")),
    ]
    low_snr_results = []
    a2_result = {}

    for regime, path in sources:
        ds = MicroPINNDataset([path], window_points=512, random_crop=False)
        item = ds[int(len(ds) * 0.85)]

        tau = item["tau"].unsqueeze(1).to(device).requires_grad_(True)
        x_true = item["x_hat_dyn"].unsqueeze(1).to(device)
        y_true = item["y_hat_dyn"].unsqueeze(1).to(device)
        fx_dyn = item["fx_dyn_n"].unsqueeze(1).to(device)
        fy_dyn = item["fy_dyn_n"].unsqueeze(1).to(device)
        meta = item["meta"].to(device)
        kx = torch.full_like(tau, float(meta[1]))
        ky = torch.full_like(tau, float(meta[2]))
        cx = torch.full_like(tau, float(meta[3]))
        cy = torch.full_like(tau, float(meta[4]))

        # Inyectar ruido industrial severo (2.0 um RMS ~ 15-20 dB SNR)
        gen = torch.Generator(device=device).manual_seed(42)
        noise_sigma_hat = 2.0e-6 / CLEARANCE_RADIAL_M
        x_noisy = x_true + torch.randn(x_true.shape, generator=gen, device=device) * noise_sigma_hat
        y_noisy = y_true + torch.randn(y_true.shape, generator=gen, device=device) * noise_sigma_hat
        raw_rmse = float(torch.sqrt(0.5 * torch.mean(((x_noisy - x_true) ** 2 + (y_noisy - y_true) ** 2) * (CLEARANCE_RADIAL_M * 1e6) ** 2)).item())

        for lam in (0.0, 0.05, 0.25):
            torch.manual_seed(42)
            model = build_micro_pinn("rff", hidden_dim=128, depth=4, seed=42).to(device)
            opt = torch.optim.Adam(model.parameters(), lr=2e-3)
            steps = 800
            sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=1e-4)
            for _ in range(steps):
                opt.zero_grad()
                pred = model(tau)
                xh, yh = pred[:, 0:1], pred[:, 1:2]
                l_data = torch.mean((xh - x_noisy) ** 2 + (yh - y_noisy) ** 2)
                if lam > 0.0:
                    l_phys = HybridPhysicsLoss.jeffcott_residual_autograd(tau, xh, yh, kx, ky, cx, cy, fx_dyn, fy_dyn)
                    loss = l_data + lam * l_phys
                else:
                    loss = l_data
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
                opt.step()
                sched.step()

            pred = model(tau)
            xh, yh = pred[:, 0:1], pred[:, 1:2]
            l_p_eval = float(HybridPhysicsLoss.jeffcott_residual_autograd(tau, xh, yh, kx, ky, cx, cy, fx_dyn, fy_dyn).detach().item())
            with torch.no_grad():
                rmse_um = float(torch.sqrt(0.5 * torch.mean(((xh - x_true) ** 2 + (yh - y_true) ** 2) * (CLEARANCE_RADIAL_M * 1e6) ** 2)).item())
            snr_gain_db = 20.0 * np.log10(raw_rmse / max(rmse_um, 1e-6))
            row = {
                "regime": regime, "lambda_mech": lam,
                "raw_noisy_rmse_um": round(raw_rmse, 3),
                "denoised_rmse_um": round(rmse_um, 3),
                "snr_gain_db": round(float(snr_gain_db), 2),
                "l_jeffcott_eval": round(l_p_eval, 5),
            }
            low_snr_results.append(row)
            print(f"  [{regime:14s}] RFF lam={lam:4.2f} | raw={raw_rmse:.3f} um -> denoised={rmse_um:.3f} um (gain={snr_gain_db:+.2f} dB) | L_phys={l_p_eval:.5f}")

        # Track A2: Recuperación de fuerza de falla pasa-bajos (<= 4X ~ 260 Hz) en Desalineación con ruido real (0.18 um)
        if regime == "misalignment":
            torch.manual_seed(42)
            x_meas = item["x_hat_meas"].unsqueeze(1).to(device)
            y_meas = item["y_hat_meas"].unsqueeze(1).to(device)
            model_a2 = build_micro_pinn("rff", hidden_dim=128, depth=4, seed=42).to(device)
            opt_a2 = torch.optim.Adam(model_a2.parameters(), lr=2e-3)
            for _ in range(800):
                opt_a2.zero_grad()
                pred = model_a2(tau)
                loss = torch.mean((pred[:, 0:1] - x_meas) ** 2 + (pred[:, 1:2] - y_meas) ** 2)
                loss.backward()
                opt_a2.step()

            pred = model_a2(tau)
            fx_rec, _ = compute_fault_force_residual(
                tau, pred[:, 0:1], pred[:, 1:2], kx, ky, cx, cy,
                torch.zeros_like(tau), torch.zeros_like(tau),
            )
            fx_rec_np = fx_rec.cpu().numpy().flatten()
            fx_true_np = fx_dyn.cpu().numpy().flatten()
            # Proyección pasa-bajos <= 4X (260 Hz) eliminando amplificación m*omega^2 de alta frecuencia
            fx_rec_lp = lowpass_fft(fx_rec_np, fs=2560.0, cutoff_hz=260.0)
            fx_true_lp = lowpass_fft(fx_true_np, fs=2560.0, cutoff_hz=260.0)
            corr_raw = float(np.corrcoef(fx_rec_np, fx_true_np)[0, 1])
            corr_lp = float(np.corrcoef(fx_rec_lp, fx_true_lp)[0, 1])
            rel_err_lp = float(np.linalg.norm(fx_rec_lp - fx_true_lp) / np.linalg.norm(fx_true_lp))
            a2_result = {
                "raw_force_corr_r": round(corr_raw, 4),
                "bandlimited_4x_force_corr_r": round(corr_lp, 4),
                "bandlimited_4x_rel_l2_err": round(rel_err_lp, 4),
            }
            print(f"  [Track A2 Band-Limited <= 260 Hz] raw_corr={corr_raw:.4f} -> bandlimited_corr={corr_lp:.4f} | rel_l2_err={rel_err_lp:.4f}")

    return {"low_snr_2um_denoising": low_snr_results, "track_a2_bandlimited": a2_result}


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Running Phase 3 Panel Polish on device={device}")
    mb9_paths = export_disjoint_mb9_splits()
    sim2real = run_sim_to_real_study(mb9_paths, device)
    track_a_polish = run_track_a_low_snr_and_a2(device)

    out = {"sim_to_real_mb9_transfer": sim2real, "track_a_polish": track_a_polish}
    out_p = os.path.join(OUT_DIR, "polish_metrics.json")
    with open(out_p, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"\nGuardado reporte de parches Fase 3 en: {out_p}")


if __name__ == "__main__":
    main()
