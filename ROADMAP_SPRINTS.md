# ML Sprint Methodology & Thesis Execution Roadmap (Nov 2026 – Feb 2027)

**Project:** *Marco metodológico para la prescripción de anomalías en dispositivos rotodinámicos basado en PINNs y LNNs* (OCENSA Miraflores — Sulzer Bingham 8x10x13B MSD, Unit MB9)  
**Team:** Rommel Stiward Prieto & Jacobo Unzueta | **Advisor:** Prof. Paniagua  
**Target Milestones (Feb 15, 2027):**
1. **Complete First Draft of Thesis** (`Plantilla.tex` → PDF)
2. **Paper 1 — Systematic Literature Review (SLR)** *(PRISMA-guided, submission-ready draft by Sprint 9)*
3. **Paper 2 — Original Research / Results Article** *(complete draft by Sprint 12)*

---

## 1. Operating Framework: Adapted CRISP-ML(Q) + 1-Week ML Sprints

For a 2-person ML research team on a ~3-month thesis execution window, **1-week sprints** outperform 2-week sprints because experiments can fail or pivot quickly—keeping each sprint to **one crisp hypothesis or deliverable** limits wasted runway and naturally separates *Build* weeks from *Validation & Writing* weeks.

### Lightweight Weekly Cadence (7-Day Cycle)
| Ceremony | When | Duration | Output |
| :--- | :--- | :--- | :--- |
| **Sprint Planning** | Day 1 (Mon/Fri) | 15–20 min | Freeze sprint goal, data/schema contract, and owner per task. |
| **Mid-Sprint Check** | Day 4 | 10 min (async) | Verify local smoke test, zero leakage, and Colab credit burn before multi-seed GPU runs. |
| **Sprint Review & Merge** | Day 7 | 20–30 min | Review JSON metrics + figures, cross-review PRs, merge to `main`, and commit that sprint's LaTeX/paper updates. |

### 5 Non-Negotiable ML Guardrails
1. **Smoke-Test Before GPU:** Every new model passes a fast local CPU smoke test (`.venv`) before launching multi-seed Colab T4 runs (protecting our ~800 CU budget).
2. **Chronological Splits & Multi-Seed Gate:** No result enters `Plantilla.tex` or Paper 2 unless evaluated on chronologically disjoint splits across $\ge 3$ random seeds (reporting mean $\pm$ std).
3. **Contract-First Handoffs:** Every phase exports versioned JSON metrics and fixed input/output schemas (e.g., `extract_phase4_features()`).
4. **Single-Source Writing (Write Once, Reuse Twice):** The SLR feeds Thesis Ch. 2 + `Tesis_DS-AI.bib`; OE-1–OE-4 JSONs and vector figures feed both the Thesis and Paper 2 directly.
5. **Git & NDA Hygiene:** Work on feature branches (`feat/oe3-...`, `docs/slr-...`), cross-review before merging to `main`, and never commit raw OCENSA CSVs or `Curvas/` PDFs.

---

## 2. Roadmap Overview (12 Sprints + 2 Publication Tracks)

```mermaid
flowchart LR
    S1["S1–S2 (Nov 20–Dec 3)<br/>OE-1: MB9 Calibration<br/>& Physics Sim v2.1 ✓"]
    S3["S3–S4 (Dec 4–18)<br/>OE-2: PINN & LTCAE<br/>+ Dec 18 Check-In ✓"]
    S5["S5–S6 (Dec 19–Jan 3)<br/>Validation, Ch. 1–3<br/>+ SLR Protocol & Search"]
    S7["S7–S8 (Jan 4–17)<br/>OE-3: LNN Diagnosis<br/>+ SLR Screening & Draft"]
    S9["S9–S10 (Jan 18–31)<br/>OE-4: ΔRUL Engine<br/>+ SLR Final / Paper 2 Outline"]
    S11["S11–S12 (Feb 1–15)<br/>Thesis First Draft PDF<br/>+ Paper 2 Results Draft"]

    S1 --> S3 --> S5 --> S7 --> S9 --> S11
```

