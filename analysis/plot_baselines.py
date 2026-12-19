"""
Generate publication-grade vector SVG figures for Chapter 4 & Reproduction Report
directly from `thesis/tables/table_rq1_accuracy.csv` and `table_rq2_rq3_efficiency_cost.csv`.

Zero external plotting dependencies required (pure Python SVG generation; crisp at any DPI
for LaTeX, Word, browsers, and slides).

Outputs (in `thesis/figures/`):
  - fig1_f1_comparison_hdfs_bgl.svg
  - fig2_ablation_drift_transfer_rag.svg
  - fig3_pareto_f1_vs_latency_vram.svg

Usage:
    ./venv/bin/python analysis/plot_baselines.py
"""

from __future__ import annotations

import math
from html import escape
from pathlib import Path
from typing import Dict, List, Tuple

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
    'lograg_gpt': '#c0392b',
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
    """Side-by-side horizontal/vertical bar comparison on HDFS and BGL with std error bars."""
    w, h = 1040, 500
    svg = _svg_header(w, h, "Figure 1: Test F1 Comparison Across Baselines (HDFS vs BGL, 5 seeds)")

    svg.append(f'<text x="{w/2}" y="34" text-anchor="middle" font-size="18" font-weight="700">So sánh Test F1 chính thức (5 seeds) của 3 Baseline trên HDFS_v1 và BGL</text>')
    svg.append(f'<text x="{w/2}" y="55" text-anchor="middle" font-size="12" class="muted">Unified splits (HDFS 80/10/10 phân tầng; BGL 70/15/15 theo thời gian, cửa sổ 20s/10s) · Thanh sai số = ±1 SD</text>')

    panels = [
        ('hdfs', 'HDFS_v1 (57,507 test blocks)', 65, [
            ('LightAD (dt)', 'lightad', 'dt', COLORS['lightad_main']),
            ('LogFormer (scratch)', 'logformer', 'scratch', COLORS['logformer_scratch']),
            ('LogFormer (adapter)', 'logformer', 'adapter', COLORS['logformer_adapter']),
            ('LogRAG (GPT-4o-mini)', 'lograg', 'gpt', COLORS['lograg_gpt']),
            ('LogRAG (Mistral 4-bit)', 'lograg', 'mistral', COLORS['lograg_mistral']),
            ('LogRAG (DeepSVDD only)', 'lograg', 'deepsvdd_only', COLORS['lograg_svdd']),
        ]),
        ('bgl', 'BGL (22,791 test windows · 83.5% drift)', 555, [
            ('LightAD (semantics_match)', 'lightad', 'semantics_match', COLORS['lightad_main']),
            ('LogFormer (scratch)', 'logformer', 'scratch', COLORS['logformer_scratch']),
            ('LogFormer (adapter)', 'logformer', 'adapter', COLORS['logformer_adapter']),
            ('LogRAG (Mistral 4-bit)', 'lograg', 'mistral', COLORS['lograg_mistral']),
            ('LightAD (Drain dt)', 'lightad', 'dt', COLORS['lightad_drain']),
            ('LogRAG (GPT-4o-mini)', 'lograg', 'gpt', COLORS['lograg_gpt']),
            ('LogRAG (DeepSVDD only)', 'lograg', 'deepsvdd_only', COLORS['lograg_svdd']),
        ]),
    ]

    pw, ph = 430, 315
    y0 = 92
    for ds, ptitle, x0, items in panels:
        svg.append(f'<text x="{x0 + pw/2}" y="{y0 - 10}" text-anchor="middle" font-size="14" font-weight="600">{escape(ptitle)}</text>')
        # Grid & y ticks (0.0 to 1.0)
        for t in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]:
            yy = y0 + ph - t * ph
            svg.append(f'<line x1="{x0}" y1="{yy:.1f}" x2="{x0 + pw}" y2="{yy:.1f}" class="grid"/>')
            svg.append(f'<text x="{x0 - 8}" y="{yy + 4:.1f}" text-anchor="end" font-size="11" class="muted">{t:.1f}</text>')
        svg.append(f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 + ph}" class="axis"/>')
        svg.append(f'<line x1="{x0}" y1="{y0 + ph}" x2="{x0 + pw}" y2="{y0 + ph}" class="axis"/>')

        n = len(items)
        step = pw / n
        bw = min(44, step * 0.62)
        for i, (label, m, v, col) in enumerate(items):
            r = _lookup(rq1, ds, m, v)
            val = float(r['f1_mean'])
            sd = float(r['f1_std'])
            cx = x0 + (i + 0.5) * step
            bx = cx - bw / 2
            bh = val * ph
            by = y0 + ph - bh
            svg.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="3" fill="{col}"/>')
            if sd > 0.0005:
                y_hi = y0 + ph - min(1.0, val + sd) * ph
                y_lo = y0 + ph - max(0.0, val - sd) * ph
                svg.append(f'<line x1="{cx:.1f}" y1="{y_hi:.1f}" x2="{cx:.1f}" y2="{y_lo:.1f}" stroke="#111827" stroke-width="1.5"/>')
                svg.append(f'<line x1="{cx-5:.1f}" y1="{y_hi:.1f}" x2="{cx+5:.1f}" y2="{y_hi:.1f}" stroke="#111827" stroke-width="1.5"/>')
                svg.append(f'<line x1="{cx-5:.1f}" y1="{y_lo:.1f}" x2="{cx+5:.1f}" y2="{y_lo:.1f}" stroke="#111827" stroke-width="1.5"/>')
            svg.append(f'<text x="{cx:.1f}" y="{by - 6:.1f}" text-anchor="middle" font-size="10.5" font-weight="600">{val:.3f}</text>')
            # Rotated x-axis label
            lx, ly = cx + 3, y0 + ph + 12
            svg.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="end" font-size="10.5" transform="rotate(-28 {lx:.1f} {ly:.1f})">{escape(label)}</text>')

    svg.append('</svg>')
    out_path.write_text("\n".join(svg), encoding='utf-8')


