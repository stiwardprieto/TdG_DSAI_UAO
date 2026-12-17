"""
Fase 2 (OE-2): Módulo Diferenciable PyTorch de la Función de Pérdida Física Híbrida
Implementa las leyes de conservación adimensionales derivadas simbólicamente para:
  1. Micro-PINN (Rotodinámica 2D anisotrópica de Jeffcott vía torch.autograd.grad o derivadas exactas)
  2. Macro-LTC-AE (Conservación térmica LPTN DE/NDE calibrada en Miraflores MB9)
  3. Consistencia Hidráulica–Potencia al Eje (Tren CAT + Caja 4:1)
  4. Balanceo dinámico opcional de pesos (inverse-EMA) para entrenamiento estable en Colab GPU.
"""

from typing import Dict, Optional, Tuple
import torch
import torch.nn as nn


# Constantes físicas calibradas (OE1_Sim v2.1 — Miraflores MB9)
ROTOR_MASS = 180.0
CLEARANCE_RADIAL_M = 90.0e-6
SPEED_NOMINAL_RPM = 3820.0
SPEED_NOMINAL_RAD_S = SPEED_NOMINAL_RPM * (2.0 * 3.141592653589793 / 60.0)
FLOW_BEP_GPM = 3226.0
TORQUE_COEF_C0 = 0.3828
TORQUE_COEF_C1 = 1.5579

LUBE_T0 = 40.0
LUBE_BETA = 0.034
LUBE_PRESSURE_BASE_PSI = 41.3
EPS_ORBIT_NOMINAL = 0.315

THERMAL_DE_A_SPEED = 0.168617
THERMAL_DE_K_OIL_ON = 0.0017843
THERMAL_DE_K_OIL_OFF = 3.975e-5
THERMAL_DE_K_AMB = 0.0001852

THERMAL_NDE_A_SPEED = 0.144820
THERMAL_NDE_K_OIL_ON = 0.0020173
THERMAL_NDE_K_OIL_OFF = 9.435e-5
THERMAL_NDE_K_AMB = 0.0001468

# Escalas de adimensionalización O(1)
F_REF_N = ROTOR_MASS * CLEARANCE_RADIAL_M * (SPEED_NOMINAL_RAD_S ** 2)  # ~2592.4 N
DT_REF_K_S = 0.05                                                        # 0.05 K/s
P_REF_KW = 2600.0                                                        # 2600 kW


