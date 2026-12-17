"""
Configuración y Parámetros Físicos del Simulador Multifísico (v2.1 — Auditado Control + E&I)
Calibrado con:
  1. Curvas certificadas Sulzer Bingham 8x10x13B MSD (6 etapas), Curve No. 57060
  2. Identificación de sistemas sobre telemetría real histórica de la Bomba 9 (MB9)
     de la Estación Miraflores — OCENSA (60 días, 1 min, 56 ciclos arranque/parada).
  3. Parches v2.1 de auditoría de Control y Eléctrica/Instrumentación:
     - Anisotropía X/Y real de cojinetes (Y/X ~ 1.155) y ruido independiente por canal
     - Cavitación cinemáticamente consistente (modos en banda 400-1050 Hz vía EDO Jeffcott)
     - Armónico 6X BPF y fondo 2X acoplado a torque (combustión CAT 16 cil.)
     - Empuje radial corregido por etapa (H/6) acoplado a excentricidad total
     - Ley de Archard puramente física (sin atajo exógeno anom_stress) con softplus suave
     - Curva del sistema de oleoducto H_sys(Q) y API reset()/step() para Fase 5
"""

import numpy as np

# ==============================================================================
# 1. PARÁMETROS DEL FLUIDO BOMBEADO (CRUDO DE PIPELINE)
# ==============================================================================
FLUID_SG = 0.903                     # Gravedad específica (Crudo Cusiana/Miraflores)
FLUID_DENSITY = FLUID_SG * 1000.0    # kg/m^3 (903 kg/m^3)
FLUID_VISCOSITY_CP = 33.3            # cP corregido a temperatura de bombeo
FLUID_VISCOSITY_PA_S = 33.3e-3       # Pa·s (0.0333 Pa·s)
GRAVITY = 9.80665                    # m/s^2

# ==============================================================================
# 2. PARÁMETROS HIDRÁULICOS DE LA BOMBA SULZER BINGHAM (CALIBRADOS MB9)
# ==============================================================================
PUMP_STAGES = 6                      # 6 etapas en serie
IMPELLER_VANES = 6                   # 6 álabes por rodete (BPF = 6X ~ 386 Hz)
SPEED_NOMINAL_RPM = 3820.0           # RPM nominal de placa Sulzer
SPEED_NOMINAL_RAD_S = SPEED_NOMINAL_RPM * (2.0 * np.pi / 60.0)  # ~400.03 rad/s
SPEED_OPERATING_MEDIAN_RPM = 3856.0  # Mediana real operativa en Miraflores MB9

FLOW_RATED_GPM = 3226.0              # GPM nominal (Rated / BEP Sulzer)
FLOW_BEP_GPM = 3226.0                # Best Efficiency Point en crudo (3226 GPM)
FLOW_OPERATING_MEDIAN_GPM = 2570.0   # Mediana real operativa en MB9 (~3670 BPH)
FLOW_MCSF_GPM = 1425.0               # Minimum Continuous Stable Flow (Flujo mínimo)
FLOW_MAX_GPM = 4500.0                # Caudal máximo antes de cavitación/run-out

HEAD_RATED_FT = 3717.0               # Pies de cabeza a 3820 RPM en crudo 33.3 cP
HEAD_SHUTOFF_FT = 4550.0             # Cabeza a caudal cero (Shutoff)
POWER_RATED_BHP = 3435.0             # BHP nominal Sulzer
EFFICIENCY_RATED = 0.7960            # 79.60% eficiencia hidráulica nominal

# Polinomio cuadrático fábrica Sulzer No. 57060 @ 3820 RPM (válido hasta Q=0)
POLY_H_A0 = 4550.0
POLY_H_A1 = -0.0248
POLY_H_A2 = -7.21e-5
HEAD_CALIBRATION_SCALE = 1.012

