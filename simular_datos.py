import matplotlib
matplotlib.use('Agg')  # Headless backend to avoid Tkinter display errors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import os

# Set random seed for reproducibility
np.random.seed(42)

# Time setup: 3 months (90 days), 10 min frequency
# 10 min = 600 seconds
dt = 600  # seconds
readings_per_day = 24 * 6
total_days = 90
N = total_days * readings_per_day
t_days = np.linspace(0, total_days, N)
t_secs = t_days * 24 * 3600

# Base parameters
speed_base = 3000.0  # RPM
voltage_base = 460.0  # V
torque_base = 50.0   # N-m
pressure_base = 45.0  # psi
temp_ambient_base = 25.0  # °C

# Generate base operational variables with daily cycles
rpm_cycle = 50 * np.sin(2 * np.pi * t_days) + 20 * np.cos(2 * np.pi * 3 * t_days)
speed_nominal = speed_base + rpm_cycle + np.random.normal(0, 5, N)

voltage_nominal = voltage_base + 5 * np.sin(2 * np.pi * t_days * 0.5) + np.random.normal(0, 1.5, N)

load_cycle = 15 * np.sin(2 * np.pi * t_days - np.pi/4) + 10 * np.cos(2 * np.pi * 2 * t_days)
torque_nominal = torque_base + load_cycle + np.random.normal(0, 2, N)
torque_nominal = np.clip(torque_nominal, 10, 120)

# Lubricant pressure (base)
pressure_nominal = np.full(N, pressure_base) + np.random.normal(0, 0.5, N)

# Ambient temperature and lubricant inlet temp
temp_ambient = temp_ambient_base + 5 * np.sin(2 * np.pi * t_days - np.pi/2) + np.random.normal(0, 0.5, N)
temp_in = temp_ambient - 2.0 + np.random.normal(0, 0.2, N)

# Anomaly Severity Indicators (0: Sano, 1: Leve, 2: Moderado, 3: Crítico)
unbalance_sev = np.zeros(N, dtype=int)
lub_failure_sev = np.zeros(N, dtype=int)
misalignment_sev = np.zeros(N, dtype=int)
voltage_sag_active = np.zeros(N, dtype=int)
torque_overload_active = np.zeros(N, dtype=int)
system_status = np.ones(N, dtype=int)        # 1: Running, 0: Stopped
maintenance_action = np.zeros(N, dtype=int)   # 0: None, 1: Corrective, 2: Preventive

# --- DEFINING SHUTDOWNS & RAMPS ---
# Stop 1 (Corrective Maintenance): Day 28 to 29
idx_stop1_start = int(28 * readings_per_day)
idx_stop1_end = int(29 * readings_per_day)
# Stop 2 (Preventive Maintenance): Day 58 to 59
idx_stop2_start = int(58 * readings_per_day)
idx_stop2_end = int(59 * readings_per_day)

# --- INJECTING PHYSICAL ANOMALIES (RESOLVED BY INTERVENTIONS) ---
# Anomaly 1: Unbalance in free end (Days 20 to 28 - resolved by Stop 1 corrective action)
idx_unb_start = int(20 * readings_per_day)
idx_unb_end = idx_stop1_start
for i in range(idx_unb_start, idx_unb_end):
    progress = (i - idx_unb_start) / (idx_unb_end - idx_unb_start)
    if progress < 0.3: unbalance_sev[i] = 1
    elif progress < 0.7: unbalance_sev[i] = 2
    else: unbalance_sev[i] = 3

# Anomaly 2: Lubrication failure / Pressure drop (Days 40 to 58 - resolved by Stop 2 preventive action)
idx_lub_start = int(40 * readings_per_day)
idx_lub_end = idx_stop2_start
for i in range(idx_lub_start, idx_lub_end):
    progress = (i - idx_lub_start) / (idx_lub_end - idx_lub_start)
    if progress < 0.2:
        lub_failure_sev[i] = 1
        pressure_nominal[i] -= 10
    elif progress < 0.6:
        lub_failure_sev[i] = 2
        pressure_nominal[i] -= 22
    else:
        lub_failure_sev[i] = 3
        pressure_nominal[i] -= 32

# After Stop 2 (Preventive maintenance), we simulate a system upgrade: 
# a new filter and oil flush permanently improve the pressure baseline to 48 psi.
for i in range(idx_stop2_end, N):
    pressure_nominal[i] += 3.0  # Boost base pressure by 3 psi (oil system clean)

