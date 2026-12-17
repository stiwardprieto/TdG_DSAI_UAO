"""
Fase 3 (OE-2) — Entrenamiento Track A: Micro-PINN (2.560 Hz)
Ejecuta:
  - Track A1: Ablación de Sesgo Espectral (Tanh vs. RFF vs. SIREN) y Ablación Física
    (lambda_mech in {0.0, 0.05, 0.25, 1.0}) en denoising de ráfagas ruidosas `x_hat_meas`.
  - Track A2: Identificación Inversa Bien Planteada:
      (i) Recuperación de fuerza de falla no modelada F_fault(tau) en Desalineación 2X y Cavitación.
      (ii) Estimación escalar de rigidez alpha_k en ráfaga sana.

Uso local (smoke test CPU):
    python train_micro_pinn.py --smoke
Uso completo (Colab GPU):
    python train_micro_pinn.py --steps 2500 --out_dir /content/drive/MyDrive/thesis_results/track_a
"""

import argparse
import json
import os
import sys
import time
import numpy as np
import torch

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OE2_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "OE2_Features_PINN"))
OE1_DATA = os.path.abspath(os.path.join(BASE_DIR, "..", "OE1_Sim", "data", "micro_waveforms"))
for p in (BASE_DIR, OE2_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from physics_loss import CLEARANCE_RADIAL_M, HybridPhysicsLoss
from colab_dataset_loader import MicroPINNDataset
from models.micro_pinn import build_micro_pinn, compute_fault_force_residual


def select_stratified_bursts(micro_dir: str, per_regime: int = 4):
    """Selecciona ráfagas estratificadas de Sano, Desalineación 2X y Cavitación OOD."""
    sources = [
        ("healthy", os.path.join(micro_dir, "bursts_train_run01_healthy_real_profile.npz")),
        ("misalignment", os.path.join(micro_dir, "bursts_train_run04_misalignment_progression.npz")),
        ("cavitation_ood", os.path.join(micro_dir, "bursts_test_run01_cavitation_cycle.npz")),
    ]
    selected = []
    for label, path in sources:
        ds = MicroPINNDataset([path], window_points=512, random_crop=False)
        # Tomar ráfagas del último tercio (donde la falla está plenamente desarrollada)
        n = len(ds)
        idxs = np.linspace(int(n * 0.65), n - 1, per_regime, dtype=int)
        for i in idxs:
            item = ds[int(i)]
            item["regime"] = label
            item["burst_idx"] = int(i)
            selected.append(item)
    return selected


def train_single_burst(
    item: dict,
    arch: str,
    lambda_mech: float,
    steps: int,
    lr: float,
    seed: int,
    device: torch.device,
) -> dict:
    torch.manual_seed(seed)
    np.random.seed(seed)

    tau = item["tau"].unsqueeze(1).to(device).requires_grad_(True)
    x_meas = item["x_hat_meas"].unsqueeze(1).to(device)
    y_meas = item["y_hat_meas"].unsqueeze(1).to(device)
    x_true = item["x_hat_dyn"].unsqueeze(1).to(device)
    y_true = item["y_hat_dyn"].unsqueeze(1).to(device)
    fx_dyn = item["fx_dyn_n"].unsqueeze(1).to(device)
    fy_dyn = item["fy_dyn_n"].unsqueeze(1).to(device)

    meta = item["meta"].to(device)
    kx = torch.full_like(tau, float(meta[1]))
    ky = torch.full_like(tau, float(meta[2]))
    cx = torch.full_like(tau, float(meta[3]))
    cy = torch.full_like(tau, float(meta[4]))

    tau_max = float(tau.detach().max().item())
    model = build_micro_pinn(arch, hidden_dim=128, depth=4, tau_max=tau_max, seed=seed).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=lr * 0.05)

    t0 = time.time()
    last_l_data, last_l_phys = 0.0, 0.0
    for _ in range(steps):
        opt.zero_grad()
        pred = model(tau)
        xh, yh = pred[:, 0:1], pred[:, 1:2]
        l_data = torch.mean((xh - x_meas) ** 2 + (yh - y_meas) ** 2)

        if lambda_mech > 0.0:
            l_phys = HybridPhysicsLoss.jeffcott_residual_autograd(tau, xh, yh, kx, ky, cx, cy, fx_dyn, fy_dyn)
            loss = l_data + lambda_mech * l_phys
        else:
            l_phys = torch.tensor(0.0, device=device)
            loss = l_data

        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
        opt.step()
        sched.step()
        last_l_data = float(l_data.detach().item())
        last_l_phys = float(l_phys.detach().item())

    elapsed = time.time() - t0

    # Evaluación final (denoising RMSE en um + residuo físico real)
    pred = model(tau)
    xh, yh = pred[:, 0:1], pred[:, 1:2]
    l_phys_eval = float(
        HybridPhysicsLoss.jeffcott_residual_autograd(tau, xh, yh, kx, ky, cx, cy, fx_dyn, fy_dyn).detach().item()
    )
    with torch.no_grad():
        err_x_um = (xh - x_true) * (CLEARANCE_RADIAL_M * 1e6)
        err_y_um = (yh - y_true) * (CLEARANCE_RADIAL_M * 1e6)
        rmse_um = float(torch.sqrt(0.5 * torch.mean(err_x_um ** 2 + err_y_um ** 2)).item())
        noisy_rmse_um = float(
            torch.sqrt(0.5 * torch.mean(((x_meas - x_true) ** 2 + (y_meas - y_true) ** 2) * (CLEARANCE_RADIAL_M * 1e6) ** 2)).item()
        )

    return {
        "regime": item["regime"],
        "burst_idx": item["burst_idx"],
        "arch": arch,
        "lambda_mech": lambda_mech,
        "seed": seed,
        "denoised_rmse_um": round(rmse_um, 4),
        "raw_noisy_rmse_um": round(noisy_rmse_um, 4),
        "l_data": round(last_l_data, 6),
        "l_jeffcott_eval": round(l_phys_eval, 6),
        "elapsed_s": round(elapsed, 2),
        "n_params": int(sum(p.numel() for p in model.parameters())),
    }


