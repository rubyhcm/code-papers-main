"""
Common utilities for log anomaly detection benchmark.

Provides:
- seeds: Reproducible random seed management
- evaluate: Unified metrics calculation (P/R/F1/PR-AUC/FPR)
- profiler: Memory and latency profiling
- pricing: API cost calculation
- io_contract: Standardized result I/O and test access logging
- statistics: Statistical analysis (Mann-Whitney U, Holm, A12, Bootstrap CI)
"""

from .seeds import set_seed
from .evaluate import compute_metrics, aggregate_line_to_unit
from .profiler import PeakMemoryMonitor, measure_latency
from .pricing import load_pricing, calculate_cost, estimate_total_cost
from .io_contract import (
    save_run, 
    load_split, 
    log_test_access,
    validate_run_outputs
)
from .statistics import (
    mannwhitneyu_test,
    holm_correction,
    vargha_delaney_a12,
    bootstrap_ci,
    effect_size_interpretation
)

__all__ = [
    # Seeds
    'set_seed',
    # Evaluation
    'compute_metrics',
    'aggregate_line_to_unit',
    # Profiling
    'PeakMemoryMonitor',
    'measure_latency',
    # Pricing
    'load_pricing',
    'calculate_cost',
    'estimate_total_cost',
    # I/O
    'save_run',
    'load_split',
    'log_test_access',
    'validate_run_outputs',
    # Statistics
    'mannwhitneyu_test',
    'holm_correction',
    'vargha_delaney_a12',
    'bootstrap_ci',
    'effect_size_interpretation',
]
