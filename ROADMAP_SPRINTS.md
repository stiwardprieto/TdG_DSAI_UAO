# ML Sprint Methodology & Thesis Execution Roadmap (Nov 2026 – Feb 2027)

**Project:** *Marco metodológico para la prescripción de anomalías en dispositivos rotodinámicos basado en PINNs y LNNs* (OCENSA Miraflores — Sulzer Bingham 8x10x13B MSD, Unit MB9)  
**Team:** Rommel Stiward Prieto & Jacobo Unzueta | **Advisor:** Prof. Paniagua  
**Target Milestone:** **Complete First Draft of Thesis (`Plantilla.tex` → PDF) by February 15, 2027**

---

## 1. Operating Framework: Adapted CRISP-ML(Q) + 1-Week ML Sprints

For a 2-person ML research team on a ~3-month thesis execution window, **1-week sprints** outperform 2-week sprints because experiments can fail or pivot quickly—keeping each sprint to **one crisp hypothesis or deliverable** limits wasted runway and naturally separates *Build* weeks from *Validation & Writing* weeks.

### Lightweight Weekly Cadence (7-Day Cycle)
| Ceremony | When | Duration | Output |
| :--- | :--- | :--- | :--- |
| **Sprint Planning** | Day 1 (Mon/Fri) | 15–20 min | Freeze sprint goal, data/schema contract, and owner per task. |
| **Mid-Sprint Check** | Day 4 | 10 min (async) | Verify local smoke test, zero leakage, and Colab credit burn before multi-seed GPU runs. |
| **Sprint Review & Merge** | Day 7 | 20–30 min | Review JSON metrics + figures, cross-review PRs, merge to `main`, and commit that sprint's LaTeX updates. |

### 5 Non-Negotiable ML Guardrails
1. **Smoke-Test Before GPU:** Every new model passes a fast local CPU smoke test (`.venv`) before launching multi-seed Colab T4 runs (protecting our ~800 CU budget).
2. **Chronological Splits & Multi-Seed Gate:** No result enters `Plantilla.tex` unless evaluated on chronologically disjoint splits across $\ge 3$ random seeds (reporting mean $\pm$ std).
3. **Contract-First Handoffs:** Every phase exports versioned JSON metrics and fixed input/output schemas (e.g., `extract_phase4_features()`).
4. **Write-as-You-Go:** LaTeX tables, equations, and vector figures are drafted immediately after each experiment finishes—never deferred to February.
5. **Git & NDA Hygiene:** Work on feature branches (`feat/oe3-...`, `docs/ch3-...`), cross-review before merging to `main`, and never commit raw OCENSA CSVs or `Curvas/` PDFs.

---

## 2. Roadmap Overview (12 Sprints Total)

```mermaid
flowchart LR
    S1["S1–S2 (Nov 20–Dec 3)<br/>OE-1: MB9 Calibration<br/>& Physics Sim v2.1 ✓"]
    S3["S3–S4 (Dec 4–18)<br/>OE-2: PINN & LTCAE<br/>+ Dec 18 Check-In ✓"]
    S5["S5–S6 (Dec 19–Jan 3)<br/>Validation, Ch. 1–3<br/>& Holiday Buffer"]
    S7["S7–S8 (Jan 4–17)<br/>OE-3: LNN Diagnosis<br/>& Irregular-Δt"]
    S9["S9–S10 (Jan 18–31)<br/>OE-4: Counterfactual<br/>ΔRUL Prescription"]
    S11["S11–S12 (Feb 1–15)<br/>Integration, QA &<br/>First Draft PDF"]

    S1 --> S3 --> S5 --> S7 --> S9 --> S11
```

---

## 3. Completed Sprints (Sprints 1–4 | Nov 20 – Dec 18, 2026)

### Sprint 1 (Nov 20 – Nov 26, 2026) — *OE-1: MB9 Data Discovery & Powertrain Calibration* `[DONE]`
- **Goal:** Ground the digital twin in real operational telemetry from OCENSA Miraflores Unit MB9 (60-day historian dataset).
- **Delivered:**
  - [x] Audited MB9 tag mapping and identified the real powertrain: **16-cyl CAT engine + 4:1 gearbox** (`GEARBOX_RATIO = 4.0012`, 99.4% power identity match), replacing the initial 4,160 V electric motor assumption.
  - [x] Calibrated Sulzer Bingham 8x10x13B MSD hydraulic head/pressure curves and bearing LPTN thermal parameters (`OE1_Sim/calibrate_from_mb9.py`).

