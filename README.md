# Model Selection Decision Record (MSDR)
**Project:** AI Waste Sorting Assistant  
**Course:** SAIA 3113 — AI Engineering (Topic 5)  
**Author:** Ahmad Haziq bin Ahmad Khairuman (A24AI0007)  
**MSDR Version:** 1.2 (Post-Balancing Empirical Run — TrashNet Augmented)  
**Date:** 25 December 2026  
**Decision Status:** **Selected (Provisional for Topic 6 Integration) — `EfficientNetB0`**

---

## 1. Decision Context and Traceability

### 1.1 Project & Task Framing
* **Project:** AI Waste Sorting Assistant — a lightweight web application that helps households, university students, and office staff classify single-item recyclables and retrieve verified SWCorp/EPA preparation rules.
* **AI Task:** 5-class supervised image classification (`Cardboard`, `Glass`, `Metal`, `Paper`, `Plastic`) paired with a confidence gate ($\tau = 0.70$).
* **Input / Output Contract:** Standardized `(224, 224, 3)` RGB image tensor (`FR1`) $\rightarrow$ 5-class softmax probabilities, top-1 label, and deterministic JSON disposal rules when $\max(P) \ge 0.70$ (`FR2–FR4`), or a low-confidence manual-check warning when $\max(P) < 0.70$ (`FR5`, `RAI1`).

### 1.2 Traceability to Topics 2–4
* **Key Requirements & Targets:**
  * `NFR1`: Inference latency $\le 3,000\text{ ms}$ on CPU.
  * `NFR2`: Hold-out Top-1 Accuracy $\ge 85.0\%$.
  * `NFR3`: Macro F1-score $\ge 0.80$, with per-class recall $\ge 0.70$.
  * `NFR5`: Serialized model checkpoint size $\le 25\text{ MB}$ (or lightweight CPU deployable).
  * `RAI1–RAI4`: Confidence thresholding ($\tau = 0.70$), class equity, local in-memory inference (zero PII retention), and hazardous-waste disclaimers.
* **Dataset Update (Balanced Corpus):** Following the Topic 4 `GO WITH CONDITIONS` audit of the initial Mendeley dataset (`N = 739`, `6.2:1` imbalance between `Cardboard` and `Glass`), additional samples were added from the **TrashNet dataset** (`https://huggingface.co/datasets/garythung/trashnet`) to balance all five classes prior to Topic 5 modeling.
* **Verified Split (`N = 1,515` total images):**
  * **Training set:** `1,060` images (70%)
  * **Validation set:** `227` images (15%) — used strictly for model selection
  * **Hold-out Test set:** `228` images (15%) — `Cardboard` (45), `Glass` (46), `Metal` (45), `Paper` (46), `Plastic` (46)

---

## 2. Build / Buy / Adopt / Adapt Position

| Decision Path | Assessment & Evidence | Judgement |
| :--- | :--- | :--- |
| **Build (From Scratch)** | Empirically tested via `SimpleCNN` trained from scratch for 20 epochs. Peaked at **34.4% validation accuracy** and **39.5% test accuracy** (`Macro F1 = 0.356`). | **Rejected** — Severe underfitting at $N = 1,060$ training images. |
| **Buy / Consume (Hosted VLM API)** | Proprietary multimodal APIs introduce recurring cost, external network latency, privacy exposure (`RAI3`), and non-deterministic text generation (`FR4`). | **Excluded** — Violates local-first privacy and zero-cost constraints. |
| **Adopt (Frozen ImageNet-1K)** | Off-the-shelf 1,000-class heads do not map directly to municipal waste streams without task adaptation. | **Insufficient Alone** — Requires a 5-class waste classification head. |
| **Adapt (Transfer Learning + Fine-Tuning)** | Two-stage transfer learning (frozen backbone + unfrozen fine-tuning) on `MobileNetV2` and `EfficientNetB0` raised test accuracy to **75.4%–81.6%**. | **Selected Strategy** — Clear empirical winner over building from scratch. |

---

## 3. Candidate Model Inventory & Evidence

| Field | Candidate A: `SimpleCNN` | Candidate B: `MobileNetV2` | Candidate C: `EfficientNetB0` |
| :--- | :--- | :--- | :--- |
| **Exact Model / Strategy** | Custom 3-block CNN (trained from scratch, 20 epochs) | `tf.keras.applications.MobileNetV2` (ImageNet-1K, 20 + 15 epochs) | `tf.keras.applications.EfficientNetB0` (ImageNet-1K, 20 + 6 epochs) |
| **Access / Runtime** | Local / Google Colab TensorFlow/Keras | Local / Google Colab TensorFlow/Keras | Local / Google Colab TensorFlow/Keras |
| **Licence** | Project custom code | Apache License 2.0 | Apache License 2.0 |
| **Official Source** | Internal baseline (`notebooks/week5_model_selection.ipynb`) | Keras Docs / Sandler et al. (2018), CVPR | Keras Docs / Tan & Le (2019), ICML |
| **Test Status** | **Tested** (Baseline) | **Tested** (Shortlisted) | **Tested** (Shortlisted — **Winner**) |

