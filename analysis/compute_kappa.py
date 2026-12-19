"""
Compute Inter-rater / Intra-rater Reliability (Cohen's kappa) and RQ4 Explainability
Rubric summary tables from a completed `analysis/rq4_explainability_rubric.csv`.

Computes:
  - Quadratic-weighted Cohen's kappa (ordinal 1-5 rubric: Actionability, Clarity, Faithfulness)
  - Unweighted Cohen's kappa (categorical: hallucination_flag, primary_error_code)
  - Exact agreement % and mean ± std per method × backbone × dataset
  - Automatic output to `thesis/tables/table_rq4_explainability.{csv,md}`

Usage:
    ./venv/bin/python analysis/compute_kappa.py
    ./venv/bin/python analysis/compute_kappa.py --input path/to/filled_rubric.csv --out-dir thesis/tables
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSV = ROOT / 'analysis' / 'rq4_explainability_rubric.csv'
DEFAULT_OUT = ROOT / 'thesis' / 'tables'

ORDINAL_COLS = ['actionability', 'clarity', 'faithfulness']


def interpret_kappa(k: float) -> str:
    if np.isnan(k):
        return 'N/A (constant)'
    if k < 0.0:
        return 'poor'
    if k < 0.21:
        return 'slight'
    if k < 0.41:
        return 'fair'
    if k < 0.61:
        return 'moderate'
    if k < 0.81:
        return 'substantial'
    return 'almost_perfect'


def safe_kappa(y1: np.ndarray, y2: np.ndarray, weights: str | None = None) -> float:
    if len(y1) == 0:
        return float('nan')
    if np.array_equal(y1, y2) and len(set(y1.tolist())) == 1:
        return 1.0
    return float(cohen_kappa_score(y1, y2, weights=weights))


def evaluate_rubric(csv_path: Path, out_dir: Path) -> Tuple[pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(csv_path)

    # Validate rater1 completion
    r1_cols = [f'rater1_{c}' for c in ORDINAL_COLS + ['hallucination']]
    missing_r1 = df[r1_cols].isna().any(axis=1).sum()
    if missing_r1 > 0:
        raise ValueError(
            f"{missing_r1}/{len(df)} rows are missing rater1 scores in {csv_path}. "
            f"Please complete human scoring before running compute_kappa.py."
        )

    for c in ORDINAL_COLS:
        vals = df[f'rater1_{c}'].astype(int)
        if not vals.between(1, 5).all():
            raise ValueError(f"rater1_{c} contains values outside 1..5")

    # 1. Reliability (rows where rater2 is filled)
    kappa_rows: List[Dict] = []
    for c in ORDINAL_COLS:
        sub = df.dropna(subset=[f'rater1_{c}', f'rater2_{c}'])
        if len(sub) > 0:
            y1 = sub[f'rater1_{c}'].astype(int).to_numpy()
            y2 = sub[f'rater2_{c}'].astype(int).to_numpy()
            k_quad = safe_kappa(y1, y2, weights='quadratic')
            k_lin = safe_kappa(y1, y2, weights='linear')
            k_unw = safe_kappa(y1, y2, weights=None)
            agree = float(np.mean(y1 == y2))
            agree_pm1 = float(np.mean(np.abs(y1 - y2) <= 1))
            kappa_rows.append({
                'criterion': c,
                'n_paired': len(sub),
                'exact_agreement': agree,
                'within_1_agreement': agree_pm1,
                'kappa_quadratic': k_quad,
                'kappa_linear': k_lin,
                'kappa_unweighted': k_unw,
                'interpretation': interpret_kappa(k_quad),
                'meets_threshold_075': bool(k_quad >= 0.75),
            })

    for c in ['hallucination', 'error_code']:
        sub = df.dropna(subset=[f'rater1_{c}', f'rater2_{c}'])
        sub = sub[(sub[f'rater1_{c}'].astype(str).str.strip() != '') & (sub[f'rater2_{c}'].astype(str).str.strip() != '')]
        if len(sub) > 0:
            if c == 'hallucination':
                y1 = sub[f'rater1_{c}'].astype(float).astype(int).to_numpy()
                y2 = sub[f'rater2_{c}'].astype(float).astype(int).to_numpy()
            else:
                y1 = sub[f'rater1_{c}'].astype(str).str.strip().to_numpy()
                y2 = sub[f'rater2_{c}'].astype(str).str.strip().to_numpy()
            k_unw = safe_kappa(y1, y2, weights=None)
            kappa_rows.append({
                'criterion': c,
                'n_paired': len(sub),
                'exact_agreement': float(np.mean(y1 == y2)),
                'within_1_agreement': np.nan,
                'kappa_quadratic': np.nan,
                'kappa_linear': np.nan,
                'kappa_unweighted': k_unw,
                'interpretation': interpret_kappa(k_unw),
                'meets_threshold_075': bool(k_unw >= 0.75),
            })
    kappa_df = pd.DataFrame(kappa_rows)

    # 2. Summary by dataset × method × backbone (using rater1 scores; average with rater2 if both exist)
    for c in ORDINAL_COLS:
        df[f'score_{c}'] = df[f'rater1_{c}'].astype(float)
    df['hallucination_bin'] = df['rater1_hallucination'].astype(float)

    agg = (
        df.groupby(['dataset', 'method', 'backbone'], as_index=False)
        .agg(
            n=('sample_id', 'count'),
            act_mean=('score_actionability', 'mean'), act_std=('score_actionability', 'std'),
            clr_mean=('score_clarity', 'mean'), clr_std=('score_clarity', 'std'),
            fth_mean=('score_faithfulness', 'mean'), fth_std=('score_faithfulness', 'std'),
            hallucination_rate=('hallucination_bin', 'mean'),
        )
    )
    agg['overall_mean'] = agg[['act_mean', 'clr_mean', 'fth_mean']].mean(axis=1)

    out_dir.mkdir(parents=True, exist_ok=True)
    agg.to_csv(out_dir / 'table_rq4_explainability.csv', index=False)
    kappa_df.to_csv(out_dir / 'table_rq4_kappa.csv', index=False)

    md = [
        "# Bảng RQ4: Đánh giá Khả năng Giải thích (Rubric 1–5) & Độ tin cậy Cohen's κ",
        "",
        "## 1. Điểm Rubric trung bình (mean ± std) theo mô hình & LLM backbone",
        "",
        "| Dataset | Method | LLM Backbone | N | Actionability (1–5) | Clarity (1–5) | Faithfulness (1–5) | Trung bình | Tỷ lệ Ảo giác |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in agg.iterrows():
        md.append(
            f"| {r['dataset']} | `{r['method']}` | `{r['backbone']}` | {int(r['n'])} | "
            f"{r['act_mean']:.2f} ± {r['act_std']:.2f} | {r['clr_mean']:.2f} ± {r['clr_std']:.2f} | "
            f"{r['fth_mean']:.2f} ± {r['fth_std']:.2f} | **{r['overall_mean']:.2f}** | {r['hallucination_rate']:.1%} |"
        )
    md.extend([
        "",
        "## 2. Độ đồng thuận liên/nội người chấm (Cohen's κ)",
        "",
        "| Tiêu chí | N cặp | Khớp chính xác | Khớp ±1 | κ (Quadratic) | κ (Unweighted) | Diễn giải | Đạt ≥ 0.75 |",
        "|---|---:|---:|---:|---:|---:|---|:---:|",
    ])
    for _, r in kappa_df.iterrows():
        w1 = f"{r['within_1_agreement']:.1%}" if pd.notna(r['within_1_agreement']) else "—"
        kq = f"{r['kappa_quadratic']:.3f}" if pd.notna(r['kappa_quadratic']) else "—"
        ku = f"{r['kappa_unweighted']:.3f}" if pd.notna(r['kappa_unweighted']) else "—"
        ok = "✅" if r['meets_threshold_075'] else "⚠️"
        md.append(
            f"| `{r['criterion']}` | {int(r['n_paired'])} | {r['exact_agreement']:.1%} | {w1} | {kq} | {ku} | {r['interpretation']} | {ok} |"
        )

    (out_dir / 'table_rq4_explainability.md').write_text("\n".join(md) + "\n", encoding='utf-8')
    return agg, kappa_df


def main() -> None:
    ap = argparse.ArgumentParser(description="Compute RQ4 explainability rubric summary & Cohen's kappa")
    ap.add_argument('--input', type=Path, default=DEFAULT_CSV)
    ap.add_argument('--out-dir', type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()
    agg, kdf = evaluate_rubric(args.input, args.out_dir)
    print(f"✅ Wrote {args.out_dir / 'table_rq4_explainability.md'} & table_rq4_kappa.csv")
    print(agg.to_string(index=False))
    print("\nCohen's kappa:")
    print(kdf.to_string(index=False))


if __name__ == '__main__':
    main()