### Sprint 2 (Nov 27 – Dec 3, 2026) — *OE-1: Physics Hardening & Sim-to-Real Validation* `[DONE]`
- **Goal:** Eliminate numerical instabilities, enforce full physical consistency, and validate open-loop against unseen MB9 days.
- **Delivered:**
  - [x] Patched `OE1_Sim/simulator.py` (`v2.1`): sub-stepped exponential thermal ODE ($\le 60\text{ s}$), 12-mode Jeffcott cavitation forcing, anisotropic orbits ($K_y/K_x = 0.945$), torque-coupled CAT 2X background, purely physical Archard wear (`softplus`, $88^\circ\text{C}$ threshold), and `reset()/step()` API.
  - [x] Validated open-loop on 60 days + Days 41–60 holdout (`validacion_sim_to_real_metrics.json`): $P_d$ MAPE **2.78%** (Holdout **2.81%**), LPTN $R^2$ **0.9561 / 0.9599** (Holdout **0.9735 / 0.9770**), Orbit $Y/X$ **1.149** vs. **1.154** real.
  - [x] Generated 12 chronologically disjoint dataset runs (`37,440` macro rows + `4,757` micro bursts) and documented physics in `OE1_Sim/DOCUMENTACION_FISICA_SIMULADOR.md`.

### Sprint 3 (Dec 4 – Dec 10, 2026) — *OE-2: Spectral Feature Engineering & Symbolic Physics Losses* `[DONE]`
- **Goal:** Build the leakage-free feature pipeline and analytically verified physics loss functions for Micro-PINN and Macro-LTCAE training.
- **Delivered:**
  - [x] Implemented synchronous Hann-FFT order tracking (`1X`, `2X`, `6X BPF`, `400–1,050 Hz` cavitation band), causal `merge_asof`, ON-only `RobustScaler`, and zero-shot real MB9 splits (`d0_36`, `d36_48`, `d48_60`).
  - [x] Derived symbolic residuals via `SymPy` (`OE2_Features_PINN/FORMULACION_PERDIDA_FISICA.md`) and implemented `HybridPhysicsLoss` (dimensionless Jeffcott AC residual `5.94e-17`; exact 1-step exponential LPTN with `5,282×` violation contrast).
  - [x] Verified all unit tests and Colab dataset loaders via `OE2_Features_PINN/verify_phase2.py`.

### Sprint 4 (Dec 11 – Dec 18, 2026) — *OE-2: GPU Benchmarks, Sim-to-Real & Advisor Check-In* `[DONE]`
- **Goal:** Complete multi-seed Colab GPU benchmarks for Track A & Track B, validate Sim-to-Real transfer on unseen MB9 data, and deliver the Phase 1–3 review packet for Prof. Paniagua.
- **Delivered:**
  - [x] **Track A Micro-PINN (288 Colab T4 runs):** `RFF (λ=0.05)` achieved `0.249 μm` RMSE with `L_phys = 0.0000` and **+3.45 to +3.99 dB** Low-SNR denoising gain over raw sensors (`track_a_metrics.json`).
  - [x] **Track B Macro-LTCAE (18 runs, 3 seeds):** `ltc_phys_35f` achieved **0.9613** OOD AUROC, **0.9093** F1, **1.36%** FAR, and **6× lower** `L_LPTN` than pure data-driven LTC (`track_b_metrics.json`).
  - [x] **Sim-to-Real MB9 (Days 48–60):** Frozen weights + Days 36–48 MAD threshold reduced FAR from `100%` (zero-shot) to **0.69% FAR** with **0.8653** OOD AUROC (`polish_metrics.json`).
  - [x] Prepared Dec 18 advisor review packet (`Informe_Avance_Tesis_Fases_1_a_3.html`, `Presentacion_Avance_Prof_Paniagua_v3.pptx`, `Presentacion_Proceso_Simulacion_MB9.pptx`).

---

## 4. Upcoming Sprints (Sprints 5–12 | Dec 19, 2026 – Feb 15, 2027)

### Sprint 5 (Dec 19 – Dec 26, 2026) — *Independent Validation, Advisor Feedback & Holiday Buffer I*
- **Goal:** Incorporate Prof. Paniagua's Dec 18 feedback, independently verify Phases 1–3 on a clean machine, and freeze the Phase 4 (OE-3) handoff schema. *(Lightened for holidays.)*
- **Rommel:**
  - [ ] Log and integrate Prof. Paniagua's Dec 18 review feedback into Sprint 6–10 priorities.
  - [ ] Export and verify `extract_phase4_features()` handoff tensors (OE-2 latent states + physics residuals + timestamps).
- **Jacobo:**
  - [ ] Clean-machine reproduction: run `generate_dataset.py` → `spectral_features.py` → `verify_phase2.py`.
  - [ ] Independent math/physics audit of `OE1_Sim/config.py`, `simulator.py`, and `FORMULACION_PERDIDA_FISICA.md`.
