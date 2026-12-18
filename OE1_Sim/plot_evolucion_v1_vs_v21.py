"""
Genera la gráfica comparativa de evolución: Real Miraflores MB9 vs. Simulador v1 (sin calibrar)
vs. Simulador v2.1 (calibrado MB9) sobre 14 días reales en lazo abierto.
Actualiza `OE1_Sim/validacion_sim_to_real_mb9.png` para el informe HTML y presentaciones.
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from simulator import OCENSAPumpSimulator
from validate_sim_to_real import load_mb9_10min_clean, DATA_PATH

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def run_v1_uncalibrated(mb9: pd.DataFrame, dt_s: float = 600.0) -> pd.DataFrame:
    """Reproduce fielmente la física de la versión v1 (sin calibrar con MB9) sobre el mismo perfil."""
    rpm0 = 3820.0
    q_bep = 3226.0
    sg = 0.903
    m = 180.0
    k0, c0 = 8.5e7, 4.2e4
    mu0, t0, beta = 0.046, 40.0, 0.034
    e0 = 4.5e-6
    c_th = 32.0 * 480.0
    h_conv = 15.0 * 0.45
    q_lube = 0.8e-5 * np.sqrt(45.0)
    m_oil_cp = 870.0 * q_lube * 2000.0
    h_tot = h_conv + m_oil_cp
    tau_th = c_th / h_tot
    exp_dec = np.exp(-dt_s / tau_th)

    t_couple = 62.0
    t_free = 58.0
    rows = []

    for i in range(len(mb9)):
        is_on = int(mb9["on"].iloc[i])
        rpm = float(mb9["speed_rpm"].iloc[i]) if is_on else 0.0
        q = float(mb9["flow_gpm"].iloc[i]) if is_on else 0.0
        ps = float(mb9["suction_psi"].iloc[i])
        t_amb = 28.0 + 5.0 * np.sin(2.0 * np.pi * (i / 144.0) - np.pi / 2.0)
        t_oil_in = t_amb - 2.0

        if is_on and rpm >= 100.0:
            sr = rpm / rpm0
            q_eq = q / sr
            h_ft = (sr ** 2) * max(4550.0 - 0.0248 * q_eq - 7.21e-5 * (q_eq ** 2), 500.0)
            dp = h_ft * sg / 2.31
            # Fórmula v1 original (sin factor calibrado MB9 -> subestimaba ~4x)
            tau_nm = (542.0 * np.exp(-rpm / 150.0) + 0.433 * ((rpm / 60.0) ** 2)) * (0.62 + 0.38 * (q / q_bep))
            omega = rpm * 2.0 * np.pi / 60.0
            p_hp = (tau_nm * omega / 1000.0) / 0.745699872

            # Electromecánica v1 (motor 4160 V supuesto)
            i_a = np.sqrt(45.0 ** 2 + 8.5e4 * ((tau_nm / 4160.0) ** 2))
            p_loss = 3.0 * 0.082 * (i_a ** 2)

            mu_f = mu0 * np.exp(-beta * (t_free - t0))
            mu_c = mu0 * np.exp(-beta * (t_couple - t0))
            kb = k0 * ((mu_f / mu0) ** 0.6)
            cb = c0 * ((mu_f / mu0) ** 0.8)
            f1 = m * e0 * (omega ** 2)
            x1 = f1 / np.sqrt((kb - m * omega ** 2) ** 2 + (cb * omega) ** 2)
            vib_pk_um = 2.0 * x1 * 1e6

            e_fric_f = 3200.0 * (sr ** 2) * (mu_f / mu0)
            e_fric_c = 3200.0 * (sr ** 2) * (mu_c / mu0)
            t_eq_f = (h_conv * t_amb + m_oil_cp * t_oil_in + e_fric_f) / h_tot
            t_eq_c = (h_conv * t_amb + m_oil_cp * t_oil_in + e_fric_c + 0.04 * p_loss) / h_tot
        else:
            dp = 0.0
            p_hp = 0.0
            vib_pk_um = 0.0
            t_eq_f = (h_conv * t_amb + m_oil_cp * t_oil_in) / h_tot
            t_eq_c = t_eq_f

        t_free = t_eq_f + (t_free - t_eq_f) * exp_dec
        t_couple = t_eq_c + (t_couple - t_eq_c) * exp_dec
        rows.append({
            "discharge_pressure_psi": ps + dp,
            "shaft_power_hp": p_hp,
            "temp_bearing_couple_c": t_couple,
            "vib_pk_um": vib_pk_um,
        })
    return pd.DataFrame(rows)


def main():
    mb9 = load_mb9_10min_clean(DATA_PATH)
    sim = OCENSAPumpSimulator(random_seed=42)
    df_v21, _ = sim.run_simulation(
        dt_macro_min=10.0,
        scenario="healthy",
        save_bursts=False,
        operating_profile=mb9[["on", "speed_rpm", "flow_gpm", "suction_psi", "t_oil_in_c"]],
        add_sensor_noise=False,
        quantize_rtd=False,
        t_init_free_c=float(mb9["t_free_real_c"].dropna().iloc[0]),
        t_init_couple_c=float(mb9["t_couple_real_c"].dropna().iloc[0]),
    )
    df_v1 = run_v1_uncalibrated(mb9)

    sl = slice(0, 14 * 144)
    t_days = df_v21["time_days"].iloc[sl]

    fig, axs = plt.subplots(4, 1, figsize=(14, 12.5), sharex=True)

    # 1. Presión de descarga
    axs[0].plot(t_days, mb9["discharge_psi"].iloc[sl], label="Real MB9 (PI_420907)", color="black", lw=1.3, alpha=0.85)
    axs[0].plot(t_days, df_v1["discharge_pressure_psi"].iloc[sl], label="Simulador v1 (sin calibrar)", color="gray", linestyle=":", lw=1.2, alpha=0.85)
    axs[0].plot(t_days, df_v21["discharge_pressure_psi"].iloc[sl], label="Simulador v2.1 (calibrado MB9)", color="tab:blue", linestyle="--", lw=1.3)
    axs[0].set_ylabel("Presión Descarga (psi)")
    axs[0].set_title("Evolución del Simulador (14 días reales en lazo abierto) — 1. Hidráulica (v2.1 MAPE = 2.78%)")
    axs[0].legend(loc="upper right", ncol=3, fontsize=9)
    axs[0].grid(True, alpha=0.3)

    # 2. Potencia al eje (donde el salto v1 -> v2.1 es dramático)
    axs[1].plot(t_days, mb9["power_hp"].iloc[sl], label="Real MB9 (JI_420901)", color="black", lw=1.3, alpha=0.85)
    axs[1].plot(t_days, df_v1["shaft_power_hp"].iloc[sl], label="Simulador v1 (motor 4160V / torque sin calibrar)", color="crimson", linestyle=":", lw=1.3, alpha=0.8)
    axs[1].plot(t_days, df_v21["shaft_power_hp"].iloc[sl], label="Simulador v2.1 (CAT 16 cil. + Caja 4:1)", color="tab:orange", linestyle="--", lw=1.3)
    axs[1].set_ylabel("Potencia al Eje (HP)")
    axs[1].set_title("2. Tren de Potencia: Corrección de Subestimación ~4x (v1) → MAPE 5.86% (v2.1)")
    axs[1].legend(loc="upper right", ncol=3, fontsize=9)
    axs[1].grid(True, alpha=0.3)

    # 3. Temperatura Cojinete DE (donde v1 estaba ~30 C abajo)
    axs[2].plot(t_days, mb9["t_couple_real_c"].iloc[sl], label="Real MB9 DE (TI_420938)", color="black", lw=1.3, alpha=0.85)
    axs[2].plot(t_days, df_v1["temp_bearing_couple_c"].iloc[sl], label="Simulador v1 (LPTN literatura ~48–54 °C)", color="crimson", linestyle=":", lw=1.3, alpha=0.8)
    axs[2].plot(t_days, df_v21["temp_bearing_couple_c"].iloc[sl], label="Simulador v2.1 (LPTN calibrado MB9, R²=0.974)", color="tab:red", linestyle="--", lw=1.4)
    axs[2].set_ylabel("Temp. Cojinete DE (°C)")
    axs[2].set_title("3. Red Térmica LPTN en Arranques/Paradas: Brecha de ~30 °C (v1) → Ajuste Real (v2.1)")
    axs[2].legend(loc="lower right", ncol=3, fontsize=9)
    axs[2].grid(True, alpha=0.3)

    # 4. Vibración pk-pk (donde v1 estaba ~4x abajo y sin anisotropía)
    axs[3].plot(t_days, mb9["vib_in_y_pp_um"].iloc[sl], label="Real MB9 Y (VI_420922A)", color="black", lw=1.1, alpha=0.8)
    axs[3].plot(t_days, df_v1["vib_pk_um"].iloc[sl], label="Simulador v1 (isotrópico ~5 μm)", color="crimson", linestyle=":", lw=1.3, alpha=0.85)
    axs[3].plot(t_days, df_v21["vib_pk_x_microns"].iloc[sl], label="Sim v2.1 X (anisotrópico)", color="mediumorchid", linestyle="--", lw=1.1)
    axs[3].plot(t_days, df_v21["vib_pk_y_microns"].iloc[sl], label="Sim v2.1 Y (Y/X=1.149)", color="teal", linestyle="--", lw=1.1)
    axs[3].set_ylabel("Vibración pk-pk (μm)")
    axs[3].set_xlabel("Tiempo de Operación (Días)")
    axs[3].set_title("4. Línea Base Vibracional Bently Nevada: ~5 μm isotrópico (v1) → Anisotropía Real X/Y (v2.1)")
    axs[3].legend(loc="upper right", ncol=4, fontsize=8.5)
    axs[3].grid(True, alpha=0.3)

    plt.tight_layout()
    out_p = os.path.join(BASE_DIR, "validacion_sim_to_real_mb9.png")
    plt.savefig(out_p, dpi=150)
    plt.close()
    print(f"Gráfica evolutiva v1 vs v2.1 guardada en: {out_p}")


if __name__ == "__main__":
    main()
