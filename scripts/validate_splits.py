"""
Validate unified splits for HDFS and BGL datasets.

Checks:
1. Schema validation (all required fields present, correct types)
2. No data leakage (no overlap between train/val/test)
3. Distribution preservation (anomaly rates, stratification)
4. Data integrity (sequence lengths, window coverage)
5. Statistics generation for Chapter 3

Usage:
    python scripts/validate_splits.py
"""

import json
from pathlib import Path
from typing import Dict, Any
import numpy as np
import pandas as pd


def validate_hdfs_split(split_file: str = "data/splits/hdfs_split.npz",
                       meta_file: str = "data/splits/hdfs_meta.json") -> Dict[str, Any]:
    """
    Validate HDFS split.
    
    Returns:
        Dictionary with validation results and statistics
    """
    print("=" * 60)
    print("VALIDATING HDFS SPLIT")
    print("=" * 60)
    
    results = {
        "dataset": "hdfs",
        "passed": True,
        "errors": [],
        "warnings": [],
        "statistics": {}
    }
    
    # Load split
    print(f"\n1. Loading {split_file}...")
    data = np.load(split_file, allow_pickle=True)
    
    # Load metadata
    with open(meta_file, 'r') as f:
        meta = json.load(f)
    
    print(f"   ✓ Loaded {len(data.keys())} arrays")
    
    # 2. Schema validation
    print("\n2. Schema Validation...")
    required_fields = [
        'train_block_ids', 'val_block_ids', 'test_block_ids',
        'train_seqs', 'val_seqs', 'test_seqs',
        'train_line_ids', 'val_line_ids', 'test_line_ids',
        'train_y', 'val_y', 'test_y'
    ]
    
    for field in required_fields:
        if field not in data:
            results["errors"].append(f"Missing required field: {field}")
            results["passed"] = False
        else:
            print(f"   ✓ {field}: {data[field].shape}")
    
    # 3. No overlap check
    print("\n3. Checking for data leakage...")
    train_blocks = set(data['train_block_ids'])
    val_blocks = set(data['val_block_ids'])
    test_blocks = set(data['test_block_ids'])
    
    train_val_overlap = train_blocks & val_blocks
    train_test_overlap = train_blocks & test_blocks
    val_test_overlap = val_blocks & test_blocks
    
    if train_val_overlap:
        results["errors"].append(f"Train/Val overlap: {len(train_val_overlap)} blocks")
        results["passed"] = False
    else:
        print("   ✓ No Train/Val overlap")
    
    if train_test_overlap:
        results["errors"].append(f"Train/Test overlap: {len(train_test_overlap)} blocks")
        results["passed"] = False
    else:
        print("   ✓ No Train/Test overlap")
    
    if val_test_overlap:
        results["errors"].append(f"Val/Test overlap: {len(val_test_overlap)} blocks")
        results["passed"] = False
    else:
        print("   ✓ No Val/Test overlap")
    
    # 4. Count verification
    print("\n4. Verifying counts...")
    actual_counts = {
        "train": len(data['train_y']),
        "val": len(data['val_y']),
        "test": len(data['test_y'])
    }
    expected_counts = meta['counts']
    
    for split in ['train', 'val', 'test']:
        if actual_counts[split] != expected_counts[split]:
            results["errors"].append(
                f"{split} count mismatch: {actual_counts[split]} != {expected_counts[split]}"
            )
            results["passed"] = False
        else:
            print(f"   ✓ {split}: {actual_counts[split]:,} blocks")
    
    # 5. Anomaly rate verification
    print("\n5. Verifying anomaly rates...")
    for split in ['train', 'val', 'test']:
        actual_rate = data[f'{split}_y'].mean()
        expected_rate = meta['anomaly_rates'][split]
        diff = abs(actual_rate - expected_rate)
        
        if diff > 0.0001:  # Allow small floating point diff
            results["warnings"].append(
                f"{split} anomaly rate diff: {actual_rate:.4f} vs {expected_rate:.4f}"
            )
        else:
            print(f"   ✓ {split}: {actual_rate:.4f} ({data[f'{split}_y'].sum()} anomalies)")
    
    # 6. Sequence statistics
    print("\n6. Computing sequence statistics...")
    for split in ['train', 'val', 'test']:
        seqs = data[f'{split}_seqs']
        seq_lengths = [len(seq) for seq in seqs]
        
        stats = {
            'count': len(seq_lengths),
            'mean': np.mean(seq_lengths),
            'std': np.std(seq_lengths),
            'min': np.min(seq_lengths),
            'max': np.max(seq_lengths),
            'median': np.median(seq_lengths)
        }
        results["statistics"][f'{split}_seq_lengths'] = stats
        print(f"   {split}: mean={stats['mean']:.1f}, std={stats['std']:.1f}, "
              f"min={stats['min']}, max={stats['max']}")
    
    # 7. Template coverage
    print("\n7. Checking template coverage...")
    all_templates = set()
    for split in ['train', 'val', 'test']:
        for seq in data[f'{split}_seqs']:
            all_templates.update(seq)
    
    results["statistics"]['unique_templates_used'] = len(all_templates)
    results["statistics"]['total_templates'] = meta['num_templates']
    print(f"   ✓ Used {len(all_templates)} / {meta['num_templates']} templates")
    
    return results


