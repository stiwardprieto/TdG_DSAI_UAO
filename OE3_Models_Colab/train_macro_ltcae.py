"""
Fase 3 (OE-2) — Entrenamiento Track B: Macro Autoencoders + LTC-AE Regularizado por Física
Compara 5 modelos entrenados ESTRICTAMENTE en operación sana (`healthy_only=True`):
  1. mlp      : Baseline MLP-AE
  2. lstm     : Baseline LSTM-AE
  3. tcn      : Baseline 1D-TCN-AE
  4. ltc_pure : LTC-AE / CfC-AE puramente guiado por datos (lambda_therm = lambda_hydro = 0)
  5. ltc_phys : LTC-AE / CfC-AE regularizado por L_LPTN + L_hydro (warmup 5 épocas + lambda_therm=2.0, lambda_hydro=10.0)

Características clave de rigor SciML:
  - Enmascaramiento estricto `pump_on == 1` en MSE de entrenamiento y puntajes de anomalía.
  - Puntaje compuesto normalizado por Mediana/MAD sobre `val_run00_healthy` con ablación:
    `Recon Only` vs. `Physics Residuals Only` vs. `Normalized Composite`.
  - Modelo dedicado de 25 features (`in_dim=25`, sin zero-padding) evaluado ZERO-SHOT sobre
    Miraflores MB9 real (Días 48-60) para reportar tasa real de falsas alarmas (FAR %).
  - Guardado inmediato de `best_model.pt` y `metrics.json` tras cada (modelo, semilla).

Uso local (smoke test CPU):
    python train_macro_ltcae.py --smoke
Uso completo (Colab GPU):
    python train_macro_ltcae.py --epochs 40 --seeds 42 102 202 --out_dir /content/drive/MyDrive/thesis_results/track_b
"""

