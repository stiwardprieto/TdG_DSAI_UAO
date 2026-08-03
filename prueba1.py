import numpy as np
import control as ct
import matplotlib.pyplot as plt

# ==========================================
# 1. Physical & Rotordynamic Parameters
# ==========================================
m = 5.0          # Mass of the disk (kg)
k_b = 2e5        # Bearing stiffness (N/m)
c_b = 100.0      # Bearing damping (N*s/m)
Gp = 0.05        # Polar gyroscopic effect coefficient (kg*m^2)
Omega = 3000.0 * (2 * np.pi / 60)  # Spin speed: 3000 RPM converted to rad/s

# Unbalance properties (Force input)
eccentricity = 2e-5  # 20 micrometers mass center offset
F_amplitude = m * eccentricity * (Omega**2)

# ==========================================
# 2. Assembling State-Space Matrices (A, B, C, D)
# ==========================================
# A Matrix (System Dynamics with Gyroscopic Coupling)
A = np.array([
    [0,       0,       1,             0],
    [0,       0,       0,             1],
    [-k_b/m,  0,       -c_b/m,        -Omega*Gp/m],
    [0,       -k_b/m,  Omega*Gp/m,    -c_b/m]
])

# B Matrix (Inputs: Force Fx and Fy applied to the disk)
B = np.array([
    [0,   0],
    [0,   0],
    [1/m, 0],
    [0,   1/m]
])

# C Matrix (Outputs: We want to measure displacements x and y)
C = np.array([
    [1, 0, 0, 0],  # Output 1: x
    [0, 1, 0, 0]   # Output 2: y
])

# D Matrix (Direct Feedthrough)
D = np.zeros((2, 2))

# Create the python-control StateSpace object
sys_rotor = ct.ss(A, B, C, D)
print("--- Rotor State-Space Model Successfully Built ---")
print(sys_rotor)

# ==========================================
# 3. Stability & Modal Analysis (Eigenvalues)
# ==========================================
eigenvalues = ct.poles(sys_rotor)
print("\nSystem Poles (Eigenvalues):")
for i, pole in enumerate(eigenvalues):
    frequency_hz = np.abs(pole) / (2 * np.pi)
    damping_ratio = -np.real(pole) / np.abs(pole)
    print(f"  Pole {i+1}: {pole:.2f} -> Freq: {frequency_hz:.2f} Hz, Damping: {damping_ratio*100:.2f}%")

# ==========================================
# 4. Transient Simulation: Unbalance Response
# ==========================================
# Create a time vector for 0.2 seconds
t = np.linspace(0, 0.2, 2000)

# Generate harmonic forces representing unbalance: Fx = F*cos(wt), Fy = F*sin(wt)
u_x = F_amplitude * np.cos(Omega * t)
u_y = F_amplitude * np.sin(Omega * t)
u = np.vstack((u_x, u_y))  # Combine into multi-input matrix

# Simulate forced response using python-control's forced_response
response = ct.forced_response(sys_rotor, T=t, U=u)

# Extract outputs (Displacements x and y)
x_disp = response.outputs[0] * 1e6  # Convert to micrometers (µm)
y_disp = response.outputs[1] * 1e6  # Convert to micrometers (µm)

# ==========================================
# 5. Plotting Results
# ==========================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

# Plot 1: Time History (Vibrations vs. Time)
ax1.plot(t, x_disp, label='X Displacement', color='crimson')
ax1.plot(t, y_disp, label='Y Displacement', color='royalblue', linestyle='--')
ax1.set_title('Transient Unbalance Response')
ax1.set_xlabel('Time [s]')
ax1.set_ylabel('Displacement [$\mu$m]')
ax1.grid(True, linestyle=':')
ax1.legend()

# Plot 2: Orbit Plot (X vs Y spatial trajectory)
ax2.plot(x_disp, y_disp, color='darkviolet', lw=1.5)
ax2.set_title('Rotor Orbit (Disk Center Trajectory)')
ax2.set_xlabel('X Displacement [$\mu$m]')
ax2.set_ylabel('Y Displacement [$\mu$m]')
ax2.axis('equal')
ax2.grid(True, linestyle=':')

plt.tight_layout()
plt.show()