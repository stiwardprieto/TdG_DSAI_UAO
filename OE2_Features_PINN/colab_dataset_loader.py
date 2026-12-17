"""
Fase 2 (OE-2): Cargadores PyTorch Listos para Google Colab (Fase 3 PINN + LTC-AE)
Provee:
  1. `MicroPINNDataset`: carga ráfagas de 2.560 Hz (.npz) con verdad física, señal ruidosa
     de sonda Bently y vector `meta` (omega, kx, ky, cx, cy, ...).
  2. `MacroSequenceDataset`: genera ventanas causales deslizantes [seq_len, n_features]
     por corrida independiente (nunca cruza fronteras entre corridas) usando el RobustScaler
     ajustado exclusivamente en `train` (`scaler_stats.json`).
"""

import json
import os
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
import torch
from torch.utils.data import Dataset


class MicroPINNDataset(Dataset):
    """Dataset PyTorch de ráfagas de alta frecuencia (2.560 Hz) para entrenamiento PINN."""

    def __init__(self, npz_paths: List[str], subsample_points: Optional[int] = None):
        self.index: List[Tuple[str, int]] = []
        self.subsample_points = subsample_points
        self._cache: Dict[str, np.lib.npyio.NpzFile] = {}

        for p in npz_paths:
            npz = np.load(p)
            steps = sorted(
                {int(k.split("_")[1]) for k in npz.files if k.startswith("step_") and k.endswith("_x_dyn_m")}
            )
            for st in steps:
                self.index.append((p, st))

    def _get_npz(self, path: str):
        if path not in self._cache:
            self._cache[path] = np.load(path)
        return self._cache[path]

    def __len__(self) -> int:
        return len(self.index)

    def __getitem__(self, idx: int) -> Dict[str, torch.Tensor]:
        path, st = self.index[idx]
        npz = self._get_npz(path)

        t = npz[f"step_{st}_time"]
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

        if self.subsample_points is not None and self.subsample_points < len(t):
            sel = np.linspace(0, len(t) - 1, self.subsample_points, dtype=int)
            t, x_m, y_m = t[sel], x_m[sel], y_m[sel]
            x_meas, y_meas = x_meas[sel], y_meas[sel]
            vx, vy, ax, ay = vx[sel], vy[sel], ax[sel], ay[sel]
            fx, fy = fx[sel], fy[sel]

        return {
            "time": torch.tensor(t, dtype=torch.float32),
            "x_m": torch.tensor(x_m, dtype=torch.float32),
            "y_m": torch.tensor(y_m, dtype=torch.float32),
            "x_meas_m": torch.tensor(x_meas, dtype=torch.float32),
            "y_meas_m": torch.tensor(y_meas, dtype=torch.float32),
            "vx": torch.tensor(vx, dtype=torch.float32),
            "vy": torch.tensor(vy, dtype=torch.float32),
            "ax": torch.tensor(ax, dtype=torch.float32),
            "ay": torch.tensor(ay, dtype=torch.float32),
            "fx_n": torch.tensor(fx, dtype=torch.float32),
            "fy_n": torch.tensor(fy, dtype=torch.float32),
            "meta": torch.tensor(meta, dtype=torch.float32),
        }


class MacroSequenceDataset(Dataset):
    """
    Dataset PyTorch de secuencias macro [seq_len, F] para LTC-AE / LNN / Baselines.
    Respeta estrictamente fronteras entre corridas (`run_name`) y entrega tanto features
    escaladas como variables físicas crudas para evaluar `lptn_thermal_residual` y `hydraulic_power_residual`.
    """

    def __init__(
        self,
        table_path: str,
        scaler_json_path: str,
        seq_len: int = 36,       # 36 pasos * 10 min = 6 horas de contexto continuo
        stride: int = 6,
    ):
        self.seq_len = int(seq_len)
        df = pd.read_parquet(table_path) if table_path.endswith(".parquet") else pd.read_csv(table_path)

        with open(scaler_json_path, "r", encoding="utf-8") as f:
            stats = json.load(f)

        self.feature_cols = list(stats["features"].keys())
        medians = np.array([stats["features"][c]["median"] for c in self.feature_cols], dtype=np.float32)
        scales = np.array([stats["features"][c]["scale"] for c in self.feature_cols], dtype=np.float32)

        self.windows: List[Tuple[np.ndarray, Dict[str, np.ndarray], int, float]] = []
        phys_cols = [
            "pump_on", "speed_rpm", "flow_gpm", "shaft_power_kw",
            "eps_orbit_tot", "lube_pressure_psi", "lube_oil_inlet_temp_c",
            "ambient_temp_c", "temp_bearing_couple_c", "temp_bearing_free_c",
        ]

        for _, grp in df.groupby("run_name", sort=False):
            grp = grp.sort_values("timestamp_step").reset_index(drop=True)
            x_raw = grp[self.feature_cols].to_numpy(dtype=np.float32)
            x_scaled = (x_raw - medians) / scales
            phys_dict = {c: grp[c].to_numpy(dtype=np.float32) for c in phys_cols}
            labels = grp["anomaly_label"].to_numpy(dtype=np.int64)
            ruls = grp["rul_percent"].to_numpy(dtype=np.float32)

            n = len(grp)
            for i in range(0, n - self.seq_len + 1, stride):
                j = i + self.seq_len
                p_slice = {c: arr[i:j] for c, arr in phys_dict.items()}
                self.windows.append((x_scaled[i:j], p_slice, int(labels[j - 1]), float(ruls[j - 1])))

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