def plot_fig2_ablations(rq1: pd.DataFrame, out_path: Path) -> None:
    """3-panel ablation figure: (A) BGL Parsing Drift, (B) LogFormer Transfer, (C) LogRAG Stage-2."""
    w, h = 1080, 420
    svg = _svg_header(w, h, "Figure 2: Key Ablation Studies (Parsing Drift, Transfer Learning, Stage-2 RAG)")

    svg.append(f'<text x="{w/2}" y="32" text-anchor="middle" font-size="17" font-weight="700">Phân tích Ablation: Tiền xử lý (Drain), Chuyển giao (Adapter) và Hậu kiểm RAG</text>')
    svg.append(f'<text x="{w/2}" y="52" text-anchor="middle" font-size="11.5" class="muted">Trung bình Test F1 qua 5 seeds cố định [42, 123, 456, 789, 2024]</text>')

    panels = [
        ('(A) BGL: Drain vs. Parsing-free', 58, [
            ('KNN\n(Drain)', _lookup(rq1, 'bgl', 'lightad', 'knn')['f1_mean'], COLORS['lightad_drain']),
            ('SLFN\n(Drain)', _lookup(rq1, 'bgl', 'lightad', 'slfn')['f1_mean'], COLORS['lightad_drain']),
            ('DT\n(Drain)', _lookup(rq1, 'bgl', 'lightad', 'dt')['f1_mean'], COLORS['lightad_drain']),
            ('semantics\nmatch', _lookup(rq1, 'bgl', 'lightad', 'semantics_match')['f1_mean'], COLORS['lightad_main']),
        ], '+0.459 F1'),
        ('(B) LogFormer: Scratch vs. Adapter', 405, [
            ('HDFS\nScratch', _lookup(rq1, 'hdfs', 'logformer', 'scratch')['f1_mean'], COLORS['logformer_scratch']),
            ('HDFS\nAdapter', _lookup(rq1, 'hdfs', 'logformer', 'adapter')['f1_mean'], COLORS['logformer_adapter']),
            ('BGL\nScratch', _lookup(rq1, 'bgl', 'logformer', 'scratch')['f1_mean'], COLORS['logformer_scratch']),
            ('BGL\nAdapter', _lookup(rq1, 'bgl', 'logformer', 'adapter')['f1_mean'], COLORS['logformer_adapter']),
        ], 'BGL -0.056 (neg. transfer)'),
        ('(C) LogRAG BGL: Stage-1 vs. Stage-2', 752, [
            ('Stage-1\nDeepSVDD', _lookup(rq1, 'bgl', 'lograg', 'deepsvdd_only')['f1_mean'], COLORS['lograg_svdd']),
            ('Stage-2\nGPT-4o-mini', _lookup(rq1, 'bgl', 'lograg', 'gpt')['f1_mean'], COLORS['lograg_gpt']),
            ('Stage-2\nMistral 4-bit', _lookup(rq1, 'bgl', 'lograg', 'mistral')['f1_mean'], COLORS['lograg_mistral']),
        ], '+0.640 F1 (Mistral)'),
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
        bw = min(46, step * 0.62)
        for i, (lbl, val, col) in enumerate(bars):
            cx = x0 + (i + 0.5) * step
            bh = float(val) * ph
            by = y0 + ph - bh
            svg.append(f'<rect x="{cx - bw/2:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="3" fill="{col}"/>')
            svg.append(f'<text x="{cx:.1f}" y="{by - 6:.1f}" text-anchor="middle" font-size="10.5" font-weight="700">{val:.3f}</text>')
            for j, part in enumerate(lbl.split('\n')):
                svg.append(f'<text x="{cx:.1f}" y="{y0 + ph + 16 + j*13:.1f}" text-anchor="middle" font-size="10.5">{escape(part)}</text>')

        # Callout badge
        svg.append(f'<rect x="{x0 + pw/2 - 86:.1f}" y="{y0 + ph + 44}" width="172" height="22" rx="11" fill="#f3f4f6" stroke="#d1d5db"/>')
        svg.append(f'<text x="{x0 + pw/2}" y="{y0 + ph + 59}" text-anchor="middle" font-size="10.5" font-weight="600">{escape(badge)}</text>')

    svg.append('</svg>')
    out_path.write_text("\n".join(svg), encoding='utf-8')


def plot_fig3_pareto(rq23: pd.DataFrame, out_path: Path) -> None:
    """2-panel Pareto frontier on BGL: (A) F1 vs Total Test Inference Time (log10), (B) F1 vs Peak VRAM."""
    w, h = 1040, 470
    svg = _svg_header(w, h, "Figure 3: Pareto Trade-off on BGL (Test F1 vs Inference Time & Peak VRAM)")

    svg.append(f'<text x="{w/2}" y="32" text-anchor="middle" font-size="17" font-weight="700">Biên Pareto trên BGL (22,791 cửa sổ test): Độ chính xác (F1) vs. Hiệu năng &amp; Tài nguyên</text>')
    svg.append(f'<text x="{w/2}" y="52" text-anchor="middle" font-size="11.5" class="muted">Các điểm nằm góc trên-trái (F1 cao, thời gian/VRAM thấp) là tối ưu Pareto · Vòng tròn đậm = bán giám sát (0 nhãn bất thường)</text>')

    points = [
        ('LightAD semantics_match', 'lightad', 'semantics_match', COLORS['lightad_main'], False, (10, -8)),
        ('LightAD Drain dt', 'lightad', 'dt', COLORS['lightad_drain'], False, (10, 4)),
        ('LogFormer scratch', 'logformer', 'scratch', COLORS['logformer_scratch'], False, (10, -6)),
        ('LogFormer adapter', 'logformer', 'adapter', COLORS['logformer_adapter'], False, (10, 14)),
        ('LogRAG Mistral 4-bit ($0)', 'lograg', 'mistral', COLORS['lograg_mistral'], True, (-135, -10)),
        ('LogRAG GPT ($0.055)', 'lograg', 'gpt', COLORS['lograg_gpt'], True, (-125, -10)),
        ('LogRAG DeepSVDD', 'lograg', 'deepsvdd_only', COLORS['lograg_svdd'], True, (10, 4)),
    ]

    pw, ph, y0 = 415, 310, 88

    # Panel A: log10(infer_sec_mean) from -1 (0.1s) to 3 (1000s)
    x0_a = 72
    svg.append(f'<text x="{x0_a + pw/2}" y="{y0 - 12}" text-anchor="middle" font-size="13.5" font-weight="600">(A) Test F1 vs. Thời gian suy luận toàn tập BGL (log scale)</text>')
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
    svg.append(f'<text x="{x0_a + pw/2}" y="{y0 + ph + 38}" text-anchor="middle" font-size="11.5" font-weight="600">Thời gian suy luận BGL test (giây, log₁₀)</text>')

    # Panel B: Peak VRAM MB from 0 to 3000 MB
    x0_b = 570
    svg.append(f'<text x="{x0_b + pw/2}" y="{y0 - 12}" text-anchor="middle" font-size="13.5" font-weight="600">(B) Test F1 vs. Đỉnh bộ nhớ GPU Peak VRAM (MB)</text>')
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

    # Plot points in both panels
    for label, m, v, col, is_semi, (dx, dy) in points:
        r = _lookup(rq23, 'bgl', m, v)
        f1 = float(r['f1_mean'])
        inf_s = max(0.1, float(r['infer_sec_mean']))
        vram = float(r['peak_vram_mb_mean'])
        yy = y0 + ph - f1 * ph
        stroke = '#111827' if is_semi else '#ffffff'
        sw = 2.4 if is_semi else 1.4

        # Panel A
        xa = x0_a + ((math.log10(inf_s) - (-1)) / 4.0) * pw
        svg.append(f'<circle cx="{xa:.1f}" cy="{yy:.1f}" r="7" fill="{col}" stroke="{stroke}" stroke-width="{sw}"/>')
        svg.append(f'<text x="{xa + dx:.1f}" y="{yy + dy:.1f}" font-size="10.5" font-weight="600">{escape(label)} ({f1:.3f})</text>')

        # Panel B
        xb = x0_b + (vram / 3000.0) * pw
        dx_b = -130 if vram > 2000 else 10
        dy_b = 14 if (m == 'logformer' and v == 'adapter') else (-8 if (m == 'lightad' and v == 'semantics_match') else 4)
        svg.append(f'<circle cx="{xb:.1f}" cy="{yy:.1f}" r="7" fill="{col}" stroke="{stroke}" stroke-width="{sw}"/>')
        svg.append(f'<text x="{xb + dx_b:.1f}" y="{yy + dy_b:.1f}" font-size="10.5" font-weight="600">{escape(label)}</text>')

    svg.append('</svg>')
    out_path.write_text("\n".join(svg), encoding='utf-8')


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    rq1 = pd.read_csv(TABLES_DIR / 'table_rq1_accuracy.csv')
    rq23 = pd.read_csv(TABLES_DIR / 'table_rq2_rq3_efficiency_cost.csv')

    plot_fig1_f1_comparison(rq1, FIG_DIR / 'fig1_f1_comparison_hdfs_bgl.svg')
    plot_fig2_ablations(rq1, FIG_DIR / 'fig2_ablation_drift_transfer_rag.svg')
    plot_fig3_pareto(rq23, FIG_DIR / 'fig3_pareto_f1_vs_latency_vram.svg')
    print(f"✅ Generated 3 vector SVG figures in {FIG_DIR}/")


if __name__ == '__main__':
    main()
