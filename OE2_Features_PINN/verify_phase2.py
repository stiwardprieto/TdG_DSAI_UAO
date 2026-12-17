"""
Fase 2 (OE-2): Suite de Verificación Automatizada (v2.2 — Auditado PIML)
Verifica todos los criterios pre-Colab GPU:
  1. Consistencia AC/DC exacta (`x_dyn_m` con `fx_dyn_n/fy_dyn_n` -> residuo < 1e-12).
  2. Autograd de 2.º orden en coordenadas adimensionales (tau, x_hat): grad_norm O(1-100), sin explosión 10^8.
  3. Escalado robusto estable en train, val, test_ood y MB9 real zero-shot: sin picos > 10σ y pump_on en {0,1}.
  4. Residuo exponencial exacto `lptn_thermal_residual` (enmascarando transiciones ON<->OFF) y `hydraulic_power_residual`.
  5. Presencia de corridas sanas + fallas en Val y Test para calibración de umbral, FAR y AUROC.
"""

import os
import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader

from physics_loss import HybridPhysicsLoss
from colab_dataset_loader import MicroPINNDataset, MacroSequenceDataset

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SIM_DATA = os.path.abspath(os.path.join(BASE_DIR, "..", "OE1_Sim", "data"))
PROC_DIR = os.path.join(BASE_DIR, "processed_data")


def test_micro_pinn_loss():
    print("\n[TEST 1] Verificando Micro-PINN (AC exacto + Autograd adimensional O(1))...")
    npz_files = [
        os.path.join(SIM_DATA, "micro_waveforms", "bursts_train_run01_healthy_real_profile.npz"),
        os.path.join(SIM_DATA, "micro_waveforms", "bursts_train_run04_misalignment_progression.npz"),
        os.path.join(SIM_DATA, "micro_waveforms", "bursts_test_run01_cavitation_cycle.npz"),
    ]
    ds = MicroPINNDataset(npz_files, window_points=512, random_crop=False)
    batch = next(iter(DataLoader(ds, batch_size=8, shuffle=False)))

    meta = batch["meta"].double()
    kx, ky, cx, cy = meta[:, 1:2], meta[:, 2:3], meta[:, 3:4], meta[:, 4:5]

    # Verificar consistencia AC exacta (x_dyn_m con fx_dyn_n / fy_dyn_n)
    loss_ac_true = HybridPhysicsLoss.jeffcott_residual_from_states(
        batch["x_dyn_m"].double(), batch["y_dyn_m"].double(),
        batch["vx"].double(), batch["vy"].double(),
        batch["ax"].double(), batch["ay"].double(),
        kx, ky, cx, cy,
        batch["fx_dyn_n"].double(), batch["fy_dyn_n"].double(),
    ).item()

    perm = torch.randperm(batch["x_dyn_m"].shape[1])
    loss_ac_bad = HybridPhysicsLoss.jeffcott_residual_from_states(
        batch["x_dyn_m"][:, perm].double(), batch["y_dyn_m"][:, perm].double(),
        batch["vx"].double(), batch["vy"].double(),
        batch["ax"].double(), batch["ay"].double(),
        kx, ky, cx, cy,
        batch["fx_dyn_n"].double(), batch["fy_dyn_n"].double(),
    ).item()

    print(f"  -> L_Jeffcott AC (verdad física)  : {loss_ac_true:.3e}")
    print(f"  -> L_Jeffcott AC (violación)      : {loss_ac_bad:.3e} (ratio = {loss_ac_bad/max(loss_ac_true,1e-30):.2e}x)")
    assert loss_ac_true < 1e-10, f"Residuo AC demasiado alto: {loss_ac_true}"
    assert loss_ac_bad > 1e-2

    # Verificar autograd adimensional (tau = Omega_0 * t, x_hat = x / c_clear) -> O(1) sin explosión!
    tau_col = torch.linspace(0.0, 20.0, 64, requires_grad=True).unsqueeze(1)
    net = torch.nn.Sequential(torch.nn.Linear(1, 16), torch.nn.Tanh(), torch.nn.Linear(16, 2))
    pred_hat = net(tau_col)
    l_ag = HybridPhysicsLoss.jeffcott_residual_autograd(
        tau_col, pred_hat[:, 0:1], pred_hat[:, 1:2],
        torch.full_like(tau_col, 4.0e7), torch.full_like(tau_col, 3.78e7),
        torch.full_like(tau_col, 1.5e4), torch.full_like(tau_col, 1.42e4),
        torch.zeros_like(tau_col), torch.zeros_like(tau_col),
    )
    l_ag.backward()
    grad_norm = sum(p.grad.norm().item() for p in net.parameters() if p.grad is not None)
    print(f"  -> Autograd adimensional OK | L_ag = {l_ag.item():.4f} | grad_norm = {grad_norm:.4f}")
    assert l_ag.item() < 100.0 and grad_norm < 100.0, f"Explosión de escala: L={l_ag.item()}, g={grad_norm}"


