"""
LightAD baseline runner (Yu et al., ICSE 2024) on the unified splits.

Faithful to the original repo (LightAD/models/classifiers.py, main_hdfs.py,
models/match.py, main_super.py):
  1. Count-vector classifiers (HDFS & BGL unified baseline; all SUPERVISED):
       knn  : KNeighborsClassifier(n_neighbors=1), training vectors de-duplicated
              (first occurrence kept, like `drop_duplicate`), test predictions
              cached per unique vector (like `pre_dict`).
       dt   : DecisionTreeClassifier(random_state=seed)
       slfn : MLPClassifier(hidden_layer_sizes=(25,), random_state=seed)
     Features: raw Drain event-count vectors, no scaling, full train (normal+anom).

  2. Token-set `semantics_match` (BGL original LightAD method + ablation):
       - Preprocessing per LightAD/utils.py:189-199: split raw Content by space,
         remove tokens containing digits, keep tokens with >=1 alpha character
         (NO Drain parser).
       - Model per LightAD/models/match.py: exact-match lookup first, else 1-NN
         using Jaccard distance `1 - |A ∩ B| / |A ∪ B|`. Vectorized via sparse
         CSR matrix multiplication (no slow/unsafe `eval()`); fixes original
         tie-break bug (`vote_normal > vote_normal` -> `vote_normal > vote_abnormal`).
       - Trained strictly on lines in `train_line_range` (zero leakage), evaluated
         line-by-line on `val_line_range` / `test_line_range`, then aggregated to
         20s/10s windows per thesis decision D1 (`any` for y_pred, `max` for y_score).
       - Requires `BGL.log_structured.parquet` (auto-discovered in data_dir,
         /kaggle/input, or data/parsed/).

Additions required by the thesis protocol (ke_hoach_agent_executable.md, D1/D2, 2.3):
  - Unified splits hdfs_split.npz / bgl_split.npz (train/val/test).
  - D2: pick the variant with best mean F1 on `val` as the main LightAD
    representative on each dataset; report all variants.
  - Continuous y_score for PR-AUC (monotonic with hard predictions):
      knn             : d_normal / (d_normal + d_anomaly)
      dt / slfn       : predict_proba[:, 1]
      semantics_match : exact -> c_anom/(c_norm+c_anom); unseen -> d_n/(d_n+d_a)
  - Data contract outputs via common.io_contract.save_run.

Usage (CLI):
    python runners/run_lightad.py --dataset hdfs --data-dir data/splits --seeds 42 123
    python runners/run_lightad.py --dataset bgl --variants knn dt slfn semantics_match
    python runners/run_lightad.py --dataset bgl --smoke   # quick smoke test
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.neighbors import KNeighborsClassifier, NearestNeighbors
from sklearn.tree import DecisionTreeClassifier
from sklearn.neural_network import MLPClassifier

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common import evaluate, seeds  # noqa: E402
from common.profiler import measure_latency  # noqa: E402

try:
    from common.profiler import PeakMemoryMonitor
    import psutil  # noqa: F401
    HAS_MEM_MONITOR = True
except Exception:  # psutil missing
    HAS_MEM_MONITOR = False

COUNT_VARIANTS = ('knn', 'dt', 'slfn')
ALL_VARIANTS = ('knn', 'dt', 'slfn', 'semantics_match')
DEFAULT_SEEDS = (42, 123, 456, 789, 2024)


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------
def load_dataset(dataset: str, data_dir: str) -> Tuple[Dict[str, np.ndarray], Dict[str, Any]]:
    data_dir = Path(data_dir)
    npz = np.load(data_dir / f'{dataset}_split.npz', allow_pickle=True)
    data = {k: npz[k] for k in npz.files}
    with open(data_dir / f'{dataset}_meta.json', 'r', encoding='utf-8') as f:
        meta = json.load(f)
    return data, meta


def infer_n_features(data: Dict[str, np.ndarray], meta: Dict[str, Any]) -> int:
    """Feature dim = max(meta num_templates, max template ID in any split + 1).

    Guards against stale meta (BGL split created with duplicated EventIds had
    IDs up to 2382 while meta said 1820).
    """
    max_id = max(int(np.max(s)) for k in ('train_seqs', 'val_seqs', 'test_seqs')
                 for s in data[k] if len(s) > 0)
    n_feat = max(int(meta.get('num_templates', 0)), max_id + 1)
    if n_feat != meta.get('num_templates'):
        print(f"⚠️  meta num_templates={meta.get('num_templates')} but max template ID={max_id}"
              f" -> using n_features={n_feat}")
    return n_feat


def count_vectors(seqs, n_feat: int) -> np.ndarray:
    """Event-count matrix (n_samples, n_feat), float32 raw counts."""
    lengths = np.fromiter((len(s) for s in seqs), dtype=np.int64, count=len(seqs))
    rows = np.repeat(np.arange(len(seqs)), lengths)
    cols = np.concatenate([np.asarray(s, dtype=np.int64) for s in seqs if len(s) > 0]) \
        if lengths.sum() > 0 else np.zeros(0, dtype=np.int64)
    X = np.zeros((len(seqs), n_feat), dtype=np.float32)
    np.add.at(X, (rows, cols), 1.0)
    return X


def find_bgl_parquet(data_dir: str, explicit_path: Optional[str] = None) -> Optional[Path]:
    """Locate BGL.log_structured.parquet in explicit path, data_dir, /kaggle/input, or repo."""
    candidates: List[Path] = []
    if explicit_path:
        candidates.append(Path(explicit_path))
    d = Path(data_dir)
    candidates.extend([
        d / 'BGL.log_structured.parquet',
        d.parent / 'parsed' / 'BGL.log_structured.parquet',
        ROOT / 'data' / 'parsed' / 'BGL.log_structured.parquet',
    ])
    for c in candidates:
        if c.is_file():
            return c
    if os.path.exists('/kaggle/input'):
        for root, _, files in os.walk('/kaggle/input'):
            if 'BGL.log_structured.parquet' in files:
                return Path(root) / 'BGL.log_structured.parquet'
    return None


# ---------------------------------------------------------------------------
# Count-vector model (KNN / DT / SLFN)
# ---------------------------------------------------------------------------
class LightADModel:
    """One LightAD count-vector classifier (knn / dt / slfn) with predict + score."""

    def __init__(self, variant: str, seed: int):
        if variant not in COUNT_VARIANTS:
            raise ValueError(f'variant must be one of {COUNT_VARIANTS}')
        self.variant = variant
        self.seed = seed
        self.clf = None
        self._nn_normal: Optional[NearestNeighbors] = None
        self._nn_anom: Optional[NearestNeighbors] = None

    @property
    def hyperparams(self) -> Dict[str, Any]:
        if self.variant == 'knn':
            return {'n_neighbors': 1, 'dedup_train': True, 'metric': 'euclidean'}
        if self.variant == 'dt':
            return {'criterion': 'gini', 'random_state': self.seed}
        return {'hidden_layer_sizes': [25], 'random_state': self.seed}

    def fit(self, X: np.ndarray, y: np.ndarray) -> 'LightADModel':
        y = np.asarray(y, dtype=np.int64)
        if self.variant == 'knn':
            # drop_duplicate(): keep first occurrence of each vector (and its label)
            _, first_idx = np.unique(X, axis=0, return_index=True)
            first_idx = np.sort(first_idx)
            Xu, yu = X[first_idx], y[first_idx]
            algo = 'auto' if X.shape[1] <= 64 else 'brute'
            self.clf = KNeighborsClassifier(n_neighbors=1, algorithm=algo).fit(Xu, yu)
            self._nn_normal = NearestNeighbors(n_neighbors=1, algorithm=algo).fit(Xu[yu == 0])
            if (yu == 1).any():
                self._nn_anom = NearestNeighbors(n_neighbors=1, algorithm=algo).fit(Xu[yu == 1])
            self.n_train_unique = int(len(first_idx))
        elif self.variant == 'dt':
            self.clf = DecisionTreeClassifier(random_state=self.seed).fit(X, y)
        else:
            self.clf = MLPClassifier(hidden_layer_sizes=(25,), random_state=self.seed).fit(X, y)
        return self

    def _predict_unique(self, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        y_pred = self.clf.predict(X).astype(np.int8)
        if self.variant == 'knn':
            d_n = self._nn_normal.kneighbors(X, return_distance=True)[0][:, 0]
            if self._nn_anom is not None:
                d_a = self._nn_anom.kneighbors(X, return_distance=True)[0][:, 0]
            else:
                d_a = np.full_like(d_n, np.inf)
            denom = d_n + d_a
            score = np.where(denom > 0, d_n / np.where(denom > 0, denom, 1.0), 0.5)
        else:
            proba = self.clf.predict_proba(X)
            classes = list(self.clf.classes_)
            score = proba[:, classes.index(1)] if 1 in classes else np.zeros(len(X))
        return y_pred, score.astype(np.float32)

    def predict(self, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Predict with per-unique-vector caching (same as original pre_dict cache)."""
        Xu, inv = np.unique(X, axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        y_u, s_u = self._predict_unique(Xu)
        return y_u[inv], s_u[inv]


# ---------------------------------------------------------------------------
# Token-set semantics_match model (original LightAD for BGL / supercomputers)
# ---------------------------------------------------------------------------
def tokenize_lightad(text: str) -> Tuple[str, ...]:
    """LightAD/utils.py:189-199: split by space, drop tokens with digits, require alpha."""
    out = set()
    for tok in str(text).split(' '):
        has_digit = False
        has_alpha = False
        for ch in tok:
            if ch.isdigit():
                has_digit = True
                break
            if ch.isalpha():
                has_alpha = True
        if not has_digit and has_alpha:
            out.add(tok)
    return tuple(sorted(out))


def _levenshtein_tokens(a: Tuple[str, ...], b: Tuple[str, ...]) -> int:
    """Levenshtein distance on token sequences (used only on rare Jaccard ties)."""
    if len(a) < len(b):
        a, b = b, a
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i]
        for j, cb in enumerate(b, 1):
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = curr
    return prev[-1]