### Publication Track Summary
| Deliverable | Active Sprints | Target State by Feb 15, 2027 | Reuse Synergy |
| :--- | :---: | :--- | :--- |
| **Thesis First Draft (`Plantilla.tex`)** | S5–S12 | Complete compiled PDF (Ch. 1–6 + Bib) | Core master document |
| **Paper 1: SLR Article (PRISMA)** | S5–S9 | Submission-ready draft (ready for advisor sign-off) | Directly populates Thesis Ch. 2 & `Tesis_DS-AI.bib` |
| **Paper 2: Results Article** | S10–S12 | Complete manuscript draft (journal/conference template) | Distills Thesis Ch. 3–6, vector figures & JSON metrics |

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

### Sprint 5 (Dec 19 – Dec 26, 2026) — *Validation, Advisor Feedback & SLR Protocol (Holiday Buffer I)*
- **Goal:** Incorporate Prof. Paniagua's Dec 18 feedback, independently verify Phases 1–3, freeze the OE-3 schema, and kick off the **Paper 1 (SLR)** PRISMA protocol.
- **Rommel:**
  - [ ] Log and integrate Prof. Paniagua's Dec 18 feedback into Sprint 6–10 priorities.
  - [x] Export and verify `extract_phase4_features()` handoff tensors (OE-2 latent states + physics residuals + timestamps) → `OE4_LNN_Diagnosis/export_phase4_features.py` & `phase4_handoff_contract.json`.
  - [x] **[SLR]** Co-define PRISMA research questions (RQs), search strings (PINNs + LNNs/continuous-time models + rotating machinery PHM / prescriptive RUL), and target journal → `Paper1_SLR/SLR_PRISMA_PROTOCOL.md`.
- **Jacobo:**
  - [ ] Clean-machine reproduction: run `generate_dataset.py` → `spectral_features.py` → `verify_phase2.py`.
  - [ ] Independent math/physics audit of `OE1_Sim/config.py`, `simulator.py`, and `FORMULACION_PERDIDA_FISICA.md`.
  - [ ] **[SLR]** Draft formal PRISMA protocol (databases: Scopus, IEEE Xplore, Web of Science, ScienceDirect; inclusion/exclusion criteria).
- **DoD:** Both machines reproduce Phases 1–2 cleanly; Phase 4 data contract frozen; SLR PRISMA protocol locked.

### Sprint 6 (Dec 27, 2026 – Jan 3, 2027) — *Ch. 1–3 Catch-Up, OE-3 Design & SLR Search (Holiday Buffer II)*
- **Goal:** Bring `Plantilla.tex` up to date through OE-2, lock the OE-3 protocol, and complete SLR database retrieval & title/abstract screening.
- **Rommel:**
  - [ ] Scaffold `OE4_LNN_Diagnosis/` (irregular-$\Delta t$ / packet-dropout sampler + Colab notebook template).
  - [ ] **[SLR]** Independent second-reviewer pass on title/abstract screening to resolve disagreements (inter-rater check).
- **Jacobo:**
  - [ ] Update `Plantilla.tex` & `Tesis_DS-AI.bib` (CAT 16-cyl + 4:1 gearbox, OE-1 Sim-to-Real tables, OE-2 SymPy equations & Phase 3 benchmark tables) + vector figures from Phase 3 JSONs.
  - [ ] Freeze OE-3 stress-test grid (`0%, 20%, 40%, 60%` packet dropout) and metric suite.
  - [ ] **[SLR]** Run database queries, deduplicate records, complete title/abstract screening, and log PRISMA flow counts (syncing BibTeX into `Tesis_DS-AI.bib`).
- **DoD:** `Plantilla.tex` compiles with Phases 1–3; OE-3 scaffold ready; SLR shortlisted corpus & PRISMA flow counts complete.

### Sprint 7 (Jan 4 – Jan 10, 2027) — *OE-3: LNN/CfC Baselines + SLR Full-Text Extraction*
- **Goal:** Implement and smoke-test continuous-time LNN/CfC fault diagnosis vs. discrete baselines, while completing full-text data extraction for the SLR.
- **Rommel:**
  - [ ] Implement $\Delta t$-aware **CfC / LTC classifier** + matched discrete baselines (**LSTM**, **TCN**, **MLP**) in `OE4_LNN_Diagnosis/`.
  - [ ] Pass local `.venv` CPU smoke test and verify zero chronological leakage.
  - [ ] **[SLR]** Extract structured data for half of the shortlisted papers (physics formulation, continuous-time vs. discrete handling, validation datasets).
