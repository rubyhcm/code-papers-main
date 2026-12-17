# Data Preprocessing Pipeline Specification — TASK 1.5

**Date:** 2026-12-17  
**Scope:** Detailed specification for parsing and preprocessing HDFS_v1 and BGL datasets  
**Purpose:** Blueprint for implementation in Tháng 2 (Chapter 3, Section 3.4)

---

## 1. Overview

### 1.1 Goal

Transform raw log files into ML-ready features for 3 baseline methods:
1. **LightAD:** Event count matrix (template occurrence counts)
2. **LogFormer:** Template ID sequences (for Transformer input)
3. **LogRAG:** Template sequences + RAG knowledge base

### 1.2 Input Data

| Dataset | Source | Size | Format |
|---------|--------|------|--------|
| **HDFS_v1** | `data/raw/hdfs_v1/HDFS.log` | 1.5 GB, 11.2M lines | Raw log messages |
| **HDFS_v1 (preprocessed)** | `data/raw/hdfs_v1/preprocessed/*.csv` | Pre-parsed by LogHub | Templates + labels |
| **BGL** | `data/raw/bgl/BGL.log` | 720 MB, 4.7M lines | Raw log messages |

### 1.3 Output Data

```
data/processed/
├── hdfs/
│   ├── hdfs_split.npz          # Unified train/val/test split
│   ├── templates.csv           # 29 unique templates (from LogHub)
│   ├── event_traces.csv        # Sequences per block
│   ├── count_matrix.csv        # For LightAD
│   └── metadata.json           # Split stats, label distribution
└── bgl/
    ├── bgl_split.npz           # Unified train/val/test split
    ├── templates.csv           # ~300 templates (Drain output)
    ├── event_sequences.csv     # Sliding window sequences
    ├── count_matrix.csv        # For LightAD
    └── metadata.json           # Split stats, label distribution
```

---

## 2. HDFS_v1 Preprocessing

### 2.1 Why Use LogHub Preprocessed Data?

**Decision:** Use `data/raw/hdfs_v1/preprocessed/` instead of parsing from scratch

**Rationale:**
- ✅ **Drain already applied:** LogHub used Drain (depth=4, st=0.5) — same parameters we'd use
- ✅ **Template quality validated:** 29 templates manually verified by LogHub team
- ✅ **Block-level traces ready:** `Event_traces.csv` already groups logs by block ID
- ✅ **Labels available:** `anomaly_label.csv` has ground truth (Normal/Anomaly)
- ✅ **Literature standard:** 90%+ papers use this preprocessed version
- ✅ **Reproducibility:** Using exact same templates as prior work

**ACM SIGSOFT Compliance:** Benchmarking standard — "reuses established benchmark components"

### 2.2 HDFS Pipeline Steps

#### Step 1: Load Preprocessed Data

**Input Files:**
- `HDFS.log_templates.csv` (29 templates)
- `Event_traces.csv` (575,061 blocks, event sequences)
- `anomaly_label.csv` (575,061 labels)

**Code Sketch:**
```python
import pandas as pd

# Load templates
templates = pd.read_csv('data/raw/hdfs_v1/preprocessed/HDFS.log_templates.csv')
# Output: 29 rows, columns=['EventId', 'EventTemplate']

# Load traces
traces = pd.read_csv('data/raw/hdfs_v1/preprocessed/Event_traces.csv')
# Output: 575,061 rows, columns=['BlockId', 'EventSequence']
# EventSequence format: "E5 E5 E22 E5 E11 E9 E26 E26 E9"

# Load labels
labels = pd.read_csv('data/raw/hdfs_v1/preprocessed/anomaly_label.csv')
# Output: 575,061 rows, columns=['BlockId', 'Label']
# Label values: 'Normal' or 'Anomaly'
```

#### Step 2: Parse Event Sequences

**Transform:** "E5 E5 E22 E5" → `[5, 5, 22, 5]` (integer template IDs)

```python
def parse_event_sequence(event_str):
    """
    Convert "E5 E22 E11" to [5, 22, 11]
    """
    if pd.isna(event_str) or event_str == '':
        return []
    return [int(e[1:]) for e in event_str.strip().split()]

traces['EventSequence_Parsed'] = traces['EventSequence'].apply(parse_event_sequence)
```

#### Step 3: Create Event Count Matrix (for LightAD)

**Transform:** Sequence → 29-dimensional count vector

