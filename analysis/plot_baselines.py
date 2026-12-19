"""
Generate publication-grade vector SVG figures for Chapter 4, Reproduction Report,
and ND4 Ablation Report directly from `thesis/tables/*.csv`.

Zero external plotting dependencies required (pure Python SVG generation).

Outputs (in `thesis/figures/`):
  - fig1_f1_comparison_hdfs_bgl.svg
  - fig2_ablation_drift_transfer_rag.svg
  - fig3_pareto_f1_vs_latency_vram.svg
  - fig4_nd4_lograg_tg_comparison.svg

Usage:
    ./venv/bin/python analysis/plot_baselines.py
"""

from __future__ import annotations

import math
from html import escape
from pathlib import Path
from typing import List

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
TABLES_DIR = ROOT / 'thesis' / 'tables'
FIG_DIR = ROOT / 'thesis' / 'figures'

FONT = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"

COLORS = {
    'lightad_main': '#1b6ca8',
    'lightad_drain': '#7fb3d5',
    'logformer_scratch': '#2e8b57',
    'logformer_adapter': '#66bb6a',
    'lograg_mistral': '#e67e22',
    'lograg_tg_mistral': '#d35400',
    'lograg_gpt': '#c0392b',
    'lograg_tg_gpt': '#8e44ad',
    'lograg_svdd': '#95a5a6',
}


def _svg_header(w: int, h: int, title: str) -> List[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        f'<title>{escape(title)}</title>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<style>text {{ font-family: {FONT}; fill: #1f2937; }} .muted {{ fill: #6b7280; }} .grid {{ stroke: #e5e7eb; stroke-width: 1; }} .axis {{ stroke: #374151; stroke-width: 1.4; }}</style>',
    ]


def _lookup(df: pd.DataFrame, ds: str, m: str, v: str) -> pd.Series:
    sub = df[(df['dataset'] == ds) & (df['method'] == m) & (df['variant'] == v)]
    assert len(sub) == 1, f"Expected 1 row for {(ds, m, v)}, got {len(sub)}"
    return sub.iloc[0]


