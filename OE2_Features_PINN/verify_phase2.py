"""
Fase 2 (OE-2): Suite de Verificación Automatizada
Verifica antes de pasar a Google Colab (Fase 3):
  1. `HybridPhysicsLoss` (Jeffcott micro): residuo adimensional < 1e-8 en ráfagas reales
     de v2.1 (Sano, Desalineación y Cavitación Severa) y salto > 1e3x al perturbar/barajar.
  2. `jeffcott_residual_autograd`: compatibilidad de grafo diferenciable con `torch.autograd.grad`.
  3. `lptn_thermal_residual` y `hydraulic_power_residual` sobre lotes de `MacroSequenceDataset`.
  4. Separabilidad estadística del residuo 2X normalizado por torque (Sano CAT vs Desalineación)
     y de la banda espectral de cavitación (400-1050 Hz).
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
    print("\n[TEST 1] Verificando HybridPhysicsLoss (Micro Jeffcott 2D)...")
    npz_files = [
        os.path.join(SIM_DATA, "micro_waveforms", "bursts_train_run01_healthy_real_profile.npz"),
        os.path.join(SIM_DATA, "micro_waveforms", "bursts_train_run04_misalignment_progression.npz"),
        os.path.join(SIM_DATA, "micro_waveforms", "bursts_test_run01_cavitation_cycle.npz"),
    ]
    ds = MicroPINNDataset(npz_files)
    loader = DataLoader(ds, batch_size=8, shuffle=False)
    batch = next(iter(loader))

    # Evaluar en float64 para verificar precisión exacta de la física (< 1e-8)
    meta = batch["meta"].double()
    kx = meta[:, 1:2]
    ky = meta[:, 2:3]
    cx = meta[:, 3:4]
    cy = meta[:, 4:5]

    loss_true = HybridPhysicsLoss.jeffcott_residual_from_states(
        batch["x_m"].double(), batch["y_m"].double(),
        batch["vx"].double(), batch["vy"].double(),
        batch["ax"].double(), batch["ay"].double(),
        kx, ky, cx, cy,
        batch["fx_n"].double(), batch["fy_n"].double(),
    ).item()

    # Trayectoria violada físicamente (desplazamiento barajado)
    perm = torch.randperm(batch["x_m"].shape[1])
    loss_bad = HybridPhysicsLoss.jeffcott_residual_from_states(
        batch["x_m"][:, perm].double(), batch["y_m"][:, perm].double(),
        batch["vx"].double(), batch["vy"].double(),
        batch["ax"].double(), batch["ay"].double(),
        kx, ky, cx, cy,
        batch["fx_n"].double(), batch["fy_n"].double(),
    ).item()

    ratio = loss_bad / max(loss_true, 1e-30)
    print(f"  -> L_Jeffcott (verdad física v2.1) : {loss_true:.3e}")
    print(f"  -> L_Jeffcott (violación física)   : {loss_bad:.3e} (ratio = {ratio:.2e}x)")
    assert loss_true < 1e-8, f"Residuo Jeffcott demasiado alto: {loss_true}"
    assert loss_bad > 1e-2, f"Residuo en violación física demasiado bajo: {loss_bad}"

    # Verificar autograd de 2do orden en una mini-red PINN dummy
    t_col = torch.linspace(0.0, 0.1, 64, requires_grad=True).unsqueeze(1)
    net = torch.nn.Sequential(torch.nn.Linear(1, 16), torch.nn.Tanh(), torch.nn.Linear(16, 2))
    pred = net(t_col)
    l_ag = HybridPhysicsLoss.jeffcott_residual_autograd(
        t_col, pred[:, 0:1], pred[:, 1:2],
        torch.full_like(t_col, 4.0e7), torch.full_like(t_col, 3.78e7),
        torch.full_like(t_col, 1.5e4), torch.full_like(t_col, 1.42e4),
        torch.zeros_like(t_col), torch.zeros_like(t_col),
    )
    l_ag.backward()
    grad_norm = sum(p.grad.norm().item() for p in net.parameters() if p.grad is not None)
    print(f"  -> Autograd 2.º orden OK | L_ag = {l_ag.item():.4f} | grad_norm = {grad_norm:.4f}")
    assert np.isfinite(grad_norm) and grad_norm > 0.0


def test_macro_loaders_and_losses():
    print("\n[TEST 2] Verificando MacroSequenceDataset + L_LPTN + L_hydro...")
    p_train = os.path.join(PROC_DIR, "features_train.parquet")
    if not os.path.exists(p_train):
        p_train = os.path.join(PROC_DIR, "features_train.csv")
    scaler_p = os.path.join(PROC_DIR, "scaler_stats.json")

    ds = MacroSequenceDataset(p_train, scaler_p, seq_len=36, stride=12)
    loader = DataLoader(ds, batch_size=16, shuffle=True)
    batch = next(iter(loader))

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

    criterion = HybridPhysicsLoss(lambda_mech=1.0, lambda_therm=0.5, lambda_hydro=0.25, dynamic_balance=True)
    total, brk = criterion(torch.tensor(0.1), loss_mech=torch.tensor(1e-4), loss_therm=l_therm, loss_hydro=l_hydro)

    print(f"  -> Macro windows: {len(ds)} | batch x_scaled: {tuple(batch['x_scaled'].shape)}")
    print(f"  -> L_LPTN (verdad física) : {l_therm.item():.5f} vs (violada +25°C): {l_therm_bad.item():.5f}")
    print(f"  -> L_hydro (verdad física): {l_hydro.item():.6f}")
    print(f"  -> HybridPhysicsLoss breakdown: {brk}")
    assert l_therm_bad.item() > l_therm.item() * 5.0, "L_LPTN no penalizó adecuadamente la violación térmica"
    assert l_hydro.item() < 1e-4, f"L_hydro demasiado alto en verdad física: {l_hydro.item()}"


def test_feature_separability():
    print("\n[TEST 3] Verificando separabilidad espectral (Residuo 2X CAT & Banda Cavitación)...")
    frames = []
    for sp in ("train", "val", "test_ood"):
        p = os.path.join(PROC_DIR, f"features_{sp}.parquet")
        frames.append(pd.read_parquet(p) if os.path.exists(p) else pd.read_csv(p.replace(".parquet", ".csv")))
    df = pd.concat(frames, ignore_index=True)
    on = df[df["pump_on"] == 1]

    med_2x_h = float(on[on["anomaly_label"] == 0]["spec_2x_residual_um"].median())
    med_2x_m = float(on[on["anomaly_label"] == 2]["spec_2x_residual_um"].median())
    med_cav_h = float(on[on["anomaly_label"] == 0]["spec_cav_band_um"].median())
    med_cav_c = float(on[on["anomaly_label"] == 4]["spec_cav_band_um"].median())

    print(f"  -> Residuo 2X mediana : Sano (CAT) = {med_2x_h:.3f} um | Desalineación = {med_2x_m:.3f} um")
    print(f"  -> Banda Cav. mediana : Sano = {med_cav_h:.3f} um | Cavitación OOD = {med_cav_c:.3f} um")
    assert med_2x_m > med_2x_h + 10.0, "Separación insuficiente en residuo 2X"
    assert med_cav_c > med_cav_h * 1.25, "Separación insuficiente en banda de cavitación"


if __name__ == "__main__":
    test_micro_pinn_loss()
    test_macro_loaders_and_losses()
    test_feature_separability()
    print("\n" + "=" * 72)
    print("TODOS LOS TESTS DE FASE 2 PASARON EXITOSAMENTE — LISTO PARA COLAB (FASE 3)")
    print("=" * 72)
