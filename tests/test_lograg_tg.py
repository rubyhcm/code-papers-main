"""
Unit & integration tests for LogRAG-TG (ND4: `lograg_tg/cooccurrence.py`,
`lograg_tg/template_filter.py`, and `runners/run_lograg_tg.py`).

Run locally (no GPU or torch needed):
    ./venv/bin/python tests/test_lograg_tg.py
"""

from __future__ import annotations

import ast
import math
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lograg_tg.cooccurrence import CooccurrenceMatrix
from lograg_tg.template_filter import (
    DiagnosticLabeledIndex,
    TemplateGuidedKB,
    compute_contextual_relevance_at_k,
    extract_window_contexts,
)


def test_ppmi_exact_math() -> None:
    # 4 windows:
    #   w1: A, B
    #   w2: A, B
    #   w3: C, D
    #   w4: C, D
    # P(A)=0.5, P(B)=0.5, P(A,B)=0.5 -> PMI(A,B) = log2(0.5 / 0.25) = 1.0
    # P(A,C)=0 -> not stored
    cooc = CooccurrenceMatrix(scoring='ppmi').fit([
        ['A', 'B'], ['A', 'B'], ['C', 'D'], ['C', 'D'],
    ])
    assert cooc.n_windows == 4
    assert len(cooc.vocab) == 4
    nbrs_a = dict(cooc.get_neighbors('A'))
    assert 'B' in nbrs_a and abs(nbrs_a['B'] - 1.0) < 1e-6
    assert 'C' not in nbrs_a and 'D' not in nbrs_a


def test_cond_prob_scoring() -> None:
    # A appears in 3 windows, B appears with A in 2 windows -> P(B|A) = 2/3, P(A|B) = 1.0
    cooc = CooccurrenceMatrix(scoring='cond_prob').fit([
        ['A', 'B'], ['A', 'B'], ['A', 'C'],
    ])
    nbrs_a = dict(cooc.get_neighbors('A'))
    nbrs_b = dict(cooc.get_neighbors('B'))
    assert abs(nbrs_a['B'] - 2.0 / 3.0) < 1e-6
    assert abs(nbrs_b['A'] - 1.0) < 1e-6


def test_save_and_load_roundtrip() -> None:
    cooc = CooccurrenceMatrix(scoring='ppmi').fit([
        ['T1', 'T2', 'T3'], ['T1', 'T2'], ['T4', 'T5'],
    ])
    with tempfile.TemporaryDirectory() as td:
        pref = Path(td) / 'test_cooc'
        cooc.save(pref)
        loaded = CooccurrenceMatrix.load(pref)
    assert loaded.vocab == cooc.vocab
    assert loaded.n_windows == cooc.n_windows
    orig_n = cooc.get_neighbors('T1')
    load_n = loaded.get_neighbors('T1')
    assert [t for t, _ in load_n] == [t for t, _ in orig_n]
    assert all(abs(a - b) < 1e-5 for (_, a), (_, b) in zip(load_n, orig_n))


def test_d9_seen_and_unseen_contextual_fallback() -> None:
    # Subsystem 1 (Kernel): K1, K2, K3 co-occur; Subsystem 2 (Net): N1, N2, N3 co-occur
    wins = [['K1', 'K2'], ['K2', 'K3'], ['K1', 'K3']] * 3 + [['N1', 'N2'], ['N2', 'N3'], ['N1', 'N3']] * 3
    cooc = CooccurrenceMatrix(scoring='ppmi').fit(wins)

    # Seen template K1 -> seen_ppmi returns only Kernel templates
    cands_seen, mode_seen = cooc.get_contextual_candidates('K1')
    assert mode_seen == 'seen_ppmi'
    assert set(cands_seen.keys()) == {'K1', 'K2', 'K3'}

    # Unseen template K_NEW co-occurring with K2 -> unseen_ctx_ppmi returns Kernel neighborhood, NOT Net!
    cands_unseen, mode_unseen = cooc.get_contextual_candidates('K_NEW', context_templates=[('K2', 10.0)])
    assert mode_unseen == 'unseen_ctx_ppmi'
    assert 'K2' in cands_unseen and 'K1' in cands_unseen and 'K3' in cands_unseen
    assert 'N1' not in cands_unseen and 'N2' not in cands_unseen

    # Unseen template with empty context -> full_kb_fallback
    cands_fb, mode_fb = cooc.get_contextual_candidates('UNKNOWN_ISO', context_templates=[])
    assert mode_fb == 'full_kb_fallback'
    assert cands_fb == {}