# Anomaly 3: Misalignment in coupled end (Days 65 to 90 - left unresolved to show wear progression)
idx_mis_start = int(65 * readings_per_day)
idx_mis_end = N
for i in range(idx_mis_start, idx_mis_end):
    progress = (i - idx_mis_start) / (idx_mis_end - idx_mis_start)
    if progress < 0.2: misalignment_sev[i] = 1
    elif progress < 0.6: misalignment_sev[i] = 2
    else: misalignment_sev[i] = 3

# --- INJECTING ELECTRICAL & OPERATIONAL ANOMALIES (NON-DAMAGE) ---
# Anomaly 4: Grid Voltage Sag (Day 15, lasts 4 hours)
idx_sag_start = int(15 * readings_per_day + 12 * 6)  # Starts at 12:00 PM
idx_sag_end = idx_sag_start + 4 * 6
voltage_nominal[idx_sag_start:idx_sag_end] = 380.0 + np.random.normal(0, 1.0, idx_sag_end - idx_sag_start)
voltage_sag_active[idx_sag_start:idx_sag_end] = 1

# Anomaly 5: Process Overload / Flow resistance jam (Day 45, lasts 8 hours)
idx_over_start = int(45 * readings_per_day + 8 * 6)
idx_over_end = idx_over_start + 8 * 6
torque_nominal[idx_over_start:idx_over_end] = 110.0 + np.random.normal(0, 1.5, idx_over_end - idx_over_start)
torque_overload_active[idx_over_start:idx_over_end] = 1

# --- APPLYING SHUTDOWNS & ACCELERATION RAMPS ---
# 1-hour ramp definition (6 steps of 10 min)
ramp_steps = 6

def apply_shutdown_profile(start_idx, end_idx, act_type):
    # Deceleration ramp (1 hour before shutdown)
    for step in range(ramp_steps):
        i = start_idx - ramp_steps + step
        factor = 1.0 - (step + 1) / (ramp_steps + 1)
        speed_nominal[i] *= factor
        voltage_nominal[i] *= factor
        torque_nominal[i] *= factor
        pressure_nominal[i] = pressure_nominal[i] * factor
        system_status[i] = 1
        maintenance_action[i] = act_type
        
    # Shutdown period
    for i in range(start_idx, end_idx):
        speed_nominal[i] = 0.0
        voltage_nominal[i] = 0.0
        torque_nominal[i] = 0.0
        pressure_nominal[i] = 0.0
        system_status[i] = 0
        maintenance_action[i] = act_type
        
    # Acceleration ramp (1 hour after shutdown ends)
    for step in range(ramp_steps):
        i = end_idx + step
        factor = (step + 1) / (ramp_steps + 1)
        speed_nominal[i] *= factor
        voltage_nominal[i] *= factor
        torque_nominal[i] *= factor
        pressure_nominal[i] = pressure_nominal[i] * factor
        system_status[i] = 1
        maintenance_action[i] = act_type

# Apply shutdown profiles (Stop 1 = Corrective (1), Stop 2 = Preventive (2))
apply_shutdown_profile(idx_stop1_start, idx_stop1_end, 1)
apply_shutdown_profile(idx_stop2_start, idx_stop2_end, 2)

pressure_nominal = np.clip(pressure_nominal, 0.0, 60.0)

# Simulate current based on torque, voltage, and running state
# Induction motor: I = sqrt(I_vacío^2 + K * (torque/V)^2) if running, else 0
I_vacoo = 8.0  # Amps
K_load = 180.0
current = np.zeros(N)
for i in range(N):
    if speed_nominal[i] > 10.0 and voltage_nominal[i] > 10.0:
        current_nom = np.sqrt(I_vacoo**2 + K_load * (torque_nominal[i] / voltage_nominal[i])**2)
        current[i] = current_nom + np.random.normal(0, 0.15)
    else:
        current[i] = 0.0

# Electrical losses in stator: P_loss = 3 * R_s * I^2
R_s = 0.55  # Stator resistance (ohms)
P_loss = 3 * R_s * current**2

# State variables to solve over time: T_free and T_couple
T_free = np.zeros(N)
T_couple = np.zeros(N)
R_free = np.zeros(N)
R_couple = np.zeros(N)
W = np.zeros(N)

# Initial conditions
T_free[0] = temp_ambient[0] + 15.0
T_couple[0] = temp_ambient[0] + 18.0

# Physical constants for heat transfer
m_bearing = 8.0  # kg
c_p_metal = 480.0  # J/kg-K (steel)
c_p_oil = 2000.0  # J/kg-K
rho_oil = 870.0  # kg/m^3
K_flow = 1.5e-5  # converts sqrt(psi) to m^3/s flow rate
K_fric_free = 1.8e-8
K_fric_couple = 2.0e-8
K_conduct = 0.08  # stator heat conduction to couple bearing
h_conv = 12.0  # W/m^2-K
A_bearing = 0.12  # m^2