def plot_fig1_f1_comparison(rq1: pd.DataFrame, out_path: Path) -> None:
    """Side-by-side bar comparison across all 3 baselines + LogRAG-TG (ND4) on HDFS and BGL."""
    w, h = 1120, 520
    svg = _svg_header(w, h, "Figure 1: Official 5-Seed Test F1 Comparison (3 Baselines + LogRAG-TG ND4)")

    svg.append(f'<text x="{w/2}" y="34" text-anchor="middle" font-size="18" font-weight="700">So sánh Test F1 chính thức (5 seeds): 3 Baseline &amp; Đề xuất LogRAG-TG (ND4)</text>')
    svg.append(f'<text x="{w/2}" y="55" text-anchor="middle" font-size="12" class="muted">Unified splits (HDFS 80/10/10; BGL 70/15/15 cửa sổ 20s/10s) · API chính: gpt-4.1-mini · Thanh sai số = ±1 SD</text>')

    panels = [
        ('hdfs', 'HDFS_v1 (57,507 test blocks)', 62, [
            ('LightAD (dt)', 'lightad', 'dt', COLORS['lightad_main']),
            ('LogFormer (scratch)', 'logformer', 'scratch', COLORS['logformer_scratch']),
            ('LogFormer (adapter)', 'logformer', 'adapter', COLORS['logformer_adapter']),
            ('LogRAG-TG (GPT-4.1)', 'lograg_tg', 'gpt', COLORS['lograg_tg_gpt']),
            ('LogRAG-TG (Mistral)', 'lograg_tg', 'mistral', COLORS['lograg_tg_mistral']),
            ('LogRAG (Mistral)', 'lograg', 'mistral', COLORS['lograg_mistral']),
            ('LogRAG (GPT-4.1)', 'lograg', 'gpt', COLORS['lograg_gpt']),
        ]),
        ('bgl', 'BGL (22,791 test windows · 83.5% drift)', 590, [
            ('LightAD (sem_match)', 'lightad', 'semantics_match', COLORS['lightad_main']),
            ('LogRAG-TG (Mistral)', 'lograg_tg', 'mistral', COLORS['lograg_tg_mistral']),
            ('LogFormer (scratch)', 'logformer', 'scratch', COLORS['logformer_scratch']),
            ('LogFormer (adapter)', 'logformer', 'adapter', COLORS['logformer_adapter']),
            ('LogRAG (Mistral)', 'lograg', 'mistral', COLORS['lograg_mistral']),
            ('LightAD (Drain dt)', 'lightad', 'dt', COLORS['lightad_drain']),
            ('LogRAG (GPT-4.1)', 'lograg', 'gpt', COLORS['lograg_gpt']),
            ('LogRAG-TG (GPT-4.1)', 'lograg_tg', 'gpt', COLORS['lograg_tg_gpt']),
        ]),
    ]

    pw, ph = 470, 325
    y0 = 92
    for ds, ptitle, x0, items in panels:
        svg.append(f'<text x="{x0 + pw/2}" y="{y0 - 10}" text-anchor="middle" font-size="14" font-weight="600">{escape(ptitle)}</text>')
        for t in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]:
            yy = y0 + ph - t * ph
            svg.append(f'<line x1="{x0}" y1="{yy:.1f}" x2="{x0 + pw}" y2="{yy:.1f}" class="grid"/>')
            svg.append(f'<text x="{x0 - 8}" y="{yy + 4:.1f}" text-anchor="end" font-size="11" class="muted">{t:.1f}</text>')
        svg.append(f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 + ph}" class="axis"/>')
        svg.append(f'<line x1="{x0}" y1="{y0 + ph}" x2="{x0 + pw}" y2="{y0 + ph}" class="axis"/>')

        n = len(items)
        step = pw / n
        bw = min(40, step * 0.64)
        for i, (label, m, v, col) in enumerate(items):
            r = _lookup(rq1, ds, m, v)
            val = float(r['f1_mean'])
            sd = float(r['f1_std'])
            cx = x0 + (i + 0.5) * step
            bx = cx - bw / 2
            bh = val * ph
            by = y0 + ph - bh
            stroke = ' stroke="#111827" stroke-width="1.6"' if m == 'lograg_tg' else ''
            svg.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="3" fill="{col}"{stroke}/>')
            if sd > 0.0005:
                y_hi = y0 + ph - min(1.0, val + sd) * ph
                y_lo = y0 + ph - max(0.0, val - sd) * ph
                svg.append(f'<line x1="{cx:.1f}" y1="{y_hi:.1f}" x2="{cx:.1f}" y2="{y_lo:.1f}" stroke="#111827" stroke-width="1.5"/>')
                svg.append(f'<line x1="{cx-4:.1f}" y1="{y_hi:.1f}" x2="{cx+4:.1f}" y2="{y_hi:.1f}" stroke="#111827" stroke-width="1.5"/>')
                svg.append(f'<line x1="{cx-4:.1f}" y1="{y_lo:.1f}" x2="{cx+4:.1f}" y2="{y_lo:.1f}" stroke="#111827" stroke-width="1.5"/>')
            svg.append(f'<text x="{cx:.1f}" y="{by - 6:.1f}" text-anchor="middle" font-size="10.5" font-weight="700">{val:.3f}</text>')
            lx, ly = cx + 4, y0 + ph + 13
            svg.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="end" font-size="10" transform="rotate(-28 {lx:.1f} {ly:.1f})">{escape(label)}</text>')

    svg.append('</svg>')
    out_path.write_text("\n".join(svg), encoding='utf-8')


