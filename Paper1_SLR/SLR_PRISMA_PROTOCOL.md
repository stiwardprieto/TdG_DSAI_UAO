# Paper 1 — Systematic Literature Review (SLR) PRISMA Protocol

**Working Title:** *Physics-Informed and Continuous-Time Neural Networks for Diagnostics, Prognostics, and Prescriptive Maintenance of Rotating Machinery: A Systematic Literature Review*  
**Authors:** Rommel Stiward Prieto, Jacobo Unzueta, Prof. Paniagua (UAO — Maestría en IA y Ciencia de Datos)  
**Guidelines:** PRISMA 2020 (Page et al., 2021) & Kitchenham & Charters (2007)  
**Sprint Schedule:** Protocol (S5) → Search & Screening (S6) → Full-Text Extraction (S7) → Draft v1 (S8) → Submission-Ready (S9)

---

## 1. Motivation & PICOC Scoping

Industrial rotating assets (centrifugal pumps, compressors, turbines) operate under non-stationary regimes, sparse/irregular SCADA telemetry, and scarce labeled failure data. Purely data-driven deep learning models frequently violate physical conservation laws, degrade under out-of-distribution (OOD) faults, and struggle with irregular inter-arrival times ($\Delta t$). Conversely, **Physics-Informed Neural Networks (PINNs)** and **Continuous-Time / Liquid Neural Networks (LNNs, LTC, CfC, Neural ODEs)** have emerged independently—yet their integration into a unified **Sim-to-Real prescriptive maintenance** loop remains largely fragmented.

| Dimension | Definition |
| :--- | :--- |
| **Population (P)** | Rotating machinery (centrifugal pumps, bearings, rotors, turbines, compressors, industrial motors). |
| **Intervention (I)** | Physics-Informed ML/PINNs, Liquid Neural Networks (LTC/CfC), Neural ODEs, and counterfactual/prescriptive RUL optimization. |
| **Comparison (C)** | Purely data-driven discrete baselines (MLP, CNN, LSTM, TCN, Transformer) and purely analytical/physics models. |
| **Outcomes (O)** | Anomaly/OOD detection (AUROC, F1, FAR), fault diagnosis accuracy under irregular $\Delta t$, physical consistency (ODE/PDE residuals), Sim-to-Real transfer, and $\Delta\text{RUL}$ gain. |
| **Context (C)** | Industrial Prognostics & Health Management (PHM), Condition-Based Maintenance (CBM), and Digital Twins (2019–2026). |

---

## 2. Research Questions (RQs)

- **RQ1 (Physics Embedding & Spectral Fidelity):** What physical laws (rotordynamics/Jeffcott, lumped-parameter thermal networks, hydraulic/energy balances, tribological wear) are embedded into neural architectures for rotating machinery PHM, and how are spectral bias and multi-scale dynamics mitigated?
- **RQ2 (Continuous-Time Robustness):** How do continuous-time architectures (LNNs, LTC, CfC, Neural ODEs) compare against discrete recurrent/convolutional baselines under irregular sampling ($\Delta t$), missing telemetry, and variable operational regimes?
- **RQ3 (Digital Twin & Sim-to-Real Transfer):** What calibration and adaptation strategies enable physics-informed models trained on synthetic digital twins to transfer to real plant historian data while controlling False Alarm Rate (FAR) and avoiding catastrophic forgetting?
- **RQ4 (Prescriptive Maintenance Gap):** To what extent do existing PINN/LNN PHM frameworks close the loop from fault diagnosis and RUL estimation to **physics-constrained counterfactual operational prescription** (actionable setpoint optimization)?

---

## 3. Search Strategy & Boolean Strings

### Target Databases
1. **Scopus** (primary multidisciplinary engineering & AI index)
2. **IEEE Xplore** (industrial electronics, instrumentation, control & signal processing)
3. **Web of Science — Core Collection** (high-impact mechanical & reliability journals)
4. **ScienceDirect** (Elsevier PHM flagship venues: *MSSP*, *RESS*, *EAAI*)

### Core Boolean Query (Title / Abstract / Keywords)
```text
(
  "physics-informed" OR "physics informed" OR "PINN" OR "hybrid physics"
  OR "liquid neural network" OR "liquid time-constant" OR "closed-form continuous" OR "neural ODE"
)
AND
(
  "rotating machinery" OR "centrifugal pump" OR "rotordynamics" OR "bearing"
  OR "turbomachinery" OR "industrial pump"
)
AND
(
  "fault diagnosis" OR "anomaly detection" OR "prognostics" OR "remaining useful life"
  OR "RUL" OR "predictive maintenance" OR "prescriptive maintenance" OR "digital twin"
)
```

- **Time Window:** January 2019 – December 2026 *(captures Raissi et al. 2019 PINNs through Hasani et al. 2021/2022 LTC/CfC and modern industrial PHM adoption)*.
- **Snowballing:** Backward & forward citation chasing on the top 10 most-cited included papers (Wohlin, 2014).

---

## 4. Eligibility Criteria

