"""
Aggregate ALL official 5-seed runs from `runs/{lightad,logformer,lograg,lograg_tg}/`
(plus archived `runs/archive_gpt4o_mini/` for LLM scale-sensitivity analysis) and produce
thesis-ready CSV + Markdown tables with ACM SIGSOFT statistical tests
(Mann-Whitney U, Holm-Bonferroni correction, Vargha-Delaney A12, Bootstrap 95% CI).

Outputs (in `thesis/tables/`):
  - all_runs_raw.csv
  - table_rq1_accuracy.{csv,md}
  - table_rq2_rq3_efficiency_cost.{csv,md}
  - table_statistical_tests.{csv,md}
  - table_ablation_baselines.{csv,md}
  - table_nd4_lograg_tg.{csv,md}
  - table_llm_scale_sensitivity.{csv,md}

Usage:
    ./venv/bin/python analysis/aggregate_baselines.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common import statistics as st  # noqa: E402

RUNS_DIR = ROOT / 'runs'
OUT_DIR = ROOT / 'thesis' / 'tables'

PAPER_REFS: Dict[Tuple[str, str, str], str] = {
    ('hdfs', 'lightad', 'dt'): '0.9990',
    ('hdfs', 'lightad', 'knn'): '0.9988',
    ('hdfs', 'lightad', 'slfn'): '0.9962',
    ('hdfs', 'logformer', 'adapter'): '0.98*',
    ('hdfs', 'logformer', 'scratch'): '0.95*',
    ('hdfs', 'lograg', 'deepsvdd_only'): 'N/A',
    ('hdfs', 'lograg', 'gpt'): 'N/A',
    ('hdfs', 'lograg', 'mistral'): 'N/A',
    ('hdfs', 'lograg_tg', 'gpt'): 'Proposed (ND4)',
    ('hdfs', 'lograg_tg', 'mistral'): 'Proposed (ND4)',
    ('bgl', 'lightad', 'semantics_match'): '0.9802',
    ('bgl', 'lightad', 'dt'): 'N/A',
    ('bgl', 'lightad', 'slfn'): 'N/A',
    ('bgl', 'lightad', 'knn'): 'N/A',
    ('bgl', 'logformer', 'scratch'): '0.97*',
    ('bgl', 'logformer', 'adapter'): '0.97*',
    ('bgl', 'lograg', 'mistral'): '0.898 (w=200) / 0.668 (0.5h)',
    ('bgl', 'lograg', 'gpt'): '0.798 (w=200) / 0.888 (0.5h)',
    ('bgl', 'lograg', 'deepsvdd_only'): '0.254',
    ('bgl', 'lograg_tg', 'mistral'): 'Proposed (ND4)',
    ('bgl', 'lograg_tg', 'gpt'): 'Proposed (ND4)',
}

PRIMARY_TG_VARIANTS = {'gpt', 'mistral'}


def _load_runs_from_root(root_dir: Path, skip_archive: bool = True) -> pd.DataFrame:
    rows = []
    for mfile in sorted(root_dir.rglob('metrics.json')):
        rdir = mfile.parent
        if 'smoke' in rdir.parts:
            continue
        if skip_archive and any(part.startswith('archive_') for part in rdir.parts):
            continue
        meta = json.load(open(rdir / 'meta.json', encoding='utf-8'))
        met = json.load(open(mfile, encoding='utf-8'))
        cost = json.load(open(rdir / 'cost.json', encoding='utf-8'))
        hp = meta.get('hyperparams') or {}
        s1 = hp.get('stage1_svdd_metrics') or {}
        d10 = hp.get('d10_retrieval_metrics') or {}
        rows.append({
            'method': meta['method'],
            'dataset': meta['dataset'],
            'variant': meta['variant'],
            'llm_model': hp.get('llm_model'),
            'split': meta['split'],
            'seed': int(meta['seed']),
            'git_commit': meta.get('git_commit'),
            'precision': float(met['precision']),
            'recall': float(met['recall']),
            'f1': float(met['f1']),
            'pr_auc': float(met['pr_auc']) if met.get('pr_auc') is not None else np.nan,
            'svdd_pr_auc': float(s1['pr_auc']) if s1.get('pr_auc') is not None else np.nan,
            'fpr': float(met['fpr']),
            'tp': int(met['tp']),
            'fp': int(met['fp']),
            'tn': int(met['tn']),
            'fn': int(met['fn']),
            'train_time_sec': float(cost['train_time_sec']) if cost.get('train_time_sec') is not None else np.nan,
            'infer_total_sec': float(cost['infer_total_sec']) if cost.get('infer_total_sec') is not None else np.nan,
            'throughput_sps': float(cost['throughput_sps']) if cost.get('throughput_sps') is not None else np.nan,
            'latency_mean_ms': float(cost['latency_mean_ms']) if cost.get('latency_mean_ms') is not None else np.nan,
            'latency_p95_ms': float(cost['latency_p95_ms']) if cost.get('latency_p95_ms') is not None else np.nan,
            'peak_vram_mb': float(cost['peak_vram_mb']) if cost.get('peak_vram_mb') is not None else 0.0,
            'peak_ram_mb': float(cost['peak_ram_mb']) if cost.get('peak_ram_mb') is not None else np.nan,
            'api_calls': int(cost.get('api_calls') or 0),
            'api_prompt_tokens': int(cost.get('api_prompt_tokens') or 0),
            'api_completion_tokens': int(cost.get('api_completion_tokens') or 0),
            'api_cost_usd': float(cost.get('api_cost_usd') or 0.0),
            'valid_json_rate': float(hp['valid_json_rate']) if hp.get('valid_json_rate') is not None else np.nan,
            'n_judged_templates': int(hp['n_judged_templates']) if hp.get('n_judged_templates') is not None else 0,
            'search_space_reduction': float(d10['search_space_reduction']) if 'search_space_reduction' in d10 else np.nan,
            'empty_retrieval_rate': float(d10['empty_retrieval_rate']) if 'empty_retrieval_rate' in d10 else np.nan,
            'contextual_relevance_at_k': float(d10['contextual_relevance_at_k']) if 'contextual_relevance_at_k' in d10 else np.nan,
            'diag_precision_at_k_tg': float(d10['diag_precision_at_k_tg']) if 'diag_precision_at_k_tg' in d10 else np.nan,
            'diag_precision_at_k_flat': float(d10['diag_precision_at_k_flat']) if 'diag_precision_at_k_flat' in d10 else np.nan,
        })
    return pd.DataFrame(rows)


def _fmt_ms(mean: float, std: float) -> str:
    return f"{mean:.4f} ± {std:.4f}"


def _filter_main_5seed(df: pd.DataFrame) -> pd.DataFrame:
    """Keep all 5-seed official configs (exclude 1-seed ND4 ablation variants from primary tables)."""
    mask = ~((df['method'] == 'lograg_tg') & (~df['variant'].isin(PRIMARY_TG_VARIANTS)))
    return df[mask].copy()


def build_rq1_table(df: pd.DataFrame) -> Tuple[pd.DataFrame, str]:
    main_df = _filter_main_5seed(df)
    te = main_df[main_df['split'] == 'test'].copy()
    va = main_df[main_df['split'] == 'val'].groupby(['dataset', 'method', 'variant'])['f1'].mean().rename('val_f1_mean')

    records = []
    for (ds, m, v), g in te.groupby(['dataset', 'method', 'variant']):
        f1s = g['f1'].to_numpy()
        ci = st.bootstrap_ci(f1s, n_bootstrap=5000, confidence=0.95)
        pr_eff = g['svdd_pr_auc'].mean() if m in ('lograg', 'lograg_tg') else g['pr_auc'].mean()
        records.append({
            'dataset': ds, 'method': m, 'variant': v, 'n_seeds': len(g),
            'val_f1_mean': float(va.loc[(ds, m, v)]),
            'precision_mean': g['precision'].mean(), 'precision_std': g['precision'].std(),
            'recall_mean': g['recall'].mean(), 'recall_std': g['recall'].std(),
            'f1_mean': f1s.mean(), 'f1_std': f1s.std(ddof=1),
            'f1_ci95_lo': ci['ci_lower'], 'f1_ci95_hi': ci['ci_upper'],
            'pr_auc_mean': pr_eff,
            'pr_auc_note': 'Stage-1 SVDD (D8)' if m in ('lograg', 'lograg_tg') else 'Direct',
            'fpr_mean': g['fpr'].mean(),
            'tp_mean': g['tp'].mean(), 'fp_mean': g['fp'].mean(),
            'tn_mean': g['tn'].mean(), 'fn_mean': g['fn'].mean(),
            'paper_f1_ref': PAPER_REFS.get((ds, m, v), 'N/A'),
        })
    out = pd.DataFrame(records).sort_values(['dataset', 'f1_mean'], ascending=[False, False]).reset_index(drop=True)

    lines = [
        "# Bảng RQ1: Hiệu năng phân loại chính thức 5 seeds trên HDFS_v1 và BGL (3 Baselines + LogRAG-TG ND4)",
        "",
        "| Dataset | Method | Variant | Val F1 | Test Precision | Test Recall | Test F1 (mean ± std) | 95% CI | PR-AUC | FPR | Paper Ref |",
        "|---|---|---|---:|---:|---:|---:|---|---:|---:|---|",
    ]
    for _, r in out.iterrows():
        pr_s = f"{r['pr_auc_mean']:.4f}" + (" *(S1)*" if r['method'] in ('lograg', 'lograg_tg') else "")
        lines.append(
            f"| {r['dataset'].upper()} | {r['method']} | `{r['variant']}` | {r['val_f1_mean']:.4f} | "
            f"{_fmt_ms(r['precision_mean'], r['precision_std'])} | {_fmt_ms(r['recall_mean'], r['recall_std'])} | "
            f"**{_fmt_ms(r['f1_mean'], r['f1_std'])}** | [{r['f1_ci95_lo']:.4f}, {r['f1_ci95_hi']:.4f}] | "
            f"{pr_s} | {r['fpr_mean']:.4f} | {r['paper_f1_ref']} |"
        )
    lines.append("")
    lines.append("> *Ghi chú:* Nhánh API chính sử dụng `gpt-4.1-2025-04-14` (xem thêm `table_llm_scale_sensitivity.md` để đối chiếu đầy đủ 4 LLM: `Mistral-7B 4-bit`, `gpt-4.1`, `gpt-4.1-mini`, `gpt-4o-mini`). `*(S1)*` là PR-AUC của Stage-1 DeepSVDD theo Quyết định D8.")
    return out, "\n".join(lines) + "\n"


def build_rq2_rq3_table(df: pd.DataFrame) -> Tuple[pd.DataFrame, str]:
    main_df = _filter_main_5seed(df)
    te = main_df[main_df['split'] == 'test'].copy()
    api_tot = main_df.groupby(['dataset', 'method', 'variant']).agg(
        total_api_calls=('api_calls', 'sum'),
        total_prompt_tokens=('api_prompt_tokens', 'sum'),
        total_comp_tokens=('api_completion_tokens', 'sum'),
        total_api_cost_usd=('api_cost_usd', 'sum'),
    )

    records = []
    for (ds, m, v), g in te.groupby(['dataset', 'method', 'variant']):
        api = api_tot.loc[(ds, m, v)]
        records.append({
            'dataset': ds, 'method': m, 'variant': v,
            'f1_mean': g['f1'].mean(),
            'train_sec_mean': g['train_time_sec'].mean(),
            'infer_sec_mean': g['infer_total_sec'].mean(),
            'throughput_sps_mean': g['throughput_sps'].mean(),
            'latency_mean_ms': g['latency_mean_ms'].mean(),
            'latency_p95_ms': g['latency_p95_ms'].mean(),
            'peak_vram_mb_mean': g['peak_vram_mb'].mean(),
            'peak_ram_mb_mean': g['peak_ram_mb'].mean(),
            'total_api_calls_val_test': int(api['total_api_calls']),
            'total_prompt_tokens': int(api['total_prompt_tokens']),
            'total_comp_tokens': int(api['total_comp_tokens']),
            'total_api_cost_usd': float(api['total_api_cost_usd']),
        })
    out = pd.DataFrame(records).sort_values(['dataset', 'f1_mean'], ascending=[False, False]).reset_index(drop=True)

    lines = [
        "# Bảng RQ2 & RQ3: Hiệu năng tính toán, Tài nguyên & Chi phí API (5 seeds — Baselines + LogRAG-TG)",
        "",
        "| Dataset | Method | Variant | Test F1 | Train (s) | Infer (s) | Throughput (u/s) | Latency mean (ms) | Peak VRAM (MB) | Peak RAM (MB) | API Calls (val+test) | API Cost (USD) |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in out.iterrows():
        lat_s = f"{r['latency_mean_ms']:.2f}" if pd.notna(r['latency_mean_ms']) and r['latency_mean_ms'] > 0 else "—"
        lines.append(
            f"| {r['dataset'].upper()} | {r['method']} | `{r['variant']}` | {r['f1_mean']:.4f} | "
            f"{r['train_sec_mean']:.2f} | {r['infer_sec_mean']:.2f} | {r['throughput_sps_mean']:,.1f} | "
            f"{lat_s} | {r['peak_vram_mb_mean']:.1f} | {r['peak_ram_mb_mean']:.1f} | "
            f"{r['total_api_calls_val_test']} | ${r['total_api_cost_usd']:.4f} |"
        )
    lines.append("")
    lines.append("> *Ghi chú:* Độ trễ `Latency mean (ms)` của LightAD/LogFormer đo trên 1 đơn vị (10 warmup + 100 mẫu); của LogRAG/LogRAG-TG là độ trễ trung bình mỗi lời gọi LLM trên 1 template mới (chưa tính cache hit). Chi phí API cộng đủ cả `val + test` qua 5 seeds.")
    return out, "\n".join(lines) + "\n"


def _run_pair_group(te: pd.DataFrame, group_name: str, ds: str,
                    pairs: List[Tuple[Tuple[str, str], Tuple[str, str]]]) -> pd.DataFrame:
    sub = te[te['dataset'] == ds]
    recs = []
    for (m1, v1), (m2, v2) in pairs:
        x = sub[(sub['method'] == m1) & (sub['variant'] == v1)].sort_values('seed')['f1'].to_numpy()
        y = sub[(sub['method'] == m2) & (sub['variant'] == v2)].sort_values('seed')['f1'].to_numpy()
        mw = st.mannwhitneyu_test(x, y)
        p_val = 1.0 if np.isnan(mw['p_value']) else float(mw['p_value'])
        a12 = st.vargha_delaney_a12(x, y)
        recs.append({
            'family': group_name, 'dataset': ds,
            'config_a': f"{m1}:{v1}", 'config_b': f"{m2}:{v2}",
            'f1_a': float(x.mean()), 'f1_b': float(y.mean()),
            'delta_f1': float(x.mean() - y.mean()),
            'u_stat': mw['statistic'], 'p_raw': p_val,
            'a12': a12, 'effect_size': st.effect_size_interpretation(a12),
        })
    pdf = pd.DataFrame(recs)
    hc = st.holm_correction(pdf['p_raw'].tolist(), alpha=0.05)
    pdf['holm_alpha'] = hc['corrected_alpha']
    pdf['significant_holm_05'] = hc['significant']
    return pdf


def build_statistical_tables(df: pd.DataFrame) -> Tuple[pd.DataFrame, str, pd.DataFrame, str]:
    te = _filter_main_5seed(df)
    te = te[te['split'] == 'test'].copy()

    hdfs_main = [('lightad', 'dt'), ('logformer', 'adapter'), ('lograg', 'mistral'), ('lograg', 'gpt')]
    bgl_main = [('lightad', 'semantics_match'), ('logformer', 'adapter'), ('lograg', 'mistral'), ('lograg', 'gpt')]
    hdfs_pairs = [(hdfs_main[i], hdfs_main[j]) for i in range(len(hdfs_main)) for j in range(i + 1, len(hdfs_main))]
    bgl_pairs = [(bgl_main[i], bgl_main[j]) for i in range(len(bgl_main)) for j in range(i + 1, len(bgl_main))]

    nd4_bgl_pairs = [
        (('lograg_tg', 'mistral'), ('lograg', 'mistral')),
        (('lograg_tg', 'mistral'), ('logformer', 'scratch')),
        (('lograg_tg', 'mistral'), ('logformer', 'adapter')),
        (('lograg_tg', 'mistral'), ('lograg_tg', 'gpt')),
        (('lograg_tg', 'gpt'), ('lograg', 'gpt')),
    ]
    nd4_hdfs_pairs = [
        (('lograg_tg', 'gpt'), ('lograg', 'gpt')),
        (('lograg_tg', 'mistral'), ('lograg', 'mistral')),
        (('lograg_tg', 'gpt'), ('lograg_tg', 'mistral')),
    ]

    stat_all = pd.concat([
        _run_pair_group(te, 'HDFS Main 4 Baselines (6 pairs)', 'hdfs', hdfs_pairs),
        _run_pair_group(te, 'BGL Main 4 Baselines (6 pairs)', 'bgl', bgl_pairs),
        _run_pair_group(te, 'ND4 LogRAG-TG vs Baselines (BGL)', 'bgl', nd4_bgl_pairs),
        _run_pair_group(te, 'ND4 LogRAG-TG vs Baselines (HDFS)', 'hdfs', nd4_hdfs_pairs),
    ], ignore_index=True)

    abl_all = pd.concat([
        _run_pair_group(te, 'Parsing Ablation (BGL)', 'bgl', [
            (('lightad', 'semantics_match'), ('lightad', 'dt')),
            (('lightad', 'semantics_match'), ('lightad', 'slfn')),
            (('lightad', 'semantics_match'), ('lightad', 'knn')),
            (('logformer', 'scratch'), ('lightad', 'dt')),
        ]),
        _run_pair_group(te, 'Transfer Ablation (LogFormer)', 'hdfs', [
            (('logformer', 'scratch'), ('logformer', 'adapter')),
        ]),
        _run_pair_group(te, 'Transfer Ablation (LogFormer)', 'bgl', [
            (('logformer', 'scratch'), ('logformer', 'adapter')),
        ]),
        _run_pair_group(te, 'Stage-2 RAG Ablation (HDFS)', 'hdfs', [
            (('lograg', 'mistral'), ('lograg', 'deepsvdd_only')),
            (('lograg', 'gpt'), ('lograg', 'deepsvdd_only')),
        ]),
        _run_pair_group(te, 'Stage-2 RAG Ablation (BGL)', 'bgl', [
            (('lograg', 'mistral'), ('lograg', 'deepsvdd_only')),
            (('lograg', 'gpt'), ('lograg', 'deepsvdd_only')),
            (('lograg', 'mistral'), ('lograg', 'gpt')),
        ]),
    ], ignore_index=True)

    def _to_md(title: str, tdf: pd.DataFrame) -> str:
        lines = [
            f"# {title}",
            "",
            "| Nhóm kiểm định | Dataset | Cấu hình A | Cấu hình B | F1(A) | F1(B) | ΔF1 | p (raw) | Holm α | Sig (α=0.05) | A12 | Effect |",
            "|---|---|---|---|---:|---:|---:|---:|---:|:---:|---:|---|",
        ]
        for _, r in tdf.iterrows():
            sig = "✅" if r['significant_holm_05'] else "—"
            lines.append(
                f"| {r['family']} | {r['dataset'].upper()} | `{r['config_a']}` | `{r['config_b']}` | "
                f"{r['f1_a']:.4f} | {r['f1_b']:.4f} | {r['delta_f1']:+.4f} | {r['p_raw']:.4f} | "
                f"{r['holm_alpha']:.4f} | {sig} | {r['a12']:.2f} | {r['effect_size']} |"
            )
        return "\n".join(lines) + "\n"

    return (
        stat_all, _to_md("Bảng Kiểm định Thống kê (Mann-Whitney U + Holm-Bonferroni + Vargha-Delaney A12)", stat_all),
        abl_all, _to_md("Bảng Kiểm định Ablation (Tiền xử lý Drain, Transfer Learning, Stage-2 RAG)", abl_all),
    )


def build_nd4_table(df: pd.DataFrame) -> Tuple[pd.DataFrame, str]:
    tg_all = df[df['method'] == 'lograg_tg'].copy()
    te = tg_all[tg_all['split'] == 'test'].copy()
    va = tg_all[tg_all['split'] == 'val'].groupby(['dataset', 'variant'])['f1'].mean()
    base_te = df[(df['method'] == 'lograg') & (df['split'] == 'test')].groupby(['dataset', 'variant'])['f1'].mean()
    base_va = df[(df['method'] == 'lograg') & (df['split'] == 'val')].groupby(['dataset', 'variant'])['f1'].mean()

    recs = []
    for (ds, v), g in te.groupby(['dataset', 'variant']):
        base_key = 'mistral' if v.startswith('mistral') else 'gpt'
        bf_te = float(base_te.get((ds, base_key), np.nan))
        bf_va = float(base_va.get((ds, base_key), np.nan))
        recs.append({
            'dataset': ds, 'variant': v, 'n_seeds': len(g),
            'base_val_f1': bf_va, 'tg_val_f1': float(va.loc[(ds, v)]),
            'base_test_f1': bf_te, 'tg_test_f1': g['f1'].mean(), 'tg_test_f1_std': g['f1'].std(ddof=1) if len(g) > 1 else 0.0,
            'delta_test_f1': g['f1'].mean() - bf_te,
            'test_p': g['precision'].mean(), 'test_r': g['recall'].mean(),
            'search_space_reduction': g['search_space_reduction'].mean(),
            'empty_retrieval_rate': g['empty_retrieval_rate'].mean(),
            'contextual_relevance_at_k': g['contextual_relevance_at_k'].mean(),
            'diag_precision_at_k_tg': g['diag_precision_at_k_tg'].mean(),
            'diag_precision_at_k_flat': g['diag_precision_at_k_flat'].mean(),
            'valid_json_rate': g['valid_json_rate'].mean(),
            'peak_vram_mb': g['peak_vram_mb'].mean(),
        })
    out = pd.DataFrame(recs).sort_values(['dataset', 'n_seeds', 'tg_test_f1'], ascending=[True, False, False]).reset_index(drop=True)

    lines = [
        "# Bảng ND4: Đối chiếu LogRAG-TG vs. Baseline LogRAG & Chỉ số Truy xuất D10",
        "",
        "| Dataset | Variant (Seeds) | Base Val → TG Val | Base Test → **TG Test F1** | ΔTest F1 | Test P / R | Giảm KB | Empty % | CtxRel@5 | DiagP@5 (TG/Flat) | VRAM (MB) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in out.iterrows():
        std_s = f"±{r['tg_test_f1_std']:.4f}" if r['n_seeds'] > 1 else "(s=42)"
        lines.append(
            f"| {r['dataset'].upper()} | `{r['variant']}` ({r['n_seeds']}) | {r['base_val_f1']:.4f} → {r['tg_val_f1']:.4f} | "
            f"{r['base_test_f1']:.4f} → **{r['tg_test_f1']:.4f}** {std_s} | **{r['delta_test_f1']:+.4f}** | "
            f"{r['test_p']:.4f} / {r['test_r']:.4f} | {r['search_space_reduction']:.1%} | {r['empty_retrieval_rate']:.1%} | "
            f"{r['contextual_relevance_at_k']:.4f} | {r['diag_precision_at_k_tg']:.3f} / {r['diag_precision_at_k_flat']:.3f} | "
            f"{r['peak_vram_mb']:.0f} |"
        )
    return out, "\n".join(lines) + "\n"


def build_llm_scale_table(df_main: pd.DataFrame) -> Tuple[pd.DataFrame, str]:
    frames = []
    cur = df_main[(df_main['method'].isin(['lograg', 'lograg_tg'])) & (df_main['variant'].isin(['gpt', 'mistral']))].copy()
    cur['backbone'] = cur['variant'].map({'gpt': 'gpt-4.1-2025-04-14', 'mistral': 'Mistral-7B-Instruct-v0.2 (4-bit)'})
    frames.append(cur)

    for arch_name, bb_label in [
        ('archive_gpt41_mini', 'gpt-4.1-mini-2025-04-14'),
        ('archive_gpt4o_mini', 'gpt-4o-mini-2024-07-18'),
    ]:
        arch_dir = RUNS_DIR / arch_name
        if arch_dir.exists():
            df_arch = _load_runs_from_root(arch_dir, skip_archive=False)
            if len(df_arch) > 0:
                df_arch = df_arch[df_arch['variant'] == 'gpt'].copy()
                df_arch['backbone'] = bb_label
                frames.append(df_arch)

    comb = pd.concat(frames, ignore_index=True)
    te = comb[comb['split'] == 'test']
    va = comb[comb['split'] == 'val'].groupby(['dataset', 'method', 'backbone'])['f1'].mean()
    cost_sum = comb.groupby(['dataset', 'method', 'backbone'])['api_cost_usd'].sum()

    recs = []
    for (ds, m, bb), g in te.groupby(['dataset', 'method', 'backbone']):
        recs.append({
            'dataset': ds, 'method': m, 'backbone': bb,
            'val_f1': float(va.loc[(ds, m, bb)]),
            'test_p': g['precision'].mean(), 'test_r': g['recall'].mean(),
            'test_f1': g['f1'].mean(), 'test_f1_std': g['f1'].std(ddof=1),
            'valid_json_rate': g['valid_json_rate'].mean(),
            'api_cost_usd_total': float(cost_sum.loc[(ds, m, bb)]),
        })
    out = pd.DataFrame(recs).sort_values(['dataset', 'method', 'test_f1'], ascending=[True, True, False]).reset_index(drop=True)

    lines = [
        "# Bảng Phụ lục RQ3: Độ nhạy theo Quy mô & Thế hệ LLM (4 Backbones, 5 seeds)",
        "",
        "| Dataset | Method | LLM Backbone | Val F1 | Test P | Test R | Test F1 (mean ± std) | Valid JSON | Total Cost (val+test) |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in out.iterrows():
        lines.append(
            f"| {r['dataset'].upper()} | {r['method']} | `{r['backbone']}` | {r['val_f1']:.4f} | "
            f"{r['test_p']:.4f} | {r['test_r']:.4f} | **{_fmt_ms(r['test_f1'], r['test_f1_std'])}** | "
            f"{r['valid_json_rate']:.1%} | ${r['api_cost_usd_total']:.4f} |"
        )
    return out, "\n".join(lines) + "\n"


def verify_audits() -> Dict[str, dict]:
    audits = {}
    for prefix, sub in [('lograg', 'lograg_kb_audit'), ('lograg_tg', 'lograg_tg_kb_audit')]:
        for ds in ('hdfs', 'bgl'):
            p = RUNS_DIR / prefix / f'{sub}_{ds}.json'
            assert p.is_file(), f"Missing D7 audit file: {p}"
            a = json.load(open(p, encoding='utf-8'))
            assert a.get('leakage_free') is True and a.get('test_line_id_overlap_with_kb') == 0
            audits[f'{prefix}_{ds}'] = a
    return audits


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df = _load_runs_from_root(RUNS_DIR, skip_archive=True)
    audits = verify_audits()

    df.to_csv(OUT_DIR / 'all_runs_raw.csv', index=False)

    rq1_df, rq1_md = build_rq1_table(df)
    rq1_df.to_csv(OUT_DIR / 'table_rq1_accuracy.csv', index=False)
    (OUT_DIR / 'table_rq1_accuracy.md').write_text(rq1_md, encoding='utf-8')

    rq23_df, rq23_md = build_rq2_rq3_table(df)
    rq23_df.to_csv(OUT_DIR / 'table_rq2_rq3_efficiency_cost.csv', index=False)
    (OUT_DIR / 'table_rq2_rq3_efficiency_cost.md').write_text(rq23_md, encoding='utf-8')

    stat_df, stat_md, abl_df, abl_md = build_statistical_tables(df)
    stat_df.to_csv(OUT_DIR / 'table_statistical_tests.csv', index=False)
    (OUT_DIR / 'table_statistical_tests.md').write_text(stat_md, encoding='utf-8')
    abl_df.to_csv(OUT_DIR / 'table_ablation_baselines.csv', index=False)
    (OUT_DIR / 'table_ablation_baselines.md').write_text(abl_md, encoding='utf-8')

    nd4_df, nd4_md = build_nd4_table(df)
    nd4_df.to_csv(OUT_DIR / 'table_nd4_lograg_tg.csv', index=False)
    (OUT_DIR / 'table_nd4_lograg_tg.md').write_text(nd4_md, encoding='utf-8')

    llm_df, llm_md = build_llm_scale_table(df)
    llm_df.to_csv(OUT_DIR / 'table_llm_scale_sensitivity.csv', index=False)
    (OUT_DIR / 'table_llm_scale_sensitivity.md').write_text(llm_md, encoding='utf-8')

    n_main_test = (_filter_main_5seed(df)['split'] == 'test').sum()
    print(f"✅ Aggregated {len(df)} split-seed records ({n_main_test} main 5-seed test runs + 3 BGL ND4 ablations)")
    print(f"✅ Verified {len(audits)}/4 D7 leakage audits (all overlap == 0)")
    print(f"✅ Saved 13 table files to {OUT_DIR}/")


if __name__ == '__main__':
    main()
