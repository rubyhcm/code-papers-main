"""
LightAD baseline runner (Yu et al., ICSE 2024) on the unified splits.

Faithful to the original repo (LightAD/models/classifiers.py, main_hdfs.py):
  - Features: event-count vectors (one column per template ID), raw counts, no scaling.
  - Classifiers (all SUPERVISED, use y_train):
      knn  : KNeighborsClassifier(n_neighbors=1), training vectors de-duplicated
             (first occurrence kept, like `drop_duplicate`), test predictions cached
             per unique vector (like `pre_dict`).
      dt   : DecisionTreeClassifier(random_state=seed)
      slfn : MLPClassifier(hidden_layer_sizes=(25,), random_state=seed)
  - Train on full `train` (normal + anomalous), no threshold tuning (hard predictions).

Additions required by the thesis protocol (ke_hoach_agent_executable.md, D1/D2, 2.3):
  - Unified splits hdfs_split.npz / bgl_split.npz (train/val/test).
  - D2: run all 3 classifiers, pick the variant with best mean F1 on `val` as the
    main LightAD representative; report all 3.
  - Continuous y_score for PR-AUC (does not change predictions):
      knn  : d_normal / (d_normal + d_anomaly)  (nearest-neighbour distances)
      dt   : predict_proba[:, 1]
      slfn : predict_proba[:, 1]
  - Data contract outputs via common.io_contract.save_run.

Deviation (documented): BGL in the original repo uses `semantics_match` (token-set
Jaccard 1-NN, main_super.py). Here BGL uses the same count-vector baseline; the
semantics_match variant is kept for the ablation study.

Usage (CLI):
    python runners/run_lightad.py --dataset hdfs --data-dir data/splits --seeds 42 123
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
from typing import Dict, Any, List, Optional, Tuple

import numpy as np
import pandas as pd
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

VARIANTS = ('knn', 'dt', 'slfn')
DEFAULT_SEEDS = (42, 123, 456, 789, 2024)


# ---------------------------------------------------------------------------
# Data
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


# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------
class LightADModel:
    """One LightAD classifier (knn / dt / slfn) with predict + anomaly score."""

    def __init__(self, variant: str, seed: int):
        if variant not in VARIANTS:
            raise ValueError(f'variant must be one of {VARIANTS}')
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
            # nearest-neighbour distance to each class, only for the continuous score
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
    """Stratified-ish random subsample for smoke tests (keeps both classes)."""
    if n is None or len(y) <= n:
        return X, y, np.arange(len(y))
    rng = np.random.default_rng(seed)
    idx = np.sort(rng.choice(len(y), n, replace=False))
    return X[idx], y[idx], idx


# ---------------------------------------------------------------------------
# Experiment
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

    # single-sample latency (10 warmup + 100 measured) on test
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


def run_dataset(dataset: str, data_dir: str, seeds_list=DEFAULT_SEEDS, variants=VARIANTS,
                out_dir: Optional[str] = 'runs/lightad', smoke: bool = False,
                smoke_n: int = 20000, save_predictions: bool = True) -> pd.DataFrame:
    """Run all variants x seeds on one dataset. Returns a long DataFrame of results."""
    print(f"\n{'=' * 70}\nLightAD on {dataset.upper()}  (variants={list(variants)}, seeds={list(seeds_list)})"
          f"{'  [SMOKE]' if smoke else ''}\n{'=' * 70}")
    data, meta = load_dataset(dataset, data_dir)
    n_feat = infer_n_features(data, meta)

    feats, ys, idxs = {}, {}, {}
    for split in ('train', 'val', 'test'):
        X = count_vectors(data[f'{split}_seqs'], n_feat)
        y = np.asarray(data[f'{split}_y'], dtype=np.int8)
        if smoke:
            X, y, idx = _subsample(X, y, smoke_n if split == 'train' else smoke_n // 4, seed=0)
        else:
            idx = np.arange(len(y))
        feats[split], ys[split], idxs[split] = X, y, idx
        print(f"  {split:5s}: {X.shape[0]:>8,} units x {X.shape[1]} feats | "
              f"anomaly={y.mean():.2%} | unique vectors={len(np.unique(X, axis=0)):,}")

    # test-access log (data contract)
    try:
        from common.io_contract import log_test_access
        log_test_access(dataset, 'test', 'run_lightad.py', log_file=str(Path(out_dir or 'runs') / 'test_access.log'))
    except Exception as e:  # never block the experiment on logging
        print(f"  (test access log skipped: {e})")

    hardware, versions = env_info()
    commit = git_commit()
    rows = []
    for variant in variants:
        for seed in seeds_list:
            r = run_one(variant, seed, feats, ys)
            mv, mt = r['val']['metrics'], r['test']['metrics']
            print(f"  [{variant:4s} seed={seed:<4d}] val F1={mv['f1']:.4f} | test P={mt['precision']:.4f} "
                  f"R={mt['recall']:.4f} F1={mt['f1']:.4f} PR-AUC={mt['pr_auc'] if mt['pr_auc'] is None else round(mt['pr_auc'], 4)} "
                  f"| train {r['train_time_sec']:.1f}s infer {r['test']['infer_total_sec']:.2f}s")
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
        run_meta = {
            'method': 'lightad', 'dataset': dataset, 'variant': r['variant'], 'split': split,
            'seed': r['seed'], 'git_commit': commit, 'hardware': hardware, 'versions': versions,
            'hyperparams': {**r['hyperparams'], 'n_features': n_feat, 'feature': 'event_count_raw'},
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
    ap.add_argument('--variants', nargs='+', default=list(VARIANTS), choices=list(VARIANTS))
    ap.add_argument('--out-dir', default='runs/lightad')
    ap.add_argument('--smoke', action='store_true', help='subsample train=20k, val/test=5k')
    ap.add_argument('--no-save', action='store_true')
    args = ap.parse_args()
    df = run_dataset(args.dataset, args.data_dir, args.seeds, args.variants,
                     out_dir=args.out_dir, smoke=args.smoke, save_predictions=not args.no_save)
    Path(args.out_dir).mkdir(parents=True, exist_ok=True)
    tag = 'smoke' if args.smoke else 'full'
    df.to_csv(Path(args.out_dir) / f'summary_{args.dataset}_{tag}.csv', index=False)


if __name__ == '__main__':
    main()
