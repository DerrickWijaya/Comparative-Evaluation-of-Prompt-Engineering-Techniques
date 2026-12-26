# Comparative Evaluation of Prompt Engineering Techniques for Factual Essay Generation in LLMs Using Atomic Fact-Based Metrics

Official code, prompts, benchmark datasets, and evaluation workbooks for the **ICIMPACT 2027** paper:

> **Comparative Evaluation of Prompt Engineering Techniques for Factual Essay Generation in LLMs Using Atomic Fact-Based Metrics**
> Derrick Wijaya, Adi Putra Hioe Wiatma, Valerian Rivaldi, and Setiawan Joddy
> *Department of Computer Science, Faculty of Computer Science, Jakarta, Indonesia*

---

## Overview

This repository provides the reproducible artifacts for evaluating four single-call prompt engineering strategies (**Zero-shot**, **Role-based**, **Heuristic-based**, and a single-prompt **Chain-of-Verification (CoVe)** adaptation) on short biology essays ($\le 100$ words) across three open-weight 8B–9B LLMs:

| Role | Model | Ollama / Hugging Face Identifier |
| :--- | :--- | :--- |
| Generator 1 | DeepSeek-R1 8B (`DeepSeek-R1-0528-Qwen3-8B` distill) | `deepseek-r1:8b` |
| Generator 2 | Qwen3.5 9B | `qwen3.5:9b` |
| Generator 3 | Ministral 3 8B | `ministral-3:8b` |
| Cross-Family Extractor & Judge | Gemma-4-31B (Ollama Cloud) | `gemma4:31b` |
| Dense Retriever & Redundancy Encoder | Qwen3-Embedding-0.6B | `Qwen/Qwen3-Embedding-0.6B` |

- **Benchmark:** 30 undergraduate general-biology questions (14 Simple, 16 Complex) grounded in open-access [OpenStax](https://openstax.org/) textbook passages (645 atomic reference facts, 436 concept keywords), yielding **360 generated essays** and **6,478 atomic claims**.
- **Metrics:** Concept Coverage (CC), Fact Recall (FR), Factual Consistency (FC), Information Density (ID), and Self-Masked BERTScore Redundancy (R), plus Composite and Equal-Weight summaries.

---

## Repository Structure

```text
.
├── prompts/
│   └── Prompt.txt                                     # Verbatim prompt templates (Paper Table I)
├── code/
│   └── metrics2_2_LLMJudge.ipynb             # End-to-end Colab extraction, retrieval, judging & 5-metric pipeline
├── scripts/
│   └── run_stats.py                                   # Reproduces Friedman/Holm-Wilcoxon tests, descriptives, and Cohen's kappa
├── data/
│   ├── dataset_biology2.1.xlsx                        # Benchmark Batch 1 (3 Complex questions + OpenStax + 12 essays/Q)
│   ├── dataset_biology2.2.xlsx                        # Benchmark Batch 2 (4 Simple, 3 Complex questions)
│   ├── dataset_biology2.3simple.xlsx                  # Benchmark Batch 3 (10 Simple questions)
│   ├── dataset_biology2.3complex.xlsx                 # Benchmark Batch 4 (10 Complex questions)
│   └── dataset_threshold_search.xlsx                  # 180 author-reviewed claim-fact pairs for Gemma-4-31B judge validation (Sec. III-D)
├── results/
│   ├── Master_Evaluation_Results_and_Audit.xlsx       # Unified workbook backing Table II, Table III & Section IV-D
│   └── below_floor_label_disagreements.xlsx           # Auxiliary check below cosine similarity floor tau=0.60 (Sec. III-D)
├── requirements.txt
├── LICENSE
└── README.md
```

### Unified Results & Audit Workbook (`results/Master_Evaluation_Results_and_Audit.xlsx`)

| Worksheet | Paper Reference | Contents |
| :--- | :--- | :--- |
| `Result_Tables` | **Table II** | Overall, Simple-tier, and Complex-tier mean scores across all 4 prompting techniques (formula-linked to `Essay_Metrics`). |
| `Model_Split_Results` | **Table III** | Complete 11-metric breakdown separately for DeepSeek-R1 8B, Qwen3.5 9B, and Ministral 3 8B across Overall, Simple, and Complex tiers. |
| `Auxiliary_Audit_Summary` | **Section IV-D** | Formula-computed 4×4 label agreement matrix (`73.34%` exact agreement, `0` Supported↔Contradictory flips) and open-world biological truth breakdowns across all 6,478 claims and Gemma's 2,428 *Not Supported* claims (`63.2%` biologically valid extra-passage facts). |
| `Essay_Metrics` | **Sections IV-A–C** | All 360 essay-level word counts, claim counts, label rates, five atomic metrics, Composite, and Equal-Weight scores. |
| `Evidence_and_Audit` | **Sections III-D & IV-D** | All 19,434 Top-3 candidate `(claim, fact)` pairs (`6,478` waterfall-selected claims) with both Gemma-4-31B original labels (Col F) and the 6,478-claim auxiliary cross-model audit labels, biological truth ratings, and explanations (Cols G–I, N). |

---

## Reproducing Paper Statistics

```bash
pip install -r requirements.txt
python scripts/run_stats.py
```

This script reads `results/Master_Evaluation_Results_and_Audit.xlsx` directly and reproduces:
- Corpus descriptive statistics (word counts, `>100`-word counts, atomic claim counts)
- Paired Friedman tests (Kendall's $W$) and Holm–Bonferroni-adjusted Wilcoxon post-hoc tests across prompts ($n=90$ and $n=30$), across models ($n=120$ and $n=30$), and within each model ($n=30$)
- Auxiliary cross-model audit agreement (`73.34%`), Cohen's $\kappa$ (unweighted `0.6046`, linear `0.6929`, quadratic `0.7808`), and biological truth distributions

## Running the End-to-End Evaluation Notebook

1. Open `code/metrics2_2_LLMJudge.ipynb` in Google Colab (or Jupyter with GPU support for `Qwen/Qwen3-Embedding-0.6B`).
2. Set `OLLAMA_API_KEY` as an environment variable or Google Colab Secret (`userdata.get("OLLAMA_API_KEY")`).
3. Point `DATA_PATH` to any batch workbook in `data/` and `THRESHOLD_PATH` to `data/dataset_threshold_search.xlsx`.

---

## Attribution & License

- **Code & Scripts:** Released under the [MIT License](LICENSE).
- **Reference Passages:** Biology reference passages in `data/` are excerpted from [OpenStax](https://openstax.org/) open-access biology/microbiology textbooks (Rice University), licensed under **CC BY 4.0**.

## Citation

```bibtex
@inproceedings{wijaya2027comparative,
  author    = {Wijaya, Derrick and Wiatma, Adi Putra Hioe and Rivaldi, Valerian and Joddy, Setiawan},
  title     = {Comparative Evaluation of Prompt Engineering Techniques for Factual Essay Generation in LLMs Using Atomic Fact-Based Metrics},
  booktitle = {Proceedings of the International Conference on Impact (ICIMPACT 2027)},
  year      = {2027}
}
```