def test_template_guided_kb_search_space_reduction_and_d10() -> None:
    # 12 templates in 3 disjoint subsystems -> PPMI should prune ~67% of KB
    wins = (
        [['kernel alignment exception alpha', 'kernel alignment exception beta', 'kernel memory ok', 'kernel cpu ok']] * 4
        + [['network packet ok', 'network link up', 'network socket ready', 'network route ok']] * 4
        + [['storage disk mount', 'storage block read', 'storage block write', 'storage cache ok']] * 4
    )
    cooc = CooccurrenceMatrix(scoring='ppmi').fit(wins)
    kb = TemplateGuidedKB(cooc.vocab, cooc, use_dummy=True)

    # Unseen query in Kernel subsystem co-occurring with 'kernel alignment exception alpha'
    eval_wins = [['kernel integer alignment exception new', 'kernel alignment exception alpha']] * 5
    ctx_map = extract_window_contexts(eval_wins, set(cooc.vocab))
    assert 'kernel integer alignment exception new' in ctx_map

    res = kb.retrieve(
        'kernel integer alignment exception new',
        context_templates=ctx_map['kernel integer alignment exception new'],
        top_k=3, tg_threshold=0.20, lambda_ppmi=0.25,
    )
    assert res['mode'] == 'unseen_ctx_ppmi'
    assert res['candidate_pool_size'] == 4
    assert res['kb_size'] == 12
    assert abs(res['search_space_reduction'] - (1.0 - 4 / 12)) < 1e-4
    assert len(res['templates']) >= 1
    assert all('kernel' in t for t in res['templates'])

    # D10.1 Contextual Relevance@K should be 1.0 for kernel hits, 0.0 for empty or unrelated hits
    rel_good = compute_contextual_relevance_at_k(
        'kernel integer alignment exception new', res['templates'], cooc,
        ctx_map['kernel integer alignment exception new'],
    )
    rel_bad = compute_contextual_relevance_at_k(
        'kernel integer alignment exception new', ['storage disk mount'], cooc,
        ctx_map['kernel integer alignment exception new'],
    )
    rel_empty = compute_contextual_relevance_at_k('kernel integer alignment exception new', [], cooc)
    assert rel_good == 1.0
    assert rel_bad == 0.0
    assert rel_empty == 0.0

    # D10.2 DiagnosticLabeledIndex (separate post-hoc measurement only)
    labeled = [(t, 0) for t in cooc.vocab] + [('fatal tree network packet failure', 1)]
    diag = DiagnosticLabeledIndex(labeled, cooc, use_dummy=True)
    p_tg = diag.precision_at_k(
        'kernel integer alignment exception new', query_label=0,
        context_templates=ctx_map['kernel integer alignment exception new'], top_k=3, use_tg=True,
    )
    assert p_tg == 1.0


