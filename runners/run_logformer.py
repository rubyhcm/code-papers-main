"""
LogFormer baseline runner (Guo et al., AAAI 2024) on the unified splits.

Faithful to the original paper (AAAI'24, DOI 10.1609/aaai.v38i1.27764) and repo
(https://github.com/HC-Guo/LogFormer — model.py, train_transformer.py, tune_transformer.py):
  - Feature extractor: frozen Sentence-BERT `distilbert-base-nli-mean-tokens` (768-dim)
    encoded ONCE per unique template (dynamic lookup table -> ~6 MB instead of 29 GB RAM!).
  - Architecture (`LogFormer/model.py`):
      * Sinusoidal PositionalEncoding (d_model=768, dropout=0.1)
      * N stacked Transformer encoder layers (nhead=8, dim_feedforward=3072, GELU)
        with bottleneck Adapters (`Linear(768->64) -> GELU -> Linear(64->768) + x`)
        inserted after self-attention and FFN, plus optional `return_attn=True` for RQ4.
      * Linear classification head `fc1(768 * window_size -> 2)` trained with
        BCEWithLogitsLoss on one-hot targets, Adam(betas=(0.9, 0.99)), OneCycleLR,
        gradient clipping 0.5.
  - Two-stage protocol (thesis decision D3):
      * `adapter` (main):
          - Target HDFS: pre-train encoder on BGL train (best on BGL val) -> freeze
            backbone, tune only Adapters + LayerNorm + fc1 on HDFS train (best on HDFS val)
            -> evaluate ONCE on HDFS test.
          - Target BGL : pre-train encoder on HDFS train (best on HDFS val) -> freeze
            backbone, tune only Adapters + LayerNorm + fc1 on BGL train (best on BGL val)
            -> evaluate ONCE on BGL test.
      * `scratch` (ablation = LogFormer_S in Table 2): train full model from scratch
        on target train without cross-domain pre-training.
  - Outputs: standardized 4-file data contract via `common/io_contract.py`, continuous
    softmax `y_score` for PR-AUC, RAM/VRAM peak monitoring, and warmup+100 latency.

Usage (CLI):
    python runners/run_logformer.py --target hdfs --mode adapter --seeds 42 --smoke
    python runners/run_logformer.py --target bgl --mode adapter --seeds 42 123 456 789 2024
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common import evaluate, seeds  # noqa: E402
from common.profiler import measure_latency  # noqa: E402

try:
    from common.profiler import PeakMemoryMonitor
    import psutil  # noqa: F401
    HAS_MEM_MONITOR = True
except Exception:
    HAS_MEM_MONITOR = False

DEFAULT_SEEDS = (42, 123, 456, 789, 2024)
EMBED_MODEL_NAME = 'distilbert-base-nli-mean-tokens'
EMBED_DIM = 768


# ---------------------------------------------------------------------------
# Data & Template Embedding Table (dynamic lookup — avoids 29 GB RAM blowup)
# ---------------------------------------------------------------------------
def load_split_npz(dataset: str, data_dir: str) -> Tuple[Dict[str, np.ndarray], Dict[str, Any]]:
    d = Path(data_dir)
    npz = np.load(d / f'{dataset}_split.npz', allow_pickle=True)
    data = {k: npz[k] for k in npz.files}
    with open(d / f'{dataset}_meta.json', 'r', encoding='utf-8') as f:
        meta = json.load(f)
    return data, meta


def find_templates_csv(dataset: str, data_dir: str, explicit_path: Optional[str] = None) -> Path:
    fname = 'HDFS.log_templates.csv' if dataset == 'hdfs' else 'BGL.log_templates.csv'
    candidates: List[Path] = []
    if explicit_path:
        candidates.append(Path(explicit_path))
    d = Path(data_dir)
    candidates.extend([
        d / fname,
        ROOT / 'data' / 'splits' / fname,
        ROOT / 'data' / 'parsed' / fname,
        ROOT / 'data' / 'raw' / 'hdfs_v1' / 'preprocessed' / fname,
    ])
    for c in candidates:
        if c.is_file():
            return c
    if os.path.exists('/kaggle/input'):
        for root, _, files in os.walk('/kaggle/input'):
            if fname in files:
                return Path(root) / fname
    raise FileNotFoundError(
        f"Could not find {fname}. Put it in data/splits/ or upload to Kaggle dataset."
    )


def load_template_texts(dataset: str, data: Dict[str, np.ndarray], meta: Dict[str, Any],
                        data_dir: str, explicit_csv: Optional[str] = None) -> List[str]:
    """Return ordered list of template texts aligned with TemplateIdx in split.npz.

    Handles both contiguous EventId indexing (0..1819 for fixed BGL split) and
    legacy row-based indexing (0..2382 for older BGL split).
    """
    csv_path = find_templates_csv(dataset, data_dir, explicit_csv)
    tdf = pd.read_csv(csv_path)
    max_id = max(int(np.max(s)) for k in ('train_seqs', 'val_seqs', 'test_seqs')
                 for s in data[k] if len(s) > 0)
    num_t = int(meta.get('num_templates', len(tdf)))

    if dataset == 'bgl' and max_id < num_t and len(tdf) > num_t:
        # New contiguous split: unique EventId order matches create_bgl_split.py
        tdf_aligned = tdf.drop_duplicates(subset=['EventId'], keep='first').reset_index(drop=True)
        texts = tdf_aligned['EventTemplate'].astype(str).tolist()
    else:
        texts = tdf['EventTemplate'].astype(str).tolist()

    needed = max(num_t, max_id + 1)
    if len(texts) < needed:
        texts.extend([''] * (needed - len(texts)))
    return texts[:needed]


def build_embedding_table(
    texts: Sequence[str],
    model_name: str = EMBED_MODEL_NAME,
    device: str = 'cpu',
    cache_path: Optional[Path] = None,
    use_dummy: bool = False,
) -> torch.Tensor:
    """Encode unique templates once -> float32 tensor (len(texts)+1, 768), row 0 = pad zeros."""
    if cache_path and cache_path.is_file():
        arr = np.load(cache_path)
        if arr.shape == (len(texts) + 1, EMBED_DIM):
            return torch.from_numpy(arr.astype(np.float32))

    table = np.zeros((len(texts) + 1, EMBED_DIM), dtype=np.float32)
    if use_dummy:
        # Deterministic pseudo-embeddings ONLY for offline unit/smoke tests without HF download
        rng = np.random.default_rng(0)
        table[1:] = rng.standard_normal((len(texts), EMBED_DIM)).astype(np.float32) * 0.1
    else:
        from sentence_transformers import SentenceTransformer
        st_model = SentenceTransformer(model_name, device=device)
        embs = st_model.encode(
            list(texts), batch_size=128, show_progress_bar=False, convert_to_numpy=True
        )
        assert embs.shape[1] == EMBED_DIM, f"Expected {EMBED_DIM}-dim embeddings, got {embs.shape}"
        table[1:] = embs.astype(np.float32)
        del st_model
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    if cache_path:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        np.save(cache_path, table)
    return torch.from_numpy(table)


class SequenceIndexDataset(Dataset):
    """Stores compact integer sequences; template IDs shifted by +1 so 0 is strictly padding."""

    def __init__(self, seqs: np.ndarray, labels: np.ndarray, window_size: int = 20):
        self.window_size = int(window_size)
        n = len(seqs)
        arr = np.zeros((n, self.window_size), dtype=np.int64)
        for i, s in enumerate(seqs):
            m = min(len(s), self.window_size)
            if m > 0:
                arr[i, :m] = np.asarray(s[:m], dtype=np.int64) + 1  # +1 reserves 0 for pad
        self.seqs = torch.from_numpy(arr)
        y = np.asarray(labels, dtype=np.int64)
        onehot = np.zeros((n, 2), dtype=np.float32)
        onehot[np.arange(n), y] = 1.0
        self.labels = torch.from_numpy(onehot)

    def __len__(self) -> int:
        return len(self.seqs)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        return self.seqs[idx], self.labels[idx]


# ---------------------------------------------------------------------------
# LogFormer Architecture (faithful to LogFormer/model.py)
# ---------------------------------------------------------------------------
class PositionalEncoding(nn.Module):
    def __init__(self, d_model: int = 768, dropout: float = 0.1, max_len: int = 512):
        super().__init__()
        self.dropout = nn.Dropout(p=dropout)
        position = torch.arange(max_len).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model))
        pe = torch.zeros(1, max_len, d_model)
        pe[0, :, 0::2] = torch.sin(position * div_term)
        pe[0, :, 1::2] = torch.cos(position * div_term)
        self.register_buffer('pe', pe)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.dropout(x + self.pe[:, :x.size(1)])


class Adapter(nn.Module):
    """Bottleneck adapter from LogFormer/model.py:39-50: x + Linear2(GELU(Linear1(x)))."""

    def __init__(self, d_model: int = 768, hidden_dim: int = 64):
        super().__init__()
        self.linear1 = nn.Linear(d_model, hidden_dim)
        self.linear2 = nn.Linear(hidden_dim, d_model)
        self.gelu = nn.GELU()
        # Near-zero init on up-projection stabilizes transfer from pre-trained backbone
        nn.init.normal_(self.linear2.weight, std=1e-3)
        nn.init.zeros_(self.linear2.bias)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x + self.linear2(self.gelu(self.linear1(x)))


class LogFormerEncoderLayer(nn.Module):
    """Transformer encoder layer matching LogFormer/model.py:53-110 + optional return_attn."""

    def __init__(self, d_model: int = 768, nhead: int = 8, adapter_size: int = 64,
                 dim_feedforward: int = 3072, dropout: float = 0.1, use_adapter: bool = True):
        super().__init__()
        self.use_adapter = use_adapter
        self.self_attn = nn.MultiheadAttention(d_model, nhead, dropout=dropout, batch_first=True)
        self.dropout1 = nn.Dropout(dropout)
        self.adapter1 = Adapter(d_model, hidden_dim=adapter_size) if use_adapter else nn.Identity()
        self.norm1 = nn.LayerNorm(d_model, eps=1e-5)

        self.linear1 = nn.Linear(d_model, dim_feedforward)
        self.activation = nn.GELU()
        self.dropout = nn.Dropout(dropout)
        self.linear2 = nn.Linear(dim_feedforward, d_model)
        self.dropout2 = nn.Dropout(dropout)
        self.adapter2 = Adapter(d_model, hidden_dim=adapter_size) if use_adapter else nn.Identity()
        self.norm2 = nn.LayerNorm(d_model, eps=1e-5)

    def forward(self, src: torch.Tensor, src_key_padding_mask: Optional[torch.Tensor] = None,
                return_attn: bool = False) -> Tuple[torch.Tensor, Optional[torch.Tensor]]:
        attn_out, attn_w = self.self_attn(
            src, src, src, key_padding_mask=src_key_padding_mask,
            need_weights=return_attn, average_attn_weights=True,
        )
        src2 = self.adapter1(self.dropout1(attn_out))
        src = self.norm1(src + src2)

        ff = self.linear2(self.dropout(self.activation(self.linear1(src))))
        src2 = self.adapter2(self.dropout2(ff))
        src = self.norm2(src + src2)
        return src, attn_w

    def activate_adapter(self) -> None:
        for mod in (self.adapter1, self.adapter2, self.norm1, self.norm2):
            for p in mod.parameters():
                p.requires_grad = True


class LogFormerModel(nn.Module):
    """LogFormer Transformer with optional adapters (faithful to LogFormer/model.py)."""

    def __init__(self, use_adapter: bool = True, num_layers: int = 4, adapter_size: int = 64,
                 dim: int = EMBED_DIM, window_size: int = 20, nhead: int = 8,
                 dim_feedforward: int = 3072, dropout: float = 0.1):
        super().__init__()
        self.use_adapter = use_adapter
        self.dim = dim
        self.window_size = window_size
        self.pos_encoder = PositionalEncoding(d_model=dim, dropout=dropout, max_len=max(512, window_size + 1))
        self.layers = nn.ModuleList([
            LogFormerEncoderLayer(
                d_model=dim, nhead=nhead, adapter_size=adapter_size,
                dim_feedforward=dim_feedforward, dropout=dropout, use_adapter=use_adapter,
            )
            for _ in range(num_layers)
        ])
        self.fc1 = nn.Linear(dim * window_size, 2)

    def forward(self, x: torch.Tensor, return_attn: bool = False):
        # x: (B, window_size, dim)
        B = x.size(0)
        h = self.pos_encoder(x)
        attns = []
        for layer in self.layers:
            h, w = layer(h, return_attn=return_attn)
            if return_attn:
                attns.append(w)
        logits = self.fc1(h.contiguous().view(B, -1))
        return (logits, attns) if return_attn else logits

    def freeze_for_adapter_tuning(self) -> None:
        """Freeze backbone; train only adapters, layer norms, and fc1 (LogFormer/model.py:144-151)."""
        for p in self.parameters():
            p.requires_grad = False
        for layer in self.layers:
            layer.activate_adapter()
        for p in self.fc1.parameters():
            p.requires_grad = True

    def count_parameters(self) -> Tuple[int, int]:
        total = sum(p.numel() for p in self.parameters())
        trainable = sum(p.numel() for p in self.parameters() if p.requires_grad)
        return trainable, total


# ---------------------------------------------------------------------------
# Training & Evaluation Loops
# ---------------------------------------------------------------------------
def _subsample_split(seqs, y, max_n: Optional[int], seed: int):
    if max_n is None or len(y) <= max_n:
        return seqs, y, np.arange(len(y))
    rng = np.random.default_rng(seed)
    idx = np.sort(rng.choice(len(y), max_n, replace=False))
    return seqs[idx], y[idx], idx


@torch.no_grad()
def predict_loader(model: nn.Module, loader: DataLoader, emb_gpu: torch.Tensor,
                   device: torch.device, use_amp: bool = False) -> Tuple[np.ndarray, np.ndarray]:
    model.eval()
    preds_all, scores_all = [], []
    for seq_ids, _ in loader:
        seq_ids = seq_ids.to(device, non_blocking=True)
        x = emb_gpu[seq_ids]
        with torch.amp.autocast('cuda', enabled=use_amp):
            logits = model(x)
        probs = F.softmax(logits.float(), dim=-1)
        preds_all.append(logits.argmax(dim=-1).cpu().numpy())
        scores_all.append(probs[:, 1].cpu().numpy())
    return np.concatenate(preds_all).astype(np.int8), np.concatenate(scores_all).astype(np.float32)


def train_stage(
    model: LogFormerModel,
    train_loader: DataLoader,
    val_loader: DataLoader,
    val_y: np.ndarray,
    emb_gpu: torch.Tensor,
    device: torch.device,
    epochs: int,
    lr: float,
    patience: int = 4,
    use_amp: bool = False,
    stage_name: str = 'train',
) -> Tuple[Dict[str, torch.Tensor], float, float]:
    trainable_params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.Adam(trainable_params, lr=lr, betas=(0.9, 0.99), eps=1e-8)
    scheduler = torch.optim.lr_scheduler.OneCycleLR(
        optimizer, max_lr=lr, epochs=max(1, epochs), steps_per_epoch=max(1, len(train_loader))
    )
    criterion = nn.BCEWithLogitsLoss()
    scaler = torch.amp.GradScaler('cuda', enabled=use_amp)

    best_f1 = -1.0
    best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    no_improve = 0
    t0 = time.perf_counter()

    for epoch in range(1, epochs + 1):
        model.train()
        loss_sum = 0.0
        for seq_ids, y_oh in train_loader:
            seq_ids = seq_ids.to(device, non_blocking=True)
            y_oh = y_oh.to(device, non_blocking=True)
            x = emb_gpu[seq_ids]

            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast('cuda', enabled=use_amp):
                logits = model(x)
                loss = criterion(logits, y_oh)
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            nn.utils.clip_grad_norm_(trainable_params, 0.5)
            scaler.step(optimizer)
            scaler.update()
            scheduler.step()
            loss_sum += float(loss.item())

        val_pred, val_score = predict_loader(model, val_loader, emb_gpu, device, use_amp=use_amp)
        vm = evaluate.compute_metrics(val_y, val_pred, val_score)
        avg_loss = loss_sum / max(1, len(train_loader))
        print(f"    [{stage_name}] ep {epoch:02d}/{epochs} | loss={avg_loss:.4f} | "
              f"val P={vm['precision']:.4f} R={vm['recall']:.4f} F1={vm['f1']:.4f}")

        if vm['f1'] > best_f1:
            best_f1 = vm['f1']
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            no_improve = 0
        else:
            no_improve += 1
            if patience > 0 and no_improve >= patience:
                print(f"    [{stage_name}] early stopping at epoch {epoch} (best val F1={best_f1:.4f})")
                break

    return best_state, best_f1, time.perf_counter() - t0


# ---------------------------------------------------------------------------
# Metadata & Persistence Helpers
# ---------------------------------------------------------------------------
def git_commit() -> str:
    try:
        return subprocess.check_output(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT,
                                       stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return 'unknown'


def env_info(device: torch.device) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    gpu_name = torch.cuda.get_device_name(0) if device.type == 'cuda' else None
    hardware = {'platform': platform.platform(), 'cpu_count': os.cpu_count(), 'gpu': gpu_name}
    versions = {'python': sys.version.split()[0], 'numpy': np.__version__,
                'pandas': pd.__version__, 'torch': torch.__version__}
    return hardware, versions


def unit_ids(data: Dict[str, np.ndarray], split: str) -> np.ndarray:
    for key in (f'{split}_block_ids', f'{split}_win_ids'):
        if key in data:
            return data[key]
    return np.arange(len(data[f'{split}_y']))


# ---------------------------------------------------------------------------
# Main Experiment Entry
# ---------------------------------------------------------------------------
def run_logformer(
    target: str,
    data_dir: str = 'data/splits',
    mode: str = 'adapter',
    seeds_list: Sequence[int] = DEFAULT_SEEDS,
    num_layers: int = 4,
    adapter_size: int = 64,
    window_size: int = 20,
    batch_size: int = 64,
    pretrain_epochs: int = 10,
    tune_epochs: int = 15,
    pretrain_lr: float = 5e-5,
    tune_lr: float = 5e-5,
    patience: int = 4,
    out_dir: str = 'runs/logformer',
    cache_dir: str = 'runs/logformer/emb_cache',
    smoke: bool = False,
    smoke_n: int = 2000,
    save_predictions: bool = True,
    use_dummy_embeddings: bool = False,
) -> pd.DataFrame:
    """Run LogFormer (adapter transfer per D3, or scratch ablation) across seeds."""
    assert target in ('hdfs', 'bgl')
    assert mode in ('adapter', 'scratch')
    source = 'bgl' if target == 'hdfs' else 'hdfs'
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    use_amp = device.type == 'cuda'

    if smoke:
        pretrain_epochs = min(pretrain_epochs, 2)
        tune_epochs = min(tune_epochs, 2)

    print(f"\n{'=' * 72}\nLogFormer [{mode.upper()}] target={target.upper()}"
          f"{f' (pretrain on {source.upper()})' if mode == 'adapter' else ''} | "
          f"device={device} | layers={num_layers} win={window_size} seeds={list(seeds_list)}"
          f"{' [SMOKE]' if smoke else ''}\n{'=' * 72}")

    # Load target split & embeddings
    tgt_data, tgt_meta = load_split_npz(target, data_dir)
    tgt_texts = load_template_texts(target, tgt_data, tgt_meta, data_dir)
    emb_cache = None if use_dummy_embeddings else Path(cache_dir) / f'{target}_{len(tgt_texts)}.npy'
    tgt_emb = build_embedding_table(
        tgt_texts, device=str(device), cache_path=emb_cache, use_dummy=use_dummy_embeddings
    ).to(device)
    print(f"  Target {target.upper()} embeddings: {tuple(tgt_emb.shape)}")

    # Optionally load source split & embeddings (D3 cross-domain pre-training)
    src_data = src_emb = None
    if mode == 'adapter':
        src_data, src_meta = load_split_npz(source, data_dir)
        src_texts = load_template_texts(source, src_data, src_meta, data_dir)
        s_cache = None if use_dummy_embeddings else Path(cache_dir) / f'{source}_{len(src_texts)}.npy'
        src_emb = build_embedding_table(
            src_texts, device=str(device), cache_path=s_cache, use_dummy=use_dummy_embeddings
        ).to(device)
        print(f"  Source {source.upper()} embeddings: {tuple(src_emb.shape)}")

    # Log test access (data contract)
    try:
        from common.io_contract import log_test_access
        log_test_access(target, 'test', 'run_logformer.py', log_file=str(Path(out_dir) / 'test_access.log'))
    except Exception as e:
        print(f"  (test access log skipped: {e})")

    hardware, versions = env_info(device)
    commit = git_commit()
    rows = []

    for seed in seeds_list:
        seeds.set_seed(seed)
        if device.type == 'cuda':
            torch.cuda.reset_peak_memory_stats(device)
        mon = PeakMemoryMonitor(poll_interval=0.1) if HAS_MEM_MONITOR else None
        if mon:
            mon.start()

        n_tr_lim = smoke_n if smoke else None
        n_ev_lim = (smoke_n // 4) if smoke else None

        # --- Stage 1: Pre-training on source domain (if mode == 'adapter') ---
        pretrain_sec = 0.0
        pretrain_val_f1 = None
        pretrained_encoder_state = None

        if mode == 'adapter':
            s_tr_seqs, s_tr_y, _ = _subsample_split(src_data['train_seqs'], src_data['train_y'], n_tr_lim, seed)
            s_va_seqs, s_va_y, _ = _subsample_split(src_data['val_seqs'], src_data['val_y'], n_ev_lim, seed)
            s_tr_loader = DataLoader(SequenceIndexDataset(s_tr_seqs, s_tr_y, window_size),
                                     batch_size=batch_size, shuffle=True, pin_memory=(device.type == 'cuda'))
            s_va_loader = DataLoader(SequenceIndexDataset(s_va_seqs, s_va_y, window_size),
                                     batch_size=batch_size * 2, shuffle=False, pin_memory=(device.type == 'cuda'))

            pre_model = LogFormerModel(
                use_adapter=False, num_layers=num_layers, adapter_size=adapter_size,
                dim=EMBED_DIM, window_size=window_size, nhead=8, dim_feedforward=4 * EMBED_DIM,
            ).to(device)
            print(f"\n  [seed={seed}] Stage 1: Pre-training on {source.upper()} ({len(s_tr_y):,} train / {len(s_va_y):,} val)")
            best_pre, pretrain_val_f1, pretrain_sec = train_stage(
                pre_model, s_tr_loader, s_va_loader, np.asarray(s_va_y, dtype=np.int8),
                src_emb, device, epochs=pretrain_epochs, lr=pretrain_lr, patience=patience,
                use_amp=use_amp, stage_name=f'pretrain-{source}',
            )
            # Drop source classification head (LogFormer/tune_transformer.py:95-96)
            pretrained_encoder_state = {k: v for k, v in best_pre.items() if not k.startswith('fc1.')}
            del pre_model
            if device.type == 'cuda':
                torch.cuda.empty_cache()

        # --- Stage 2: Adapter tuning (or scratch training) on target domain ---
        t_tr_seqs, t_tr_y, _ = _subsample_split(tgt_data['train_seqs'], tgt_data['train_y'], n_tr_lim, seed)
        t_va_seqs, t_va_y, va_idx = _subsample_split(tgt_data['val_seqs'], tgt_data['val_y'], n_ev_lim, seed)
        t_te_seqs, t_te_y, te_idx = _subsample_split(tgt_data['test_seqs'], tgt_data['test_y'], n_ev_lim, seed)

        t_tr_loader = DataLoader(SequenceIndexDataset(t_tr_seqs, t_tr_y, window_size),
                                 batch_size=batch_size, shuffle=True, pin_memory=(device.type == 'cuda'))
        t_va_ds = SequenceIndexDataset(t_va_seqs, t_va_y, window_size)
        t_te_ds = SequenceIndexDataset(t_te_seqs, t_te_y, window_size)
        t_va_loader = DataLoader(t_va_ds, batch_size=batch_size * 2, shuffle=False, pin_memory=(device.type == 'cuda'))
        t_te_loader = DataLoader(t_te_ds, batch_size=batch_size * 2, shuffle=False, pin_memory=(device.type == 'cuda'))

        model = LogFormerModel(
            use_adapter=(mode == 'adapter'), num_layers=num_layers, adapter_size=adapter_size,
            dim=EMBED_DIM, window_size=window_size, nhead=8, dim_feedforward=4 * EMBED_DIM,
        ).to(device)

        if mode == 'adapter' and pretrained_encoder_state is not None:
            load_res = model.load_state_dict(pretrained_encoder_state, strict=False)
            model.freeze_for_adapter_tuning()
            tr_p, tot_p = model.count_parameters()
            print(f"  [seed={seed}] Stage 2: Adapter tuning on {target.upper()} "
                  f"({tr_p:,}/{tot_p:,} trainable = {100 * tr_p / tot_p:.2f}%, "
                  f"missing_adapter_keys={len(load_res.missing_keys)})")
        else:
            tr_p, tot_p = model.count_parameters()
            print(f"  [seed={seed}] Training from scratch on {target.upper()} ({tr_p:,} params)")

        best_state, _, tune_sec = train_stage(
            model, t_tr_loader, t_va_loader, np.asarray(t_va_y, dtype=np.int8),
            tgt_emb, device, epochs=tune_epochs, lr=tune_lr, patience=patience,
            use_amp=use_amp, stage_name=f'{mode}-{target}',
        )
        model.load_state_dict(best_state)
        total_train_sec = pretrain_sec + tune_sec

        # Evaluate on val & test
        split_out = {}
        for sp_name, loader, y_arr, idx_arr in (
            ('val', t_va_loader, np.asarray(t_va_y, dtype=np.int8), va_idx),
            ('test', t_te_loader, np.asarray(t_te_y, dtype=np.int8), te_idx),
        ):
            if device.type == 'cuda':
                torch.cuda.synchronize()
            t0 = time.perf_counter()
            y_pred, y_score = predict_loader(model, loader, tgt_emb, device, use_amp=use_amp)
            if device.type == 'cuda':
                torch.cuda.synchronize()
            infer_sec = time.perf_counter() - t0
            split_out[sp_name] = {
                'metrics': evaluate.compute_metrics(y_arr, y_pred, y_score),
                'y_true': y_arr, 'y_pred': y_pred, 'y_score': y_score, 'idx': idx_arr,
                'infer_total_sec': infer_sec,
                'throughput_sps': len(y_pred) / infer_sec if infer_sec > 0 else 0.0,
            }

        # Single-sample latency (10 warmup + 100 measured)
        n_lat = min(110, len(t_te_ds))
        if n_lat >= 20:
            n_w, n_m = 10, n_lat - 10
            samples = [t_te_ds.seqs[i:i + 1].to(device) for i in range(n_lat)]
            model.eval()
            with torch.no_grad():
                lat = measure_latency(lambda sid: model(tgt_emb[sid]), samples,
                                      n_warmup=n_w, n_measure=n_m, use_cuda=(device.type == 'cuda'))
        else:
            lat = {'mean_ms': None, 'p95_ms': None, 'n_warmup': 0, 'n_measured': 0}

        if mon:
            mon.stop()
        peak_ram = float(mon.peak_ram_mb) if mon else None
        peak_vram = (float(torch.cuda.max_memory_allocated(device) / (1024 ** 2))
                     if device.type == 'cuda' else 0.0)

        mv, mt = split_out['val']['metrics'], split_out['test']['metrics']
        pr_s = 'None' if mt['pr_auc'] is None else f"{mt['pr_auc']:.4f}"
        print(f"  => [{target.upper()} {mode} seed={seed}] val F1={mv['f1']:.4f} | "
              f"test P={mt['precision']:.4f} R={mt['recall']:.4f} F1={mt['f1']:.4f} PR-AUC={pr_s} | "
              f"train={total_train_sec:.1f}s infer={split_out['test']['infer_total_sec']:.2f}s VRAM={peak_vram:.0f}MB")

        rows.append({
            'dataset': target, 'variant': mode, 'seed': seed,
            **{f'val_{k}': mv[k] for k in ('precision', 'recall', 'f1', 'pr_auc', 'fpr')},
            **{f'test_{k}': mt[k] for k in ('precision', 'recall', 'f1', 'pr_auc', 'fpr', 'tp', 'fp', 'tn', 'fn')},
            'pretrain_sec': pretrain_sec, 'tune_sec': tune_sec, 'train_time_sec': total_train_sec,
            'infer_total_sec': split_out['test']['infer_total_sec'],
            'throughput_sps': split_out['test']['throughput_sps'],
            'latency_mean_ms': lat['mean_ms'], 'latency_p95_ms': lat['p95_ms'],
            'peak_ram_mb': peak_ram, 'peak_vram_mb': peak_vram,
            'trainable_params': tr_p, 'total_params': tot_p,
        })

        if out_dir and save_predictions:
            from common.io_contract import save_run
            for sp_name in ('val', 'test'):
                res = split_out[sp_name]
                pred_df = pd.DataFrame({
                    'unit_id': unit_ids(tgt_data, sp_name)[res['idx']],
                    'y_true': res['y_true'].astype(np.int64),
                    'y_pred': res['y_pred'].astype(np.int64),
                    'y_score': res['y_score'].astype(np.float64),
                })
                cost = {
                    'train_time_sec': total_train_sec, 'infer_total_sec': res['infer_total_sec'],
                    'throughput_sps': res['throughput_sps'],
                    'latency_mean_ms': lat['mean_ms'], 'latency_p95_ms': lat['p95_ms'],
                    'latency_n_warmup': lat['n_warmup'], 'latency_n_measured': lat['n_measured'],
                    'peak_vram_mb': peak_vram, 'peak_ram_mb': peak_ram, 'poll_interval_sec': 0.1,
                    'api_prompt_tokens': 0, 'api_completion_tokens': 0, 'api_calls': 0,
                    'api_latency_mean_ms': 0.0, 'api_cost_usd': 0.0,
                }
                run_meta = {
                    'method': 'logformer', 'dataset': target, 'variant': mode, 'split': sp_name,
                    'seed': seed, 'git_commit': commit, 'hardware': hardware, 'versions': versions,
                    'hyperparams': {
                        'source_domain': source if mode == 'adapter' else None,
                        'embed_model': 'dummy' if use_dummy_embeddings else EMBED_MODEL_NAME,
                        'num_layers': num_layers, 'nhead': 8, 'adapter_size': adapter_size,
                        'window_size': window_size, 'batch_size': batch_size,
                        'pretrain_epochs': pretrain_epochs if mode == 'adapter' else 0,
                        'tune_epochs': tune_epochs, 'pretrain_lr': pretrain_lr, 'tune_lr': tune_lr,
                        'trainable_params': tr_p, 'total_params': tot_p,
                        'pretrain_val_f1': pretrain_val_f1,
                    },
                    'timestamp_utc': datetime.now(timezone.utc).isoformat(),
                    'smoke': smoke, 'split_sha256': tgt_meta.get('sha256_npz'),
                }
                sub = 'smoke' if smoke else sp_name
                run_dir = Path(out_dir) / target / mode / sub / f'seed{seed}'
                if smoke:
                    run_dir = run_dir / sp_name
                try:
                    save_run(str(run_dir), pred_df, res['metrics'], cost, run_meta)
                except Exception as e:
                    print(f"  (save_run failed for {run_dir}: {e})")

        del model
        if device.type == 'cuda':
            torch.cuda.empty_cache()

    df = pd.DataFrame(rows)
    return df


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--target', choices=['hdfs', 'bgl'], required=True)
    ap.add_argument('--mode', choices=['adapter', 'scratch'], default='adapter')
    ap.add_argument('--data-dir', default='data/splits')
    ap.add_argument('--seeds', type=int, nargs='+', default=list(DEFAULT_SEEDS))
    ap.add_argument('--num-layers', type=int, default=4)
    ap.add_argument('--adapter-size', type=int, default=64)
    ap.add_argument('--window-size', type=int, default=20)
    ap.add_argument('--batch-size', type=int, default=64)
    ap.add_argument('--pretrain-epochs', type=int, default=10)
    ap.add_argument('--tune-epochs', type=int, default=15)
    ap.add_argument('--lr', type=float, default=5e-5)
    ap.add_argument('--out-dir', default='runs/logformer')
    ap.add_argument('--smoke', action='store_true')
    ap.add_argument('--smoke-n', type=int, default=2000)
    ap.add_argument('--dummy-emb', action='store_true', help='offline test without downloading SentenceBERT')
    ap.add_argument('--no-save', action='store_true')
    args = ap.parse_args()

    df = run_logformer(
        target=args.target, data_dir=args.data_dir, mode=args.mode, seeds_list=args.seeds,
        num_layers=args.num_layers, adapter_size=args.adapter_size, window_size=args.window_size,
        batch_size=args.batch_size, pretrain_epochs=args.pretrain_epochs, tune_epochs=args.tune_epochs,
        pretrain_lr=args.lr, tune_lr=args.lr, out_dir=args.out_dir, smoke=args.smoke,
        smoke_n=args.smoke_n, save_predictions=not args.no_save, use_dummy_embeddings=args.dummy_emb,
    )
    Path(args.out_dir).mkdir(parents=True, exist_ok=True)
    tag = 'smoke' if args.smoke else 'full'
    df.to_csv(Path(args.out_dir) / f'summary_{args.target}_{args.mode}_{tag}.csv', index=False)


if __name__ == '__main__':
    main()
