"""
Empaquetador para Google Colab (extensión de VS Code o navegador).
Crea `thesis_colab_bundle.zip` (~35-50 MB) conteniendo:
  - OE2_Features_PINN/ (código + scaler_stats.json + tablas .parquet)
  - OE3_Models_Colab/  (modelos + scripts de entrenamiento)
  - OE1_Sim/data/micro_waveforms/ (las 3 corridas estratificadas para Track A: healthy, misalignment, cavitation)

Sube `thesis_colab_bundle.zip` a la raíz de tu Google Drive (`MyDrive/thesis_colab_bundle.zip`)
y abre los notebooks de `OE3_Models_Colab/notebooks/` en VS Code seleccionando el kernel de Colab GPU.
"""

import os
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(BASE_DIR, ".."))
OUT_ZIP = os.path.join(BASE_DIR, "thesis_colab_bundle.zip")

INCLUDE_FILES = [
    # OE2 código y datos procesados
    "OE2_Features_PINN/physics_loss.py",
    "OE2_Features_PINN/colab_dataset_loader.py",
    "OE2_Features_PINN/processed_data/scaler_stats.json",
    "OE2_Features_PINN/processed_data/features_train.parquet",
    "OE2_Features_PINN/processed_data/features_val.parquet",
    "OE2_Features_PINN/processed_data/features_test_ood.parquet",
    "OE2_Features_PINN/processed_data/features_mb9_real_d48_60.parquet",
    # OE3 modelos y entrenadores
    "OE3_Models_Colab/models/__init__.py",
    "OE3_Models_Colab/models/micro_pinn.py",
    "OE3_Models_Colab/models/macro_autoencoders.py",
    "OE3_Models_Colab/train_micro_pinn.py",
    "OE3_Models_Colab/train_macro_ltcae.py",
    # OE1 micro-ráfagas necesarias para Track A (estratificadas)
    "OE1_Sim/data/micro_waveforms/bursts_train_run01_healthy_real_profile.npz",
    "OE1_Sim/data/micro_waveforms/bursts_train_run04_misalignment_progression.npz",
    "OE1_Sim/data/micro_waveforms/bursts_test_run01_cavitation_cycle.npz",
]


def main():
    with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in INCLUDE_FILES:
            full = os.path.join(ROOT_DIR, rel)
            if os.path.exists(full):
                zf.write(full, arcname=rel)
                print(f"  + {rel} ({os.path.getsize(full)/1e6:.2f} MB)")
            else:
                print(f"  ! OMITIDO (no encontrado): {rel}")

    print(f"\nPaquete listo: {OUT_ZIP} ({os.path.getsize(OUT_ZIP)/1e6:.2f} MB)")
    print("Sube este archivo a Google Drive -> MyDrive/thesis_colab_bundle.zip")


if __name__ == "__main__":
    main()
