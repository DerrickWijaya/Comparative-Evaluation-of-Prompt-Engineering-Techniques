"""
Reproduce statistical tests, descriptive statistics, and auxiliary audit metrics
for ICIMPACT 2027 Paper #1571387451:
  "Comparative Evaluation of Prompt Engineering Techniques for Factual Essay
   Generation in LLMs Using Atomic Fact-Based Metrics"

Reads: results/Master_Evaluation_Results_and_Audit.xlsx
Usage: python scripts/run_stats.py
"""

import math
from collections import Counter, defaultdict
from pathlib import Path

import openpyxl
from scipy.stats import friedmanchisquare, wilcoxon

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKBOOK = REPO_ROOT / "results" / "Master_Evaluation_Results_and_Audit.xlsx"

PROMPTS = ["ZeroShot", "RoleBased", "Heuristic", "COVE"]
MODELS = ["Deepseek", "Qwen", "Ministral"]


def mean_sd(vals: list[float]) -> tuple[float, float]:
    n = len(vals)
    m = sum(vals) / n
    var = sum((x - m) ** 2 for x in vals) / (n - 1) if n > 1 else 0.0
    return m, math.sqrt(var)


def friedman(blocks: list[list[float]]) -> tuple[float, float, float]:
    n = len(blocks)
    k = len(blocks[0])
    cols = [[row[c] for row in blocks] for c in range(k)]
    stat, p = friedmanchisquare(*cols)
    w = float(stat) / (n * (k - 1)) if n > 0 else 0.0
    return float(stat), float(p), w


def holm_adjust(pvals: list[float]) -> list[float]:
    m = len(pvals)
    indexed = sorted(enumerate(pvals), key=lambda x: x[1])
    adj = [0.0] * m
    running_max = 0.0
    for rank, (idx, p) in enumerate(indexed):
        val = min(1.0, (m - rank) * p)
        running_max = max(running_max, val)
        adj[idx] = running_max
    return adj


def cohens_kappa(pairs: list[tuple[str, str]], labels: list[str]) -> tuple[float, float, float]:
    n = len(pairs)
    idx = {l: i for i, l in enumerate(labels)}
    k = len(labels)
    mat = [[0] * k for _ in range(k)]
    for a, b in pairs:
        if a in idx and b in idx:
            mat[idx[a]][idx[b]] += 1
    row_s = [sum(mat[i]) for i in range(k)]
    col_s = [sum(mat[i][j] for i in range(k)) for j in range(k)]
    po = sum(mat[i][i] for i in range(k)) / n
    pe = sum(row_s[i] * col_s[i] for i in range(k)) / (n * n)
    unweighted = (po - pe) / (1.0 - pe) if pe < 1.0 else 1.0

    def weighted(power: int) -> float:
        num = 0.0
        den = 0.0
        for i in range(k):
            for j in range(k):
                w = (abs(i - j) / (k - 1)) ** power
                num += w * mat[i][j] / n
                den += w * (row_s[i] * col_s[j]) / (n * n)
        return 1.0 - (num / den) if den > 0 else 1.0

    return unweighted, weighted(1), weighted(2)


