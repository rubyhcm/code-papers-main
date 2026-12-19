"""
Template-Guided Retrieval Filter & D10 Evaluation Metrics for LogRAG-TG (ND4).

Implements:
  - `TemplateGuidedKB`: restricts semantic KB search to PPMI co-occurrence candidates
    (with D9 contextual window fallback for unseen templates), then blends semantic
    cosine similarity (BAAI/bge-small-en-v1.5, D6) with normalized PPMI affinity.
  - `extract_window_contexts`: builds per-template window co-occurrence context C_q
    using ONLY known KB templates in evaluation windows (no labels used!).
  - `compute_contextual_relevance_at_k` (D10.1): unsupervised Contextual Relevance@K
    evaluating whether retrieved templates share operational context / structural
    co-occurrence with the query.
  - `DiagnosticLabeledIndex` (D10.2): separate post-hoc diagnostic index built on
    `train + val` (both normal & anomaly templates) strictly for measuring Retrieval
    Precision@K WITHOUT ever modifying the semi-supervised normal-only KB.
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

import numpy as np

from .cooccurrence import CooccurrenceMatrix

DEFAULT_KB_EMBEDDER = 'BAAI/bge-small-en-v1.5'
_ALPHA_RE = re.compile(r'[a-zA-Z]{2,}')
_STOPWORDS = frozenset({'the', 'for', 'from', 'with', 'into', 'out', 'and', 'not', 'are', 'was', 'has', 'had'})


def _content_tokens(template: str) -> Set[str]:
    """Extract informative lowercase alphabetic tokens from a log template."""
    return {w.lower() for w in _ALPHA_RE.findall(str(template)) if w.lower() not in _STOPWORDS}


def extract_window_contexts(
    eval_window_templates: Iterable[Sequence[str]],
    kb_templates_set: Set[str],
    top_k_ctx: int = 10,
) -> Dict[str, List[Tuple[str, float]]]:
    """
    For each template `q` observed in evaluation windows, collect known KB templates
    `C_q` that co-occur with `q` in the same window/block, weighted by window frequency.

    Uses ZERO labels (strictly semi-supervised / unsupervised at test time).
    """
    ctx_counts: Dict[str, Counter] = defaultdict(Counter)
    for win in eval_window_templates:
        uniq = set(str(t) for t in win if str(t).strip())
        if len(uniq) < 2:
            continue
        kb_in_win = uniq & kb_templates_set
        if not kb_in_win:
            continue
        for t in uniq:
            for k in kb_in_win:
                if k != t:
                    ctx_counts[t][k] += 1
    return {
        t: [(k, float(c)) for k, c in cnt.most_common(top_k_ctx)]
        for t, cnt in ctx_counts.items()
    }


def _encode_texts(
    texts: Sequence[str],
    embed_model: str = DEFAULT_KB_EMBEDDER,
    device: str = 'cpu',
    st_model: Any = None,
    use_dummy: bool = False,
) -> Tuple[np.ndarray, Any]:
    if len(texts) == 0:
        return np.zeros((0, 384), dtype=np.float32), st_model
    if use_dummy:
        dim = 384
        out = np.zeros((len(texts), dim), dtype=np.float32)
        for i, t in enumerate(texts):
            for w in _content_tokens(t) or str(t).lower().split():
                h = int(hashlib.md5(w.encode()).hexdigest(), 16) % dim
                out[i, h] += 1.0
        norms = np.linalg.norm(out, axis=1, keepdims=True)
        return out / np.where(norms > 0, norms, 1.0), st_model
    if st_model is None:
        from sentence_transformers import SentenceTransformer
        st_model = SentenceTransformer(embed_model, device=device)
    embs = st_model.encode(
        list(texts), batch_size=128, normalize_embeddings=True,
        show_progress_bar=False, convert_to_numpy=True,
    )
    return embs.astype(np.float32), st_model


class TemplateGuidedKB:
    """
    Normal-only Template KB enhanced with PPMI Co-occurrence Filtering (D9).

    Preserves D6 (local `BAAI/bge-small-en-v1.5` embedding) and D7 (zero test leakage).
    """

    def __init__(
        self,
        templates: Sequence[str],
        cooc: CooccurrenceMatrix,
        embed_model: str = DEFAULT_KB_EMBEDDER,
        device: str = 'cpu',
        use_dummy: bool = False,
        st_model: Any = None,
    ):
        self.templates = list(dict.fromkeys(str(t) for t in templates if str(t).strip()))
        self.tpl_to_idx = {t: i for i, t in enumerate(self.templates)}
        self.cooc = cooc
        self.embed_model = embed_model
        self.device = device
        self.use_dummy = use_dummy
        self._st = st_model
        self._embs, self._st = _encode_texts(
            self.templates, embed_model=embed_model, device=device,
            st_model=self._st, use_dummy=use_dummy,
        )

    def retrieve(
        self,
        query_template: str,
        context_templates: Sequence[Tuple[str, float]] = (),
        top_k: int = 5,
        tg_threshold: float = 0.65,
        fallback_threshold: float = 0.80,
        lambda_ppmi: float = 0.25,
        top_k_seen: int = 30,
        top_k_ctx: int = 5,
        top_k_per_ctx: int = 15,
        min_ppmi: float = 0.0,
        hybrid_sem_threshold: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Retrieve top-K normal templates guided by PPMI co-occurrence (D9).

        When PPMI/context narrows the candidate pool (mode in {'seen_ppmi', 'unseen_ctx_ppmi'}):
          - If `hybrid_sem_threshold` is None (Hard PPMI): computes cosine ONLY over the PPMI subset.
          - If `hybrid_sem_threshold` is set (e.g. 0.85, Hybrid Soft PPMI): unions the PPMI
            subset with any near-exact semantic twins (`cos_sim >= hybrid_sem_threshold`) so
            structurally identical Drain variants are never pruned away, while preserving
            PPMI contextual rescue for unseen templates (`cos_sim < hybrid_sem_threshold`).
        When neither query nor window context exists in KB ('full_kb_fallback'):
          - Falls back to pure semantic cosine over the full KB with strict `fallback_threshold` (0.80).
        """
        kb_size = len(self.templates)
        if kb_size == 0:
            return {
                'templates': [], 'scores': [], 'cos_scores': [], 'ppmi_scores': [],
                'mode': 'empty_kb', 'candidate_pool_size': 0, 'kb_size': 0,
                'search_space_reduction': 0.0,
            }

        cand_map, mode = self.cooc.get_contextual_candidates(
            query_template=query_template,
            context_templates=context_templates,
            top_k_seen=top_k_seen,
            top_k_ctx=top_k_ctx,
            top_k_per_ctx=top_k_per_ctx,
            min_score=min_ppmi,
        )

        # Restrict candidate keys to those actually present in this KB
        valid_cands = [(self.tpl_to_idx[t], sc) for t, sc in cand_map.items() if t in self.tpl_to_idx]
        q_emb, self._st = _encode_texts(
            [query_template], embed_model=self.embed_model, device=self.device,
            st_model=self._st, use_dummy=self.use_dummy,
        )
        qv = q_emb[0]

        if valid_cands and mode in ('seen_ppmi', 'unseen_ctx_ppmi'):
            ppmi_dict = {idx: sc for idx, sc in valid_cands}
            if hybrid_sem_threshold is not None:
                cos_all = self._embs @ qv
                high_sem = np.flatnonzero(cos_all >= float(hybrid_sem_threshold))
                union_set = set(ppmi_dict.keys()) | set(int(i) for i in high_sem.tolist())
                cand_indices = np.array(sorted(union_set), dtype=np.int64)
                cos_arr = cos_all[cand_indices]
                ppmi_arr = np.array([ppmi_dict.get(int(i), 0.0) for i in cand_indices], dtype=np.float32)
                raw_blend = (1.0 - lambda_ppmi) * cos_arr + lambda_ppmi * ppmi_arr
                # Preserve near-exact semantic twins without penalizing them for zero window co-occurrence
                blended = np.where(cos_arr >= float(hybrid_sem_threshold), np.maximum(cos_arr, raw_blend), raw_blend)
                if len(high_sem) > 0:
                    mode = f"{mode}_hybrid"
            else:
                cand_indices = np.array([idx for idx, _ in valid_cands], dtype=np.int64)
                ppmi_arr = np.array([sc for _, sc in valid_cands], dtype=np.float32)
                cos_arr = self._embs[cand_indices] @ qv
                blended = (1.0 - lambda_ppmi) * cos_arr + lambda_ppmi * ppmi_arr

            order = np.argsort(-blended)
            hits, scores, cos_out, ppmi_out = [], [], [], []
            for pos in order[:top_k]:
                sc = float(blended[pos])
                if sc >= tg_threshold:
                    idx = int(cand_indices[pos])
                    hits.append(self.templates[idx])
                    scores.append(round(sc, 4))
                    cos_out.append(round(float(cos_arr[pos]), 4))
                    ppmi_out.append(round(float(ppmi_arr[pos]), 4))
            reduction = 1.0 - (len(cand_indices) / kb_size)
            return {
                'templates': hits, 'scores': scores, 'cos_scores': cos_out, 'ppmi_scores': ppmi_out,
                'mode': mode, 'candidate_pool_size': int(len(cand_indices)), 'kb_size': kb_size,
                'search_space_reduction': round(float(reduction), 4),
            }

        # Fallback: full KB pure semantic search (identical to baseline LogRAG)
        cos_all = self._embs @ qv
        order = np.argsort(-cos_all)
        hits, scores, cos_out, ppmi_out = [], [], [], []
        for idx in order[:top_k]:
            sc = float(cos_all[idx])
            if sc >= fallback_threshold:
                hits.append(self.templates[int(idx)])
                scores.append(round(sc, 4))
                cos_out.append(round(sc, 4))
                ppmi_out.append(0.0)
        return {
            'templates': hits, 'scores': scores, 'cos_scores': cos_out, 'ppmi_scores': ppmi_out,
            'mode': 'full_kb_fallback', 'candidate_pool_size': kb_size, 'kb_size': kb_size,
            'search_space_reduction': 0.0,
        }