---

## 4. Seven-Axis Engineering Comparison

| Axis | `SimpleCNN` (Build) | `MobileNetV2` (Adapt) | `EfficientNetB0` (Adapt) |
| :--- | :--- | :--- | :--- |
| **1. Data Privacy** | 100% local in memory (`RAI3` PASS). | 100% local in memory (`RAI3` PASS). | 100% local in memory (`RAI3` PASS). |
| **2. Lineage / Licence** | Custom code; fully reproducible. | Open-weight Apache 2.0; CVPR 2018. | Open-weight Apache 2.0; ICML 2019. |
| **3. Performance Evidence** | Test Acc: **39.47%** \| Macro F1: **0.356** | Test Acc: **75.44%** \| Macro F1: **0.748** | Test Acc: **81.58%** \| Macro F1: **0.813** |
| **4. Functionality** | Native `224×224×3` RGB $\rightarrow$ 5-class softmax. | Native `224×224×3` RGB $\rightarrow$ 5-class softmax. | Native `224×224×3` RGB $\rightarrow$ 5-class softmax. |
| **5. Control / Deployment** | Full control; trivial export. | Full control; ~14 MB base weights. | Full control; ~21 MB FP16 / ~29 MB FP32 weights. |
| **6. Cost / TCO** | `$0.00` (free Colab/CPU). | `$0.00` (free Colab/CPU). | `$0.00` (free Colab/CPU). |
| **7. Operational Effort** | Low effort, but fails quality completely. | Low effort; fast convergence (35 epochs). | Low effort; fastest convergence (26 epochs). |

---

## 5. Hard-Filter Results & Model Selection Table

| Candidate | H1 (Local Privacy) | H2 (`224×224` RGB) | H4 (Latency & Quality) | Outcome |
| :--- | :--- | :--- | :--- | :--- |
| **`SimpleCNN`** | PASS | PASS | **FAIL** (39.5% Acc, 0.356 F1) | **Rejected** — Severe underfitting. |
| **`MobileNetV2`** | PASS | PASS | **PARTIAL** (75.4% Acc, 0.748 F1) | **Alternative** — Lower generalization on test set (`val: 80.6%` $\rightarrow$ `test: 75.4%`). |
| **`EfficientNetB0`** | PASS | PASS | **PASS (F1 ≥ 0.80)** / Close to Acc target (81.6% vs. 85.0%) | **Selected** — Best validation (`81.9%`), test (`81.6%`), and Macro F1 (`0.813`). |

---

## 6. Empirical Evaluation Results (`N = 228` Balanced Hold-Out Test Set)

### 6.1 Overall Model Comparison
*(Model selected strictly on validation accuracy prior to inspecting test scores to prevent leakage.)*

| Model | Best Val Accuracy | Test Accuracy | Test Macro F1 | Delta vs. `SimpleCNN` |
| :--- | :---: | :---: | :---: | :---: |
| **`EfficientNetB0`** *(Selected)* | **0.8194 (81.9%)** | **0.8158 (81.6%)** | **0.8131** | **+42.1% Acc / +0.457 F1** |
| `MobileNetV2` | 0.8062 (80.6%) | 0.7544 (75.4%) | 0.7477 | +36.0% Acc / +0.391 F1 |
| `SimpleCNN` | 0.3436 (34.4%) | 0.3947 (39.5%) | 0.3565 | Baseline |

### 6.2 Per-Class Report — Selected Model (`EfficientNetB0`)

| Waste Class | Precision | Recall | F1-Score | Support | Target Check (Recall ≥ 0.70) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Cardboard** | 0.710 | **0.978** | 0.822 | 45 | PASS |
| **Glass** | 0.867 | **0.848** | 0.857 | 46 | PASS |
| **Metal** | 0.804 | **0.911** | 0.854 | 45 | PASS |
| **Paper** | **0.939** | 0.674 | 0.785 | 46 | Slightly below (`-0.026`) |
| **Plastic** | 0.838 | 0.674 | 0.747 | 46 | Slightly below (`-0.026`) |
| **Macro Avg** | **0.831** | **0.817** | **0.813** | **228** | **Macro F1 ≥ 0.80: PASS** |

### 6.3 Confusion Matrix (`EfficientNetB0`, Rows = True, Cols = Predicted)

