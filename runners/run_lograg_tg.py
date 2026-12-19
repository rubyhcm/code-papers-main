"""
LogRAG-TG (ND4) Runner — Template-Guided Retrieval via Unsupervised PPMI Co-occurrence.

Strictly controlled comparison against baseline `runners/run_lograg.py`:
  - IDENTICAL Stage-1 DeepSVDD (same seeds, architecture, normal-only training, embeddings)
  - IDENTICAL PROMPT5 (3-step CoT + JSON {is_anomaly, reason}) — zero prompt hacking!
  - IDENTICAL LLM backbones (Mistral-7B-Instruct-v0.2 4-bit NF4 & GPT-4o-mini-2024-07-18)
  - IDENTICAL D6 embedder (`BAAI/bge-small-en-v1.5`) & D7 zero-leakage Normal KB splits
  - ONLY Stage-2 retrieval changes: replaces flat cosine over full KB with `TemplateGuidedKB`
    (D9: unsupervised PPMI co-occurrence graph + unseen-template contextual window fallback)
    and logs D10 metrics (`contextual_relevance_at_k`, `diagnostic_precision_at_k`,
    `search_space_reduction`, `empty_retrieval_rate`).

Usage (CLI):
    python runners/run_lograg_tg.py --dataset bgl --llm gpt --seeds 42 --smoke
    python runners/run_lograg_tg.py --dataset bgl --llm mistral --seeds 42 123 456 789 2024
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common import evaluate, pricing, seeds  # noqa: E402
from lograg_tg.cooccurrence import CooccurrenceMatrix  # noqa: E402
from lograg_tg.template_filter import (  # noqa: E402
    DiagnosticLabeledIndex,
    TemplateGuidedKB,
    compute_contextual_relevance_at_k,
    extract_window_contexts,
)
from runners.run_lograg import (  # noqa: E402
    DEFAULT_ENCODER,
    DEFAULT_GPT_MODEL,
    DEFAULT_KB_EMBEDDER,
    DEFAULT_MISTRAL_MODEL,
    DEFAULT_SEEDS,
    HAS_MEM_MONITOR,
    PROMPT5,
    BaseLLMJudge,
    DeepSVDDModel,
    GPTJudge,
    Mistral4BitJudge,
    _agg_hdfs_blocks,
    _agg_windows,
    _append_cache,
    _env_info,
    _git_commit,
    _load_cache,
    _prepare_bgl_lograg,
    _prepare_hdfs_lograg,
    find_bgl_parquet,
    find_hdfs_templates,
)

if HAS_MEM_MONITOR:
    from common.profiler import PeakMemoryMonitor


def _bgl_normal_windows(data: Dict[str, Any], prep: Dict[str, Any], splits: Sequence[str]) -> List[List[str]]:
    """Extract normal-line (`BinaryLabel == 0`) template sets per window from specified splits ONLY."""
    lid_to_pos = prep['lid_to_pos']
    all_tpl = prep['line_tpl']
    all_y = prep['line_y']
    out: List[List[str]] = []
    for sp in splits:
        for lids in data[f'{sp}_line_ids']:
            if len(lids) == 0:
                continue
            pos = lid_to_pos[np.asarray(lids, dtype=np.int64)]
            norm_pos = pos[all_y[pos] == 0]
            if len(norm_pos) > 0:
                out.append(all_tpl[norm_pos].tolist())
    return out


def _bgl_eval_windows(data: Dict[str, Any], prep: Dict[str, Any], sp: str) -> List[List[str]]:
    """Extract all template sets per window for an evaluation split (NO labels used)."""
    lid_to_pos = prep['lid_to_pos']
    all_tpl = prep['line_tpl']
    out: List[List[str]] = []
    for lids in data[f'{sp}_line_ids']:
        if len(lids) == 0:
            continue
        pos = lid_to_pos[np.asarray(lids, dtype=np.int64)]
        out.append(all_tpl[pos].tolist())
    return out


def _hdfs_normal_blocks(data: Dict[str, Any], tpl_texts: Sequence[str], splits: Sequence[str]) -> List[List[str]]:
    """Extract template sets from normal blocks (`y == 0`) in specified splits ONLY."""
    out: List[List[str]] = []
    for sp in splits:
        seqs = data[f'{sp}_seqs']
        ys = data[f'{sp}_y']
        for s, y in zip(seqs, ys):
            if int(y) == 0 and len(s) > 0:
                out.append([tpl_texts[int(i)] for i in np.unique(s)])
    return out


def _hdfs_eval_blocks(data: Dict[str, Any], tpl_texts: Sequence[str], sp: str) -> List[List[str]]:
    """Extract template sets per block for an evaluation split (NO labels used)."""
    return [[tpl_texts[int(i)] for i in np.unique(s)] for s in data[f'{sp}_seqs'] if len(s) > 0]


def run_lograg_tg(
    dataset: str = 'bgl',
    data_dir: str = 'data/splits',
    llm: str = 'gpt',
    seeds_list: Sequence[int] = DEFAULT_SEEDS,
    encoder_path: str = DEFAULT_ENCODER,
    kb_embedder: str = DEFAULT_KB_EMBEDDER,
    mistral_model: str = DEFAULT_MISTRAL_MODEL,
    gpt_model: str = DEFAULT_GPT_MODEL,
    bgl_parquet: Optional[str] = None,
    svdd_epochs: int = 150,
    svdd_batch_size: int = 40960,
    svdd_lr: float = 1e-4,
    svdd_nu: float = 0.1,
    # LogRAG-TG (D9) hyperparameters
    scoring: str = 'ppmi',
    tg_threshold: float = 0.65,
    fallback_threshold: float = 0.80,
    lambda_ppmi: float = 0.25,
    hybrid_sem_threshold: Optional[float] = None,
    rag_topk: int = 5,
    top_k_seen: int = 30,
    top_k_ctx: int = 5,
    top_k_per_ctx: int = 15,
    variant_tag: Optional[str] = None,
    out_dir: str = 'runs/lograg_tg',
    smoke: bool = False,
    smoke_max_templates: int = 10,
    save_predictions: bool = True,
    use_dummy: bool = False,
) -> pd.DataFrame:
    """Run semi-supervised LogRAG-TG (ND4: DeepSVDD + PPMI Template-Guided RAG) across seeds."""
    assert dataset in ('bgl', 'hdfs'), f"Unsupported dataset: {dataset}"
    assert llm in ('mistral', 'gpt'), "LogRAG-TG applies to Stage-2 LLM backbones ('mistral' or 'gpt')."
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    cache_dir = Path(out_dir) / 'cache'
    cooc_dir = Path(out_dir) / 'cooc'
    cache_dir.mkdir(parents=True, exist_ok=True)
    cooc_dir.mkdir(parents=True, exist_ok=True)

    if smoke:
        svdd_epochs = min(svdd_epochs, 5)
        warm_up = 2
    else:
        warm_up = 10

    variant_name = f"{llm}_{variant_tag}" if variant_tag else llm
    print(
        f"\n{'=' * 78}\n"
        f"LogRAG-TG [{variant_name.upper()}] dataset={dataset.upper()} | device={device} | "
        f"scoring={scoring} tg_thr={tg_threshold} fb_thr={fallback_threshold} lam={lambda_ppmi} "
        f"hybrid_sem={hybrid_sem_threshold} topk={rag_topk} seeds={list(seeds_list)}{' [SMOKE]' if smoke else ''}\n{'=' * 78}"
    )

    # 1. Prepare dataset identically to baseline LogRAG + build zero-leakage PPMI graphs
    if dataset == 'bgl':
        prep = _prepare_bgl_lograg(data_dir, bgl_parquet, encoder_path, str(device), cache_dir, use_dummy)
        data, meta, split_pos = prep['data'], prep['meta'], prep['split_pos']
        tr_pos, va_pos, te_pos = split_pos['train'], split_pos['val'], split_pos['test']

        tr_y = prep['line_y'][tr_pos]
        va_y = prep['line_y'][va_pos]
        tr_normal_cids = prep['line_cid'][tr_pos][tr_y == 0]
        print(f"  DeepSVDD normal-only train lines: {len(tr_normal_cids):,} / {len(tr_y):,} (0.00% anomaly)")

        kb_val_tpls = np.unique(prep['line_tpl'][tr_pos][tr_y == 0]).tolist()
        kb_test_tpls = np.unique(np.concatenate([
            prep['line_tpl'][tr_pos][tr_y == 0],
            prep['line_tpl'][va_pos][va_y == 0],
        ])).tolist()

        # D7 Leakage audit
        kb_source_lids = set(np.concatenate([
            prep['line_id'][tr_pos][tr_y == 0],
            prep['line_id'][va_pos][va_y == 0],
        ]).tolist())
        test_lids_set = set(prep['line_id'][te_pos].tolist())
        overlap = len(kb_source_lids & test_lids_set)
        assert overlap == 0, f"CRITICAL DATA LEAKAGE: {overlap} test LineIds found in RAG-TG KB!"
        test_unique_tpls = set(np.unique(prep['line_tpl'][te_pos]).tolist())

        # D9 PPMI co-occurrence graphs (strictly normal lines per window: val<-train, test<-train+val)
        t_cooc = time.perf_counter()
        cooc_val = CooccurrenceMatrix(scoring=scoring).fit(_bgl_normal_windows(data, prep, ('train',)))
        cooc_test = CooccurrenceMatrix(scoring=scoring).fit(_bgl_normal_windows(data, prep, ('train', 'val')))
        eval_ctx = {
            'val': extract_window_contexts(_bgl_eval_windows(data, prep, 'val'), set(kb_val_tpls)),
            'test': extract_window_contexts(_bgl_eval_windows(data, prep, 'test'), set(kb_test_tpls)),
        }
        print(f"  [D9 PPMI-BGL] val graph={cooc_val.stats()['vocab_size']} tpls/{cooc_val.stats()['nnz_directed_edges']:,} edges | "
              f"test graph={cooc_test.stats()['vocab_size']} tpls/{cooc_test.stats()['nnz_directed_edges']:,} edges "
              f"({time.perf_counter() - t_cooc:.1f}s)")

        # D10.2 Post-hoc diagnostic labeled index (measurement ONLY — never used during inference!)
        diag_pairs_val = list(zip(prep['line_tpl'][tr_pos].tolist(), tr_y.tolist()))
        diag_pairs_test = diag_pairs_val + list(zip(prep['line_tpl'][va_pos].tolist(), va_y.tolist()))
        # True template labels per split strictly for post-hoc D10.2 diagnostic Precision@K
        split_gt_tpl_label = {}
        for sp_name in ('val', 'test'):
            sp_p = split_pos[sp_name]
            gt_df = pd.DataFrame({'t': prep['line_tpl'][sp_p], 'y': prep['line_y'][sp_p]})
            split_gt_tpl_label[sp_name] = gt_df.groupby('t')['y'].max().to_dict()
    else:
        prep = _prepare_hdfs_lograg(data_dir, encoder_path, str(device), cache_dir, use_dummy)
        data, meta = prep['data'], prep['meta']
        tpl_texts = prep['tpl_texts']
        tr_normal_cids = prep['tr_normal_cids']
        n_tr_events = len(prep['flat_splits']['train']['flat_tids'])
        print(f"  DeepSVDD normal-only train events: {len(tr_normal_cids):,} / {n_tr_events:,} "
              f"({int((data['train_y'] == 0).sum()):,} normal blocks, 0.00% anomaly)")

        tr_norm_u = np.unique(tr_normal_cids).tolist()
        va_norm_seqs = data['val_seqs'][data['val_y'] == 0]
        va_norm_u = np.unique(np.concatenate([np.asarray(s, dtype=np.int32) for s in va_norm_seqs if len(s) > 0])).tolist()
        kb_val_tpls = [tpl_texts[i] for i in sorted(tr_norm_u)]
        kb_test_tpls = [tpl_texts[i] for i in sorted(set(tr_norm_u) | set(va_norm_u))]

        kb_source_blocks = set(data['train_block_ids'][data['train_y'] == 0].tolist()) | \
                           set(data['val_block_ids'][data['val_y'] == 0].tolist())
        test_blocks_set = set(data['test_block_ids'].tolist())
        overlap = len(kb_source_blocks & test_blocks_set)
        assert overlap == 0, f"CRITICAL DATA LEAKAGE: {overlap} test BlockIds found in RAG-TG KB!"
        te_u = np.unique(prep['flat_splits']['test']['flat_tids']).tolist()
        test_unique_tpls = {tpl_texts[i] for i in te_u}

        t_cooc = time.perf_counter()
        cooc_val = CooccurrenceMatrix(scoring=scoring).fit(_hdfs_normal_blocks(data, tpl_texts, ('train',)))
        cooc_test = CooccurrenceMatrix(scoring=scoring).fit(_hdfs_normal_blocks(data, tpl_texts, ('train', 'val')))
        eval_ctx = {
            'val': extract_window_contexts(_hdfs_eval_blocks(data, tpl_texts, 'val'), set(kb_val_tpls)),
            'test': extract_window_contexts(_hdfs_eval_blocks(data, tpl_texts, 'test'), set(kb_test_tpls)),
        }
        print(f"  [D9 PPMI-HDFS] val graph={cooc_val.stats()['vocab_size']} tpls | "
              f"test graph={cooc_test.stats()['vocab_size']} tpls ({time.perf_counter() - t_cooc:.1f}s)")

        # D10.2 Diagnostic labeled templates (normal templates=0, anomaly-only templates=1)
        tr_all_u = set(np.unique(prep['flat_splits']['train']['flat_tids']).tolist())
        tr_norm_set = set(tr_norm_u)
        diag_pairs_val = [(tpl_texts[i], 0 if i in tr_norm_set else 1) for i in sorted(tr_all_u)]
        va_all_u = set(np.unique(prep['flat_splits']['val']['flat_tids']).tolist())
        tv_norm_set = tr_norm_set | set(va_norm_u)
        diag_pairs_test = [(tpl_texts[i], 0 if i in tv_norm_set else 1) for i in sorted(tr_all_u | va_all_u)]
        split_gt_tpl_label = {
            'val': {tpl_texts[i]: (0 if i in tr_norm_set else 1) for i in range(len(tpl_texts))},
            'test': {tpl_texts[i]: (0 if i in tv_norm_set else 1) for i in range(len(tpl_texts))},
        }

    cooc_val.save(cooc_dir / f'{dataset}_val_{scoring}')
    cooc_test.save(cooc_dir / f'{dataset}_test_{scoring}')
    coocs = {'val': cooc_val, 'test': cooc_test}

    kb_test_set = set(kb_test_tpls)
    audit = {
        'method': 'lograg_tg', 'dataset': dataset, 'scoring': scoring,
        'kb_val_unique_normal_templates': len(kb_val_tpls),
        'kb_test_unique_normal_templates': len(kb_test_tpls),
        'test_unique_templates': len(test_unique_tpls),
        'test_template_coverage_in_kb': round(len(test_unique_tpls & kb_test_set) / max(1, len(test_unique_tpls)), 4),
        'test_line_id_overlap_with_kb': overlap,
        'leakage_free': (overlap == 0),
        'cooc_val_stats': cooc_val.stats(),
        'cooc_test_stats': cooc_test.stats(),
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
    }
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    for audit_name in (f'lograg_tg_kb_audit_{dataset}.json', 'lograg_tg_kb_audit.json'):
        with open(Path(out_dir) / audit_name, 'w', encoding='utf-8') as f:
            json.dump(audit, f, indent=2)
    print(f"  ✅ D7 KB-TG audit PASS (0 overlap) | val KB={len(kb_val_tpls)}, test KB={len(kb_test_tpls)}, "
          f"test coverage={audit['test_template_coverage_in_kb']:.1%}")

    # Build TemplateGuidedKBs sharing one SentenceTransformer instance to save VRAM
    kb_val = TemplateGuidedKB(kb_val_tpls, cooc_val, embed_model=kb_embedder, device=str(device), use_dummy=use_dummy)
    kb_test = TemplateGuidedKB(kb_test_tpls, cooc_test, embed_model=kb_embedder, device=str(device),
                               use_dummy=use_dummy, st_model=kb_val._st)
    kbs = {'val': kb_val, 'test': kb_test}

    # D10.2 separate post-hoc diagnostic indices (reuses same embedder, never touches LLM!)
    diag_idx = {
        'val': DiagnosticLabeledIndex(diag_pairs_val, cooc_val, embed_model=kb_embedder, device=str(device),
                                      use_dummy=use_dummy, st_model=kb_val._st),
        'test': DiagnosticLabeledIndex(diag_pairs_test, cooc_test, embed_model=kb_embedder, device=str(device),
                                       use_dummy=use_dummy, st_model=kb_val._st),
    }

    # Load LLM backbone once across seeds
    judge: Optional[BaseLLMJudge] = None
    if not use_dummy:
        if llm == 'mistral':
            judge = Mistral4BitJudge(mistral_model)
        elif llm == 'gpt':
            judge = GPTJudge(gpt_model)

    pricing_cfg = None
    if llm == 'gpt':
        try:
            pricing_cfg = pricing.load_pricing()
        except Exception:
            pricing_cfg = None

    llm_cache_file = cache_dir / f'llm_cache_{llm}.jsonl'
    llm_cache = _load_cache(llm_cache_file)

    try:
        from common.io_contract import log_test_access
        log_test_access(dataset, 'test', 'run_lograg_tg.py', log_file=str(Path(out_dir) / 'test_access.log'))
    except Exception as e:
        print(f"  (test access log skipped: {e})")

    hardware, versions = _env_info(device)
    commit = _git_commit()
    rows = []

    for seed in seeds_list:
        seeds.set_seed(seed)
        if device.type == 'cuda':
            torch.cuda.reset_peak_memory_stats(device)
        mon = PeakMemoryMonitor(poll_interval=0.1) if HAS_MEM_MONITOR else None
        if mon:
            mon.start()

        # IDENTICAL Stage-1 DeepSVDD to baseline LogRAG!
        svdd = DeepSVDDModel(
            nu=svdd_nu, lr=svdd_lr, n_epochs=svdd_epochs, lr_milestones=(50,),
            batch_size=svdd_batch_size, weight_decay=5e-4, warm_up_epochs=warm_up,
            device=str(device),
        )
        train_sec = svdd.fit(prep['emb_table'], tr_normal_cids)
        unique_scores = svdd.score_unique_table(prep['emb_table'])

        split_results = {}
        n_all_lines = len(prep['line_cid']) if dataset == 'bgl' else 0
        tpl_texts = prep.get('tpl_texts', [])
        tpl_to_idx = {t: i for i, t in enumerate(tpl_texts)}

        for sp_name in ('val', 'test'):
            t0 = time.perf_counter()
            if dataset == 'bgl':
                sp_pos = split_pos[sp_name]
                line_scores = unique_scores[prep['line_cid'][sp_pos]]
                svdd_line_pred = (line_scores > 0.0).astype(np.int8)
                sp_tpls = prep['line_tpl'][sp_pos]

                full_svdd_pred = np.zeros(n_all_lines, dtype=np.int8)
                full_svdd_score = np.zeros(n_all_lines, dtype=np.float32)
                full_svdd_pred[sp_pos] = svdd_line_pred
                full_svdd_score[sp_pos] = line_scores

                svdd_win_pred, svdd_win_score = _agg_windows(
                    data[f'{sp_name}_line_ids'], prep['lid_to_pos'], full_svdd_pred, full_svdd_score
                )
                flagged_mask = svdd_line_pred == 1
                flagged_counts = Counter(sp_tpls[flagged_mask].tolist())
            else:
                flat_info = prep['flat_splits'][sp_name]
                tpl_scores = unique_scores
                tpl_svdd_pred = (tpl_scores > 0.0).astype(np.int8)
                svdd_win_pred, svdd_win_score = _agg_hdfs_blocks(flat_info, tpl_svdd_pred, tpl_scores)
                ev_cnt = np.bincount(flat_info['flat_tids'], minlength=len(tpl_texts))
                flagged_counts = Counter({
                    tpl_texts[i]: int(ev_cnt[i])
                    for i in range(len(tpl_texts))
                    if tpl_svdd_pred[i] == 1 and ev_cnt[i] > 0
                })

            svdd_metrics = evaluate.compute_metrics(data[f'{sp_name}_y'], svdd_win_pred, svdd_win_score)

            # Stage-2 Template-Guided RAG (D9) + D10 metrics
            retrieval_records = []
            api_prompt_tok = api_comp_tok = api_calls = 0
            api_lats = []
            n_valid_json = 0
            cleared_tpls = set()

            flagged_unique = [t for t, _ in flagged_counts.most_common()]
            if smoke and len(flagged_unique) > smoke_max_templates:
                print(f"    [{dataset.upper()}-{sp_name} SMOKE] DeepSVDD flagged {len(flagged_unique)} unique templates "
                      f"-> judging top {smoke_max_templates} by frequency")
                eval_tpls = flagged_unique[:smoke_max_templates]
            else:
                eval_tpls = flagged_unique
                if not smoke:
                    print(f"    [{dataset.upper()}-{sp_name}] DeepSVDD flagged {len(eval_tpls)} unique templates (seed={seed})")

            kb = kbs[sp_name]
            cooc = coocs[sp_name]
            ctx_map = eval_ctx[sp_name]
            d_idx = diag_idx[sp_name]
            gt_map = split_gt_tpl_label[sp_name]

            for t_idx, tpl in enumerate(eval_tpls):
                ctx_tpls = ctx_map.get(tpl, [])
                ret = kb.retrieve(
                    query_template=tpl,
                    context_templates=ctx_tpls,
                    top_k=rag_topk,
                    tg_threshold=tg_threshold,
                    fallback_threshold=fallback_threshold,
                    lambda_ppmi=lambda_ppmi,
                    top_k_seen=top_k_seen,
                    top_k_ctx=top_k_ctx,
                    top_k_per_ctx=top_k_per_ctx,
                    hybrid_sem_threshold=hybrid_sem_threshold,
                )
                hits = ret['templates']
                ctx_str = str(hits) if hits else 'None'
                prompt = PROMPT5.format(question=tpl, context=ctx_str)

                if use_dummy or judge is None:
                    # Deterministic offline mock judge for unit/integration testing without GPU/API
                    res_llm = {
                        'is_anomaly': 0 if len(hits) > 0 else 1,
                        'reason': 'dummy_tg_judge', 'valid_json': True,
                        'prompt_tokens': len(prompt.split()), 'completion_tokens': 12, 'latency_ms': 0.1,
                    }
                    cached = False
                else:
                    ckey = hashlib.sha256(f"{judge.name}||{prompt}".encode()).hexdigest()
                    if ckey in llm_cache:
                        res_llm = llm_cache[ckey]
                        cached = True
                    else:
                        res_llm = judge.judge(prompt)
                        llm_cache[ckey] = res_llm
                        _append_cache(llm_cache_file, ckey, res_llm)
                        cached = False
                        api_calls += 1
                        api_prompt_tok += res_llm['prompt_tokens']
                        api_comp_tok += res_llm['completion_tokens']
                        api_lats.append(res_llm['latency_ms'])

                if not smoke and (t_idx + 1) % 100 == 0:
                    print(f"      [{dataset.upper()}-{sp_name} seed={seed}] "
                          f"{t_idx + 1}/{len(eval_tpls)} templates ({api_calls} new calls, {time.perf_counter()-t0:.0f}s)")

                if res_llm.get('valid_json'):
                    n_valid_json += 1
                if int(res_llm['is_anomaly']) == 0:
                    cleared_tpls.add(tpl)

                # D10.1 Contextual Relevance@K (unsupervised) + D10.2 Diagnostic Precision@K (post-hoc only)
                ctx_rel = compute_contextual_relevance_at_k(tpl, hits, cooc, ctx_tpls, top_k_ctx, top_k_per_ctx)
                q_gt = int(gt_map.get(tpl, 0))
                diag_p_tg = d_idx.precision_at_k(tpl, q_gt, ctx_tpls, top_k=rag_topk, use_tg=True, lambda_ppmi=lambda_ppmi)
                diag_p_flat = d_idx.precision_at_k(tpl, q_gt, ctx_tpls, top_k=rag_topk, use_tg=False, lambda_ppmi=0.0)

                retrieval_records.append({
                    'split': sp_name, 'query_template': tpl,
                    'flagged_line_count': int(flagged_counts[tpl]),
                    'retrieval_mode': ret['mode'],
                    'candidate_pool_size': ret['candidate_pool_size'],
                    'kb_size': ret['kb_size'],
                    'search_space_reduction': ret['search_space_reduction'],
                    'retrieved_templates': hits,
                    'retrieved_scores': ret['scores'],
                    'retrieved_cos_scores': ret['cos_scores'],
                    'retrieved_ppmi_scores': ret['ppmi_scores'],
                    'contextual_relevance_at_k': round(ctx_rel, 4),
                    'diag_precision_at_k_tg': round(diag_p_tg, 4),
                    'diag_precision_at_k_flat': round(diag_p_flat, 4),
                    'llm_is_anomaly': int(res_llm['is_anomaly']),
                    'reason': res_llm.get('reason', ''),
                    'valid_json': bool(res_llm.get('valid_json', False)),
                    'cached': cached,
                    'prompt_tokens': int(res_llm.get('prompt_tokens', 0)),
                    'completion_tokens': int(res_llm.get('completion_tokens', 0)),
                    'latency_ms': float(res_llm.get('latency_ms', 0.0)),
                })

            # D1 aggregation
            if dataset == 'bgl':
                final_line_pred = svdd_line_pred.copy()
                if cleared_tpls:
                    clear_mask = flagged_mask & np.isin(sp_tpls, list(cleared_tpls))
                    final_line_pred[clear_mask] = 0
                shifted_score = np.maximum(line_scores, 0.0) * final_line_pred.astype(np.float32)
                full_final_pred = np.zeros(n_all_lines, dtype=np.int8)
                full_final_score = np.zeros(n_all_lines, dtype=np.float32)
                full_final_pred[sp_pos] = final_line_pred
                full_final_score[sp_pos] = shifted_score
                win_pred, win_score = _agg_windows(
                    data[f'{sp_name}_line_ids'], prep['lid_to_pos'], full_final_pred, full_final_score
                )
            else:
                tpl_final_pred = tpl_svdd_pred.copy()
                for t in cleared_tpls:
                    idx_t = tpl_to_idx.get(t)
                    if idx_t is not None:
                        tpl_final_pred[idx_t] = 0
                tpl_final_score = np.maximum(tpl_scores, 0.0) * tpl_final_pred.astype(np.float32)
                win_pred, win_score = _agg_hdfs_blocks(flat_info, tpl_final_pred, tpl_final_score)

            infer_sec = time.perf_counter() - t0
            metrics = evaluate.compute_metrics(data[f'{sp_name}_y'], win_pred, win_score)
            api_cost = 0.0
            if llm == 'gpt' and (api_prompt_tok + api_comp_tok) > 0:
                if pricing_cfg:
                    try:
                        api_cost = float(pricing.calculate_cost(gpt_model, api_prompt_tok, api_comp_tok, pricing_cfg))
                    except Exception:
                        api_cost = api_prompt_tok * 0.15 / 1e6 + api_comp_tok * 0.60 / 1e6
                else:
                    api_cost = api_prompt_tok * 0.15 / 1e6 + api_comp_tok * 0.60 / 1e6

            rdf = pd.DataFrame(retrieval_records) if retrieval_records else None
            split_results[sp_name] = {
                'metrics': metrics, 'svdd_metrics': svdd_metrics,
                'y_true': data[f'{sp_name}_y'], 'y_pred': win_pred, 'y_score': win_score,
                'infer_total_sec': infer_sec,
                'throughput_sps': len(win_pred) / infer_sec if infer_sec > 0 else 0.0,
                'api_prompt_tokens': api_prompt_tok, 'api_completion_tokens': api_comp_tok,
                'api_calls': api_calls,
                'api_latency_mean_ms': float(np.mean(api_lats)) if api_lats else 0.0,
                'api_cost_usd': api_cost,
                'n_judged_templates': len(retrieval_records),
                'valid_json_rate': (n_valid_json / len(retrieval_records)) if retrieval_records else 1.0,
                'search_space_reduction': float(rdf['search_space_reduction'].mean()) if rdf is not None else 0.0,
                'empty_retrieval_rate': float((rdf['retrieved_templates'].apply(len) == 0).mean()) if rdf is not None else 0.0,
                'contextual_relevance_at_k': float(rdf['contextual_relevance_at_k'].mean()) if rdf is not None else 0.0,
                'diag_precision_at_k_tg': float(rdf['diag_precision_at_k_tg'].mean()) if rdf is not None else 0.0,
                'diag_precision_at_k_flat': float(rdf['diag_precision_at_k_flat'].mean()) if rdf is not None else 0.0,
                'retrieval_df': rdf,
            }

        if mon:
            mon.stop()
        peak_ram = float(mon.peak_ram_mb) if mon else None
        peak_vram = (float(torch.cuda.max_memory_allocated(device) / (1024 ** 2))
                     if device.type == 'cuda' else 0.0)

        mv, mt = split_results['val']['metrics'], split_results['test']['metrics']
        ms_t = split_results['test']['svdd_metrics']
        t_res = split_results['test']
        print(
            f"  => [{dataset.upper():4s} TG-{variant_name:10s} seed={seed}] "
            f"val F1={mv['f1']:.4f} | test P={mt['precision']:.4f} R={mt['recall']:.4f} F1={mt['f1']:.4f} | "
            f"red={t_res['search_space_reduction']:.1%}, empty={t_res['empty_retrieval_rate']:.1%}, "
            f"ctxRel@K={t_res['contextual_relevance_at_k']:.3f}, "
            f"diagP@K={t_res['diag_precision_at_k_tg']:.3f}(vs {t_res['diag_precision_at_k_flat']:.3f}) | "
            f"calls={t_res['api_calls']}, cost=${t_res['api_cost_usd']:.4f}, VRAM={peak_vram:.0f}MB"
        )

        rows.append({
            'dataset': dataset, 'variant': variant_name, 'llm': llm, 'seed': seed,
            'val_f1': mv['f1'], 'svdd_test_f1': ms_t['f1'], 'svdd_test_pr_auc': ms_t['pr_auc'],
            **{f'test_{k}': mt[k] for k in ('precision', 'recall', 'f1', 'pr_auc', 'fpr', 'tp', 'fp', 'tn', 'fn')},
            'search_space_reduction': t_res['search_space_reduction'],
            'empty_retrieval_rate': t_res['empty_retrieval_rate'],
            'contextual_relevance_at_k': t_res['contextual_relevance_at_k'],
            'diag_precision_at_k_tg': t_res['diag_precision_at_k_tg'],
            'diag_precision_at_k_flat': t_res['diag_precision_at_k_flat'],
            'train_time_sec': train_sec, 'infer_total_sec': t_res['infer_total_sec'],
            'throughput_sps': t_res['throughput_sps'],
            'n_judged_templates': t_res['n_judged_templates'],
            'api_calls': t_res['api_calls'], 'api_prompt_tokens': t_res['api_prompt_tokens'],
            'api_completion_tokens': t_res['api_completion_tokens'],
            'api_latency_mean_ms': t_res['api_latency_mean_ms'],
            'api_cost_usd': t_res['api_cost_usd'],
            'valid_json_rate': t_res['valid_json_rate'],
            'peak_ram_mb': peak_ram, 'peak_vram_mb': peak_vram,
        })

        if out_dir and save_predictions:
            from common.io_contract import save_run
            unit_key = 'win_ids' if dataset == 'bgl' else 'block_ids'
            for sp_name in ('val', 'test'):
                res = split_results[sp_name]
                pred_df = pd.DataFrame({
                    'unit_id': data[f'{sp_name}_{unit_key}'],
                    'y_true': res['y_true'].astype(np.int64),
                    'y_pred': res['y_pred'].astype(np.int64),
                    'y_score': res['y_score'].astype(np.float64),
                })
                cost = {
                    'train_time_sec': train_sec, 'infer_total_sec': res['infer_total_sec'],
                    'throughput_sps': res['throughput_sps'],
                    'latency_mean_ms': res['api_latency_mean_ms'],
                    'latency_p95_ms': None, 'latency_n_warmup': 0,
                    'latency_n_measured': res['api_calls'],
                    'peak_vram_mb': peak_vram, 'peak_ram_mb': peak_ram, 'poll_interval_sec': 0.1,
                    'api_prompt_tokens': res['api_prompt_tokens'],
                    'api_completion_tokens': res['api_completion_tokens'],
                    'api_calls': res['api_calls'],
                    'api_latency_mean_ms': res['api_latency_mean_ms'],
                    'api_cost_usd': res['api_cost_usd'],
                }
                run_meta = {
                    'method': 'lograg_tg', 'dataset': dataset, 'variant': variant_name, 'split': sp_name,
                    'seed': seed, 'git_commit': commit, 'hardware': hardware, 'versions': versions,
                    'hyperparams': {
                        'encoder_path': 'dummy' if use_dummy else encoder_path,
                        'kb_embedder': 'dummy' if use_dummy else kb_embedder,
                        'llm_model': mistral_model if llm == 'mistral' else gpt_model,
                        'svdd_epochs': svdd_epochs, 'svdd_nu': svdd_nu, 'svdd_lr': svdd_lr,
                        'svdd_R': svdd.R, 'scoring': scoring, 'tg_threshold': tg_threshold,
                        'fallback_threshold': fallback_threshold, 'lambda_ppmi': lambda_ppmi,
                        'hybrid_sem_threshold': hybrid_sem_threshold,
                        'rag_topk': rag_topk, 'top_k_seen': top_k_seen, 'top_k_ctx': top_k_ctx,
                        'top_k_per_ctx': top_k_per_ctx, 'prompt': 'prompt5',
                        'stage1_svdd_metrics': res['svdd_metrics'],
                        'd10_retrieval_metrics': {
                            'search_space_reduction': res['search_space_reduction'],
                            'empty_retrieval_rate': res['empty_retrieval_rate'],
                            'contextual_relevance_at_k': res['contextual_relevance_at_k'],
                            'diag_precision_at_k_tg': res['diag_precision_at_k_tg'],
                            'diag_precision_at_k_flat': res['diag_precision_at_k_flat'],
                        },
                        'n_judged_templates': res['n_judged_templates'],
                        'valid_json_rate': res['valid_json_rate'],
                    },
                    'timestamp_utc': datetime.now(timezone.utc).isoformat(),
                    'smoke': smoke, 'split_sha256': meta.get('sha256_npz'),
                }
                sub = 'smoke' if smoke else sp_name
                run_dir = Path(out_dir) / dataset / variant_name / sub / f'seed{seed}'
                if smoke:
                    run_dir = run_dir / sp_name
                try:
                    save_run(str(run_dir), pred_df, res['metrics'], cost, run_meta,
                             retrieval_log=res['retrieval_df'])
                except Exception as e:
                    print(f"  (save_run failed for {run_dir}: {e})")

    if judge is not None:
        del judge
    gc.collect()
    if device.type == 'cuda':
        torch.cuda.empty_cache()

    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dataset', choices=['bgl', 'hdfs'], default='bgl')
    ap.add_argument('--data-dir', default='data/splits')
    ap.add_argument('--bgl-parquet', default=None)
    ap.add_argument('--llm', choices=['mistral', 'gpt'], default='gpt')
    ap.add_argument('--seeds', type=int, nargs='+', default=list(DEFAULT_SEEDS))
    ap.add_argument('--encoder-path', default=DEFAULT_ENCODER)
    ap.add_argument('--kb-embedder', default=DEFAULT_KB_EMBEDDER)
    ap.add_argument('--svdd-epochs', type=int, default=150)
    ap.add_argument('--scoring', choices=['ppmi', 'cond_prob'], default='ppmi')
    ap.add_argument('--tg-threshold', type=float, default=0.65)
    ap.add_argument('--fallback-threshold', type=float, default=0.80)
    ap.add_argument('--lambda-ppmi', type=float, default=0.25)
    ap.add_argument('--hybrid-sem-threshold', type=float, default=None)
    ap.add_argument('--rag-topk', type=int, default=5)
    ap.add_argument('--variant-tag', default=None)
    ap.add_argument('--out-dir', default='runs/lograg_tg')
    ap.add_argument('--smoke', action='store_true')
    ap.add_argument('--smoke-max-templates', type=int, default=10)
    ap.add_argument('--dummy', action='store_true')
    ap.add_argument('--no-save', action='store_true')
    args = ap.parse_args()

    df = run_lograg_tg(
        dataset=args.dataset, data_dir=args.data_dir, llm=args.llm, seeds_list=args.seeds,
        encoder_path=args.encoder_path, kb_embedder=args.kb_embedder,
        bgl_parquet=args.bgl_parquet, svdd_epochs=args.svdd_epochs,
        scoring=args.scoring, tg_threshold=args.tg_threshold,
        fallback_threshold=args.fallback_threshold, lambda_ppmi=args.lambda_ppmi,
        hybrid_sem_threshold=args.hybrid_sem_threshold,
        rag_topk=args.rag_topk, variant_tag=args.variant_tag,
        out_dir=args.out_dir, smoke=args.smoke, smoke_max_templates=args.smoke_max_templates,
        save_predictions=not args.no_save, use_dummy=args.dummy,
    )
    Path(args.out_dir).mkdir(parents=True, exist_ok=True)
    tag = 'smoke' if args.smoke else 'full'
    df.to_csv(Path(args.out_dir) / f'summary_tg_{args.dataset}_{args.llm}_{tag}.csv', index=False)


if __name__ == '__main__':
    main()