def plot_fig2_ablations(rq1: pd.DataFrame, out_path: Path) -> None:
    """3-panel ablation figure: (A) BGL Parsing Drift, (B) LogFormer Transfer, (C) LogRAG -> LogRAG-TG."""
    w, h = 1080, 425
    svg = _svg_header(w, h, "Figure 2: Key Ablation Studies (Parsing Drift, Transfer Learning, Stage-2 RAG & ND4)")

    svg.append(f'<text x="{w/2}" y="32" text-anchor="middle" font-size="17" font-weight="700">Phân tích Ablation: Tiền xử lý (Drain), Chuyển giao (Adapter) và RAG → LogRAG-TG</text>')
    svg.append(f'<text x="{w/2}" y="52" text-anchor="middle" font-size="11.5" class="muted">Trung bình Test F1 qua 5 seeds cố định [42, 123, 456, 789, 2024]</text>')

    panels = [
        ('(A) BGL: Drain vs. Parsing-free', 58, [
            ('KNN\n(Drain)', _lookup(rq1, 'bgl', 'lightad', 'knn')['f1_mean'], COLORS['lightad_drain']),
            ('SLFN\n(Drain)', _lookup(rq1, 'bgl', 'lightad', 'slfn')['f1_mean'], COLORS['lightad_drain']),
            ('DT\n(Drain)', _lookup(rq1, 'bgl', 'lightad', 'dt')['f1_mean'], COLORS['lightad_drain']),
            ('semantics\nmatch', _lookup(rq1, 'bgl', 'lightad', 'semantics_match')['f1_mean'], COLORS['lightad_main']),
        ], '+0.459 F1 (p=0.007)'),
        ('(B) LogFormer: Scratch vs. Adapter', 405, [
            ('HDFS\nScratch', _lookup(rq1, 'hdfs', 'logformer', 'scratch')['f1_mean'], COLORS['logformer_scratch']),
            ('HDFS\nAdapter', _lookup(rq1, 'hdfs', 'logformer', 'adapter')['f1_mean'], COLORS['logformer_adapter']),
            ('BGL\nScratch', _lookup(rq1, 'bgl', 'logformer', 'scratch')['f1_mean'], COLORS['logformer_scratch']),
            ('BGL\nAdapter', _lookup(rq1, 'bgl', 'logformer', 'adapter')['f1_mean'], COLORS['logformer_adapter']),
        ], 'BGL -0.056 (neg. transfer)'),
        ('(C) BGL Semi-sup: SVDD → RAG → TG', 752, [
            ('Stage-1\nSVDD', _lookup(rq1, 'bgl', 'lograg', 'deepsvdd_only')['f1_mean'], COLORS['lograg_svdd']),
            ('LogRAG\nGPT-4.1', _lookup(rq1, 'bgl', 'lograg', 'gpt')['f1_mean'], COLORS['lograg_gpt']),
            ('LogRAG\nMistral', _lookup(rq1, 'bgl', 'lograg', 'mistral')['f1_mean'], COLORS['lograg_mistral']),
            ('LogRAG-TG\nMistral', _lookup(rq1, 'bgl', 'lograg_tg', 'mistral')['f1_mean'], COLORS['lograg_tg_mistral']),
        ], '+0.095 F1 vs RAG (p=0.004)'),
    ]

    pw, ph, y0 = 285, 250, 90
    for ptitle, x0, bars, badge in panels:
        svg.append(f'<text x="{x0 + pw/2}" y="{y0 - 12}" text-anchor="middle" font-size="13" font-weight="600">{escape(ptitle)}</text>')
        for t in [0.0, 0.25, 0.50, 0.75, 1.00]:
            yy = y0 + ph - t * ph
            svg.append(f'<line x1="{x0}" y1="{yy:.1f}" x2="{x0 + pw}" y2="{yy:.1f}" class="grid"/>')
            svg.append(f'<text x="{x0 - 6}" y="{yy + 4:.1f}" text-anchor="end" font-size="10.5" class="muted">{t:.2f}</text>')
        svg.append(f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 + ph}" class="axis"/>')
        svg.append(f'<line x1="{x0}" y1="{y0 + ph}" x2="{x0 + pw}" y2="{y0 + ph}" class="axis"/>')

        n = len(bars)
        step = pw / n
        bw = min(44, step * 0.62)
        for i, (lbl, val, col) in enumerate(bars):
            cx = x0 + (i + 0.5) * step
            bh = float(val) * ph
            by = y0 + ph - bh
            svg.append(f'<rect x="{cx - bw/2:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="3" fill="{col}"/>')
            svg.append(f'<text x="{cx:.1f}" y="{by - 6:.1f}" text-anchor="middle" font-size="10.5" font-weight="700">{val:.3f}</text>')
            for j, part in enumerate(lbl.split('\n')):
                svg.append(f'<text x="{cx:.1f}" y="{y0 + ph + 16 + j*13:.1f}" text-anchor="middle" font-size="10">{escape(part)}</text>')

        svg.append(f'<rect x="{x0 + pw/2 - 96:.1f}" y="{y0 + ph + 44}" width="192" height="22" rx="11" fill="#f3f4f6" stroke="#d1d5db"/>')
        svg.append(f'<text x="{x0 + pw/2}" y="{y0 + ph + 59}" text-anchor="middle" font-size="10.5" font-weight="600">{escape(badge)}</text>')

    svg.append('</svg>')
    out_path.write_text("\n".join(svg), encoding='utf-8')