- **Jacobo:**
  - [ ] Build OE-3 evaluation harness: **macro-F1**, per-class confusion matrices (6 regimes), **detection delay (min)**, and **calibration (ECE)**.
  - [ ] **[SLR]** Extract structured data for the remaining shortlisted papers and consolidate the comparative synthesis matrix (`.csv`/Markdown).
- **DoD:** OE-3 pipeline passes local smoke test; SLR extraction matrix 100% populated.

### Sprint 8 (Jan 11 – Jan 17, 2027) — *OE-3: GPU Ablations, LaTeX + SLR Manuscript Draft*
- **Goal:** Complete multi-seed Colab T4 ablations for OE-3 and produce the first complete draft of **Paper 1 (SLR)**.
- **Rommel:**
  - [ ] Execute multi-seed (`>= 3` seeds) Colab T4 runs across dropout rates (`0%–60%`) and commit `oe3_metrics.json`; run MB9 Days 48–60 false-alarm sanity check.
  - [ ] **[SLR]** Draft technical taxonomy, comparative analysis (PINNs vs. LNNs vs. hybrid PHM), and research-gap section positioning our thesis contribution.
- **Jacobo:**
  - [ ] Run OE-3 statistical significance checks, compound-fault error analysis, vector figures, and draft OE-3 in `Plantilla.tex`.
  - [ ] **[SLR]** Draft Abstract, Introduction, PRISMA Methodology (with flow diagram), bibliometric/trend charts, and Conclusions → **SLR Manuscript v1**.
- **DoD:** Multi-seed `oe3_metrics.json` on `main`; OE-3 LaTeX drafted; **SLR Manuscript v1** complete.

### Sprint 9 (Jan 18 – Jan 24, 2027) — *OE-4: Counterfactual $\Delta\text{RUL}$ Engine + SLR Submission Polish*
- **Goal:** Build and verify the physics-constrained prescriptive optimizer and finalize **Paper 1 (SLR)** for advisor review/submission.
- **Rommel:**
  - [ ] Build `OE5_Prescription/` counterfactual optimizer using `simulator.py` (`reset()/step()`) + frozen OE-2/OE-3 models.
  - [ ] Encode decision variables (RPM derating, lube pressure boost, flow/discharge setpoint) and hard safety constraints ($T_{\text{brg}} < 88^\circ\text{C}$, $Q > Q_{\text{MCSF}}$, $\text{NPSH}_a > \text{NPSH}_r$, API 670 / ISO 20816-3).
  - [ ] **[SLR]** Technical proofread & consistency check of **Paper 1 (SLR)**; sync finalized taxonomy into Thesis Ch. 2.
- **Jacobo:**
  - [ ] Build constraint-violation & operational-feasibility validator + 3–4 benchmark fault scenarios (misalignment, lube drop, cavitation, compound).
  - [ ] **[SLR]** Format **Paper 1 (SLR)** into target journal LaTeX template, verify all references & PRISMA checklist → **SLR Submission-Ready Draft**.
- **DoD:** End-to-end loop (`Telemetry → OE-2 → OE-3 → OE-4`) runs with 0% constraint violations; **Paper 1 (SLR) ready for advisor sign-off**.

### Sprint 10 (Jan 25 – Jan 31, 2027) — *OE-4: Pareto Evaluation, LaTeX + Paper 2 (Results) Outline*
- **Goal:** Quantify throughput-vs-$\Delta\text{RUL}$ trade-offs, close all technical experiments, and launch **Paper 2 (Results Article)**.
- **Rommel:**
  - [ ] Run full counterfactual Pareto sweep (**throughput cost vs. $\Delta\text{RUL}$ gain**) across test scenarios and commit `oe4_metrics.json`; package end-to-end demo notebook.
  - [ ] **[Paper 2]** Set up target journal/conference LaTeX template and outline **Results Article** (Abstract, Intro, Methodology, Experimental Setup, Results, Discussion), selecting top 5–6 headline figures/tables.