# Viscosity parameters (Reynolds law)
mu0 = 0.046  # Pa-s (ISO VG 46 at 40C)
T0 = 40.0
beta = 0.035

# Bearing Clearance for orbit eccentricity calculation
c_clearance = 100.0e-6  # 100 microns clearance

# Mechanical Parameters (Jeffcott rotor)
m_r = 15.0  # kg
k0_b = 1.2e6  # N/m nominal bearing stiffness
c0_b = 2500.0  # N-s/m nominal bearing damping
e_free_base = 5.0e-6  # meters base unbalance
e_couple_base = 4.0e-6

# Dynamic Wear/Degradation Model parameters
W_limit = 0.20
K_base = 1.5e-8   # baseline wear accumulation rate per second
K_temp = 1.2e-9   # wear acceleration due to temperature (above threshold)
K_vib = 6.0e-8    # wear acceleration due to orbit deflection ratio
K_anom = 8.0e-8   # wear acceleration directly caused by active damages
T_th = 55.0       # temperature threshold for wear acceleration

W_state = 0.0

# Sub-stepping setup (stable timestep dt_sub = 10s)
sub_steps = 60
dt_sub = dt / sub_steps

print("Executing electro-thermal-mechanical dynamic-wear co-simulation loop...")

for i in range(1, N):
    # Fetch parameters at index i
    P_p = pressure_nominal[i]
    Q_lub = K_flow * np.sqrt(P_p) if P_p > 0 else 0.0
    T_i = temp_in[i]
    T_amb = temp_ambient[i]
    P_l = P_loss[i]
    mis_sev = misalignment_sev[i]
    unb_sev = unbalance_sev[i]
    
    # Interventions resets (Corrective and Preventive Maintenance)
    if i == idx_stop1_end:
        W_state = 0.0   # Corrective resets wear back to pristine (0.0)
    elif i == idx_stop2_end:
        W_state = 0.01  # Preventive restores bearing partially, resetting wear to 0.01
        
    # Ramping interpolation of speed over the 10 min step
    speed_start = speed_nominal[i-1]
    speed_end = speed_nominal[i]
    
    T_f = T_free[i-1]
    T_c = T_couple[i-1]
    
    # Sub-stepping loop
    for step in range(sub_steps):
        # Linear interpolation of speed during ramp step
        frac = (step + 1) / sub_steps
        speed_current = speed_start + frac * (speed_end - speed_start)
        omega = speed_current * (2 * np.pi / 60) # rad/s
        
        # 1. Viscosities
        mu_f = mu0 * np.exp(-beta * (T_f - T0))
        mu_c = mu0 * np.exp(-beta * (T_c - T0))
        
        # 2. Temperature-dependent bearing stiffness and damping
        # Degradation factor reduces nominal bearing stiffness
        k_f_b = (k0_b / (1.0 + 1.5 * W_state)) * (mu_f / mu0)**0.6
        c_f_b = c0_b * (mu_f / mu0)**0.8
        
        k_c_b = (k0_b / (1.0 + 1.5 * W_state)) * (mu_c / mu0)**0.6
        c_c_b = c0_b * (mu_c / mu0)**0.8
        
        # 3. Dynamic eccentricities (base eccentricity degrades with accumulated wear)
        e_f = e_free_base * (1.0 + 15.0 * W_state)
        if unb_sev == 1: e_f *= 1.25
        elif unb_sev == 2: e_f *= 1.6
        elif unb_sev == 3: e_f *= 2.5
            
        e_c = e_couple_base * (1.0 + 15.0 * W_state)
        
        # 4. Mechanical vibrations (Jeffcott model)
        if omega > 0.1:
            # Free end vibration
            denom_f = np.sqrt((k_f_b/m_r - omega**2)**2 + (c_f_b * omega / m_r)**2)
            R_f_val = (e_f * omega**2) / max(denom_f, 1e-2)
            
            # Coupled end vibration (affected by misalignment)
            denom_c = np.sqrt((k_c_b/m_r - omega**2)**2 + (c_c_b * omega / m_r)**2)
            R_c_val = (e_c * omega**2) / max(denom_c, 1e-2)
            if mis_sev == 1: R_c_val += 3.0e-6
            elif mis_sev == 2: R_c_val += 8.0e-6
            elif mis_sev == 3: R_c_val += 18.0e-6
        else:
            R_f_val = 0.0
            R_c_val = 0.0
            
        # 5. Dynamic Orbit-Friction Eccentricity Ratio (epsilon)
        eps_f = np.clip(R_f_val / c_clearance, 0.0, 0.92)
        eps_c = np.clip(R_c_val / c_clearance, 0.0, 0.92)
        
        # 6. Friction Heat Generation (Dynamic shear scaling)
        E_fric_f = (K_fric_free * mu_f * omega**2 * 1e5) / np.sqrt(1.0 - eps_f**2)
        E_fric_c = (K_fric_couple * mu_c * omega**2 * 1e5) / np.sqrt(1.0 - eps_c**2)
        
        # Misalignment adds extra friction heating
        if mis_sev > 0:
            E_fric_c += mis_sev * 120.0
            
        # Stator conduction heating
        E_cond = K_conduct * P_l
        
        # 7. Cooling terms
        Q_conv_f = h_conv * A_bearing * (T_f - T_amb)
        Q_conv_c = h_conv * A_bearing * (T_c - T_amb)
        
        m_flow_oil = rho_oil * Q_lub
        Q_oil_f = m_flow_oil * c_p_oil * (T_f - T_i)
        Q_oil_c = m_flow_oil * c_p_oil * (T_c - T_i)
        
        # 8. Differential updates (Euler step)
        dT_free = (E_fric_f - Q_conv_f - Q_oil_f) / (m_bearing * c_p_metal)
        dT_couple = (E_fric_c + E_cond - Q_conv_c - Q_oil_c) / (m_bearing * c_p_metal)
        
        T_f += dT_free * dt_sub
        T_c += dT_couple * dt_sub
        
        # 9. Dynamic Wear Accumulation (only when machine is running)
        if system_status[i] == 1:
            # Active damage multiplier
            sev_multiplier = 0.0
            if unb_sev > 0: sev_multiplier += unb_sev * 0.5
            if mis_sev > 0: sev_multiplier += mis_sev * 0.5
            if lub_failure_sev[i] > 0: sev_multiplier += lub_failure_sev[i] * 1.0
            
            # Vibration orbit ratio contribution
            max_orbit_ratio = max(eps_f, eps_c)
            
            # Hot oil temperature damage
            max_t = max(T_f, T_c)
            temp_wear = max(0.0, max_t - T_th)
            
            # Compute wear increment
            dW = (K_base + K_temp * temp_wear + K_vib * max_orbit_ratio + K_anom * sev_multiplier) * (speed_current / speed_base) * dt_sub
            W_state += dW
            W_state = min(W_state, W_limit)
            
    # Store final values after sub-stepping
    noise_T_f = np.random.normal(0, 0.05) if system_status[i] == 1 else np.random.normal(0, 0.01)
    noise_T_c = np.random.normal(0, 0.05) if system_status[i] == 1 else np.random.normal(0, 0.01)
    
    T_free[i] = T_f + noise_T_f
    T_couple[i] = T_c + noise_T_c
    
    # Store final vibrations (converted to microns)
    R_free[i] = R_f_val * 1e6
    R_couple[i] = R_c_val * 1e6
    
    # Save the accumulated wear
    W[i] = W_state

