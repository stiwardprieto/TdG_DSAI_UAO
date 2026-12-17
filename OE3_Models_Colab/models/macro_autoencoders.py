"""
Fase 3 (OE-2) — Track B: Arquitecturas Macro Autoencoder (10-Min Telemetría)
Compara 4 familias:
  - MLPAE   : Baseline no temporal
  - LSTMAE  : Baseline recurrente estándar
  - TCNAE   : Baseline convolucional causal 1D
  - LTCAE   : Autoencoder Líquido de Constante de Tiempo (usa `ncps.torch.CfC` si está
              disponible en Colab, con fallback nativo PyTorch `NativeCfC` 100% equivalente)

Incluye:
  - `unscale_physical_channels`: desescala T_DE, T_NDE (°C) y convierte `shaft_power_hp * 0.7457 -> kW`
  - `extract_phase4_features`: interfaz estándar hacia Fase 4 (OE-3 Clasificador LNN)
    retornando `[z_latent, recon_err_per_step, R_LPTN_DE, R_LPTN_NDE, R_hydro]`.
"""

from typing import Dict, List, Tuple
import torch
import torch.nn as nn

from physics_loss import HybridPhysicsLoss

try:
    from ncps.torch import CfC as NcpsCfC
    HAS_NCPS = True
except ImportError:
    HAS_NCPS = False

HP_TO_KW = 0.745699872


class NativeCfCCell(nn.Module):
    """
    Celda Closed-Form Continuous-time (Hasani et al., 2022) nativa en PyTorch.
    Aproxima la solución analítica de la EDO líquida con constante de tiempo adaptativa:
        h_t = sig(-f(x, h) * dt) * g1(x, h) + (1 - sig(-f(x, h) * dt)) * g2(x, h)
    """

    def __init__(self, in_dim: int, hidden_dim: int):
        super().__init__()
        self.hidden_dim = hidden_dim
        self.backbone = nn.Sequential(
            nn.Linear(in_dim + hidden_dim, hidden_dim),
            nn.SiLU(),
        )
        self.ff1 = nn.Linear(hidden_dim, hidden_dim)
        self.ff2 = nn.Linear(hidden_dim, hidden_dim)
        self.time_a = nn.Linear(hidden_dim, hidden_dim)
        self.time_b = nn.Linear(hidden_dim, hidden_dim)

    def forward(self, x: torch.Tensor, h: torch.Tensor, dt: float = 1.0) -> torch.Tensor:
        z = self.backbone(torch.cat([x, h], dim=-1))
        g1 = torch.tanh(self.ff1(z))
        g2 = torch.tanh(self.ff2(z))
        t_interp = torch.sigmoid(self.time_a(z) * dt + self.time_b(z))
        return g1 * (1.0 - t_interp) + g2 * t_interp


class NativeCfCLayer(nn.Module):
    def __init__(self, in_dim: int, hidden_dim: int):
        super().__init__()
        self.hidden_dim = hidden_dim
        self.cell = NativeCfCCell(in_dim, hidden_dim)

    def forward(self, x: torch.Tensor, dt: float = 1.0) -> Tuple[torch.Tensor, torch.Tensor]:
        # x: [B, L, F]
        b, l, _ = x.shape
        h = torch.zeros(b, self.hidden_dim, device=x.device, dtype=x.dtype)
        outs = []
        for t in range(l):
            h = self.cell(x[:, t, :], h, dt=dt)
            outs.append(h)
        return torch.stack(outs, dim=1), h