- **DoD:** Both machines reproduce Phases 1–2 cleanly; advisor action items logged; Phase 4 data contract frozen.

### Sprint 6 (Dec 27, 2026 – Jan 3, 2027) — *Manuscript Catch-Up (Ch. 1–3) & OE-3 Design (Holiday Buffer II)*
- **Goal:** Bring `Plantilla.tex` completely up to date through OE-2 and lock the OE-3 experimental protocol before heavy GPU work resumes.
- **Rommel:**
  - [ ] Scaffold `OE4_LNN_Diagnosis/` (data loader with irregular-$\Delta t$ / packet-dropout sampler + Colab notebook template).
  - [ ] Review Jacobo's LaTeX updates and figures for Ch. 1–3.
- **Jacobo:**
  - [ ] Update `Plantilla.tex` & `Tesis_DS-AI.bib` (CAT 16-cyl + 4:1 gearbox, OE-1 Sim-to-Real tables, OE-2 SymPy equations & Phase 3 benchmark tables).
  - [ ] Generate publication-grade vector figures (`.pdf`/`.svg`) from `track_a_metrics.json`, `track_b_metrics.json`, and `polish_metrics.json`.
  - [ ] Freeze the OE-3 stress-test grid (`0%, 20%, 40%, 60%` packet dropout) and metric suite.
- **DoD:** `Plantilla.tex` compiles cleanly with Phases 1–3 documented; OE-3 protocol & scaffold ready.

### Sprint 7 (Jan 4 – Jan 10, 2027) — *OE-3: LNN/CfC & Discrete Baselines Implementation*
- **Goal:** Implement and smoke-test continuous-time LNN/CfC fault diagnosis against matched discrete baselines across all 6 regimes (Healthy, Unbalance, Misalignment, Lube Drop, Cavitation, Compound).
- **Rommel:**
  - [ ] Implement $\Delta t$-aware **CfC / LTC classifier** in `OE4_LNN_Diagnosis/`.
  - [ ] Implement matched-parameter discrete baselines (**LSTM**, **TCN**, **MLP**).
  - [ ] Pass local `.venv` CPU smoke test and verify zero chronological leakage.
- **Jacobo:**
  - [ ] Build the OE-3 evaluation harness: **macro-F1**, per-class confusion matrices, **detection delay (min)**, and **calibration (ECE)**.
  - [ ] Verify class balance, stratification, and irregular-$\Delta t$ mask integrity across train/val/test runs.
- **DoD:** Full OE-3 training + evaluation pipeline passes end-to-end smoke test locally; ready for Colab GPU sweep.

### Sprint 8 (Jan 11 – Jan 17, 2027) — *OE-3: Multi-Seed GPU Ablations, MB9 Sanity Check & LaTeX*
- **Goal:** Run full multi-seed Colab T4 ablations, validate robustness under irregular sampling, and draft the OE-3 thesis section.
- **Rommel:**
  - [ ] Execute multi-seed (`>= 3` seeds) Colab T4 runs across dropout rates (`0%–60%`) and commit `oe3_metrics.json`.
  - [ ] Run Sim-to-Real false-alarm sanity check on unseen MB9 Days 48–60.
- **Jacobo:**
  - [ ] Run statistical significance checks across seeds and compound-fault error analysis.
  - [ ] Generate OE-3 vector figures (F1 vs. packet dropout, confusion matrices, calibration curves).
  - [ ] Draft OE-3 methodology & results subsections in `Plantilla.tex`.
- **DoD:** Multi-seed `oe3_metrics.json` on `main`; OE-3 LaTeX section + figures drafted. *(Optional quick advisor touchpoint.)*

### Sprint 9 (Jan 18 – Jan 24, 2027) — *OE-4: Counterfactual $\Delta\text{RUL}$ Engine & Safety Constraints*
- **Goal:** Build and verify the physics-constrained prescriptive optimizer that recommends safe operational setpoints to extend Remaining Useful Life ($\Delta\text{RUL}$).
- **Rommel:**
  - [ ] Build `OE5_Prescription/` counterfactual optimizer using `simulator.py` (`reset()/step()`) + frozen OE-2/OE-3 models.
  - [ ] Encode decision variables (RPM derating, lube pressure boost, flow/discharge setpoint) and hard safety constraints ($T_{\text{brg}} < 88^\circ\text{C}$, $Q > Q_{\text{MCSF}}$, $\text{NPSH}_a > \text{NPSH}_r$, API 670 / ISO 20816-3 limits).
  - [ ] Benchmark end-to-end inference + prescription latency.
