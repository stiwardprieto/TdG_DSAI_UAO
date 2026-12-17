"""
Fase 2 (OE-2): Cargadores PyTorch Listos para Google Colab (v2.2 — Auditado PIML)
Correcciones PIML aplicadas:
  1. `MicroPINNDataset`:
     - Sub-ventanas CONTIGUAS (`window_points` consecutivos a 2.560 Hz completos -> cero aliasing).
     - Entrega forzamiento AC consistente (`fx_dyn_n`, `fy_dyn_n`) alineado con `x_meas_m` / `x_dyn_m`
       y coordenadas adimensionales (`tau`, `x_hat_dyn`, `x_hat_meas`).
     - Lectura segura para `DataLoader(num_workers > 0)` (sin compartir handles `NpzFile`).
  2. `MacroSequenceDataset`:
     - Aplica `log1p`, `zero_when_off`, `pump_on` en {0,1} y `clip(-10, 10)` desde `scaler_stats.json`.
     - Soporta `use_macro_only=True` para validación zero-shot sobre Miraflores MB9 real (Días 48-60).
     - Expone `eps_orbit_obs` (observable en planta real) además de `eps_orbit_tot`.
"""

import json
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
import torch
from torch.utils.data import Dataset

from physics_loss import CLEARANCE_RADIAL_M, GRAVITY, ROTOR_MASS, SPEED_NOMINAL_RAD_S


class MicroPINNDataset(Dataset):
    """Dataset PyTorch worker-safe de sub-ventanas contiguas a 2.560 Hz para Micro-PINN."""

    def __init__(
        self,
        npz_paths: List[str],
        window_points: Optional[int] = 512,  # 512 pts @ 2560 Hz = 0.2 s contiguos (~13 ciclos 1X)
        random_crop: bool = False,
    ):
        self.index: List[Tuple[str, int]] = []
        self.window_points = window_points
        self.random_crop = bool(random_crop)

        for p in npz_paths:
            with np.load(p) as npz:
                steps = sorted(
                    {int(k.split("_")[1]) for k in npz.files if k.startswith("step_") and k.endswith("_x_dyn_m")}
                )
            for st in steps:
                self.index.append((p, st))

    def __len__(self) -> int:
        return len(self.index)

    def __getitem__(self, idx: int) -> Dict[str, torch.Tensor]:
        path, st = self.index[idx]
        with np.load(path) as npz:
            t = npz[f"step_{st}_time"]
            x_dyn = npz[f"step_{st}_x_dyn_m"]
            y_dyn = npz[f"step_{st}_y_dyn_m"]
            x_m = npz[f"step_{st}_x_m"]
            y_m = npz[f"step_{st}_y_m"]
            x_meas = npz[f"step_{st}_x_meas_m"]
            y_meas = npz[f"step_{st}_y_meas_m"]
            vx = npz[f"step_{st}_vx"]
            vy = npz[f"step_{st}_vy"]
            ax = npz[f"step_{st}_ax"]
            ay = npz[f"step_{st}_ay"]
            fx = npz[f"step_{st}_fx_n"]
            fy = npz[f"step_{st}_fy_n"]
            meta = npz[f"step_{st}_meta"]

        n = len(t)
        if self.window_points is not None and self.window_points < n:
            start = int(np.random.randint(0, n - self.window_points + 1)) if self.random_crop else 0
            sl = slice(start, start + self.window_points)
            t, x_dyn, y_dyn = t[sl], x_dyn[sl], y_dyn[sl]
            x_m, y_m, x_meas, y_meas = x_m[sl], y_m[sl], x_meas[sl], y_meas[sl]
            vx, vy, ax, ay, fx, fy = vx[sl], vy[sl], ax[sl], ay[sl], fx[sl], fy[sl]

        # Forzamiento AC puro consistente con x_dyn_m y x_meas_m (remueve +f_radial_n y -m*g)
        f_radial_n = float(meta[9])
        fx_dyn = fx - f_radial_n
        fy_dyn = fy + (ROTOR_MASS * GRAVITY)

        # Coordenadas adimensionales O(1) para autograd PINN estable
        tau = t * SPEED_NOMINAL_RAD_S
        x_hat_dyn = x_dyn / CLEARANCE_RADIAL_M
        y_hat_dyn = y_dyn / CLEARANCE_RADIAL_M
        x_hat_meas = x_meas / CLEARANCE_RADIAL_M
        y_hat_meas = y_meas / CLEARANCE_RADIAL_M

        return {
            "time": torch.tensor(t, dtype=torch.float32),
            "tau": torch.tensor(tau, dtype=torch.float32),
            "x_dyn_m": torch.tensor(x_dyn, dtype=torch.float32),
            "y_dyn_m": torch.tensor(y_dyn, dtype=torch.float32),
            "x_m": torch.tensor(x_m, dtype=torch.float32),
            "y_m": torch.tensor(y_m, dtype=torch.float32),
            "x_meas_m": torch.tensor(x_meas, dtype=torch.float32),
            "y_meas_m": torch.tensor(y_meas, dtype=torch.float32),
            "x_hat_dyn": torch.tensor(x_hat_dyn, dtype=torch.float32),
            "y_hat_dyn": torch.tensor(y_hat_dyn, dtype=torch.float32),
            "x_hat_meas": torch.tensor(x_hat_meas, dtype=torch.float32),
            "y_hat_meas": torch.tensor(y_hat_meas, dtype=torch.float32),
            "vx": torch.tensor(vx, dtype=torch.float32),
            "vy": torch.tensor(vy, dtype=torch.float32),
            "ax": torch.tensor(ax, dtype=torch.float32),
            "ay": torch.tensor(ay, dtype=torch.float32),
            "fx_n": torch.tensor(fx, dtype=torch.float32),
            "fy_n": torch.tensor(fy, dtype=torch.float32),
            "fx_dyn_n": torch.tensor(fx_dyn, dtype=torch.float32),
            "fy_dyn_n": torch.tensor(fy_dyn, dtype=torch.float32),
            "meta": torch.tensor(meta, dtype=torch.float32),
        }