class BaseMacroAE(nn.Module):
    def encode(self, x: torch.Tensor) -> torch.Tensor:
        raise NotImplementedError

    def decode(self, z: torch.Tensor, seq_len: int) -> torch.Tensor:
        raise NotImplementedError

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        z = self.encode(x)
        x_hat = self.decode(z, x.shape[1])
        return x_hat, z

    @torch.no_grad()
    def extract_phase4_features(
        self,
        batch: Dict[str, torch.Tensor],
        scaler_stats: dict,
        feature_cols: List[str],
        dt_s: float = 600.0,
    ) -> Dict[str, torch.Tensor]:
        """
        Interfaz estándar de entrega a Fase 4 (OE-3 Clasificador Adaptativo LNN):
        retorna el espacio latente `z_latent`, error de reconstrucción por paso y
        residuos físicos `R_LPTN_DE`, `R_LPTN_NDE`, `R_hydro`.
        """
        x = batch["x_scaled"]
        x_hat, z = self.forward(x)
        on_mask = batch["pump_on"].float()
        recon_err_step = ((x_hat - x) ** 2).mean(dim=-1) * on_mask

        t_de_hat, t_nde_hat, p_kw_hat = unscale_physical_channels(x_hat, scaler_stats, feature_cols)
        eps_key = "eps_orbit_obs" if "eps_orbit_obs" in batch else "eps_orbit_tot"

        b_size = x.shape[0]
        r_de = torch.zeros(b_size, device=x.device)
        r_nde = torch.zeros(b_size, device=x.device)
        r_hyd = torch.zeros(b_size, device=x.device)
        for i in range(b_size):
            r_de[i] = HybridPhysicsLoss.lptn_thermal_residual(
                t_de_hat[i : i + 1], batch["pump_on"][i : i + 1], batch["speed_rpm"][i : i + 1],
                batch[eps_key][i : i + 1], batch["lube_oil_inlet_temp_c"][i : i + 1],
                batch["ambient_temp_c"][i : i + 1], batch["lube_pressure_psi"][i : i + 1],
                dt_s=dt_s, bearing="de",
            )
            r_nde[i] = HybridPhysicsLoss.lptn_thermal_residual(
                t_nde_hat[i : i + 1], batch["pump_on"][i : i + 1], batch["speed_rpm"][i : i + 1],
                batch[eps_key][i : i + 1], batch["lube_oil_inlet_temp_c"][i : i + 1],
                batch["ambient_temp_c"][i : i + 1], batch["lube_pressure_psi"][i : i + 1],
                dt_s=dt_s, bearing="nde",
            )
            r_hyd[i] = HybridPhysicsLoss.hydraulic_power_residual(
                batch["pump_on"][i : i + 1], batch["speed_rpm"][i : i + 1],
                batch["flow_gpm"][i : i + 1], p_kw_hat[i : i + 1],
            )

        return {
            "z_latent": z,
            "recon_err_per_step": recon_err_step,
            "R_LPTN_DE": r_de,
            "R_LPTN_NDE": r_nde,
            "R_hydro": r_hyd,
        }


class MLPAE(BaseMacroAE):
    """Baseline Autoencoder no temporal (paso a paso)."""

    def __init__(self, in_dim: int, hidden_dim: int = 64, latent_dim: int = 16):
        super().__init__()
        self.enc = nn.Sequential(
            nn.Linear(in_dim, hidden_dim), nn.SiLU(),
            nn.Linear(hidden_dim, latent_dim), nn.SiLU(),
        )
        self.dec = nn.Sequential(
            nn.Linear(latent_dim, hidden_dim), nn.SiLU(),
            nn.Linear(hidden_dim, in_dim),
        )

    def encode(self, x: torch.Tensor) -> torch.Tensor:
        return self.enc(x).mean(dim=1)

    def decode(self, z: torch.Tensor, seq_len: int) -> torch.Tensor:
        return self.dec(z).unsqueeze(1).expand(-1, seq_len, -1)

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        z_seq = self.enc(x)
        x_hat = self.dec(z_seq)
        return x_hat, z_seq[:, -1, :]


class LSTMAE(BaseMacroAE):
    """Baseline Autoencoder LSTM."""

    def __init__(self, in_dim: int, hidden_dim: int = 64, latent_dim: int = 16):
        super().__init__()
        self.enc_rnn = nn.LSTM(in_dim, hidden_dim, num_layers=1, batch_first=True)
        self.to_latent = nn.Linear(hidden_dim, latent_dim)
        self.from_latent = nn.Linear(latent_dim, hidden_dim)
        self.dec_rnn = nn.LSTM(hidden_dim, hidden_dim, num_layers=1, batch_first=True)
        self.out_proj = nn.Linear(hidden_dim, in_dim)

    def encode(self, x: torch.Tensor) -> torch.Tensor:
        _, (h_n, _) = self.enc_rnn(x)
        return self.to_latent(h_n[-1])

    def decode(self, z: torch.Tensor, seq_len: int) -> torch.Tensor:
        dec_in = self.from_latent(z).unsqueeze(1).repeat(1, seq_len, 1)
        dec_out, _ = self.dec_rnn(dec_in)
        return self.out_proj(dec_out)


