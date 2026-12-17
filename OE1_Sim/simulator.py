"""
Simulador Multifísico de Bombas de Oleoducto (v2 — OCENSA Sulzer Bingham MSD, Calibrado MB9)
Co-simulación multiescala (Macro + Micro 2560 Hz) acoplando:
  1. Hidráulica (curvas Sulzer No. 57060 calibradas en MB9 + leyes de afinidad + cavitación)
  2. Tren de potencia mecánico (Motor CAT + Caja multiplicadora 4:1, par/potencia al eje)
  3. Rotodinámica 2D de Jeffcott (solución analítica exacta para residuos PINN < 1e-10)
  4. Red térmica LPTN de cojinetes DE/NDE calibrada con transitorios reales de MB9 (R2 > 0.959)
  5. Degradación tribológica dinámica (Ley de Archard -> RUL)

Soporta tanto operación paramétrica autónoma como perfiles operativos reales/anonimizados de MB9.
"""

import numpy as np
import pandas as pd
from typing import Dict, Tuple, Optional

from config import (
    FLUID_SG, FLUID_DENSITY, GRAVITY,
    SPEED_NOMINAL_RPM, SPEED_OPERATING_MEDIAN_RPM,
    FLOW_BEP_GPM, FLOW_OPERATING_MEDIAN_GPM, FLOW_MCSF_GPM,
    POLY_H_A0, POLY_H_A1, POLY_H_A2, HEAD_CALIBRATION_SCALE,
    SUCTION_PRESSURE_BASE_PSI, NPSHR_RATED_FT, NPSHA_BASELINE_FT,
    IMPELLER_DIA_M, IMPELLER_WIDTH_M, RADIAL_THRUST_COEFF,
    GEARBOX_RATIO, GEARBOX_EFFICIENCY, TORQUE_BREAKAWAY_NM,
    TORQUE_COEF_C0, TORQUE_COEF_C1,
    ROTOR_MASS, CLEARANCE_RADIAL_M, K_BEARING_BASE, C_BEARING_BASE,
    UNBALANCE_ECCENTRICITY_BASE, VIB_SENSOR_NOISE_PP_UM, EPS_ORBIT_NOMINAL,
    SAMPLING_FREQ_HZ, BURST_DURATION_S, BURST_POINTS,
    LUBE_MU0, LUBE_T0, LUBE_BETA,
    LUBE_PRESSURE_BASE_PSI, LUBE_OIL_INLET_TEMP_BASE_C, AMBIENT_TEMP_BASE_C,
    THERMAL_DE_A_SPEED, THERMAL_DE_K_OIL_ON, THERMAL_DE_K_OIL_OFF, THERMAL_DE_K_AMB,
    THERMAL_NDE_A_SPEED, THERMAL_NDE_K_OIL_ON, THERMAL_NDE_K_OIL_OFF, THERMAL_NDE_K_AMB,
    THERMAL_MISALIGN_HEAT_K_S,
    WEAR_LIMIT, ARCHARD_K_BASE, ARCHARD_K_TEMP, ARCHARD_K_VIB, TEMP_THRESHOLD_WEAR,
)


