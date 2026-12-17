"""
Fase 3 (OE-2) — Track A: Arquitecturas Micro-PINN para Rotodinámica 2D (2.560 Hz)
Incluye:
  - TanhPINN: MLP estándar con activación Tanh (baseline de sesgo espectral)
  - FourierFeaturePINN: Random Fourier Features multiescala + anclas armónicas {1, 2, 6} en espacio tau
  - SIRENPINN: Red sinusoidal (Sitzmann et al., 2020) con normalización interna tau -> [-1, 1]
  - Utilidades Track A2: recuperación bien planteada del residuo de fuerza de falla F_fault(tau)
"""

import math
import torch
import torch.nn as nn

from physics_loss import F_REF_N, ROTOR_MASS, SPEED_NOMINAL_RAD_S


class TanhPINN(nn.Module):
    """Baseline MLP Tanh operando en coordenadas adimensionales tau -> (x_hat, y_hat)."""

    def __init__(self, hidden_dim: int = 128, depth: int = 4, tau_max: float = 80.0):
        super().__init__()
        self.tau_max = float(tau_max)
        layers = [nn.Linear(1, hidden_dim), nn.Tanh()]
        for _ in range(depth - 1):
            layers.extend([nn.Linear(hidden_dim, hidden_dim), nn.Tanh()])
        layers.append(nn.Linear(hidden_dim, 2))
        self.net = nn.Sequential(*layers)

    def forward(self, tau: torch.Tensor) -> torch.Tensor:
        tau_norm = 2.0 * (tau / self.tau_max) - 1.0
        return self.net(tau_norm)


class FourierFeaturePINN(nn.Module):
    """
    PINN con Random Fourier Features multiescala + anclas armónicas físicas {1, 2, 6}
    en espacio tau = Omega_0 * t (1X = 1.0, 2X = 2.0, 6X BPF = 6.0, cavitación = 6.7..16.0).
    """

    def __init__(
        self,
        hidden_dim: int = 128,
        depth: int = 4,
        num_low_freqs: int = 24,
        num_high_freqs: int = 32,
        sigma_low: float = 2.0,
        sigma_high: float = 10.0,
        seed: int = 42,
    ):
        super().__init__()
        gen = torch.Generator().manual_seed(seed)
        anchors = torch.tensor([1.0, 2.0, 3.0, 6.0], dtype=torch.float32)
        low_f = torch.abs(torch.randn(num_low_freqs, generator=gen)) * sigma_low
        high_f = torch.abs(torch.randn(num_high_freqs, generator=gen)) * sigma_high
        freqs = torch.cat([anchors, low_f, high_f], dim=0).unsqueeze(0)  # [1, M]
        self.register_buffer("B", freqs)

        in_dim = 2 * freqs.shape[1]
        layers = [nn.Linear(in_dim, hidden_dim), nn.Tanh()]
        for _ in range(depth - 1):
            layers.extend([nn.Linear(hidden_dim, hidden_dim), nn.Tanh()])
        layers.append(nn.Linear(hidden_dim, 2))
        self.net = nn.Sequential(*layers)

    def forward(self, tau: torch.Tensor) -> torch.Tensor:
        # tau: [N, 1] -> embedding [N, 2*M]
        proj = tau * self.B
        emb = torch.cat([torch.sin(proj), torch.cos(proj)], dim=-1)
        return self.net(emb)


class _SineLayer(nn.Module):
    def __init__(self, in_features: int, out_features: int, omega_0: float = 30.0, is_first: bool = False):
        super().__init__()
        self.omega_0 = float(omega_0)
        self.is_first = bool(is_first)
        self.linear = nn.Linear(in_features, out_features)
        self._init_weights()

    def _init_weights(self):
        with torch.no_grad():
            in_f = self.linear.in_features
            if self.is_first:
                bound = 1.0 / in_f
            else:
                bound = math.sqrt(6.0 / in_f) / self.omega_0
            self.linear.weight.uniform_(-bound, bound)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return torch.sin(self.omega_0 * self.linear(x))


class SIRENPINN(nn.Module):
    """
    SIREN (Sinusoidal Representation Network) con normalización interna tau -> [-1, 1]
    para estabilidad de autograd de 2.º orden sobre ventanas de 0.2 s (tau in [0, 80]).
    """

    def __init__(self, hidden_dim: int = 128, depth: int = 4, omega_0: float = 30.0, tau_max: float = 80.0):
        super().__init__()
        self.tau_max = float(tau_max)
        layers = [_SineLayer(1, hidden_dim, omega_0=omega_0, is_first=True)]
        for _ in range(depth - 1):
            layers.append(_SineLayer(hidden_dim, hidden_dim, omega_0=omega_0, is_first=False))
        final_lin = nn.Linear(hidden_dim, 2)
        with torch.no_grad():
            bound = math.sqrt(6.0 / hidden_dim) / omega_0
            final_lin.weight.uniform_(-bound, bound)
        layers.append(final_lin)
        self.net = nn.Sequential(*layers)

    def forward(self, tau: torch.Tensor) -> torch.Tensor:
        tau_norm = 2.0 * (tau / self.tau_max) - 1.0
        return self.net(tau_norm)


def build_micro_pinn(arch: str, hidden_dim: int = 128, depth: int = 4,
                     tau_max: float = 80.0, seed: int = 42) -> nn.Module:
    arch = arch.lower()
    if arch == "tanh":
        return TanhPINN(hidden_dim=hidden_dim, depth=depth, tau_max=tau_max)
    if arch == "rff":
        return FourierFeaturePINN(hidden_dim=hidden_dim, depth=depth, seed=seed)
    if arch == "siren":
        return SIRENPINN(hidden_dim=hidden_dim, depth=depth, omega_0=30.0, tau_max=tau_max)
    raise ValueError(f"Arquitectura Micro-PINN desconocida: {arch}")


def compute_fault_force_residual(
    tau: torch.Tensor,
    x_hat: torch.Tensor,
    y_hat: torch.Tensor,
    kx0: torch.Tensor,
    ky0: torch.Tensor,
    cx0: torch.Tensor,
    cy0: torch.Tensor,
    fx_healthy_n: torch.Tensor,
    fy_healthy_n: torch.Tensor,
):
    """
    Track A2 (Identificación Inversa Bien Planteada):
    Fijando parámetros sanos nominales (kx0, ky0, cx0, cy0) y forzamiento sano (1X+CAT2X+BPF),
    recupera la fuerza de falla no modelada F_fault(tau) en Newtons vía autograd exacto.
    """
    ones = torch.ones_like(x_hat)
    dx = torch.autograd.grad(x_hat, tau, grad_outputs=ones, create_graph=True, retain_graph=True)[0]
    dy = torch.autograd.grad(y_hat, tau, grad_outputs=ones, create_graph=True, retain_graph=True)[0]
    d2x = torch.autograd.grad(dx, tau, grad_outputs=ones, create_graph=False, retain_graph=True)[0]
    d2y = torch.autograd.grad(dy, tau, grad_outputs=ones, create_graph=False, retain_graph=False)[0]

    m_w0 = ROTOR_MASS * SPEED_NOMINAL_RAD_S
    m_w0_sq = ROTOR_MASS * (SPEED_NOMINAL_RAD_S ** 2)

    fx_rec_n = (d2x + (cx0 / m_w0) * dx + (kx0 / m_w0_sq) * x_hat) * F_REF_N
    fy_rec_n = (d2y + (cy0 / m_w0) * dy + (ky0 / m_w0_sq) * y_hat) * F_REF_N
    return (fx_rec_n - fx_healthy_n).detach(), (fy_rec_n - fy_healthy_n).detach()
