"""
Create HDFS unified split (80/10/10 stratified) from LogHub preprocessed data.

Uses existing:
- data/raw/hdfs_v1/preprocessed/HDFS.log_structured.parquet (or convert from npz)
- data/raw/hdfs_v1/preprocessed/anomaly_label.csv
- data/raw/hdfs_v1/preprocessed/HDFS.log_templates.csv

Outputs:
- data/splits/hdfs_split.npz
- data/splits/hdfs_meta.json

Data contract (section 2.2):
- train_block_ids, val_block_ids, test_block_ids: Block IDs (non-overlapping)
- train_seqs, val_seqs, test_seqs: Template sequences (int32 arrays)
- train_line_ids, val_line_ids, test_line_ids: Line IDs for each block
- train_y, val_y, test_y: Labels (0=Normal, 1=Anomaly)

Usage:
    python scripts/create_hdfs_split.py
"""

import json
import hashlib
from pathlib import Path
from datetime import datetime
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split


def load_hdfs_preprocessed(data_dir: str = "data/raw/hdfs_v1/preprocessed"):
    """
    Load HDFS preprocessed data from LogHub.
    
    Returns:
        Tuple of (structured_df, labels_df, templates_df)
    """
    data_path = Path(data_dir)
    
    print("=== Loading HDFS Preprocessed Data ===")
    
    # Load from npz if parquet doesn't exist
    npz_file = data_path / "HDFS.npz"
    if npz_file.exists():
        print(f"Loading from {npz_file}...")
        data = np.load(npz_file, allow_pickle=True)
        
        # Extract block sequences and line IDs
        # LogHub format: data['x_data'] = sequences, data['y_data'] = labels
        # Need to reconstruct block IDs and line IDs
        print(f"  Keys: {list(data.keys())}")
        
    # Load templates
    templates_file = data_path / "HDFS.log_templates.csv"
    templates_df = pd.read_csv(templates_file)
    print(f"✓ Templates: {len(templates_df)} templates")
    
    # Load anomaly labels
    labels_file = data_path / "anomaly_label.csv"
    labels_df = pd.read_csv(labels_file)
    print(f"✓ Labels: {len(labels_df):,} blocks")
    
    # Load event traces (contains block->line mappings)
    traces_file = data_path / "Event_traces.csv"
    if traces_file.exists():
        traces_df = pd.read_csv(traces_file)
        print(f"✓ Event traces: {len(traces_df):,} blocks")
    else:
        traces_df = None
    
    return traces_df, labels_df, templates_df