def run_track_a2_inverse_id(item_mis: dict, steps: int, device: torch.device) -> dict:
    """
    Track A2: Recuperación bien planteada del residuo de fuerza de falla F_fault(tau)
    usando RFF-PINN entrenada solo con datos ruidosos + parámetros sanos nominales.
    """
    tau = item_mis["tau"].unsqueeze(1).to(device).requires_grad_(True)
    x_meas = item_mis["x_hat_meas"].unsqueeze(1).to(device)
    y_meas = item_mis["y_hat_meas"].unsqueeze(1).to(device)
    meta = item_mis["meta"].to(device)
    kx0 = torch.full_like(tau, float(meta[1]))
    ky0 = torch.full_like(tau, float(meta[2]))
    cx0 = torch.full_like(tau, float(meta[3]))
    cy0 = torch.full_like(tau, float(meta[4]))

    model = build_micro_pinn("rff", hidden_dim=128, depth=4, seed=42).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=2e-3)
    for _ in range(steps):
        opt.zero_grad()
        pred = model(tau)
        loss = torch.mean((pred[:, 0:1] - x_meas) ** 2 + (pred[:, 1:2] - y_meas) ** 2)
        loss.backward()
        opt.step()

    pred = model(tau)
    # Fuerza sana conocida = 0 para extraer fuerza total AC recuperada vs fx_dyn real
    fx_rec, fy_rec = compute_fault_force_residual(
        tau, pred[:, 0:1], pred[:, 1:2], kx0, ky0, cx0, cy0,
        torch.zeros_like(tau), torch.zeros_like(tau),
    )
    fx_true = item_mis["fx_dyn_n"].unsqueeze(1).to(device)
    corr = float(torch.corrcoef(torch.cat([fx_rec.flatten(), fx_true.flatten()]).view(2, -1))[0, 1].item())
    rel_err = float((torch.norm(fx_rec - fx_true) / torch.norm(fx_true).clamp(min=1.0)).item())
    return {
        "task": "inverse_fault_force_recovery_misalignment",
        "force_corr_r": round(corr, 4),
        "force_rel_l2_err": round(rel_err, 4),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--micro_dir", type=str, default=OE1_DATA)
    ap.add_argument("--out_dir", type=str, default=os.path.join(BASE_DIR, "results_track_a"))
    ap.add_argument("--steps", type=int, default=2000)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--per_regime", type=int, default=4)
    ap.add_argument("--smoke", action="store_true", help="Fast CPU smoke test (1 burst/regime, 25 steps)")
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"=== TRACK A MICRO-PINN | device={device} | smoke={args.smoke} ===")

    per_reg = 1 if args.smoke else args.per_regime
    steps = 25 if args.smoke else args.steps
    archs = ["tanh", "rff", "siren"]
    lambdas = [0.0, 0.25] if args.smoke else [0.0, 0.05, 0.25, 1.0]
    seeds = [42] if args.smoke else [42, 102]

    bursts = select_stratified_bursts(args.micro_dir, per_regime=per_reg)
    results = []
    out_json = os.path.join(args.out_dir, "track_a_metrics.json")

    for arch in archs:
        for lam in lambdas:
            for sd in seeds:
                for item in bursts:
                    r = train_single_burst(item, arch, lam, steps, args.lr, sd, device)
                    results.append(r)
                    print(f"  [{r['regime']:14s}] {arch:5s} lam={lam:4.2f} s={sd} | RMSE={r['denoised_rmse_um']:.3f} um (raw {r['raw_noisy_rmse_um']:.3f}) | L_phys={r['l_jeffcott_eval']:.4f}")
            # Checkpoint inmediato tras cada (arch, lambda)
            with open(out_json, "w", encoding="utf-8") as f:
                json.dump({"track_a1": results}, f, indent=2)

    mis_burst = next(b for b in bursts if b["regime"] == "misalignment")
    a2 = run_track_a2_inverse_id(mis_burst, steps=steps, device=device)
    print(f"\n  [Track A2 Inverse ID] {a2}")

    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({"track_a1": results, "track_a2": a2}, f, indent=2)
    print(f"\nGuardado Track A en: {out_json}")


if __name__ == "__main__":
    main()
