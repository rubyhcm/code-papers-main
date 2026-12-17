#!/usr/bin/env python3
"""
Simplified unit tests for common library (no external dependencies).
Run with: python tests/test_common_simple.py
"""

import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
from common import seeds, evaluate, profiler

print("="*60)
print("COMMON LIBRARY UNIT TESTS (Simplified)")
print("="*60)

passed = 0
failed = 0

# Test 1: Seeds reproducibility
print("\n[1/8] Testing seeds.set_seed()...")
try:
    seeds.set_seed(42)
    arr1 = np.random.rand(100)
    seeds.set_seed(42)
    arr2 = np.random.rand(100)
    np.testing.assert_array_equal(arr1, arr2)
    print("✓ Seeds produce reproducible results")
    passed += 1
except Exception as e:
    print(f"✗ FAILED: {e}")
    failed += 1

# Test 2: Evaluate perfect classification
print("\n[2/8] Testing evaluate.compute_metrics() - perfect...")
try:
    y_true = np.array([0, 0, 1, 1])
    y_pred = np.array([0, 0, 1, 1])
    y_scores = np.array([0.1, 0.2, 0.9, 0.8])
    metrics = evaluate.compute_metrics(y_true, y_pred, y_scores)
    assert metrics['f1'] == 1.0
    assert metrics['precision'] == 1.0
    assert metrics['recall'] == 1.0
    print(f"✓ Perfect classification: F1={metrics['f1']:.3f}")
    passed += 1
except Exception as e:
    print(f"✗ FAILED: {e}")
    failed += 1

# Test 3: Evaluate balanced
print("\n[3/8] Testing evaluate.compute_metrics() - balanced...")
try:
    y_true = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    y_pred = np.array([0, 0, 1, 1, 0, 0, 1, 1])
    y_scores = np.array([0.1, 0.2, 0.6, 0.7, 0.3, 0.4, 0.8, 0.9])
    metrics = evaluate.compute_metrics(y_true, y_pred, y_scores)
    assert metrics['precision'] == 0.5
    assert metrics['recall'] == 0.5
    assert metrics['f1'] == 0.5
    print(f"✓ Balanced classification: F1={metrics['f1']:.3f}")
    passed += 1
except Exception as e:
    print(f"✗ FAILED: {e}")
    failed += 1

# Test 4: Evaluate with PR-AUC
print("\n[4/8] Testing evaluate.compute_metrics() - PR-AUC...")
try:
    y_true = np.array([0, 0, 1, 1, 1])
    y_pred = np.array([0, 0, 1, 1, 0])
    y_scores = np.array([0.1, 0.2, 0.9, 0.8, 0.4])
    metrics = evaluate.compute_metrics(y_true, y_pred, y_scores)
    assert 'pr_auc' in metrics
    assert metrics['pr_auc'] is not None
    assert 0 <= metrics['pr_auc'] <= 1
    print(f"✓ PR-AUC computed: {metrics['pr_auc']:.3f}")
    passed += 1
except Exception as e:
    print(f"✗ FAILED: {e}")
    failed += 1

# Test 5: Profiler basic timing
print("\n[5/8] Testing profiler.Profiler() - timing...")
try:
    prof = profiler.Profiler()
    prof.start()
    time.sleep(0.1)
    prof.stop()
    assert 0.09 < prof.inference_time < 0.15
    print(f"✓ Profiler timing: {prof.inference_time:.3f}s")
    passed += 1
except Exception as e:
    print(f"✗ FAILED: {e}")
    failed += 1

# Test 6: Profiler throughput
print("\n[6/8] Testing profiler.Profiler() - throughput...")
try:
    prof = profiler.Profiler()
    prof.start()
    time.sleep(0.1)
    prof.stop()
    prof.num_samples = 100
    assert 500 < prof.throughput < 1500
    print(f"✓ Profiler throughput: {prof.throughput:.1f} samples/sec")
    passed += 1
except Exception as e:
    print(f"✗ FAILED: {e}")
    failed += 1

# Test 7: Integration - reproducible evaluation
print("\n[7/8] Testing integration - reproducible pipeline...")
try:
    seeds.set_seed(42)
    y_true1 = np.random.randint(0, 2, 100)
    y_pred1 = np.random.randint(0, 2, 100)
    metrics1 = evaluate.compute_metrics(y_true1, y_pred1)
    
    seeds.set_seed(42)
    y_true2 = np.random.randint(0, 2, 100)
    y_pred2 = np.random.randint(0, 2, 100)
    metrics2 = evaluate.compute_metrics(y_true2, y_pred2)
    
    assert metrics1['f1'] == metrics2['f1']
    print(f"✓ Reproducible: F1={metrics1['f1']:.3f} (both runs)")
    passed += 1
except Exception as e:
    print(f"✗ FAILED: {e}")
    failed += 1

# Test 8: Confusion matrix
print("\n[8/8] Testing evaluate.compute_metrics() - confusion matrix...")
try:
    y_true = np.array([0, 0, 1, 1])
    y_pred = np.array([0, 1, 0, 1])
    metrics = evaluate.compute_metrics(y_true, y_pred)
    assert metrics['tp'] == 1
    assert metrics['fp'] == 1
    assert metrics['tn'] == 1
    assert metrics['fn'] == 1
    print(f"✓ Confusion matrix: TP={metrics['tp']}, FP={metrics['fp']}, TN={metrics['tn']}, FN={metrics['fn']}")
    passed += 1
except Exception as e:
    print(f"✗ FAILED: {e}")
    failed += 1

# Summary
print("\n" + "="*60)
print(f"RESULTS: {passed}/{passed+failed} tests passed")
print("="*60)

if failed == 0:
    print("✅ ALL TESTS PASSED!")
    sys.exit(0)
else:
    print(f"❌ {failed} tests failed")
    sys.exit(1)