# Curva de resistencia del sistema de oleoducto (para acoplamiento Q-Omega en Fase 5)
# H_sys(Q) = H_STATIC_FT + K_PIPE_FT_PER_GPM2 * Q^2  (pasa por H ~ 4140 ft @ Q=2570 GPM)
PIPELINE_H_STATIC_FT = 1850.0
PIPELINE_K_FRIC = 3.46e-4            # ft / GPM^2

# Presión de succión y NPSH (calibrado con PI_420903 de MB9)
SUCTION_PRESSURE_BASE_PSI = 275.5    # Mediana real succión MB9 (p5-p95: 179-433 psig)
NPSHR_RATED_FT = 45.0                # NPSH requerido a caudal nominal
NPSHA_BASELINE_FT = 65.0             # NPSH disponible base

# Geometría del rodete (Impeller 12.38" rated)
IMPELLER_DIA_M = 12.38 * 0.0254      # 0.3144 m diámetro exterior rodete D2
IMPELLER_WIDTH_M = 0.035             # 35 mm ancho de salida rodete b2
RADIAL_THRUST_COEFF = 0.36           # Coeficiente Kr de empuje radial (Gülich)

# ==============================================================================
# 3. TREN DE POTENCIA: MOTOR CATERPILLAR 16 CIL + CAJA MULTIPLICADORA 4:1
# ==============================================================================
GEARBOX_RATIO = 4.0012               # Relación multiplicadora real (3856 / 964 RPM)
GEARBOX_EFFICIENCY = 0.985           # Eficiencia mecánica caja multiplicadora helicoidal
TORQUE_RATED_NM = 6325.0             # Torque nominal de placa Sulzer (4665 lb·ft)
# Modelo de torque calibrado en eje bomba: tau_nm = (rpm/60)^2 * (C0 + C1 * Q_norm/Q_BEP)
TORQUE_COEF_C0 = 0.3828
TORQUE_COEF_C1 = 1.5579
# Fondo 2X por combustión CAT 16 cil (8*f_eng = 2*f_pump): pequeña fuerza acoplada a torque
ENGINE_2X_FORCE_PER_NM = 0.022       # N por N·m de torque (~145 N base, muy inferior a desalineación)

# ==============================================================================
# 4. SUBSISTEMA ROTODINÁMICO DE JEFFCOTT 2D ANISOTRÓPICO (CALIBRADO MB9)
# ==============================================================================
ROTOR_MASS = 180.0                   # kg (eje + 6 rodetes Sulzer MSD)
BEARING_SPAN_M = 1.65                # m distancia entre cojinetes
SHAFT_DIAMETER_M = 0.095             # 95 mm diámetro del eje de acero forjado
CLEARANCE_RADIAL_M = 90.0e-6         # 90 micras de holgura radial cojinete (c)

# Rigidez y amortiguamiento hidrodinámico nominal a T0 = 40 °C (anisotrópico Y < X -> vib Y > X)
K_BEARING_X_BASE = 8.8e7             # N/m eje X
K_BEARING_Y_RATIO = 0.945            # K_y / K_x -> reproduce relación real MB9 Y/X ~ 1.154 cerca de omega_n
C_BEARING_X_BASE = 4.2e4             # N·s/m eje X
C_BEARING_Y_RATIO = 0.945            # C_y / C_x

# Excentricidad base calibrada con sondas Bently Nevada VI_420922A/B (~21.5 X / 24.8 Y um pk-pk)
UNBALANCE_ECCENTRICITY_BASE = 3.90e-6  # m (3.90 um)
VIB_SENSOR_NOISE_PP_UM = 0.446       # Ruido de medición pk-pk macro observado en MB9 (um)
PROBE_NOISE_MICRO_M = 0.18e-6        # Ruido electrónico realista en ráfagas Bently (~0.18 um RMS)
BPF_FORCE_COEFF_N = 180.0            # Fuerza armónica 6X BPF base fuera de BEP (N)
EPS_ORBIT_NOMINAL = 0.315            # Excentricidad total sana de referencia MB9 (estática + dinámica)

