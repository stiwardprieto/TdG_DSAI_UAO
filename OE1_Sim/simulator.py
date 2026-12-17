"""
Simulador Multifísico de Bombas de Oleoducto (v2.1 — OCENSA Sulzer Bingham MSD, Auditado)
Co-simulación multiescala (Macro + Micro 2560 Hz) con parches de auditoría Control + E&I:
  - Hidráulica Sulzer No. 57060 calibrada en MB9 + curva del sistema H_sys(Q) + empuje radial H/6
  - Tren de potencia real (Motor CAT 16 cil. + Caja multiplicadora 4:1 + fondo 2X combustión)
  - Rotodinámica 2D Jeffcott anisotrópica (Y/X ~ 1.155) con cavitación cinemáticamente exacta
    (modos en banda 400-1050 Hz resueltos vía función de transferencia Jeffcott, residuo < 1e-10)
    y armónico 6X BPF; ruido independiente por eje y ruido electrónico de sonda en todas las ráfagas
  - Red térmica LPTN DE/NDE sub-pasada (<= 60 s) acoplada a excentricidad total (estática + dinámica)
  - Desgaste tribológico de Archard puramente físico (sin atajo exógeno anom_stress) con softplus
  - Interfaz stateful reset() / step() para Fase 5 (MPC / optimización contrafactual Delta-RUL)
"""

import numpy as np
import pandas as pd
from typing import Dict, Tuple, Optional

from config import (
    FLUID_SG, FLUID_DENSITY, GRAVITY,
    PUMP_STAGES, IMPELLER_VANES,
    SPEED_NOMINAL_RPM, SPEED_OPERATING_MEDIAN_RPM,
    FLOW_BEP_GPM, FLOW_OPERATING_MEDIAN_GPM, FLOW_MCSF_GPM,
    POLY_H_A0, POLY_H_A1, POLY_H_A2, HEAD_CALIBRATION_SCALE,
    PIPELINE_H_STATIC_FT, PIPELINE_K_FRIC,
    SUCTION_PRESSURE_BASE_PSI, NPSHR_RATED_FT, NPSHA_BASELINE_FT,
    IMPELLER_DIA_M, IMPELLER_WIDTH_M, RADIAL_THRUST_COEFF,
    GEARBOX_RATIO, GEARBOX_EFFICIENCY,
    TORQUE_COEF_C0, TORQUE_COEF_C1, ENGINE_2X_FORCE_PER_NM,
    ROTOR_MASS, CLEARANCE_RADIAL_M,
    K_BEARING_X_BASE, K_BEARING_Y_RATIO, C_BEARING_X_BASE, C_BEARING_Y_RATIO,
    UNBALANCE_ECCENTRICITY_BASE, VIB_SENSOR_NOISE_PP_UM, PROBE_NOISE_MICRO_M,
    BPF_FORCE_COEFF_N, EPS_ORBIT_NOMINAL,
    SAMPLING_FREQ_HZ, BURST_DURATION_S, BURST_POINTS,
    LUBE_MU0, LUBE_T0, LUBE_BETA,
    LUBE_PRESSURE_BASE_PSI, LUBE_OIL_INLET_TEMP_BASE_C, AMBIENT_TEMP_BASE_C,
    THERMAL_DE_A_SPEED, THERMAL_DE_K_OIL_ON, THERMAL_DE_K_OIL_OFF, THERMAL_DE_K_AMB,
    THERMAL_NDE_A_SPEED, THERMAL_NDE_K_OIL_ON, THERMAL_NDE_K_OIL_OFF, THERMAL_NDE_K_AMB,
    THERMAL_MISALIGN_HEAT_K_S, RTD_QUANTIZATION_C,
    WEAR_LIMIT, ARCHARD_K_BASE, ARCHARD_K_TEMP, ARCHARD_K_VIB, ARCHARD_K_CAV_ACC,
    TEMP_THRESHOLD_WEAR, SOFTPLUS_BETA_TEMP, SOFTPLUS_BETA_VIB,
)


def _softplus(x: float, beta: float = 1.0) -> float:
    """Aproximación C-infinito de max(0, x) para compatibilidad con optimizadores SQP."""
    z = beta * x
    if z > 30.0:
        return float(x)
    if z < -30.0:
        return 0.0
    return float(np.log1p(np.exp(z)) / beta)