class OCENSAPumpSimulator:
    """
    Gemelo Digital Subrogado de Caja Gris de la Bomba Sulzer Bingham 8x10x13B MSD (MB9).
    """

    def __init__(self, random_seed: int = 42):
        self.rng = np.random.RandomState(random_seed)
        self.burst_time = np.linspace(0, BURST_DURATION_S, BURST_POINTS, endpoint=False)

    def evaluate_hydraulics(self, flow_gpm: float, speed_rpm: float,
                            npsha_ft: float, is_on: int = 1) -> Dict[str, float]:
        """
        Respuesta hidráulica basada en curvas Sulzer No. 57060 y leyes de afinidad,
        calibrada con presión diferencial y torquímetro reales de MB9.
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

        # Torque al eje calibrado con MI_420901 (MAPE 5.87%) + fricción estática de arranque
        torque_static = TORQUE_BREAKAWAY_NM * np.exp(-speed_rpm / 150.0)
        torque_hydro = ((speed_rpm / 60.0) ** 2) * (
            TORQUE_COEF_C0 + TORQUE_COEF_C1 * (q_equiv / FLOW_BEP_GPM)
        )
        total_torque = torque_static + max(torque_hydro, 0.0)

        # Empuje hidráulico radial por operación fuera del BEP
        head_m = head_ft * 0.3048
        f_rad_mag = (
            RADIAL_THRUST_COEFF
            * abs(1.0 - (flow_gpm / FLOW_BEP_GPM) ** 2)
            * (FLUID_DENSITY * GRAVITY * head_m * IMPELLER_DIA_M * IMPELLER_WIDTH_M)
        )
        f_radial_n = min(f_rad_mag, 15000.0)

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
            "npshr_ft": npshr_ft,
            "cavitation_active": cavitation_active,
            "cavitation_severity": cavitation_severity,
        }

    def evaluate_prime_mover(self, torque_nm: float, speed_rpm: float,
                             is_on: int = 1) -> Dict[str, float]:
        """
        Acoplamiento mecánico del tren de potencia real de Miraflores MB9:
        Motor Caterpillar (CAT) + Caja multiplicadora 4:1 -> Eje de bomba Sulzer.
        """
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

    def solve_vibration_burst(self, omega: float, k_bearing: float, c_bearing: float,
                              unbalance_ecc: float, misalign_f_n: float, f_radial_n: float,
                              cavitation_sev: float, is_on: int = 1) -> Dict[str, np.ndarray]:
        """
        Solución dinámica analítica exacta del sistema 2D de Jeffcott (residuo EDO < 1e-10).
        """
        t = self.burst_time
        m = ROTOR_MASS

        if not is_on or omega < 10.0:
            z = np.zeros(BURST_POINTS, dtype=np.float64)
            return {
                "time_s": t,
                "x_m": z, "y_m": z,
                "vx_m_s": z, "vy_m_s": z,
                "ax_m_s2": z, "ay_m_s2": z,
                "x_microns": z, "y_microns": z,
                "r_orbit_microns": z,
                "rms_x_microns": 0.0, "rms_y_microns": 0.0,
                "pk_x_microns": 0.0, "pk_y_microns": 0.0,
            }

        # Componente 1X (Desbalance a frecuencia omega)
        f1 = m * unbalance_ecc * (omega ** 2)
        den1 = np.sqrt((k_bearing - m * (omega ** 2)) ** 2 + (c_bearing * omega) ** 2)
        x1 = f1 / den1
        phi1 = np.arctan2(c_bearing * omega, k_bearing - m * (omega ** 2))

        # Componente 2X (Desalineación a frecuencia 2*omega)
        f2 = misalign_f_n
        den2 = np.sqrt((k_bearing - m * ((2.0 * omega) ** 2)) ** 2 + (c_bearing * 2.0 * omega) ** 2)
        x2 = f2 / den2
        phi2 = np.arctan2(c_bearing * 2.0 * omega, k_bearing - m * ((2.0 * omega) ** 2))

        x_dyn = x1 * np.cos(omega * t - phi1) + x2 * np.cos(2.0 * omega * t - phi2)
        vx = -omega * x1 * np.sin(omega * t - phi1) - 2.0 * omega * x2 * np.sin(2.0 * omega * t - phi2)
        ax = -(omega ** 2) * x1 * np.cos(omega * t - phi1) - 4.0 * (omega ** 2) * x2 * np.cos(2.0 * omega * t - phi2)

        y_dyn = x1 * np.sin(omega * t - phi1) + x2 * np.sin(2.0 * omega * t - phi2)
        vy = omega * x1 * np.cos(omega * t - phi1) + 2.0 * omega * x2 * np.cos(2.0 * omega * t - phi2)
        ay = -(omega ** 2) * x1 * np.sin(omega * t - phi1) - 4.0 * (omega ** 2) * x2 * np.sin(2.0 * omega * t - phi2)

        # Micro-impactos estocásticos de cavitación
        if cavitation_sev > 0.0:
            x_dyn += self.rng.normal(0.0, cavitation_sev * 0.5e-6, BURST_POINTS)
            y_dyn += self.rng.normal(0.0, cavitation_sev * 0.5e-6, BURST_POINTS)
            ax += self.rng.normal(0.0, cavitation_sev * 8.0, BURST_POINTS)
            ay += self.rng.normal(0.0, cavitation_sev * 8.0, BURST_POINTS)

        x_m = x_dyn + (f_radial_n / k_bearing)
        y_m = y_dyn - (m * GRAVITY / k_bearing)

        x_microns = x_dyn * 1e6
        y_microns = y_dyn * 1e6
        r_orbit_microns = np.sqrt(x_microns ** 2 + y_microns ** 2)

        rms_x = float(np.sqrt(np.mean(x_microns ** 2)))
        rms_y = float(np.sqrt(np.mean(y_microns ** 2)))
        pk_x = float(np.max(x_microns) - np.min(x_microns))
        pk_y = float(np.max(y_microns) - np.min(y_microns))

        return {
            "time_s": t,
            "x_m": x_m, "y_m": y_m,
            "vx_m_s": vx, "vy_m_s": vy,
            "ax_m_s2": ax, "ay_m_s2": ay,
            "x_microns": x_microns, "y_microns": y_microns,
            "r_orbit_microns": r_orbit_microns,
            "rms_x_microns": rms_x, "rms_y_microns": rms_y,
            "pk_x_microns": pk_x, "pk_y_microns": pk_y,
        }

    def _step_thermal_lptn(self, t_cur: float, is_on: int, speed_rpm: float,
                           eps_orbit: float, t_oil_in: float, t_amb: float,
                           p_lub_psi: float, dt_s: float,
                           a_speed: float, k_oil_on: float, k_oil_off: float, k_amb: float,
                           extra_heat_k_s: float = 0.0) -> float:
        """
        Integración exponencial sub-pasada (pasos <= 60 s) de la EDO térmica LPTN
        calibrada sobre los transitorios reales de Miraflores MB9.
        El sub-paso evita sobreimpulsos numéricos en arranques en frío cuando mu(T) cambia rápido.
        """
        n_sub = max(1, int(np.ceil(dt_s / 60.0)))
        dt_sub = dt_s / n_sub
        t_val = float(t_cur)
        rpm_r = speed_rpm / SPEED_NOMINAL_RPM
        orb_factor = np.sqrt(1.0 - EPS_ORBIT_NOMINAL ** 2) / np.sqrt(1.0 - eps_orbit ** 2)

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

    def run_simulation(
        self,
        days: float = 30.0,
        dt_macro_min: float = 10.0,
        scenario: str = "healthy",
        save_bursts: bool = True,
        burst_every_steps: int = 6,
        operating_profile: Optional[pd.DataFrame] = None,
        add_sensor_noise: bool = True,
        t_init_free_c: float = 75.0,
        t_init_couple_c: float = 81.0,
    ) -> Tuple[pd.DataFrame, Dict[int, Dict[str, np.ndarray]]]:
        """
        Ejecuta la co-simulación multiescala para un escenario determinado.
        Si se pasa `operating_profile` (DataFrame con columnas `on`, `speed_rpm`, `flow_gpm`,
        `suction_psi`, `t_oil_in_c`), utiliza esas condiciones de frontera reales/perturbadas.
        """
        dt_macro_s = dt_macro_min * 60.0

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
            n_steps = int(days * 24.0 * (60.0 / dt_macro_min))
            time_days = np.linspace(0.0, days, n_steps)
            on_arr = np.ones(n_steps, dtype=int)
            rpm_arr = None
            flow_arr = None
            ps_arr = None
            toil_arr = None

        t_free_bearing = float(t_init_free_c)      # NDE / exterior (TI_420939)
        t_couple_bearing = float(t_init_couple_c)  # DE / interior (TI_420938)
        wear_accumulated = 0.0

        records = []
        burst_data = {}

        for step in range(n_steps):
            current_day = float(time_days[step])
            cycle_diurnal = np.sin(2.0 * np.pi * current_day)

            # 1. Condiciones de frontera operativas
            if operating_profile is not None:
                is_on = int(on_arr[step])
                speed_rpm = float(rpm_arr[step]) if is_on else 0.0
                flow_gpm = float(flow_arr[step]) if is_on else 0.0
                suction_psi = float(ps_arr[step])
                t_oil_in = float(toil_arr[step])
            else:
                is_on = 1
                speed_rpm = SPEED_OPERATING_MEDIAN_RPM + 45.0 * cycle_diurnal + self.rng.normal(0.0, 5.0)
                flow_gpm = FLOW_OPERATING_MEDIAN_GPM + 220.0 * np.cos(2.0 * np.pi * current_day * 0.5) + self.rng.normal(0.0, 15.0)
                flow_gpm = float(np.clip(flow_gpm, 1200.0, 4000.0))
                suction_psi = SUCTION_PRESSURE_BASE_PSI + 40.0 * np.sin(2.0 * np.pi * current_day * 0.3) + self.rng.normal(0.0, 4.0)
                t_oil_in = LUBE_OIL_INLET_TEMP_BASE_C + 2.5 * np.sin(2.0 * np.pi * current_day - np.pi / 2.0) + self.rng.normal(0.0, 0.25)

            p_lub_psi = LUBE_PRESSURE_BASE_PSI + (self.rng.normal(0.0, 0.4) if add_sensor_noise else 0.0)
            temp_ambient = AMBIENT_TEMP_BASE_C + 3.5 * np.sin(2.0 * np.pi * current_day - np.pi / 2.0)
            if add_sensor_noise:
                temp_ambient += self.rng.normal(0.0, 0.25)
            npsha_ft = NPSHA_BASELINE_FT + (self.rng.normal(0.0, 1.0) if add_sensor_noise else 0.0)

            # 2. Inyección de escenarios de falla (solo activos si la bomba está encendida)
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
                p_lub_psi = max(8.0, p_lub_psi - lub_fail_sev * 9.5)  # Caída severa hasta ~13 psi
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
                if current_day > days * 0.5:
                    progress = (current_day - days * 0.5) / max(days * 0.5, 1e-6)
                    mis_severity = float(np.clip(progress * 2.0, 0.0, 2.0))
                    anomaly_label = 6

            # 3. Hidráulica y Tren de Potencia (CAT + Caja 4:1)
            hydro = self.evaluate_hydraulics(flow_gpm, speed_rpm, npsha_ft, is_on=is_on)
            drive = self.evaluate_prime_mover(hydro["torque_nm"], speed_rpm, is_on=is_on)

            # 4. Viscosidad del lubricante y propiedades dinámicas de cojinetes
            mu_couple = LUBE_MU0 * np.exp(-LUBE_BETA * (t_couple_bearing - LUBE_T0))
            k_bearing = (K_BEARING_BASE / (1.0 + 1.5 * wear_accumulated)) * ((mu_couple / LUBE_MU0) ** 0.6)
            c_bearing = C_BEARING_BASE * ((mu_couple / LUBE_MU0) ** 0.8)

            unb_ecc = UNBALANCE_ECCENTRICITY_BASE * (1.0 + 6.0 * wear_accumulated) * (1.0 + 1.2 * unb_severity)
            mis_force = mis_severity * 1500.0  # Fuerza dinámica 2X (N)
            omega_rad_s = speed_rpm * (2.0 * np.pi / 60.0)

            # 5. Dinámica Vibracional Exacta (Micro-escala para PINN)
            burst = self.solve_vibration_burst(
                omega=omega_rad_s,
                k_bearing=k_bearing,
                c_bearing=c_bearing,
                unbalance_ecc=unb_ecc,
                misalign_f_n=mis_force,
                f_radial_n=hydro["f_radial_n"],
                cavitation_sev=hydro["cavitation_severity"],
                is_on=is_on,
            )

            if save_bursts and is_on and (step % burst_every_steps == 0):
                burst_data[step] = burst

            # 6. Actualización Térmica LPTN Calibrada (DE/Acople y NDE/Libre)
            eps_orbit = float(np.clip(burst["rms_x_microns"] * 1e-6 / CLEARANCE_RADIAL_M, 0.0, 0.85))
            t_free_bearing = self._step_thermal_lptn(
                t_cur=t_free_bearing, is_on=is_on, speed_rpm=speed_rpm, eps_orbit=eps_orbit,
                t_oil_in=t_oil_in, t_amb=temp_ambient, p_lub_psi=p_lub_psi, dt_s=dt_macro_s,
                a_speed=THERMAL_NDE_A_SPEED, k_oil_on=THERMAL_NDE_K_OIL_ON,
                k_oil_off=THERMAL_NDE_K_OIL_OFF, k_amb=THERMAL_NDE_K_AMB,
                extra_heat_k_s=0.0,
            )
            t_couple_bearing = self._step_thermal_lptn(
                t_cur=t_couple_bearing, is_on=is_on, speed_rpm=speed_rpm, eps_orbit=eps_orbit,
                t_oil_in=t_oil_in, t_amb=temp_ambient, p_lub_psi=p_lub_psi, dt_s=dt_macro_s,
                a_speed=THERMAL_DE_A_SPEED, k_oil_on=THERMAL_DE_K_OIL_ON,
                k_oil_off=THERMAL_DE_K_OIL_OFF, k_amb=THERMAL_DE_K_AMB,
                extra_heat_k_s=mis_severity * THERMAL_MISALIGN_HEAT_K_S,
            )

            # 7. Desgaste Dinámico de Archard y RUL (solo cuando opera)
            if is_on:
                temp_wear_stress = max(0.0, max(t_free_bearing, t_couple_bearing) - TEMP_THRESHOLD_WEAR)
                anom_stress = (
                    (unb_severity * 0.5)
                    + (mis_severity * 0.6)
                    + (lub_fail_sev * 1.0)
                    + (hydro["cavitation_severity"] * 0.8)
                )
                dw = (
                    ARCHARD_K_BASE
                    + ARCHARD_K_TEMP * temp_wear_stress
                    + ARCHARD_K_VIB * max(0.0, eps_orbit - EPS_ORBIT_NOMINAL)
                    + 2.5e-8 * anom_stress
                ) * (speed_rpm / SPEED_NOMINAL_RPM) * dt_macro_s
                wear_accumulated = min(WEAR_LIMIT, wear_accumulated + dw)
            rul_percent = 100.0 * max(0.0, 1.0 - (wear_accumulated / WEAR_LIMIT))

            # Ruido realista de sensores en la telemetría macro (no altera el estado físico interno)
            vib_noise_rms = (self.rng.normal(0.0, VIB_SENSOR_NOISE_PP_UM / (2.0 * np.sqrt(2.0))) if (add_sensor_noise and is_on) else 0.0)
            vib_noise_pk = (self.rng.normal(0.0, VIB_SENSOR_NOISE_PP_UM) if (add_sensor_noise and is_on) else 0.0)

            records.append({
                "timestamp_step": step,
                "time_days": round(current_day, 5),
                "pump_on": is_on,
                "speed_rpm": round(speed_rpm, 2),
                "engine_rpm": round(drive["engine_rpm"], 2),
                "flow_gpm": round(flow_gpm, 2),
                "head_ft": round(hydro["head_ft"], 2),
                "suction_pressure_psi": round(suction_psi, 2),
                "discharge_pressure_psi": round(suction_psi + hydro["delta_p_psi"], 2),
                "delta_p_psi": round(hydro["delta_p_psi"], 2),
                "torque_nm": round(hydro["torque_nm"], 2),
                "shaft_power_kw": round(drive["shaft_power_kw"], 2),
                "shaft_power_hp": round(drive["shaft_power_hp"], 2),
                "lube_pressure_psi": round(p_lub_psi, 2),
                "lube_oil_inlet_temp_c": round(t_oil_in, 2),
                "ambient_temp_c": round(temp_ambient, 2),
                "temp_bearing_free_c": round(t_free_bearing, 2),
                "temp_bearing_couple_c": round(t_couple_bearing, 2),
                "vib_rms_x_microns": round(max(0.0, burst["rms_x_microns"] + vib_noise_rms), 3),
                "vib_rms_y_microns": round(max(0.0, burst["rms_y_microns"] + vib_noise_rms), 3),
                "vib_pk_x_microns": round(max(0.0, burst["pk_x_microns"] + vib_noise_pk), 3),
                "vib_pk_y_microns": round(max(0.0, burst["pk_y_microns"] + vib_noise_pk), 3),
                "unbalance_severity": round(unb_severity, 3),
                "misalignment_severity": round(mis_severity, 3),
                "lube_failure_severity": round(lub_fail_sev, 3),
                "cavitation_severity": round(hydro["cavitation_severity"], 3),
                "anomaly_label": anomaly_label,
                "accumulated_wear": round(wear_accumulated, 6),
                "rul_percent": round(rul_percent, 2),
            })

        df_macro = pd.DataFrame(records)
        return df_macro, burst_data
