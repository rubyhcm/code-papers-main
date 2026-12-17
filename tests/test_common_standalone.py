#!/usr/bin/env python3
"""
Standalone test runner for common library (no pytest required).

Run with: python tests/test_common_standalone.py
"""

import sys
import time
import traceback
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
from common import seeds, evaluate, profiler, io_contract, pricing


class TestRunner:
    """Simple test runner."""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.skipped = 0
        self.failures = []
    
    def run_test(self, test_func, test_name):
        """Run a single test."""
        try:
            test_func()
            self.passed += 1
            print(f"✓ {test_name}")
            return True
        except Exception as e:
            self.failed += 1
            self.failures.append((test_name, e, traceback.format_exc()))
            print(f"✗ {test_name}: {e}")
            return False
    
    def skip_test(self, test_name, reason):
        """Skip a test."""
        self.skipped += 1
        print(f"⊘ {test_name} (skipped: {reason})")
    
    def report(self):
        """Print test report."""
        total = self.passed + self.failed + self.skipped
        print(f"\n{'='*60}")
        print(f"Test Results: {self.passed}/{total} passed")
        print(f"{'='*60}")
        print(f"✓ Passed:  {self.passed}")
        print(f"✗ Failed:  {self.failed}")
        print(f"⊘ Skipped: {self.skipped}")
        
        if self.failures:
            print(f"\n{'='*60}")
            print("FAILURES:")
            print(f"{'='*60}")
            for name, error, tb in self.failures:
                print(f"\n{name}:")
                print(tb)
        
        return self.failed == 0


# ============================================================================
# Test: seeds.py
# ============================================================================

def test_set_seed_numpy_reproducibility():
    """Test that set_seed produces identical numpy random numbers."""
    seeds.set_seed(42)
    arr1 = np.random.rand(100)
    
    seeds.set_seed(42)
    arr2 = np.random.rand(100)
    
    np.testing.assert_array_equal(arr1, arr2)


def test_set_seed_different_seeds():
    """Test that different seeds produce different results."""
    seeds.set_seed(42)
    arr1 = np.random.rand(100)
    
    seeds.set_seed(123)
    arr2 = np.random.rand(100)
    
    assert not np.allclose(arr1, arr2), "Different seeds should produce different results"


def test_set_seed_with_random():
    """Test Python random module seed setting."""
    import random
    
    seeds.set_seed(42)
    vals1 = [random.random() for _ in range(100)]
    
    seeds.set_seed(42)
    vals2 = [random.random() for _ in range(100)]
    
    assert vals1 == vals2, "Same seed should produce same random values"


# ============================================================================
# Test: evaluate.py
# ============================================================================

def test_compute_metrics_perfect_classification():
    """Test metrics on perfect classification."""
    y_true = np.array([0, 0, 1, 1])
    y_pred = np.array([0, 0, 1, 1])
    y_scores = np.array([0.1, 0.2, 0.9, 0.8])
    
    metrics = evaluate.compute_metrics(y_true, y_pred, y_scores)
    
    assert metrics['precision'] == 1.0, f"Expected precision 1.0, got {metrics['precision']}"
    assert metrics['recall'] == 1.0, f"Expected recall 1.0, got {metrics['recall']}"
    assert metrics['f1'] == 1.0, f"Expected F1 1.0, got {metrics['f1']}"
    # Note: accuracy not in API, check TP/TN instead
    assert metrics['tp'] == 2
    assert metrics['tn'] == 2


def test_compute_metrics_all_wrong():
    """Test metrics on completely wrong classification."""
    y_true = np.array([0, 0, 1, 1])
    y_pred = np.array([1, 1, 0, 0])
    y_scores = np.array([0.9, 0.8, 0.1, 0.2])
    
    metrics = evaluate.compute_metrics(y_true, y_pred, y_scores)
    
    assert metrics['precision'] == 0.0
    assert metrics['recall'] == 0.0
    assert metrics['f1'] == 0.0
    assert metrics['tp'] == 0
    assert metrics['fp'] == 2
    assert metrics['fn'] == 2


def test_compute_metrics_balanced():
    """Test metrics on balanced classification."""
    y_true = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    y_pred = np.array([0, 0, 1, 1, 0, 0, 1, 1])
    y_scores = np.array([0.1, 0.2, 0.6, 0.7, 0.3, 0.4, 0.8, 0.9])
    
    metrics = evaluate.compute_metrics(y_true, y_pred, y_scores)
    
    # Precision = 2/(2+2) = 0.5, Recall = 2/(2+2) = 0.5
    assert metrics['precision'] == 0.5
    assert metrics['recall'] == 0.5
    assert metrics['f1'] == 0.5
    # Check confusion matrix
    assert metrics['tp'] == 2
    assert metrics['fp'] == 2
    assert metrics['tn'] == 2
    assert metrics['fn'] == 2