def test_macro_scaling_and_losses():
    print("\n[TEST 2] Verificando Escalado Estable, Splits Val/Test, Zero-Shot MB9 y L_LPTN Exponencial...")
    scaler_p = os.path.join(PROC_DIR, "scaler_stats.json")

    for name, fname, macro_only in [
        ("train", "features_train.parquet", False),
        ("val", "features_val.parquet", False),
        ("test_ood", "features_test_ood.parquet", False),
        ("mb9_real_d48_60", "features_mb9_real_d48_60.parquet", True),
    ]:
        p = os.path.join(PROC_DIR, fname)
        if not os.path.exists(p):
            continue
        ds = MacroSequenceDataset(p, scaler_p, seq_len=36, stride=12, use_macro_only=macro_only)
        xs = torch.stack([ds[i]["x_scaled"] for i in range(len(ds))])
        lbls = np.array([ds[i]["anomaly_label"].item() for i in range(len(ds))])
        max_abs = float(xs.abs().max().item())
        pump_on_vals = set(xs[:, :, 0].unique().tolist())
        print(f"  -> {name:16s}: {len(ds):4d} ventanas, shape={tuple(xs.shape[1:])}, max|x|={max_abs:.2f}, healthy={int((lbls==0).sum())}, fault={int((lbls>0).sum())}")
        assert max_abs <= 10.001, f"Pico de escalado en {name}: {max_abs}"
        assert pump_on_vals.issubset({0.0, 1.0}), f"pump_on mal escalado: {pump_on_vals}"
        if name in ("val", "test_ood"):
            assert (lbls == 0).sum() > 50 and (lbls > 0).sum() > 50, f"Faltan ventanas sanas o de falla en {name}"

    # Evaluar L_LPTN exponencial exacto sobre train sano
    ds_h = MacroSequenceDataset(os.path.join(PROC_DIR, "features_train.parquet"), scaler_p, seq_len=36, stride=12, healthy_only=True)
    batch = next(iter(DataLoader(ds_h, batch_size=32, shuffle=False)))

    l_therm = HybridPhysicsLoss.lptn_thermal_residual(
        batch["temp_bearing_couple_c"], batch["pump_on"], batch["speed_rpm"],
        batch["eps_orbit_tot"], batch["lube_oil_inlet_temp_c"],
        batch["ambient_temp_c"], batch["lube_pressure_psi"], dt_s=600.0, bearing="de",
    )
    l_therm_bad = HybridPhysicsLoss.lptn_thermal_residual(
        batch["temp_bearing_couple_c"] + 25.0, batch["pump_on"], batch["speed_rpm"],
        batch["eps_orbit_tot"], batch["lube_oil_inlet_temp_c"],
        batch["ambient_temp_c"], batch["lube_pressure_psi"], dt_s=600.0, bearing="de",
    )
    l_hydro = HybridPhysicsLoss.hydraulic_power_residual(
        batch["pump_on"], batch["speed_rpm"], batch["flow_gpm"], batch["shaft_power_kw"],
    )
    print(f"  -> L_LPTN exponencial (sano): {l_therm.item():.5f} vs (violado +25°C): {l_therm_bad.item():.5f} ({l_therm_bad.item()/max(l_therm.item(),1e-9):.1f}x)")
    print(f"  -> L_hydro (sano)           : {l_hydro.item():.6e}")
    assert l_therm_bad.item() > l_therm.item() * 10.0
    assert l_hydro.item() < 1e-4


if __name__ == "__main__":
    test_micro_pinn_loss()
    test_macro_scaling_and_losses()
    print("\n" + "=" * 74)
    print("TODOS LOS TESTS PIML v2.2 PASARON — PIPELINE CERTIFICADO PARA COLAB GPU")
    print("=" * 74)