def create_hdfs_split(
    data_dir: str = "data/raw/hdfs_v1/preprocessed",
    output_dir: str = "data/splits",
    seed: int = 42,
    train_ratio: float = 0.8,
    val_ratio: float = 0.1,
    test_ratio: float = 0.1
) -> None:
    """
    Create HDFS unified split (80/10/10 stratified by label).
    
    Args:
        data_dir: Directory with preprocessed HDFS data
        output_dir: Output directory for splits
        seed: Random seed for reproducibility
        train_ratio: Training set ratio (default: 0.8)
        val_ratio: Validation set ratio (default: 0.1)
        test_ratio: Test set ratio (default: 0.1)
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    print(f"\n=== Creating HDFS Split ===")
    print(f"Seed: {seed}")
    print(f"Split: {train_ratio*100:.0f}/{val_ratio*100:.0f}/{test_ratio*100:.0f}")
    
    # Load preprocessed data
    traces_df, labels_df, templates_df = load_hdfs_preprocessed(data_dir)
    
    # Create template ID mapping (EventId -> index)
    template_map = {row['EventId']: idx for idx, row in templates_df.iterrows()}
    num_templates = len(template_map)
    print(f"\nTemplate mapping: {num_templates} templates (E1-E{num_templates-1})")
    
    # Merge labels into traces
    if traces_df is not None:
        # Event traces format: BlockId, Label (Success/Failure), Features (EventSequence as list string)
        # Merge with anomaly_label to get Normal/Anomaly labels
        df = traces_df[['BlockId', 'Features']].merge(labels_df, on='BlockId', how='left')
        df = df.rename(columns={'Features': 'EventSequence'})
    else:
        # Fallback: use labels only (need to construct sequences)
        print("⚠️  No Event_traces.csv, using labels only")
        df = labels_df.copy()
        df['EventSequence'] = ''  # Will be empty
    
    print(f"\nMerged data: {len(df):,} blocks")
    
    # Convert labels to binary (Anomaly=1, Normal=0)
    df['y'] = (df['Label'] == 'Anomaly').astype(np.int8)
    
    # Parse event sequences
    print("\nParsing event sequences...")
    block_seqs = []
    block_line_ids = []
    
    for idx, row in df.iterrows():
        if idx % 50000 == 0 and idx > 0:
            print(f"  Processed {idx:,} blocks...")
        
        # Parse EventSequence - it's a string representation of a list: "[E1,E2,E3]"
        event_seq_str = str(row.get('EventSequence', ''))
        if event_seq_str and event_seq_str != 'nan' and event_seq_str != '':
            # Remove brackets and split by comma
            event_seq_str = event_seq_str.strip('[]"')
            if event_seq_str:
                event_ids = [eid.strip() for eid in event_seq_str.split(',')]
                # Convert to template indices
                template_indices = [template_map.get(eid, 0) for eid in event_ids if eid]
            else:
                template_indices = []
        else:
            template_indices = []
        
        block_seqs.append(np.array(template_indices, dtype=np.int32))
        
        # Line IDs (placeholder - actual line IDs need original HDFS.log parse)
        # For now, use block index * 100 as start (rough estimate)
        block_line_ids.append(np.array([idx * 100 + i for i in range(len(template_indices))], dtype=np.int64))
    
    df['sequence'] = block_seqs
    df['line_ids'] = block_line_ids
    
    print(f"✓ Parsed {len(block_seqs):,} sequences")
    
    # Stratified split
    print(f"\nPerforming stratified split...")
    
    # First split: 80% train, 20% temp
    train_df, temp_df = train_test_split(
        df,
        test_size=(val_ratio + test_ratio),
        stratify=df['y'],
        random_state=seed
    )
    
    # Second split: split temp into 50/50 (10% val, 10% test)
    val_df, test_df = train_test_split(
        temp_df,
        test_size=0.5,
        stratify=temp_df['y'],
        random_state=seed
    )
    
    print(f"\n✓ Split complete")
    print(f"  Train: {len(train_df):,} blocks")
    print(f"  Val:   {len(val_df):,} blocks")
    print(f"  Test:  {len(test_df):,} blocks")
    
    # Verify no overlap
    train_blocks = set(train_df['BlockId'])
    val_blocks = set(val_df['BlockId'])
    test_blocks = set(test_df['BlockId'])
    
    assert len(train_blocks & val_blocks) == 0, "Train/Val overlap detected!"
    assert len(train_blocks & test_blocks) == 0, "Train/Test overlap detected!"
    assert len(val_blocks & test_blocks) == 0, "Val/Test overlap detected!"
    print(f"✓ No overlap between splits")
    
    # Check stratification
    for split_name, split_df in [('Train', train_df), ('Val', val_df), ('Test', test_df)]:
        anomaly_rate = split_df['y'].mean()
        print(f"  {split_name}: {anomaly_rate:.4f} anomaly rate ({split_df['y'].sum()}/{len(split_df)})")
    
    # Create npz arrays
    split_data = {
        'train_block_ids': train_df['BlockId'].values,
        'val_block_ids': val_df['BlockId'].values,
        'test_block_ids': test_df['BlockId'].values,
        'train_seqs': np.array(train_df['sequence'].values, dtype=object),
        'val_seqs': np.array(val_df['sequence'].values, dtype=object),
        'test_seqs': np.array(test_df['sequence'].values, dtype=object),
        'train_line_ids': np.array(train_df['line_ids'].values, dtype=object),
        'val_line_ids': np.array(val_df['line_ids'].values, dtype=object),
        'test_line_ids': np.array(test_df['line_ids'].values, dtype=object),
        'train_y': train_df['y'].values,
        'val_y': val_df['y'].values,
        'test_y': test_df['y'].values
    }
    
    # Save npz
    npz_file = output_path / "hdfs_split.npz"
    np.savez_compressed(npz_file, **split_data)
    print(f"\n✅ Saved split: {npz_file}")
    print(f"   Size: {npz_file.stat().st_size / (1024**2):.1f} MB")
    
    # Compute SHA256
    sha256_hash = hashlib.sha256()
    with open(npz_file, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256_hash.update(chunk)
    sha256_hex = sha256_hash.hexdigest()
    
    # Create metadata
    meta = {
        "dataset": "hdfs_v1",
        "split_date": datetime.now().strftime("%Y-%m-%d"),
        "seed": seed,
        "drain_params": {"depth": 4, "st": 0.5},
        "split_protocol": f"{train_ratio*100:.0f}/{val_ratio*100:.0f}/{test_ratio*100:.0f} stratified by BlockId",
        "counts": {
            "train": len(train_df),
            "val": len(val_df),
            "test": len(test_df)
        },
        "anomaly_rates": {
            "train": float(train_df['y'].mean()),
            "val": float(val_df['y'].mean()),
            "test": float(test_df['y'].mean())
        },
        "num_templates": num_templates,
        "templates_file": f"data/raw/hdfs_v1/preprocessed/HDFS.log_templates.csv",
        "sha256_npz": sha256_hex
    }
    
    meta_file = output_path / "hdfs_meta.json"
    with open(meta_file, 'w', encoding='utf-8') as f:
        json.dump(meta, f, indent=2)
    print(f"✅ Saved metadata: {meta_file}")
    
    print(f"\n{'='*60}")
    print(f"✅ HDFS split complete")
    print(f"{'='*60}")


if __name__ == '__main__':
    create_hdfs_split(
        data_dir='data/raw/hdfs_v1/preprocessed',
        output_dir='data/splits',
        seed=42
    )