class MacroSequenceDataset(Dataset):
    """
    Dataset PyTorch de secuencias macro [seq_len, F] para LTC-AE / LNN / Baselines.
    Aplica escalado robusto estable (log1p, zero_when_off, clip[-10,10]) y respeta fronteras por corrida.
    """

    def __init__(
        self,
        table_path: str,
        scaler_json_path: str,
        seq_len: int = 36,
        stride: int = 6,
        healthy_only: bool = False,
        use_macro_only: bool = False,
    ):
        self.seq_len = int(seq_len)
        df = pd.read_parquet(table_path) if table_path.endswith(".parquet") else pd.read_csv(table_path)
        if healthy_only:
            df = df[df["anomaly_label"] == 0].copy()

        with open(scaler_json_path, "r", encoding="utf-8") as f:
            stats = json.load(f)

        self.feature_cols = stats["macro_observable_cols"] if use_macro_only else list(stats["features"].keys())
        clip_lo, clip_hi = stats.get("clip_range", [-10.0, 10.0])

        self.windows: List[Tuple[np.ndarray, Dict[str, np.ndarray], int, float]] = []
        phys_cols = [
            "pump_on", "speed_rpm", "flow_gpm", "shaft_power_kw",
            "eps_orbit_tot", "eps_orbit_obs", "lube_pressure_psi",
            "lube_oil_inlet_temp_c", "ambient_temp_c",
            "temp_bearing_couple_c", "temp_bearing_free_c",
        ]

        for _, grp in df.groupby("run_name", sort=False):
            grp = grp.sort_values("timestamp_step").reset_index(drop=True)
            on_mask = grp["pump_on"].to_numpy(dtype=np.float32) > 0.5
            n = len(grp)
            x_scaled = np.zeros((n, len(self.feature_cols)), dtype=np.float32)

            for j, col in enumerate(self.feature_cols):
                cfg = stats["features"][col]
                arr = grp[col].to_numpy(dtype=np.float64)
                if cfg["transform"] == "identity":
                    x_scaled[:, j] = arr.astype(np.float32)
                    continue
                if cfg["transform"] == "log1p":
                    arr = np.log1p(np.maximum(0.0, arr))
                scaled = (arr - cfg["median"]) / cfg["scale"]
                if cfg["zero_when_off"]:
                    scaled = np.where(on_mask, scaled, 0.0)
                x_scaled[:, j] = np.clip(scaled, clip_lo, clip_hi).astype(np.float32)

            phys_dict = {c: grp[c].to_numpy(dtype=np.float32) for c in phys_cols if c in grp.columns}
            labels = grp["anomaly_label"].to_numpy(dtype=np.int64)
            ruls = grp["rul_percent"].to_numpy(dtype=np.float32)

            for i in range(0, n - self.seq_len + 1, stride):
                k = i + self.seq_len
                p_slice = {c: arr[i:k] for c, arr in phys_dict.items()}
                self.windows.append((x_scaled[i:k], p_slice, int(labels[k - 1]), float(ruls[k - 1])))

    def __len__(self) -> int:
        return len(self.windows)

    def __getitem__(self, idx: int) -> Dict[str, torch.Tensor]:
        x_sc, p_sl, lbl, rul = self.windows[idx]
        item = {
            "x_scaled": torch.tensor(x_sc, dtype=torch.float32),
            "anomaly_label": torch.tensor(lbl, dtype=torch.long),
            "rul_percent": torch.tensor(rul, dtype=torch.float32),
        }
        for k, v in p_sl.items():
            item[k] = torch.tensor(v, dtype=torch.float32)
        return item