### Inclusion Criteria (IC)
- **IC1:** Peer-reviewed journal article or full conference paper published between 2019 and 2026.
- **IC2:** Written in English or Spanish.
- **IC3:** Targets rotating machinery or bearing/rotor/pump PHM (monitoring, anomaly detection, diagnosis, RUL, or prescription).
- **IC4:** Explicitly incorporates either (a) physical laws/constraints inside ML training/architecture (PINN/physics-guided), (b) continuous-time neural dynamics (LNN/LTC/CfC/Neural ODE), or (c) prescriptive/counterfactual RUL control.
- **IC5:** Reports quantitative experimental validation (synthetic, test-rig, or real industrial data).

### Exclusion Criteria (EC)
- **EC1:** Grey literature, preprints without peer review (except seminal foundational papers cited solely as methodological background), editorials, short abstracts (< 4 pages), or patents.
- **EC2:** Purely data-driven ML papers with zero physical constraint and zero continuous-time formulation.
- **EC3:** Purely analytical/FEM/CFD simulations with no machine learning component.
- **EC4:** Non-rotating domains (e.g., purely civil structures, batteries/lithium-ion without rotordynamic relevance, medical imaging).
- **EC5:** Duplicate records across databases (retain most complete journal version).

---

## 5. Dual-Reviewer Screening & Quality Assessment

1. **Deduplication:** Export `.bib`/`.ris` from all 4 databases; deduplicate by DOI and normalized title.
2. **Stage 1 — Title & Abstract Screening:** Jacobo screens 100% of deduplicated records; Rommel independently screens a stratified audit + all borderline/conflict cases (computing Cohen's $\kappa$, targeting $\kappa \ge 0.80$).
3. **Stage 2 — Full-Text Eligibility:** Both reviewers split full-text reading 50/50 and log exact exclusion reasons for the PRISMA 2020 flow diagram.
4. **Quality Assessment (QA — 0 / 0.5 / 1.0 per item, max 6.0; include if $\ge 3.5$):**
   - **QA1:** Are the physical equations / continuous-time formulations stated explicitly and reproducibly?
   - **QA2:** Are train/val/test splits leakage-free (chronological or run-disjoint)?
   - **QA3:** Are appropriate baselines compared under matched conditions?
   - **QA4:** Is OOD, noise, or irregular-$\Delta t$ robustness evaluated?
   - **QA5:** Is real industrial or Sim-to-Real validation included (beyond clean lab benchmarks like CWRU)?
   - **QA6:** Are limitations, computational cost/latency, or code/data availability discussed?

---

## 6. Data Extraction Matrix Schema (Sprint 7)

Each included paper will be coded into `Paper1_SLR/slr_extraction_matrix.csv` with the following 14 columns:

| # | Column | Allowed Values / Description |
| :-: | :--- | :--- |
| 1 | `paper_id` | `P001`, `P002`, ... (linked to `Tesis_DS-AI.bib` key) |
| 2 | `year` | `2019–2026` |
| 3 | `venue_type` | `Journal (Q1/Q2)` / `Conference` |
| 4 | `asset_type` | `Centrifugal Pump`, `Bearing`, `Rotor-Shaft`, `Turbine`, `Gearbox`, `Other` |
| 5 | `phm_task` | `Anomaly Detection`, `Fault Diagnosis`, `RUL Prognostics`, `Prescriptive Control` |
| 6 | `architecture_family` | `PINN`, `Physics-Guided AE/RNN`, `LNN/LTC/CfC`, `Neural ODE`, `Hybrid` |
| 7 | `physics_domain` | `Rotordynamics (Jeffcott/FEM)`, `Thermal (LPTN)`, `Hydraulic`, `Wear (Archard/Paris)`, `None` |
| 8 | `spectral_bias_mitigation` | `RFF`, `SIREN`, `Multi-scale`, `FFT Features`, `Not Addressed` |
| 9 | `irregular_dt_handling` | `Continuous-time (dt-aware)`, `Interpolation`, `Fixed-step only` |
| 10 | `data_source` | `Synthetic Only`, `Lab Rig (CWRU/IMS/PRONOSTIA)`, `Real Industrial`, `Sim-to-Real` |
| 11 | `ood_validation` | `Yes (Unseen Faults)`, `Yes (Unseen Regime)`, `No` |
| 12 | `prescriptive_loop` | `Counterfactual Optimization`, `RL/MPC`, `Rule-based`, `None` |
| 13 | `qa_score` | `0.0 – 6.0` |
| 14 | `key_limitation` | Brief 1-line summary of the main gap relevant to RQ1–RQ4 |

---

## 7. Target Venue Shortlist *(Confirm with Prof. Paniagua)*

1. **Mechanical Systems and Signal Processing (Elsevier, Q1)** — Flagship venue for rotordynamics & PHM reviews.
2. **Reliability Engineering & System Safety (Elsevier, Q1)** — Ideal fit for risk, RUL, and prescriptive maintenance.
3. **Engineering Applications of Artificial Intelligence (Elsevier, Q1)** — Strong fit for applied PINN + LNN industrial reviews.
4. **IEEE Access (Q1/Q2, Open Access)** — Fast turnaround if targeting publication before thesis defense.
