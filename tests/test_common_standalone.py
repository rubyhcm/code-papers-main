#!/usr/bin/env python3
"""
Standalone test runner for common library (no pytest required).

Run with: python tests/test_common_standalone.py
"""

import json
import sys
import tempfile
import time
import traceback
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pandas as pd
from common import seeds, evaluate, profiler, io_contract, pricing, statistics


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
# Additional evaluate.py & profiler.py tests
# ============================================================================

def test_aggregate_line_to_unit():
    """Test D1 aggregation: any(pred) and max(score)."""
    units = [[0, 1, 2], [3, 4], [5]]
    preds = {0: 0, 1: 1, 2: 0, 3: 0, 4: 0, 5: 1}
    scores = {0: 0.1, 1: 0.9, 2: 0.3, 3: 0.2, 4: 0.1, 5: 0.95}
    yp, ys = evaluate.aggregate_line_to_unit(units, preds, scores)
    assert np.array_equal(yp, np.array([1, 0, 1], dtype=np.int8)), f"Unexpected yp: {yp}"
    assert np.allclose(ys, np.array([0.9, 0.2, 0.95], dtype=np.float32)), f"Unexpected ys: {ys}"


def test_measure_latency():
    """Test warmup + measured latency helper."""
    samples = list(range(30))
    stats = profiler.measure_latency(lambda x: x * 2, samples, n_warmup=5, n_measure=20, use_cuda=False)
    assert stats['n_warmup'] == 5 and stats['n_measured'] == 20
    assert stats['mean_ms'] >= 0.0 and stats['p95_ms'] >= stats['p50_ms']


# ============================================================================
# Test: io_contract.py
# ============================================================================

def _sample_run_payload():
    pred_df = pd.DataFrame({
        'unit_id': [0, 1, 2, 3],
        'y_true': np.array([0, 0, 1, 1], dtype=np.int64),
        'y_pred': np.array([0, 1, 1, 0], dtype=np.int64),
        'y_score': np.array([0.1, 0.6, 0.9, 0.4], dtype=np.float64),
    })
    metrics = evaluate.compute_metrics(pred_df['y_true'], pred_df['y_pred'], pred_df['y_score'])
    cost = {
        'train_time_sec': 1.2, 'infer_total_sec': 0.3, 'throughput_sps': 13.3,
        'latency_mean_ms': 0.5, 'latency_p95_ms': 0.8,
        'latency_n_warmup': 10, 'latency_n_measured': 100,
        'peak_vram_mb': 0.0, 'peak_ram_mb': 512.0, 'poll_interval_sec': 0.1,
        'api_prompt_tokens': 0, 'api_completion_tokens': 0, 'api_calls': 0,
        'api_latency_mean_ms': 0.0, 'api_cost_usd': 0.0,
    }
    meta = {
        'method': 'lightad', 'dataset': 'hdfs', 'variant': 'dt', 'split': 'val',
        'seed': 42, 'git_commit': 'abc1234', 'hardware': {'gpu': None},
        'versions': {'python': '3.13'}, 'hyperparams': {'criterion': 'gini'},
        'timestamp_utc': '2026-12-18T00:00:00Z',
    }
    return pred_df, metrics, cost, meta


def test_load_split():
    """Test load_split loads npz + meta JSON cleanly (val split does not touch test log)."""
    with tempfile.TemporaryDirectory() as tmp:
        np.savez(
            Path(tmp) / 'dummy_split.npz',
            val_seqs=np.array([np.array([0, 1]), np.array([1, 2])], dtype=object),
            val_y=np.array([0, 1], dtype=np.int8),
        )
        with open(Path(tmp) / 'dummy_meta.json', 'w') as f:
            json.dump({'dataset': 'dummy', 'num_templates': 3}, f)
        loaded = io_contract.load_split('dummy', 'val', dataset_path=tmp, caller_script='unit_test')
        assert 'val_y' in loaded and len(loaded['val_y']) == 2
        assert loaded['meta']['num_templates'] == 3


def test_validate_run_outputs():
    """Test validate_run_outputs accepts valid payloads and rejects missing keys."""
    pred_df, metrics, cost, meta = _sample_run_payload()
    io_contract.validate_run_outputs(pred_df, metrics, cost, meta)

    bad_metrics = dict(metrics)
    bad_metrics.pop('f1')
    try:
        io_contract.validate_run_outputs(pred_df, bad_metrics, cost, meta)
        raise AssertionError("Should have raised ValueError for missing metrics key")
    except ValueError:
        pass