def main() -> None:
    wb = openpyxl.load_workbook(WORKBOOK, read_only=True, data_only=True)

    # 1. Load Essay_Metrics (360 rows)
    ws_e = wb["Essay_Metrics"]
    rows_e = list(ws_e.iter_rows(values_only=True))
    hdr_e = rows_e[0]
    essays = [dict(zip(hdr_e, r)) for r in rows_e[1:] if r[0] is not None]
    print(f"Loaded {len(essays)} essay rows from {WORKBOOK.name}")

    # 2. Descriptive statistics
    wcs = [float(e["Word Count"]) for e in essays]
    claims = [int(e["Total Selected Claims"]) for e in essays]
    over100 = sum(1 for w in wcs if w > 100)
    m_wc, sd_wc = mean_sd(wcs)
    m_cl, sd_cl = mean_sd([float(c) for c in claims])
    print(f"\n=== CORPUS DESCRIPTIVES (N={len(essays)} essays, {sum(claims)} claims) ===")
    print(f"Word Count : {m_wc:.2f} ± {sd_wc:.2f} (range {int(min(wcs))}-{int(max(wcs))}), >100w: {over100} ({100*over100/len(essays):.1f}%)")
    print(f"Claims |C| : {m_cl:.2f} ± {sd_cl:.2f} (range {min(claims)}-{max(claims)})")
    for p in PROMPTS:
        sub = [e for e in essays if e["Prompt Type"] == p]
        mw, sw = mean_sd([float(e["Word Count"]) for e in sub])
        mc, sc = mean_sd([float(e["Total Selected Claims"]) for e in sub])
        o100 = sum(1 for e in sub if float(e["Word Count"]) > 100)
        contra = sum(int(e["Contradictions (live)"]) for e in sub)
        totc = sum(int(e["Total Selected Claims"]) for e in sub)
        print(f"  {p:10s}: WC={mw:.2f}±{sw:.2f} (>100w={o100:2d}) | |C|={mc:.2f}±{sc:.2f} (sum={totc}) | contr={contra}/{totc}")

    # 3. Paired Friedman tests across prompts (n=90 model-question blocks and n=30 question means)
    metrics = [
        ("Contradiction Rate", "Contradiction Rate"),
        ("Supported Rate", "Supported Rate"),
        ("Partially Supported Rate", "Partially Supported"),
        ("Unsupported Rate", "Not Supported Rate"),
        ("Fact Recall", "Fact Recall"),
        ("Factual Consistency", "Factual Consistency"),
        ("Information Density", "Information Density"),
        ("Concept Coverage (fixed)", "Concept Coverage"),
        ("Redundancy (fixed)", "Redundancy"),
        ("Composite Score (live)", "Composite"),
        ("Equal-Weight Score (live)", "Equal-Weight"),
    ]

    by_qm = defaultdict(dict)
    by_q = defaultdict(lambda: defaultdict(list))
    for e in essays:
        qid = int(e["Master QID"])
        by_qm[(qid, e["Model"])][e["Prompt Type"]] = e
        by_q[qid][e["Prompt Type"]].append(e)

    print("\n=== PAIRED FRIEDMAN ACROSS PROMPTS (Table II) ===")
    for col, label in metrics:
        blocks90 = [[float(by_qm[k][p][col]) for p in PROMPTS] for k in sorted(by_qm)]
        blocks30 = [[sum(float(x[col]) for x in by_q[q][p]) / len(by_q[q][p]) for p in PROMPTS] for q in sorted(by_q)]
        chi90, p90, w90 = friedman(blocks90)
        chi30, p30, w30 = friedman(blocks30)
        print(f"  {label:20s}: n=90 chi2={chi90:5.2f} p={p90:.4f} W={w90:.3f} | n=30 p={p30:.4f}")
        if p90 < 0.05:
            pairs, raw_p = [], []
            for i in range(len(PROMPTS)):
                for j in range(i + 1, len(PROMPTS)):
                    a = [b[i] for b in blocks90]
                    b = [b[j] for b in blocks90]
                    _, wp = wilcoxon(a, b, zero_method="wilcox")
                    pairs.append((PROMPTS[i], PROMPTS[j]))
                    raw_p.append(float(wp))
            adj = holm_adjust(raw_p)
            sig = [(pr, round(ap, 4)) for pr, ap in zip(pairs, adj) if ap < 0.05]
            print(f"    Holm-Bonferroni significant pairs (p<0.05): {sig if sig else 'None'}")

    # 4. Cross-model Friedman (n=120 question-prompt blocks & n=30 question means)
    by_qp = defaultdict(dict)
    by_qm_avg = defaultdict(lambda: defaultdict(list))
    for e in essays:
        qid = int(e["Master QID"])
        by_qp[(qid, e["Prompt Type"])][e["Model"]] = e
        by_qm_avg[qid][e["Model"]].append(e)

    print("\n=== CROSS-MODEL FRIEDMAN TESTS (Table III) ===")
    for col, label in [
        ("Supported Rate", "Supported Rate"),
        ("Fact Recall", "Fact Recall"),
        ("Factual Consistency", "Factual Consistency"),
        ("Information Density", "Information Density"),
        ("Concept Coverage (fixed)", "Concept Coverage"),
        ("Redundancy (fixed)", "Redundancy"),
        ("Composite Score (live)", "Composite"),
    ]:
        b120 = [[float(by_qp[k][m][col]) for m in MODELS] for k in sorted(by_qp)]
        b30 = [[sum(float(x[col]) for x in by_qm_avg[q][m]) / len(by_qm_avg[q][m]) for m in MODELS] for q in sorted(by_qm_avg)]
        _, p120, _ = friedman(b120)
        _, p30, _ = friedman(b30)
        print(f"  {label:20s}: n=120 p={p120:.5f} | n=30 p={p30:.5f}")

    # 5. Within-model Friedman across prompts (n=30 per model)
    print("\n=== WITHIN-MODEL FRIEDMAN ACROSS PROMPTS (Table III, n=30/model) ===")
    for m in MODELS:
        for col, label in [("Composite Score (live)", "Composite"), ("Factual Consistency", "FC"), ("Information Density", "ID")]:
            b30 = [[float(by_qm[(q, m)][p][col]) for p in PROMPTS] for q in sorted(by_q)]
            chi, pv, wv = friedman(b30)
            print(f"  {m:10s} {label:10s}: chi2={chi:5.2f}, p={pv:.4f}, W={wv:.3f}")

    # 6. Auxiliary cross-model audit (Evidence_and_Audit, N=6,478 selected claims)
    ws_ev = wb["Evidence_and_Audit"]
    pairs_lbl = []
    bio_all = Counter()
    bio_ns = Counter()
    for row in ws_ev.iter_rows(min_row=2, values_only=True):
        if row[11] == "YES":
            g_lbl = str(row[5]).strip().lower()
            a_lbl = str(row[6]).strip().lower()
            bio = str(row[7]).strip()
            pairs_lbl.append((g_lbl, a_lbl))
            bio_all[bio] += 1
            if g_lbl == "not supported":
                bio_ns[bio] += 1

    n_sel = len(pairs_lbl)
    exact = sum(1 for a, b in pairs_lbl if a == b)
    flips = sum(1 for a, b in pairs_lbl if {a, b} == {"supported", "contradictory"})
    ku, kl, kq = cohens_kappa(pairs_lbl, ["contradictory", "not supported", "partially_supported", "supported"])
    n_ns = sum(bio_ns.values())

    print(f"\n=== AUXILIARY CROSS-MODEL AUDIT (Section IV-D, N={n_sel}) ===")
    print(f"Exact agreement : {exact}/{n_sel} ({100*exact/n_sel:.2f}%) | Supp<->Contr flips: {flips}")
    print(f"Cohen's kappa   : unweighted={ku:.4f}, linear={kl:.4f}, quadratic={kq:.4f}")
    print(f"Biological truth among Gemma 'Not Supported' (N={n_ns}):")
    for k in ["True", "Partly true / imprecise", "Uncertain", "False"]:
        print(f"  {k:24s}: {bio_ns[k]:4d} ({100*bio_ns[k]/n_ns:.1f}%)")

    wb.close()


if __name__ == "__main__":
    main()