def plot_fig3_pareto(rq23: pd.DataFrame, out_path: Path) -> None:
    """2-panel Pareto frontier on BGL including LogRAG-TG Mistral (0.9205, 2.26 GB VRAM, $0)."""
    w, h = 1060, 480
    svg = _svg_header(w, h, "Figure 3: Pareto Trade-off on BGL (Test F1 vs Inference Time & Peak VRAM)")

    svg.append(f'<text x="{w/2}" y="32" text-anchor="middle" font-size="17" font-weight="700">Biên Pareto trên BGL (22,791 cửa sổ test): Test F1 vs. Thời gian &amp; Peak VRAM</text>')
    svg.append(f'<text x="{w/2}" y="52" text-anchor="middle" font-size="11.5" class="muted">Viền đen đậm = bán giám sát (0 nhãn bất thường) · LogRAG-TG Mistral (0.921) dẫn đầu nhánh bán giám sát với $0 API &amp; 2.26 GB VRAM</text>')

    points = [
        ('LightAD semantics_match', 'lightad', 'semantics_match', COLORS['lightad_main'], False, (10, -8), (10, -8)),
        ('LightAD Drain dt', 'lightad', 'dt', COLORS['lightad_drain'], False, (10, 4), (10, 4)),
        ('LogFormer scratch', 'logformer', 'scratch', COLORS['logformer_scratch'], False, (10, -6), (10, -6)),
        ('LogFormer adapter', 'logformer', 'adapter', COLORS['logformer_adapter'], False, (10, 14), (10, 14)),
        ('LogRAG-TG Mistral ($0)', 'lograg_tg', 'mistral', COLORS['lograg_tg_mistral'], True, (-148, -10), (-155, -10)),
        ('LogRAG Mistral ($0)', 'lograg', 'mistral', COLORS['lograg_mistral'], True, (-128, 16), (-135, 16)),
        ('LogRAG-TG GPT-4.1', 'lograg_tg', 'gpt', COLORS['lograg_tg_gpt'], True, (-120, -10), (10, -8)),
        ('LogRAG DeepSVDD', 'lograg', 'deepsvdd_only', COLORS['lograg_svdd'], True, (10, 4), (10, 4)),
    ]

    pw, ph, y0 = 420, 315, 88

    # Panel A
    x0_a = 72
    svg.append(f'<text x="{x0_a + pw/2}" y="{y0 - 12}" text-anchor="middle" font-size="13.5" font-weight="600">(A) Test F1 vs. Thời gian suy luận BGL test (log₁₀)</text>')
    for t in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]:
        yy = y0 + ph - t * ph
        svg.append(f'<line x1="{x0_a}" y1="{yy:.1f}" x2="{x0_a + pw}" y2="{yy:.1f}" class="grid"/>')
        svg.append(f'<text x="{x0_a - 8}" y="{yy + 4:.1f}" text-anchor="end" font-size="10.5" class="muted">{t:.1f}</text>')
    for lg, lbl in [(-1, '0.1s'), (0, '1s'), (1, '10s'), (2, '100s'), (3, '1000s')]:
        xx = x0_a + ((lg - (-1)) / 4.0) * pw
        svg.append(f'<line x1="{xx:.1f}" y1="{y0}" x2="{xx:.1f}" y2="{y0 + ph}" class="grid"/>')
        svg.append(f'<text x="{xx:.1f}" y="{y0 + ph + 16}" text-anchor="middle" font-size="10.5" class="muted">{lbl}</text>')
    svg.append(f'<line x1="{x0_a}" y1="{y0}" x2="{x0_a}" y2="{y0 + ph}" class="axis"/>')
    svg.append(f'<line x1="{x0_a}" y1="{y0 + ph}" x2="{x0_a + pw}" y2="{y0 + ph}" class="axis"/>')
    svg.append(f'<text x="{x0_a + pw/2}" y="{y0 + ph + 38}" text-anchor="middle" font-size="11.5" font-weight="600">Thời gian suy luận toàn tập BGL test (giây, log₁₀)</text>')

    # Panel B
    x0_b = 580
    svg.append(f'<text x="{x0_b + pw/2}" y="{y0 - 12}" text-anchor="middle" font-size="13.5" font-weight="600">(B) Test F1 vs. Peak GPU VRAM (MB)</text>')
    for t in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]:
        yy = y0 + ph - t * ph
        svg.append(f'<line x1="{x0_b}" y1="{yy:.1f}" x2="{x0_b + pw}" y2="{yy:.1f}" class="grid"/>')
        svg.append(f'<text x="{x0_b - 8}" y="{yy + 4:.1f}" text-anchor="end" font-size="10.5" class="muted">{t:.1f}</text>')
    for vm in [0, 500, 1000, 1500, 2000, 2500, 3000]:
        xx = x0_b + (vm / 3000.0) * pw
        svg.append(f'<line x1="{xx:.1f}" y1="{y0}" x2="{xx:.1f}" y2="{y0 + ph}" class="grid"/>')
        svg.append(f'<text x="{xx:.1f}" y="{y0 + ph + 16}" text-anchor="middle" font-size="10.5" class="muted">{vm}</text>')
    svg.append(f'<line x1="{x0_b}" y1="{y0}" x2="{x0_b}" y2="{y0 + ph}" class="axis"/>')
    svg.append(f'<line x1="{x0_b}" y1="{y0 + ph}" x2="{x0_b + pw}" y2="{y0 + ph}" class="axis"/>')
    svg.append(f'<text x="{x0_b + pw/2}" y="{y0 + ph + 38}" text-anchor="middle" font-size="11.5" font-weight="600">Peak GPU VRAM (MB) · 0 MB = CPU-only</text>')

    for label, m, v, col, is_semi, (dxa, dya), (dxb, dyb) in points:
        r = _lookup(rq23, 'bgl', m, v)
        f1 = float(r['f1_mean'])
        inf_s = max(0.1, float(r['infer_sec_mean']))
        vram = float(r['peak_vram_mb_mean'])
        yy = y0 + ph - f1 * ph
        stroke = '#111827' if is_semi else '#ffffff'
        sw = 2.5 if is_semi else 1.4
        rad = 8 if m == 'lograg_tg' else 6.8

        xa = x0_a + ((math.log10(inf_s) - (-1)) / 4.0) * pw
        svg.append(f'<circle cx="{xa:.1f}" cy="{yy:.1f}" r="{rad}" fill="{col}" stroke="{stroke}" stroke-width="{sw}"/>')
        svg.append(f'<text x="{xa + dxa:.1f}" y="{yy + dya:.1f}" font-size="10.5" font-weight="600">{escape(label)} ({f1:.3f})</text>')

        xb = x0_b + (vram / 3000.0) * pw
        svg.append(f'<circle cx="{xb:.1f}" cy="{yy:.1f}" r="{rad}" fill="{col}" stroke="{stroke}" stroke-width="{sw}"/>')
        svg.append(f'<text x="{xb + dxb:.1f}" y="{yy + dyb:.1f}" font-size="10.5" font-weight="600">{escape(label)}</text>')

    svg.append('</svg>')
    out_path.write_text("\n".join(svg), encoding='utf-8')