class TCNAE(BaseMacroAE):
    """Baseline Autoencoder Convolucional 1D dilatado."""

    def __init__(self, in_dim: int, hidden_dim: int = 64, latent_dim: int = 16):
        super().__init__()
        self.enc = nn.Sequential(
            nn.Conv1d(in_dim, hidden_dim, kernel_size=3, padding=1),
            nn.SiLU(),
            nn.Conv1d(hidden_dim, hidden_dim, kernel_size=3, padding=2, dilation=2),
            nn.SiLU(),
            nn.Conv1d(hidden_dim, latent_dim, kernel_size=3, padding=4, dilation=4),
            nn.SiLU(),
        )
        self.dec = nn.Sequential(
            nn.Conv1d(latent_dim, hidden_dim, kernel_size=3, padding=2, dilation=2),
            nn.SiLU(),
            nn.Conv1d(hidden_dim, in_dim, kernel_size=3, padding=1),
        )

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        # x: [B, L, F] -> [B, F, L]
        z_seq = self.enc(x.transpose(1, 2))
        x_hat = self.dec(z_seq).transpose(1, 2)
        return x_hat, z_seq[:, :, -1]


class LTCAE(BaseMacroAE):
    """
    Autoencoder Líquido de Constante de Tiempo (LTC-AE / CfC-AE).
    Fusiona series de vibración y temperatura en un espacio latente continuo adaptativo
    regularizable por las leyes físicas LPTN e hidráulicas.
    """

    def __init__(self, in_dim: int, hidden_dim: int = 64, latent_dim: int = 16, prefer_ncps: bool = True):
        super().__init__()
        self.use_ncps = bool(prefer_ncps and HAS_NCPS)
        if self.use_ncps:
            self.enc_cfc = NcpsCfC(in_dim, hidden_dim, batch_first=True)
            self.dec_cfc = NcpsCfC(latent_dim, hidden_dim, batch_first=True)
        else:
            self.enc_cfc = NativeCfCLayer(in_dim, hidden_dim)
            self.dec_cfc = NativeCfCLayer(latent_dim, hidden_dim)
        self.to_latent = nn.Linear(hidden_dim, latent_dim)
        self.out_proj = nn.Linear(hidden_dim, in_dim)

    def encode(self, x: torch.Tensor) -> torch.Tensor:
        out, _ = self.enc_cfc(x)
        return self.to_latent(out[:, -1, :])

    def decode(self, z: torch.Tensor, seq_len: int) -> torch.Tensor:
        z_rep = z.unsqueeze(1).repeat(1, seq_len, 1)
        dec_out, _ = self.dec_cfc(z_rep)
        return self.out_proj(dec_out)

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        out, _ = self.enc_cfc(x)
        z_seq = self.to_latent(out)
        dec_out, _ = self.dec_cfc(z_seq)
        x_hat = self.out_proj(dec_out)
        return x_hat, z_seq[:, -1, :]


def build_macro_ae(arch: str, in_dim: int, hidden_dim: int = 64, latent_dim: int = 16) -> BaseMacroAE:
    arch = arch.lower()
    if arch == "mlp":
        return MLPAE(in_dim, hidden_dim, latent_dim)
    if arch == "lstm":
        return LSTMAE(in_dim, hidden_dim, latent_dim)
    if arch == "tcn":
        return TCNAE(in_dim, hidden_dim, latent_dim)
    if arch in ("ltc", "cfc", "ltc_phys"):
        return LTCAE(in_dim, hidden_dim, latent_dim)
    raise ValueError(f"Arquitectura Macro AE desconocida: {arch}")


def unscale_physical_channels(
    x_recon: torch.Tensor,
    scaler_stats: dict,
    feature_cols: List[str],
) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """
    Desescala los canales físicos lineales predichos por el decodificador:
      - temp_bearing_couple_c (°C)
      - temp_bearing_free_c   (°C)
      - shaft_power_hp * 0.745699872 -> shaft_power_kw (kW)
    """
    idx_de = feature_cols.index("temp_bearing_couple_c")
    idx_nde = feature_cols.index("temp_bearing_free_c")
    idx_hp = feature_cols.index("shaft_power_hp")

    def _unscale(tensor_slice: torch.Tensor, col_name: str) -> torch.Tensor:
        cfg = scaler_stats["features"][col_name]
        val = tensor_slice * cfg["scale"] + cfg["median"]
        if cfg["transform"] == "log1p":
            val = torch.expm1(val.clamp(max=10.0))
        return val

    t_de_c = _unscale(x_recon[:, :, idx_de], "temp_bearing_couple_c")
    t_nde_c = _unscale(x_recon[:, :, idx_nde], "temp_bearing_free_c")
    p_hp = _unscale(x_recon[:, :, idx_hp], "shaft_power_hp")
    p_kw = p_hp * HP_TO_KW
    return t_de_c, t_nde_c, p_kw