def compute_contextual_relevance_at_k(
    query_template: str,
    retrieved_templates: Sequence[str],
    cooc: CooccurrenceMatrix,
    context_templates: Sequence[Tuple[str, float]] = (),
    top_k_ctx: int = 5,
    top_k_per_ctx: int = 15,
) -> float:
    """
    Design Decision D10.1 — Unsupervised Contextual Relevance@K.

    Measures the fraction of retrieved normal templates that are structurally or
    operationally relevant to the query:
      - Exact template match (`t == query_template`), OR
      - Direct PPMI co-occurrence neighbor (`PPMI(query, t) > 0`), OR
      - In the D9 window-context neighborhood (`C_q` or PPMI neighbors of top `C_q`), OR
      - Shares strong lexical subsystem overlap (Jaccard token similarity >= 0.30).
    Returns 0.0 when `retrieved_templates` is empty (penalizing empty retrievals!).
    """
    if not retrieved_templates:
        return 0.0

    # Structural relevance set from PPMI graph & window context
    rel_set: Set[str] = {query_template}
    if query_template in cooc.tpl_to_idx:
        rel_set.update(t for t, _ in cooc.neighbors.get(query_template, []))
    ctx_sorted = sorted(context_templates, key=lambda x: (-x[1], x[0]))[:top_k_ctx]
    for ct, _ in ctx_sorted:
        rel_set.add(ct)
        if ct in cooc.tpl_to_idx:
            rel_set.update(t for t, _ in cooc.get_neighbors(ct, top_k=top_k_per_ctx))

    q_toks = _content_tokens(query_template)
    n_rel = 0
    for rt in retrieved_templates:
        if rt in rel_set:
            n_rel += 1
            continue
        r_toks = _content_tokens(rt)
        if q_toks and r_toks:
            jacc = len(q_toks & r_toks) / len(q_toks | r_toks)
            if jacc >= 0.30:
                n_rel += 1
    return float(n_rel / len(retrieved_templates))