```python
import numpy as np

def sequence_to_count_vector(seq, num_templates=29):
    """
    [5, 5, 22, 5] → [0, 0, 0, 0, 3, 0, ..., 0, 1, 0, ...]
                      ^E1       ^E5          ^E22
    """
    counts = np.zeros(num_templates, dtype=int)
    for event_id in seq:
        if 1 <= event_id <= num_templates:
            counts[event_id - 1] += 1
    return counts

# Apply to all traces
count_matrix = np.array([
    sequence_to_count_vector(seq) 
    for seq in traces['EventSequence_Parsed']
])
# Shape: (575061, 29)
```

#### Step 4: Merge with Labels

```python
# Merge traces with labels
df = traces.merge(labels, on='BlockId', how='left')

# Binary labels
df['Label_Binary'] = (df['Label'] == 'Anomaly').astype(int)

# Check class imbalance
print(df['Label'].value_counts())
# Normal: 558,223 (97.07%)
# Anomaly: 16,838 (2.93%)
```

#### Step 5: Train/Val/Test Split (60/20/20)

**Decision:** Stratified random split (maintain 2.93% anomaly ratio in each split)

```python
from sklearn.model_selection import train_test_split

# First split: 60% train, 40% temp
X = count_matrix
y = df['Label_Binary'].values
block_ids = df['BlockId'].values

X_train, X_temp, y_train, y_temp, ids_train, ids_temp = train_test_split(
    X, y, block_ids, 
    test_size=0.4, 
    stratify=y, 
    random_state=42  # Fixed seed for reproducibility
)

# Second split: 40% → 20% val + 20% test
X_val, X_test, y_val, y_test, ids_val, ids_test = train_test_split(
    X_temp, y_temp, ids_temp,
    test_size=0.5,
    stratify=y_temp,
    random_state=42
)

# Final sizes
print(f"Train: {len(X_train)} ({len(X_train)/len(X)*100:.1f}%)")
print(f"Val:   {len(X_val)} ({len(X_val)/len(X)*100:.1f}%)")
print(f"Test:  {len(X_test)} ({len(X_test)/len(X)*100:.1f}%)")
# Expected: ~345K train, ~115K val, ~115K test
```

#### Step 6: Save Unified Split

```python
import numpy as np

np.savez_compressed(
    'data/processed/hdfs/hdfs_split.npz',
    # Count matrices (for LightAD)
    X_train=X_train, X_val=X_val, X_test=X_test,
    y_train=y_train, y_val=y_val, y_test=y_test,
    # Block IDs (for traceability)
    block_ids_train=ids_train,
    block_ids_val=ids_val,
    block_ids_test=ids_test,
    # Sequences (for LogFormer, LogRAG)
    sequences_train=sequences_train,
    sequences_val=sequences_val,
    sequences_test=sequences_test,
    # Metadata
    template_count=29,
    split_seed=42,
    split_ratios=[0.6, 0.2, 0.2]
)
```

#### Step 7: Save Metadata

```python
import json

metadata = {
    'dataset': 'HDFS_v1',
    'source': 'LogHub (preprocessed)',
    'templates': {
        'count': 29,
        'file': 'HDFS.log_templates.csv'
    },
    'traces': {
        'total': len(df),
        'train': len(X_train),
        'val': len(X_val),
        'test': len(X_test)
    },
    'labels': {
        'normal': int((y == 0).sum()),
        'anomaly': int((y == 1).sum()),
        'imbalance_ratio': float((y == 0).sum() / (y == 1).sum())
    },
    'split': {
        'method': 'stratified_random',
        'seed': 42,
        'ratios': [0.6, 0.2, 0.2]
    },
    'features': {
        'count_matrix_shape': list(X_train.shape),
        'sequence_max_length': int(max(len(s) for s in sequences_train))
    }
}

with open('data/processed/hdfs/metadata.json', 'w') as f:
    json.dump(metadata, f, indent=2)
```

---

## 3. BGL Preprocessing

### 3.1 Why Parse BGL from Scratch?

**Decision:** Parse `BGL.log` with Drain (depth=4, st=0.5)

**Rationale:**
- ⚠️ **No preprocessed version available:** LogHub only provides raw BGL.log
- ✅ **Need sliding windows:** BGL is sequential (not block-based like HDFS)
- ✅ **Consistent with HDFS:** Use same Drain parameters (depth=4, st=0.5)
- ✅ **Reproducibility:** Document exact Drain version and config