def validate_bgl_split(split_file: str = "data/splits/bgl_split.npz",
                      meta_file: str = "data/splits/bgl_meta.json") -> Dict[str, Any]:
    """
    Validate BGL split.
    
    Returns:
        Dictionary with validation results and statistics
    """
    print("\n" + "=" * 60)
    print("VALIDATING BGL SPLIT")
    print("=" * 60)
    
    results = {
        "dataset": "bgl",
        "passed": True,
        "errors": [],
        "warnings": [],
        "statistics": {}
    }
    
    # Load split
    print(f"\n1. Loading {split_file}...")
    data = np.load(split_file, allow_pickle=True)
    
    # Load metadata
    with open(meta_file, 'r') as f:
        meta = json.load(f)
    
    print(f"   ✓ Loaded {len(data.keys())} arrays")
    
    # 2. Schema validation
    print("\n2. Schema Validation...")
    required_fields = [
        'train_line_range', 'val_line_range', 'test_line_range',
        'train_win_ids', 'val_win_ids', 'test_win_ids',
        'train_seqs', 'val_seqs', 'test_seqs',
        'train_line_ids', 'val_line_ids', 'test_line_ids',
        'train_y', 'val_y', 'test_y'
    ]
    
    for field in required_fields:
        if field not in data:
            results["errors"].append(f"Missing required field: {field}")
            results["passed"] = False
        else:
            print(f"   ✓ {field}: {data[field].shape}")
    
    # 3. Chronological order check
    print("\n3. Checking chronological order...")
    train_range = data['train_line_range']
    val_range = data['val_line_range']
    test_range = data['test_line_range']
    
    if train_range[1] > val_range[0]:
        results["errors"].append(f"Train/Val time overlap: {train_range} vs {val_range}")
        results["passed"] = False
    else:
        print(f"   ✓ Train range: [{train_range[0]}, {train_range[1]})")
    
    if val_range[1] > test_range[0]:
        results["errors"].append(f"Val/Test time overlap: {val_range} vs {test_range}")
        results["passed"] = False
    else:
        print(f"   ✓ Val range: [{val_range[0]}, {val_range[1]})")
        print(f"   ✓ Test range: [{test_range[0]}, {test_range[1]})")
    
    # 4. Window count verification
    print("\n4. Verifying window counts...")
    actual_counts = {
        "train_windows": len(data['train_y']),
        "val_windows": len(data['val_y']),
        "test_windows": len(data['test_y'])
    }
    expected_counts = meta['counts']
    
    for key in actual_counts:
        if actual_counts[key] != expected_counts[key]:
            results["errors"].append(
                f"{key} mismatch: {actual_counts[key]} != {expected_counts[key]}"
            )
            results["passed"] = False
        else:
            print(f"   ✓ {key}: {actual_counts[key]:,}")
    
    # 5. Anomaly rate verification
    print("\n5. Verifying anomaly rates...")
    for split in ['train', 'val', 'test']:
        actual_rate = data[f'{split}_y'].mean()
        expected_rate = meta['anomaly_rates'][split]
        diff = abs(actual_rate - expected_rate)
        
        if diff > 0.0001:
            results["warnings"].append(
                f"{split} anomaly rate diff: {actual_rate:.4f} vs {expected_rate:.4f}"
            )
        else:
            print(f"   ✓ {split}: {actual_rate:.4f} ({data[f'{split}_y'].sum()} anomalies)")
    
    # 6. Window sequence statistics
    print("\n6. Computing window sequence statistics...")
    for split in ['train', 'val', 'test']:
        seqs = data[f'{split}_seqs']
        seq_lengths = [len(seq) for seq in seqs]
        
        stats = {
            'count': len(seq_lengths),
            'mean': np.mean(seq_lengths),
            'std': np.std(seq_lengths),
            'min': np.min(seq_lengths),
            'max': np.max(seq_lengths),
            'median': np.median(seq_lengths)
        }
        results["statistics"][f'{split}_window_sizes'] = stats
        print(f"   {split}: mean={stats['mean']:.1f}, std={stats['std']:.1f}, "
              f"min={stats['min']}, max={stats['max']}")
    
    # 7. Template coverage
    print("\n7. Checking template coverage...")
    all_templates = set()
    for split in ['train', 'val', 'test']:
        for seq in data[f'{split}_seqs']:
            all_templates.update(seq)
    
    results["statistics"]['unique_templates_used'] = len(all_templates)
    results["statistics"]['total_templates'] = meta['num_templates']
    print(f"   ✓ Used {len(all_templates)} / {meta['num_templates']} templates")
    
    return results


