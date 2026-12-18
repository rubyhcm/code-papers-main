"""
Create BGL unified split (70/15/15 chronological + sliding window 20s/10s).

Requires:
- data/parsed/BGL.log_structured.parquet (from parse_bgl.py)

Outputs:
- data/splits/bgl_split.npz
- data/splits/bgl_meta.json

Usage:
    python scripts/create_bgl_split.py
"""

import json
import hashlib
from pathlib import Path
from datetime import datetime
import numpy as np
import pandas as pd


def create_sliding_windows(df, window_size=20, step_size=10):
    """Create sliding windows over timestamp-sorted log lines."""
    if len(df) == 0:
        return [], [], [], []
    
    df = df.sort_values('Timestamp').reset_index(drop=True)
    min_time = df['Timestamp'].min()
    max_time = df['Timestamp'].max()
    
    windows = []
    window_id = 0
    current_time = min_time
    
    while current_time <= max_time:
        window_end = current_time + window_size
        window_mask = (df['Timestamp'] >= current_time) & (df['Timestamp'] < window_end)
        window_df = df[window_mask]
        
        if len(window_df) > 0:
            windows.append({
                'win_id': window_id,
                'seq': window_df['TemplateIdx'].values.astype(np.int32),
                'line_ids': window_df['LineId'].values.astype(np.int64),
                'label': int(window_df['BinaryLabel'].max())
            })
            window_id += 1
        
        current_time += step_size
    
    win_ids = np.array([w['win_id'] for w in windows], dtype=np.int64)
    win_seqs = np.array([w['seq'] for w in windows], dtype=object)
    win_line_ids = np.array([w['line_ids'] for w in windows], dtype=object)
    win_labels = np.array([w['label'] for w in windows], dtype=np.int8)
    
    return win_ids, win_seqs, win_line_ids, win_labels


def create_bgl_split(input_file="data/parsed/BGL.log_structured.parquet",
                     output_dir="data/splits"):
    """Create BGL split (70/15/15 chronological + sliding windows)."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    print("=== Creating BGL Split ===")
    print(f"Loading {input_file}...")
    df = pd.read_parquet(input_file)
    print(f"✓ Loaded {len(df):,} lines")
    
    # Load templates
    templates_file = Path(input_file).parent / "BGL.log_templates.csv"
    templates_df = pd.read_csv(templates_file)
    # NOTE: BGL.log_templates.csv contains duplicated EventIds (2383 rows, 1820 unique
    # EventIds: Drain template evolved over time). Using the row index as ID produced
    # non-contiguous IDs up to 2382 while num_templates=len(map)=1820 -> IndexError
    # downstream. Map each unique EventId to a contiguous index 0..N-1 instead.
    unique_event_ids = templates_df['EventId'].drop_duplicates().tolist()
    template_map = {eid: idx for idx, eid in enumerate(unique_event_ids)}
    n_unmapped = int((~df['EventId'].isin(template_map)).sum())
    if n_unmapped > 0:
        print(f"⚠️ {n_unmapped:,} lines have EventId not in templates file -> mapped to 0")
    df['TemplateIdx'] = df['EventId'].map(template_map).fillna(0).astype(np.int32)
    
    # Chronological split
    df = df.sort_values('Timestamp').reset_index(drop=True)
    n_total = len(df)
    train_end = int(n_total * 0.70)
    val_end = train_end + int(n_total * 0.15)
    
    train_df = df.iloc[:train_end]
    val_df = df.iloc[train_end:val_end]
    test_df = df.iloc[val_end:]
    
    print(f"✓ Split: Train={len(train_df):,}, Val={len(val_df):,}, Test={len(test_df):,}")
    
    # Create windows
    print("Creating sliding windows...")
    train_win_ids, train_seqs, train_line_ids, train_y = create_sliding_windows(train_df, 20, 10)
    val_win_ids, val_seqs, val_line_ids, val_y = create_sliding_windows(val_df, 20, 10)
    test_win_ids, test_seqs, test_line_ids, test_y = create_sliding_windows(test_df, 20, 10)
    
    print(f"✓ Windows: Train={len(train_win_ids):,}, Val={len(val_win_ids):,}, Test={len(test_win_ids):,}")
    
    # Save
    split_data = {
        'train_line_range': np.array([0, train_end], dtype=np.int64),
        'val_line_range': np.array([train_end, val_end], dtype=np.int64),
        'test_line_range': np.array([val_end, n_total], dtype=np.int64),
        'train_win_ids': train_win_ids,
        'val_win_ids': val_win_ids,
        'test_win_ids': test_win_ids,
        'train_seqs': train_seqs,
        'val_seqs': val_seqs,
        'test_seqs': test_seqs,
        'train_line_ids': train_line_ids,
        'val_line_ids': val_line_ids,
        'test_line_ids': test_line_ids,
        'train_y': train_y,
        'val_y': val_y,
        'test_y': test_y
    }
    
    npz_file = output_path / "bgl_split.npz"
    np.savez_compressed(npz_file, **split_data)
    print(f"✅ Saved: {npz_file}")
    
    # Metadata
    sha256_hash = hashlib.sha256()
    with open(npz_file, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256_hash.update(chunk)
    
    meta = {
        "dataset": "bgl",
        "split_date": datetime.now().strftime("%Y-%m-%d"),
        "drain_params": {"depth": 4, "st": 0.5},
        "split_protocol": "70/15/15 chronological + sliding window 20s/10s",
        "counts": {
            "train_windows": len(train_win_ids),
            "val_windows": len(val_win_ids),
            "test_windows": len(test_win_ids)
        },
        "anomaly_rates": {
            "train": float(train_y.mean()) if len(train_y) > 0 else 0,
            "val": float(val_y.mean()) if len(val_y) > 0 else 0,
            "test": float(test_y.mean()) if len(test_y) > 0 else 0
        },
        "num_templates": len(template_map),
        "sha256_npz": sha256_hash.hexdigest()
    }
    
    meta_file = output_path / "bgl_meta.json"
    with open(meta_file, 'w') as f:
        json.dump(meta, f, indent=2)
    print(f"✅ Saved: {meta_file}")
    print("✅ BGL split complete")


if __name__ == '__main__':
    create_bgl_split()
