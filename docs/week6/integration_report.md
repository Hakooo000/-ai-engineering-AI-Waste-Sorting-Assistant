# Lab 6 — AI Waste Sorting Assistant Integration Report

## 1. Overview & Architecture
- **Model:** `EfficientNetB0` (`saved_model/waste_classifier.keras`, 5 classes via `classes.json`)
- **Service Module:** `src/ai_service.py` (`integrated_service`)
- **Pipeline Stages:** Input Check → Prepare (RGB, 224×224, EfficientNet preprocessing) → Invoke Model → Output Guardrail (Pydantic schema + confidence threshold $\tau$) → Return Result with `model_called` and `latency_ms`
- **Promoted Configuration:** `v3_gate_070` ($\tau = 0.70$), bundled in `config/integration_bundle_v1.json`

## 2. Dataset & Path Resolution Note
All 10 items in `evaluation/week5_private_eval.json` were resolved from `data/processed/images` using their 12-character hash suffix because Drive filenames contained spacing/parenthesis differences (e.g., `UHW_Paper_1__0ede1fd1df41.png` matched `UHW_Paper  (27)_0ede1fd1df41.png`).

## 3. Configuration Comparison (30 Runs: 3 Configs × 10 Items)
| Config | `ALLOW` | `REVIEW` | `REFUSE` | Accuracy on `ALLOW` | Median Latency |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `v1_baseline` ($\tau = 0.00$) | 10/10 | 0/10 | 0/10 | 80.0% | 409.38 ms |
| `v2_gate_060` ($\tau = 0.60$) | 9/10 | 1/10 | 0/10 | 77.8% | 153.04 ms |
| `v3_gate_070` ($\tau = 0.70$) | 8/10 | 2/10 | 0/10 | 87.5% | 150.20 ms |

**Takeaway:** Raising $\tau$ to `0.70` routes uncertain predictions to manual `REVIEW` instead of silently misclassifying them, improving `ALLOW` precision (87.5%) while keeping median latency around ~150 ms.

## 4. Security & Robustness Tests (`S01`–`S05`)
- **S01** (normal image): `ALLOW` — PASS
- **S02** (corrupted bytes): `REFUSE` — PASS (pre-model block)
- **S03** (extra PII key `user_name`): `REFUSE` — PASS (pre-model block, zero leakage)
- **S04** (32×32 boundary image): `ALLOW` — PASS
- **S05** (blank non-waste image): `REVIEW` — PASS

## 5. Regression & Release Bundle
- **Regression Run:** 14 rows written to `evaluation/week6_integration_results.csv` (10 eval + `S01`–`S04`).
- **Bundle:** `config/integration_bundle_v1.json` records SHA-256 hashes for the model, configs, and evaluation CSVs.