def test_compute_metrics_with_pr_auc():
    """Test that PR-AUC is computed when scores provided."""
    y_true = np.array([0, 0, 1, 1, 1])
    y_pred = np.array([0, 0, 1, 1, 0])
    y_scores = np.array([0.1, 0.2, 0.9, 0.8, 0.4])
    
    metrics = evaluate.compute_metrics(y_true, y_pred, y_scores)
    
    assert 'pr_auc' in metrics, "PR-AUC should be computed"
    assert 0 <= metrics['pr_auc'] <= 1, f"PR-AUC should be in [0,1], got {metrics['pr_auc']}"


def test_compute_metrics_no_positive_predictions():
    """Test metrics when no positive predictions."""
    y_true = np.array([0, 0, 1, 1])
    y_pred = np.array([0, 0, 0, 0])
    y_scores = np.array([0.1, 0.2, 0.3, 0.4])
    
    metrics = evaluate.compute_metrics(y_true, y_pred, y_scores)
    
    # Should handle division by zero gracefully
    assert metrics['precision'] == 0.0
    assert metrics['recall'] == 0.0
    assert metrics['f1'] == 0.0


# ============================================================================
# Test: profiler.py
# ============================================================================

def test_profiler_basic_timing():
    """Test basic start/stop timing."""
    prof = profiler.Profiler()
    
    prof.start()
    time.sleep(0.1)  # Simulate work
    prof.stop()
    
    assert prof.inference_time >= 0.1, f"Expected time >= 0.1s, got {prof.inference_time}"
    assert prof.inference_time < 0.2, f"Expected time < 0.2s, got {prof.inference_time}"


def test_profiler_throughput():
    """Test throughput calculation."""
    prof = profiler.Profiler()
    
    prof.start()
    time.sleep(0.1)
    prof.stop()
    
    # Assume 100 samples processed
    prof.num_samples = 100
    
    # Throughput should be ~1000 samples/sec
    throughput = prof.num_samples / prof.inference_time if prof.inference_time > 0 else 0
    assert 500 < throughput < 1500, f"Expected throughput 500-1500, got {throughput}"


def test_profiler_multiple_runs():
    """Test that profiler can be reused."""
    prof = profiler.Profiler()
    
    # First run
    prof.start()
    time.sleep(0.05)
    prof.stop()
    time1 = prof.inference_time
    
    # Second run
    prof.start()
    time.sleep(0.05)
    prof.stop()
    time2 = prof.inference_time
    
    # Both should be ~0.05s
    assert 0.04 < time1 < 0.1, f"First run time out of range: {time1}"
    assert 0.04 < time2 < 0.1, f"Second run time out of range: {time2}"


def test_profiler_zero_time_handling():
    """Test that profiler handles very fast operations."""
    prof = profiler.Profiler()
    
    prof.start()
    # No sleep - immediate stop
    prof.stop()
    
    # Should not crash, time should be small
    assert prof.inference_time >= 0
    assert prof.inference_time < 0.01


# ============================================================================
# Test: io_contract.py
# ============================================================================

def test_validate_split_valid():
    """Test validation of valid split."""
    split = {
        'train_seqs': np.array([[1, 2, 3], [4, 5, 6]]),
        'train_y': np.array([0, 1]),
        'val_seqs': np.array([[7, 8, 9]]),
        'val_y': np.array([0]),
        'test_seqs': np.array([[10, 11, 12]]),
        'test_y': np.array([1]),
    }
    
    # Should not raise
    io_contract.validate_split(split)


def test_validate_split_length_mismatch():
    """Test validation fails on length mismatch."""
    split = {
        'train_seqs': np.array([[1, 2, 3], [4, 5, 6]]),
        'train_y': np.array([0]),  # Length mismatch!
        'val_seqs': np.array([[7, 8, 9]]),
        'val_y': np.array([0]),
        'test_seqs': np.array([[10, 11, 12]]),
        'test_y': np.array([1]),
    }
    
    try:
        io_contract.validate_split(split)
        raise AssertionError("Should have raised ValueError")
    except ValueError:
        pass  # Expected


def test_validate_meta_valid():
    """Test validation of valid metadata."""
    meta = {
        'num_templates': 100,
        'dataset': 'HDFS',
        'version': '1.0',
    }
    
    # Should not raise
    io_contract.validate_meta(meta)


def test_validate_labels_binary():
    """Test that labels are binary (0/1)."""
    labels = np.array([0, 1, 0, 1, 1])
    
    # Should not raise
    io_contract.validate_labels(labels)


def test_validate_labels_invalid():
    """Test validation fails on non-binary labels."""
    labels = np.array([0, 1, 2, 3])  # Has 2, 3
    
    try:
        io_contract.validate_labels(labels)
        raise AssertionError("Should have raised ValueError")
    except ValueError:
        pass  # Expected


# ============================================================================
# Test: pricing.py
# ============================================================================

def test_estimate_gpt_cost():
    """Test GPT-4o-mini cost estimation."""
    input_tokens = 1000
    output_tokens = 100
    
    cost = pricing.estimate_gpt_cost(input_tokens, output_tokens)
    
    # GPT-4o-mini: $0.15/1M input, $0.60/1M output
    expected = (1000 * 0.15 / 1_000_000) + (100 * 0.60 / 1_000_000)
    
    assert abs(cost - expected) < 1e-6, f"Expected cost {expected}, got {cost}"


