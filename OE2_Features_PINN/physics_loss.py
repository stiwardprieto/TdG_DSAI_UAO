"""
Fase 2 (OE-2): Módulo Diferenciable PyTorch de la Función de Pérdida Física Híbrida (v2.2 — Auditado PIML)
Correcciones PIML aplicadas:
  1. `jeffcott_residual_autograd` formulado en coordenadas ADIMENSIONALES:
       x_hat = x / c_clear, y_hat = y / c_clear, tau = Omega_0 * t
     Todos los coeficientes quedan en O(1) (damping ~ 0.21, stiffness ~ 1.39), eliminando
     la explosión de gradientes de 10^8 en autograd de 2.º orden.
  2. `lptn_thermal_residual` actualizado a residuo EXPONENCIAL EXACTO de 1 paso con
     enmascaramiento estricto de transiciones `pump_on` 0<->1 (sin error de rigidez dt/tau).
  3. Pesos estáticos idénticos en train y val por defecto (`dynamic_balance=False`).
"""

from typing import Dict, Optional, Tuple
import torch
import torch.nn as nn


# Constantes físicas calibradas (OE1_Sim v2.1 — Miraflores MB9)
ROTOR_MASS = 180.0
CLEARANCE_RADIAL_M = 90.0e-6
GRAVITY = 9.80665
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
T_SCALE_C = 5.0                                                          # 5.0 °C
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
    ):
        super().__init__()
        self.lambda_mech = float(lambda_mech)
        self.lambda_therm = float(lambda_therm)
        self.lambda_hydro = float(lambda_hydro)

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
        """Evalúa residuo adimensional de Jeffcott 2D a partir de estados físicos en SI."""
        res_x = (ROTOR_MASS * ax + cx * vx + kx * x_m - fx_n) / F_REF_N
        res_y = (ROTOR_MASS * ay + cy * vy + ky * y_m - fy_n) / F_REF_N
        return torch.mean(res_x ** 2 + res_y ** 2)

    @staticmethod
    def jeffcott_residual_autograd(
        tau_colloc: torch.Tensor,
        x_hat_pred: torch.Tensor,
        y_hat_pred: torch.Tensor,
        kx: torch.Tensor,
        ky: torch.Tensor,
        cx: torch.Tensor,
        cy: torch.Tensor,
        fx_n: torch.Tensor,
        fy_n: torch.Tensor,
    ) -> torch.Tensor:
        """
        Evalúa la pérdida física de Jeffcott 2D en coordenadas ADIMENSIONALES:
            tau = Omega_0 * t,   x_hat = x / c_clear,   y_hat = y / c_clear
            d²x_hat/dtau² + (cx / (m*Omega_0)) dx_hat/dtau + (kx / (m*Omega_0²)) x_hat - fx / F_ref = 0
        Nota: usar `fx_dyn_n, fy_dyn_n` cuando `x_hat_pred` modela desplazamiento AC (`x_meas_m / c_clear`).
        """
        ones = torch.ones_like(x_hat_pred)
        dx_dtau = torch.autograd.grad(x_hat_pred, tau_colloc, grad_outputs=ones, create_graph=True, retain_graph=True)[0]
        dy_dtau = torch.autograd.grad(y_hat_pred, tau_colloc, grad_outputs=ones, create_graph=True, retain_graph=True)[0]
        d2x_dtau2 = torch.autograd.grad(dx_dtau, tau_colloc, grad_outputs=ones, create_graph=True, retain_graph=True)[0]
        d2y_dtau2 = torch.autograd.grad(dy_dtau, tau_colloc, grad_outputs=ones, create_graph=True, retain_graph=True)[0]

        m_w0 = ROTOR_MASS * SPEED_NOMINAL_RAD_S
        m_w0_sq = ROTOR_MASS * (SPEED_NOMINAL_RAD_S ** 2)

        res_x = d2x_dtau2 + (cx / m_w0) * dx_dtau + (kx / m_w0_sq) * x_hat_pred - (fx_n / F_REF_N)
        res_y = d2y_dtau2 + (cy / m_w0) * dy_dtau + (ky / m_w0_sq) * y_hat_pred - (fy_n / F_REF_N)
        return torch.mean(res_x ** 2 + res_y ** 2)

    @staticmethod
    def lptn_thermal_residual(
        t_seq: torch.Tensor,
        pump_on: torch.Tensor,
        speed_rpm: torch.Tensor,
        eps_orb: torch.Tensor,
        t_oil_in: torch.Tensor,
        t_amb: torch.Tensor,
        p_lub_psi: torch.Tensor,
        dt_s: float = 600.0,
        bearing: str = "de",
    ) -> torch.Tensor:
        """
        Residuo térmico EXPONENCIAL EXACTO de 1 paso sobre secuencias macro [B, L],
        enmascarando estrictamente transiciones ON <-> OFF (donde cambia k_oil bruscamente).
            T_hat_{t+1} = T_eq + (T_t - T_eq) * exp(-k_tot * dt_s)
        """
        if bearing.lower() == "de":
            a_spd, k_on, k_off, k_amb = THERMAL_DE_A_SPEED, THERMAL_DE_K_OIL_ON, THERMAL_DE_K_OIL_OFF, THERMAL_DE_K_AMB
        else:
            a_spd, k_on, k_off, k_amb = THERMAL_NDE_A_SPEED, THERMAL_NDE_K_OIL_ON, THERMAL_NDE_K_OIL_OFF, THERMAL_NDE_K_AMB

        # Enmascarar transiciones 0<->1 para evitar artefactos en bordes de arranque/parada
        same_regime = (pump_on[:, :-1] == pump_on[:, 1:]).float()
        on_m = pump_on[:, 1:].float()

        t_prev = t_seq[:, :-1]
        t_next = t_seq[:, 1:]
        t_mid = 0.5 * (t_prev + t_next)

        rpm_r = (speed_rpm[:, 1:] / SPEED_NOMINAL_RPM).clamp(min=0.0)
        eps_c = eps_orb[:, 1:].clamp(0.0, 0.90)
        toil_m = t_oil_in[:, 1:]
        tamb_m = t_amb[:, 1:]
        plub_m = p_lub_psi[:, 1:].clamp(min=2.0)

        mu_r = torch.exp(-LUBE_BETA * (t_mid - LUBE_T0))
        orb_fac = ((1.0 - EPS_ORBIT_NOMINAL ** 2) ** 0.5) / torch.sqrt((1.0 - eps_c ** 2).clamp(min=0.05))
        q_fric = on_m * a_spd * (rpm_r ** 2) * torch.sqrt(mu_r) * orb_fac
        k_oil = on_m * k_on * torch.sqrt(plub_m / LUBE_PRESSURE_BASE_PSI) + (1.0 - on_m) * k_off
        k_tot = (k_oil + k_amb).clamp(min=1e-8)

        t_eq = (q_fric + k_oil * toil_m + k_amb * tamb_m) / k_tot
        t_next_phys = t_eq + (t_prev - t_eq) * torch.exp(-k_tot * dt_s)

        res = same_regime * (t_next - t_next_phys) / T_SCALE_C
        denom = torch.clamp(same_regime.sum(), min=1.0)
        return torch.sum(res ** 2) / denom

    @staticmethod
    def hydraulic_power_residual(
        pump_on: torch.Tensor,
        speed_rpm: torch.Tensor,
        flow_gpm: torch.Tensor,
        shaft_power_kw: torch.Tensor,
    ) -> torch.Tensor:
        """Consistencia energética entre (Q, N) y potencia al eje P_shaft (kW) del tren CAT + 4:1."""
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

        total = loss_data + self.lambda_mech * l_mech + self.lambda_therm * l_therm + self.lambda_hydro * l_hydro
        breakdown = {
            "total": float(total.detach().item()),
            "data": float(loss_data.detach().item()),
            "mech": float(l_mech.detach().item()),
            "therm": float(l_therm.detach().item()),
            "hydro": float(l_hydro.detach().item()),
        }
        return total, breakdown