class SemanticsMatchModel:
    """Vectorized LightAD semantics_match (Jaccard 1-NN on digit-stripped token sets).

    Replaces the original Python `eval()` loop in LightAD/models/match.py with
    sparse binary CSR matrix multiplication:
      intersection = A @ B.T
      union        = |A| + |B| - intersection
      jaccard_dist = 1 - intersection / union
    Also fixes the tie-break typo in LightAD/models/match.py:86
    (`vote_normal > vote_normal` -> `vote_normal > vote_abnormal`).
    """

    def __init__(self, sample_ratio: float = 1.0, seed: int = 42):
        self.sample_ratio = float(sample_ratio)
        self.seed = int(seed)
        self._word_to_id: Dict[str, int] = {}
        self._normal_counts: Dict[Tuple[str, ...], int] = {}
        self._anom_counts: Dict[Tuple[str, ...], int] = {}
        self._normal_toks: List[Tuple[str, ...]] = []
        self._anom_toks: List[Tuple[str, ...]] = []
        self._M_norm: Optional[csr_matrix] = None
        self._M_anom: Optional[csr_matrix] = None
        self._sz_norm: Optional[np.ndarray] = None
        self._sz_anom: Optional[np.ndarray] = None

    @property
    def hyperparams(self) -> Dict[str, Any]:
        return {
            'distance': 'jaccard',
            'n_neighbors': 1,
            'preprocessing': 'lightad_strip_digits_alpha',
            'train_sample_ratio': self.sample_ratio,
            'n_train_unique_normal': len(self._normal_toks),
            'n_train_unique_abnormal': len(self._anom_toks),
            'random_state': self.seed,
        }

    def _encode_csr(self, tok_sets: Sequence[Tuple[str, ...]], grow_vocab: bool) -> Tuple[csr_matrix, np.ndarray]:
        rows, cols = [], []
        sizes = np.empty(len(tok_sets), dtype=np.float32)
        vocab = self._word_to_id
        for i, ts in enumerate(tok_sets):
            sizes[i] = float(len(ts))
            for w in ts:
                wid = vocab.get(w)
                if wid is None:
                    if not grow_vocab:
                        continue  # OOV token still contributes to |query| via sizes[i]!
                    wid = len(vocab)
                    vocab[w] = wid
                rows.append(i)
                cols.append(wid)
        mat = csr_matrix(
            (np.ones(len(rows), dtype=np.float32), (rows, cols)),
            shape=(len(tok_sets), max(len(vocab), 1)),
        )
        return mat, sizes

    def fit(self, train_tids: np.ndarray, train_y: np.ndarray, tok_table: Sequence[Tuple[str, ...]]) -> 'SemanticsMatchModel':
        """Build training database from integer token-set IDs and binary line labels."""
        train_tids = np.asarray(train_tids, dtype=np.int32)
        train_y = np.asarray(train_y, dtype=np.int8)
        if 0.0 < self.sample_ratio < 1.0:
            rng = np.random.default_rng(self.seed)
            k = max(1, int(len(train_tids) * self.sample_ratio))
            pick = rng.choice(len(train_tids), size=k, replace=False)
            train_tids, train_y = train_tids[pick], train_y[pick]

        n_tot = len(tok_table)
        cnt_n = np.bincount(train_tids[train_y == 0], minlength=n_tot)
        cnt_a = np.bincount(train_tids[train_y == 1], minlength=n_tot)

        self._word_to_id = {}
        self._normal_counts = {tok_table[i]: int(cnt_n[i]) for i in np.flatnonzero(cnt_n > 0)}
        self._anom_counts = {tok_table[i]: int(cnt_a[i]) for i in np.flatnonzero(cnt_a > 0)}
        self._normal_toks = list(self._normal_counts.keys())
        self._anom_toks = list(self._anom_counts.keys())

        # Build shared vocab across normal + abnormal training token-sets first
        for ts in self._normal_toks:
            for w in ts:
                if w not in self._word_to_id:
                    self._word_to_id[w] = len(self._word_to_id)
        for ts in self._anom_toks:
            for w in ts:
                if w not in self._word_to_id:
                    self._word_to_id[w] = len(self._word_to_id)

        self._M_norm, self._sz_norm = self._encode_csr(self._normal_toks, grow_vocab=False)
        self._M_anom, self._sz_anom = self._encode_csr(self._anom_toks, grow_vocab=False)
        return self

    def predict_unique_tokens(self, unique_toks: Sequence[Tuple[str, ...]]) -> Tuple[np.ndarray, np.ndarray]:
        """Predict (y_pred, y_score) for a list of unique token-set tuples."""
        nq = len(unique_toks)
        y_pred = np.zeros(nq, dtype=np.int8)
        y_score = np.zeros(nq, dtype=np.float32)

        unseen_idx = []
        unseen_toks = []
        for i, ts in enumerate(unique_toks):
            cn = self._normal_counts.get(ts, 0)
            ca = self._anom_counts.get(ts, 0)
            if cn + ca > 0:
                # Exact match in training DB (same tie rule as LightAD match.py:116-124)
                y_pred[i] = 0 if cn > ca else 1
                y_score[i] = ca / (cn + ca)
            else:
                unseen_idx.append(i)
                unseen_toks.append(ts)

        if unseen_toks:
            Q, sz_q = self._encode_csr(unseen_toks, grow_vocab=False)
            # Distance to normal training DB
            if len(self._normal_toks) > 0:
                I_n = (Q @ self._M_norm.T).toarray()
                U_n = sz_q[:, None] + self._sz_norm[None, :] - I_n
                D_n = np.where(U_n > 0, 1.0 - I_n / np.where(U_n > 0, U_n, 1.0), 0.0)
                min_dn = D_n.min(axis=1)
            else:
                D_n = None
                min_dn = np.full(len(unseen_toks), np.inf, dtype=np.float32)

            # Distance to abnormal training DB
            if len(self._anom_toks) > 0:
                I_a = (Q @ self._M_anom.T).toarray()
                U_a = sz_q[:, None] + self._sz_anom[None, :] - I_a
                D_a = np.where(U_a > 0, 1.0 - I_a / np.where(U_a > 0, U_a, 1.0), 0.0)
                min_da = D_a.min(axis=1)
            else:
                D_a = None
                min_da = np.full(len(unseen_toks), np.inf, dtype=np.float32)

            for k, orig_i in enumerate(unseen_idx):
                dn, da = float(min_dn[k]), float(min_da[k])
                denom = dn + da
                y_score[orig_i] = (dn / denom) if denom > 0 else 0.5
                if da < dn - 1e-7:
                    y_pred[orig_i] = 1
                elif dn < da - 1e-7:
                    y_pred[orig_i] = 0
                else:
                    # Exact Jaccard tie: vote count of tied neighbours, then Levenshtein
                    tied_n = np.flatnonzero(np.abs(D_n[k] - dn) <= 1e-7) if D_n is not None else np.array([], dtype=int)
                    tied_a = np.flatnonzero(np.abs(D_a[k] - da) <= 1e-7) if D_a is not None else np.array([], dtype=int)
                    if len(tied_n) > len(tied_a):
                        y_pred[orig_i] = 0
                    elif len(tied_a) > len(tied_n):
                        y_pred[orig_i] = 1
                    else:
                        q_tok = unseen_toks[k]
                        best_n = min((_levenshtein_tokens(self._normal_toks[j], q_tok) for j in tied_n), default=10**9)
                        best_a = min((_levenshtein_tokens(self._anom_toks[j], q_tok) for j in tied_a), default=10**9)
                        y_pred[orig_i] = 0 if best_n < best_a else 1

        return y_pred, y_score

    def predict(self, tids: np.ndarray, tok_table: Sequence[Tuple[str, ...]]) -> Tuple[np.ndarray, np.ndarray]:
        """Predict (y_pred, y_score) for a line array of token-set IDs (cached per unique ID)."""
        u_tids, inv = np.unique(tids, return_inverse=True)
        u_toks = [tok_table[int(t)] for t in u_tids]
        yp_u, ys_u = self.predict_unique_tokens(u_toks)
        return yp_u[inv], ys_u[inv]