def test_estimate_gpt_cost_zero():
    """Test cost with zero tokens."""
    cost = pricing.estimate_gpt_cost(0, 0)
    assert cost == 0.0


def test_estimate_kaggle_cost():
    """Test Kaggle GPU cost estimation."""
    hours = 2.5
    
    cost = pricing.estimate_kaggle_cost(hours)
    
    # Kaggle T4: free for 30h/week
    assert cost >= 0


def test_estimate_total_experiment_cost():
    """Test total experiment cost estimation."""
    # 5 seeds × 2 LLM variants × 1000 samples
    total_tokens = 10 * 1000 * 500
    
    cost = pricing.estimate_total_cost(
        total_tokens=total_tokens,
        gpu_hours=5.0
    )
    
    assert cost > 0
    assert isinstance(cost, float)


# ============================================================================
# Integration Tests
# ============================================================================

def test_full_evaluation_pipeline():
    """Test complete evaluation pipeline."""
    # Set seed
    seeds.set_seed(42)
    
    # Generate synthetic data
    n_samples = 1000
    y_true = np.random.randint(0, 2, n_samples)
    y_scores = np.random.rand(n_samples)
    y_pred = (y_scores > 0.5).astype(int)
    
    # Profile evaluation
    prof = profiler.Profiler()
    prof.start()
    
    metrics = evaluate.compute_metrics(y_true, y_pred, y_scores)
    
    prof.stop()
    
    # Validate results
    assert 'f1' in metrics
    assert 'precision' in metrics
    assert 'recall' in metrics
    assert prof.inference_time > 0


def test_reproducible_evaluation():
    """Test that evaluation is reproducible with same seed."""
    seeds.set_seed(42)
    y_true1 = np.random.randint(0, 2, 100)
    y_pred1 = np.random.randint(0, 2, 100)
    metrics1 = evaluate.compute_metrics(y_true1, y_pred1)
    
    seeds.set_seed(42)
    y_true2 = np.random.randint(0, 2, 100)
    y_pred2 = np.random.randint(0, 2, 100)
    metrics2 = evaluate.compute_metrics(y_true2, y_pred2)
    
    assert metrics1['f1'] == metrics2['f1']
    assert metrics1['precision'] == metrics2['precision']
    assert metrics1['recall'] == metrics2['recall']


# ============================================================================
# Main
# ============================================================================

def main():
    """Run all tests."""
    print("="*60)
    print("COMMON LIBRARY UNIT TESTS")
    print("="*60)
    
    runner = TestRunner()
    
    # Seeds tests
    print("\n--- Testing: seeds.py ---")
    runner.run_test(test_set_seed_numpy_reproducibility, "test_set_seed_numpy_reproducibility")
    runner.run_test(test_set_seed_different_seeds, "test_set_seed_different_seeds")
    runner.run_test(test_set_seed_with_random, "test_set_seed_with_random")
    
    # Evaluate tests
    print("\n--- Testing: evaluate.py ---")
    runner.run_test(test_compute_metrics_perfect_classification, "test_compute_metrics_perfect_classification")
    runner.run_test(test_compute_metrics_all_wrong, "test_compute_metrics_all_wrong")
    runner.run_test(test_compute_metrics_balanced, "test_compute_metrics_balanced")
    runner.run_test(test_compute_metrics_with_pr_auc, "test_compute_metrics_with_pr_auc")
    runner.run_test(test_compute_metrics_no_positive_predictions, "test_compute_metrics_no_positive_predictions")
    
    # Profiler tests
    print("\n--- Testing: profiler.py ---")
    runner.run_test(test_profiler_basic_timing, "test_profiler_basic_timing")
    runner.run_test(test_profiler_throughput, "test_profiler_throughput")
    runner.run_test(test_profiler_multiple_runs, "test_profiler_multiple_runs")
    runner.run_test(test_profiler_zero_time_handling, "test_profiler_zero_time_handling")
    
    # IO contract tests
    print("\n--- Testing: io_contract.py ---")
    runner.run_test(test_load_split, "test_load_split")
    runner.run_test(test_save_run, "test_save_run")
    runner.run_test(test_validate_run_outputs, "test_validate_run_outputs")
    
    # Pricing tests
    print("\n--- Testing: pricing.py ---")
    runner.run_test(test_estimate_total_cost, "test_estimate_total_cost")
    runner.run_test(test_calculate_cost, "test_calculate_cost")
    runner.run_test(test_load_pricing, "test_load_pricing")
    
    # Integration tests
    print("\n--- Testing: Integration ---")
    runner.run_test(test_full_evaluation_pipeline, "test_full_evaluation_pipeline")
    runner.run_test(test_reproducible_evaluation, "test_reproducible_evaluation")
    
    # Report
    success = runner.report()
    
    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())