class DiagnosticLabeledIndex:
    """
    Design Decision D10.2 — Post-hoc Diagnostic Labeled Index (measurement ONLY!).

    Built from `train + val` templates WITH their training labels (`0=normal`, `1=anomaly`)
    strictly to compute Retrieval Precision@K (% of top-K retrieved templates sharing the
    same ground-truth class as the query) for comparing Flat Cosine vs. Template-Guided
    retrieval. NEVER used during LLM inference or anomaly classification!
    """

    def __init__(
        self,
        labeled_templates: Sequence[Tuple[str, int]],
        cooc: CooccurrenceMatrix,
        embed_model: str = DEFAULT_KB_EMBEDDER,
        device: str = 'cpu',
        use_dummy: bool = False,
        st_model: Any = None,
    ):
        # Deduplicate preserving anomaly label if a template ever appeared as anomaly in train+val
        tpl_label: Dict[str, int] = {}
        for t, y in labeled_templates:
            ts = str(t).strip()
            if not ts:
                continue
            tpl_label[ts] = max(tpl_label.get(ts, 0), int(y))
        self.templates = sorted(tpl_label.keys())
        self.labels = np.array([tpl_label[t] for t in self.templates], dtype=np.int8)
        self.tpl_to_idx = {t: i for i, t in enumerate(self.templates)}
        self.cooc = cooc
        self.embed_model = embed_model
        self.device = device
        self.use_dummy = use_dummy
        self._st = st_model
        self._embs, self._st = _encode_texts(
            self.templates, embed_model=embed_model, device=device,
            st_model=self._st, use_dummy=use_dummy,
        )

    def precision_at_k(
        self,
        query_template: str,
        query_label: int,
        context_templates: Sequence[Tuple[str, float]] = (),
        top_k: int = 5,
        use_tg: bool = True,
        lambda_ppmi: float = 0.25,
    ) -> float:
        if len(self.templates) == 0:
            return 0.0
        q_emb, self._st = _encode_texts(
            [query_template], embed_model=self.embed_model, device=self.device,
            st_model=self._st, use_dummy=self.use_dummy,
        )
        qv = q_emb[0]

        if use_tg:
            cand_map, mode = self.cooc.get_contextual_candidates(
                query_template=query_template, context_templates=context_templates,
            )
            valid = [(self.tpl_to_idx[t], sc) for t, sc in cand_map.items() if t in self.tpl_to_idx]
            if valid and mode in ('seen_ppmi', 'unseen_ctx_ppmi'):
                idxs = np.array([i for i, _ in valid], dtype=np.int64)
                ppmi = np.array([s for _, s in valid], dtype=np.float32)
                scores = (1.0 - lambda_ppmi) * (self._embs[idxs] @ qv) + lambda_ppmi * ppmi
                top_pos = np.argsort(-scores)[:top_k]
                top_labels = self.labels[idxs[top_pos]]
                return float((top_labels == int(query_label)).mean())

        cos_all = self._embs @ qv
        top_idx = np.argsort(-cos_all)[:top_k]
        return float((self.labels[top_idx] == int(query_label)).mean())