# Calculate dynamic RUL percent based on wear W and failure limit W_limit
rul_percent = 100.0 * (1.0 - W / W_limit)

# Add sensor measurement noise
T_free_meas = T_free + np.random.normal(0, 0.25, N)
T_couple_meas = T_couple + np.random.normal(0, 0.25, N)

# Add noise to vibrations (zero speed means zero vibration)
R_free_meas = np.zeros(N)
R_couple_meas = np.zeros(N)
for i in range(N):
    if speed_nominal[i] > 10.0:
        R_free_meas[i] = np.clip(R_free[i] + np.random.normal(0, 0.15), 0.1, None)
        R_couple_meas[i] = np.clip(R_couple[i] + np.random.normal(0, 0.15), 0.1, None)
    else:
        R_free_meas[i] = np.clip(np.random.normal(0, 0.05), 0.0, None)
        R_couple_meas[i] = np.clip(np.random.normal(0, 0.05), 0.0, None)

# Add noise to inputs
speed_meas = np.clip(speed_nominal + np.random.normal(0, 2.0, N), 0.0, None)
voltage_meas = np.clip(voltage_nominal + np.random.normal(0, 0.5, N), 0.0, None)
torque_meas = np.clip(torque_nominal + np.random.normal(0, 0.4, N), 0.0, None)
pressure_meas = np.clip(pressure_nominal + np.random.normal(0, 0.2, N), 0.0, None)

