"""
Unit tests for common library modules.

Test coverage:
- seeds.py: Reproducibility & seed setting
- evaluate.py: Metric computation
- profiler.py: Performance profiling
- io_contract.py: Data validation
- pricing.py: Cost estimation

Run with: pytest tests/test_common.py -v
"""

import pytest
import numpy as np
import sys
import time
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from common import seeds, evaluate, profiler, io_contract, pricing


# ============================================================================
# Test: seeds.py - Reproducibility
# ============================================================================

class TestSeeds:
    """Test random seed management."""
    
    def test_set_seed_numpy_reproducibility(self):
        """Test that set_seed produces identical numpy random numbers."""
        seeds.set_seed(42)
        arr1 = np.random.rand(100)
        
        seeds.set_seed(42)
        arr2 = np.random.rand(100)
        
        np.testing.assert_array_equal(arr1, arr2)
    
    def test_set_seed_different_seeds(self):
        """Test that different seeds produce different results."""
        seeds.set_seed(42)
        arr1 = np.random.rand(100)
        
        seeds.set_seed(123)
        arr2 = np.random.rand(100)
        
        assert not np.allclose(arr1, arr2)
    
    def test_set_seed_with_torch(self):
        """Test torch seed setting if torch is available."""
        try:
            import torch
            seeds.set_seed(42)
            t1 = torch.rand(100)
            
            seeds.set_seed(42)
            t2 = torch.rand(100)
            
            torch.testing.assert_close(t1, t2)
        except ImportError:
            pytest.skip("PyTorch not available")
    
    def test_set_seed_with_random(self):
        """Test Python random module seed setting."""
        import random
        
        seeds.set_seed(42)
        vals1 = [random.random() for _ in range(100)]
        
        seeds.set_seed(42)
        vals2 = [random.random() for _ in range(100)]
        
        assert vals1 == vals2


# ============================================================================
# Test: evaluate.py - Metrics
# ============================================================================

class TestEvaluate:
    """Test metric computation functions."""
    
    def test_compute_metrics_perfect_classification(self):
        """Test metrics on perfect classification."""
        y_true = np.array([0, 0, 1, 1])
        y_pred = np.array([0, 0, 1, 1])
        y_scores = np.array([0.1, 0.2, 0.9, 0.8])
        
        metrics = evaluate.compute_metrics(y_true, y_pred, y_scores)
        
        assert metrics['precision'] == 1.0
        assert metrics['recall'] == 1.0
        assert metrics['f1'] == 1.0
        assert metrics['accuracy'] == 1.0
    
    def test_compute_metrics_all_wrong(self):
        """Test metrics on completely wrong classification."""
        y_true = np.array([0, 0, 1, 1])
        y_pred = np.array([1, 1, 0, 0])
        y_scores = np.array([0.9, 0.8, 0.1, 0.2])
        
        metrics = evaluate.compute_metrics(y_true, y_pred, y_scores)
        
        assert metrics['precision'] == 0.0
        assert metrics['recall'] == 0.0
        assert metrics['f1'] == 0.0
        assert metrics['accuracy'] == 0.0
    
    def test_compute_metrics_balanced(self):
        """Test metrics on balanced classification."""
        y_true = np.array([0, 0, 0, 0, 1, 1, 1, 1])
        y_pred = np.array([0, 0, 1, 1, 0, 0, 1, 1])
        y_scores = np.array([0.1, 0.2, 0.6, 0.7, 0.3, 0.4, 0.8, 0.9])
        
        metrics = evaluate.compute_metrics(y_true, y_pred, y_scores)
        
        # Precision = 2/(2+2) = 0.5, Recall = 2/(2+2) = 0.5
        assert metrics['precision'] == 0.5
        assert metrics['recall'] == 0.5
        assert metrics['f1'] == 0.5
        assert metrics['accuracy'] == 0.5
    
    def test_compute_metrics_with_pr_auc(self):
        """Test that PR-AUC is computed when scores provided."""
        y_true = np.array([0, 0, 1, 1, 1])
        y_pred = np.array([0, 0, 1, 1, 0])
        y_scores = np.array([0.1, 0.2, 0.9, 0.8, 0.4])
        
        metrics = evaluate.compute_metrics(y_true, y_pred, y_scores)
        
        assert 'pr_auc' in metrics
        assert 0 <= metrics['pr_auc'] <= 1
    
    def test_compute_metrics_no_positive_predictions(self):
        """Test metrics when no positive predictions."""
        y_true = np.array([0, 0, 1, 1])
        y_pred = np.array([0, 0, 0, 0])
        y_scores = np.array([0.1, 0.2, 0.3, 0.4])
        
        metrics = evaluate.compute_metrics(y_true, y_pred, y_scores)
        
        # Should handle division by zero gracefully
        assert metrics['precision'] == 0.0
        assert metrics['recall'] == 0.0
        assert metrics['f1'] == 0.0
    
    def test_compute_metrics_no_positive_labels(self):
        """Test metrics when no positive labels in ground truth."""
        y_true = np.array([0, 0, 0, 0])
        y_pred = np.array([0, 0, 1, 1])
        y_scores = np.array([0.1, 0.2, 0.9, 0.8])
        
        metrics = evaluate.compute_metrics(y_true, y_pred, y_scores)
        
        # Recall is undefined (0/0), should be handled gracefully
        assert metrics['precision'] == 0.0
        assert 'recall' in metrics
        assert 'f1' in metrics