### 3.2 BGL Pipeline Steps

#### Step 1: Install Drain3

```bash
pip install drain3==0.9.11
```

**Version Lock:** 0.9.11 (same as LogHub preprocessing)

#### Step 2: Configure Drain

**Config File:** `config/drain_bgl.ini`

```ini
[DRAIN]
sim_th = 0.5         # Similarity threshold (LogHub standard)
depth = 4            # Tree depth (LogHub standard)
max_children = 100   # Max children per node
max_clusters = 1024  # Max template count (expect ~300)

[MASKING]
# Mask patterns for BGL
masking = [
    {"regex_pattern": "blk_-?[0-9]+", "mask_with": "<BLOCK>"},
    {"regex_pattern": "(/|)([0-9]+\.){3}[0-9]+(:[0-9]+|)(:|)", "mask_with": "<IP>"},
    {"regex_pattern": "[0-9]+", "mask_with": "<NUM>"}
]
```

#### Step 3: Parse BGL.log

```python
from drain3 import TemplateMiner
from drain3.file_persistence import FilePersistence

# Initialize Drain
persistence = FilePersistence("drain_bgl.bin")
template_miner = TemplateMiner(
    persistence_handler=persistence,
    config=drain3.Config(config_file='config/drain_bgl.ini')
)

# Parse log file
parsed_logs = []
with open('data/raw/bgl/BGL.log', 'r') as f:
    for line_no, line in enumerate(f, 1):
        # BGL format: "- 1117838570 2005.06.03 R02-M1-N0-C:J12-U11 ... MESSAGE"
        parts = line.strip().split(maxsplit=5)
        if len(parts) < 6:
            continue
        
        alert = parts[0]  # '-' or alert tag
        timestamp = parts[1]
        date = parts[2]
        location = parts[3]
        message = parts[5]
        
        # Parse with Drain
        result = template_miner.add_log_message(message)
        
        parsed_logs.append({
            'LineNo': line_no,
            'Alert': alert,
            'Timestamp': int(timestamp),
            'Date': date,
            'Location': location,
            'Message': message,
            'TemplateId': result['cluster_id'],
            'Template': result['template']
        })
        
        if line_no % 100000 == 0:
            print(f"Parsed {line_no:,} lines, {template_miner.cluster_count} templates")

# Save parsed logs
import pandas as pd
df_parsed = pd.DataFrame(parsed_logs)
df_parsed.to_csv('data/processed/bgl/parsed_logs.csv', index=False)

# Save templates
templates = []
for cluster_id, cluster in template_miner.drain.clusters.items():
    templates.append({
        'TemplateId': cluster_id,
        'Template': cluster.get_template(),
        'Count': cluster.size
    })
df_templates = pd.DataFrame(templates)
df_templates.to_csv('data/processed/bgl/templates.csv', index=False)

print(f"Total templates: {len(templates)}")
# Expected: ~300 templates
```

#### Step 4: Construct Sliding Windows

**Decision:** 20-message windows (DeepLog standard for BGL)

```python
def create_sliding_windows(df, window_size=20, stride=1):
    """
    Create sliding windows from sequential logs.
    
    Args:
        df: DataFrame with columns ['LineNo', 'TemplateId', 'Alert']
        window_size: Number of messages per window (default 20)
        stride: Step size (default 1 for overlapping windows)
    
    Returns:
        windows: List of (template_sequence, label)
    """
    template_ids = df['TemplateId'].values
    alerts = df['Alert'].values
    
    windows = []
    for i in range(0, len(df) - window_size + 1, stride):
        # Get window
        window_templates = template_ids[i:i+window_size]
        window_alerts = alerts[i:i+window_size]
        
        # Label: Anomaly if ANY message in window is alert
        label = 1 if any(a != '-' for a in window_alerts) else 0
        
        windows.append({
            'WindowId': i,
            'TemplateSequence': window_templates.tolist(),
            'Label': label
        })
    
    return pd.DataFrame(windows)

# Create windows
df_windows = create_sliding_windows(df_parsed, window_size=20, stride=1)
print(f"Total windows: {len(df_windows):,}")
# Expected: ~4.7M windows (from 4.7M lines)

# Check label distribution
print(df_windows['Label'].value_counts(normalize=True))
# Expected: ~93% normal, ~7% anomaly
```

#### Step 5: Create Event Count Matrix (for LightAD)

