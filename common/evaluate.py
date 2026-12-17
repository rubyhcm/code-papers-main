"""
Unified evaluation metrics for log anomaly detection.

Provides standard metrics (Precision, Recall, F1, PR-AUC, FPR) with consistent
handling of edge cases and aggregation from line-level to unit-level predictions.

Usage:
    from common.evaluate import compute_metrics, aggregate_line_to_unit
    
    # Line-level predictions
    line_preds = {0: 0, 1: 1, 2: 0, ...}
    line_scores = {0: 0.1, 1: 0.9, 2: 0.3, ...}
    
    # Aggregate to block/window level
    unit_line_ids = [[0, 1, 2], [3, 4], ...]  # Lines in each unit
    y_pred, y_score = aggregate_line_to_unit(unit_line_ids, line_preds, line_scores)
    
    # Compute metrics
    metrics = compute_metrics(y_true, y_pred, y_score)
"""

from typing import Dict, List, Optional, Tuple, Any
import numpy as np
from sklearn.metrics import (
    precision_score, 
    recall_score, 
    f1_score, 
    average_precision_score,
    confusion_matrix
)


def aggregate_line_to_unit(
    unit_line_ids: List[List[int]],
    line_pred_map: Dict[int, int],
    line_score_map: Optional[Dict[int, float]] = None
) -> Tuple[np.ndarray, Optional[np.ndarray]]:
    """
    Aggregate line-level predictions to unit-level (block/window).
    
    Uses "any" aggregation for binary predictions (unit is anomaly if ANY line is),
    and "max" aggregation for scores (unit score is max line score).
    
    Args:
        unit_line_ids: List of line ID lists, where unit_line_ids[i] contains
                       all line IDs belonging to unit i
        line_pred_map: Dictionary mapping line_id -> prediction (0 or 1)
        line_score_map: Optional dictionary mapping line_id -> anomaly score
        
    Returns:
        Tuple of (y_pred, y_score):
        - y_pred: np.ndarray of shape (n_units,) with binary predictions
        - y_score: np.ndarray of shape (n_units,) with scores, or None if no scores
        
    Example:
        >>> unit_line_ids = [[0, 1, 2], [3, 4], [5]]
        >>> line_preds = {0: 0, 1: 1, 2: 0, 3: 0, 4: 0, 5: 1}
        >>> line_scores = {0: 0.1, 1: 0.9, 2: 0.3, 3: 0.2, 4: 0.1, 5: 0.95}
        >>> y_pred, y_score = aggregate_line_to_unit(unit_line_ids, line_preds, line_scores)
        >>> y_pred
        array([1, 0, 1])  # Unit 0 has anomaly (line 1), Unit 1 all normal, Unit 2 anomaly
        >>> y_score
        array([0.9, 0.2, 0.95])  # Max score per unit
    """
    n_units = len(unit_line_ids)
    y_pred = np.zeros(n_units, dtype=np.int8)
    y_score = None if line_score_map is None else np.zeros(n_units, dtype=np.float32)
    
    for unit_idx, line_ids in enumerate(unit_line_ids):
        # Binary prediction: ANY line is anomaly -> unit is anomaly
        unit_preds = [line_pred_map.get(lid, 0) for lid in line_ids]
        y_pred[unit_idx] = 1 if any(unit_preds) else 0
        
        # Score aggregation: MAX score
        if line_score_map is not None:
            unit_scores = [line_score_map.get(lid, 0.0) for lid in line_ids]
            y_score[unit_idx] = max(unit_scores) if unit_scores else 0.0
    
    return y_pred, y_score