class HybridPhysicsLoss(nn.Module):
    """
    Función de pérdida híbrida adimensional para PINN (micro) y LTC-AE (macro):
        L_total = L_data + lambda_mech * L_Jeffcott + lambda_therm * L_LPTN + lambda_hydro * L_hydro
    """

    def __init__(
        self,
        lambda_mech: float = 1.0,
        lambda_therm: float = 0.5,
        lambda_hydro: float = 0.25,
        dynamic_balance: bool = False,
        ema_decay: float = 0.95,
    ):
        super().__init__()
        self.lambda_mech = float(lambda_mech)
        self.lambda_therm = float(lambda_therm)
        self.lambda_hydro = float(lambda_hydro)
        self.dynamic_balance = bool(dynamic_balance)
        self.ema_decay = float(ema_decay)
        self.register_buffer("ema_data", torch.tensor(1.0))
        self.register_buffer("ema_mech", torch.tensor(1.0))
        self.register_buffer("ema_therm", torch.tensor(1.0))
        self.register_buffer("ema_hydro", torch.tensor(1.0))

    @staticmethod
    def jeffcott_residual_from_states(
        x_m: torch.Tensor,
        y_m: torch.Tensor,
        vx: torch.Tensor,
        vy: torch.Tensor,
        ax: torch.Tensor,
        ay: torch.Tensor,
        kx: torch.Tensor,
        ky: torch.Tensor,
        cx: torch.Tensor,
        cy: torch.Tensor,
        fx_n: torch.Tensor,
        fy_n: torch.Tensor,
    ) -> torch.Tensor:
        """
        Evalúa la pérdida física adimensional de Jeffcott 2D dados (x, y, vx, vy, ax, ay)
        y parámetros variantes en el tiempo (kx, ky, cx, cy, fx_n, fy_n).
        """
        res_x = (ROTOR_MASS * ax + cx * vx + kx * x_m - fx_n) / F_REF_N
        res_y = (ROTOR_MASS * ay + cy * vy + ky * y_m - fy_n) / F_REF_N
        return torch.mean(res_x ** 2 + res_y ** 2)

    @staticmethod
    def jeffcott_residual_autograd(
        t_colloc: torch.Tensor,
        x_pred_m: torch.Tensor,
        y_pred_m: torch.Tensor,
        kx: torch.Tensor,
        ky: torch.Tensor,
        cx: torch.Tensor,
        cy: torch.Tensor,
        fx_n: torch.Tensor,
        fy_n: torch.Tensor,
    ) -> torch.Tensor:
        """
        Evalúa la pérdida física de Jeffcott 2D extrayendo derivadas de 1.er y 2.º orden
        exactas con `torch.autograd.grad` respecto al tensor de tiempo `t_colloc` (requires_grad=True).
        """
        ones = torch.ones_like(x_pred_m)
        vx = torch.autograd.grad(x_pred_m, t_colloc, grad_outputs=ones, create_graph=True, retain_graph=True)[0]
        vy = torch.autograd.grad(y_pred_m, t_colloc, grad_outputs=ones, create_graph=True, retain_graph=True)[0]
        ax = torch.autograd.grad(vx, t_colloc, grad_outputs=ones, create_graph=True, retain_graph=True)[0]
        ay = torch.autograd.grad(vy, t_colloc, grad_outputs=ones, create_graph=True, retain_graph=True)[0]
        return HybridPhysicsLoss.jeffcott_residual_from_states(
            x_pred_m, y_pred_m, vx, vy, ax, ay, kx, ky, cx, cy, fx_n, fy_n
        )

    @staticmethod
    def lptn_thermal_residual(
        t_seq: torch.Tensor,
        pump_on: torch.Tensor,
        speed_rpm: torch.Tensor,
        eps_tot: torch.Tensor,
        t_oil_in: torch.Tensor,
        t_amb: torch.Tensor,
        p_lub_psi: torch.Tensor,
        dt_s: float = 600.0,
        bearing: str = "de",
    ) -> torch.Tensor:
        """
        Evalúa el residuo de conservación térmica LPTN sobre secuencias macro [B, L]
        usando diferencia centrada / trapezoidal (Crank-Nicolson) entre pasos t y t+1.
        """
        if bearing.lower() == "de":
            a_spd, k_on, k_off, k_amb = THERMAL_DE_A_SPEED, THERMAL_DE_K_OIL_ON, THERMAL_DE_K_OIL_OFF, THERMAL_DE_K_AMB
        else:
            a_spd, k_on, k_off, k_amb = THERMAL_NDE_A_SPEED, THERMAL_NDE_K_OIL_ON, THERMAL_NDE_K_OIL_OFF, THERMAL_NDE_K_AMB

        # Promedio trapezoidal entre pasos consecutivos [B, L-1]
        t_mid = 0.5 * (t_seq[:, :-1] + t_seq[:, 1:])
        dT_dt = (t_seq[:, 1:] - t_seq[:, :-1]) / dt_s

        on_m = pump_on[:, 1:].float()
        rpm_r = (speed_rpm[:, 1:] / SPEED_NOMINAL_RPM).clamp(min=0.0)
        eps_c = eps_tot[:, 1:].clamp(0.0, 0.90)
        toil_m = t_oil_in[:, 1:]
        tamb_m = t_amb[:, 1:]
        plub_m = p_lub_psi[:, 1:].clamp(min=2.0)

        mu_r = torch.exp(-LUBE_BETA * (t_mid - LUBE_T0))
        orb_fac = ((1.0 - EPS_ORBIT_NOMINAL ** 2) ** 0.5) / torch.sqrt((1.0 - eps_c ** 2).clamp(min=0.05))
        q_fric = on_m * a_spd * (rpm_r ** 2) * torch.sqrt(mu_r) * orb_fac
        k_oil = on_m * k_on * torch.sqrt(plub_m / LUBE_PRESSURE_BASE_PSI) + (1.0 - on_m) * k_off

        rhs = q_fric - k_oil * (t_mid - toil_m) - k_amb * (t_mid - tamb_m)
        res = (dT_dt - rhs) / DT_REF_K_S
        return torch.mean(res ** 2)

    @staticmethod
    def hydraulic_power_residual(
        pump_on: torch.Tensor,
        speed_rpm: torch.Tensor,
        flow_gpm: torch.Tensor,
        shaft_power_kw: torch.Tensor,
    ) -> torch.Tensor:
        """
        Evalúa consistencia energética entre (Q, N) y potencia al eje P_shaft (kW) del tren CAT + 4:1.
        """
        on_m = pump_on.float()
        speed_r = (speed_rpm / SPEED_NOMINAL_RPM).clamp(min=0.1)
        q_eq = flow_gpm / speed_r
        tau_nm = ((speed_rpm / 60.0) ** 2) * (TORQUE_COEF_C0 + TORQUE_COEF_C1 * (q_eq / FLOW_BEP_GPM))
        omega = speed_rpm * (2.0 * 3.141592653589793 / 60.0)
        p_pred_kw = (tau_nm * omega) / 1000.0
        res = on_m * (shaft_power_kw - p_pred_kw) / P_REF_KW
        denom = torch.clamp(on_m.sum(), min=1.0)
        return torch.sum(res ** 2) / denom

    def forward(
        self,
        loss_data: torch.Tensor,
        loss_mech: Optional[torch.Tensor] = None,
        loss_therm: Optional[torch.Tensor] = None,
        loss_hydro: Optional[torch.Tensor] = None,
    ) -> Tuple[torch.Tensor, Dict[str, float]]:
        zero = torch.zeros_like(loss_data)
        l_mech = loss_mech if loss_mech is not None else zero
        l_therm = loss_therm if loss_therm is not None else zero
        l_hydro = loss_hydro if loss_hydro is not None else zero

        if self.dynamic_balance and self.training:
            with torch.no_grad():
                d = self.ema_decay
                self.ema_data.mul_(d).add_((1.0 - d) * loss_data.detach().clamp(min=1e-8))
                if loss_mech is not None:
                    self.ema_mech.mul_(d).add_((1.0 - d) * l_mech.detach().clamp(min=1e-8))
                if loss_therm is not None:
                    self.ema_therm.mul_(d).add_((1.0 - d) * l_therm.detach().clamp(min=1e-8))
                if loss_hydro is not None:
                    self.ema_hydro.mul_(d).add_((1.0 - d) * l_hydro.detach().clamp(min=1e-8))
            w_m = self.lambda_mech * (self.ema_data / self.ema_mech).clamp(0.01, 100.0)
            w_t = self.lambda_therm * (self.ema_data / self.ema_therm).clamp(0.01, 100.0)
            w_h = self.lambda_hydro * (self.ema_data / self.ema_hydro).clamp(0.01, 100.0)
        else:
            w_m, w_t, w_h = self.lambda_mech, self.lambda_therm, self.lambda_hydro

        total = loss_data + w_m * l_mech + w_t * l_therm + w_h * l_hydro
        breakdown = {
            "total": float(total.detach().item()),
            "data": float(loss_data.detach().item()),
            "mech": float(l_mech.detach().item()),
            "therm": float(l_therm.detach().item()),
            "hydro": float(l_hydro.detach().item()),
        }
        return total, breakdown