# ============================================================================
# Test: profiler.py - Performance Profiling
# ============================================================================

class TestProfiler:
    """Test performance profiling."""
    
    def test_profiler_basic_timing(self):
        """Test basic start/stop timing."""
        prof = profiler.Profiler()
        
        prof.start()
        time.sleep(0.1)  # Simulate work
        prof.stop()
        
        assert prof.inference_time >= 0.1
        assert prof.inference_time < 0.2
    
    def test_profiler_throughput(self):
        """Test throughput calculation."""
        prof = profiler.Profiler()
        
        prof.start()
        time.sleep(0.1)
        prof.stop()
        
        # Assume 100 samples processed
        prof.num_samples = 100
        
        # Throughput should be ~1000 samples/sec
        assert prof.throughput > 500
        assert prof.throughput < 1500
    
    def test_profiler_multiple_runs(self):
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
        assert 0.04 < time1 < 0.1
        assert 0.04 < time2 < 0.1
    
    def test_profiler_zero_time_handling(self):
        """Test that profiler handles very fast operations."""
        prof = profiler.Profiler()
        
        prof.start()
        # No sleep - immediate stop
        prof.stop()
        
        # Should not crash, time should be small
        assert prof.inference_time >= 0
        assert prof.inference_time < 0.01


# ============================================================================
# Test: io_contract.py - Data Validation
# ============================================================================

class TestIOContract:
    """Test data validation and contracts."""
    
    def test_validate_split_valid(self):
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
    
    def test_validate_split_missing_key(self):
        """Test validation fails on missing key."""
        split = {
            'train_seqs': np.array([[1, 2, 3]]),
            'train_y': np.array([0]),
            # Missing val_seqs, val_y, test_seqs, test_y
        }
        
        with pytest.raises((ValueError, KeyError)):
            io_contract.validate_split(split)
    
    def test_validate_split_length_mismatch(self):
        """Test validation fails on length mismatch."""
        split = {
            'train_seqs': np.array([[1, 2, 3], [4, 5, 6]]),
            'train_y': np.array([0]),  # Length mismatch!
            'val_seqs': np.array([[7, 8, 9]]),
            'val_y': np.array([0]),
            'test_seqs': np.array([[10, 11, 12]]),
            'test_y': np.array([1]),
        }
        
        with pytest.raises(ValueError):
            io_contract.validate_split(split)
    
    def test_validate_meta_valid(self):
        """Test validation of valid metadata."""
        meta = {
            'num_templates': 100,
            'dataset': 'HDFS',
            'version': '1.0',
        }
        
        # Should not raise
        io_contract.validate_meta(meta)
    
    def test_validate_meta_missing_key(self):
        """Test validation fails on missing metadata key."""
        meta = {
            'num_templates': 100,
            # Missing dataset, version
        }
        
        with pytest.raises((ValueError, KeyError)):
            io_contract.validate_meta(meta)
    
    def test_validate_labels_binary(self):
        """Test that labels are binary (0/1)."""
        labels = np.array([0, 1, 0, 1, 1])
        
        # Should not raise
        io_contract.validate_labels(labels)
    
    def test_validate_labels_invalid(self):
        """Test validation fails on non-binary labels."""
        labels = np.array([0, 1, 2, 3])  # Has 2, 3
        
        with pytest.raises(ValueError):
            io_contract.validate_labels(labels)


# ============================================================================
# Test: pricing.py - Cost Estimation
# ============================================================================

class TestPricing:
    """Test cost estimation functions."""
    
    def test_estimate_gpt_cost(self):
        """Test GPT-4o-mini cost estimation."""
        input_tokens = 1000
        output_tokens = 100
        
        cost = pricing.estimate_gpt_cost(input_tokens, output_tokens)
        
        # GPT-4o-mini: $0.15/1M input, $0.60/1M output
        expected = (1000 * 0.15 / 1_000_000) + (100 * 0.60 / 1_000_000)
        
        assert abs(cost - expected) < 1e-6
    
    def test_estimate_gpt_cost_zero(self):
        """Test cost with zero tokens."""
        cost = pricing.estimate_gpt_cost(0, 0)
        assert cost == 0.0
    
    def test_estimate_kaggle_cost(self):
        """Test Kaggle GPU cost estimation."""
        hours = 2.5
        
        cost = pricing.estimate_kaggle_cost(hours)
        
        # Kaggle T4: free for 30h/week
        # Assume free tier
        assert cost >= 0
    
    def test_estimate_total_experiment_cost(self):
        """Test total experiment cost estimation."""
        # 5 seeds × 2 LLM variants × 1000 samples
        num_runs = 10
        samples_per_run = 1000
        avg_tokens_per_sample = 500
        
        total_tokens = num_runs * samples_per_run * avg_tokens_per_sample
        
        cost = pricing.estimate_total_cost(
            total_tokens=total_tokens,
            gpu_hours=5.0
        )
        
        assert cost > 0
        assert isinstance(cost, float)


# ============================================================================
# Integration Tests
# ============================================================================

class TestIntegration:
    """Integration tests combining multiple modules."""
    
    def test_full_evaluation_pipeline(self):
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
    
    def test_reproducible_evaluation(self):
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
# Run Tests
# ============================================================================

if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])