- **Jacobo:**
  - [ ] Build constraint-violation & operational-feasibility validator (realistic ramp rates, stability under sensor noise).
  - [ ] Design 3–4 benchmark fault scenarios (incipient misalignment, lube pressure drop, cavitation onset, compound fault).
- **DoD:** End-to-end loop (`Telemetry → OE-2 → OE-3 → OE-4 Prescription`) runs cleanly with 0% safety-constraint violations on smoke scenarios.

### Sprint 10 (Jan 25 – Jan 31, 2027) — *OE-4: Pareto Evaluation, Case Studies & LaTeX*
- **Goal:** Quantify throughput-vs-$\Delta\text{RUL}$ trade-offs across fault scenarios and draft the OE-4 thesis section.
- **Rommel:**
  - [ ] Run full counterfactual Pareto sweep (**throughput cost vs. $\Delta\text{RUL}$ gain**) across test scenarios and commit `oe4_metrics.json`.
  - [ ] Package reproducible end-to-end pipeline script/notebook demonstrating all 4 objectives together.
- **Jacobo:**
  - [ ] Audit prescribed trajectories for operational realism across all 3–4 case studies (*Do-Nothing* vs. *Prescribed Action*).
  - [ ] Generate OE-4 vector figures (Pareto frontier, RUL trajectory comparisons, constraint-margin plots).
  - [ ] Draft OE-4 methodology & results subsections in `Plantilla.tex`.
- **DoD:** `oe4_metrics.json` on `main`; OE-4 LaTeX section + case-study figures drafted; all core technical work complete.

### Sprint 11 (Feb 1 – Feb 7, 2027) — *Full Manuscript Assembly & Reproducibility Audit*
- **Goal:** Synthesize all chapters into a cohesive narrative and verify full repository reproducibility.
- **Rommel:**
  - [ ] Write Abstract (ES/EN), Introduction, End-to-End Framework Synthesis, Discussion, Limitations & Future Work, and Conclusions.
  - [ ] Reproducibility audit: update root `README.md`, pin `requirements.txt`, verify clean execution instructions.
- **Jacobo:**
  - [ ] Assemble all chapters in `Plantilla.tex`; unify mathematical notation, symbols, acronyms, and glossary across OE-1 to OE-4.
  - [ ] Standardize all figure/table captions, formatting, and cross-references (`\ref`, `\eqref`, `\cite`).
- **DoD:** Complete end-to-end `Plantilla.tex` manuscript assembled and compiling.

### Sprint 12 (Feb 8 – Feb 15, 2027) — *Final QA, PDF Freeze & First Draft Delivery*
- **Goal:** Zero-defect verification of numbers, citations, and formatting; deliver the complete First Draft PDF to Prof. Paniagua.
- **Rommel:**
  - [ ] Cross-check all reported metrics in text/tables against committed JSON artifacts (`validacion_sim_to_real_metrics.json`, `track_a`, `track_b`, `polish`, `oe3`, `oe4`).
  - [ ] Tag GitHub release `v1.0-thesis-draft` and prepare a 1-page review guide for Prof. Paniagua.
- **Jacobo:**
  - [ ] Finalize `Tesis_DS-AI.bib` (citation style compliance per UAO template) and resolve all LaTeX warnings/overfull boxes.
  - [ ] Run full proofread & formatting QA on the final compiled PDF.
- **DoD (Mid-Feb Milestone):** Zero-error First Draft PDF + tagged GitHub release delivered to Prof. Paniagua by **Feb 15, 2027**.

---

## 5. Risk Register & Mitigations

| Risk | Likelihood | Impact | Mitigation |
| :--- | :---: | :---: | :--- |
| **Holiday slowdown (Sprints 5–6)** | High | Medium | Sprints 5–6 are scoped for validation, LaTeX catch-up, and design—no heavy GPU training until Jan 4. |
| **LNN/CfC instability under irregular $\Delta t$ (Sprint 7–8)** | Medium | High | Start with closed-form `CfC` (more stable than ODE-unrolled LTC) and verify on a 1-seed smoke test in Sprint 7. |
| **Prescription optimizer latency or constraint violations (Sprint 9)** | Medium | High | Use bounded search over a compact physically safe action space with hard penalty barriers; validate feasibility before full Pareto sweeps. |
| **February LaTeX bottleneck (Sprints 11–12)** | High | High | Enforced by **Write-as-You-Go**: Ch. 1–5 are drafted by Jan 31, reserving Feb 1–15 strictly for synthesis, polish, and QA. |
| **Colab compute credit overrun** | Low | Medium | Local `.venv` smoke tests first; track CU spend at each Day-4 Mid-Sprint Check (~800 CU buffer is ample for OE-3 + OE-4). |