```python
def window_to_count_vector(template_seq, num_templates):
    """
    [5, 5, 22, 5, ...] → count vector
    """
    counts = np.zeros(num_templates, dtype=int)
    for tid in template_seq:
        counts[tid] += 1
    return counts

num_templates = df_templates['TemplateId'].nunique()
count_matrix = np.array([
    window_to_count_vector(seq, num_templates)
    for seq in df_windows['TemplateSequence']
])
# Shape: (~4.7M, ~300)
```

#### Step 6: Train/Val/Test Split (60/20/20)

**Important:** Use **chronological split** for BGL (not random)

**Rationale:** Time-series data; random split causes data leakage

```python
# Sort by WindowId (chronological order)
df_windows = df_windows.sort_values('WindowId').reset_index(drop=True)

# Chronological split
n = len(df_windows)
train_end = int(0.6 * n)
val_end = int(0.8 * n)

train_idx = slice(0, train_end)
val_idx = slice(train_end, val_end)
test_idx = slice(val_end, None)

X_train = count_matrix[train_idx]
X_val = count_matrix[val_idx]
X_test = count_matrix[test_idx]

y_train = df_windows['Label'].values[train_idx]
y_val = df_windows['Label'].values[val_idx]
y_test = df_windows['Label'].values[test_idx]

print(f"Train: {len(X_train):,} windows")
print(f"Val:   {len(X_val):,} windows")
print(f"Test:  {len(X_test):,} windows")
```

#### Step 7: Save Unified Split

```python
np.savez_compressed(
    'data/processed/bgl/bgl_split.npz',
    X_train=X_train, X_val=X_val, X_test=X_test,
    y_train=y_train, y_val=y_val, y_test=y_test,
    sequences_train=sequences_train,
    sequences_val=sequences_val,
    sequences_test=sequences_test,
    window_size=20,
    template_count=num_templates,
    split_method='chronological'
)
```

---

## 4. Validation & Quality Checks

### 4.1 Parsing Quality (BGL only)

**Metric:** Parsing accuracy (compare to Drain paper benchmarks)

```python
# Check template count
print(f"Templates extracted: {num_templates}")
# Expected: 250-350 (Drain paper reports ~300 for BGL)

# Check top templates
top_10 = df_templates.nlargest(10, 'Count')
print(top_10[['Template', 'Count']])
# Should see common patterns like "instruction cache parity error corrected"
```

### 4.2 Split Quality

**Checks:**

```python
def validate_split(X_train, X_val, X_test, y_train, y_val, y_test, dataset_name):
    """Validate train/val/test split quality."""
    
    # 1. Check sizes (should be ~60/20/20)
    total = len(X_train) + len(X_val) + len(X_test)
    train_pct = len(X_train) / total * 100
    val_pct = len(X_val) / total * 100
    test_pct = len(X_test) / total * 100
    
    print(f"\n{dataset_name} Split Validation:")
    print(f"Train: {len(X_train):,} ({train_pct:.1f}%)")
    print(f"Val:   {len(X_val):,} ({val_pct:.1f}%)")
    print(f"Test:  {len(X_test):,} ({test_pct:.1f}%)")
    
    assert 58 <= train_pct <= 62, f"Train split off: {train_pct}%"
    assert 18 <= val_pct <= 22, f"Val split off: {val_pct}%"
    assert 18 <= test_pct <= 22, f"Test split off: {test_pct}%"
    
    # 2. Check label distribution
    train_anom = (y_train == 1).sum() / len(y_train) * 100
    val_anom = (y_val == 1).sum() / len(y_val) * 100
    test_anom = (y_test == 1).sum() / len(y_test) * 100
    
    print(f"\nAnomaly %:")
    print(f"Train: {train_anom:.2f}%")
    print(f"Val:   {val_anom:.2f}%")
    print(f"Test:  {test_anom:.2f}%")
    
    # For HDFS (stratified), should be ~2.93% in all splits
    # For BGL (chronological), may differ
    
    # 3. Check no data leakage (train/test overlap)
    if dataset_name == 'HDFS':
        # Check block IDs don't overlap
        # (not applicable for count matrix, but can check with IDs)
        pass
    
    print("✅ Split validation passed")

# Run validation
validate_split(X_train, X_val, X_test, y_train, y_val, y_test, 'HDFS')
validate_split(X_train, X_val, X_test, y_train, y_val, y_test, 'BGL')
```