- **Jacobo:**
  - [ ] Audit prescribed trajectories across all 3–4 case studies (*Do-Nothing* vs. *Prescribed*), generate OE-4 vector figures, and draft OE-4 in `Plantilla.tex`.
  - [ ] **[Paper 2]** Prepare compact publication-ready versions of the headline tables (Sim-to-Real MB9, Track A/B, OE-3 irregular-$\Delta t$, OE-4 $\Delta\text{RUL}$ Pareto).
- **DoD:** `oe4_metrics.json` on `main`; OE-4 LaTeX drafted; all technical experiments frozen; **Paper 2** template & figure/table manifest locked.

### Sprint 11 (Feb 1 – Feb 7, 2027) — *Thesis Assembly + Paper 2 (Results) First Draft*
- **Goal:** Assemble the complete thesis manuscript and write the full first draft of **Paper 2 (Results Article)**.
- **Rommel:**
  - [ ] Write Thesis Abstract (ES/EN), Introduction, End-to-End Synthesis, Discussion/Limitations & Conclusions; update `README.md` & `requirements.txt`.
  - [ ] **[Paper 2]** Draft Methodology (MB9 Digital Twin + Hybrid PINN/LTCAE + LNN Diagnosis + Counterfactual $\Delta\text{RUL}$) and Discussion/Limitations sections.
- **Jacobo:**
  - [ ] Assemble all chapters in `Plantilla.tex`; unify notation, symbols, acronyms, glossary, and cross-references across OE-1 to OE-4.
  - [ ] **[Paper 2]** Draft Introduction (reusing SLR gap), Experimental Results, and Conclusions; integrate headline vector figures & tables → **Paper 2 Draft v1**.
- **DoD:** Full `Plantilla.tex` manuscript compiling; **Paper 2 Draft v1** complete.

### Sprint 12 (Feb 8 – Feb 15, 2027) — *Final QA, PDF Freeze & Three-Deliverable Handoff*
- **Goal:** Zero-defect verification of numbers, citations, and formatting across both the Thesis First Draft and **Paper 2 (Results Article)**; deliver everything to Prof. Paniagua.
- **Rommel:**
  - [ ] Cross-check every reported number in Thesis + Paper 2 against committed JSONs (`validacion_sim_to_real_metrics.json`, `track_a`, `track_b`, `polish`, `oe3`, `oe4`).
  - [ ] Tag GitHub release `v1.0-thesis-draft` and prepare a 1-page review guide for Prof. Paniagua.
- **Jacobo:**
  - [ ] Finalize `Tesis_DS-AI.bib` and Paper 2 bibliography; resolve all LaTeX warnings/overfull boxes in both PDFs.
  - [ ] Run final proofread & formatting QA on the Thesis First Draft PDF and Paper 2 Draft PDF.
- **DoD (Mid-Feb 2027 Milestone):**
  - [ ] Complete **Thesis First Draft PDF** (Ch. 1–6 + Bibliography + Appendices) delivered by **Feb 15, 2027**.
  - [ ] **Paper 1 (SLR)** submission-ready draft & **Paper 2 (Results)** complete draft delivered alongside the thesis.
  - [ ] Repository tagged `v1.0-thesis-draft`.

---

## 5. Risk Register & Mitigations

| Risk | Likelihood | Impact | Mitigation |
| :--- | :---: | :---: | :--- |
| **Scope overload (Thesis + 2 Papers in 8 weeks)** | High | High | Enforce **Single-Source Writing**: SLR *is* Thesis Ch. 2; Paper 2 *distills* Thesis Ch. 3–6 using the exact same JSONs and vector figures—no duplicate experiments. |
| **Holiday slowdown (Sprints 5–6)** | High | Medium | Sprints 5–6 focus on validation, SLR search, and LaTeX catch-up—no heavy GPU training until Jan 4. |
| **LNN/CfC instability under irregular $\Delta t$ (Sprints 7–8)** | Medium | High | Start with closed-form `CfC` (more stable than ODE-unrolled LTC) and verify on a 1-seed smoke test in Sprint 7. |
| **Prescription optimizer latency or constraint violations (Sprint 9)** | Medium | High | Use bounded search over a compact physically safe action space with hard penalty barriers; validate feasibility before full Pareto sweeps. |
| **Colab compute credit overrun** | Low | Medium | Local `.venv` smoke tests first; track CU spend at each Day-4 Mid-Sprint Check (~800 CU buffer is ample for OE-3 + OE-4). |