def _prepare_bgl_lines(parquet_path: Path, data: Dict[str, np.ndarray]) -> Dict[str, Any]:
    """Load BGL lines aligned with exact *_line_ids in bgl_split.npz and tokenize with LightAD."""
    t0 = time.perf_counter()
    df = pd.read_parquet(parquet_path, columns=['LineId', 'Content', 'BinaryLabel'])
    n = len(df)

    # Deduplicate raw Content strings before tokenizing (4.7M -> ~358k -> ~642 unique token-sets)
    uniq_c, inv_c = np.unique(df['Content'].astype(str).to_numpy(), return_inverse=True)
    tok_map: Dict[Tuple[str, ...], int] = {}
    tok_table: List[Tuple[str, ...]] = []
    c_to_tid = np.empty(len(uniq_c), dtype=np.int32)
    for i, c in enumerate(uniq_c):
        ts = tokenize_lightad(c)
        tid = tok_map.get(ts)
        if tid is None:
            tid = len(tok_table)
            tok_map[ts] = tid
            tok_table.append(ts)
        c_to_tid[i] = tid

    line_tid = c_to_tid[inv_c]
    line_y = df['BinaryLabel'].to_numpy(dtype=np.int8)
    line_id = df['LineId'].to_numpy(dtype=np.int64)

    max_lid = int(line_id.max())
    lid_to_pos = np.full(max_lid + 1, -1, dtype=np.int64)
    lid_to_pos[line_id] = np.arange(n, dtype=np.int64)

    # Derive exact split row positions from frozen *_line_ids (immune to sort tie-break drift)
    split_pos = {}
    for sp in ('train', 'val', 'test'):
        u_lids = np.unique(np.concatenate([np.asarray(x, dtype=np.int64) for x in data[f'{sp}_line_ids']]))
        pos = lid_to_pos[u_lids]
        assert (pos >= 0).all(), f"Some {sp}_line_ids missing from parquet"
        split_pos[sp] = pos

    prep_sec = time.perf_counter() - t0
    print(f"  [semantics_match] loaded {n:,} BGL lines -> {len(tok_table):,} unique token-sets "
          f"(prep {prep_sec:.1f}s)")
    return {
        'line_tid': line_tid, 'line_y': line_y, 'line_id': line_id,
        'lid_to_pos': lid_to_pos, 'tok_table': tok_table, 'prep_sec': prep_sec,
        'split_pos': split_pos,
    }