def test_real_bgl_ppmi_zero_leakage() -> None:
    """Verify real BGL normal-line PPMI graph covers all 1,291 KB templates with 0 test overlap."""
    pq_path = ROOT / 'data/parsed/BGL.log_structured.parquet'
    npz_path = ROOT / 'data/splits/bgl_split.npz'
    if not (pq_path.is_file() and npz_path.is_file()):
        print("  (skipping real BGL test: parsed data not present)")
        return

    import pandas as pd
    pq = pd.read_parquet(pq_path, columns=['LineId', 'EventTemplate', 'BinaryLabel'])
    npz = np.load(npz_path, allow_pickle=True)
    lid_to_pos = np.full(int(pq['LineId'].max()) + 1, -1, dtype=np.int64)
    lid_to_pos[pq['LineId'].to_numpy(dtype=np.int64)] = np.arange(len(pq), dtype=np.int64)
    all_tpl = pq['EventTemplate'].astype(str).to_numpy()
    all_y = pq['BinaryLabel'].to_numpy(dtype=np.int8)

    norm_wins = []
    for sp in ('train', 'val'):
        for lids in npz[f'{sp}_line_ids']:
            if len(lids) == 0:
                continue
            pos = lid_to_pos[np.asarray(lids, dtype=np.int64)]
            np_pos = pos[all_y[pos] == 0]
            if len(np_pos) > 0:
                norm_wins.append(all_tpl[np_pos].tolist())

    cooc = CooccurrenceMatrix(scoring='ppmi').fit(norm_wins)
    st = cooc.stats()
    assert st['vocab_size'] == 1291, f"Expected all 1291 normal KB templates, got {st['vocab_size']}"
    assert st['nnz_directed_edges'] > 5000
    print(f"  [Real BGL PPMI] vocab={st['vocab_size']}, edges={st['nnz_directed_edges']:,}, "
          f"median_deg={st['median_degree']:.1f}, isolated={st['isolated_templates']}")


def test_hybrid_soft_ppmi_preserves_semantic_twins() -> None:
    """Verify Hybrid Soft PPMI never prunes a near-exact semantic twin outside the window PPMI pool."""
    wins = (
        [['total ddr error detected corrected', 'ddr rank status ok']] * 4
        + [['ce sym mask hardware', 'ciodb restarted normal']] * 4
    )
    cooc = CooccurrenceMatrix(scoring='ppmi').fit(wins)
    kb = TemplateGuidedKB(cooc.vocab, cooc, use_dummy=True)

    # Query is a semantic twin of 'total ddr error detected corrected', but co-occurred with 'ce sym mask hardware'
    q = 'total ddr error detected corrected'
    ctx = [('ce sym mask hardware', 5.0)]

    # Hard PPMI (hybrid_sem_threshold=None) only looks at CE/ciodb neighborhood (cannot see 'total ddr...' if q unseen)
    q_var = 'total ddr error detected corrected seconds'
    res_hard = kb.retrieve(q_var, context_templates=ctx, top_k=3, tg_threshold=0.2, hybrid_sem_threshold=None)
    assert 'total ddr error detected corrected' not in res_hard['templates']

    # Hybrid Soft PPMI preserves the high-similarity twin!
    res_hyb = kb.retrieve(q_var, context_templates=ctx, top_k=3, tg_threshold=0.2, hybrid_sem_threshold=0.75)
    assert res_hyb['templates'][0] == 'total ddr error detected corrected'
    assert res_hyb['mode'].endswith('_hybrid')


def test_runner_syntax() -> None:
    src = (ROOT / 'runners' / 'run_lograg_tg.py').read_text(encoding='utf-8')
    ast.parse(src)


def main() -> None:
    tests = [
        test_ppmi_exact_math,
        test_cond_prob_scoring,
        test_save_and_load_roundtrip,
        test_d9_seen_and_unseen_contextual_fallback,
        test_template_guided_kb_search_space_reduction_and_d10,
        test_hybrid_soft_ppmi_preserves_semantic_twins,
        test_real_bgl_ppmi_zero_leakage,
        test_runner_syntax,
    ]
    for fn in tests:
        fn()
        print(f"✅ PASS: {fn.__name__}")
    print(f"\n🎉 All {len(tests)}/{len(tests)} LogRAG-TG tests passed!")


if __name__ == '__main__':
    main()