def plot_fig4_nd4(nd4: pd.DataFrame, out_path: Path) -> None:
    """2-panel ND4 chart: (A) Baseline vs LogRAG-TG across 4 main pairs; (B) BGL GPT-4.1-mini Ablation (Val & Test)."""
    w, h = 1060, 450
    svg = _svg_header(w, h, "Figure 4: ND4 LogRAG-TG Improvements and Hybrid Soft PPMI Ablation")

    svg.append(f'<text x="{w/2}" y="32" text-anchor="middle" font-size="17" font-weight="700">Đánh giá ND4 (LogRAG-TG): So sánh với Baseline &amp; Ablation Hard vs. Hybrid Soft PPMI</text>')
    svg.append(f'<text x="{w/2}" y="52" text-anchor="middle" font-size="11.5" class="muted">Giảm 84.7–85.3% không gian KB trên BGL · Giảm retrieval rỗng 20.1% → 6.8% · 0 rò rỉ D7</text>')

    def _get(ds: str, var: str) -> pd.Series:
        return nd4[(nd4['dataset'] == ds) & (nd4['variant'] == var)].iloc[0]

    pw, ph, y0 = 425, 285, 92

    # Panel A: Grouped pairs Baseline vs LogRAG-TG (Test F1)
    x0_a = 68
    svg.append(f'<text x="{x0_a + pw/2}" y="{y0 - 12}" text-anchor="middle" font-size="13.5" font-weight="600">(A) Baseline LogRAG vs. LogRAG-TG (Test F1, 5 seeds)</text>')
    for t in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]:
        yy = y0 + ph - t * ph
        svg.append(f'<line x1="{x0_a}" y1="{yy:.1f}" x2="{x0_a + pw}" y2="{yy:.1f}" class="grid"/>')
        svg.append(f'<text x="{x0_a - 8}" y="{yy + 4:.1f}" text-anchor="end" font-size="10.5" class="muted">{t:.1f}</text>')
    svg.append(f'<line x1="{x0_a}" y1="{y0}" x2="{x0_a}" y2="{y0 + ph}" class="axis"/>')
    svg.append(f'<line x1="{x0_a}" y1="{y0 + ph}" x2="{x0_a + pw}" y2="{y0 + ph}" class="axis"/>')

    groups_a = [
        ('BGL\nMistral 4-bit', _get('bgl', 'mistral')),
        ('HDFS\nMistral 4-bit', _get('hdfs', 'mistral')),
        ('HDFS\nGPT-4.1-mini', _get('hdfs', 'gpt')),
        ('BGL\nGPT-4.1-mini', _get('bgl', 'gpt')),
    ]
    step = pw / len(groups_a)
    bw = 34
    for i, (lbl, r) in enumerate(groups_a):
        cx = x0_a + (i + 0.5) * step
        v_base, v_tg = float(r['base_test_f1']), float(r['tg_test_f1'])
        # Baseline bar
        bh1 = v_base * ph
        svg.append(f'<rect x="{cx - bw - 3:.1f}" y="{y0 + ph - bh1:.1f}" width="{bw}" height="{bh1:.1f}" rx="3" fill="#94a3b8"/>')
        svg.append(f'<text x="{cx - bw/2 - 3:.1f}" y="{y0 + ph - bh1 - 5:.1f}" text-anchor="middle" font-size="10" font-weight="600">{v_base:.3f}</text>')
        # TG bar
        bh2 = v_tg * ph
        col_tg = COLORS['lograg_tg_mistral'] if 'Mistral' in lbl else COLORS['lograg_tg_gpt']
        svg.append(f'<rect x="{cx + 3:.1f}" y="{y0 + ph - bh2:.1f}" width="{bw}" height="{bh2:.1f}" rx="3" fill="{col_tg}" stroke="#111827" stroke-width="1.2"/>')
        svg.append(f'<text x="{cx + bw/2 + 3:.1f}" y="{y0 + ph - bh2 - 5:.1f}" text-anchor="middle" font-size="10.5" font-weight="700">{v_tg:.3f}</text>')
        for j, part in enumerate(lbl.split('\n')):
            svg.append(f'<text x="{cx:.1f}" y="{y0 + ph + 17 + j*13:.1f}" text-anchor="middle" font-size="10.5">{escape(part)}</text>')

    # Legend A
    svg.append(f'<rect x="{x0_a + 12}" y="{y0 + 8}" width="12" height="12" rx="2" fill="#94a3b8"/>')
    svg.append(f'<text x="{x0_a + 28}" y="{y0 + 18}" font-size="10.5">Baseline LogRAG</text>')
    svg.append(f'<rect x="{x0_a + 132}" y="{y0 + 8}" width="12" height="12" rx="2" fill="{COLORS["lograg_tg_mistral"]}"/>')
    svg.append(f'<text x="{x0_a + 148}" y="{y0 + 18}" font-size="10.5">LogRAG-TG (Mistral)</text>')
    svg.append(f'<rect x="{x0_a + 275}" y="{y0 + 8}" width="12" height="12" rx="2" fill="{COLORS["lograg_tg_gpt"]}"/>')
    svg.append(f'<text x="{x0_a + 291}" y="{y0 + 18}" font-size="10.5">LogRAG-TG (GPT-4.1)</text>')

    # Panel B: BGL Ablation (Val F1 vs Test F1 on gpt-4.1-mini)
    x0_b = 580
    svg.append(f'<text x="{x0_b + pw/2}" y="{y0 - 12}" text-anchor="middle" font-size="13.5" font-weight="600">(B) Ablation ND4 trên BGL (GPT-4.1-mini: Val F1 &amp; Test F1)</text>')
    for t in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]:
        yy = y0 + ph - t * ph
        svg.append(f'<line x1="{x0_b}" y1="{yy:.1f}" x2="{x0_b + pw}" y2="{yy:.1f}" class="grid"/>')
        svg.append(f'<text x="{x0_b - 8}" y="{yy + 4:.1f}" text-anchor="end" font-size="10.5" class="muted">{t:.1f}</text>')
    svg.append(f'<line x1="{x0_b}" y1="{y0}" x2="{x0_b}" y2="{y0 + ph}" class="axis"/>')
    svg.append(f'<line x1="{x0_b}" y1="{y0 + ph}" x2="{x0_b + pw}" y2="{y0 + ph}" class="axis"/>')

    g_hyb = _get('bgl', 'gpt')
    groups_b = [
        ('Baseline\nFlat Cosine', float(g_hyb['base_val_f1']), float(g_hyb['base_test_f1'])),
        ('Hard PPMI\n(v1)', float(_get('bgl', 'gpt_hard_ppmi')['tg_val_f1']), float(_get('bgl', 'gpt_hard_ppmi')['tg_test_f1'])),
        ('Hybrid\nPPMI λ=0', float(_get('bgl', 'gpt_ppmi_lam0_hybrid')['tg_val_f1']), float(_get('bgl', 'gpt_ppmi_lam0_hybrid')['tg_test_f1'])),
        ('Hybrid\nCondProb', float(_get('bgl', 'gpt_condprob_hybrid')['tg_val_f1']), float(_get('bgl', 'gpt_condprob_hybrid')['tg_test_f1'])),
        ('Hybrid Soft\nPPMI (v2)', float(g_hyb['tg_val_f1']), float(g_hyb['tg_test_f1'])),
    ]
    step_b = pw / len(groups_b)
    bw_b = 26
    for i, (lbl, vv, vt) in enumerate(groups_b):
        cx = x0_b + (i + 0.5) * step_b
        bhv, bht = vv * ph, vt * ph
        svg.append(f'<rect x="{cx - bw_b - 2:.1f}" y="{y0 + ph - bhv:.1f}" width="{bw_b}" height="{bhv:.1f}" rx="3" fill="#3b82f6"/>')
        svg.append(f'<text x="{cx - bw_b/2 - 2:.1f}" y="{y0 + ph - bhv - 5:.1f}" text-anchor="middle" font-size="9.5" font-weight="600">{vv:.3f}</text>')
        svg.append(f'<rect x="{cx + 2:.1f}" y="{y0 + ph - bht:.1f}" width="{bw_b}" height="{bht:.1f}" rx="3" fill="#8e44ad"/>')
        svg.append(f'<text x="{cx + bw_b/2 + 2:.1f}" y="{y0 + ph - bht - 5:.1f}" text-anchor="middle" font-size="9.5" font-weight="600">{vt:.3f}</text>')
        for j, part in enumerate(lbl.split('\n')):
            svg.append(f'<text x="{cx:.1f}" y="{y0 + ph + 17 + j*13:.1f}" text-anchor="middle" font-size="9.5">{escape(part)}</text>')

    svg.append(f'<rect x="{x0_b + 12}" y="{y0 + 8}" width="12" height="12" rx="2" fill="#3b82f6"/>')
    svg.append(f'<text x="{x0_b + 28}" y="{y0 + 18}" font-size="10.5">BGL Val F1 (70–85%)</text>')
    svg.append(f'<rect x="{x0_b + 165}" y="{y0 + 8}" width="12" height="12" rx="2" fill="#8e44ad"/>')
    svg.append(f'<text x="{x0_b + 181}" y="{y0 + 18}" font-size="10.5">BGL Test F1 (85–100%)</text>')

    svg.append('</svg>')
    out_path.write_text("\n".join(svg), encoding='utf-8')


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    rq1 = pd.read_csv(TABLES_DIR / 'table_rq1_accuracy.csv')
    rq23 = pd.read_csv(TABLES_DIR / 'table_rq2_rq3_efficiency_cost.csv')
    nd4 = pd.read_csv(TABLES_DIR / 'table_nd4_lograg_tg.csv')

    plot_fig1_f1_comparison(rq1, FIG_DIR / 'fig1_f1_comparison_hdfs_bgl.svg')
    plot_fig2_ablations(rq1, FIG_DIR / 'fig2_ablation_drift_transfer_rag.svg')
    plot_fig3_pareto(rq23, FIG_DIR / 'fig3_pareto_f1_vs_latency_vram.svg')
    plot_fig4_nd4(nd4, FIG_DIR / 'fig4_nd4_lograg_tg_comparison.svg')
    print(f"✅ Generated 4 vector SVG figures in {FIG_DIR}/")


if __name__ == '__main__':
    main()