def _aggregate_windows_fast(win_line_ids, lid_to_pos: np.ndarray,
                            full_line_pred: np.ndarray, full_line_score: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """D1 aggregation (any pred, max score) — equivalent to common.evaluate.aggregate_line_to_unit."""
    n_win = len(win_line_ids)
    y_pred = np.zeros(n_win, dtype=np.int8)
    y_score = np.zeros(n_win, dtype=np.float32)
    for i, lids in enumerate(win_line_ids):
        if len(lids) == 0:
            continue
        pos = lid_to_pos[lids]
        y_pred[i] = int(full_line_pred[pos].max())
        y_score[i] = float(full_line_score[pos].max())
    return y_pred, y_score


def run_semantics_match_one(
    seed: int, bgl_lines: Dict[str, Any], data: Dict[str, np.ndarray],
    idxs: Dict[str, np.ndarray], ys: Dict[str, np.ndarray],
    sample_ratio: float = 1.0,
) -> Dict[str, Any]:
    """Run one seed of LightAD semantics_match on BGL and aggregate line -> 20s/10s windows."""
    seeds.set_seed(seed)
    model = SemanticsMatchModel(sample_ratio=sample_ratio, seed=seed)
    tr_pos = bgl_lines['split_pos']['train']
    tok_table = bgl_lines['tok_table']
    n_all = len(bgl_lines['line_tid'])

    mon = PeakMemoryMonitor(poll_interval=0.1) if HAS_MEM_MONITOR else None
    if mon:
        mon.start()

    t0 = time.perf_counter()
    model.fit(bgl_lines['line_tid'][tr_pos], bgl_lines['line_y'][tr_pos], tok_table)
    train_time = time.perf_counter() - t0

    out: Dict[str, Any] = {
        'variant': 'semantics_match', 'seed': seed, 'train_time_sec': train_time,
        'hyperparams': model.hyperparams, 'line_metrics': {},
    }

    for split in ('val', 'test'):
        sp_pos = bgl_lines['split_pos'][split]
        win_lids = data[f'{split}_line_ids'][idxs[split]]
        t0 = time.perf_counter()
        lp, ls = model.predict(bgl_lines['line_tid'][sp_pos], tok_table)
        full_p = np.zeros(n_all, dtype=np.int8)
        full_s = np.zeros(n_all, dtype=np.float32)
        full_p[sp_pos] = lp
        full_s[sp_pos] = ls
        y_pred_w, y_score_w = _aggregate_windows_fast(
            win_lids, bgl_lines['lid_to_pos'], full_p, full_s
        )
        infer = time.perf_counter() - t0
        out['line_metrics'][split] = evaluate.compute_metrics(bgl_lines['line_y'][sp_pos], lp, ls)
        out[split] = {
            'metrics': evaluate.compute_metrics(ys[split], y_pred_w, y_score_w),
            'y_pred': y_pred_w, 'y_score': y_score_w,
            'infer_total_sec': infer,
            'throughput_sps': len(y_pred_w) / infer if infer > 0 else 0.0,
        }

    if mon:
        mon.stop()
    out['peak_ram_mb'] = float(mon.peak_ram_mb) if mon else None

    # Single-window latency (10 warmup + 100 measured) on test windows
    test_win_lids = data['test_line_ids'][idxs['test']]
    n_lat = min(110, len(test_win_lids))
    if n_lat >= 20:
        n_w, n_m = 10, n_lat - 10
        sample_tids = [bgl_lines['line_tid'][bgl_lines['lid_to_pos'][test_win_lids[i]]]
                       for i in range(n_lat)]
        lat = measure_latency(lambda tids: model.predict(tids, tok_table),
                              sample_tids, n_warmup=n_w, n_measure=n_m, use_cuda=False)
    else:
        lat = {'mean_ms': None, 'p95_ms': None, 'n_warmup': 0, 'n_measured': 0}
    out['latency'] = lat
    return out


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def git_commit() -> str:
    try:
        return subprocess.check_output(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT,
                                       stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return 'unknown'


def env_info() -> Tuple[Dict[str, Any], Dict[str, Any]]:
    import sklearn
    import scipy
    hardware = {'platform': platform.platform(), 'processor': platform.processor(),
                'cpu_count': os.cpu_count(), 'gpu': None}
    versions = {'python': sys.version.split()[0], 'numpy': np.__version__,
                'pandas': pd.__version__, 'sklearn': sklearn.__version__,
                'scipy': scipy.__version__}
    return hardware, versions


def unit_ids(data: Dict[str, np.ndarray], split: str) -> np.ndarray:
    for key in (f'{split}_block_ids', f'{split}_win_ids'):
        if key in data:
            return data[key]
    return np.arange(len(data[f'{split}_y']))


def _subsample(X, y, n, seed):
    """Random subsample for smoke tests."""
    if n is None or len(y) <= n:
        return X, y, np.arange(len(y))
    rng = np.random.default_rng(seed)
    idx = np.sort(rng.choice(len(y), n, replace=False))
    return X[idx], y[idx], idx


# ---------------------------------------------------------------------------
# Experiment runner
# ---------------------------------------------------------------------------
def run_one(variant: str, seed: int, feats: Dict[str, np.ndarray], ys: Dict[str, np.ndarray],
            ) -> Dict[str, Any]:
    seeds.set_seed(seed)
    model = LightADModel(variant, seed)

    mon = PeakMemoryMonitor(poll_interval=0.1) if HAS_MEM_MONITOR else None
    if mon:
        mon.start()
    t0 = time.perf_counter()
    model.fit(feats['train'], ys['train'])
    train_time = time.perf_counter() - t0

    out = {'variant': variant, 'seed': seed, 'train_time_sec': train_time,
           'hyperparams': model.hyperparams}
    for split in ('val', 'test'):
        t0 = time.perf_counter()
        y_pred, y_score = model.predict(feats[split])
        infer = time.perf_counter() - t0
        out[split] = {
            'metrics': evaluate.compute_metrics(ys[split], y_pred, y_score),
            'y_pred': y_pred, 'y_score': y_score,
            'infer_total_sec': infer,
            'throughput_sps': len(y_pred) / infer if infer > 0 else 0.0,
        }
    if mon:
        mon.stop()
    out['peak_ram_mb'] = float(mon.peak_ram_mb) if mon else None

    Xt = feats['test']
    n_lat = min(110, len(Xt))
    if n_lat >= 20:
        n_w, n_m = 10, n_lat - 10
        lat = measure_latency(lambda x: model._predict_unique(x[None, :]),
                              [Xt[i] for i in range(n_lat)], n_warmup=n_w, n_measure=n_m,
                              use_cuda=False)
    else:
        lat = {'mean_ms': None, 'p95_ms': None, 'n_warmup': 0, 'n_measured': 0}
    out['latency'] = lat
    return out


def run_dataset(dataset: str, data_dir: str, seeds_list=DEFAULT_SEEDS, variants=COUNT_VARIANTS,
                out_dir: Optional[str] = 'runs/lightad', smoke: bool = False,
                smoke_n: int = 20000, save_predictions: bool = True,
                bgl_parquet: Optional[str] = None, sm_sample_ratio: float = 1.0) -> pd.DataFrame:
    """Run requested variants x seeds on one dataset. Returns a long DataFrame of results."""
    variants = list(variants)
    # semantics_match is only applicable to message-wise BGL logs
    if dataset != 'bgl' and 'semantics_match' in variants:
        print(f"ℹ️  Skipping 'semantics_match' on {dataset.upper()} (message-wise supercomputer logs only)")
        variants = [v for v in variants if v != 'semantics_match']

    print(f"\n{'=' * 70}\nLightAD on {dataset.upper()}  (variants={variants}, seeds={list(seeds_list)})"
          f"{'  [SMOKE]' if smoke else ''}\n{'=' * 70}")
    data, meta = load_dataset(dataset, data_dir)
    n_feat = infer_n_features(data, meta)

    need_count = any(v in COUNT_VARIANTS for v in variants)
    feats, ys, idxs = {}, {}, {}
    for split in ('train', 'val', 'test'):
        y = np.asarray(data[f'{split}_y'], dtype=np.int8)
        n_lim = (smoke_n if split == 'train' else smoke_n // 4) if smoke else None
        if need_count:
            X = count_vectors(data[f'{split}_seqs'], n_feat)
            X, y, idx = _subsample(X, y, n_lim, seed=0)
            feats[split] = X
            print(f"  {split:5s}: {X.shape[0]:>8,} units x {X.shape[1]} feats | "
                  f"anomaly={y.mean():.2%} | unique vectors={len(np.unique(X, axis=0)):,}")
        else:
            dummy = np.empty((len(y), 0), dtype=np.float32)
            _, y, idx = _subsample(dummy, y, n_lim, seed=0)
            print(f"  {split:5s}: {len(y):>8,} units | anomaly={y.mean():.2%}")
        ys[split], idxs[split] = y, idx

    # Prepare BGL raw line data if semantics_match requested
    bgl_lines = None
    if 'semantics_match' in variants:
        pq = find_bgl_parquet(data_dir, bgl_parquet)
        if pq is None:
            print("⚠️  BGL.log_structured.parquet not found -> skipping 'semantics_match'. "
                  "Upload BGL.log_structured.parquet to Kaggle (or pass --bgl-parquet) to enable it.")
            variants = [v for v in variants if v != 'semantics_match']
        else:
            print(f"  [semantics_match] parquet: {pq}")
            bgl_lines = _prepare_bgl_lines(pq, data)

    # Test-access log (data contract)
    try:
        from common.io_contract import log_test_access
        log_test_access(dataset, 'test', 'run_lightad.py', log_file=str(Path(out_dir or 'runs') / 'test_access.log'))
    except Exception as e:
        print(f"  (test access log skipped: {e})")

    hardware, versions = env_info()
    commit = git_commit()
    rows = []
    for variant in variants:
        for seed in seeds_list:
            if variant == 'semantics_match':
                ratio = min(sm_sample_ratio, 0.2) if smoke and sm_sample_ratio == 1.0 else sm_sample_ratio
                r = run_semantics_match_one(seed, bgl_lines, data, idxs, ys, sample_ratio=ratio)
            else:
                r = run_one(variant, seed, feats, ys)
            mv, mt = r['val']['metrics'], r['test']['metrics']
            pr_s = 'None' if mt['pr_auc'] is None else f"{mt['pr_auc']:.4f}"
            print(f"  [{variant:15s} seed={seed:<4d}] val F1={mv['f1']:.4f} | test P={mt['precision']:.4f} "
                  f"R={mt['recall']:.4f} F1={mt['f1']:.4f} PR-AUC={pr_s} "
                  f"| train {r['train_time_sec']:.2f}s infer {r['test']['infer_total_sec']:.2f}s")
            rows.append({
                'dataset': dataset, 'variant': variant, 'seed': seed,
                **{f'val_{k}': mv[k] for k in ('precision', 'recall', 'f1', 'pr_auc', 'fpr')},
                **{f'test_{k}': mt[k] for k in ('precision', 'recall', 'f1', 'pr_auc', 'fpr', 'tp', 'fp', 'tn', 'fn')},
                'train_time_sec': r['train_time_sec'],
                'infer_total_sec': r['test']['infer_total_sec'],
                'throughput_sps': r['test']['throughput_sps'],
                'latency_mean_ms': r['latency']['mean_ms'],
                'latency_p95_ms': r['latency']['p95_ms'],
                'peak_ram_mb': r['peak_ram_mb'],
            })
            if out_dir and save_predictions:
                _save(out_dir, dataset, r, data, idxs, ys, n_feat, meta, hardware, versions, commit, smoke)

    df = pd.DataFrame(rows)
    _print_summary(df, dataset)
    return df


def _save(out_dir, dataset, r, data, idxs, ys, n_feat, meta, hardware, versions, commit, smoke):
    from common.io_contract import save_run
    is_sm = r['variant'] == 'semantics_match'
    for split in ('val', 'test'):
        res = r[split]
        pred_df = pd.DataFrame({
            'unit_id': unit_ids(data, split)[idxs[split]],
            'y_true': ys[split].astype(np.int64),
            'y_pred': res['y_pred'].astype(np.int64),
            'y_score': res['y_score'].astype(np.float64),
        })
        cost = {
            'train_time_sec': r['train_time_sec'], 'infer_total_sec': res['infer_total_sec'],
            'throughput_sps': res['throughput_sps'],
            'latency_mean_ms': r['latency']['mean_ms'], 'latency_p95_ms': r['latency']['p95_ms'],
            'latency_n_warmup': r['latency']['n_warmup'], 'latency_n_measured': r['latency']['n_measured'],
            'peak_vram_mb': 0.0, 'peak_ram_mb': r['peak_ram_mb'], 'poll_interval_sec': 0.1,
            'api_prompt_tokens': 0, 'api_completion_tokens': 0, 'api_calls': 0,
            'api_latency_mean_ms': 0.0, 'api_cost_usd': 0.0,
        }
        hp = dict(r['hyperparams'])
        if not is_sm:
            hp.update({'n_features': n_feat, 'feature': 'event_count_raw'})
        else:
            hp['aggregation'] = 'D1_any_pred_max_score'
            hp['line_level_metrics'] = r['line_metrics'][split]
        run_meta = {
            'method': 'lightad', 'dataset': dataset, 'variant': r['variant'], 'split': split,
            'seed': r['seed'], 'git_commit': commit, 'hardware': hardware, 'versions': versions,
            'hyperparams': hp,
            'timestamp_utc': datetime.now(timezone.utc).isoformat(),
            'smoke': smoke, 'split_sha256': meta.get('sha256_npz'),
        }
        sub = 'smoke' if smoke else split
        run_dir = Path(out_dir) / dataset / r['variant'] / sub / f"seed{r['seed']}"
        if smoke:
            run_dir = run_dir / split
        try:
            save_run(str(run_dir), pred_df, res['metrics'], cost, run_meta)
        except Exception as e:
            print(f"  (save_run failed for {run_dir}: {e})")


def select_best_variant(df: pd.DataFrame) -> str:
    """D2: variant with the highest mean F1 on val (test is NOT used)."""
    return df.groupby('variant')['val_f1'].mean().idxmax()


def _print_summary(df: pd.DataFrame, dataset: str) -> None:
    agg = df.groupby('variant').agg(
        val_f1=('val_f1', 'mean'), test_p=('test_precision', 'mean'),
        test_r=('test_recall', 'mean'), test_f1=('test_f1', 'mean'),
        test_f1_std=('test_f1', 'std'), test_pr_auc=('test_pr_auc', 'mean'),
        train_s=('train_time_sec', 'mean'), infer_s=('infer_total_sec', 'mean'))
    print(f"\n--- {dataset.upper()} summary (mean over seeds) ---")
    print(agg.round(4).to_string())
    best = select_best_variant(df)
    print(f"✅ D2 main LightAD variant on {dataset.upper()} (best val F1): {best}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dataset', choices=['hdfs', 'bgl'], required=True)
    ap.add_argument('--data-dir', default='data/splits')
    ap.add_argument('--seeds', type=int, nargs='+', default=list(DEFAULT_SEEDS))
    ap.add_argument('--variants', nargs='+', default=None, choices=list(ALL_VARIANTS),
                    help='default: knn dt slfn on hdfs; knn dt slfn semantics_match on bgl')
    ap.add_argument('--out-dir', default='runs/lightad')
    ap.add_argument('--bgl-parquet', default=None, help='path to BGL.log_structured.parquet')
    ap.add_argument('--sm-sample-ratio', type=float, default=1.0,
                    help='train line sample ratio for semantics_match (1.0=full, 0.1=original main_super.py)')
    ap.add_argument('--smoke', action='store_true', help='subsample train=20k, val/test=5k')
    ap.add_argument('--no-save', action='store_true')
    args = ap.parse_args()
    variants = args.variants or (list(ALL_VARIANTS) if args.dataset == 'bgl' else list(COUNT_VARIANTS))
    df = run_dataset(args.dataset, args.data_dir, args.seeds, variants,
                     out_dir=args.out_dir, smoke=args.smoke, save_predictions=not args.no_save,
                     bgl_parquet=args.bgl_parquet, sm_sample_ratio=args.sm_sample_ratio)
    Path(args.out_dir).mkdir(parents=True, exist_ok=True)
    tag = 'smoke' if args.smoke else 'full'
    df.to_csv(Path(args.out_dir) / f'summary_{args.dataset}_{tag}.csv', index=False)


if __name__ == '__main__':
    main()