def test_save_run():
    """Test save_run writes all 4 required files + optional retrieval_log.jsonl."""
    pred_df, metrics, cost, meta = _sample_run_payload()
    ret_df = pd.DataFrame([{'query_template': 'err <*>', 'llm_is_anomaly': 1}])
    with tempfile.TemporaryDirectory() as tmp:
        run_dir = Path(tmp) / 'run_test'
        io_contract.save_run(str(run_dir), pred_df, metrics, cost, meta, retrieval_log=ret_df)
        for fname in ('predictions.parquet', 'metrics.json', 'cost.json', 'meta.json', 'retrieval_log.jsonl'):
            assert (run_dir / fname).is_file(), f"Missing {fname}"
        # Verify test_access.log writes real git commit hash
        log_f = Path(tmp) / 'test_access.log'
        io_contract.log_test_access('hdfs', 'test', 'unit_test.py', log_file=str(log_f))
        entry = log_f.read_text().strip()
        assert 'hdfs | test | unit_test.py |' in entry and not entry.endswith('unknown'), f"Bad log: {entry}"


# ============================================================================
# Test: pricing.py
# ============================================================================

def test_load_pricing():
    """Test loading env/pricing.json."""
    cfg = pricing.load_pricing()
    assert 'models' in cfg and 'gpt-4o-mini-2024-07-18' in cfg['models']


def test_calculate_cost():
    """Test GPT-4o-mini exact USD cost calculation."""
    cfg = pricing.load_pricing()
    cost = pricing.calculate_cost('gpt-4o-mini-2024-07-18', 1_000_000, 1_000_000, cfg)
    assert abs(cost - 0.75) < 1e-6, f"Expected 0.75, got {cost}"
    assert pricing.calculate_cost('gpt-4o-mini-2024-07-18', 0, 0, cfg) == 0.0


def test_estimate_total_cost():
    """Test batch cost estimation."""
    cfg = pricing.load_pricing()
    est = pricing.estimate_total_cost('gpt-4o-mini-2024-07-18', 10000, 500, 200, cfg)
    assert abs(est['total_usd'] - 1.95) < 1e-2, f"Expected ~1.95, got {est}"
    assert est['per_sample_usd'] > 0


# ============================================================================
# Test: statistics.py
# ============================================================================

def test_statistics_suite():
    """Test Mann-Whitney U, Holm correction, Vargha-Delaney A12, and bootstrap CI."""
    s1 = np.array([0.99, 0.98, 0.99, 0.97, 0.98])
    s2 = np.array([0.80, 0.82, 0.79, 0.81, 0.80])
    mw = statistics.mannwhitneyu_test(s1, s2)
    assert mw['p_value'] < 0.05
    a12 = statistics.vargha_delaney_a12(s1, s2)
    assert a12 == 1.0 and statistics.effect_size_interpretation(a12) == 'large'
    holm = statistics.holm_correction([0.001, 0.04, 0.2], alpha=0.05)
    assert holm['significant'] == [True, False, False] and holm['rejected'] == 1
    ci = statistics.bootstrap_ci(s1, n_bootstrap=200)
    assert ci['ci_lower'] <= ci['estimate'] <= ci['ci_upper']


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
    runner.run_test(test_aggregate_line_to_unit, "test_aggregate_line_to_unit")
    
    # Profiler tests
    print("\n--- Testing: profiler.py ---")
    runner.run_test(test_profiler_basic_timing, "test_profiler_basic_timing")
    runner.run_test(test_profiler_throughput, "test_profiler_throughput")
    runner.run_test(test_profiler_multiple_runs, "test_profiler_multiple_runs")
    runner.run_test(test_profiler_zero_time_handling, "test_profiler_zero_time_handling")
    runner.run_test(test_measure_latency, "test_measure_latency")
    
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
    
    # Statistics tests
    print("\n--- Testing: statistics.py ---")
    runner.run_test(test_statistics_suite, "test_statistics_suite")
    
    # Integration tests
    print("\n--- Testing: Integration ---")
    runner.run_test(test_full_evaluation_pipeline, "test_full_evaluation_pipeline")
    runner.run_test(test_reproducible_evaluation, "test_reproducible_evaluation")
    
    # Report
    success = runner.report()
    
    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())
