"""
Configuración y Parámetros Físicos del Simulador Multifísico (v2 — Calibrado MB9)
Calibrado con:
  1. Curvas certificadas Sulzer Bingham 8x10x13B MSD (6 etapas), Curve No. 57060
  2. Identificación de sistemas sobre telemetría real histórica de la Bomba 9 (MB9)
     de la Estación Miraflores — OCENSA (60 días, 1 min, 56 ciclos arranque/parada).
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

# Polinomio cuadrático fábrica Sulzer No. 57060 @ 3820 RPM (físicamente válido hasta Q=0)
# Factor de escala calibrado sobre MB9 (corrige sesgo de +19.4 psi -> MAPE ~3.0%)
POLY_H_A0 = 4550.0
POLY_H_A1 = -0.0248
POLY_H_A2 = -7.21e-5
HEAD_CALIBRATION_SCALE = 1.012

# Presión de succión y NPSH (calibrado con PI_420903 de MB9)
SUCTION_PRESSURE_BASE_PSI = 275.5    # Mediana real succión MB9 (p5-p95: 179-433 psig)
NPSHR_RATED_FT = 45.0                # NPSH requerido a caudal nominal
NPSHA_BASELINE_FT = 65.0             # NPSH disponible base

# Geometría del rodete (Impeller 12.38" rated)
IMPELLER_DIA_M = 12.38 * 0.0254      # 0.3144 m diámetro exterior rodete D2
IMPELLER_WIDTH_M = 0.035             # 35 mm ancho de salida rodete b2
RADIAL_THRUST_COEFF = 0.36           # Coeficiente Kr de empuje radial

# ==============================================================================
# 3. TREN DE POTENCIA: MOTOR CATERPILLAR + CAJA MULTIPLICADORA 4:1 (MB9 REAL)
# ==============================================================================
# Calibrado con SI_420913 (motor), SI_420916 (eje bomba), MI_420901 (torque) y JI_420901 (HP)
GEARBOX_RATIO = 4.0012               # Relación multiplicadora real (3856 / 964 RPM)
GEARBOX_EFFICIENCY = 0.985           # Eficiencia mecánica caja multiplicadora helicoidal
TORQUE_BREAKAWAY_NM = 542.0          # Fricción estática de arranque (400 lb·ft)
TORQUE_RATED_NM = 6325.0             # Torque nominal de placa Sulzer (4665 lb·ft)
# Modelo de torque calibrado en eje bomba: tau_nm = (rpm/60)^2 * (C0 + C1 * Q_norm/Q_BEP)
# Error validado sobre 55,738 min de MB9: MAPE = 5.87%
TORQUE_COEF_C0 = 0.3828
TORQUE_COEF_C1 = 1.5579
ROTOR_INERTIA_WET = 2.528            # kg·m^2 (WR^2 = 60 lb·ft^2)

# ==============================================================================
# 4. SUBSISTEMA ROTODINÁMICO DE JEFFCOTT (VIBRACIONES 2D MICRO — CALIBRADO MB9)
# ==============================================================================
ROTOR_MASS = 180.0                   # kg (eje + 6 rodetes Sulzer MSD)
BEARING_SPAN_M = 1.65                # m distancia entre cojinetes
SHAFT_DIAMETER_M = 0.095             # 95 mm diámetro del eje de acero forjado
CLEARANCE_RADIAL_M = 90.0e-6         # 90 micras de holgura radial cojinete (c)

# Rigidez y amortiguamiento hidrodinámico nominal a T0 = 40 °C
K_BEARING_BASE = 8.5e7               # N/m
C_BEARING_BASE = 4.2e4               # N·s/m
# Excentricidad base calibrada con sondas Bently Nevada VI_420922A/B (~23 um pk-pk @ 81 °C)
UNBALANCE_ECCENTRICITY_BASE = 3.91e-6  # m (3.91 um)
VIB_SENSOR_NOISE_PP_UM = 0.446       # Ruido de medición pk-pk observado en MB9 (um)
EPS_ORBIT_NOMINAL = 0.090            # Excentricidad orbital sana de referencia (R_rms / c)

# Micro-muestreo dinámico para la PINN
SAMPLING_FREQ_HZ = 2560              # Hz (captura 1X ~64 Hz, 2X ~128 Hz y armónicos)
BURST_DURATION_S = 1.0               # 1 segundo = 2560 puntos por ráfaga
BURST_POINTS = int(SAMPLING_FREQ_HZ * BURST_DURATION_S)

# ==============================================================================
# 5. SUBSISTEMA TÉRMICO Y LUBRICACIÓN (LPTN — CALIBRADO MB9, R2 > 0.959)
# ==============================================================================
# Viscosidad del aceite lubricante (Ley de Reynolds: mu(T) = mu0 * exp(-beta*(T - T0)))
LUBE_MU0 = 0.046                     # Pa·s a 40 °C (ISO VG 46)
LUBE_T0 = 40.0                       # °C temperatura de referencia
LUBE_BETA = 0.034                    # 1/°C coeficiente de viscosidad térmica

LUBE_PRESSURE_BASE_PSI = 41.3        # psi presión nominal sistema lubricación MB9
LUBE_OIL_INLET_TEMP_BASE_C = 37.3    # °C mediana salida enfriador aceite (TI_420952)
AMBIENT_TEMP_BASE_C = 25.6           # °C temperatura ambiente base Miraflores

# Parámetros LPTN normalizados por C_th, identificados sobre 87,280 min (56 arranques/paradas):
# dT/dt = q_fric(rpm, mu(T), eps) - k_oil(on, P_lub)*(T - T_oil_in) - k_amb*(T - T_amb)
# Cojinete Radial Interior / Lado Acople (DE — TI_420938, mediana 81.1 °C, R2=0.9590)
THERMAL_DE_A_SPEED = 0.168617        # K/s @ velocidad nominal y mu0
THERMAL_DE_K_OIL_ON = 0.0017843      # 1/s (tau_on ~ 8.5 min)
THERMAL_DE_K_OIL_OFF = 3.975e-5      # 1/s (tau_off ~ 74.1 min)
THERMAL_DE_K_AMB = 0.0001852         # 1/s

# Cojinete Radial Exterior / Lado Libre (NDE — TI_420939, mediana 75.0 °C, R2=0.9637)
THERMAL_NDE_A_SPEED = 0.144820       # K/s @ velocidad nominal y mu0
THERMAL_NDE_K_OIL_ON = 0.0020173     # 1/s (tau_on ~ 7.7 min)
THERMAL_NDE_K_OIL_OFF = 9.435e-5     # 1/s (tau_off ~ 69.1 min)
THERMAL_NDE_K_AMB = 0.0001468        # 1/s

# Término térmico adicional por desalineación en cojinete acople (K/s por unidad de severidad)
THERMAL_MISALIGN_HEAT_K_S = 0.0045

# ==============================================================================
# 6. SUBSISTEMA TRIBOLÓGICO Y DESGASTE DINÁMICO (ARCHARD — RUL)
# ==============================================================================
WEAR_LIMIT = 0.25                    # Límite adimensional de degradación crítica (RUL=0%)
ARCHARD_K_BASE = 2.0e-9              # Tasa base de desgaste por segundo a 3820 RPM
ARCHARD_K_TEMP = 3.5e-10             # Aceleración térmica sobre umbral de alarma
ARCHARD_K_VIB = 1.2e-8               # Aceleración por excentricidad orbital (R_rms / c)
# Umbral térmico ajustado a régimen real Miraflores (operación sana ~75-82 °C, alarma ~88-95 °C)
TEMP_THRESHOLD_WEAR = 88.0           # °C temperatura de inicio de degradación acelerada