| True \ Predicted | Cardboard | Glass | Metal | Paper | Plastic |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Cardboard** (45) | **44** | 0 | 1 | 0 | 0 |
| **Glass** (46) | 0 | **39** | 5 | 0 | 2 |
| **Metal** (45) | 1 | 2 | **41** | 0 | 1 |
| **Paper** (46) | **11** | 0 | 1 | **31** | 3 |
| **Plastic** (46) | **6** | 4 | 3 | 2 | **31** |

### 6.4 Key Failure Analysis
1. **Primary Error Pattern (`Paper` $\rightarrow$ `Cardboard`):** **11 out of 46 `Paper` images** were misclassified as `Cardboard` (giving `Cardboard` high recall `0.978` but lower precision `0.710`). This is caused by visual overlap between brown/thick paper sheets and corrugated cardboard textures.
2. **Secondary Error Pattern (`Plastic` Dispersion):** `Plastic` recall was `0.674` (31/46), with misclassifications spread across `Cardboard` (6), `Glass` (4), and `Metal` (3), likely due to transparent or reflective plastic packaging mimicking glass/metal highlights.
3. **Positive Highlight (`Glass` & `Metal`):** Balancing the dataset with additional samples from TrashNet (`garythung/trashnet`) completely resolved the Topic 4 minority-class risk—`Glass` now achieves **`0.857` F1** (`0.848` recall) and `Metal` achieves **`0.854` F1** (`0.911` recall).

---

## 7. Selected Model and Trade-Offs

* **Selection Decision:** **Select `EfficientNetB0`** (pretrained on ImageNet-1K, two-stage transfer learning & fine-tuning) for Topic 6 integration.
* **Why `EfficientNetB0` Beats `MobileNetV2` Here:**
  * **Higher Generalization:** `EfficientNetB0` maintained virtually zero drop from validation (`81.9%`) to test (`81.6%`), whereas `MobileNetV2` dropped by `5.2%` (`80.6%` $\rightarrow$ `75.4%`).
  * **Meets `NFR3`:** Only `EfficientNetB0` cleared the mandatory **`Macro F1 ≥ 0.80`** gate (`0.813` vs. `0.748`).
* **Accepted Trade-Off:** `EfficientNetB0` uses slightly more memory and per-epoch training time (`~100–130 ms/step` vs. `~75–100 ms/step` for `MobileNetV2`). This is acceptable because inference remains far below the `3,000 ms` `NFR1` budget.

---

## 8. Adaptation / Intervention Decision

* **Next Targeted Improvements (Before Topic 8 Final Evaluation):**
  1. **Fix `Paper` vs. `Cardboard` Confusion:** Add targeted texture/edge-preserving augmentation (reduce color jitter that washes out brown vs. white paper tones) and consider label smoothing (`0.05`).
  2. **Fix Dataset Pipeline Warning:** Add `.shuffle(buffer_size=len(train_ds))` explicitly on `tf.data.Dataset` and remove the ignored `shuffle=True` argument in `model.fit()`.
  3. **Confidence Gate Calibration (`τ = 0.70`):** Integrate the saved `EfficientNetB0` model into the Streamlit UI with the deterministic SWCorp JSON rule engine and evaluate out-of-scope rejection in Topic 6/8.
  4. **Checkpoint Size Check (`NFR5`):** Export the final `EfficientNetB0` model with FP16 quantization / TFLite if the raw `.keras` file exceeds `25 MB`.

---

## 9. Revisit / Swap Triggers

1. **Unmet Full Acceptance Target (`NFR2`):** Current `81.6%` test accuracy is `3.4%` below the `85.0%` proposal target; revisit if targeted `Paper`/`Plastic` augmentation and hyperparameter tuning do not push test accuracy $\ge 85.0\%$.
2. **Recall Floor (`NFR3`):** Revisit if `Paper` or `Plastic` recall remains below `0.70` after fine-tuning.
3. **Deployment Footprint / Latency (`NFR1` / `NFR5`):** Swap back to quantized `MobileNetV2` or TFLite `EfficientNetB0` if CPU Streamlit latency exceeds `3,000 ms` or model size exceeds `25 MB`.

---

## 10. Decision Version & Sign-Off
* **MSDR Version:** `1.2`  
* **Date:** `25 December 2026`  
* **Owner:** Ahmad Haziq bin Ahmad Khairuman (`A24AI0007`)  
* **Dataset Sources:** Mendeley Waste Classification Dataset (v1) + TrashNet (`https://huggingface.co/datasets/garythung/trashnet`)  
* **Models Evaluated:** `SimpleCNN` (baseline), `MobileNetV2` (ImageNet-1K), `EfficientNetB0` (ImageNet-1K)  
* **Linked Artefacts:** `notebooks/week5_model_selection.ipynb`, `evaluation/week5_evaluation_results.csv`, `docs/week4_data_quality_report.md`, `README.md`