# Generate timestamps
start_time = pd.Timestamp('2026-06-27 00:00:00')
timestamps = [start_time + pd.Timedelta(minutes=10 * i) for i in range(N)]

# Assemble DataFrame
df = pd.DataFrame({
    'timestamp': timestamps,
    'speed_RPM': speed_meas,
    'voltage_V': voltage_meas,
    'current_A': current,
    'torque_Nm': torque_meas,
    'pressure_psi': pressure_meas,
    'temp_bearing_free': T_free_meas,
    'temp_bearing_couple': T_couple_meas,
    'vibration_free_microns': R_free_meas,
    'vibration_couple_microns': R_couple_meas,
    'unbalance_severity': unbalance_sev,
    'lub_failure_severity': lub_failure_sev,
    'misalignment_severity': misalignment_sev,
    'voltage_sag_active': voltage_sag_active,
    'torque_overload_active': torque_overload_active,
    'system_running': system_status,
    'maintenance_action': maintenance_action,
    'RUL_Percent': rul_percent
})

# General physical damage anomaly label
df['anomaly_label'] = ((df['unbalance_severity'] > 0) | 
                       (df['lub_failure_severity'] > 0) | 
                       (df['misalignment_severity'] > 0)).astype(int)

# Save to CSV
os.makedirs('C:/Users/ASUS/Documents/Anteproyecto', exist_ok=True)
csv_path = 'C:/Users/ASUS/Documents/Anteproyecto/dataset_multifisico_3meses.csv'
df.to_csv(csv_path, index=False)
print(f"Dataset successfully saved to {csv_path}")
print(f"Total entries: {len(df)}")

# Generate a validation plot showing anomalies, ramps, resets, and physical coherence
plt.figure(figsize=(14, 11))

# Subplot 1: Speed, Voltage, and Torque
plt.subplot(4, 1, 1)
plt.plot(t_days, speed_meas, label='Velocidad (RPM)', color='blue', alpha=0.5)
plt.ylabel('Velocidad (RPM)', color='blue')
plt.tick_params(axis='y', labelcolor='blue')
ax1_twin = plt.twinx()
ax1_twin.plot(t_days, voltage_meas, label='Voltaje (V)', color='green', alpha=0.5)
ax1_twin.set_ylabel('Voltaje (V)', color='green')
ax1_twin.tick_params(axis='y', labelcolor='green')
plt.title('Variables Operativas (Note paradas en Días 28-29 y 58-59)')
plt.grid(True, alpha=0.3)

# Subplot 2: Temperatures
plt.subplot(4, 1, 2)
plt.plot(t_days, T_free_meas, label='Temp Cojinete Libre (T_free)', color='darkgreen', alpha=0.7)
plt.plot(t_days, T_couple_meas, label='Temp Cojinete Acople (T_couple)', color='red', alpha=0.7)
plt.ylabel('Temperatura (°C)')
plt.legend()
plt.title('Salidas Térmicas (Orbit Shear Heating + Stator Conduction)')
plt.grid(True, alpha=0.3)

# Subplot 3: Vibrations (With Resonance spikes during stops)
plt.subplot(4, 1, 3)
plt.plot(t_days, R_free_meas, label='Vib. Extremo Libre', color='purple', alpha=0.7)
plt.plot(t_days, R_couple_meas, label='Vib. Extremo Acople', color='chocolate', alpha=0.7)
plt.ylabel('Vibración (micras)')
plt.legend()
plt.title('Salidas Vibracionales (Jeffcott Model - Note transitorios de resonancia)')
plt.grid(True, alpha=0.3)

# Subplot 4: Continuous Prognosis (RUL with maintenance resets!)
plt.subplot(4, 1, 4)
plt.plot(t_days, rul_percent, label='Salud Dinámica (RUL)', color='navy', lw=2)
plt.axvline(x=28, color='darkgreen', linestyle='--', alpha=0.7, label='Mantenimiento Correctivo (W=0.0)')
plt.axvline(x=58, color='orange', linestyle='--', alpha=0.7, label='Mantenimiento Preventivo (W=0.01)')
plt.ylabel('RUL %')
plt.xlabel('Tiempo (Días)')
plt.legend(loc='lower left')
plt.title('Trayectoria de Vida Útil Remanente (Note las restauraciones de salud)')
plt.grid(True, alpha=0.3)

plt.tight_layout()
plot_path = 'C:/Users/ASUS/Documents/Anteproyecto/validacion_fisica.png'
plt.savefig(plot_path, dpi=150)
print(f"Validation plot saved to {plot_path}")
