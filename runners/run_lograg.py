"""
LogRAG baseline runner (Zhang et al., ISSRE 2024) on the unified splits.

Faithful to the original paper (ISSRE'24, DOI 10.1109/ISSRE62328.2024.00026) and repo
(https://github.com/WanhaoZhang/LogRAG — main.py, postprocess/RAG.py, prompts.py, DeepSVDD):
  - Semi-supervised 2-stage framework (trained ONLY on normal logs, NO anomaly labels!):
    Stage 1 — Log Tokens + Pretrained Encoder + DeepSVDD (soft-boundary, MLP 768->128->128->32):
      * Exact `clean()` tokenization from `LogRAG/prelogad/DeepSVDD/src/datasets/bgl.py`
        (delimiters, camelCase split, strip digit tokens & punctuation, lowercase).
      * Cached unique-string encoding via BigLog (if `--encoder-path` provided) or
        `bert-base-uncased` fallback (D5) -> avoids the original 10-30 GB RAM OOM!
      * Exact soft-boundary DeepSVDD objective (Eq. 1-2): `nu=0.1`, `warm_up=10`,
        Adam(`lr=1e-4`, `weight_decay=5e-4`), MultiStepLR(`[50]`), `batch_size=40960`, `epochs=150`.
      * Anomaly score: `||phi(x) - c||^2 - R^2` (flagged if `> 0`).
    Stage 2 — RAG Post-processing (only on Stage-1 flagged logs, 1 LLM call per unique template):
      * Local embedding `BAAI/bge-small-en-v1.5` (384-dim, cosine-normalized, $0 cost, D6)
        replacing `OpenAIEmbeddings("text-embedding-ada-002")` for fair Mistral vs GPT comparison.
      * Zero-leakage Normal Knowledge Base (D7):
          - When evaluating `val` : normal templates from `train` only.
          - When evaluating `test`: normal templates from `train + val` only (never `test`).
          - Auto-writes `lograg_kb_audit.json` verifying `test_line_ids ∩ kb_line_ids == ∅`.
      * Retrieval: cosine similarity > `0.8`, `top_k = 5` normal templates.
      * Exact `prompt5` (3-step CoT + JSON `{is_anomaly, reason}`) from `LogRAG/postprocess/prompts.py`.
      * LLM backbones:
          - `mistral`: `mistralai/Mistral-7B-Instruct-v0.2` in 4-bit NF4 (~5 GB VRAM on 1x T4),
            decoding ONLY newly generated tokens (fixes prompt-echo bug).
          - `gpt`: `gpt-4o-mini-2024-07-18` (JSON mode, temperature=0), exact token & USD tracking.
          - `deepsvdd_only`: Stage 1 only (`LogRAG_D` ablation in Table III; no LLM needed).
      * Disk cache (`llm_cache.jsonl`) + robust regex JSON parser (replaces hardcoded `gpt-3.5-turbo`).
      * Line -> unit aggregation per D1 (`any` pred, `max` score) + Stage-1 PR-AUC reporting (D8).
      * Full `common/io_contract.py` outputs + `retrieval_log.jsonl`.

Usage (CLI):
    python runners/run_lograg.py --dataset bgl --llm deepsvdd_only --seeds 42 --smoke
    python runners/run_lograg.py --dataset bgl --llm mistral --seeds 42 --smoke
    python runners/run_lograg.py --dataset bgl --llm gpt --seeds 42 --smoke
    python runners/run_lograg.py --dataset hdfs --llm gpt --seeds 42 --smoke
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import platform
import re
import string
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import torch
import torch.nn as nn

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common import evaluate, pricing, seeds  # noqa: E402
from common.profiler import measure_latency  # noqa: E402

try:
    from common.profiler import PeakMemoryMonitor
    import psutil  # noqa: F401
    HAS_MEM_MONITOR = True
except Exception:
    HAS_MEM_MONITOR = False

DEFAULT_SEEDS = (42, 123, 456, 789, 2024)
DEFAULT_ENCODER = 'bert-base-uncased'          # D5 fallback if BigLog weights not provided
DEFAULT_KB_EMBEDDER = 'BAAI/bge-small-en-v1.5'  # D6 local embedding for both Mistral & GPT
DEFAULT_MISTRAL_MODEL = 'mistralai/Mistral-7B-Instruct-v0.2'
DEFAULT_GPT_MODEL = 'gpt-4o-mini-2024-07-18'

# Exact Prompt5 from LogRAG/postprocess/prompts.py:59-76 (Fig. 3 of ISSRE'24 paper)
PROMPT5 = """Your task is to determine whether the input log template is normal or anomaly.

Input Log Template: {question}
5 Known Normal Log Templates: {context}

Perform the following steps to check whether the input log template is abnormal:

1. Compare the Input Log Template with each of the Known Normal Log Templates.
2. Determine if the input Log Template is structurally and semantically identical or very similar to the Known Normal Log Templates.
   - If yes, classify the Input Log Template as Normal.
   - If no, proceed to step 3.
3. Analyze the Input Log Template independently and provide an assessment:
   - You need to carefully check the text content for keywords. Identify key elements such as error codes, status messages, and other significant terms.
   - In the log template, the parameters are replaced by <*>, so you should never consider <*> and missing values as the reason for abnormal log.