import argparse
import json
import os
import sys
import time
from typing import Dict, List, Tuple
import numpy as np
import torch
from torch.utils.data import DataLoader

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OE2_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "OE2_Features_PINN"))
PROC_DIR = os.path.join(OE2_DIR, "processed_data")
for p in (BASE_DIR, OE2_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from physics_loss import HybridPhysicsLoss
from colab_dataset_loader import MacroSequenceDataset
from models.macro_autoencoders import build_macro_ae, unscale_physical_channels


def compute_auroc(y_true: np.ndarray, scores: np.ndarray) -> float:
    """AUROC exacto vía Mann-Whitney U (cero dependencia de sklearn)."""
    pos = scores[y_true == 1]
    neg = scores[y_true == 0]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    # Vectorizado para tamaños moderados
    diff = pos[:, None] - neg[None, :]
    return float(np.mean((diff > 0) + 0.5 * (diff == 0)))


def compute_auprc(y_true: np.ndarray, scores: np.ndarray) -> float:
    order = np.argsort(-scores)
    yt = y_true[order]
    n_pos = int(yt.sum())
    if n_pos == 0:
        return float("nan")
    tp = np.cumsum(yt == 1)
    prec = tp / np.arange(1, len(yt) + 1)
    return float(np.sum(prec[yt == 1]) / n_pos)


def compute_f1_far(y_true: np.ndarray, scores: np.ndarray, threshold: float) -> Tuple[float, float]:
    preds = (scores >= threshold).astype(int)
    tp = int(((preds == 1) & (y_true == 1)).sum())
    fp = int(((preds == 1) & (y_true == 0)).sum())
    fn = int(((preds == 0) & (y_true == 1)).sum())
    tn = int(((preds == 0) & (y_true == 0)).sum())
    f1 = (2.0 * tp) / max(2 * tp + fp + fn, 1)
    far_pct = 100.0 * fp / max(fp + tn, 1)
    return float(f1), float(far_pct)


def masked_recon_mse(x_hat: torch.Tensor, x: torch.Tensor, pump_on: torch.Tensor) -> torch.Tensor:
    """MSE estrictamente enmascarado en pasos `pump_on == 1`."""
    on_m = pump_on.float().unsqueeze(-1)  # [B, L, 1]
    sq = ((x_hat - x) ** 2) * on_m
    denom = (on_m.sum() * x.shape[-1]).clamp(min=1.0)
    return sq.sum() / denom


@torch.no_grad()
def score_dataset(
    model: torch.nn.Module,
    loader: DataLoader,
    scaler_stats: dict,
    feature_cols: List[str],
    device: torch.device,
) -> Dict[str, np.ndarray]:
    model.eval()
    recon_list, r_therm_list, r_hydro_list, lbl_list, active_list = [], [], [], [], []
    eps_key = "eps_orbit_obs"

    for batch in loader:
        x = batch["x_scaled"].to(device)
        on = batch["pump_on"].to(device)
        x_hat, _ = model(x)

        # Error de reconstrucción por ventana (enmascarado ON)
        on_m = on.float().unsqueeze(-1)
        win_recon = (((x_hat - x) ** 2) * on_m).sum(dim=(1, 2)) / (on_m.sum(dim=(1, 2)) * x.shape[-1]).clamp(min=1.0)

        t_de_hat, t_nde_hat, p_kw_hat = unscale_physical_channels(x_hat, scaler_stats, feature_cols)
        b_size = x.shape[0]
        r_th = torch.zeros(b_size, device=device)
        r_hy = torch.zeros(b_size, device=device)
        for i in range(b_size):
            r_de = HybridPhysicsLoss.lptn_thermal_residual(
                t_de_hat[i : i + 1], on[i : i + 1], batch["speed_rpm"][i : i + 1].to(device),
                batch[eps_key][i : i + 1].to(device), batch["lube_oil_inlet_temp_c"][i : i + 1].to(device),
                batch["ambient_temp_c"][i : i + 1].to(device), batch["lube_pressure_psi"][i : i + 1].to(device),
                dt_s=600.0, bearing="de",
            )
            r_nde = HybridPhysicsLoss.lptn_thermal_residual(
                t_nde_hat[i : i + 1], on[i : i + 1], batch["speed_rpm"][i : i + 1].to(device),
                batch[eps_key][i : i + 1].to(device), batch["lube_oil_inlet_temp_c"][i : i + 1].to(device),
                batch["ambient_temp_c"][i : i + 1].to(device), batch["lube_pressure_psi"][i : i + 1].to(device),
                dt_s=600.0, bearing="nde",
            )
            r_th[i] = 0.5 * (r_de + r_nde)
            r_hy[i] = HybridPhysicsLoss.hydraulic_power_residual(
                on[i : i + 1], batch["speed_rpm"][i : i + 1].to(device),
                batch["flow_gpm"][i : i + 1].to(device), p_kw_hat[i : i + 1],
            )

        recon_list.append(win_recon.cpu().numpy())
        r_therm_list.append(r_th.cpu().numpy())
        r_hydro_list.append(r_hy.cpu().numpy())
        lbl_list.append(batch["anomaly_label"].numpy())
        active_list.append((on.float().mean(dim=1) >= 0.5).cpu().numpy())

    return {
        "recon": np.concatenate(recon_list),
        "r_therm": np.concatenate(r_therm_list),
        "r_hydro": np.concatenate(r_hydro_list),
        "labels": np.concatenate(lbl_list),
        "active": np.concatenate(active_list),
    }


def evaluate_with_mad_scores(val_sc: dict, test_sc: dict, mb9_sc: dict = None) -> dict:
    """Calibra normalización Mediana/MAD y umbral (percentil 99) estrictamente en Val sano activo."""
    vh = (val_sc["labels"] == 0) & val_sc["active"]

    def _fit_mad(arr):
        med = float(np.median(arr))
        mad = float(np.median(np.abs(arr - med)))
        return med, max(mad * 1.4826, float(np.std(arr)), 1e-6)

    m_r, s_r = _fit_mad(val_sc["recon"][vh])
    m_t, s_t = _fit_mad(val_sc["r_therm"][vh])
    m_h, s_h = _fit_mad(val_sc["r_hydro"][vh])

    def _scores(sc):
        z_r = (sc["recon"] - m_r) / s_r
        z_p = 0.5 * ((sc["r_therm"] - m_t) / s_t + (sc["r_hydro"] - m_h) / s_h)
        z_c = 0.5 * z_r + 0.5 * z_p
        return {"recon_only": z_r, "physics_only": z_p, "composite": z_c}

    v_modes = _scores(val_sc)
    t_modes = _scores(test_sc)

    out = {"val": {}, "test_ood": {}, "mean_phys_residuals_test": {
        "l_lptn": round(float(np.mean(test_sc["r_therm"][test_sc["active"]])), 5),
        "l_hydro": round(float(np.mean(test_sc["r_hydro"][test_sc["active"]])), 6),
    }}

    for mode in ("recon_only", "physics_only", "composite"):
        thr = float(np.percentile(v_modes[mode][vh], 99.0))
        v_act = val_sc["active"]
        t_act = test_sc["active"]
        y_v = (val_sc["labels"][v_act] > 0).astype(int)
        y_t = (test_sc["labels"][t_act] > 0).astype(int)

        f1_v, far_v = compute_f1_far(y_v, v_modes[mode][v_act], thr)
        f1_t, far_t = compute_f1_far(y_t, t_modes[mode][t_act], thr)
        out["val"][mode] = {
            "auroc": round(compute_auroc(y_v, v_modes[mode][v_act]), 4),
            "auprc": round(compute_auprc(y_v, v_modes[mode][v_act]), 4),
            "f1": round(f1_v, 4),
            "far_pct": round(far_v, 2),
        }
        out["test_ood"][mode] = {
            "auroc": round(compute_auroc(y_t, t_modes[mode][t_act]), 4),
            "auprc": round(compute_auprc(y_t, t_modes[mode][t_act]), 4),
            "f1": round(f1_t, 4),
            "far_pct": round(far_t, 2),
        }
        if mb9_sc is not None:
            m_modes = _scores(mb9_sc)
            m_act = mb9_sc["active"]
            far_mb9 = 100.0 * float(np.mean(m_modes[mode][m_act] >= thr)) if np.any(m_act) else float("nan")
            out.setdefault("zero_shot_mb9_real_far_pct", {})[mode] = round(far_mb9, 2)

    return out


def measure_cpu_latency_ms(model: torch.nn.Module, seq_len: int, in_dim: int) -> float:
    prev_threads = torch.get_num_threads()
    torch.set_num_threads(1)
    model_cpu = model.to("cpu").eval()
    x = torch.randn(1, seq_len, in_dim)
    with torch.no_grad():
        for _ in range(5):
            model_cpu(x)
        t0 = time.perf_counter()
        for _ in range(30):
            model_cpu(x)
        dt_ms = (time.perf_counter() - t0) * 1000.0 / 30.0
    torch.set_num_threads(prev_threads)
    return round(dt_ms, 3)


def train_one_model(
    model_tag: str,
    arch: str,
    use_physics: bool,
    use_macro_only: bool,
    seed: int,
    epochs: int,
    warmup_epochs: int,
    batch_size: int,
    lr: float,
    out_dir: str,
    device: torch.device,
) -> dict:
    torch.manual_seed(seed)
    np.random.seed(seed)

    scaler_p = os.path.join(PROC_DIR, "scaler_stats.json")
    with open(scaler_p, "r", encoding="utf-8") as f:
        scaler_stats = json.load(f)

    ds_train = MacroSequenceDataset(os.path.join(PROC_DIR, "features_train.parquet"), scaler_p, seq_len=36, stride=6, healthy_only=True, use_macro_only=use_macro_only)
    ds_val = MacroSequenceDataset(os.path.join(PROC_DIR, "features_val.parquet"), scaler_p, seq_len=36, stride=6, healthy_only=False, use_macro_only=use_macro_only)
    ds_test = MacroSequenceDataset(os.path.join(PROC_DIR, "features_test_ood.parquet"), scaler_p, seq_len=36, stride=6, healthy_only=False, use_macro_only=use_macro_only)

    mb9_path = os.path.join(PROC_DIR, "features_mb9_real_d48_60.parquet")
    ds_mb9 = MacroSequenceDataset(mb9_path, scaler_p, seq_len=36, stride=6, healthy_only=False, use_macro_only=True) if (use_macro_only and os.path.exists(mb9_path)) else None

    train_loader = DataLoader(ds_train, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(ds_val, batch_size=batch_size, shuffle=False)
    test_loader = DataLoader(ds_test, batch_size=batch_size, shuffle=False)
    mb9_loader = DataLoader(ds_mb9, batch_size=batch_size, shuffle=False) if ds_mb9 is not None else None

    feature_cols = ds_train.feature_cols
    in_dim = len(feature_cols)
    model = build_macro_ae(arch, in_dim=in_dim, hidden_dim=64, latent_dim=16).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    criterion = HybridPhysicsLoss(lambda_mech=0.0, lambda_therm=2.0, lambda_hydro=10.0)

    best_val_loss = float("inf")
    ckpt_path = os.path.join(out_dir, f"{model_tag}_s{seed}_best.pt")
    t0 = time.time()

    for ep in range(1, epochs + 1):
        model.train()
        apply_phys = use_physics and (ep > warmup_epochs)
        for batch in train_loader:
            x = batch["x_scaled"].to(device)
            on = batch["pump_on"].to(device)
            opt.zero_grad()
            x_hat, _ = model(x)
            l_data = masked_recon_mse(x_hat, x, on)

            if apply_phys:
                t_de_hat, t_nde_hat, p_kw_hat = unscale_physical_channels(x_hat, scaler_stats, feature_cols)
                l_de = HybridPhysicsLoss.lptn_thermal_residual(
                    t_de_hat, on, batch["speed_rpm"].to(device), batch["eps_orbit_obs"].to(device),
                    batch["lube_oil_inlet_temp_c"].to(device), batch["ambient_temp_c"].to(device),
                    batch["lube_pressure_psi"].to(device), dt_s=600.0, bearing="de",
                )
                l_nde = HybridPhysicsLoss.lptn_thermal_residual(
                    t_nde_hat, on, batch["speed_rpm"].to(device), batch["eps_orbit_obs"].to(device),
                    batch["lube_oil_inlet_temp_c"].to(device), batch["ambient_temp_c"].to(device),
                    batch["lube_pressure_psi"].to(device), dt_s=600.0, bearing="nde",
                )
                l_hydro = HybridPhysicsLoss.hydraulic_power_residual(
                    on, batch["speed_rpm"].to(device), batch["flow_gpm"].to(device), p_kw_hat,
                )
                loss, _ = criterion(l_data, loss_therm=0.5 * (l_de + l_nde), loss_hydro=l_hydro)
            else:
                loss = l_data

            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()

        # Validación rápida en ventanas sanas de val
        model.eval()
        val_losses = []
        with torch.no_grad():
            for batch in val_loader:
                h_mask = batch["anomaly_label"] == 0
                if not h_mask.any():
                    continue
                x = batch["x_scaled"][h_mask].to(device)
                on = batch["pump_on"][h_mask].to(device)
                x_hat, _ = model(x)
                val_losses.append(float(masked_recon_mse(x_hat, x, on).item()))
        v_loss = float(np.mean(val_losses)) if val_losses else float("inf")
        if v_loss < best_val_loss:
            best_val_loss = v_loss
            torch.save({"model_state": model.state_dict(), "in_dim": in_dim, "arch": arch, "feature_cols": feature_cols}, ckpt_path)

    train_s = time.time() - t0
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    model.load_state_dict(ckpt["model_state"])

    val_sc = score_dataset(model, val_loader, scaler_stats, feature_cols, device)
    test_sc = score_dataset(model, test_loader, scaler_stats, feature_cols, device)
    mb9_sc = score_dataset(model, mb9_loader, scaler_stats, feature_cols, device) if mb9_loader is not None else None
    eval_metrics = evaluate_with_mad_scores(val_sc, test_sc, mb9_sc)
    lat_ms = measure_cpu_latency_ms(model, seq_len=36, in_dim=in_dim)

    return {
        "model_tag": model_tag,
        "arch": arch,
        "use_physics": use_physics,
        "in_dim": in_dim,
        "seed": seed,
        "n_params": int(sum(p.numel() for p in model.parameters())),
        "train_time_s": round(train_s, 2),
        "cpu_latency_ms": lat_ms,
        "best_val_healthy_mse": round(best_val_loss, 5),
        "metrics": eval_metrics,
        "checkpoint": os.path.basename(ckpt_path),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out_dir", type=str, default=os.path.join(BASE_DIR, "results_track_b"))
    ap.add_argument("--epochs", type=int, default=35)
    ap.add_argument("--warmup", type=int, default=5)
    ap.add_argument("--batch_size", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--seeds", type=int, nargs="+", default=[42, 102, 202])
    ap.add_argument("--smoke", action="store_true", help="Fast CPU smoke test (2 epochs, 1 seed)")
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    epochs = 2 if args.smoke else args.epochs
    warmup = 1 if args.smoke else args.warmup
    seeds = [42] if args.smoke else args.seeds

    # (tag, arch, use_physics, use_macro_only)
    plan = [
        ("mlp_35f", "mlp", False, False),
        ("lstm_35f", "lstm", False, False),
        ("tcn_35f", "tcn", False, False),
        ("ltc_pure_35f", "ltc", False, False),
        ("ltc_phys_35f", "ltc", True, False),
        ("ltc_phys_25f_zeroshot_mb9", "ltc", True, True),
    ]
    if args.smoke:
        plan = [
            ("mlp_35f", "mlp", False, False),
            ("ltc_phys_35f", "ltc", True, False),
            ("ltc_phys_25f_zeroshot_mb9", "ltc", True, True),
        ]

    print(f"=== TRACK B MACRO AUTOENCODERS | device={device} | epochs={epochs} | smoke={args.smoke} ===")
    all_res = []
    out_json = os.path.join(args.out_dir, "track_b_metrics.json")

    for tag, arch, use_phys, macro_only in plan:
        for sd in seeds:
            r = train_one_model(tag, arch, use_phys, macro_only, sd, epochs, warmup, args.batch_size, args.lr, args.out_dir, device)
            all_res.append(r)
            t_comp = r["metrics"]["test_ood"]["composite"]
            mb9_info = f" | MB9 Real FAR={r['metrics']['zero_shot_mb9_real_far_pct']['composite']}%" if "zero_shot_mb9_real_far_pct" in r["metrics"] else ""
            print(f"  [{tag:26s}] s={sd} | Test OOD AUROC={t_comp['auroc']:.4f} F1={t_comp['f1']:.4f} FAR={t_comp['far_pct']:.1f}% | lat={r['cpu_latency_ms']:.2f}ms{mb9_info}")
            # Checkpoint inmediato de métricas tras cada (modelo, semilla)
            with open(out_json, "w", encoding="utf-8") as f:
                json.dump(all_res, f, indent=2)

    print(f"\nGuardado Track B en: {out_json}")


if __name__ == "__main__":
    main()