def generate_validation_report(hdfs_results: Dict, bgl_results: Dict,
                               output_file: str = "docs/validation_report.md") -> None:
    """Generate validation report in markdown."""
    
    with open(output_file, 'w') as f:
        f.write("# Data Split Validation Report\n\n")
        f.write(f"**Generated:** {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        # Overall status
        f.write("## Overall Status\n\n")
        hdfs_status = "✅ PASSED" if hdfs_results['passed'] else "❌ FAILED"
        bgl_status = "✅ PASSED" if bgl_results['passed'] else "❌ FAILED"
        f.write(f"- **HDFS Split:** {hdfs_status}\n")
        f.write(f"- **BGL Split:** {bgl_status}\n\n")
        
        # HDFS validation
        f.write("## HDFS Validation\n\n")
        if hdfs_results['errors']:
            f.write("### ❌ Errors\n\n")
            for error in hdfs_results['errors']:
                f.write(f"- {error}\n")
            f.write("\n")
        
        if hdfs_results['warnings']:
            f.write("### ⚠️ Warnings\n\n")
            for warning in hdfs_results['warnings']:
                f.write(f"- {warning}\n")
            f.write("\n")
        
        f.write("### Statistics\n\n")
        for key, value in hdfs_results['statistics'].items():
            if isinstance(value, dict):
                f.write(f"**{key}:**\n")
                for k, v in value.items():
                    f.write(f"- {k}: {v}\n")
            else:
                f.write(f"- **{key}:** {value}\n")
        f.write("\n")
        
        # BGL validation
        f.write("## BGL Validation\n\n")
        if bgl_results['errors']:
            f.write("### ❌ Errors\n\n")
            for error in bgl_results['errors']:
                f.write(f"- {error}\n")
            f.write("\n")
        
        if bgl_results['warnings']:
            f.write("### ⚠️ Warnings\n\n")
            for warning in bgl_results['warnings']:
                f.write(f"- {warning}\n")
            f.write("\n")
        
        f.write("### Statistics\n\n")
        for key, value in bgl_results['statistics'].items():
            if isinstance(value, dict):
                f.write(f"**{key}:**\n")
                for k, v in value.items():
                    f.write(f"- {k}: {v}\n")
            else:
                f.write(f"- **{key}:** {value}\n")
    
    print(f"\n✅ Validation report saved: {output_file}")


if __name__ == '__main__':
    print("🔍 UNIFIED SPLIT VALIDATION\n")
    
    # Validate HDFS
    hdfs_results = validate_hdfs_split()
    
    # Validate BGL
    bgl_results = validate_bgl_split()
    
    # Generate report
    generate_validation_report(hdfs_results, bgl_results)
    
    # Final summary
    print("\n" + "=" * 60)
    print("VALIDATION SUMMARY")
    print("=" * 60)
    
    if hdfs_results['passed'] and bgl_results['passed']:
        print("✅ ALL VALIDATIONS PASSED")
        print("\nBoth splits are ready for experiments!")
    else:
        print("❌ SOME VALIDATIONS FAILED")
        print("\nPlease review errors above and regenerate splits if needed.")
    
    print("\n📄 Report: docs/validation_report.md")
