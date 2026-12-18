"""
Standardized I/O for experiment results and test set access logging.

Enforces the data contract from ke_hoach_agent_executable.md section 2.3:
- Validates required fields before saving
- Logs all test set accesses to runs/test_access.log
- Provides utilities for loading splits and saving run results

Usage:
    from common.io_contract import save_run, load_split, log_test_access
    
    # Load data (automatically logs if split='test')
    data = load_split('hdfs', 'test', dataset_path='data/splits')
    
    # Save run results (validates schema)
    save_run(
        run_dir='runs/lograg/hdfs/gpt4o_mini_drain/test/seed42',
        predictions_df=predictions_df,
        metrics=metrics_dict,
        cost=cost_dict,
        meta=meta_dict
    )
"""

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional
import numpy as np
import pandas as pd


# Required fields for each output file (as per data contract section 2.3)
REQUIRED_PREDICTIONS_COLS = ['unit_id', 'y_true', 'y_pred', 'y_score']
REQUIRED_METRICS_KEYS = ['precision', 'recall', 'f1', 'pr_auc', 'fpr', 'tp', 'fp', 'tn', 'fn']
REQUIRED_COST_KEYS = [
    'train_time_sec', 'infer_total_sec', 'throughput_sps', 
    'latency_mean_ms', 'latency_p95_ms', 'latency_n_warmup', 'latency_n_measured',
    'peak_vram_mb', 'peak_ram_mb', 'poll_interval_sec',
    'api_prompt_tokens', 'api_completion_tokens', 'api_calls', 
    'api_latency_mean_ms', 'api_cost_usd'
]
REQUIRED_META_KEYS = [
    'method', 'dataset', 'variant', 'split', 'seed', 
    'git_commit', 'hardware', 'versions', 'hyperparams', 'timestamp_utc'
]


def log_test_access(
    dataset: str,
    split: str,
    script_name: str,
    log_file: str = 'runs/test_access.log'
) -> None:
    """
    Log access to test set with timestamp, dataset, and git commit.
    
    Args:
        dataset: Dataset name ('hdfs', 'bgl')
        split: Split name ('train', 'val', 'test')
        script_name: Name of the script accessing the data
        log_file: Path to log file (default: runs/test_access.log)
        
    Example:
        >>> log_test_access('hdfs', 'test', 'run_lograg.py')
        # Appends to runs/test_access.log:
        # 2027-03-15T10:23:45Z | hdfs | test | run_lograg.py | abc1234
    """
    if split != 'test':
        return  # Only log test set access
    
    # Get git commit hash (run in repo root so it works from /kaggle/working too)
    try:
        repo_root = Path(__file__).resolve().parent.parent
        git_commit = subprocess.check_output(
            ['git', 'rev-parse', '--short', 'HEAD'],
            cwd=repo_root,
            stderr=subprocess.DEVNULL
        ).decode('utf-8').strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        git_commit = 'unknown'
    
    # Create log directory if needed
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Append log entry
    timestamp = datetime.now(timezone.utc).isoformat()
    log_entry = f"{timestamp} | {dataset} | {split} | {script_name} | {git_commit}\n"
    
    with open(log_path, 'a', encoding='utf-8') as f:
        f.write(log_entry)


def load_split(
    dataset: str,
    split: str,
    dataset_path: str = 'data/splits',
    caller_script: Optional[str] = None
) -> Dict[str, Any]:
    """
    Load unified split file and log access if split='test'.
    
    Args:
        dataset: Dataset name ('hdfs', 'bgl')
        split: Split name ('train', 'val', 'test')
        dataset_path: Path to splits directory
        caller_script: Name of calling script (for logging, auto-detected if None)
        
    Returns:
        Dictionary containing npz arrays and metadata
        
    Raises:
        FileNotFoundError: If split files don't exist
        
    Example:
        >>> data = load_split('hdfs', 'test')
        >>> print(data['test_y'].shape)
        (57507,)
    """
    # Auto-detect caller script if not provided
    if caller_script is None:
        import inspect
        frame = inspect.currentframe()
        if frame and frame.f_back:
            caller_script = Path(frame.f_back.f_code.co_filename).name
        else:
            caller_script = 'unknown'
    
    # Log test access
    log_test_access(dataset, split, caller_script)
    
    # Load npz file
    npz_path = Path(dataset_path) / f"{dataset}_split.npz"
    if not npz_path.exists():
        raise FileNotFoundError(f"Split file not found: {npz_path}")
    
    data = dict(np.load(npz_path, allow_pickle=True))
    
    # Load metadata
    meta_path = Path(dataset_path) / f"{dataset}_meta.json"
    if meta_path.exists():
        with open(meta_path, 'r', encoding='utf-8') as f:
            data['meta'] = json.load(f)
    
    return data