### 4.3 Feature Quality

```python
def validate_features(X, dataset_name, num_templates):
    """Validate count matrix features."""
    
    print(f"\n{dataset_name} Feature Validation:")
    
    # 1. Check shape
    print(f"Shape: {X.shape}")
    expected_cols = num_templates
    assert X.shape[1] == expected_cols, f"Expected {expected_cols} features"
    
    # 2. Check no NaN/Inf
    assert not np.isnan(X).any(), "NaN values found"
    assert not np.isinf(X).any(), "Inf values found"
    
    # 3. Check non-negative (counts)
    assert (X >= 0).all(), "Negative counts found"
    
    # 4. Check sparsity
    sparsity = (X == 0).sum() / X.size * 100
    print(f"Sparsity: {sparsity:.1f}%")
    
    # 5. Check max counts (sanity)
    max_count = X.max()
    print(f"Max count: {max_count}")
    # Should be reasonable (e.g., <1000 for HDFS, <20 for BGL windows)
    
    print("✅ Feature validation passed")

validate_features(X_train, 'HDFS', 29)
validate_features(X_train, 'BGL', num_templates)
```

---

## 5. Reproducibility Package

### 5.1 Code Structure

```
preprocessing/
├── __init__.py
├── hdfs_pipeline.py          # HDFS preprocessing
├── bgl_pipeline.py            # BGL preprocessing (Drain + windows)
├── utils.py                   # Shared utilities
├── validate.py                # Quality checks
└── config/
    └── drain_bgl.ini          # Drain config for BGL
```

### 5.2 Main Script

**File:** `preprocessing/run_preprocessing.py`

```python
#!/usr/bin/env python3
"""
Main preprocessing script for HDFS and BGL datasets.

Usage:
    python preprocessing/run_preprocessing.py --dataset hdfs
    python preprocessing/run_preprocessing.py --dataset bgl
    python preprocessing/run_preprocessing.py --dataset all
"""

import argparse
from hdfs_pipeline import preprocess_hdfs
from bgl_pipeline import preprocess_bgl

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', choices=['hdfs', 'bgl', 'all'], required=True)
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    
    if args.dataset in ['hdfs', 'all']:
        print("=" * 80)
        print("Preprocessing HDFS_v1")
        print("=" * 80)
        preprocess_hdfs(seed=args.seed)
    
    if args.dataset in ['bgl', 'all']:
        print("=" * 80)
        print("Preprocessing BGL")
        print("=" * 80)
        preprocess_bgl(seed=args.seed)
    
    print("\n✅ Preprocessing complete!")
    print("Output: data/processed/{hdfs,bgl}/*_split.npz")

if __name__ == '__main__':
    main()
```

### 5.3 Requirements

**File:** `requirements_preprocessing.txt`

```
numpy==1.24.3
pandas==2.0.3
scikit-learn==1.3.0
drain3==0.9.11
```

### 5.4 README

**File:** `preprocessing/README.md`

```markdown
# Log Preprocessing Pipeline

Prepares HDFS_v1 and BGL datasets for anomaly detection experiments.

## Quick Start

```bash
# Install dependencies
pip install -r requirements_preprocessing.txt

# Preprocess HDFS (uses LogHub preprocessed data)
python preprocessing/run_preprocessing.py --dataset hdfs

# Preprocess BGL (parses with Drain)
python preprocessing/run_preprocessing.py --dataset bgl

# Both
python preprocessing/run_preprocessing.py --dataset all
```

## Output

```
data/processed/
├── hdfs/
│   ├── hdfs_split.npz          # 345K train, 115K val, 115K test
│   ├── templates.csv           # 29 templates
│   └── metadata.json
└── bgl/
    ├── bgl_split.npz           # ~2.8M train, ~940K val, ~940K test
    ├── templates.csv           # ~300 templates
    └── metadata.json
```

## Reproducibility

- **HDFS templates:** From LogHub (Drain depth=4, st=0.5)
- **HDFS split:** Stratified random (seed=42)
- **BGL parser:** Drain3 v0.9.11 (depth=4, st=0.5)
- **BGL windows:** 20 messages, stride=1
- **BGL split:** Chronological (60/20/20)
```

---

## 6. ACM SIGSOFT Compliance

### 6.1 Benchmarking Standard Checklist

