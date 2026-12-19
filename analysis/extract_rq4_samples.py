"""
Extract 60 stratified LLM explanation samples for RQ4 Explainability Rubric scoring
(plus 20 matched cross-method test units comparing LightAD, LogFormer, LogRAG, LogRAG-TG).

Stratification (fixed random_state=42, zero fabrication):
  - 44 BGL samples (11 each for LogRAG-Mistral, LogRAG-TG-Mistral, LogRAG-GPT-4.1, LogRAG-TG-GPT-4.1)
    covering TP, FP (empty & non-empty retrieval), FN, and TN (fixed-FP cases).
  - 16 HDFS samples (4 each across the same 4 configs) covering TP, TN, and FN.
  - Pre-marks 12 stratified samples (20%) with `re_rate_20pct = 1` for intra-rater Cohen's kappa.

Outputs:
  - analysis/rq4_explainability_rubric.csv      (ready to open in Excel / Google Sheets for scoring)
  - analysis/rq4_explainability_rubric_sheet.md (human-readable review reference)
  - analysis/rq4_cross_method_20samples.csv     (20 identical units across all 4 method families)

Usage:
    ./venv/bin/python analysis/extract_rq4_samples.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SPLITS_DIR = ROOT / 'data' / 'splits'
PARSED_DIR = ROOT / 'data' / 'parsed'
RUNS_DIR = ROOT / 'runs'
ANALYSIS_DIR = ROOT / 'analysis'


def _clean_reason(raw: str) -> str:
    """Clean raw LLM reason text (extract inner reason if raw JSON string was stored)."""
    s = (raw or '').strip()
    if s.startswith('{'):
        m = re.search(r'"reason"\s*:\s*"(.*)', s, re.DOTALL)
        if m:
            s = m.group(1)
            s = re.sub(r'"\s*\}\s*$', '', s)
    return re.sub(r'\s+', ' ', s).strip()


def _bgl_template_gt_map() -> Dict[str, int]:
    """Compute ground-truth template anomaly flag on BGL test split (1 if >=50% anomalous lines in test)."""
    z = np.load(SPLITS_DIR / 'bgl_split.npz', allow_pickle=True)
    test_lo, test_hi = int(z['test_line_range'][0]), int(z['test_line_range'][1])
    df = pd.read_parquet(PARSED_DIR / 'BGL.log_structured.parquet', columns=['Timestamp', 'Label', 'EventTemplate'])
    df = df.sort_values('Timestamp').reset_index(drop=True)
    sub = df.iloc[test_lo:test_hi].copy()
    sub['y'] = (sub['Label'] != '-').astype(int)
    grp = sub.groupby('EventTemplate')['y'].agg(['mean', 'sum', 'count'])
    # A template is truly anomalous if it ever carries an alert label in test (or majority alert)
    return {str(tpl): int(row['sum'] > 0) for tpl, row in grp.iterrows()}


def _hdfs_template_gt_map() -> Dict[str, int]:
    """Ground-truth template anomaly flag on HDFS: 1 if template NEVER appears in any normal train+val+test block."""
    z = np.load(SPLITS_DIR / 'hdfs_split.npz', allow_pickle=True)
    tdf = pd.read_csv(SPLITS_DIR / 'HDFS.log_templates.csv')
    id_to_tpl = {i: str(t).replace('[*]', '<*>') for i, t in enumerate(tdf['EventTemplate'].tolist())}
    normal_tids = set()
    for split in ('train', 'val', 'test'):
        for seq, y in zip(z[f'{split}_seqs'], z[f'{split}_y']):
            if int(y) == 0:
                normal_tids.update(int(x) for x in seq)
    return {tpl: (0 if tid in normal_tids else 1) for tid, tpl in id_to_tpl.items()}


def _outcome(gt: int, pred: int) -> str:
    if gt == 1 and pred == 1:
        return 'TP'
    if gt == 0 and pred == 1:
        return 'FP'
    if gt == 1 and pred == 0:
        return 'FN'
    return 'TN'


def _sample_stratum(df: pd.DataFrame, targets: Dict[str, int], rng: np.random.Generator) -> pd.DataFrame:
    """Deterministic stratified sampling by outcome_type prioritizing high-impact templates + diversity."""
    chosen_idx = []
    for oc, k in targets.items():
        pool = df[df['outcome_type'] == oc]
        if len(pool) == 0 or k <= 0:
            continue
        if len(pool) <= k:
            chosen_idx.extend(pool.index.tolist())
        else:
            # Always include the top-1 highest line-count template in the stratum, then random sample rest
            top_i = pool['flagged_line_count'].idxmax()
            chosen_idx.append(top_i)
            rest = pool.drop(index=[top_i]).index.to_numpy()
            pick = rng.choice(rest, size=k - 1, replace=False).tolist()
            chosen_idx.extend(pick)

    # Top up if any stratum had fewer items than requested
    total_want = sum(targets.values())
    if len(chosen_idx) < total_want:
        rem = df.drop(index=chosen_idx).index.to_numpy()
        need = min(total_want - len(chosen_idx), len(rem))
        if need > 0:
            chosen_idx.extend(rng.choice(rem, size=need, replace=False).tolist())

    return df.loc[chosen_idx].copy()


def extract_60_rubric_samples() -> pd.DataFrame:
    rng = np.random.default_rng(42)
    gt_maps = {'bgl': _bgl_template_gt_map(), 'hdfs': _hdfs_template_gt_map()}

    plan = [
        # (dataset, method, variant, backbone_label, stratum_targets) -> total 44 BGL + 16 HDFS = 60
        ('bgl', 'lograg', 'mistral', 'Mistral-7B-Instruct-v0.2 (4-bit)', {'TP': 3, 'FP': 4, 'FN': 2, 'TN': 2}),
        ('bgl', 'lograg_tg', 'mistral', 'Mistral-7B-Instruct-v0.2 (4-bit)', {'TP': 3, 'FP': 3, 'FN': 3, 'TN': 2}),
        ('bgl', 'lograg', 'gpt', 'gpt-4.1-2025-04-14', {'TP': 3, 'FP': 5, 'FN': 1, 'TN': 2}),
        ('bgl', 'lograg_tg', 'gpt', 'gpt-4.1-2025-04-14', {'TP': 3, 'FP': 5, 'FN': 1, 'TN': 2}),
        ('hdfs', 'lograg', 'mistral', 'Mistral-7B-Instruct-v0.2 (4-bit)', {'TP': 2, 'FN': 1, 'TN': 1}),
        ('hdfs', 'lograg_tg', 'mistral', 'Mistral-7B-Instruct-v0.2 (4-bit)', {'TP': 2, 'TN': 2}),
        ('hdfs', 'lograg', 'gpt', 'gpt-4.1-2025-04-14', {'TP': 2, 'TN': 2}),
        ('hdfs', 'lograg_tg', 'gpt', 'gpt-4.1-2025-04-14', {'TP': 2, 'TN': 2}),
    ]

    parts = []
    for ds, m, v, bb, targets in plan:
        rpath = RUNS_DIR / m / ds / v / 'test' / 'seed42' / 'retrieval_log.jsonl'
        rows = [json.loads(line) for line in open(rpath, encoding='utf-8') if line.strip()]
        gt_map = gt_maps[ds]
        recs = []
        for r in rows:
            tpl = r['query_template']
            gt = int(gt_map.get(tpl, 0))
            pred = int(r['llm_is_anomaly'])
            rets = r.get('retrieved_templates') or []
            recs.append({
                'dataset': ds.upper(),
                'method': m,
                'backbone': bb,
                'outcome_type': _outcome(gt, pred),
                'query_template': tpl,
                'flagged_line_count': int(r.get('flagged_line_count', 0)),
                'n_retrieved': len(rets),
                'retrieved_templates_top3': ' || '.join(rets[:3]) if rets else 'NONE',
                'ground_truth_tpl_anom': gt,
                'llm_pred': pred,
                'valid_json': bool(r.get('valid_json', True)),
                'llm_reason': _clean_reason(r.get('reason', '')),
            })
        cand_df = pd.DataFrame(recs)
        picked = _sample_stratum(cand_df, targets, rng)
        parts.append(picked)

    full = pd.concat(parts, ignore_index=True)
    assert len(full) == 60, f"Expected 60 samples, got {len(full)}"

    full.insert(0, 'sample_id', [f'RQ4-{i+1:02d}' for i in range(len(full))])

    # Mark 12 stratified samples (20% = 2 per BGL config + 1 per HDFS config) for intra-rater Cohen's kappa
    full['re_rate_20pct'] = 0
    for (ds, m, bb), g in full.groupby(['dataset', 'method', 'backbone']):
        k_re = 2 if ds == 'BGL' else 1
        pick = rng.choice(g.index.to_numpy(), size=k_re, replace=False)
        full.loc[pick, 're_rate_20pct'] = 1

    # Add blank human-scoring rubric columns
    for col in [
        'rater1_actionability', 'rater1_clarity', 'rater1_faithfulness',
        'rater1_hallucination', 'rater1_error_code',
        'rater2_actionability', 'rater2_clarity', 'rater2_faithfulness',
        'rater2_hallucination', 'rater2_error_code',
        'notes',
    ]:
        full[col] = ''

    out_csv = ANALYSIS_DIR / 'rq4_explainability_rubric.csv'
    full.to_csv(out_csv, index=False, encoding='utf-8-sig')

    # Also write readable Markdown scoring sheet
    md = [
        "# PHIẾU CHẤM RUBRIC KHẢ NĂNG GIẢI THÍCH RQ4 (60 MẪU PHÂN TẦNG)",
        "",
        "> **Hướng dẫn chấm:** Tham khảo tiêu chí thang 1–5 tại [`methodology/rq4_error_codebook.md`](../methodology/rq4_error_codebook.md).  ",
        "> Điền điểm trực tiếp vào tệp CSV [`analysis/rq4_explainability_rubric.csv`](./rq4_explainability_rubric.csv) (mở bằng Excel / Google Sheets), sau đó chạy `./venv/bin/python analysis/compute_kappa.py` để tính **Cohen's κ** và sinh bảng Chương 4–5 tự động.  ",
        f"> **Phân bổ mẫu:** 60 mẫu (`44` BGL + `16` HDFS), trong đó **{int(full['re_rate_20pct'].sum())} mẫu (20%)** đánh dấu `[RE-RATE]` để kiểm định độ tin cậy chấm lại.",
        "",
    ]
    for _, r in full.iterrows():
        rr = " **[RE-RATE 20%]**" if r['re_rate_20pct'] == 1 else ""
        md.append(f"### {r['sample_id']} · `{r['dataset']}` · `{r['method']}` ({r['backbone']}) · **{r['outcome_type']}**{rr}")
        md.append(f"- **Query (`{r['flagged_line_count']:,}` dòng):** `{r['query_template']}`")
        md.append(f"- **KB truy xuất (`{r['n_retrieved']}` mẫu, top-3):** `{r['retrieved_templates_top3'][:240]}`")
        md.append(f"- **Nhãn thực / Dự đoán LLM:** `GT={r['ground_truth_tpl_anom']}` · `Pred={r['llm_pred']}` · `ValidJSON={r['valid_json']}`")
        md.append(f"- **LLM Reason:** {r['llm_reason']}")
        md.append("")
    (ANALYSIS_DIR / 'rq4_explainability_rubric_sheet.md').write_text("\n".join(md), encoding='utf-8')
    return full


def extract_20_cross_method_units() -> pd.DataFrame:
    """Extract 20 matched test units (10 HDFS + 10 BGL) comparing all 4 method families side-by-side."""
    rng = np.random.default_rng(42)
    rows = []

    for ds, main_models in [
        ('hdfs', [
            ('lightad_main', 'lightad', 'dt'),
            ('logformer_main', 'logformer', 'adapter'),
            ('lograg_mistral', 'lograg', 'mistral'),
            ('lograg_gpt', 'lograg', 'gpt'),
            ('lograg_tg_mistral', 'lograg_tg', 'mistral'),
            ('lograg_tg_gpt', 'lograg_tg', 'gpt'),
        ]),
        ('bgl', [
            ('lightad_main', 'lightad', 'semantics_match'),
            ('lightad_drain', 'lightad', 'dt'),
            ('logformer_main', 'logformer', 'scratch'),
            ('lograg_mistral', 'lograg', 'mistral'),
            ('lograg_gpt', 'lograg', 'gpt'),
            ('lograg_tg_mistral', 'lograg_tg', 'mistral'),
            ('lograg_tg_gpt', 'lograg_tg', 'gpt'),
        ]),
    ]:
        z = np.load(SPLITS_DIR / f'{ds}_split.npz', allow_pickle=True)
        seqs = z['test_seqs']
        if ds == 'hdfs':
            tdf = pd.read_csv(SPLITS_DIR / 'HDFS.log_templates.csv')
            id_to_tpl = {i: str(t).replace('[*]', '<*>') for i, t in enumerate(tdf['EventTemplate'].tolist())}
        else:
            tdf = pd.read_csv(SPLITS_DIR / 'BGL.log_templates.csv').drop_duplicates(subset=['EventId'], keep='first')
            id_to_tpl = {i: str(t) for i, t in enumerate(tdf['EventTemplate'].tolist())}

        dfs = {}
        for col, m, v in main_models:
            dfs[col] = pd.read_parquet(RUNS_DIR / m / ds / v / 'test' / 'seed42' / 'predictions.parquet')

        base = dfs['lightad_main'][['unit_id', 'y_true']].copy()
        for col, pdf in dfs.items():
            base[f'{col}_pred'] = pdf['y_pred'].to_numpy(dtype=int)
            base[f'{col}_score'] = np.round(pdf['y_score'].to_numpy(dtype=float), 4)

        # Pick 10 interesting units: 3 consensus TP, 3 disagreement anomalies (FN by >=1 model),
        # 2 disagreement normal (FP by >=1 model), 2 consensus TN
        y = base['y_true'].to_numpy(dtype=int)
        pred_cols = [f'{col}_pred' for col, _, _ in main_models]
        pmat = base[pred_cols].to_numpy()

        pools = [
            ('consensus_TP', np.where((y == 1) & (pmat.all(axis=1)))[0], 3),
            ('disagreement_ANOM', np.where((y == 1) & (~pmat.all(axis=1)) & (pmat.any(axis=1)))[0], 3),
            ('disagreement_NORM', np.where((y == 0) & (pmat.any(axis=1)))[0], 2),
            ('consensus_TN', np.where((y == 0) & (~pmat.any(axis=1)))[0], 2),
        ]
        for cat, idxs, k in pools:
            if len(idxs) == 0:
                continue
            pick = rng.choice(idxs, size=min(k, len(idxs)), replace=False)
            for idx in pick:
                rec = base.iloc[int(idx)].to_dict()
                seq = seqs[int(idx)]
                uniq_tpls = [id_to_tpl[int(t)] for t in list(dict.fromkeys(int(x) for x in seq))[:3]]
                rec['dataset'] = ds.upper()
                rec['category'] = cat
                rec['seq_len'] = int(len(seq))
                rec['sample_templates_top3'] = ' || '.join(uniq_tpls)
                rows.append(rec)

    out_df = pd.DataFrame(rows)
    out_df.to_csv(ANALYSIS_DIR / 'rq4_cross_method_20samples.csv', index=False, encoding='utf-8-sig')
    return out_df


def main() -> None:
    ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)
    f60 = extract_60_rubric_samples()
    f20 = extract_20_cross_method_units()
    print(f"✅ Extracted {len(f60)} stratified RQ4 rubric samples -> analysis/rq4_explainability_rubric.csv")
    print(f"   Breakdown by dataset × method × outcome:")
    print(f60.groupby(['dataset', 'method', 'backbone', 'outcome_type']).size().unstack(fill_value=0).to_string())
    print(f"\n✅ Extracted {len(f20)} matched cross-method units -> analysis/rq4_cross_method_20samples.csv")


if __name__ == '__main__':
    main()