# Micro-muestreo dinámico para la PINN
SAMPLING_FREQ_HZ = 2560              # Hz (Nyquist = 1280 Hz; cubre 1X, 2X, 6X BPF y banda cav 400-1050 Hz)
BURST_DURATION_S = 1.0               # 1 segundo = 2560 puntos por ráfaga
BURST_POINTS = int(SAMPLING_FREQ_HZ * BURST_DURATION_S)

# ==============================================================================
# 5. SUBSISTEMA TÉRMICO Y LUBRICACIÓN (LPTN — CALIBRADO MB9, R2 > 0.964)
# ==============================================================================
LUBE_MU0 = 0.046                     # Pa·s a 40 °C (ISO VG 46)
LUBE_T0 = 40.0                       # °C temperatura de referencia
LUBE_BETA = 0.034                    # 1/°C coeficiente de viscosidad térmica

LUBE_PRESSURE_BASE_PSI = 41.3        # psi presión nominal sistema lubricación MB9
LUBE_PRESSURE_MIN_PSI = 25.0         # psi límite operativo inferior (Fase 5)
LUBE_PRESSURE_MAX_PSI = 55.0         # psi límite operativo superior (Fase 5)
LUBE_OIL_INLET_TEMP_BASE_C = 37.3    # °C mediana salida enfriador aceite (TI_420952)
AMBIENT_TEMP_BASE_C = 25.6           # °C temperatura ambiente base Miraflores

# Parámetros LPTN identificados sobre 87,280 min (56 arranques/paradas):
THERMAL_DE_A_SPEED = 0.168617        # K/s @ velocidad nominal y mu0 (DE — TI_420938)
THERMAL_DE_K_OIL_ON = 0.0017843      # 1/s (tau_on ~ 8.5 min)
THERMAL_DE_K_OIL_OFF = 3.975e-5      # 1/s (tau_off ~ 74.1 min)
THERMAL_DE_K_AMB = 0.0001852         # 1/s

THERMAL_NDE_A_SPEED = 0.144820       # K/s @ velocidad nominal y mu0 (NDE — TI_420939)
THERMAL_NDE_K_OIL_ON = 0.0020173     # 1/s (tau_on ~ 7.7 min)
THERMAL_NDE_K_OIL_OFF = 9.435e-5     # 1/s (tau_off ~ 69.1 min)
THERMAL_NDE_K_AMB = 0.0001468        # 1/s

THERMAL_MISALIGN_HEAT_K_S = 0.0045   # Calor adicional por desalineación en acople (K/s por sev.)
RTD_QUANTIZATION_C = 5.0 / 9.0       # Cuantización real 1.0 °F = 0.5556 °C de RTDs MB9

# ==============================================================================
# 6. SUBSISTEMA TRIBOLÓGICO Y DESGASTE DINÁMICO (ARCHARD PURAMENTE FÍSICO — RUL)
# ==============================================================================
# Sin atajo exógeno anom_stress: todo desgaste emerge estrictamente de T, eps_tot y choques cav.
WEAR_LIMIT = 0.25                    # Límite adimensional de degradación crítica (RUL=0%)
ARCHARD_K_BASE = 2.0e-9              # Tasa base de desgaste sano por segundo a 3820 RPM
ARCHARD_K_TEMP = 1.8e-9              # Aceleración térmica (por °C sobre 88 °C, vía softplus)
ARCHARD_K_VIB = 1.4e-7               # Aceleración por excentricidad orbital total (sobre eps_0)
ARCHARD_K_CAV_ACC = 1.2e-8           # Aceleración por choques de cavitación (por m/s² RMS cav.)
TEMP_THRESHOLD_WEAR = 88.0           # °C umbral térmico (API 670 alarma ~90 °C)
SOFTPLUS_BETA_TEMP = 1.0             # Suavidad bisagra térmica para SQP (°C^-1)
SOFTPLUS_BETA_VIB = 40.0             # Suavidad bisagra orbital para SQP