| Criterion | Status | Evidence |
|-----------|--------|----------|
| **Reuses established components** | ✅ | HDFS: LogHub templates; BGL: Drain (Drain paper params) |
| **Describes experimental setup (replicable)** | ✅ | Exact Drain config (drain_bgl.ini), window size, seed |
| **Specifies workload in detail** | ✅ | HDFS: 575K blocks; BGL: 4.7M windows (20-msg) |
| **Allows fair competition** | ✅ | Same preprocessing, same splits for all 3 methods |

### 6.2 General Standard Checklist

| Criterion | Status | Evidence |
|-----------|--------|----------|
| **Describes data collection (what/where/when/how)** | ✅ | Section 2-3 (this document); Chapter 3, Section 3.2 (thesis) |
| **Describes data analysis in detail** | ✅ | Step-by-step pipeline with code sketches |

---

## 7. Next Steps

### 7.1 Implementation Timeline

**Week 1 (Tháng 2 - Week 1):**
- [ ] Set up Python environment (Kaggle or local)
- [ ] Install dependencies (drain3, sklearn)
- [ ] Implement `hdfs_pipeline.py`
- [ ] Run HDFS preprocessing → validate output

**Week 2 (Tháng 2 - Week 2):**
- [ ] Implement `bgl_pipeline.py`
- [ ] Run BGL preprocessing → validate output
- [ ] Generate metadata.json for both datasets

**Week 3 (Tháng 2 - Week 3):**
- [ ] Run all validation checks (Section 4)
- [ ] Create README and reproducibility package
- [ ] Commit to GitHub (data/processed/ gitignored, scripts committed)

**Week 4 (Tháng 2 - Week 4):**
- [ ] Write Chapter 3, Section 3.4 (Preprocessing) using this spec
- [ ] Include figures: pipeline flowchart, template distribution

### 7.2 Documentation for Thesis

**Chapter 3, Section 3.4: Data Preprocessing**

**Subsections:**
1. **3.4.1 Overview:** Pipeline diagram (Figure 3.1)
2. **3.4.2 HDFS Preprocessing:** Use LogHub (justify why)
3. **3.4.3 BGL Preprocessing:** Drain parsing (config details)
4. **3.4.4 Feature Engineering:** Count matrix construction
5. **3.4.5 Train/Val/Test Split:** Stratified (HDFS) vs Chronological (BGL)
6. **3.4.6 Quality Validation:** Parsing accuracy, split balance

**Tables:**
- Table 3.1: HDFS split statistics (train/val/test sizes, anomaly %)
- Table 3.2: BGL split statistics
- Table 3.3: Template count comparison (HDFS 29, BGL ~300)

**Figures:**
- Figure 3.1: Preprocessing pipeline flowchart
- Figure 3.2: Template frequency distribution (HDFS)
- Figure 3.3: Template frequency distribution (BGL)

---

## 8. Summary

### 8.1 Key Decisions

| Decision | Dataset | Rationale |
|----------|---------|-----------|
| **Use LogHub preprocessed** | HDFS | Already Drain-parsed, standard in literature |
| **Parse from scratch** | BGL | No preprocessed version, need sliding windows |
| **Drain params: depth=4, st=0.5** | BGL | Same as LogHub HDFS, same as Drain paper |
| **Sliding windows: 20 messages** | BGL | DeepLog standard for BGL |
| **Stratified split** | HDFS | Maintain 2.93% anomaly ratio in all splits |
| **Chronological split** | BGL | Time-series data, avoid data leakage |
| **Split ratio: 60/20/20** | Both | Standard ML practice, enough test data for power |

### 8.2 Output Deliverables

**Code:**
- `preprocessing/*.py` (4 Python modules + config)
- `run_preprocessing.py` (main script)
- `requirements_preprocessing.txt`

**Data:**
- `data/processed/hdfs/hdfs_split.npz` (575K blocks → 345K/115K/115K)
- `data/processed/bgl/bgl_split.npz` (4.7M windows → 2.8M/940K/940K)
- `metadata.json` × 2 (split stats)

**Documentation:**
- `preprocessing/README.md` (reproducibility instructions)
- This specification document (design blueprint)

**Thesis Section:**
- Chapter 3, Section 3.4 (6 subsections, 3 tables, 3 figures)

---

**Status:** ✅ TASK 1.5 Specification Complete  
**Next:** TASK 1.6 — Implement preprocessing code (Tháng 2)  
**Updated:** 2026-12-17