NOTE: Provide a high-confidence binary classification: 0 for normal and 1 for anomaly. You should generate reasons for your judgment.
Output format: Return back in JSON format, including keys: is_anomaly, reason: describes why the log is normal or abnormal.
Answer:"""


# ---------------------------------------------------------------------------
# Stage 1: Log Token Cleaning & Cached BERT/BigLog Encoding
# ---------------------------------------------------------------------------
_PUNCT_TABLE = str.maketrans(dict.fromkeys(list(string.punctuation)))


def clean_log_tokens(s: str) -> str:
    """Exact LogRAG/prelogad/DeepSVDD/src/datasets/bgl.py:44-63 cleaning."""
    s = str(s)
    s = re.sub(r'\]|\[|\)|\(|\=|\,|\;', ' ', s)
    s = ' '.join([w.lower() if w.isupper() else w for w in s.strip().split()])
    s = re.sub(r'([A-Z][a-z]+)', r' \1', re.sub(r'([A-Z]+)', r' \1', s))
    s = ' '.join([w for w in s.split() if not bool(re.search(r'\d', w))])
    s = s.translate(_PUNCT_TABLE)
    return ' '.join([w.lower().strip() for w in s.strip().split()])


@torch.no_grad()
def encode_unique_texts_bert(
    texts: Sequence[str],
    encoder_path: str = DEFAULT_ENCODER,
    device: str = 'cpu',
    batch_size: int = 128,
    max_length: int = 150,
    cache_path: Optional[Path] = None,
    use_dummy: bool = False,
) -> np.ndarray:
    """Encode unique cleaned strings ONCE via BERT/BigLog mean-pooling -> (N, 768) float32."""
    n = len(texts)
    if cache_path and cache_path.is_file():
        arr = np.load(cache_path)
        if arr.shape == (n, 768):
            return arr.astype(np.float32)

    if use_dummy:
        rng = np.random.default_rng(0)
        embs = rng.standard_normal((n, 768)).astype(np.float32) * 0.1
    else:
        from transformers import AutoTokenizer, BertModel
        tokenizer = AutoTokenizer.from_pretrained(encoder_path)
        model = BertModel.from_pretrained(encoder_path).to(device)
        model.eval()
        embs = np.zeros((n, 768), dtype=np.float32)
        safe_texts = [t if t else 'empty' for t in texts]
        for start in range(0, n, batch_size):
            batch = safe_texts[start:start + batch_size]
            enc = tokenizer(
                batch, padding=True, truncation=True, max_length=max_length, return_tensors='pt'
            ).to(device)
            out = model(**enc).last_hidden_state
            mask = enc['attention_mask'].unsqueeze(-1).float()
            pooled = (out * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1e-6)
            embs[start:start + len(batch)] = pooled.cpu().numpy()
        del model, tokenizer
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    if cache_path:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        np.save(cache_path, embs)
    return embs


# ---------------------------------------------------------------------------
# Stage 1: Exact DeepSVDD (MLP 768 -> 128 -> 128 -> 32, soft-boundary)
# ---------------------------------------------------------------------------
class DeepSVDDMLP(nn.Module):
    """Exact MLP from LogRAG/prelogad/DeepSVDD/src/networks/mlp.py (768, 128, 32)."""

    def __init__(self, in_dim: int = 768, hidden_dim: int = 128, rep_dim: int = 32):
        super().__init__()
        self.rep_dim = rep_dim
        self.linear1 = nn.Linear(in_dim, hidden_dim)
        self.relu = nn.ReLU()
        self.linear2 = nn.Linear(hidden_dim, hidden_dim)
        self.relu2 = nn.ReLU()
        self.linear3 = nn.Linear(hidden_dim, rep_dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.linear3(self.relu2(self.linear2(self.relu(self.linear1(x)))))


class DeepSVDDModel:
    """Soft-boundary DeepSVDD matching LogRAG/prelogad/DeepSVDD/src/optim/deepSVDD_trainer.py."""

    def __init__(self, nu: float = 0.1, lr: float = 1e-4, n_epochs: int = 150,
                 lr_milestones: Sequence[int] = (50,), batch_size: int = 40960,
                 weight_decay: float = 5e-4, warm_up_epochs: int = 10,
                 device: str = 'cpu'):
        self.nu = float(nu)
        self.lr = float(lr)
        self.n_epochs = int(n_epochs)
        self.lr_milestones = list(lr_milestones)
        self.batch_size = int(batch_size)
        self.weight_decay = float(weight_decay)
        self.warm_up_epochs = int(warm_up_epochs)
        self.device = torch.device(device)
        self.net = DeepSVDDMLP(768, 128, 32).to(self.device)
        self.c: Optional[torch.Tensor] = None
        self.R: float = 0.0

    @torch.no_grad()
    def _init_center_c(self, emb_table: torch.Tensor, train_ids: np.ndarray, eps: float = 0.1) -> torch.Tensor:
        """Compute exact empirical mean of phi(x) over normal training lines (weighted by count)."""
        self.net.eval()
        counts = np.bincount(train_ids, minlength=len(emb_table)).astype(np.float64)
        nz = np.flatnonzero(counts > 0)
        outs = self.net(emb_table[nz].to(self.device))
        w = torch.from_numpy(counts[nz] / counts[nz].sum()).float().to(self.device).unsqueeze(1)
        c = (outs * w).sum(dim=0)
        c[(c.abs() < eps) & (c < 0)] = -eps
        c[(c.abs() < eps) & (c > 0)] = eps
        return c.detach()

    def fit(self, emb_table_np: np.ndarray, normal_train_ids: np.ndarray) -> float:
        """Train soft-boundary DeepSVDD on normal line IDs (vectorized GPU batching -> zero OOM & ~50x faster)."""
        t0 = time.perf_counter()
        emb_gpu = torch.from_numpy(emb_table_np).float().to(self.device)
        self.c = self._init_center_c(emb_gpu, normal_train_ids)
        R_t = torch.tensor(0.0, device=self.device)

        # Keep only compact int64 IDs on device (3.0M * 8B = 24 MB BGL; 8.7M * 8B = 69 MB HDFS)
        # Avoids PyTorch DataLoader(TensorDataset) calling Python __getitem__ millions of times/epoch!
        ids_dev = torch.from_numpy(np.asarray(normal_train_ids, dtype=np.int64)).to(self.device)
        n_samples = int(ids_dev.shape[0])
        bs = min(self.batch_size, max(64, n_samples))

        optimizer = torch.optim.Adam(self.net.parameters(), lr=self.lr, weight_decay=self.weight_decay)
        scheduler = torch.optim.lr_scheduler.MultiStepLR(optimizer, milestones=self.lr_milestones, gamma=0.1)

        self.net.train()
        for epoch in range(self.n_epochs):
            perm = torch.randperm(n_samples, device=self.device)
            for start in range(0, n_samples, bs):
                batch_ids = ids_dev[perm[start:start + bs]]
                x = emb_gpu[batch_ids]
                optimizer.zero_grad(set_to_none=True)
                out = self.net(x)
                dist = torch.sum((out - self.c) ** 2, dim=1)
                scores = dist - R_t ** 2
                loss = R_t ** 2 + (1.0 / self.nu) * torch.mean(torch.clamp(scores, min=0.0))
                loss.backward()
                optimizer.step()
                if epoch >= self.warm_up_epochs:
                    q = float(np.quantile(np.sqrt(dist.detach().cpu().numpy()), 1.0 - self.nu))
                    R_t = torch.tensor(q, device=self.device, dtype=torch.float32)
            scheduler.step()

        # If n_epochs <= warm_up_epochs (e.g. tiny smoke run), still compute a valid radius R
        if self.n_epochs <= self.warm_up_epochs:
            with torch.no_grad():
                self.net.eval()
                u_ids, cnts = np.unique(normal_train_ids, return_counts=True)
                d_u = torch.sum((self.net(emb_gpu[u_ids]) - self.c) ** 2, dim=1).cpu().numpy()
                order = np.argsort(d_u)
                cum = np.cumsum(cnts[order]) / cnts.sum()
                idx_q = int(np.searchsorted(cum, 1.0 - self.nu))
                R_t = torch.tensor(float(np.sqrt(d_u[order[min(idx_q, len(order) - 1)]])), device=self.device)

        self.R = float(R_t.item())
        del ids_dev, emb_gpu
        return time.perf_counter() - t0

    @torch.no_grad()
    def score_unique_table(self, emb_table_np: np.ndarray) -> np.ndarray:
        """Compute anomaly score `||phi(x) - c||^2 - R^2` for every row of emb_table."""
        self.net.eval()
        emb_gpu = torch.from_numpy(emb_table_np).float().to(self.device)
        out = self.net(emb_gpu)
        dist = torch.sum((out - self.c) ** 2, dim=1)
        return (dist - self.R ** 2).cpu().numpy().astype(np.float32)


# ---------------------------------------------------------------------------
# Stage 2: Local Cosine Vector KB (D6 & D7) + LLM Backbones (Mistral 4-bit / GPT)
# ---------------------------------------------------------------------------
class LocalTemplateKB:
    """Normal template vector DB using BAAI/bge-small-en-v1.5 (D6) and cosine similarity."""

    def __init__(self, templates: Sequence[str], embed_model: str = DEFAULT_KB_EMBEDDER,
                 device: str = 'cpu', use_dummy: bool = False):
        self.templates = list(dict.fromkeys(str(t) for t in templates if str(t).strip()))
        self.embed_model = embed_model
        self.device = device
        self.use_dummy = use_dummy
        self._st = None
        self._embs = self._encode(self.templates)

    def _encode(self, texts: Sequence[str]) -> np.ndarray:
        if len(texts) == 0:
            return np.zeros((0, 384), dtype=np.float32)
        if self.use_dummy:
            # Bag-of-words hashed char/word projection for offline dry-runs
            dim = 384
            out = np.zeros((len(texts), dim), dtype=np.float32)
            for i, t in enumerate(texts):
                for w in t.lower().split():
                    h = int(hashlib.md5(w.encode()).hexdigest(), 16) % dim
                    out[i, h] += 1.0
            norms = np.linalg.norm(out, axis=1, keepdims=True)
            return out / np.where(norms > 0, norms, 1.0)
        if self._st is None:
            from sentence_transformers import SentenceTransformer
            self._st = SentenceTransformer(self.embed_model, device=self.device)
        embs = self._st.encode(
            list(texts), batch_size=128, normalize_embeddings=True,
            show_progress_bar=False, convert_to_numpy=True,
        )
        return embs.astype(np.float32)

    def retrieve(self, query_template: str, threshold: float = 0.8, top_k: int = 5
                 ) -> Tuple[List[str], List[float]]:
        if len(self.templates) == 0:
            return [], []
        q = self._encode([query_template])[0]
        sims = self._embs @ q
        order = np.argsort(-sims)
        hits, scores = [], []
        for idx in order[:top_k]:
            sc = float(sims[idx])
            if sc >= threshold:
                hits.append(self.templates[int(idx)])
                scores.append(round(sc, 4))
        return hits, scores


def parse_llm_json(raw_text: str) -> Tuple[int, str, bool]:
    """Robustly parse `{is_anomaly, reason}` JSON without fallback calls to gpt-3.5-turbo."""
    text = (raw_text or '').strip()
    # Try direct JSON or first {...} block
    candidates = [text]
    m = re.search(r'\{[\s\S]*?\}', text)
    if m:
        candidates.append(m.group(0))
    for cand in candidates:
        try:
            obj = json.loads(cand)
            if isinstance(obj, dict) and 'is_anomaly' in obj:
                val = obj['is_anomaly']
                if isinstance(val, bool):
                    pred = int(val)
                elif isinstance(val, (int, float)):
                    pred = 1 if int(val) != 0 else 0
                else:
                    sval = str(val).strip().lower()
                    pred = 1 if sval in ('1', 'true', 'yes', 'anomaly', 'abnormal') else 0
                return pred, str(obj.get('reason', '')).strip(), True
        except Exception:
            continue

    # Regex fallback if model returned malformed JSON
    m_num = re.search(r'"?is_anomaly"?\s*[:=]\s*(true|false|0|1|"anomaly"|"normal")', text, re.I)
    if m_num:
        tok = m_num.group(1).strip('"').lower()
        pred = 1 if tok in ('1', 'true', 'anomaly') else 0
        return pred, text[:300], False

    # Conservative fallback: keep Stage-1 flag (1) if clearly mentioning abnormal/anomaly without 'normal'
    low = text.lower()
    if 'is normal' in low or 'as normal' in low or 'not an anomaly' in low:
        return 0, text[:300], False
    return 1, f"[parse_fallback] {text[:250]}", False


class BaseLLMJudge:
    name: str = 'base'

    def judge(self, prompt: str) -> Dict[str, Any]:
        raise NotImplementedError


class Mistral4BitJudge(BaseLLMJudge):
    """Mistral-7B-Instruct-v0.2 loaded in 4-bit NF4 (~4.5-5.5 GB VRAM on 1x T4)."""

    def __init__(self, model_name: str = DEFAULT_MISTRAL_MODEL):
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
        self.name = model_name
        print(f"  Loading {model_name} (4-bit NF4)...")
        bnb_cfg = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type='nf4',
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True,
        )
        hf_token = os.environ.get('HF_TOKEN')
        self.tokenizer = AutoTokenizer.from_pretrained(model_name, token=hf_token)
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        self.model = AutoModelForCausalLM.from_pretrained(
            model_name, quantization_config=bnb_cfg, device_map='auto', token=hf_token,
        )
        self.model.eval()
        if torch.cuda.is_available():
            gb = torch.cuda.max_memory_allocated() / (1024 ** 3)
            print(f"  ✅ Mistral-7B 4-bit loaded (peak VRAM={gb:.2f} GB)")

    @torch.no_grad()
    def judge(self, prompt: str) -> Dict[str, Any]:
        t0 = time.perf_counter()
        if hasattr(self.tokenizer, 'apply_chat_template') and self.tokenizer.chat_template:
            text = self.tokenizer.apply_chat_template(
                [{'role': 'user', 'content': prompt}], tokenize=False, add_generation_prompt=True
            )
        else:
            text = f"[INST] {prompt} [/INST]"
        inputs = self.tokenizer(text, return_tensors='pt').to(self.model.device)
        in_len = int(inputs['input_ids'].shape[1])
        out = self.model.generate(
            **inputs, max_new_tokens=256, do_sample=False,
            pad_token_id=self.tokenizer.pad_token_id,
        )
        # Decode ONLY newly generated tokens (never echo prompt!)
        gen_tokens = out[0][in_len:]
        raw = self.tokenizer.decode(gen_tokens, skip_special_tokens=True)
        lat_ms = (time.perf_counter() - t0) * 1000.0
        pred, reason, valid_json = parse_llm_json(raw)
        return {
            'is_anomaly': pred, 'reason': reason, 'valid_json': valid_json,
            'raw_response': raw[:600], 'prompt_tokens': in_len,
            'completion_tokens': int(len(gen_tokens)), 'latency_ms': lat_ms,
        }


class GPTJudge(BaseLLMJudge):
    """OpenAI GPT-4o-mini judge with exact token/cost accounting and JSON mode."""

    def __init__(self, model_name: str = DEFAULT_GPT_MODEL, api_key: Optional[str] = None,
                 base_url: Optional[str] = None):
        import openai
        self.name = model_name
        key = api_key or os.environ.get('OPENAI_API_KEY')
        if not key:
            try:
                from kaggle_secrets import UserSecretsClient
                key = UserSecretsClient().get_secret('OPENAI_API_KEY')
            except Exception:
                pass
        if not key:
            raise ValueError("OPENAI_API_KEY not found in environment or Kaggle Secrets.")
        kwargs = {'api_key': key}
        if base_url or os.environ.get('OPENAI_BASE_URL'):
            kwargs['base_url'] = base_url or os.environ.get('OPENAI_BASE_URL')
        self.client = openai.OpenAI(**kwargs)
        print(f"  ✅ OpenAI client ready ({model_name})")

    def judge(self, prompt: str) -> Dict[str, Any]:
        t0 = time.perf_counter()
        resp = self.client.chat.completions.create(
            model=self.name,
            messages=[{'role': 'user', 'content': prompt}],
            temperature=0.0,
            max_tokens=256,
            response_format={'type': 'json_object'},
        )
        lat_ms = (time.perf_counter() - t0) * 1000.0
        raw = resp.choices[0].message.content or ''
        pt = int(resp.usage.prompt_tokens) if resp.usage else 0
        ct = int(resp.usage.completion_tokens) if resp.usage else 0
        pred, reason, valid_json = parse_llm_json(raw)
        return {
            'is_anomaly': pred, 'reason': reason, 'valid_json': valid_json,
            'raw_response': raw[:600], 'prompt_tokens': pt,
            'completion_tokens': ct, 'latency_ms': lat_ms,
        }


# ---------------------------------------------------------------------------
# Dataset Adapters (BGL line-level parquet & HDFS block-level templates)
# ---------------------------------------------------------------------------
def find_bgl_parquet(data_dir: str, explicit_path: Optional[str] = None) -> Optional[Path]:
    candidates = []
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


def _load_cache(cache_file: Path) -> Dict[str, Dict[str, Any]]:
    cache: Dict[str, Dict[str, Any]] = {}
    if cache_file.is_file():
        with open(cache_file, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    rec = json.loads(line)
                    cache[rec['key']] = rec['value']
    return cache


def _append_cache(cache_file: Path, key: str, value: Dict[str, Any]) -> None:
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    with open(cache_file, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'key': key, 'value': value}, ensure_ascii=False) + '\n')


def _git_commit() -> str:
    try:
        return subprocess.check_output(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT,
                                       stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return 'unknown'


def _env_info(device: torch.device) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    gpu_name = torch.cuda.get_device_name(0) if device.type == 'cuda' else None
    hardware = {'platform': platform.platform(), 'cpu_count': os.cpu_count(), 'gpu': gpu_name}
    versions = {'python': sys.version.split()[0], 'numpy': np.__version__,
                'pandas': pd.__version__, 'torch': torch.__version__}
    return hardware, versions


# ---------------------------------------------------------------------------
# Main BGL Runner (exact LogRAG line-level -> D1 20s/10s window aggregation)
# ---------------------------------------------------------------------------
def _prepare_bgl_lograg(data_dir: str, bgl_parquet: Optional[str], encoder_path: str,
                        device: str, cache_dir: Path, use_dummy: bool) -> Dict[str, Any]:
    d = Path(data_dir)
    npz = np.load(d / 'bgl_split.npz', allow_pickle=True)
    data = {k: npz[k] for k in npz.files}
    with open(d / 'bgl_meta.json', 'r', encoding='utf-8') as f:
        meta = json.load(f)

    pq = find_bgl_parquet(data_dir, bgl_parquet)
    if pq is None:
        raise FileNotFoundError(
            "BGL.log_structured.parquet not found! LogRAG requires raw Content & EventTemplate "
            "per line. Upload data/parsed/BGL.log_structured.parquet to Kaggle dataset."
        )

    t0 = time.perf_counter()
    df = pd.read_parquet(pq, columns=['LineId', 'Content', 'EventTemplate', 'BinaryLabel'])
    n = len(df)

    # Deduplicate raw Content -> clean_log_tokens -> unique cleaned token strings
    uniq_c, inv_c = np.unique(df['Content'].astype(str).to_numpy(), return_inverse=True)
    clean_map: Dict[str, int] = {}
    clean_table: List[str] = []
    c_to_cid = np.empty(len(uniq_c), dtype=np.int32)
    for i, c in enumerate(uniq_c):
        cl = clean_log_tokens(c)
        cid = clean_map.get(cl)
        if cid is None:
            cid = len(clean_table)
            clean_map[cl] = cid
            clean_table.append(cl)
        c_to_cid[i] = cid
    line_cid = c_to_cid[inv_c]

    enc_tag = Path(encoder_path).name.replace('/', '_')
    emb_cache = None if use_dummy else cache_dir / f'bgl_tok_{enc_tag}_{len(clean_table)}.npy'
    emb_table = encode_unique_texts_bert(
        clean_table, encoder_path=encoder_path, device=device,
        cache_path=emb_cache, use_dummy=use_dummy,
    )

    line_id = df['LineId'].to_numpy(dtype=np.int64)
    lid_to_pos = np.full(int(line_id.max()) + 1, -1, dtype=np.int64)
    lid_to_pos[line_id] = np.arange(n, dtype=np.int64)

    # Exact row positions per split directly from frozen *_line_ids in bgl_split.npz
    # (immune to unstable quicksort tie-breaking on equal timestamps across OS/pandas versions!)
    split_pos = {}
    for sp in ('train', 'val', 'test'):
        u_lids = np.unique(np.concatenate([np.asarray(x, dtype=np.int64) for x in data[f'{sp}_line_ids']]))
        pos = lid_to_pos[u_lids]
        assert (pos >= 0).all(), f"Some {sp}_line_ids missing from parquet"
        split_pos[sp] = pos

    print(f"  [LogRAG-BGL] {n:,} lines -> {len(clean_table):,} unique cleaned strings "
          f"(encoded {emb_table.shape} in {time.perf_counter()-t0:.1f}s)")
    return {
        'data': data, 'meta': meta, 'split_pos': split_pos,
        'line_cid': line_cid, 'line_y': df['BinaryLabel'].to_numpy(dtype=np.int8),
        'line_id': line_id, 'lid_to_pos': lid_to_pos,
        'line_tpl': df['EventTemplate'].astype(str).to_numpy(),
        'clean_table': clean_table, 'emb_table': emb_table,
    }


def find_hdfs_templates(data_dir: str) -> Optional[Path]:
    d = Path(data_dir)
    candidates = [
        d / 'HDFS.log_templates.csv',
        d.parent / 'parsed' / 'HDFS.log_templates.csv',
        ROOT / 'data' / 'splits' / 'HDFS.log_templates.csv',
        ROOT / 'data' / 'raw' / 'hdfs_v1' / 'preprocessed' / 'HDFS.log_templates.csv',
    ]
    for c in candidates:
        if c.is_file():
            return c
    if os.path.exists('/kaggle/input'):
        for root, _, files in os.walk('/kaggle/input'):
            if 'HDFS.log_templates.csv' in files:
                return Path(root) / 'HDFS.log_templates.csv'
    return None


def _prepare_hdfs_lograg(data_dir: str, encoder_path: str, device: str,
                         cache_dir: Path, use_dummy: bool) -> Dict[str, Any]:
    """Prepare HDFS_v1 block-level sequences for exact 2-stage template-level LogRAG."""
    d = Path(data_dir)
    npz = np.load(d / 'hdfs_split.npz', allow_pickle=True)
    data = {k: npz[k] for k in npz.files}
    with open(d / 'hdfs_meta.json', 'r', encoding='utf-8') as f:
        meta = json.load(f)

    tpl_csv = find_hdfs_templates(data_dir)
    if tpl_csv is None:
        raise FileNotFoundError(
            "HDFS.log_templates.csv not found in data_dir or repo data/splits/!"
        )

    t0 = time.perf_counter()
    tpl_df = pd.read_csv(tpl_csv)
    # Normalize [*] -> <*> so PROMPT5 wildcard instruction matches HDFS templates verbatim
    tpl_texts = [str(t).replace('[*]', '<*>') for t in tpl_df['EventTemplate'].tolist()]
    n_tpl = len(tpl_texts)
    clean_table = [clean_log_tokens(t) for t in tpl_texts]

    enc_tag = Path(encoder_path).name.replace('/', '_')
    emb_cache = None if use_dummy else cache_dir / f'hdfs_tok_{enc_tag}_{n_tpl}.npy'
    emb_table = encode_unique_texts_bert(
        clean_table, encoder_path=encoder_path, device=device,
        cache_path=emb_cache, use_dummy=use_dummy,
    )

    # Pre-flatten block sequences for fast O(N) vectorized np.maximum.reduceat aggregation
    flat_splits = {}
    for sp in ('train', 'val', 'test'):
        seqs = data[f'{sp}_seqs']
        lengths = np.array([len(s) for s in seqs], dtype=np.int64)
        flat_tids = np.concatenate([np.asarray(s, dtype=np.int32) for s in seqs if len(s) > 0])
        nz = lengths > 0
        nz_lens = lengths[nz]
        starts = np.empty(len(nz_lens), dtype=np.int64)
        starts[0] = 0
        if len(nz_lens) > 1:
            starts[1:] = np.cumsum(nz_lens[:-1])
        flat_splits[sp] = {
            'flat_tids': flat_tids,
            'nz_mask': nz,
            'starts': starts,
            'n_blocks': len(seqs),
        }

    # Normal-only training events (all events from normal train blocks: train_y == 0)
    tr_norm_seqs = data['train_seqs'][data['train_y'] == 0]
    tr_normal_cids = np.concatenate([np.asarray(s, dtype=np.int32) for s in tr_norm_seqs if len(s) > 0])

    print(f"  [LogRAG-HDFS] {len(data['train_y']) + len(data['val_y']) + len(data['test_y']):,} blocks, "
          f"{n_tpl} templates (encoded {emb_table.shape} in {time.perf_counter()-t0:.1f}s)")
    return {
        'data': data, 'meta': meta, 'tpl_texts': tpl_texts,
        'clean_table': clean_table, 'emb_table': emb_table,
        'flat_splits': flat_splits, 'tr_normal_cids': tr_normal_cids,
    }


def _agg_hdfs_blocks(flat_info: Dict[str, Any], tpl_pred: np.ndarray,
                     tpl_score: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """D1 aggregation on HDFS blocks: pred = any(event_pred), score = max(event_score)."""
    n_blk = flat_info['n_blocks']
    yp = np.zeros(n_blk, dtype=np.int8)
    ys = np.zeros(n_blk, dtype=np.float32)
    flat_tids = flat_info['flat_tids']
    if len(flat_tids) == 0:
        return yp, ys
    nz = flat_info['nz_mask']
    starts = flat_info['starts']
    yp[nz] = np.maximum.reduceat(tpl_pred[flat_tids], starts)
    ys[nz] = np.maximum.reduceat(tpl_score[flat_tids], starts)
    return yp, ys


def _agg_windows(win_line_ids, lid_to_pos: np.ndarray, full_line_pred: np.ndarray,
                 full_line_score: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    n_win = len(win_line_ids)
    yp = np.zeros(n_win, dtype=np.int8)
    ys = np.zeros(n_win, dtype=np.float32)
    for i, lids in enumerate(win_line_ids):
        if len(lids) == 0:
            continue
        pos = lid_to_pos[lids]
        yp[i] = int(full_line_pred[pos].max())
        ys[i] = float(full_line_score[pos].max())
    return yp, ys


def run_lograg(
    dataset: str = 'bgl',
    data_dir: str = 'data/splits',
    llm: str = 'deepsvdd_only',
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
    rag_threshold: float = 0.8,
    rag_topk: int = 5,
    out_dir: str = 'runs/lograg',
    smoke: bool = False,
    smoke_max_templates: int = 10,
    save_predictions: bool = True,
    use_dummy: bool = False,
) -> pd.DataFrame:
    """Run semi-supervised LogRAG (DeepSVDD + RAG post-processing) across seeds on BGL or HDFS."""
    assert dataset in ('bgl', 'hdfs'), f"Unsupported dataset: {dataset} (expected 'bgl' or 'hdfs')"
    assert llm in ('deepsvdd_only', 'mistral', 'gpt')
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    cache_dir = Path(out_dir) / 'cache'
    cache_dir.mkdir(parents=True, exist_ok=True)

    if smoke:
        svdd_epochs = min(svdd_epochs, 5)
        warm_up = 2
    else:
        warm_up = 10

    print(f"\n{'=' * 72}\nLogRAG [{llm.upper()}] dataset={dataset.upper()} | device={device} | "
          f"svdd_ep={svdd_epochs} thr={rag_threshold} topk={rag_topk} seeds={list(seeds_list)}"
          f"{' [SMOKE]' if smoke else ''}\n{'=' * 72}")

    if dataset == 'bgl':
        prep = _prepare_bgl_lograg(data_dir, bgl_parquet, encoder_path, str(device), cache_dir, use_dummy)
        data, meta, split_pos = prep['data'], prep['meta'], prep['split_pos']
        tr_pos, va_pos, te_pos = split_pos['train'], split_pos['val'], split_pos['test']

        # Normal-only training lines (semi-supervised: ZERO anomaly labels enter DeepSVDD!)
        tr_y = prep['line_y'][tr_pos]
        tr_normal_cids = prep['line_cid'][tr_pos][tr_y == 0]
        print(f"  DeepSVDD normal-only train lines: {len(tr_normal_cids):,} / {len(tr_y):,} (0.00% anomaly)")

        # Build D7 zero-leakage Normal Template KBs:
        #   val  eval -> normal templates from train ONLY
        #   test eval -> normal templates from train + val ONLY (never test!)
        kb_val_tpls = np.unique(prep['line_tpl'][tr_pos][tr_y == 0]).tolist()
        va_y = prep['line_y'][va_pos]
        kb_test_tpls = np.unique(np.concatenate([
            prep['line_tpl'][tr_pos][tr_y == 0],
            prep['line_tpl'][va_pos][va_y == 0],
        ])).tolist()

        # D7 Leakage Audit (verify test_line_ids ∩ kb_source_line_ids == ∅)
        kb_source_lids = set(np.concatenate([
            prep['line_id'][tr_pos][tr_y == 0],
            prep['line_id'][va_pos][va_y == 0],
        ]).tolist())
        test_lids_set = set(prep['line_id'][te_pos].tolist())
        overlap = len(kb_source_lids & test_lids_set)
        assert overlap == 0, f"CRITICAL DATA LEAKAGE: {overlap} test LineIds found in RAG KB!"
        test_unique_tpls = set(np.unique(prep['line_tpl'][te_pos]).tolist())
    else:
        prep = _prepare_hdfs_lograg(data_dir, encoder_path, str(device), cache_dir, use_dummy)
        data, meta = prep['data'], prep['meta']
        tpl_texts = prep['tpl_texts']
        tr_normal_cids = prep['tr_normal_cids']
        n_tr_events = len(prep['flat_splits']['train']['flat_tids'])
        print(f"  DeepSVDD normal-only train events: {len(tr_normal_cids):,} / {n_tr_events:,} "
              f"({int((data['train_y'] == 0).sum()):,} normal blocks, 0.00% anomaly)")

        # Build D7 zero-leakage Normal Template KBs (train normal blocks -> val; train+val normal blocks -> test)
        tr_norm_u = np.unique(tr_normal_cids).tolist()
        va_norm_seqs = data['val_seqs'][data['val_y'] == 0]
        va_norm_u = np.unique(np.concatenate([np.asarray(s, dtype=np.int32) for s in va_norm_seqs if len(s) > 0])).tolist()
        kb_val_tpls = [tpl_texts[i] for i in sorted(tr_norm_u)]
        kb_test_tpls = [tpl_texts[i] for i in sorted(set(tr_norm_u) | set(va_norm_u))]

        # D7 Leakage Audit (verify test_block_ids ∩ kb_source_block_ids == ∅)
        kb_source_blocks = set(data['train_block_ids'][data['train_y'] == 0].tolist()) | \
                           set(data['val_block_ids'][data['val_y'] == 0].tolist())
        test_blocks_set = set(data['test_block_ids'].tolist())
        overlap = len(kb_source_blocks & test_blocks_set)
        assert overlap == 0, f"CRITICAL DATA LEAKAGE: {overlap} test BlockIds found in RAG KB!"
        te_u = np.unique(prep['flat_splits']['test']['flat_tids']).tolist()
        test_unique_tpls = {tpl_texts[i] for i in te_u}

    kb_test_set = set(kb_test_tpls)
    audit = {
        'dataset': dataset, 'kb_val_unique_normal_templates': len(kb_val_tpls),
        'kb_test_unique_normal_templates': len(kb_test_tpls),
        'test_unique_templates': len(test_unique_tpls),
        'test_template_coverage_in_kb': round(len(test_unique_tpls & kb_test_set) / max(1, len(test_unique_tpls)), 4),
        'test_line_id_overlap_with_kb': overlap,
        'leakage_free': (overlap == 0),
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
    }
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    for audit_name in (f'lograg_kb_audit_{dataset}.json', 'lograg_kb_audit.json'):
        with open(Path(out_dir) / audit_name, 'w', encoding='utf-8') as f:
            json.dump(audit, f, indent=2)
    print(f"  ✅ D7 KB audit PASS (0 overlap) | val KB={len(kb_val_tpls)} tpls, "
          f"test KB={len(kb_test_tpls)} tpls, test coverage={audit['test_template_coverage_in_kb']:.1%}")

    kbs = {}
    if llm != 'deepsvdd_only':
        kbs['val'] = LocalTemplateKB(kb_val_tpls, embed_model=kb_embedder, device=str(device), use_dummy=use_dummy)
        kbs['test'] = LocalTemplateKB(kb_test_tpls, embed_model=kb_embedder, device=str(device), use_dummy=use_dummy)

    # Load LLM once across seeds
    judge: Optional[BaseLLMJudge] = None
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
        log_test_access(dataset, 'test', 'run_lograg.py', log_file=str(Path(out_dir) / 'test_access.log'))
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

                # Place split predictions/scores at exact global row positions (no offset math!)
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

            # Stage 2 RAG post-processing (unique flagged EventTemplates only!)
            retrieval_records = []
            api_prompt_tok = api_comp_tok = api_calls = 0
            api_lats = []
            n_valid_json = 0
            cleared_tpls = set()

            if llm != 'deepsvdd_only' and judge is not None:
                flagged_unique = [t for t, _ in flagged_counts.most_common()]
                if smoke and len(flagged_unique) > smoke_max_templates:
                    print(f"    [{dataset.upper()}-{sp_name} SMOKE] DeepSVDD flagged {len(flagged_unique)} unique templates "
                          f"-> judging top {smoke_max_templates} by frequency")
                    eval_tpls = flagged_unique[:smoke_max_templates]
                else:
                    eval_tpls = flagged_unique
                    if not smoke:
                        print(f"    [{dataset.upper()}-{sp_name}] DeepSVDD flagged {len(eval_tpls)} unique templates "
                              f"(seed={seed})")

                kb = kbs[sp_name]
                for t_idx, tpl in enumerate(eval_tpls):
                    hits, hit_scores = kb.retrieve(tpl, threshold=rag_threshold, top_k=rag_topk)
                    ctx_str = str(hits) if hits else 'None'
                    prompt = PROMPT5.format(question=tpl, context=ctx_str)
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
                        elapsed_s = time.perf_counter() - t0
                        print(f"      [{dataset.upper()}-{sp_name} seed={seed}] "
                              f"{t_idx + 1}/{len(eval_tpls)} templates ({api_calls} new calls, {elapsed_s:.0f}s)")

                    if res_llm.get('valid_json'):
                        n_valid_json += 1
                    if int(res_llm['is_anomaly']) == 0:
                        cleared_tpls.add(tpl)

                    retrieval_records.append({
                        'split': sp_name, 'query_template': tpl,
                        'flagged_line_count': int(flagged_counts[tpl]),
                        'retrieved_templates': hits, 'retrieved_scores': hit_scores,
                        'llm_is_anomaly': int(res_llm['is_anomaly']),
                        'reason': res_llm.get('reason', ''),
                        'valid_json': bool(res_llm.get('valid_json', False)),
                        'cached': cached,
                        'prompt_tokens': int(res_llm.get('prompt_tokens', 0)),
                        'completion_tokens': int(res_llm.get('completion_tokens', 0)),
                        'latency_ms': float(res_llm.get('latency_ms', 0.0)),
                    })

            # D1 aggregation: unit pred = any(event_pred); D8 score = shifted svdd_score gated by final pred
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
            # Per D8: Stage-1 DeepSVDD continuous PR-AUC stored explicitly alongside binary LogRAG
            api_cost = 0.0
            if llm == 'gpt' and (api_prompt_tok + api_comp_tok) > 0:
                if pricing_cfg:
                    try:
                        api_cost = float(pricing.calculate_cost(gpt_model, api_prompt_tok, api_comp_tok, pricing_cfg))
                    except Exception:
                        api_cost = api_prompt_tok * 0.15 / 1e6 + api_comp_tok * 0.60 / 1e6
                else:
                    api_cost = api_prompt_tok * 0.15 / 1e6 + api_comp_tok * 0.60 / 1e6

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
                'retrieval_df': pd.DataFrame(retrieval_records) if retrieval_records else None,
            }

        if mon:
            mon.stop()
        peak_ram = float(mon.peak_ram_mb) if mon else None
        peak_vram = (float(torch.cuda.max_memory_allocated(device) / (1024 ** 2))
                     if device.type == 'cuda' else 0.0)

        mv, mt = split_results['val']['metrics'], split_results['test']['metrics']
        ms_t = split_results['test']['svdd_metrics']
        t_res = split_results['test']
        svdd_pr_s = 'None' if ms_t['pr_auc'] is None else f"{ms_t['pr_auc']:.4f}"
        print(f"  => [{dataset.upper():4s} {llm:13s} seed={seed}] "
              f"Stage1-SVDD test F1={ms_t['f1']:.4f} (PR-AUC={svdd_pr_s}) | "
              f"Final test P={mt['precision']:.4f} R={mt['recall']:.4f} F1={mt['f1']:.4f} | "
              f"judged={t_res['n_judged_templates']} tpls, calls={t_res['api_calls']}, "
              f"valid_json={t_res['valid_json_rate']:.0%}, cost=${t_res['api_cost_usd']:.4f}, "
              f"VRAM={peak_vram:.0f}MB")

        rows.append({
            'dataset': dataset, 'variant': llm, 'seed': seed,
            'val_f1': mv['f1'], 'svdd_test_f1': ms_t['f1'], 'svdd_test_pr_auc': ms_t['pr_auc'],
            **{f'test_{k}': mt[k] for k in ('precision', 'recall', 'f1', 'pr_auc', 'fpr', 'tp', 'fp', 'tn', 'fn')},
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
                    'method': 'lograg', 'dataset': dataset, 'variant': llm, 'split': sp_name,
                    'seed': seed, 'git_commit': commit, 'hardware': hardware, 'versions': versions,
                    'hyperparams': {
                        'encoder_path': 'dummy' if use_dummy else encoder_path,
                        'kb_embedder': 'dummy' if use_dummy else kb_embedder,
                        'llm_model': (mistral_model if llm == 'mistral' else gpt_model if llm == 'gpt' else None),
                        'svdd_epochs': svdd_epochs, 'svdd_nu': svdd_nu, 'svdd_lr': svdd_lr,
                        'svdd_R': svdd.R, 'rag_threshold': rag_threshold, 'rag_topk': rag_topk,
                        'prompt': 'prompt5', 'stage1_svdd_metrics': res['svdd_metrics'],
                        'n_judged_templates': res['n_judged_templates'],
                        'valid_json_rate': res['valid_json_rate'],
                    },
                    'timestamp_utc': datetime.now(timezone.utc).isoformat(),
                    'smoke': smoke, 'split_sha256': meta.get('sha256_npz'),
                }
                sub = 'smoke' if smoke else sp_name
                run_dir = Path(out_dir) / dataset / llm / sub / f'seed{seed}'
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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dataset', choices=['bgl', 'hdfs'], default='bgl')
    ap.add_argument('--data-dir', default='data/splits')
    ap.add_argument('--bgl-parquet', default=None)
    ap.add_argument('--llm', choices=['deepsvdd_only', 'mistral', 'gpt'], default='deepsvdd_only')
    ap.add_argument('--seeds', type=int, nargs='+', default=list(DEFAULT_SEEDS))
    ap.add_argument('--encoder-path', default=DEFAULT_ENCODER)
    ap.add_argument('--kb-embedder', default=DEFAULT_KB_EMBEDDER)
    ap.add_argument('--svdd-epochs', type=int, default=150)
    ap.add_argument('--rag-threshold', type=float, default=0.8)
    ap.add_argument('--rag-topk', type=int, default=5)
    ap.add_argument('--out-dir', default='runs/lograg')
    ap.add_argument('--smoke', action='store_true')
    ap.add_argument('--smoke-max-templates', type=int, default=10)
    ap.add_argument('--dummy', action='store_true', help='offline test without HF downloads')
    ap.add_argument('--no-save', action='store_true')
    args = ap.parse_args()

    df = run_lograg(
        dataset=args.dataset, data_dir=args.data_dir, llm=args.llm, seeds_list=args.seeds,
        encoder_path=args.encoder_path, kb_embedder=args.kb_embedder,
        bgl_parquet=args.bgl_parquet, svdd_epochs=args.svdd_epochs,
        rag_threshold=args.rag_threshold, rag_topk=args.rag_topk,
        out_dir=args.out_dir, smoke=args.smoke, smoke_max_templates=args.smoke_max_templates,
        save_predictions=not args.no_save, use_dummy=args.dummy,
    )
    Path(args.out_dir).mkdir(parents=True, exist_ok=True)
    tag = 'smoke' if args.smoke else 'full'
    df.to_csv(Path(args.out_dir) / f'summary_{args.dataset}_{args.llm}_{tag}.csv', index=False)


if __name__ == '__main__':
    main()