class OCENSAPumpSimulator:
    """
    Gemelo Digital Subrogado de Caja Gris de la Bomba Sulzer Bingham 8x10x13B MSD (MB9).
    Expone tanto `reset()/step()` para control prescriptivo (Fase 5) como `run_simulation()`.
    """

    def __init__(self, random_seed: int = 42):
        self.rng = np.random.RandomState(random_seed)
        self.burst_time = np.linspace(0.0, BURST_DURATION_S, BURST_POINTS, endpoint=False)
        # Frecuencias fijas en banda 400-1050 Hz (< Nyquist 1280 Hz) para cavitación exacta
        self._cav_freqs_hz = np.linspace(430.0, 1020.0, 12)
        self.reset()

    def reset(self, t_free_c: float = 75.0, t_couple_c: float = 81.0,
              wear: float = 0.0) -> Dict[str, float]:
        """Inicializa o reinicia el estado interno dinámico del simulador."""
        self.t_free_bearing = float(t_free_c)
        self.t_couple_bearing = float(t_couple_c)
        self.wear_accumulated = float(np.clip(wear, 0.0, WEAR_LIMIT))
        self.step_count = 0
        return self.get_state()

    def get_state(self) -> Dict[str, float]:
        return {
            "t_free_bearing_c": self.t_free_bearing,
            "t_couple_bearing_c": self.t_couple_bearing,
            "wear_accumulated": self.wear_accumulated,
            "rul_percent": 100.0 * max(0.0, 1.0 - self.wear_accumulated / WEAR_LIMIT),
        }

    @staticmethod
    def solve_system_operating_point(speed_rpm: float, valve_resistance_mult: float = 1.0,
                                     h_static_ft: float = PIPELINE_H_STATIC_FT) -> float:
        """
        Resuelve analíticamente el punto de operación acoplado bomba-oleoducto:
            H_pump(Q, Omega) = H_static + (valve_mult * K_pipe) * Q^2
        Usado en Fase 5 para evitar desacoplamiento artificial Q-Omega en optimización.
        """
        if speed_rpm < 100.0:
            return 0.0
        r = speed_rpm / SPEED_NOMINAL_RPM
        s = HEAD_CALIBRATION_SCALE
        # s * (r^2 * a0 + r * a1 * Q + a2 * Q^2) = h_static + k_sys * Q^2
        k_sys = max(valve_resistance_mult, 0.1) * PIPELINE_K_FRIC
        A = k_sys - s * POLY_H_A2
        B = -s * r * POLY_H_A1
        C = h_static_ft - s * (r ** 2) * POLY_H_A0
        disc = B * B - 4.0 * A * C
        if disc <= 0.0 or A <= 0.0:
            return 0.0
        q = (-B + np.sqrt(disc)) / (2.0 * A)
        return float(max(0.0, q))

    def evaluate_hydraulics(self, flow_gpm: float, speed_rpm: float,
                            npsha_ft: float, is_on: int = 1) -> Dict[str, float]:
        """
        Respuesta hidráulica basada en Sulzer No. 57060 y leyes de afinidad.
        Corrige empuje radial a cabeza por etapa (H / PUMP_STAGES) y flujo normalizado.
        """
        if not is_on or speed_rpm < 100.0:
            return {
                "head_ft": 0.0,
                "delta_p_psi": 0.0,
                "torque_nm": 0.0,
                "f_radial_n": 0.0,
                "npshr_ft": 0.0,
                "cavitation_active": 0,
                "cavitation_severity": 0.0,
            }

        speed_ratio = speed_rpm / SPEED_NOMINAL_RPM
        q_equiv = flow_gpm / speed_ratio
        h_base = POLY_H_A0 + POLY_H_A1 * q_equiv + POLY_H_A2 * (q_equiv ** 2)
        h_base = max(h_base, 500.0)
        head_ft = HEAD_CALIBRATION_SCALE * (speed_ratio ** 2) * h_base

        delta_p_psi = (head_ft * FLUID_SG) / 2.31

        # Torque al eje calibrado con MI_420901 (MAPE 5.86%)
        torque_hydro = ((speed_rpm / 60.0) ** 2) * (
            TORQUE_COEF_C0 + TORQUE_COEF_C1 * (q_equiv / FLOW_BEP_GPM)
        )
        total_torque = max(torque_hydro, 0.0)

        # Empuje hidráulico radial por etapa (Gülich: H_stage = H / 6, Q normalizado por afinidad)
        head_stage_m = (head_ft / PUMP_STAGES) * 0.3048
        off_bep = abs(1.0 - (q_equiv / FLOW_BEP_GPM) ** 2)
        f_rad_mag = (
            RADIAL_THRUST_COEFF
            * off_bep
            * (FLUID_DENSITY * GRAVITY * head_stage_m * IMPELLER_DIA_M * IMPELLER_WIDTH_M)
        )
        f_radial_n = float(min(f_rad_mag, 8000.0))

        # Cavitación por insuficiencia de NPSHa o por recirculación interna (Q < MCSF)
        npshr_ft = NPSHR_RATED_FT * ((flow_gpm / FLOW_BEP_GPM) ** 2) * (speed_ratio ** 1.5)
        cav_npsh = max(0.0, (npshr_ft - npsha_ft) / 10.0)
        cav_recirc = max(0.0, (FLOW_MCSF_GPM - flow_gpm) / 150.0)
        cavitation_severity = cav_npsh + cav_recirc
        cavitation_active = 1 if cavitation_severity > 0.0 else 0

        return {
            "head_ft": head_ft,
            "delta_p_psi": delta_p_psi,
            "torque_nm": total_torque,
            "f_radial_n": f_radial_n,
            "off_bep": off_bep,
            "npshr_ft": npshr_ft,
            "cavitation_active": cavitation_active,
            "cavitation_severity": cavitation_severity,
        }

    def evaluate_prime_mover(self, torque_nm: float, speed_rpm: float,
                             is_on: int = 1) -> Dict[str, float]:
        """Acoplamiento mecánico Motor CAT 16 cil. + Caja multiplicadora 4:1."""
        if not is_on or speed_rpm < 100.0:
            return {
                "engine_rpm": 0.0,
                "shaft_power_kw": 0.0,
                "shaft_power_hp": 0.0,
                "engine_power_kw": 0.0,
            }
        omega_rad_s = speed_rpm * (2.0 * np.pi / 60.0)
        shaft_power_kw = (torque_nm * omega_rad_s) / 1000.0
        shaft_power_hp = shaft_power_kw / 0.745699872
        engine_power_kw = shaft_power_kw / GEARBOX_EFFICIENCY
        engine_rpm = speed_rpm / GEARBOX_RATIO
        return {
            "engine_rpm": engine_rpm,
            "shaft_power_kw": shaft_power_kw,
            "shaft_power_hp": shaft_power_hp,
            "engine_power_kw": engine_power_kw,
        }

    def _harmonic_response(self, t: np.ndarray, w: float, fx_amp: float, fy_amp: float,
                           phase: float, kx: float, ky: float, cx: float, cy: float,
                           quadrature: bool = True):
        """Respuesta estacionaria exacta de un modo armónico a frecuencia angular w."""
        m = ROTOR_MASS
        den_x = np.sqrt((kx - m * w * w) ** 2 + (cx * w) ** 2)
        phi_x = np.arctan2(cx * w, kx - m * w * w)
        amp_x = fx_amp / den_x

        den_y = np.sqrt((ky - m * w * w) ** 2 + (cy * w) ** 2)
        phi_y = np.arctan2(cy * w, ky - m * w * w)
        amp_y = fy_amp / den_y

        arg_x = w * t + phase - phi_x
        x = amp_x * np.cos(arg_x)
        vx = -w * amp_x * np.sin(arg_x)
        ax = -(w * w) * amp_x * np.cos(arg_x)

        arg_y = w * t + phase - phi_y
        if quadrature:
            y = amp_y * np.sin(arg_y)
            vy = w * amp_y * np.cos(arg_y)
            ay = -(w * w) * amp_y * np.sin(arg_y)
        else:
            y = amp_y * np.cos(arg_y)
            vy = -w * amp_y * np.sin(arg_y)
            ay = -(w * w) * amp_y * np.cos(arg_y)

        return x, vx, ax, y, vy, ay

    def solve_vibration_burst(
        self,
        omega: float,
        kx: float,
        ky: float,
        cx: float,
        cy: float,
        unbalance_ecc: float,
        misalign_f_n: float,
        engine_2x_f_n: float,
        bpf_f_n: float,
        f_radial_n: float,
        cavitation_sev: float,
        is_on: int = 1,
    ) -> Dict[str, np.ndarray]:
        """
        Solución dinámica analítica exacta del sistema 2D Jeffcott anisotrópico.
        Incluye 1X (desbalance), 2X (desalineación + fondo combustión CAT), 6X (BPF),
        y modos de cavitación en banda 400-1050 Hz resueltos exactamente vía EDO Jeffcott
        (garantizando v = dx/dt, a = dv/dt y residuo PINN < 1e-10 incluso en cavitación).
        """
        t = self.burst_time
        m = ROTOR_MASS

        if not is_on or omega < 10.0:
            z = np.zeros(BURST_POINTS, dtype=np.float64)
            return {
                "time_s": t,
                "x_m": z, "y_m": z,
                "x_dyn_m": z, "y_dyn_m": z,
                "x_meas_m": z, "y_meas_m": z,
                "vx_m_s": z, "vy_m_s": z,
                "ax_m_s2": z, "ay_m_s2": z,
                "fx_total_n": z, "fy_total_n": z,
                "x_microns": z, "y_microns": z,
                "r_orbit_microns": z,
                "rms_x_microns": 0.0, "rms_y_microns": 0.0,
                "pk_x_microns": 0.0, "pk_y_microns": 0.0,
                "cav_acc_rms_m_s2": 0.0,
            }

        # 1. 1X Desbalance
        f1 = m * unbalance_ecc * (omega ** 2)
        x, vx, ax, y, vy, ay = self._harmonic_response(t, omega, f1, f1, 0.0, kx, ky, cx, cy, quadrature=True)
        fx_tot = f1 * np.cos(omega * t) + f_radial_n
        fy_tot = f1 * np.sin(omega * t) - m * GRAVITY

        # 2. 2X Desalineación + fondo de combustión CAT 16 cil. (acoplado a torque)
        f2 = misalign_f_n + engine_2x_f_n
        if f2 > 0.0:
            dx, dvx, dax, dy, dvy, day = self._harmonic_response(t, 2.0 * omega, f2, f2, 0.0, kx, ky, cx, cy, quadrature=True)
            x += dx; vx += dvx; ax += dax
            y += dy; vy += dvy; ay += day
            fx_tot += f2 * np.cos(2.0 * omega * t)
            fy_tot += f2 * np.sin(2.0 * omega * t)

        # 3. 6X BPF (Blade Pass Frequency ~ 386 Hz < Nyquist 1280 Hz)
        if bpf_f_n > 0.0:
            w_bpf = IMPELLER_VANES * omega
            dx, dvx, dax, dy, dvy, day = self._harmonic_response(t, w_bpf, bpf_f_n, bpf_f_n, 0.4, kx, ky, cx, cy, quadrature=True)
            x += dx; vx += dvx; ax += dax
            y += dy; vy += dvy; ay += day
            fx_tot += bpf_f_n * np.cos(w_bpf * t + 0.4)
            fy_tot += bpf_f_n * np.sin(w_bpf * t + 0.4)

        # 4. Cavitación cinemáticamente exacta (superposición de modos 430-1020 Hz vía Jeffcott)
        cav_acc_rms = 0.0
        if cavitation_sev > 0.0:
            ax_cav = np.zeros(BURST_POINTS, dtype=np.float64)
            ay_cav = np.zeros(BURST_POINTS, dtype=np.float64)
            n_modes = len(self._cav_freqs_hz)
            f_mode_base = (cavitation_sev * 260.0) / np.sqrt(n_modes)
            phases = self.rng.uniform(0.0, 2.0 * np.pi, n_modes)
            scales = self.rng.uniform(0.7, 1.3, n_modes)
            for freq_hz, ph, sc in zip(self._cav_freqs_hz, phases, scales):
                w_c = 2.0 * np.pi * freq_hz
                fc = f_mode_base * sc
                dx, dvx, dax, dy, dvy, day = self._harmonic_response(t, w_c, fc, fc, ph, kx, ky, cx, cy, quadrature=True)
                x += dx; vx += dvx; ax += dax
                y += dy; vy += dvy; ay += day
                ax_cav += dax; ay_cav += day
                fx_tot += fc * np.cos(w_c * t + ph)
                fy_tot += fc * np.sin(w_c * t + ph)
            cav_acc_rms = float(np.sqrt(0.5 * (np.mean(ax_cav ** 2) + np.mean(ay_cav ** 2))))

        # Posición total (DC + AC) y señal medida con ruido electrónico de sonda Bently (en TODAS las ráfagas)
        x_m = x + (f_radial_n / kx)
        y_m = y - (m * GRAVITY / ky)
        x_meas_m = x + self.rng.normal(0.0, PROBE_NOISE_MICRO_M, BURST_POINTS)
        y_meas_m = y + self.rng.normal(0.0, PROBE_NOISE_MICRO_M, BURST_POINTS)

        x_microns = x * 1e6
        y_microns = y * 1e6
        r_orbit_microns = np.sqrt(x_microns ** 2 + y_microns ** 2)

        rms_x = float(np.sqrt(np.mean(x_microns ** 2)))
        rms_y = float(np.sqrt(np.mean(y_microns ** 2)))
        pk_x = float(np.max(x_microns) - np.min(x_microns))
        pk_y = float(np.max(y_microns) - np.min(y_microns))

        return {
            "time_s": t,
            "x_m": x_m, "y_m": y_m,
            "x_dyn_m": x, "y_dyn_m": y,
            "x_meas_m": x_meas_m, "y_meas_m": y_meas_m,
            "vx_m_s": vx, "vy_m_s": vy,
            "ax_m_s2": ax, "ay_m_s2": ay,
            "fx_total_n": fx_tot, "fy_total_n": fy_tot,
            "x_microns": x_microns, "y_microns": y_microns,
            "r_orbit_microns": r_orbit_microns,
            "rms_x_microns": rms_x, "rms_y_microns": rms_y,
            "pk_x_microns": pk_x, "pk_y_microns": pk_y,
            "cav_acc_rms_m_s2": cav_acc_rms,
        }

    def _step_thermal_lptn(self, t_cur: float, is_on: int, speed_rpm: float,
                           eps_tot: float, t_oil_in: float, t_amb: float,
                           p_lub_psi: float, dt_s: float,
                           a_speed: float, k_oil_on: float, k_oil_off: float, k_amb: float,
                           extra_heat_k_s: float = 0.0) -> float:
        """Integración exponencial sub-pasada (<= 60 s) de la EDO térmica LPTN."""
        n_sub = max(1, int(np.ceil(dt_s / 60.0)))
        dt_sub = dt_s / n_sub
        t_val = float(t_cur)
        rpm_r = speed_rpm / SPEED_NOMINAL_RPM
        orb_factor = np.sqrt(1.0 - EPS_ORBIT_NOMINAL ** 2) / np.sqrt(1.0 - eps_tot ** 2)

        for _ in range(n_sub):
            mu_ratio = np.exp(-LUBE_BETA * (t_val - LUBE_T0))
            if is_on and speed_rpm >= 100.0:
                q_heat = a_speed * (rpm_r ** 2) * (mu_ratio ** 0.5) * orb_factor + extra_heat_k_s
                k_oil = k_oil_on * np.sqrt(max(p_lub_psi, 2.0) / LUBE_PRESSURE_BASE_PSI)
            else:
                q_heat = 0.0
                k_oil = k_oil_off

            k_tot = k_oil + k_amb
            t_eq = (q_heat + k_oil * t_oil_in + k_amb * t_amb) / k_tot
            t_val = float(t_eq + (t_val - t_eq) * np.exp(-k_tot * dt_sub))

        return t_val

    def step(
        self,
        is_on: int,
        speed_rpm: float,
        flow_gpm: float,
        suction_psi: float,
        p_lub_psi: float,
        t_oil_in: float,
        temp_ambient: float,
        npsha_ft: float,
        dt_s: float = 600.0,
        unb_severity: float = 0.0,
        mis_severity: float = 0.0,
        lub_fail_sev: float = 0.0,
        anomaly_label: int = 0,
        add_sensor_noise: bool = True,
        quantize_rtd: bool = False,
        return_burst: bool = False,
    ) -> Tuple[Dict[str, float], Optional[Dict[str, np.ndarray]]]:
        """
        Avanza un paso de control/simulación (API stateful para Fase 5 MPC / contrafactuales).
        """
        hydro = self.evaluate_hydraulics(flow_gpm, speed_rpm, npsha_ft, is_on=is_on)
        drive = self.evaluate_prime_mover(hydro["torque_nm"], speed_rpm, is_on=is_on)

        # Viscosidad efectiva (promedio ponderado DE/NDE para acoplar ambos cojinetes)
        t_eff = 0.7 * self.t_couple_bearing + 0.3 * self.t_free_bearing
        mu_eff = LUBE_MU0 * np.exp(-LUBE_BETA * (t_eff - LUBE_T0))
        visc_r = mu_eff / LUBE_MU0

        kx = (K_BEARING_X_BASE / (1.0 + 1.5 * self.wear_accumulated)) * (visc_r ** 0.6)
        ky = kx * K_BEARING_Y_RATIO
        cx = C_BEARING_X_BASE * (visc_r ** 0.8)
        cy = cx * C_BEARING_Y_RATIO

        unb_ecc = UNBALANCE_ECCENTRICITY_BASE * (1.0 + 5.0 * self.wear_accumulated) * (1.0 + 1.2 * unb_severity)
        mis_force = mis_severity * 1500.0
        engine_2x_f = ENGINE_2X_FORCE_PER_NM * hydro["torque_nm"] if is_on else 0.0
        bpf_f = BPF_FORCE_COEFF_N * (0.25 + hydro.get("off_bep", 0.0)) if is_on else 0.0
        omega_rad_s = speed_rpm * (2.0 * np.pi / 60.0) if is_on else 0.0

        burst = self.solve_vibration_burst(
            omega=omega_rad_s, kx=kx, ky=ky, cx=cx, cy=cy,
            unbalance_ecc=unb_ecc, misalign_f_n=mis_force,
            engine_2x_f_n=engine_2x_f, bpf_f_n=bpf_f,
            f_radial_n=hydro["f_radial_n"], cavitation_sev=hydro["cavitation_severity"],
            is_on=is_on,
        )

        # Excentricidad total (acotada estática radial + dinámica 2D) -> acopla off-BEP a térmica y desgaste
        eps_dyn = np.sqrt(0.5 * (burst["rms_x_microns"] ** 2 + burst["rms_y_microns"] ** 2)) * 1e-6 / CLEARANCE_RADIAL_M
        eps_stat = 0.65 * np.tanh((hydro["f_radial_n"] / kx) / CLEARANCE_RADIAL_M) if is_on else 0.0
        eps_tot = float(np.clip(np.sqrt(eps_stat ** 2 + eps_dyn ** 2), 0.0, 0.90))

        self.t_free_bearing = self._step_thermal_lptn(
            t_cur=self.t_free_bearing, is_on=is_on, speed_rpm=speed_rpm, eps_tot=eps_tot,
            t_oil_in=t_oil_in, t_amb=temp_ambient, p_lub_psi=p_lub_psi, dt_s=dt_s,
            a_speed=THERMAL_NDE_A_SPEED, k_oil_on=THERMAL_NDE_K_OIL_ON,
            k_oil_off=THERMAL_NDE_K_OIL_OFF, k_amb=THERMAL_NDE_K_AMB,
            extra_heat_k_s=0.0,
        )
        self.t_couple_bearing = self._step_thermal_lptn(
            t_cur=self.t_couple_bearing, is_on=is_on, speed_rpm=speed_rpm, eps_tot=eps_tot,
            t_oil_in=t_oil_in, t_amb=temp_ambient, p_lub_psi=p_lub_psi, dt_s=dt_s,
            a_speed=THERMAL_DE_A_SPEED, k_oil_on=THERMAL_DE_K_OIL_ON,
            k_oil_off=THERMAL_DE_K_OIL_OFF, k_amb=THERMAL_DE_K_AMB,
            extra_heat_k_s=mis_severity * THERMAL_MISALIGN_HEAT_K_S,
        )

        # Ley de Archard PURAMENTE FÍSICA (sin atajo exógeno anom_stress; bisagras softplus para SQP)
        if is_on and speed_rpm >= 100.0:
            t_max = max(self.t_free_bearing, self.t_couple_bearing)
            temp_stress = _softplus(t_max - TEMP_THRESHOLD_WEAR, SOFTPLUS_BETA_TEMP)
            vib_stress = _softplus(eps_tot - EPS_ORBIT_NOMINAL, SOFTPLUS_BETA_VIB)
            cav_stress = burst["cav_acc_rms_m_s2"]
            dw = (
                ARCHARD_K_BASE
                + ARCHARD_K_TEMP * temp_stress
                + ARCHARD_K_VIB * vib_stress
                + ARCHARD_K_CAV_ACC * cav_stress
            ) * (speed_rpm / SPEED_NOMINAL_RPM) * dt_s
            self.wear_accumulated = min(WEAR_LIMIT, self.wear_accumulated + dw)

        rul_percent = 100.0 * max(0.0, 1.0 - (self.wear_accumulated / WEAR_LIMIT))

        # Ruido independiente por canal de medición (corrige colinealidad X/Y)
        if add_sensor_noise and is_on:
            sig_rms = VIB_SENSOR_NOISE_PP_UM / (2.0 * np.sqrt(2.0))
            n_rms_x = self.rng.normal(0.0, sig_rms)
            n_rms_y = self.rng.normal(0.0, sig_rms)
            n_pk_x = self.rng.normal(0.0, VIB_SENSOR_NOISE_PP_UM)
            n_pk_y = self.rng.normal(0.0, VIB_SENSOR_NOISE_PP_UM)
            n_dp = self.rng.normal(0.0, 6.0)
            n_tau = self.rng.normal(0.0, 35.0)
            n_t_free = self.rng.normal(0.0, 0.25)
            n_t_couple = self.rng.normal(0.0, 0.25)
        else:
            n_rms_x = n_rms_y = n_pk_x = n_pk_y = n_dp = n_tau = n_t_free = n_t_couple = 0.0

        t_free_out = self.t_free_bearing + n_t_free
        t_couple_out = self.t_couple_bearing + n_t_couple
        if quantize_rtd:
            t_free_out = round(t_free_out / RTD_QUANTIZATION_C) * RTD_QUANTIZATION_C
            t_couple_out = round(t_couple_out / RTD_QUANTIZATION_C) * RTD_QUANTIZATION_C

        dp_out = max(0.0, hydro["delta_p_psi"] + n_dp) if is_on else 0.0
        tau_out = max(0.0, hydro["torque_nm"] + n_tau) if is_on else 0.0

        obs = {
            "timestamp_step": self.step_count,
            "pump_on": int(is_on),
            "speed_rpm": round(speed_rpm, 2),
            "engine_rpm": round(drive["engine_rpm"], 2),
            "flow_gpm": round(flow_gpm, 2),
            "head_ft": round(hydro["head_ft"], 2),
            "suction_pressure_psi": round(suction_psi, 2),
            "discharge_pressure_psi": round(suction_psi + dp_out, 2),
            "delta_p_psi": round(dp_out, 2),
            "torque_nm": round(tau_out, 2),
            "shaft_power_kw": round(drive["shaft_power_kw"], 2),
            "shaft_power_hp": round(drive["shaft_power_hp"], 2),
            "engine_power_kw": round(drive["engine_power_kw"], 2),
            "f_radial_n": round(hydro["f_radial_n"], 2),
            "k_bearing_x_n_m": round(kx, 1),
            "c_bearing_x_ns_m": round(cx, 1),
            "eps_orbit_tot": round(eps_tot, 4),
            "lube_pressure_psi": round(p_lub_psi, 2),
            "lube_oil_inlet_temp_c": round(t_oil_in, 2),
            "ambient_temp_c": round(temp_ambient, 2),
            "temp_bearing_free_c": round(t_free_out, 2),
            "temp_bearing_couple_c": round(t_couple_out, 2),
            "vib_rms_x_microns": round(max(0.0, burst["rms_x_microns"] + n_rms_x), 3),
            "vib_rms_y_microns": round(max(0.0, burst["rms_y_microns"] + n_rms_y), 3),
            "vib_pk_x_microns": round(max(0.0, burst["pk_x_microns"] + n_pk_x), 3),
            "vib_pk_y_microns": round(max(0.0, burst["pk_y_microns"] + n_pk_y), 3),
            "unbalance_severity": round(unb_severity, 3),
            "misalignment_severity": round(mis_severity, 3),
            "lube_failure_severity": round(lub_fail_sev, 3),
            "cavitation_severity": round(hydro["cavitation_severity"], 3),
            "anomaly_label": int(anomaly_label),
            "accumulated_wear": round(self.wear_accumulated, 6),
            "rul_percent": round(rul_percent, 2),
        }

        if return_burst:
            burst["meta"] = np.array([
                omega_rad_s, kx, ky, cx, cy, unb_ecc, mis_force,
                engine_2x_f, bpf_f, hydro["f_radial_n"], hydro["cavitation_severity"],
            ], dtype=np.float64)

        self.step_count += 1
        return obs, (burst if return_burst else None)

    def run_simulation(
        self,
        days: float = 30.0,
        dt_macro_min: float = 10.0,
        scenario: str = "healthy",
        save_bursts: bool = True,
        burst_every_steps: int = 6,
        operating_profile: Optional[pd.DataFrame] = None,
        add_sensor_noise: bool = True,
        quantize_rtd: bool = False,
        t_init_free_c: float = 75.0,
        t_init_couple_c: float = 81.0,
    ) -> Tuple[pd.DataFrame, Dict[int, Dict[str, np.ndarray]]]:
        """Ejecuta la co-simulación multiescala llamando a `reset()` y `step()`."""
        dt_macro_s = dt_macro_min * 60.0
        self.reset(t_free_c=t_init_free_c, t_couple_c=t_init_couple_c, wear=0.0)

        if operating_profile is not None:
            n_steps = len(operating_profile)
            time_days = np.arange(n_steps, dtype=np.float64) * (dt_macro_min / 1440.0)
            days = float(time_days[-1]) if n_steps > 1 else days
            on_arr = operating_profile["on"].to_numpy(dtype=int)
            rpm_arr = operating_profile["speed_rpm"].to_numpy(dtype=np.float64)
            flow_arr = operating_profile["flow_gpm"].to_numpy(dtype=np.float64)
            ps_arr = operating_profile["suction_psi"].to_numpy(dtype=np.float64)
            toil_arr = operating_profile["t_oil_in_c"].to_numpy(dtype=np.float64)
        else:
            n_steps = int(round(days * 24.0 * (60.0 / dt_macro_min)))
            time_days = np.arange(n_steps, dtype=np.float64) * (dt_macro_min / 1440.0)
            on_arr = np.ones(n_steps, dtype=int)
            rpm_arr = flow_arr = ps_arr = toil_arr = None

        records = []
        burst_data = {}

        for step_idx in range(n_steps):
            current_day = float(time_days[step_idx])
            cycle_diurnal = np.sin(2.0 * np.pi * current_day)

            if operating_profile is not None:
                is_on = int(on_arr[step_idx])
                speed_rpm = float(rpm_arr[step_idx]) if is_on else 0.0
                flow_gpm = float(flow_arr[step_idx]) if is_on else 0.0
                suction_psi = float(ps_arr[step_idx])
                t_oil_in = float(toil_arr[step_idx])
            else:
                is_on = 1
                speed_rpm = SPEED_OPERATING_MEDIAN_RPM + 45.0 * cycle_diurnal + self.rng.normal(0.0, 5.0)
                valve_mult = 1.0 + 0.16 * np.cos(2.0 * np.pi * current_day * 0.5)
                flow_gpm = self.solve_system_operating_point(speed_rpm, valve_resistance_mult=valve_mult)
                flow_gpm = float(np.clip(flow_gpm + self.rng.normal(0.0, 15.0), 1200.0, 4000.0))
                suction_psi = SUCTION_PRESSURE_BASE_PSI + 40.0 * np.sin(2.0 * np.pi * current_day * 0.3) + self.rng.normal(0.0, 4.0)
                t_oil_in = LUBE_OIL_INLET_TEMP_BASE_C + 2.5 * np.sin(2.0 * np.pi * current_day - np.pi / 2.0) + self.rng.normal(0.0, 0.25)

            p_lub_psi = LUBE_PRESSURE_BASE_PSI + (self.rng.normal(0.0, 0.4) if add_sensor_noise else 0.0)
            temp_ambient = AMBIENT_TEMP_BASE_C + 3.5 * np.sin(2.0 * np.pi * current_day - np.pi / 2.0)
            if add_sensor_noise:
                temp_ambient += self.rng.normal(0.0, 0.25)
            npsha_ft = NPSHA_BASELINE_FT + (self.rng.normal(0.0, 1.0) if add_sensor_noise else 0.0)

            unb_severity = 0.0
            mis_severity = 0.0
            lub_fail_sev = 0.0
            anomaly_label = 0

            if scenario == "unbalance_progression" and current_day > (days * 0.35):
                progress = (current_day - days * 0.35) / max(days * 0.65, 1e-6)
                unb_severity = float(np.clip(progress * 3.0, 0.0, 3.0))
                anomaly_label = 1

            elif scenario == "misalignment_progression" and current_day > (days * 0.30):
                progress = (current_day - days * 0.30) / max(days * 0.70, 1e-6)
                mis_severity = float(np.clip(progress * 3.0, 0.0, 3.0))
                anomaly_label = 2

            elif scenario == "lube_pressure_drop" and current_day > (days * 0.40):
                progress = (current_day - days * 0.40) / max(days * 0.60, 1e-6)
                lub_fail_sev = float(np.clip(progress * 3.0, 0.0, 3.0))
                p_lub_psi = max(8.0, p_lub_psi - lub_fail_sev * 9.5)
                anomaly_label = 3

            elif scenario == "cavitation_cycle" and current_day > (days * 0.25):
                if is_on:
                    flow_gpm = min(flow_gpm, 1150.0 + self.rng.normal(0.0, 25.0))
                    npsha_ft = 22.0 + self.rng.normal(0.0, 1.0)
                anomaly_label = 4

            elif scenario == "compound_unb_lube" and current_day > (days * 0.30):
                progress = (current_day - days * 0.30) / max(days * 0.70, 1e-6)
                unb_severity = float(np.clip(progress * 2.2, 0.0, 2.2))
                if current_day > (days * 0.50):
                    p2 = (current_day - days * 0.50) / max(days * 0.50, 1e-6)
                    lub_fail_sev = float(np.clip(p2 * 2.5, 0.0, 2.5))
                    p_lub_psi = max(10.0, p_lub_psi - lub_fail_sev * 8.5)
                anomaly_label = 5

            elif scenario == "ood_extreme_stress":
                if is_on:
                    if int(current_day) % 4 == 0:
                        speed_rpm = 3300.0 + self.rng.normal(0.0, 10.0)
                    elif int(current_day) % 4 == 2:
                        speed_rpm = 3950.0 + self.rng.normal(0.0, 10.0)
                    flow_gpm = self.solve_system_operating_point(speed_rpm, valve_resistance_mult=1.0)
                if current_day > days * 0.5:
                    progress = (current_day - days * 0.5) / max(days * 0.5, 1e-6)
                    mis_severity = float(np.clip(progress * 2.0, 0.0, 2.0))
                    anomaly_label = 6

            want_burst = bool(save_bursts and is_on and (step_idx % burst_every_steps == 0))
            obs, burst = self.step(
                is_on=is_on, speed_rpm=speed_rpm, flow_gpm=flow_gpm,
                suction_psi=suction_psi, p_lub_psi=p_lub_psi,
                t_oil_in=t_oil_in, temp_ambient=temp_ambient, npsha_ft=npsha_ft,
                dt_s=dt_macro_s, unb_severity=unb_severity, mis_severity=mis_severity,
                lub_fail_sev=lub_fail_sev, anomaly_label=anomaly_label,
                add_sensor_noise=add_sensor_noise, quantize_rtd=quantize_rtd,
                return_burst=want_burst,
            )
            obs["time_days"] = round(current_day, 5)
            records.append(obs)
            if want_burst and burst is not None:
                burst_data[step_idx] = burst

        df_macro = pd.DataFrame(records)
        # Reordenar time_days junto a timestamp_step
        cols = ["timestamp_step", "time_days"] + [c for c in df_macro.columns if c not in ("timestamp_step", "time_days")]
        return df_macro[cols], burst_data