def validate_run_outputs(
    predictions_df: pd.DataFrame,
    metrics: Dict[str, Any],
    cost: Dict[str, Any],
    meta: Dict[str, Any]
) -> None:
    """
    Validate that all required fields are present before saving.
    
    Raises:
        ValueError: If required fields are missing or invalid
    """
    # Check predictions DataFrame
    missing_cols = set(REQUIRED_PREDICTIONS_COLS) - set(predictions_df.columns)
    if missing_cols:
        raise ValueError(f"predictions_df missing columns: {missing_cols}")
    
    # Check data types
    if not pd.api.types.is_integer_dtype(predictions_df['y_true']):
        raise ValueError("y_true must be integer type")
    if not pd.api.types.is_integer_dtype(predictions_df['y_pred']):
        raise ValueError("y_pred must be integer type")
    
    # Check metrics
    missing_metrics = set(REQUIRED_METRICS_KEYS) - set(metrics.keys())
    if missing_metrics:
        raise ValueError(f"metrics missing keys: {missing_metrics}")
    
    # Check cost
    missing_cost = set(REQUIRED_COST_KEYS) - set(cost.keys())
    if missing_cost:
        raise ValueError(f"cost missing keys: {missing_cost}")
    
    # Check meta
    missing_meta = set(REQUIRED_META_KEYS) - set(meta.keys())
    if missing_meta:
        raise ValueError(f"meta missing keys: {missing_meta}")


def save_run(
    run_dir: str,
    predictions_df: pd.DataFrame,
    metrics: Dict[str, Any],
    cost: Dict[str, Any],
    meta: Dict[str, Any],
    retrieval_log: Optional[pd.DataFrame] = None
) -> None:
    """
    Save run results following the data contract (section 2.3).
    
    Saves 4 required files:
    1. predictions.parquet
    2. metrics.json
    3. cost.json
    4. meta.json
    
    Optional:
    5. retrieval_log.jsonl (for LogRAG/LogRAG-TG)
    
    Args:
        run_dir: Directory to save results (e.g., 'runs/lograg/hdfs/gpt4o_mini_drain/test/seed42')
        predictions_df: DataFrame with columns: unit_id, y_true, y_pred, y_score
        metrics: Dict with P/R/F1/PR-AUC/FPR and confusion matrix values
        cost: Dict with timing, memory, and API cost metrics
        meta: Dict with method, dataset, variant, split, seed, git_commit, etc.
        retrieval_log: Optional DataFrame for LogRAG retrieval details
        
    Raises:
        ValueError: If validation fails
        
    Example:
        >>> save_run(
        ...     run_dir='runs/lograg/hdfs/gpt4o_mini/test/seed42',
        ...     predictions_df=pred_df,
        ...     metrics={'precision': 0.95, 'recall': 0.98, ...},
        ...     cost={'train_time_sec': 120.5, ...},
        ...     meta={'method': 'lograg', 'dataset': 'hdfs', ...}
        ... )
    """
    # Validate before saving
    validate_run_outputs(predictions_df, metrics, cost, meta)
    
    # Create directory
    run_path = Path(run_dir)
    run_path.mkdir(parents=True, exist_ok=True)
    
    # Save predictions (parquet for efficiency)
    predictions_df.to_parquet(
        run_path / 'predictions.parquet',
        index=False,
        engine='pyarrow'
    )
    
    # Save JSON files
    with open(run_path / 'metrics.json', 'w', encoding='utf-8') as f:
        json.dump(metrics, f, indent=2)
    
    with open(run_path / 'cost.json', 'w', encoding='utf-8') as f:
        json.dump(cost, f, indent=2)
    
    with open(run_path / 'meta.json', 'w', encoding='utf-8') as f:
        json.dump(meta, f, indent=2)
    
    # Save retrieval log if provided (LogRAG/LogRAG-TG only)
    if retrieval_log is not None:
        retrieval_log.to_json(
            run_path / 'retrieval_log.jsonl',
            orient='records',
            lines=True
        )


if __name__ == '__main__':
    # Test logging
    print("=== Testing test access logging ===")
    log_test_access('hdfs', 'test', 'test_io_contract.py')
    
    # Check log file
    log_path = Path('runs/test_access.log')
    if log_path.exists():
        print(f"Log file exists: {log_path}")
        with open(log_path, 'r') as f:
            print(f"Last entry: {f.readlines()[-1].strip()}")
    
    print("\n=== Testing validation ===")
    # Create valid test data
    predictions_df = pd.DataFrame({
        'unit_id': [0, 1, 2],
        'y_true': [0, 1, 1],
        'y_pred': [0, 1, 0],
        'y_score': [0.1, 0.9, 0.4]
    })
    
    metrics = {
        'precision': 1.0, 'recall': 0.5, 'f1': 0.667,
        'pr_auc': 0.75, 'fpr': 0.0,
        'tp': 1, 'fp': 0, 'tn': 1, 'fn': 1
    }
    
    cost = {
        'train_time_sec': 10.5, 'infer_total_sec': 2.3, 'throughput_sps': 1.3,
        'latency_mean_ms': 1.5, 'latency_p95_ms': 2.1,
        'latency_n_warmup': 10, 'latency_n_measured': 100,
        'peak_vram_mb': 5000.0, 'peak_ram_mb': 2000.0, 'poll_interval_sec': 0.1,
        'api_prompt_tokens': 1000, 'api_completion_tokens': 200,
        'api_calls': 3, 'api_latency_mean_ms': 150.0, 'api_cost_usd': 0.0003
    }
    
    meta = {
        'method': 'lograg', 'dataset': 'hdfs', 'variant': 'gpt4o_mini_drain',
        'split': 'test', 'seed': 42, 'git_commit': 'abc1234',
        'hardware': 'Kaggle T4x2', 'versions': {}, 'hyperparams': {},
        'timestamp_utc': datetime.now(timezone.utc).isoformat()
    }
    
    try:
        validate_run_outputs(predictions_df, metrics, cost, meta)
        print("✓ Validation passed")
    except ValueError as e:
        print(f"✗ Validation failed: {e}")