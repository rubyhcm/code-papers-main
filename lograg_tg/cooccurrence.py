"""
Unsupervised Template Co-occurrence Matrix (PPMI / Conditional Probability)
for LogRAG-TG (ND4 — Design Decision D9).

Built STRICTLY from normal log templates in `train` (for `val`) or `train + val`
(for `test`) — zero anomaly labels and zero test leakage (D7).
"""

from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

import numpy as np
from scipy import sparse


class CooccurrenceMatrix:
    """Unsupervised PPMI / conditional-probability template co-occurrence graph."""

    def __init__(self, scoring: str = 'ppmi', min_cooccur: int = 1):
        assert scoring in ('ppmi', 'cond_prob'), f"Unsupported scoring: {scoring}"
        self.scoring = scoring
        self.min_cooccur = int(min_cooccur)
        self.vocab: List[str] = []
        self.tpl_to_idx: Dict[str, int] = {}
        self.tpl_counts: np.ndarray = np.zeros(0, dtype=np.int64)
        self.n_windows: int = 0
        self.matrix: sparse.csr_matrix = sparse.csr_matrix((0, 0), dtype=np.float32)
        self.neighbors: Dict[str, List[Tuple[str, float]]] = {}

    def fit(self, window_templates: Iterable[Sequence[str]]) -> 'CooccurrenceMatrix':
        """Fit co-occurrence graph from normal window/block template collections."""
        tpl_cnt: Counter = Counter()
        pair_cnt: Counter = Counter()
        n_win = 0

        for win in window_templates:
            uniq = sorted(set(str(t) for t in win if str(t).strip()))
            if not uniq:
                continue
            n_win += 1
            for t in uniq:
                tpl_cnt[t] += 1
            m = len(uniq)
            for i in range(m):
                ti = uniq[i]
                for j in range(i + 1, m):
                    pair_cnt[(ti, uniq[j])] += 1

        self.n_windows = n_win
        self.vocab = sorted(tpl_cnt.keys())
        self.tpl_to_idx = {t: i for i, t in enumerate(self.vocab)}
        v = len(self.vocab)
        self.tpl_counts = np.array([tpl_cnt[t] for t in self.vocab], dtype=np.int64)

        rows, cols, vals = [], [], []
        nbrs: Dict[str, List[Tuple[str, float]]] = defaultdict(list)

        if n_win > 0 and v > 0:
            for (a, b), c_ab in pair_cnt.items():
                if c_ab < self.min_cooccur:
                    continue
                ia, ib = self.tpl_to_idx[a], self.tpl_to_idx[b]
                ca, cb = tpl_cnt[a], tpl_cnt[b]
                if self.scoring == 'ppmi':
                    p_ab = c_ab / n_win
                    p_a = ca / n_win
                    p_b = cb / n_win
                    score_ab = math.log2(p_ab / (p_a * p_b))
                    score_ba = score_ab
                else:
                    score_ab = c_ab / max(1, ca)
                    score_ba = c_ab / max(1, cb)

                if score_ab > 0.0:
                    rows.append(ia)
                    cols.append(ib)
                    vals.append(float(score_ab))
                    nbrs[a].append((b, float(score_ab)))
                if score_ba > 0.0:
                    rows.append(ib)
                    cols.append(ia)
                    vals.append(float(score_ba))
                    nbrs[b].append((a, float(score_ba)))

        self.matrix = sparse.csr_matrix(
            (np.asarray(vals, dtype=np.float32), (rows, cols)),
            shape=(v, v),
            dtype=np.float32,
        )
        self.neighbors = {}
        for t in self.vocab:
            lst = nbrs.get(t, [])
            lst.sort(key=lambda x: (-x[1], x[0]))
            self.neighbors[t] = lst
        return self

    def get_neighbors(self, template: str, top_k: int = 30, min_score: float = 0.0
                      ) -> List[Tuple[str, float]]:
        """Return top-K co-occurring normal templates with positive PPMI/cond_prob."""
        lst = self.neighbors.get(template, [])
        if min_score > 0.0:
            lst = [(t, s) for t, s in lst if s >= min_score]
        return lst[:top_k]

    def get_contextual_candidates(
        self,
        query_template: str,
        context_templates: Sequence[Tuple[str, float]] = (),
        top_k_seen: int = 30,
        top_k_ctx: int = 5,
        top_k_per_ctx: int = 15,
        min_score: float = 0.0,
    ) -> Tuple[Dict[str, float], str]:
        """
        Design Decision D9 candidate selection & unseen-template contextual fallback.

        Returns:
            (candidate_scores_01, mode) where:
              - candidate_scores_01 maps candidate normal template -> normalized structural score in (0, 1]
              - mode in {'seen_ppmi', 'unseen_ctx_ppmi', 'full_kb_fallback'}
        """
        # Case 1: query template already exists in normal co-occurrence graph
        if query_template in self.tpl_to_idx:
            nbrs = self.get_neighbors(query_template, top_k=top_k_seen, min_score=min_score)
            if nbrs:
                max_s = max(s for _, s in nbrs) or 1.0
                cands = {query_template: 1.0}
                for t, s in nbrs:
                    cands[t] = max(cands.get(t, 0.0), float(s / max_s))
                return cands, 'seen_ppmi'

        # Case 2 (D9 Unseen Fallback): query template is unseen (or isolated) -> use window context C_q
        valid_ctx = [(str(t), float(w)) for t, w in context_templates if str(t) in self.tpl_to_idx and w > 0]
        if valid_ctx:
            valid_ctx.sort(key=lambda x: (-x[1], x[0]))
            top_ctx = valid_ctx[:top_k_ctx]
            max_w = max(w for _, w in top_ctx) or 1.0
            raw_scores: Dict[str, float] = {}
            for ctx_t, w in top_ctx:
                w_norm = w / max_w
                # Direct co-occurring normal templates in the same window are strong structural evidence
                raw_scores[ctx_t] = raw_scores.get(ctx_t, 0.0) + w_norm
                nbrs = self.get_neighbors(ctx_t, top_k=top_k_per_ctx, min_score=min_score)
                if nbrs:
                    max_s = max(s for _, s in nbrs) or 1.0
                    for nt, s in nbrs:
                        raw_scores[nt] = raw_scores.get(nt, 0.0) + 0.5 * w_norm * (s / max_s)
            if raw_scores:
                max_r = max(raw_scores.values()) or 1.0
                cands = {t: float(v / max_r) for t, v in raw_scores.items()}
                return cands, 'unseen_ctx_ppmi'

        # Case 3: Both query and its window context have no known KB templates -> fallback to full KB
        return {}, 'full_kb_fallback'

    def stats(self) -> Dict[str, float]:
        degs = [len(self.neighbors[t]) for t in self.vocab] if self.vocab else [0]
        return {
            'scoring': self.scoring,
            'n_windows': self.n_windows,
            'vocab_size': len(self.vocab),
            'nnz_directed_edges': int(self.matrix.nnz),
            'median_degree': float(np.median(degs)),
            'mean_degree': float(np.mean(degs)),
            'max_degree': int(max(degs)),
            'isolated_templates': int(sum(d == 0 for d in degs)),
        }

    def save(self, prefix: Path) -> None:
        prefix = Path(prefix)
        prefix.parent.mkdir(parents=True, exist_ok=True)
        sparse.save_npz(f"{prefix}.npz", self.matrix)
        meta = {
            'scoring': self.scoring,
            'min_cooccur': self.min_cooccur,
            'n_windows': self.n_windows,
            'vocab': self.vocab,
            'tpl_counts': self.tpl_counts.tolist(),
        }
        with open(f"{prefix}.json", 'w', encoding='utf-8') as f:
            json.dump(meta, f, ensure_ascii=False)

    @classmethod
    def load(cls, prefix: Path) -> 'CooccurrenceMatrix':
        prefix = Path(prefix)
        with open(f"{prefix}.json", 'r', encoding='utf-8') as f:
            meta = json.load(f)
        obj = cls(scoring=meta['scoring'], min_cooccur=meta['min_cooccur'])
        obj.n_windows = int(meta['n_windows'])
        obj.vocab = list(meta['vocab'])
        obj.tpl_to_idx = {t: i for i, t in enumerate(obj.vocab)}
        obj.tpl_counts = np.asarray(meta['tpl_counts'], dtype=np.int64)
        obj.matrix = sparse.load_npz(f"{prefix}.npz").tocsr()
        obj.neighbors = {}
        coo = obj.matrix.tocoo()
        nbrs: Dict[str, List[Tuple[str, float]]] = defaultdict(list)
        for r, c, v in zip(coo.row, coo.col, coo.data):
            nbrs[obj.vocab[int(r)]].append((obj.vocab[int(c)], float(v)))
        for t in obj.vocab:
            lst = nbrs.get(t, [])
            lst.sort(key=lambda x: (-x[1], x[0]))
            obj.neighbors[t] = lst
        return obj