def compute_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_score: Optional[np.ndarray] = None
) -> Dict[str, Any]:
    """
    Compute standard anomaly detection metrics.
    
    Metrics:
    - precision: TP / (TP + FP), with zero_division=0
    - recall: TP / (TP + FN), with zero_division=0
    - f1: 2 * (precision * recall) / (precision + recall), with zero_division=0
    - pr_auc: Area under Precision-Recall curve (requires y_score with both classes)
    - fpr: FP / (FP + TN), false positive rate
    - tp, fp, tn, fn: Confusion matrix values
    
    Args:
        y_true: Ground truth labels (0=normal, 1=anomaly)
        y_pred: Predicted labels (0=normal, 1=anomaly)
        y_score: Optional anomaly scores (higher = more likely anomaly)
        
    Returns:
        Dictionary with all metrics. pr_auc is None if:
        - y_score is None
        - y_score contains NaN values
        - y_true contains only one class
        
    Example:
        >>> y_true = np.array([0, 0, 1, 1, 1])
        >>> y_pred = np.array([0, 0, 1, 1, 0])
        >>> y_score = np.array([0.1, 0.2, 0.9, 0.8, 0.4])
        >>> metrics = compute_metrics(y_true, y_pred, y_score)
        >>> print(f"F1: {metrics['f1']:.3f}")
        F1: 0.800
        >>> print(f"PR-AUC: {metrics['pr_auc']:.3f}")
        PR-AUC: 0.933
    """
    # Ensure numpy arrays
    y_true = np.asarray(y_true, dtype=np.int8)
    y_pred = np.asarray(y_pred, dtype=np.int8)
    
    # Basic metrics with zero_division=0 for edge cases
    precision = precision_score(y_true, y_pred, zero_division=0)
    recall = recall_score(y_true, y_pred, zero_division=0)
    f1 = f1_score(y_true, y_pred, zero_division=0)
    
    # Confusion matrix
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    
    # False positive rate: FP / (FP + TN)
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    
    # PR-AUC (requires scores and both classes present)
    pr_auc = None
    if y_score is not None:
        y_score = np.asarray(y_score, dtype=np.float32)
        # Check if valid: no NaN, both classes present
        has_both_classes = len(np.unique(y_true)) == 2
        no_nan = not np.any(np.isnan(y_score))
        
        if has_both_classes and no_nan:
            try:
                pr_auc = average_precision_score(y_true, y_score)
            except (ValueError, ZeroDivisionError):
                pr_auc = None
    
    return {
        'precision': float(precision),
        'recall': float(recall),
        'f1': float(f1),
        'pr_auc': float(pr_auc) if pr_auc is not None else None,
        'fpr': float(fpr),
        'tp': int(tp),
        'fp': int(fp),
        'tn': int(tn),
        'fn': int(fn)
    }


if __name__ == '__main__':
    # Test cases
    print("=== Test 1: Perfect predictions ===")
    y_true = np.array([0, 0, 1, 1, 1])
    y_pred = np.array([0, 0, 1, 1, 1])
    y_score = np.array([0.1, 0.2, 0.9, 0.95, 0.85])
    metrics = compute_metrics(y_true, y_pred, y_score)
    print(f"P: {metrics['precision']:.3f}, R: {metrics['recall']:.3f}, "
          f"F1: {metrics['f1']:.3f}, PR-AUC: {metrics['pr_auc']:.3f}")
    
    print("\n=== Test 2: Some errors ===")
    y_pred = np.array([0, 0, 1, 1, 0])  # 1 FN
    metrics = compute_metrics(y_true, y_pred, y_score)
    print(f"P: {metrics['precision']:.3f}, R: {metrics['recall']:.3f}, "
          f"F1: {metrics['f1']:.3f}, FPR: {metrics['fpr']:.3f}")
    print(f"TP: {metrics['tp']}, FP: {metrics['fp']}, "
          f"TN: {metrics['tn']}, FN: {metrics['fn']}")
    
    print("\n=== Test 3: All normal (edge case) ===")
    y_true = np.array([0, 0, 0, 0])
    y_pred = np.array([0, 0, 0, 0])
    metrics = compute_metrics(y_true, y_pred)
    print(f"P: {metrics['precision']:.3f}, R: {metrics['recall']:.3f}, "
          f"F1: {metrics['f1']:.3f}, PR-AUC: {metrics['pr_auc']}")
    
    print("\n=== Test 4: Aggregation ===")
    unit_line_ids = [[0, 1, 2], [3, 4], [5, 6, 7, 8]]
    line_preds = {0: 0, 1: 1, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 1}
    line_scores = {i: 0.1 + i * 0.1 for i in range(9)}
    line_scores[1] = 0.95
    line_scores[8] = 0.92
    
    y_pred_agg, y_score_agg = aggregate_line_to_unit(unit_line_ids, line_preds, line_scores)
    print(f"Aggregated predictions: {y_pred_agg}")
    print(f"Aggregated scores: {y_score_agg}")
    print(f"Unit 0: {unit_line_ids[0]} -> pred={y_pred_agg[0]} (has anomaly at line 1)")
    print(f"Unit 1: {unit_line_ids[1]} -> pred={y_pred_agg[1]} (all normal)")
    print(f"Unit 2: {unit_line_ids[2]} -> pred={y_pred_agg[2]} (has anomaly at line 8)")
